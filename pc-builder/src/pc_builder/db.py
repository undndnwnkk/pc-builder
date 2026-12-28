import ollama
import psycopg
from psycopg.rows import dict_row
import os
from dotenv import load_dotenv

from pc_builder.embeddings import embed
from pc_builder.repository import PartsRepo
from pc_builder.models import Component
from pc_builder.validator import MODELS

load_dotenv()

class PostgresRepo(PartsRepo):
    def __init__(self):
        self._url = os.environ["VECTOR_URL"]

    def find(self, category: str, max_price: int | None) -> list[Component]:
        SQL = """
        SELECT id, category, name, price, description, specs
        FROM components
        WHERE category = %s::text
        AND (%s::int IS NULL OR price <= %s::int)
        ORDER BY price
        """

        try:
            with psycopg.connect(self._url, row_factory=dict_row) as conn:
                rows = conn.execute(SQL, (category, max_price, max_price)).fetchall()
        except psycopg.Error as e:
            raise ValueError("search is temporarily unavailable") from e

        return [self._to_component(category, row) for row in rows]

    def get(self, category: str, id: str) -> Component:
        SQL = """
        SELECT id, category, name, price, description, specs
        FROM components
        WHERE id = %s::text
        AND category = %s::text
        """

        try:
            with psycopg.connect(self._url, row_factory=dict_row) as conn:
                row = conn.execute(SQL, (id, category)).fetchone()
                if row is None:
                    raise ValueError(f"component not found. id: {id}")
        except psycopg.Error as e:
            raise ValueError(f"postgres repo get: {e}") from e

        return self._to_component(category, row)
        

    def _to_component(self, category: str, row: psycopg.TupleRow) -> Component:
        return MODELS[category].model_validate({
            "id": row["id"], 
            "name": row["name"],
            "price": row["price"],
            "description": row["description"],
            **row["specs"]
        })

def search_by_meaning(query: str, category: str | None = None, max_price: int | None = None) -> list[dict]:
    SQL = """
    SELECT id, category, name, price, description, embedding <=> %s::vector AS distance, specs
    FROM components
    WHERE (%s::text IS NULL OR category = %s::text)
    AND (%s::int IS NULL OR price <= %s::int)
    ORDER BY distance
    LIMIT 3
    """
    try:
        vector = embed([query])[0]
    except (ConnectionError, ollama.ResponseError) as e:
        raise ValueError("search is temporarily unavailable") from e

    try: 
        with psycopg.connect(os.environ["VECTOR_URL"], row_factory=dict_row) as conn:
            rows = conn.execute(SQL, (str(vector), category, category, max_price, max_price)).fetchall()
    except psycopg.Error as e:
        raise ValueError("search is temporarily unavailable") from e
    return rows

if __name__ == "__main__":
    # query1 = search_by_meaning("маленький компьютер в гостиную", "cases")
    # query2 = search_by_meaning("корпус без подсветки", "cases")
    # query3 = search_by_meaning("видеокарта для игр", max_price=500)

    # print("маленький компьютер в гостиную: ")
    # for component in query1:
    #     print(f"distance: {component["distance"]}, name: {component["name"]}, price: {component["price"]}")
    # print()

    # print("корпус без подсветки: ")
    # for component in query2:
    #     print(f"distance: {component["distance"]}, name: {component["name"]}, price: {component["price"]}")
    # print()

    # print("видеокарта для игр: ")
    # for component in query3:
    #     print(f"distance: {component["distance"]}, name: {component["name"]}, price: {component["price"]}")
    # print()
    rep = PostgresRepo(os.environ["VECTOR_URL"])
    print(rep.find("psus", 500))