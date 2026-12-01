from PySide6.QtCore import QThread, Signal

from search_client import fetch_recipes
from parsed_prefer import zapros_preprocess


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

            corrected, preferences = zapros_preprocess(
                wish,
                products,
            )

            search_request = {
                "products": corrected.ingredients,
                "preference_text": wish,
                "constraints": (
                    preferences.model_dump()
                    if preferences is not None
                    else {
                        "dish_name": None,
                        "max_cooking_minutes": None,
                        "excluded_ingredients": [],
                    }
                ),
            }
            print("Запрос после парсера:", search_request)

            response = fetch_recipes(search_request)

        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.succeeded.emit(response)