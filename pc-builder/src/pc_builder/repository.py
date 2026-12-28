from typing import Protocol

from pc_builder.validator import Catalog
from pc_builder.models import Component

class PartsRepo(Protocol):
    def find(self, category: str, max_price: int | None, order: str, limit: int) -> tuple[list[Component], int]:
        ...
    def get(self, category: str, id: str) -> Component:
        ...
    def get_many(self, ids: list[str]) -> list[Component]:
        """Returns each found component once; repeated and unknown ids are up to the caller."""
        ...

class InMemoryRepo(PartsRepo):
    def __init__(self, catalog: Catalog):
        self._catalog = catalog

    def find(self, category: str, max_price: int | None, order: str, limit: int) -> tuple[list[Component], int]:
        comps = self._catalog.components.get(category, [])
        res = [p for p in comps if max_price is None or p.price <= max_price]
        total = len(res)
        res = sorted(res, key=lambda x: x.price, reverse=False if order == "cheap" else True)
        return res[:limit], total

    def get(self, category: str, id: str) -> Component:
        cat = self._catalog.components.get(category, [])
        for component in cat:
            if component.id == id:
                return component
        raise ValueError(f"component not found. id: {id}")

    def get_many(self, ids: list[str]) -> list[Component]:
        return [component for components in self._catalog.components.values() for component in components if component.id in ids]
