from ranking import rank_recipes
import sqlite3

SPICES = {
    "специи",
    "соль",
    "морская соль",
    "чесночная соль",
    "чёрный перец",
    "белый перец",
    "красный перец",
    "душистый перец",
    "кайенский перец",
    "чили",

    "паприка",
    "копчёная паприка",
    "куркума",
    "кориандр",
    "зира",
    "кумин",
    "карри",
    "имбирь",
    "мускатный орех",
    "гвоздика",
    "кардамон",
    "корица",
    "ваниль",
    "анис",
    "бадьян",
    "фенхель",
    "горчица",
    "горчичный порошок",

    "базилик",
    "орегано",
    "тимьян",
    "чабрец",
    "розмарин",
    "майоран",
    "эстрагон",
    "тархун",
    "мята",
    "мелисса",
    "укроп сушёный",
    "петрушка сушёная",
    "лавровый лист",

    "прованские травы",
    "итальянские травы",
    "хмели-сунели",
    "аджика сухая",
    "смесь перцев",
    "приправа для курицы",
    "приправа для мяса",
    "приправа для рыбы",
    "приправа для плова",
    "приправа для овощей",
    "гарам масала",
    "рас-эль-ханут",


    "кунжут",
    "мак",
    "шафран",
    "сухой чеснок",
    "гранулированный чеснок",
    "сухой лук",
    "луковый порошок"
}


def search_recipes(request):
    connection = sqlite3.connect("recipes.sqlite3")     #подключение к базе данных
    cursor = connection.cursor()    #создание объекта, через который выполняем SQL-запросы


    products = request["products"]
    preference_text = request["preference_text"]
    constraints = request["constraints"]

    dish_name = constraints["dish_name"]
    max_cooking_minutes = constraints["max_cooking_minutes"]
    excluded_ingredients = constraints["excluded_ingredients"]


    cursor.execute("""
        SELECT
            r.recipe_id,
            r.title,
            r.description,
            r.cooking_time_minutes,
            p.display_name
        FROM (
            SELECT *
            FROM recipes
            WHERE cooking_time_minutes IS NOT NULL
            ORDER BY recipe_id
            LIMIT 5
        ) AS r
        JOIN recipe_ingredients AS ri
            ON r.recipe_id = ri.recipe_id
        JOIN products AS p
            ON ri.product_id = p.product_id
        ORDER BY r.recipe_id, ri.ingredient_no
    """)

    rows = cursor.fetchall()

    recipes = {}

    for row in rows:
        recipe_id = row[0]

        if recipe_id not in recipes:
            recipes[recipe_id] = {
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "cooking_time": row[3],
                "ingredients": []
            }

        recipes[recipe_id]["ingredients"].append(row[4])

    recipes = list(recipes.values())

    connection.close()
        

    result = []
    for recipe in recipes:
        if max_cooking_minutes is not None:
            if recipe["cooking_time"] > max_cooking_minutes:
                continue

        flag = False
        for ingredients in excluded_ingredients:
            if ingredients in recipe["ingredients"]:
                flag = True
                break
        if flag:
            continue

        missing = []
        for ingredient in recipe["ingredients"]:
            if ingredient.lower() in SPICES:
                continue
            if ingredient not in products:
                missing.append(ingredient)

        print(recipe["title"], "Не хватает:", missing)
        if len(missing) > 2:
            continue

        has_product = False
        for product in products:
            if product in recipe["ingredients"]:
                has_product = True
                break
        if not has_product: 
            continue

        recipe["missing_count"] = len(missing)
        result.append(recipe)

    result = rank_recipes(result)
    for recipe in result:
        print(recipe["title"], recipe["missing_count"])
    return {"recipes": result}

request = {
    "products": [
    "Мука пшеничная",
    "Вода",
    "Зелень",
    "Сыр полутвердый",
    "Творог",
    "Орехи грецкие",
    "Яйцо куриное",
    "Сметана"
    ],
    "preference_text": "",
    "constraints": {
        "dish_name": None,
        "max_cooking_minutes": None,
        "excluded_ingredients": []
    }
}

result = search_recipes(request)

print(result)
