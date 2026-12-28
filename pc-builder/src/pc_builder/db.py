import ollama
import psycopg
from psycopg.rows import dict_row
import os
from dotenv import load_dotenv

from pc_builder.embeddings import embed

load_dotenv()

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
    query1 = search_by_meaning("маленький компьютер в гостиную", "cases")
    query2 = search_by_meaning("корпус без подсветки", "cases")
    query3 = search_by_meaning("видеокарта для игр", max_price=500)

    print("маленький компьютер в гостиную: ")
    for component in query1:
        print(f"distance: {component["distance"]}, name: {component["name"]}, price: {component["price"]}")
    print()

    print("корпус без подсветки: ")
    for component in query2:
        print(f"distance: {component["distance"]}, name: {component["name"]}, price: {component["price"]}")
    print()

    print("видеокарта для игр: ")
    for component in query3:
        print(f"distance: {component["distance"]}, name: {component["name"]}, price: {component["price"]}")
    print()