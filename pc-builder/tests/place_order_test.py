from pc_builder.tools import place_order
from pc_builder.models import PSU, PSUFormFactor
from pc_builder.validator import Catalog
from pc_builder.repository import InMemoryRepo

def _create_repo() -> InMemoryRepo:
    return InMemoryRepo(Catalog(components={
        "psus": [PSU(id="psu", name="test psu", price=100, description="test", wattage_w=650, form_factor=PSUFormFactor.ATX)],
    }))

def test_place_order_same_call_id() -> None:
    first = place_order(_create_repo(), "toolu_1", ["psu", "psu"])
    second = place_order(_create_repo(), "toolu_1", ["psu", "psu"])
    assert first["total_price"] == 200
    assert first == second, "a repeated call must return the same order"

def test_place_order_different_call_ids() -> None:
    first = place_order(_create_repo(), "toolu_1", ["psu"])
    second = place_order(_create_repo(), "toolu_2", ["psu"])
    assert first["order_id"] != second["order_id"], "separate calls must create separate orders"
