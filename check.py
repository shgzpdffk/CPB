import pandas as pd
import numpy as np

df = pd.read_parquet("train-00001-of-00002-8ce75ff1e8c43597(1).parquet")

print("Строк, столбцов")
print(df.shape)

required = ["page_url", "title", "ingredients", "cooking_steps", "cooking_time"]
propusk = [prop for prop in required if prop not in df.columns]

print("Нет столбцов:", propusk)
print("Количество строк:", df.shape[0])
print("Количество столбцов:", df.shape[1])
print("Столбцы:", df.columns)
n = int(input("сколько строк вывести? "))

print(df.head(n))
print(df.tail())

def est_sostav(sostav):
    if not isinstance(sostav, (list, tuple, np.ndarray)) or len(sostav) == 0:
        return False

    for ingredient in sostav:
        if not isinstance(ingredient, dict):
            return False

        name = ingredient.get("name")
        if not isinstance(name, str) or not name.strip():
            return False

    return True


def est_shagi(shagi):
    if not isinstance(shagi, (list, tuple, np.ndarray)):
        return False

    for shag in shagi:
        if isinstance(shag, str) and shag.strip():
            return True

    return False

est_nazvanie = df["title"].fillna("").str.strip() != ""
est_ssylka = df["page_url"].fillna("").str.strip() != ""


sostav_ok = df["ingredients"].apply(est_sostav)
shagi_ok = df["cooking_steps"].apply(est_shagi)

print("Рецептов без названия:", len(df) - est_nazvanie.sum())
print("Рецептов без ссылки:", len(df) - est_ssylka.sum())
print("Рецептов с пустым или неправильным составом:", len(df) - sostav_ok.sum())
print("Рецептов без шагов:", len(df) - shagi_ok.sum())


good = df[est_nazvanie & est_ssylka & sostav_ok & shagi_ok]

print("Отсеяно по качеству:", len(df) - len(good))

dubli = good["page_url"].duplicated().sum()
print("Повторных строк с одинаковой ссылкой:", dubli)

good = good.drop_duplicates(subset=["page_url"])
print("Осталось пригодных рецептов:", len(good))

print(good[["title", "page_url"]].head(n))
