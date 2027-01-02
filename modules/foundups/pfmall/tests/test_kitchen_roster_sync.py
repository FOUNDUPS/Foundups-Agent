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

    original = deepcopy(current)
    # A shorter identity roster is never implicit approval to delete people.
    long = deepcopy(current)
    for n in range(40):
        row = deepcopy(long["Roster"]["values"][1])
        row[1] = f"removed-{n}"
        long["Roster"]["values"].append(row)
    long["Read me"]["values"][1][1] = sync.projection_digest(
        {k: long[k]["values"] for k in sync.TABLES})
    with pytest.raises(ValueError, match="Identity removal"):
        sync._batch(target, long)

    # A digest-bound derived queue can shrink without removing identities.
    for name in ("Priorities", "Text orders"):
        table = current[name]["values"]
        table.extend([[f"stale-{n}"] for n in range(40)])
    current["Read me"]["values"][1][1] = sync.projection_digest(
        {k: current[k]["values"] for k in sync.TABLES})
    replay = deepcopy(current)
    for op in sync._batch(target, current):
        if "updateCells" not in op:
            continue
        update = op["updateCells"]
        area = update["range"]
        name = next(k for k in current if current[k]["id"] == area["sheetId"])
        values = replay[name]["values"]
        assert update["fields"] == "userEnteredValue"
        assert area["endRowIndex"] == len(update["rows"])
        assert area["endColumnIndex"] == len(values[0])
        if name == "Read me":
            assert area["endRowIndex"] == 12
        else:
            assert area["endRowIndex"] == len(values)
        for pos, entry in enumerate(update["rows"]):
            assert len(entry["values"]) == area["endColumnIndex"]
            values[pos] = [next(iter(cell["userEnteredValue"].values()))
                           if cell else "" for cell in entry["values"]]
        while values and not any(values[-1]):
            values.pop()
    assert replay["Read me"]["values"][12:] == links
    assert sync.plan(target, replay) == []
    assert sync._batch(target, replay) == []

    pins = capture("1")
    body = sync.roster_version(pins, capture("1"), current, files)
    assert json.loads(body)["views"]["Read me"][12:] == links
    lease = ("pointer", "r1", "gen1", None)
    staged = ("snapshot", "v1")

    class Store:
        state = lease
        outcome = "lost"
        writes = 0

        def capture(self):
            return capture("1"), current, files

        def private_snapshot(self, artifact):
            return True, "v1", body

        def private_pointer(self, doc):
            return self.state

        def replace_pointer(self, doc, rev, gen, old_pointer, new_pointer):
            assert (doc, rev, gen, old_pointer) == self.state
            if self.outcome == "crash":
                raise TimeoutError
            if self.outcome == "race":
                self.state = (doc, "r2", gen, ("other", "v1", "b" * 64))
                raise TimeoutError
            self.state = (doc, "r2", gen, new_pointer)
            self.writes += 1
            raise TimeoutError

    assert json.loads(body)["views"]["Priorities"] == target["Priorities"]
    assert json.loads(body)["views"]["Text orders"] == target["Text orders"]
    marker = '"roster_publication":{"generation":"gen1","snapshot":null}'
    winner = (*staged, sha256(body).hexdigest())
    for bad in (["a", "v", "a"*64], ("a",), ("pointer", "v", "a"*64),
                (" a", "v", "a"*64), ("a", "v ", "a"*64),
                *(("a", "v", d) for d in ("Z"*64, "A"*64, "0"*63, "a"*64+"\n", None))):
        with pytest.raises(ValueError):
            sync.pointer_request(lease, bad, "tab", 1, marker)
        with pytest.raises(ValueError):
            sync.pointer_request((*lease[:3], bad), winner, "tab", 1, marker)
    for bad in (list(lease), lease[:3], ("pointer", "r1", "gen1 ", None)):
        with pytest.raises(ValueError):
            sync.pointer_request(bad, winner, "tab", 1, marker)
    request = sync.pointer_request(lease, winner, "tab", 1, "\U0001f600" + marker)
    assert request["write_control"] == {"requiredRevisionId": "r1"}
    assert request["requests"][1]["insertText"]["location"]["index"] == 3
    with pytest.raises(ValueError):
        sync.pointer_request(lease, winner, "tab", 1, marker + marker)

    host = Store()
    for outcome in ("crash", "race"):
        host.outcome = outcome
        with pytest.raises(ValueError, match="uncertain"):
            sync.publish_version(host, lease, pins, staged)
    host.state = ("pointer", "r3", "retired", None)
    with pytest.raises(ValueError, match="Stale"):
        sync.publish_version(host, lease, pins, staged)
    host = Store()
    with pytest.raises(ValueError, match="Snapshot"):
        sync.publish_version(host, lease, pins, ("snapshot", "v2"))
    assert sync.publish_version(host, lease, pins, staged) == "verified"
    assert sync.publish_version(host, lease, pins, staged) == "unchanged"
    assert host.writes == 1

    from modules.foundups.pfmall.roster_docs_host import DocsRosterHost

    class Connector:
        writes = 0
        revision = "r1"
        shared = False
        content = body
        line = '- {"id":"order","status":"OPEN","sync_versions_1230":{"state":"CLAIMED",' + (
            '"claimant":"worker","generation":"gen1"},' + marker + '}')

        def get_file_metadata(self, fileId, fields):
            return {"id": fileId, "shared": self.shared, "drive_id": None,
                    "mime_type": "application/vnd.google-apps.document",
                    "permissions": [{"role": "owner", "type": "user", "emailAddress": "owner"}]}

        def get_document(self, document_id):
            root = document_id == "pointer"
            text = self.line if root else self.content.decode()
            tabs = self.layout if root else {"t.0": [text]}
            result = []
            for tab_id, lines in tabs.items():
                elements = []
                pos = 1
                for value in lines:
                    paragraph = (text if value is None else value) + "\n"
                    elements.append({"startIndex": pos, "paragraph": {"elements": [
                        {"textRun": {"content": paragraph}}]}})
                    pos += len(paragraph.encode("utf-16-le")) // 2
                result.append({"tabId": tab_id, "body": {"content": elements}})
            return {"documentId": document_id, "revisionId": self.revision if root else "v1",
                    "tabs": result}

        layout = {"t.0": [sync.START, None, sync.END]}

        def batch_update_document(self, document_id, write_control, requests):
            assert document_id == "pointer"
            assert write_control["requiredRevisionId"] == self.revision
            area = requests[0]["deleteContentRange"]["range"]
            assert area["tabId"] == "t.0"
            offset = len(sync.START) + 2
            self.line = (self.line[:area["startIndex"]-offset] + requests[1]["insertText"]["text"]
                         + self.line[area["endIndex"]-offset:])
            self.writes += 1
            self.revision = "r2"
            raise TimeoutError

    api = Connector()
    native = DocsRosterHost(api, host.capture, "owner", "pointer", "order", "worker",
                            ("snapshot", "menu.xlsx", "derived"), pins, canonical_tab="t.0")
    start, end = sync.START, sync.END
    for layout in (
        {"t.0": [None]}, {"t.0": [start, None]}, {"t.0": [None, end]},
        {"t.0": [end, None, start]}, {"t.0": [start, end, None]},
        {"t.0": [None, start, end]}, {"t.0": [start, None, end, None]},
        {"t.0": [start, None, None, end]}, {"t.0": [start, start, None, end]},
        {"t.0": [start, None, end, end]}, {"t.0": [start, None, end, start, end]},
        {"t.0": [start + "!", None, end]}, {"t.0": [start, None, " " + end]},
        {"other": [start, None, end]}, {"t.0": [start, end], "other": [None]},
        {"t.0": [start, None, end], "other": [None]},
    ):
        api.layout = layout
        with pytest.raises(ValueError):
            native.private_pointer("pointer")
    api.layout = Connector.layout
    for old_value, replacement in (("CLAIMED", "RELEASED"), ("worker", "other"),
                                   ("gen1", "gen2"), ("OPEN", "ARCHIVED"), ("OPEN", "DONE")):
        api.line = Connector.line.replace(old_value, replacement, 1)
        with pytest.raises(ValueError):
            native.private_pointer("pointer")
    api.line = Connector.line
    for mode in (True, False):
        for alias in ("menu.xlsx", "derived"):
            with pytest.raises(ValueError, match="separate"):
                native.refresh(lease, pins, (alias, "v1"), dry_run=mode)
    assert api.writes == 0
    assert native.refresh(lease, pins, staged) == "dry-run"
    api.shared = True
    with pytest.raises(ValueError):
        native.refresh(lease, pins, staged, dry_run=False)
    api.shared = False
    api.line = Connector.line.replace("roster_publication", "absent")
    with pytest.raises(ValueError, match="marker"):
        native.refresh(lease, pins, staged, dry_run=False)
    api.line = Connector.line
    with pytest.raises(ValueError):
        native.refresh(lease, capture("stale"), staged, dry_run=False)
    assert api.writes == 0
    assert native.refresh(lease, pins, staged, dry_run=False) == "verified"
    latest = native.private_pointer("pointer")
    assert native.refresh(latest, pins, staged, dry_run=False) == "unchanged"
    for mode in (True, False):
        with pytest.raises(ValueError, match="separate"):
            native.refresh(latest, pins, ("menu.xlsx", "v1"), dry_run=mode)
    api.content = b"changed"
    with pytest.raises(ValueError):
        native.private_pointer("pointer")
    assert api.writes == 1

    current = original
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
