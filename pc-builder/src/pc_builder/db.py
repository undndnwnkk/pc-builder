import ollama
import psycopg
from psycopg.rows import dict_row
import os
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from pc_builder.embeddings import embed
from pc_builder.repository import PartsRepo
from pc_builder.models import Component
from pc_builder.validator import MODELS

load_dotenv()

class PostgresRepo(PartsRepo):
    def __init__(self, url: str):
        self._url = url

    def find(self, category: str, max_price: int | None, order: str, limit: int) -> tuple[list[Component], int]:
        sort_order = "ASC" if order == "cheap" else "DESC"
        SQL = f"""
        SELECT id, category, name, price, description, specs, count(*) OVER () AS total
        FROM components
        WHERE category = %s::text
        AND (%s::int IS NULL OR price <= %s::int)
        ORDER BY price {sort_order}, id
        LIMIT %s::int
        """

        try:
            with psycopg.connect(self._url, row_factory=dict_row) as conn:
                rows = conn.execute(SQL, (category, max_price, max_price, limit)).fetchall()
        except psycopg.Error as e:
            raise ValueError("search is temporarily unavailable") from e

        total = rows[0]["total"] if rows else 0
        return [self._to_component(category, row) for row in rows], total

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
            raise ValueError("search is temporarily unavailable") from e

        return self._to_component(category, row)

    def get_many(self, ids: list[str]) -> list[Component]:
        SQL = """
        SELECT id, category, name, price, description, specs
        FROM components
        WHERE id = ANY(%s::text[])
        """

        try:
            with psycopg.connect(self._url, row_factory=dict_row) as conn:
                rows = conn.execute(SQL, (ids,)).fetchall()
        except psycopg.Error as e:
            raise ValueError("search is temporarily unavailable") from e

        return [self._to_component(row["category"], row) for row in rows]

    def save_order(self, order_id, items, total_price) -> None:
        SQL = """
        INSERT INTO orders(id, items, total_price)
        VALUES (%s, %s, %s::int)
        ON CONFLICT (id) DO NOTHING
        """

        try:
            with psycopg.connect(self._url, row_factory=dict_row) as conn:
                _ = conn.execute(SQL, (order_id, Jsonb(items), total_price))
        except psycopg.Error as e:
            raise ValueError("order was not saved") from e

    def _to_component(self, category: str, row: dict) -> Component:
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
    rep = PostgresRepo(os.environ["VECTOR_URL"])
    print(rep.find("psus", 500, "cheap", 8))