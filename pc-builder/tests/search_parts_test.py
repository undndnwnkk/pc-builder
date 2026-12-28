import pytest

from pc_builder.tools import search_parts
from pc_builder.models import PSU, PSUFormFactor
from pc_builder.validator import Catalog
from pc_builder.repository import InMemoryRepo

def _create_psu(price: int) -> PSU:
    return PSU(id="psushka", name="abcde", price=price, description="test psu", wattage_w=20, form_factor=PSUFormFactor.ATX)

def _create_catalog(*prices: int) -> InMemoryRepo:
    return InMemoryRepo(catalog=Catalog(components={"psus": [_create_psu(p) for p in prices]}))

def test_search_parts_range() -> None:
    result = search_parts(_create_catalog(300, 900), "psus", 600)
    assert [c.price for c in result["items"]] == [300]

def test_search_parts_smaller() -> None:
    result = search_parts(_create_catalog(600), "psus", 600)
    assert [c.price for c in result["items"]] == [600]

def test_search_parts_first_cheap() -> None:
    result = search_parts(_create_catalog(501, 200, 399), "psus", 600)
    assert [c.price for c in result["items"]] == [200, 399, 501]

def test_search_parts_invalid_category() -> None:
    with pytest.raises(ValueError):
        search_parts(_create_catalog(100), "abcde", 400)

def test_search_parts_empty_category() -> None:
    assert search_parts(_create_catalog(100, 200), "cpus", 500)["items"] == []

def test_search_parts_limit() -> None:
    result = search_parts(_create_catalog(500, 100, 300, 200, 400), "psus", limit=2)
    assert [c.price for c in result["items"]] == [100, 200]
    assert result["total"] == 5, "total must count all matches, not only returned ones"

def test_search_parts_first_expensive() -> None:
    result = search_parts(_create_catalog(200, 501, 399), "psus", 600, order="expensive")
    assert [c.price for c in result["items"]] == [501, 399, 200]
