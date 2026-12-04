import sqlite3
from contextlib import closing
from itertools import groupby

import numpy as np

from functools import lru_cache
from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent
INDEX_PATH = ROOT / "recipes.npz"

MODEL_NAME = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"


@lru_cache(maxsize=1)
def load_encoder():
    torch.set_num_threads(2)

    model = SentenceTransformer(
        MODEL_NAME,
        revision=REVISION,
        device="cpu",
    )

    model.max_seq_length = 512
    return model


SQL = """
SELECT r.recipe_id, r.title, r.description, p.display_name
FROM recipes AS r
LEFT JOIN recipe_ingredients AS i
    ON i.recipe_id = r.recipe_id
LEFT JOIN products AS p
    ON p.product_id = i.product_id
ORDER BY r.recipe_id, i.ingredient_no
"""


def main():
    ids = []
    texts = []

    db_path = ROOT / "recipes.sqlite3"
    uri = db_path.as_uri() + "?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as db:
        for recipe_id, group in groupby(
            db.execute(SQL),
            key=lambda row: row[0],
        ):
            rows = list(group)
            _, title, description, _ = rows[0]

            ingredients = ", ".join(
                dict.fromkeys(
                    row[3] for row in rows if row[3]
                )
            )

            ids.append(str(recipe_id))
            texts.append(
                f"passage: {title}. "
                f"Ингредиенты: {ingredients}. "
                f"Описание: {description or ''}"
            )

    vectors = load_encoder().encode(
        texts,
        batch_size=8,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    )

    np.savez(
        INDEX_PATH,
        recipe_ids=np.asarray(ids),
        vectors=vectors.astype(np.float32),
    )

    print("Индекс сохранён:", INDEX_PATH)


if __name__ == "__main__":
    main()