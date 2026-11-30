import sqlite3
import pandas as pd
import re

df = pd.read_parquet("recipes_clean.parquet")

def normalize_name(name):
    name = name.lower().replace("ё", "е")
    return " ".join(name.split())

db = sqlite3.connect("recipes.sqlite3")
db.execute("PRAGMA foreign_keys = ON")

db.executescript("""
    BEGIN;

    CREATE TABLE recipes (
        recipe_id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        title_normalized TEXT NOT NULL,
        page_url TEXT NOT NULL UNIQUE,
        description TEXT,
        main_image_url TEXT,
        portions_raw TEXT,
        cooking_time_raw TEXT,
        cooking_time_minutes INTEGER
    );

    CREATE TABLE recipe_steps (
        recipe_id INTEGER NOT NULL REFERENCES recipes(recipe_id),
        step_no INTEGER NOT NULL,
        step_text TEXT NOT NULL,
        PRIMARY KEY (recipe_id, step_no)
    );

    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        product_key TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL
    );

    CREATE TABLE recipe_ingredients (
        recipe_id INTEGER NOT NULL REFERENCES recipes(recipe_id),
        ingredient_no INTEGER NOT NULL,
        product_id INTEGER NOT NULL REFERENCES products(product_id),
        source_name TEXT NOT NULL,
        quantity_raw TEXT,
        PRIMARY KEY (recipe_id, ingredient_no)
    );

    CREATE INDEX idx_recipe_ingredients_product
    ON recipe_ingredients (product_id, recipe_id);
""")


def normalize_name(name):
    name = name.lower().replace("ё", "е")
    return " ".join(name.split())


def text_or_none(value):
    if pd.isna(value):
        return None

    text = str(value).strip()
    if text == "":
        return None

    return text


product_ids = {}

for recipe in df.itertuples(index=False):
    time = text_or_none(recipe.cooking_time)
    minutes = None

    if time is not None:
        match = re.fullmatch(
            r"([1-9][0-9]{0,8})\s*(мин\.?|минута|минуты|минут)",
            time.lower()
        )
        if match:
            minutes = int(match.group(1))

    result = db.execute(
        """
        INSERT INTO recipes (
            title, title_normalized, page_url, description,
            main_image_url, portions_raw, cooking_time_raw,
            cooking_time_minutes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            recipe.title,
            normalize_name(recipe.title),
            recipe.page_url.strip(),
            text_or_none(recipe.description),
            text_or_none(recipe.main_image_url),
            text_or_none(recipe.portions_count),
            time,
            minutes
        )
    )

    recipe_id = result.lastrowid

    for number, step in enumerate(recipe.cooking_steps, start=1):
        if isinstance(step, str) and step.strip():
            db.execute(
                "INSERT INTO recipe_steps VALUES (?, ?, ?)",
                (recipe_id, number, step)
            )

    for number, ingredient in enumerate(recipe.ingredients, start=1):
        name = ingredient["name"]
        key = normalize_name(name)
        quantity = text_or_none(ingredient.get("count"))

        if key not in product_ids:
            result = db.execute(
                "INSERT INTO products (product_key, display_name) VALUES (?, ?)",
                (key, name.strip())
            )
            product_ids[key] = result.lastrowid

        db.execute(
            "INSERT INTO recipe_ingredients VALUES (?, ?, ?, ?, ?)",
            (recipe_id, number, product_ids[key], name, quantity)
        )

db.commit()
db.close()