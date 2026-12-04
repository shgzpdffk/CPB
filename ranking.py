def rank_recipes(recipes):
    return sorted(
        recipes,
        key= lambda recipes: (recipes["missing_count"],
                             recipes["title"].casefold())     
    )