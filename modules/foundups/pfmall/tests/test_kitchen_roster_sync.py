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
    with pytest.raises(ValueError, match="atomic revision"):
        sync.plan(result, current)
    batch = sync._batch(result, current)
    assert batch[1]["updateCells"]["rows"][1]["values"][0]["userEnteredValue"] == {"stringValue": "=1+2"}
    current["Roster"]["values"].append(["Former", "removed"])
    with pytest.raises(ValueError):
        sync.plan(result, current)


@pytest.mark.parametrize("bad", [None, 1, False, [], {}])
def test_non_string_inputs(bad):
    import json

    for field in ("id", "status", "wsp15"):
        with pytest.raises(ValueError):
            queue("- " + json.dumps({"id": "A", "status": "OPEN", field: bad}))
    for fn, arg in [(sync.reference, bad), (sync.index, [{"foundup_id": bad}]),
                    (sync.read_orders, bad)]:
        with pytest.raises(ValueError):
            fn(arg)
    with pytest.raises(ValueError):
        sync.project([(3, "x", "")], [(3, "x", bad, "", "", "")],
                     *([[{"foundup_id": "x"}]] * 3), queue("A | OPEN"))


def test_pinned_replay_and_serialized_fixture(monkeypatch):
    import json
    from copy import deepcopy
    from hashlib import sha256
    from threading import Lock
    from concurrent.futures import ThreadPoolExecutor

    # Only replace XLSX decoding. Use the real join, pin comparison and range planner.
    monkeypatch.setattr(sync, "read_columns", lambda data, *_: json.loads(data))
    rows = [{"foundup_id": "x"}]
    files = {key: json.dumps(value).encode() for key, value in {
        "menu.xlsx": [[3, "x", "A"]],
        "review.xlsx": [[3, "x", "Example", "idea", "", "A"]],
        "registry.json": {"entities": rows}, "member.json": rows,
        "public.json": {"entities": rows}}.items()}
    files["orders.txt"] = (sync.START + "\nA | OPEN\n" + sync.END).encode()
    old = sync._project_files(files)
    current = {k: {"id": i, "values": deepcopy(v)}
               for i, (k, v) in enumerate(sync.managed_views(old).items())}
    links = [[], ["Source", "opaque"], ["Keep", "other", "", "extra"]]
    current["Read me"]["values"].extend(deepcopy(links))
    files["orders.txt"] = files["orders.txt"].replace(b"OPEN", b"VERIFY")
    target = sync._project_files(files)

    def capture(revision):
        pins = {k: {"id": k, "revision": "v1", "sha256": sha256(v).hexdigest()}
                for k, v in files.items()}
        pins["destination"] = {
            "id": "derived", "revision": revision, "owner_only": True,
            "tabs": {k: v["id"] for k, v in current.items()},
            "sha256": sha256(json.dumps(current, sort_keys=True).encode()).hexdigest()}
        return pins

    before = capture("1")
    assert sync.guarded_replay(before, capture("1"), current, files) > 0
    for name in before:
        for field in ("revision", "id"):
            drift = deepcopy(before)
            drift[name][field] = "wrong"
            with pytest.raises(ValueError):
                sync.guarded_replay(before, drift, current, files)
    with pytest.raises(ValueError):
        sync.guarded_replay(before, before, current, dict(files, **{"menu.xlsx": b"changed"}))
    for field, value in [("owner_only", False), ("tabs", {}), ("revision", "")]:
        invalid = deepcopy(before)
        invalid["destination"][field] = value
        with pytest.raises(ValueError):
            sync.guarded_replay(invalid, deepcopy(invalid), current, files)
    edited = deepcopy(current)
    edited["Read me"]["values"][0][1] = "manual"
    with pytest.raises(ValueError):
        sync.guarded_replay(before, before, edited, files)
    with pytest.raises(ValueError, match="atomic revision"):
        sync.plan(target, current)

    # Fictional single-process transactional store. No live Sheets writer.
    gate = Lock()
    revision = "1"

    def attempt():
        nonlocal revision
        with gate:
            if revision != before["destination"]["revision"]:
                return False
            count = sync.guarded_replay(before, capture(revision), current, files)
            requests = sync._batch(target, current)
            assert count == len(requests)
            staged = deepcopy(current)
            for request in requests:
                if "updateCells" not in request:
                    continue
                update = request["updateCells"]
                area = update["range"]
                name = next(k for k, v in staged.items() if v["id"] == area["sheetId"])
                if name == "Read me":
                    assert area["endRowIndex"] == 12 and area["endColumnIndex"] == 3
                assert area["startRowIndex"] == area["startColumnIndex"] == 0
                assert update["fields"] == "userEnteredValue"
                staged[name]["values"][:area["endRowIndex"]] = [
                    [next(iter(cell["userEnteredValue"].values())) for cell in row["values"]]
                    for row in update["rows"]]
            current.update(staged)
            revision = "2"
            return True

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _: attempt(), range(2))) == [False, True]
    assert current["Read me"]["values"][12:] == links
    assert sync.guarded_replay(capture("2"), capture("2"), current, files) == 0
    assert sync.plan(target, current) == []
