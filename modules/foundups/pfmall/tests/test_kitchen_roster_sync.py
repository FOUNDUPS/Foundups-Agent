"""Synthetic private synchronization fixtures."""
import pytest

from modules.foundups.pfmall import kitchen_roster_sync as sync


def queue(lines):
    return sync.read_orders(sync.START + "\n" + lines + "\n" + sync.END + "\nIGNORED")


def test_mixed_orders_preserve_claims_and_recorded_priority():
    orders = queue('- {"id":"A","status":"CLAIMED:worker","wsp15":"P1","mps":16}\n'
                   'B | VERIFY | P1/MPS14 | previous OPEN\nC | P0 MPS17 CLAIMED | VERIFY')
    assert orders["A"] == ("CLAIMED", "JSON", 16, "P1", "P0")
    assert orders["B"] == ("VERIFY", "Text", 14, "P1", "P1")
    assert orders["C"][0] == "CLAIMED"


@pytest.mark.parametrize("line", ["", "unknown", "A | OPEN | x\nA | VERIFY | x",
                                   "A | OPEN CLAIMED", "A | OPEN P0/MPS21",
                                   '- {"id":"A","status":"OPEN","mps":true}'])
def test_invalid_queue_fails_closed(line):
    with pytest.raises(ValueError):
        queue(line)


def test_truncated():
    with pytest.raises(ValueError):
        sync.read_orders(sync.START + "\nA | OPEN")


def test_union_preserves_parent_and_detects_stale_and_conflicting_references():
    menu = [(3, "storytime", "old"), (4, "kids_episodes", "A"), (5, "idea", "gone")]
    review = [(3, "kids_episodes", "Child", "venture", "", "A"),
              (4, "new", "New", "idea", "", "")]
    reg = [{"foundup_id": "kids_episodes", "parent_foundup_id": "parent"}]
    view = sync.project(menu, review, reg, reg, [{"foundup_id": "orphan"}],
                        queue("A | OPEN P1/MPS16"))
    items = {r[1]: r for r in view["Roster"][1:]}
    assert set(items) == {"kids_episodes", "new", "idea", "orphan"}
    assert items["kids_episodes"][2] == "3, 4"
    assert items["kids_episodes"][12] == "parent"
    assert items["kids_episodes"][-1] == "Conflict"
    assert items["idea"][-1] == "Stale"
    assert items["new"][-1] == "No reference"
    assert "Reconcile portfolio" in items["orphan"][7]
    assert view["Priorities"][1][3:5] == ["P1", "P0"]


def test_ambiguous_catalog_rejected():
    with pytest.raises(ValueError):
        sync.index([{"foundup_id": "x"}] * 2)


def test_batch_is_bounded_literal_and_idempotent():
    reg = [{"foundup_id": "x"}]
    result = sync.project([(3, "x", "A")], [(3, "x", "=1+2", "idea", "", "A")],
                          reg, reg, reg, queue("A | OPEN"))
    result["digest"] = sync.projection_digest(result)
    current = {k: {"id": i, "values": rows} for i, (k, rows) in
               enumerate(sync.managed_views(result).items())}
    assert sync.plan(result, current) == []
    current["Roster"]["values"] = [sync.HEADER]
    with pytest.raises(ValueError, match="outside sync"):
        sync.plan(result, current)
    current["Read me"]["values"][1][1] = sync.projection_digest(
        {k: current[k]["values"] for k in sync.TABLES})
    batch = sync.plan(result, current)
    assert batch[1]["updateCells"]["rows"][1]["values"][0]["userEnteredValue"] == {"stringValue": "=1+2"}
    current["Roster"]["values"].append(["Former", "removed"])
    with pytest.raises(ValueError):
        sync.plan(result, current)
