from PySide6.QtCore import QThread, Signal

from search_client import fetch_recipes
from parsed_prefer import zapros_preprocess
import asyncio
from semantic_search import SemanticRanker
from functools import lru_cache
@lru_cache(maxsize=1)
def get_ranker():
    return SemanticRanker()


class SearchWorker(QThread):
    succeeded = Signal(dict)
    failed = Signal(str)

    def __init__(self, request):
        super().__init__()
        self.request = request

    def run(self):
        try:
            products = self.request.get("products", [])
            wish = self.request.get("wish", "")

            corrected, preferences = asyncio.run(zapros_preprocess(wish, products) )

            search_request = {
                "products": corrected.ingredients,
                "preference_text": wish,
                "constraints": (
                    preferences.model_dump()
                    if preferences is not None
                    else {
                        "max_cooking_minutes": None,
                        "excluded_ingredients": [],
                    }
                ),
            }
            print("Запрос после парсера:", search_request)
            response = fetch_recipes(search_request)
            print("После SQL рецептов:", len(response["recipes"]), flush=True)

            if response["recipes"]:
                print("Загрузка E5 и семантический поиск...", flush=True)

                response["recipes"] = get_ranker().rank(
                    preference_text=wish,
                    candidates=response["recipes"],
                    top_k=5,
                )

                print("Семантический поиск завершён", flush=True)

        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.succeeded.emit(response)