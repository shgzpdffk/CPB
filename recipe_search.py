from ranking import rank_recipes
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
    recipes = [
    {
        "id": 1,
        "title": "Суп",
        "ingredients": ["Рис", "Молоко", "Сахар", "Мясо"],
        "cooking_time": 20
    },
    {
        "id": 2,
        "title": "Каша",
        "ingredients": ["Рис", "Молоко"],
        "cooking_time": 20
    },
    {
        "id": 3,
        "title": "Рис с овощами",
        "ingredients": ["Рис", "Морковь", "Лук"],
        "cooking_time": 20
    }
    ]



    products = request["products"]
    preference_text = request["preference_text"]
    constraints = request["constraints"]

    dish_name = constraints["dish_name"]
    max_cooking_minutes = constraints["max_cooking_minutes"]
    excluded_ingredients = constraints["excluded_ingredients"]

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
    "products": ["Рис"],
    "preference_text": "",
    "constraints": {
        "dish_name": None,
        "max_cooking_minutes": 30,
        "excluded_ingredients": []
    }
}

result = search_recipes(request)

print(result)