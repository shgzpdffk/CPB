import sqlite3
from pathlib import Path

db_path = Path(__file__).with_name("recipes.sqlite3")

with sqlite3.connect(db_path) as connection:
    products = connection.execute(
        "SELECT product_id, display_name FROM products"
    ).fetchall()

for product_id, name in products:
    normalized = name.casefold()

    if any(part in normalized for part in ("яй", "молок", "сыр")):
        print(product_id, repr(name))