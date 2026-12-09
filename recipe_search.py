from ranking import rank_recipes
import sqlite3
from spices import SPICES
from expand_func import expand_func


SINONIM = {
    "кабачок": [
        "Кабачок",
        "Цуккини"
    ],

    "острый перец": [
        "Перец чили",
        "Перец красный жгучий",
        "Перец кайен"
    ],

    "сладкий перец": [
        "Перец болгарский",
        "Перец сладкий",
        "Перец сладкий красный",
        "Перец сладкий желтый",
        "Перец сладкий зеленый"
    ],

    "растительное масло": [
        "Масло растительное",
        "Масло подсолнечное"
    ],

    "лук репчатый": [
        "Лук репчатый",
        "Лук белый"
    ],

    "сахар": [
        "Сахар",
        "Сахар гранулированный"
    ]
}



def search_recipes(request):
    connection = sqlite3.connect(r"C:\proga\CPB\CPB\recipes.sqlite3")  #подключение к базе данных
    cursor = connection.cursor()    #создание объекта, через который выполняем SQL-запросы


    products = expand_func(request["products"])
    
    cursor.execute("SELECT display_name FROM products")
    db_products = cursor.fetchall()

    product_lookup = {
        name.strip().casefold(): name
        for (name,) in db_products
    }

    products = [
        product_lookup[product.strip().casefold()]
        for product in products
        if product.strip().casefold() in product_lookup
    ]

    preference_text = request["preference_text"]
    
    if not products:
        return {
            "recipes": [],
            "preference_text": preference_text
            }
    
    constraints = request["constraints"]

    max_cooking_minutes = constraints["max_cooking_minutes"]
    excluded_ingredients = constraints["excluded_ingredients"]

    placeholders = ", ".join("?" for _ in products)

    #в нижеприведенном SQL-запросе называем наши таблицы коротко для удобства обращения к ним
    #recipes называем как r, это таблица с рецептами
    #recipe_ingredients называем как ri, это таблица с ингредиентами рецептов
    #products называем как p, это таблица с продуктами
    cursor.execute(f"""
    SELECT
        r.recipe_id,
        r.title,
        r.description,
        r.cooking_time_minutes,
        p.display_name,
        ri.source_name,
        ri.quantity_raw
    FROM recipes AS r
    JOIN recipe_ingredients AS ri
        ON r.recipe_id = ri.recipe_id
    JOIN products AS p
        ON ri.product_id = p.product_id
    WHERE r.cooking_time_minutes IS NOT NULL
    AND r.recipe_id IN (
        SELECT ri.recipe_id
        FROM recipe_ingredients AS ri
        JOIN products AS p
            ON ri.product_id = p.product_id
        WHERE p.display_name IN ({placeholders}) 
    )
    ORDER BY r.recipe_id, ri.ingredient_no
""", products)

    rows = cursor.fetchall()

    recipes = {}

    for row in rows:
        recipe_id = row[0]

        if recipe_id not in recipes:
            recipes[recipe_id] = {
                "id": str(row[0]),
                "title": row[1],
                "description": row[2],
                "cooking_time": row[3],
                "ingredients": []
            }

        recipes[recipe_id]["ingredients"].append({
            "name": row[5],
            "count": row[6],
            "display_name": row[4]
            })

    recipes = list(recipes.values())

    for recipe in recipes:
        cursor.execute("""
            SELECT step_text
            FROM recipe_steps
            WHERE recipe_id = ?
            ORDER BY step_no
        """, (recipe["id"],))

        steps = cursor.fetchall()

        recipe["steps"] = [step[0] for step in steps]

    connection.close()
        
    result = []
    for recipe in recipes:
        if max_cooking_minutes is not None:
            if recipe["cooking_time"] > max_cooking_minutes:
                continue

        flag = False
        for ingredients in excluded_ingredients:
            if ingredients.strip().lower() in [item["display_name"].strip().lower() for item in recipe["ingredients"]]:
                flag = True
                break
        if flag:
            continue

        missing = []
        ingredients_names = {
            ingredient["display_name"] for ingredient in recipe["ingredients"]
        }
        for ingredient in ingredients_names:
            if ingredient.strip().lower() in SPICES:
                continue
            if ingredient.strip().lower() not in [product.strip().lower() for product in products]:
                missing.append(ingredient)


        if len(missing) > 2:
            continue

        has_product = False
        for product in products:
            if product.strip().lower() in [item["display_name"].strip().lower() for item in recipe["ingredients"]]:
                has_product = True
                break
        if not has_product: 
            continue

        recipe["missing_count"] = len(missing)
        recipe["missing_required"] = missing
        result.append(recipe)

    result = rank_recipes(result)
    for recipe in result:
        recipe["ingredients"] = [
            {
                "name": ingredient["name"],
                "count": ingredient["count"]
            }
            for ingredient in recipe["ingredients"]
        ]
    for recipe in result:
        recipe["substitutions"] = []

    for recipe in result:
        recipe.pop("cooking_time", None)
    
    return {
        "recipes": result,
        "preference_text": preference_text,
    }