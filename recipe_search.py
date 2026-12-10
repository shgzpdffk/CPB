from ranking import rank_recipes
import sqlite3
from spices import SPICES
from expand_func import expand_func

def search_recipes(request):
    connection = sqlite3.connect(r"C:\proga\CPB\CPB\recipes.sqlite3")  #подключение к базе данных
    cursor = connection.cursor()    #создание объекта, через который выполняем SQL-запросы
    products = expand_func(request["products"])
    # region 
    PRODUCT_NAMES = {
        # Помидоры
        "томат": "помидор",
        "томаты": "помидор",
        "помидоры": "помидор",
        "помидоры свежие": "помидор",
        "свежие помидоры": "помидор",
        "томаты свежие": "помидор",
        "свежие томаты": "помидор",
        "помидоры черри": "помидор",
        "томаты черри": "помидор",

        # Продукты из томатов
        "паста томатная": "томатная паста",
        "соус томатный": "томатный соус",
        "сок томатный": "томатный сок",
        "пюре томатное": "томатное пюре",

        # Яйца
        "яйца": "яйцо",
        "куриное яйцо": "яйцо",
        "яйцо куриное": "яйцо",
        "куриные яйца": "яйцо",
        "яйца куриные": "яйцо",

        # Молоко
        "коровье молоко": "молоко",
        "молоко коровье": "молоко",
        "молоко питьевое": "молоко",
        "молоко пастеризованное": "молоко",
        "пастеризованное молоко": "молоко",
        "молоко ультрапастеризованное": "молоко",
        "молоко цельное": "молоко",
        "цельное молоко": "молоко",
        "молоко обезжиренное": "молоко",
        "молоко 1,5%": "молоко",
        "молоко 2,5%": "молоко",
        "молоко 3,2%": "молоко",
        "молоко 1.5%": "молоко",
        "молоко 2.5%": "молоко",
        "молоко 3.2%": "молоко",

        # Овощи
        "картошка": "картофель",
        "картофелина": "картофель",
        "клубни картофеля": "картофель",
        "лук репчатый": "лук",
        "репчатый лук": "лук",
        "луковица": "лук",
        "луковицы": "лук",
        "морковка": "морковь",
        "морковки": "морковь",
        "огурцы": "огурец",
        "свежий огурец": "огурец",
        "свежие огурцы": "огурец",
        "огурцы свежие": "огурец",
        "перец болгарский": "болгарский перец",
        "перец сладкий": "болгарский перец",
        "сладкий перец": "болгарский перец",
        "баклажаны": "баклажан",
        "кабачки": "кабачок",
        "свёкла": "свекла",
        "зубчик чеснока": "чеснок",
        "зубчики чеснока": "чеснок",

        # Крупы и макароны
        "греча": "гречка",
        "гречневая крупа": "гречка",
        "крупа гречневая": "гречка",
        "крупа манная": "манка",
        "манная крупа": "манка",
        "перловая крупа": "перловка",
        "крупа перловая": "перловка",
        "рисовая крупа": "рис",
        "крупа рисовая": "рис",
        "хлопья овсяные": "овсяные хлопья",
        "макаронные изделия": "макароны",
        "изделия макаронные": "макароны",

        # Мясо
        "мясо курицы": "курица",
        "куриное мясо": "курица",
        "филе куриное": "куриное филе",
        "филе курицы": "куриное филе",
        "грудка куриная": "куриная грудка",
        "куриные грудки": "куриная грудка",
        "бедра куриные": "куриное бедро",
        "куриные бёдра": "куриное бедро",
        "фарш куриный": "куриный фарш",
        "фарш говяжий": "говяжий фарш",
        "фарш свиной": "свиной фарш",

        # Масло, мука и сахар
        "масло сливочное": "сливочное масло",
        "масло растительное": "растительное масло",
        "масло подсолнечное": "подсолнечное масло",
        "масло оливковое": "оливковое масло",
        "мука пшеничная": "пшеничная мука",
        "мука рисовая": "рисовая мука",
        "сахарный песок": "сахар",
        "сахар-песок": "сахар",

        # Зелень и специи
        "зелень укропа": "укроп",
        "укроп свежий": "укроп",
        "зелень петрушки": "петрушка",
        "петрушка свежая": "петрушка",
        "лаврушка": "лавровый лист",
        "лист лавровый": "лавровый лист",
        "перец черный молотый": "черный молотый перец",
        "перец чёрный молотый": "черный молотый перец",
        "чёрный молотый перец": "черный молотый перец",
        "соль поваренная": "соль",
        "поваренная соль": "соль",

        # Грибы, фрукты и орехи
        "шампиньоны": "шампиньон",
        "яблоки": "яблоко",
        "груши": "груша",
        "бананы": "банан",
        "лимоны": "лимон",
        "апельсины": "апельсин",
        "орехи грецкие": "грецкий орех",
        "грецкие орехи": "грецкий орех",
    }

    # endregion
    def normalize_product(name):
        name = name.strip().lower()
        return PRODUCT_NAMES.get(name, name)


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


        if len(missing) > 4:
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
        recipe["substitutions"] = [] # не используется

    for recipe in result:
        recipe.pop("cooking_time", None)
    
    return {
        "recipes": result,
        "preference_text": preference_text,
    }

