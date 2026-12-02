"""Build CPB's local E5 index from the SQLite catalogue."""

import argparse
import json
import os
import sqlite3
from contextlib import closing
from itertools import groupby, islice
from operator import itemgetter
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from semantic_search import DEFAULT_INDEX_PATH, EMBEDDING_DIM, INDEX_METADATA, load_encoder


RECIPE_ROWS = """
    SELECT r.recipe_id, r.title, r.description, p.display_name
    FROM recipes AS r
    LEFT JOIN recipe_ingredients AS i ON i.recipe_id = r.recipe_id
    LEFT JOIN products AS p ON p.product_id = i.product_id
    ORDER BY r.recipe_id, i.ingredient_no
"""


def recipe_passages(db: sqlite3.Connection):
    for recipe_id, rows in groupby(db.execute(RECIPE_ROWS), key=itemgetter(0)):
        recipe_rows = list(rows)
        _, title, description, _ = recipe_rows[0]
        ingredients = list(dict.fromkeys(row[3] for row in recipe_rows if row[3]))
        # Модель делает trunc справа
        lines = [f"passage: {' '.join(title.split())}"]
        if ingredients:
            lines.append("Ингредиенты: " + ", ".join(ingredients))
        if description and description.strip():
            lines.append("Описание: " + " ".join(description.split()))
        yield str(recipe_id), "\n".join(lines)


def save_index(path: Path, vectors: np.ndarray, recipe_ids: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as file:
        temporary_path = Path(file.name)
        try:
            np.savez(
                file,
                vectors=vectors,
                recipe_ids=np.asarray(recipe_ids, dtype=str),
                metadata=np.asarray(json.dumps(INDEX_METADATA)),
            )
            file.close()
            os.replace(temporary_path, path)
        finally:
            temporary_path.unlink(missing_ok=True)


def build_index(
    db_path: Path,
    output: Path,
    *,
    batch_size: int = 16,
    cpu_threads: int = 4,
    offline: bool = False,
) -> int:
    if batch_size <= 0 or cpu_threads <= 0:
        raise ValueError("Размер пакета и число CPU-потоков должны быть положительными")
    db_path, output = db_path.resolve(), output.resolve()
    if not db_path.is_file():
        raise FileNotFoundError(f"База SQLite не найдена: {db_path}")
    if output == db_path:
        raise ValueError("Индекс и база SQLite должны иметь разные пути")

    import torch

    torch.set_num_threads(cpu_threads)
    model = load_encoder(local_files_only=offline)

    with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as db:
        # COUNT and the streaming query must see the same version of the database.
        db.execute("BEGIN")
        count = db.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
        vectors = np.empty((count, EMBEDDING_DIM), dtype=np.float32)
        recipe_ids = []
        passages = recipe_passages(db)
        next_report = 1000

        while batch := list(islice(passages, batch_size)):
            ids, texts = zip(*batch)
            encoded = np.asarray(model.encode(
                list(texts),
                batch_size=batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            ), dtype=np.float32)
            if encoded.shape != (len(batch), EMBEDDING_DIM) or not np.allclose(
                np.linalg.norm(encoded, axis=1), 1.0, atol=1e-4, rtol=0
            ):
                raise ValueError("Модель вернула эмбеддинги неверного формата или нормы")

            start = len(recipe_ids)
            recipe_ids.extend(ids)
            vectors[start:len(recipe_ids)] = encoded
            if len(recipe_ids) >= next_report:
                print(f"Обработано {len(recipe_ids):,} / {count:,} рецептов", flush=True)
                next_report = len(recipe_ids) + 1000

    save_index(output, vectors, recipe_ids)
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path(__file__).with_name("recipes.sqlite3"))
    parser.add_argument("--output", type=Path, default=DEFAULT_INDEX_PATH)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument("--offline", action="store_true", help="Use only cached model files")
    args = parser.parse_args()
    try:
        count = build_index(
            args.db,
            args.output,
            batch_size=args.batch_size,
            cpu_threads=args.cpu_threads,
            offline=args.offline,
        )
    except (ImportError, OSError, RuntimeError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Ошибка построения индекса: {error}\n")
    print(f"Индекс готов: {args.output.resolve()} ({count:,} рецептов)")


if __name__ == "__main__":
    main()
