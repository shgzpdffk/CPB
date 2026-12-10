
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

def expand_func(products):
    expanded = set()

    for product in products:
        product = product.strip().casefold()

        if product in SINONIM:
            expanded.update(
                item.casefold()
                for item in SINONIM[product]
            )
        else:
            expanded.add(product)

    return list(expanded)