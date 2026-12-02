"""CPU reranking of the recipes returned by the candidate search."""

import json
from pathlib import Path
from threading import Lock
from zipfile import BadZipFile

import numpy as np

#region Model and Index Metadata
MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
EMBEDDING_DIM = 384
MAX_TOKENS = 512
DEFAULT_INDEX_PATH = Path(__file__).resolve().parent / ".cache/cpb-semantic/recipes.npz"
INDEX_METADATA = {
    "format_version": 1,
    "model": MODEL_NAME,
    "model_revision": MODEL_REVISION,
    "text_version": 1,
    "dimensions": EMBEDDING_DIM,
    "max_tokens": MAX_TOKENS,
    "normalized": True,
    "id_field": "recipes.recipe_id",
}
#endregion

class SemanticIndexError(RuntimeError):
    """The local index is missing, invalid, or out of sync with candidates."""

#region Model Loading
def load_encoder(*, local_files_only: bool):
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(
        MODEL_NAME,
        revision=MODEL_REVISION,
        device="cpu",
        local_files_only=local_files_only,
        model_kwargs={"use_safetensors": True},
    )
    if model.get_sentence_embedding_dimension() != EMBEDDING_DIM:
        raise ValueError(f"Ожидалась размерность эмбеддингов {EMBEDDING_DIM}")
    model.max_seq_length = MAX_TOKENS
    model.tokenizer.truncation_side = "right"
    return model

#endregion

def read_index(path: Path) -> tuple[np.ndarray, dict[str, int]]:
    try:
        with np.load(path, allow_pickle=False) as index:
            metadata = json.loads(index["metadata"].item())
            ids = index["recipe_ids"]
            vectors = index["vectors"]
    except FileNotFoundError as error:
        raise SemanticIndexError(
            f"Индекс рецептов не найден: {path}. Запустите build_index.py."
        ) from error
    except (OSError, TypeError, ValueError, KeyError, EOFError, BadZipFile) as error:
        raise SemanticIndexError(
            f"Не удалось прочитать индекс {path}. Пересоздайте его через build_index.py."
        ) from error

    if not isinstance(metadata, dict) or any(
        metadata.get(key) != value for key, value in INDEX_METADATA.items()
    ):
        raise SemanticIndexError(
            f"Индекс {path} несовместим с текущей моделью или подготовкой текста."
        )

    if (
        ids.ndim != 1 or ids.dtype.kind != "U"
        or vectors.shape != (len(ids), EMBEDDING_DIM)
        or vectors.dtype != np.float32
        or not np.isfinite(vectors).all()
    ):
        raise SemanticIndexError(f"Неверный формат векторов или ID в индексе {path}.")

    row_by_id = {recipe_id: row for row, recipe_id in enumerate(ids.tolist())}
    if len(row_by_id) != len(ids) or "" in row_by_id:
        raise SemanticIndexError(f"В индексе {path} есть пустые или повторяющиеся ID.")
    vectors.flags.writeable = False
    return vectors, row_by_id

#region Semantic Reranking
class SemanticRanker:
    """Reuse one instance across GUI workers. Use rank in a worker thread."""

    def __init__(self, index_path: str | Path = DEFAULT_INDEX_PATH):
        self.index_path = Path(index_path)
        self._lock = Lock()
        self._index = None
        self._model = None

    def rank(
        self,
        preference_text: str,
        candidates: list[dict],
        top_k: int = 5,
    ) -> list[dict]:
        if not type(top_k) is int or top_k <= 0:
            raise ValueError("top_k должен быть положительным целым числом")
        if not candidates or not preference_text.strip():
            return candidates[:top_k]

        with self._lock:
            if self._index is None:
                self._index = read_index(self.index_path)
            vectors, row_by_id = self._index

            candidate_ids = []
            for candidate in candidates:
                recipe_id = candidate.get("id")
                if type(recipe_id) not in (int, str) or recipe_id == "":
                    raise ValueError("Неверный формат ID кандидата {candidate!r}")
                candidate_ids.append(str(recipe_id))

            missing = list(dict.fromkeys(
                recipe_id for recipe_id in candidate_ids if recipe_id not in row_by_id
            ))
            if missing:
                examples = ", ".join(repr(recipe_id) for recipe_id in missing[:10])
                raise SemanticIndexError(
                    f"SQL-поиск и индекс рассинхронизированы: нет {len(missing)} ID \n кандидатов ({examples})"
                )
            rows = np.fromiter((row_by_id[recipe_id] for recipe_id in candidate_ids), dtype=np.intp)

            if self._model is None:
                try:
                    self._model = load_encoder(local_files_only=True)
                except (ImportError, OSError, RuntimeError, ValueError) as error:
                    raise RuntimeError(
                        f"Не удалось загрузить локальную модель {MODEL_NAME} (CPU). "
                        f"Установите зависимости и запустите build_index.py. Причина: {error}"
                    ) from error
            query = self._model.encode(
                "query: " + preference_text,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

        scores = np.empty(len(rows), dtype=np.float32)
        # Bound the temporary matrix even when every recipe is a candidate.
        for start in range(0, len(rows), 4096):
            batch = slice(start, start + 4096)
            scores[batch] = np.einsum("ij,j->i", vectors[rows[batch]], query)

        order = np.argsort(-scores, kind="stable")[:top_k]
        return [candidates[i] for i in order]

#endregion