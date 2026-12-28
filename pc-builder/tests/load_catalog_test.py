import json
from pathlib import Path

from pc_builder.validator import load_catalog

def _create_ssd(id: str, capacity_gb: int) -> dict:
    return {"id": id, "name": id, "price": 50, "description": "test ssd", "capacity_gb": capacity_gb, "form_factor": "M.2", "read_speed_mb_s": 5000}

def test_load_catalog_skips_broken_record(tmp_path: Path) -> None:
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps({"ssds": [_create_ssd("ssd-first", 500), _create_ssd("ssd-broken", 0), _create_ssd("ssd-last", 1000)]}), encoding="utf-8")

    catalog = load_catalog(path)

    assert [c.id for c in catalog.components["ssds"]] == ["ssd-first", "ssd-last"]
    assert catalog.total == 3
    assert catalog.loaded == 2
    assert [(e.category, e.index, e.name, e.field) for e in catalog.errors] == [("ssds", 1, "ssd-broken", "capacity_gb")]

def test_load_catalog_default_has_no_errors() -> None:
    catalog = load_catalog()
    ids = [c.id for components in catalog.components.values() for c in components]
    assert catalog.errors == []
    assert catalog.unknown_categories == []
    assert len(ids) == len(set(ids)), "ids must be unique across all categories"
