import json
from pathlib import Path

import pytest

from modules.foundups.agent.src.foundup_manifest_validator import validate_manifest
from ..src.care_scheduler import rota
from ..src.coop_mesh import Coop, inventory, price_cents
from ..src.unit_economics import Costs, ledger

COSTS = Costs(400, 200, 600, 200, 50)


def test_pool_and_carry():
    assert inventory([Coop("A", 3, 17), Coop("B", 1, 8)]) == (2, 1)
    with pytest.raises(ValueError):
        inventory([Coop("A", 3, 15), Coop("A", 2, 12)])


@pytest.mark.parametrize("hens", [0, 4, True, 1.5])
def test_invalid_flock(hens):
    with pytest.raises(ValueError):
        Coop("A", hens, 12)


def test_host_charge_and_five_cost_lines():
    assert price_cents(501, host=True) == 251
    assert ledger(3, 2, 1, 600, COSTS) == {
        "cartons": 3, "revenue_cents": 1500, "total_cents": 1450,
        "cost_per_carton_cents": 484, "margin_cents": 50,
    }


def test_empty_and_overbooked():
    assert ledger(3, 0, 0, 600, COSTS)["cost_per_carton_cents"] is None
    with pytest.raises(ValueError):
        ledger(3, 3, 1, 600, COSTS)
    with pytest.raises(ValueError):
        ledger(3, 1, 1, 600, Costs(1, 0, -1, 0, 0))


def test_rotation():
    crews = ["A", "B", "C"]
    assert rota(crews, 0) == {"feed": "A", "clean": "B", "deliver": "C"}
    assert rota(crews, 1)["deliver"] == "A"
    with pytest.raises(ValueError):
        rota([], 0)


def test_registry_and_manifest():
    root = Path(__file__).resolve().parents[1]
    registry = json.loads((root.parent / "foundup_registry.json").read_text(encoding="utf-8"))
    entries = [e for e in registry["entities"] if e["foundup_id"] == "cc_chicken"]
    assert len(entries) == 1 and entries[0]["public_surface_status"] == "hidden"
    path = root / "foundup_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["foundup_id"] == "cc_chicken"
    result = validate_manifest(manifest, manifest_path=entries[0]["manifest_path"])
    assert result.ok, result.errors
