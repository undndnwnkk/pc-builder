import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

from pydantic import ValidationError

from pc_builder.models import (
    CPU,
    GPU,
    PSU,
    RAM,
    SSD,
    Case,
    Component,
    Cooler,
    Headset,
    Keyboard,
    Monitor,
    Motherboard,
    Mouse,
)

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "catalog.json"

MODELS: dict[str, type[Component]] = {
    "cpus": CPU,
    "motherboards": Motherboard,
    "rams": RAM,
    "gpus": GPU,
    "psus": PSU,
    "cases": Case,
    "coolers": Cooler,
    "ssds": SSD,
    "monitors": Monitor,
    "keyboards": Keyboard,
    "mice": Mouse,
    "headsets": Headset,
}


class CatalogError(Exception):
    """No file or incorrect json"""


class LoadError(NamedTuple):
    category: str
    index: int | None  # None: the error concerns the whole category
    name: str | None
    field: str
    message: str

    def __str__(self) -> str:
        if self.index is None:
            return f"{self.category}: {self.message}"
        name = self.name if self.name is not None else "<without name>"
        return f"{self.category}[{self.index}] {name!r}: {self.field}: {self.message}"


@dataclass
class Catalog:
    components: dict[str, list[Component]] = field(default_factory=dict)
    errors: list[LoadError] = field(default_factory=list)
    unknown_categories: list[str] = field(default_factory=list)
    total: int = 0

    @property
    def loaded(self) -> int:
        return sum(len(items) for items in self.components.values())


def _item_name(item: Any) -> str | None:
    if isinstance(item, dict):
        name = item.get("name")
        if isinstance(name, str):
            return name
    return None


def load_catalog(path: Path = DEFAULT_CATALOG_PATH) -> Catalog:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise CatalogError(f"catalog file not found: {path}") from e
    except OSError as e:
        raise CatalogError(f"cannot read catalog file {path}: {e.strerror or e}") from e
    except UnicodeDecodeError as e:
        raise CatalogError(f"catalog file is not valid UTF-8: {path}: {e}") from e
    except json.JSONDecodeError as e:
        raise CatalogError(f"invalid json in {path}: {e}") from e

    if not isinstance(raw, dict):
        raise CatalogError(f"catalog root must be an object, got {type(raw).__name__}")

    catalog = Catalog()

    for category, items in raw.items():
        model = MODELS.get(category)
        if model is None:
            catalog.unknown_categories.append(category)
            continue

        if not isinstance(items, list):
            catalog.errors.append(
                LoadError(
                    category,
                    None,
                    None,
                    "<category>",
                    f"category must be a list, got {type(items).__name__}",
                )
            )
            continue

        loaded: list[Component] = []
        catalog.components[category] = loaded

        for index, item in enumerate(items):
            catalog.total += 1
            try:
                loaded.append(model.model_validate(item))
            except ValidationError as e:
                name = _item_name(item)
                for err in e.errors():
                    loc = ".".join(str(part) for part in err["loc"]) or "<record>"
                    catalog.errors.append(LoadError(category, index, name, loc, err["msg"]))

    return catalog

def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CATALOG_PATH
    try:
        catalog = load_catalog(path)
    except CatalogError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    for category in catalog.unknown_categories:
        print(f"WARN: unknown category: {category}", file=sys.stderr)

    for category, items in catalog.components.items():
        print(f"{category}: {len(items)}")
        for item in items:
            print(f"  - {item.id}: {item.name}")

    if catalog.errors:
        print("\nERRORS:")
        for err in catalog.errors:
            print(f"  {err}")

    print(f"\nLoaded {catalog.loaded} of {catalog.total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
