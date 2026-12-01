def search_recipes(request: dict) -> dict:
    print("Продукты:", request["products"])
    print("Пожелание:", request["preference_text"])
    print("Критерии:", request["constraints"])

    # Здесь будет поиск участника №2.
    return {"recipes": []}
    # поиск по sql критериям
    return {"recipes": []}