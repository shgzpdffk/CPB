SINONIM = {
    "яйцо": [
        "яйцо куриное",
        "куриное яйцо",
        "яйцо перепелиное"
    ],
    "сыр": [
        "сыр твердый",
        "сыр плавленый",
        "сыр голландский"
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