from pc_builder.models import Component
from pc_builder.validator import Catalog, MODELS

def search_parts(catalog: Catalog, category: str, max_price: int = None) -> list[Component]:
    if category not in MODELS:
        raise ValueError(f"unknown category {category}. available: {" ".join(MODELS)}")
    comps = catalog.components.get(category, [])
    res = sorted([p for p in comps if max_price is None or p.price <= max_price], key=lambda x: x.price)
    return res