from PySide6.QtCore import QThread, Signal

from search_client import fetch_recipes
from parsed_prefer import zapros_preprocess
import asyncio
from semantic_search import SemanticRanker
from functools import lru_cache
from RAG import explain_recipes
@lru_cache(maxsize=1)  #запоминаем ссылку в кеш чтобы завого не запускать 
def get_ranker(): 
    return SemanticRanker() # создание экземпляра класса


class SearchWorker(QThread): #наследование от QThread 
    succeeded = Signal(dict) #сигнал - уведомление, которое передается другим частям программы
    failed = Signal(str)

    def __init__(self, request):
        super().__init__() #инициализация QThread и подготовка к работе
        self.request = request #присвоение запроса 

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

            response = fetch_recipes(search_request)


            if response["recipes"]:


                response["recipes"] = get_ranker().rank(
                    preference_text=wish,
                    candidates=response["recipes"],
                    top_k=5,
                )

                context = [
                        {
                            "title": recipe["title"],
                            "description": recipe.get("description"),
                            "ingredients": recipe["ingredients"],
                            "missing_required": recipe["missing_required"],
                        }
                        for recipe in response["recipes"][:1]
                ]
                response["summary"] = explain_recipes(wish=wish,products=corrected.ingredients,context=context)


        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.succeeded.emit(response)