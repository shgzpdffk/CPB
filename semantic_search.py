import numpy as np
from pathlib import Path
from build_index import load_encoder

ROOT = Path(__file__).resolve().parent
INDEX_PATH = ROOT / "recipes.npz"

class SemanticRanker:
    def __init__(self):
        self.model = load_encoder()

        with np.load(INDEX_PATH, allow_pickle=False) as data:
            self.vectors = data["vectors"]
            ids = data["recipe_ids"].tolist()

        self.row_by_id = {
            recipe_id: row
            for row, recipe_id in enumerate(ids)
        }

    def rank(self, preference_text, candidates, top_k=5):
        if top_k <= 0:
            raise ValueError("top_k должен быть больше нуля")

        if not candidates or not preference_text.strip():
            return candidates[:top_k] #обработка, если кандидаты не подошли или их нет 

        rows = [
            self.row_by_id[str(recipe["id"])]
            for recipe in candidates
        ] #генератор рецептов в финальных кандидатов 

        query_vector = self.model.encode(
            "query: " + preference_text,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        scores = self.vectors[rows] @ query_vector #@ - матричное умножение (насколько подошел кандидат)
        order = np.argsort(-scores, kind="stable")[:top_k] #меняем знак, чтобы первыми шли самые высокие оценки

        return [candidates[int(i)] for i in order] #преобразуем в int из типа np