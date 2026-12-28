import pytest

from pc_builder.tools import calculate_total
from pc_builder.models import PSU, Monitor, PanelType, PSUFormFactor, Resolution
from pc_builder.validator import Catalog
from pc_builder.repository import InMemoryRepo

def _create_repo() -> InMemoryRepo:
    return InMemoryRepo(Catalog(components={
        "psus": [PSU(id="psu", name="test psu", price=100, description="test", wattage_w=650, form_factor=PSUFormFactor.ATX)],
        "monitors": [Monitor(id="monitor", name="test monitor", price=300, description="test", size_inch=27, resolution=Resolution.QHD, refresh_rate_hz=165, panel=PanelType.IPS)],
    }))

def test_calculate_total_different_categories() -> None:
    assert calculate_total(_create_repo(), ["monitor", "psu"]) == {
        "items": [
            {"id": "monitor", "name": "test monitor", "price": 300},
            {"id": "psu", "name": "test psu", "price": 100},
        ],
        "total_price": 400
    }

def test_calculate_total_repeated_id() -> None:
    res = calculate_total(_create_repo(), ["monitor", "psu", "monitor"])
    assert [item["id"] for item in res["items"]] == ["monitor", "psu", "monitor"]
    assert res["total_price"] == 700, "the second monitor must be counted too"

def test_calculate_total_unknown_id() -> None:
    with pytest.raises(ValueError, match="no-such-id"):
        calculate_total(_create_repo(), ["psu", "no-such-id"])

def test_calculate_total_empty_ids() -> None:
    with pytest.raises(ValueError, match="empty"):
        calculate_total(_create_repo(), [])
