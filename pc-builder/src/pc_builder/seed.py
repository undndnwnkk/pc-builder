import os
import psycopg
from psycopg.types.json import Jsonb
from itertools import chain
from dotenv import load_dotenv

from pc_builder.embeddings import embed
from pc_builder.validator import load_catalog

load_dotenv()

def load_components_to_database() -> int:
    SQL = """
    INSERT INTO components(id, category, name, price, description, embedding, specs)
    VALUES (%s, %s, %s, %s, %s, %s::vector, %s)
    ON CONFLICT (id) DO UPDATE SET
        category = EXCLUDED.category,
        name = EXCLUDED.name,
        price = EXCLUDED.price,
        description = EXCLUDED.description,
        embedding = EXCLUDED.embedding,
        specs = EXCLUDED.specs
    """

    catalog = load_catalog()

    print("=== CATALOG ERRORS:")
    for error in catalog.errors:
        print(error)
    print("=== CATALOG ERRORS END\n")

    rows = [(category, component) for category, components in catalog.components.items() for component in components]

    texts = [f"{component.name}. {component.description}" for _, component in rows]
    vectors = embed(texts)
    loaded = 0

    with psycopg.connect(os.environ["VECTOR_URL"]) as conn:
        for (category, component), vector in zip(rows, vectors):
            specs = component.model_dump(mode="json", exclude={"id", "name", "price", "description"})
            conn.execute(SQL, (component.id, category, component.name, component.price, component.description, str(vector), Jsonb(specs)))
            loaded += 1
    return loaded

if __name__ == "__main__":
    print(f"components loaded: {load_components_to_database()}")