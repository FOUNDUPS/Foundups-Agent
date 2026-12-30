"""Build private Kitchen projections. No network, publication or order mutation."""
import json
from functools import wraps
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
import re
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from modules.foundups.public_catalog_projector.src.projector import is_public_catalog_eligible
from .fractal_tile_graph import wsp15_priority_band
from .score_overlay import DEFAULT_EXPLICIT_ALIASES
from .score_roster_check import KEY, read_columns

START = "=== ACTIVE 0102 TICKET QUEUE START ==="
END = "=== ACTIVE 0102 TICKET QUEUE END ==="
STATES = {"OPEN", "CLAIMED", "VERIFY", "BLOCKED"}
ORDER = re.compile(r"[A-Za-z0-9_-]+")
HEADER = ["Project","Review key","Menu row","Registry","Member","Public","Order state","Next check","Source order ID","Format","Order MPS","Priority","Parent or relationship","Type","Mall status","Portfolio status","Review row","Original Menu key"]
HEADER += ["Derived band", "Menu order ID", "Link check"]


def _checked(fn):
    @wraps(fn)
    def validate(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (TypeError, AttributeError, KeyError, IndexError, BadZipFile, ParseError) as exc:
            raise ValueError("Malformed roster input") from exc
    return validate


def _strings(*fields):
    if any(type(field) is not str for field in fields):
        raise ValueError("Expected literal string")


@_checked
def read_orders(text):
    _strings(text)
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError("Expected one complete active queue")
    result = {}
    for line in text.split(START)[1].split(END)[0].splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("- {"):
            row = json.loads(line[2:])
            _strings(row["id"], row["status"], row.get("wsp15", ""))
            key = row["id"]
            state = row["status"].split(":", 1)[0]
            score, label, kind = row.get("mps"), row.get("wsp15") or "", "JSON"
        else:
            parts = [s.strip() for s in line.split("|")]
            if len(parts) < 2:
                raise ValueError("Unknown queue format")
            key, meta = parts[:2]
            if len(parts) > 2 and parts[2].startswith("P") and "MPS" in parts[2]:
                meta += " " + parts[2]
            states = STATES.intersection(meta.split())
            if len(states) != 1:
                raise ValueError("Ambiguous order state")
            state = states.pop()
            rating = re.search(r"\bMPS\s*(\d+)\b", meta)
            priority = re.search(r"\bP[0-4]\b", meta)
            score = int(rating[1]) if rating else None
            label, kind = priority[0] if priority else "", "Text"
        if key in result or not ORDER.fullmatch(key) or state not in STATES:
            raise ValueError("Invalid or duplicate active order")
        if score is not None and (type(score) is not int or not 4 <= score <= 20):
            raise ValueError("Invalid order MPS")
        band = wsp15_priority_band(score) if score else ""
        result[key] = (state, kind, score or "", label, band)
    if not result:
        raise ValueError("Empty active queue")
    return result


@_checked
def index(rows):
    result = {}
    for row in rows:
        key = row["foundup_id"]
        _strings(key)
        for field in ("display_name", "parent_foundup_id", "entity_type", "mall_entry_status", "portfolio_status"):
            if row.get(field) is not None:
                _strings(row[field])
        if not KEY.fullmatch(key) or key in result:
            raise ValueError("Invalid or duplicate source identity")
        result[key] = row
    if not result:
        raise ValueError("Empty catalog")
    return result


@_checked
def reference(value):
    _strings(value)
    if value in ("", "No standalone work"):
        return ""
    if not value or not ORDER.fullmatch(value):
        raise ValueError("Invalid work reference")
    return value


@_checked
def project(menu, review, registry, member, public, orders):
    """Join by explicit key only. Retain source row coordinates and unmatched inputs."""
    reg, cards, portfolio = map(index, (registry, member, public))
    aliases = DEFAULT_EXPLICIT_ALIASES
    if set(reg).intersection(aliases):
        raise ValueError("Canonical identity conflicts with an alias")
    sources = defaultdict(list)
    seen = set()
    for number, raw, order in menu:
        _strings(raw, order)
        if not raw or not KEY.fullmatch(raw) or raw in seen:
            raise ValueError("Invalid or duplicate Menu key")
        seen.add(raw)
        sources[aliases.get(raw, raw)].append((number, raw, reference(order)))
    ranked = {}
    for number, raw, name, entity_type, relationship, order in review:
        _strings(raw, name, entity_type, relationship, order)
        key = aliases.get(raw, raw)
        if not key or not KEY.fullmatch(key) or key in ranked or not name:
            raise ValueError("Invalid or duplicate review identity")
        ranked[key] = (number, name, entity_type, relationship, reference(order))
    if not ranked or not sources:
        raise ValueError("Empty worksheet")
    roster = [HEADER]
    keys = set(ranked) | set(reg) | set(sources) | set(cards) | set(portfolio)
    for key in list(ranked) + sorted(keys - set(ranked)):
        row, name, kind, relation, order = ranked.get(key, ("", "", "", "", ""))
        entity = reg.get(key, {})
        matches = sources.get(key, [])
        ids = sorted({r[2] for r in matches if r[2]})
        if not order and len(ids) == 1:
            order = ids[0]
        check = "Conflict" if set(ids) - {order} else "Exact" if order in orders else (
            "Stale" if order else "No reference")
        state, fmt, score, priority, band = orders.get(order, ("Unlinked", "", "", "", ""))
        actions = []
        if not row:
            actions.append("Review new identity")
        if not matches:
            actions.append("Check Menu intake")
        if check != "Exact":
            actions.append("Verify work reference")
        if not entity:
            actions.append("Check admission" if key in cards or key in portfolio else "Private review")
        if bool(entity and is_public_catalog_eligible(entity)) != (key in portfolio):
            actions.append("Reconcile portfolio")
        if band and band != priority:
            actions.append("Verify priority override")
        roster.append([
            entity.get("display_name") or name or key, key,
            ", ".join(str(r[0]) for r in matches) or "Missing",
            *("Yes" if key in src else "No" for src in (reg, cards, portfolio)),
            state, " / ".join(actions) or "Preserve current gates", order, fmt, score, priority,
            entity.get("parent_foundup_id") or relation or "", entity.get("entity_type") or kind or "",
            entity.get("mall_entry_status", "Unregistered"), entity.get("portfolio_status", ""),
            row, ", ".join(r[1] for r in matches), band, ", ".join(ids), check,
        ])
    priorities = [["Active order", "Status", "MPS", "Recorded", "WSP 15", "Action"]]
    legacy = [["Active order", "State", "MPS", "Scope"]]
    counts = Counter()
    for key, (state, fmt, score, label, band) in orders.items():
        counts[state] += 1
        if fmt == "Text":
            legacy.append([key, state, score, "Read full order before dispatch"])
        if band and label != band:
            priorities.append([key, state, score, label, band, "Check override before reranking"])
    return {"Roster": roster, "Priorities": priorities, "Text orders": legacy,
            "counts": dict(counts)}


@_checked
def snapshot(directory):
    files = {name: (directory / name).read_bytes() for name in (
        "menu.xlsx", "review.xlsx", "registry.json", "member.json", "public.json", "orders.txt")}
    return _project_files(files)


@_checked
def _project_files(files):
    result = project(
        read_columns(files["menu.xlsx"], "Menu", ("Key", "Kitchen order")),
        read_columns(files["review.xlsx"], "Ranked review",
                     ("Review key", "Project", "Type", "Relationship", "Order")),
        json.loads(files["registry.json"])["entities"], json.loads(files["member.json"]),
        json.loads(files["public.json"])["entities"], read_orders(files["orders.txt"].decode("utf-8")))
    result["digest"] = projection_digest(result)
    return result


TABLES = ("Roster", "Priorities", "Text orders")


@_checked
def projection_digest(tables):
    normalized = {}
    for name in TABLES:
        rows = tables[name]
        width = len(rows[0])
        normalized[name] = [[str(c) for c in r] + [""] * (width - len(r)) for r in rows]
    return sha256(json.dumps(normalized, sort_keys=True).encode()).hexdigest()


@_checked
def managed_views(result):
    roster = result["Roster"][1:]
    counts = result["counts"]
    links = Counter(r[-1] for r in roster)
    summary = [
        ["Private Kitchen roster", "Count", "Scope and controls"],
        ["Projection digest", result["digest"], "Check live claims before dispatch. Source links below."],
        ["Distinct identities", len(roster), "Includes private proposals, tools and infrastructure."],
        ["Menu identities", sum(r[2] != "Missing" for r in roster), "Aliases retain both row numbers."],
        ["Missing from Menu", sum(r[2] == "Missing" for r in roster), "Review intake before source edits."],
        ["Registry", sum(r[3] == "Yes" for r in roster), "Confirmed by canonical ID."],
        ["Legacy member cards", sum(r[4] == "Yes" for r in roster), "Membership does not imply public release."],
        ["Public portfolio", sum(r[5] == "Yes" for r in roster), "Filter Next check for portfolio drift."],
        ["Exact order links", links["Exact"], "Includes shared orders. Read the active row for authority."],
        ["Needs review", len(roster) - links["Exact"],
         " / ".join(f"{k} {links[k]}" for k in ("Stale", "Conflict", "No reference"))],
        ["Active queue", sum(counts.values()), " / ".join(f"{k} {counts.get(k, 0)}" for k in sorted(STATES))],
        ["Priority exceptions", len(result["Priorities"]) - 1, "Derived bands do not change recorded priorities."],
    ]
    return {"Read me": summary, **{k: result[k] for k in TABLES}}


@_checked
def _batch(result, current):
    """Plan one atomic Sheets batch for the existing private derived ranges only."""
    requests = []
    views = managed_views(result)
    if result["digest"] != projection_digest(result):
        raise ValueError("Invalid projection digest")
    for name in views:
        rows = current[name]["values"]
        if not isinstance(rows, list) or any(
                not isinstance(row, list) or any(type(cell) not in (str, int) for cell in row)
                for row in rows):
            raise ValueError("Malformed destination")
    ids = [current[name]["id"] for name in views]
    if len(set(ids)) != len(ids) or any(type(i) is not int or i < 0 for i in ids):
        raise ValueError("Invalid destination binding")
    if current["Read me"]["values"][1][1] != projection_digest(
            {k: current[k]["values"] for k in TABLES}):
        raise ValueError("Derived cells changed outside sync")
    for name, rows in views.items():
        sheet = current[name]
        old = sheet["values"]
        width = len(rows[0])
        if name == "Read me":
            old = old[:12]
        if not old or not old[0] or old[0][0] != rows[0][0]:
            raise ValueError("Unrecognized destination")
        if name == "Read me" and len(old) != len(rows):
            raise ValueError("Expected only the summary block")
        if name != "Read me" and old[0] != rows[0]:
            raise ValueError("Unexpected destination schema")
        if any(len(r) > width for r in old):
            raise ValueError("Unexpected extra columns")
        if name == "Roster" and {r[1] for r in old[1:]} - {r[1] for r in rows[1:]}:
            raise ValueError("Identity removal needs review")
        if [[str(c) for c in r] + [""] * (width - len(r)) for r in old] == [
                [str(c) for c in r] for r in rows]:
            continue
        area = {"sheetId": sheet["id"], "startRowIndex": 0, "startColumnIndex": 0,
                "endColumnIndex": width, "endRowIndex": max(len(rows), len(old))}
        # Sheets clears uncovered cells in a range. Represent each masked
        # value explicitly too, so offline replay has identical semantics.
        tail = [{"values": [{} for _ in range(width)]}
                for _ in range(len(rows), len(old))]
        requests.append({"updateCells": {
            "range": area, "fields": "userEnteredValue",
            "rows": [{"values": [{"userEnteredValue": {
                "numberValue" if type(v) is int else "stringValue": v
            }} for v in row]} for row in rows] + tail,
        }})
        if name != "Read me":
            requests.append({"setBasicFilter": {"filter": {
                "range": dict(area, endRowIndex=len(rows))}}})
    return requests


def plan(result, current):
    """Untrusted local comparison only. Never emit executable Sheets writes."""
    if _batch(result, current):
        raise ValueError("Changes require atomic revision and exclusive writer support")
    return []


SOURCES = ("menu.xlsx", "review.xlsx", "registry.json", "member.json", "public.json", "orders.txt")


@_checked
def guarded_replay(expected, observed, current, files):
    """Check trusted independent capture pins. Return change count only, never authority."""
    if (json.dumps(expected, sort_keys=True) != json.dumps(observed, sort_keys=True)
            or set(files) != set(SOURCES)):
        raise ValueError("Source or destination drift")
    if set(observed) != {*SOURCES, "destination"}:
        raise ValueError("Incomplete capture")
    for name in (*SOURCES, "destination"):
        pin = observed[name]
        _strings(pin["id"], pin["revision"], pin["sha256"])
        if not pin["id"].strip() or not pin["revision"].strip():
            raise ValueError("Missing identity or revision")
        data = (json.dumps(current, sort_keys=True).encode()
                if name == "destination" else files[name])
        if sha256(data).hexdigest() != pin["sha256"]:
            raise ValueError("Unapproved bytes")
    target = observed["destination"]
    if (target["owner_only"] is not True
            or any(type(value) is not int for value in target["tabs"].values())
            or target["tabs"] != {
            name: current[name]["id"] for name in (*TABLES, "Read me")}):
        raise ValueError("Wrong destination")
    return len(_batch(_project_files(files), current))


@_checked
def roster_version(expected, observed, current, files):
    """Canonical private as-of export. Never rewrite the source Sheet."""
    guarded_replay(expected, observed, current, files)
    views = managed_views(_project_files(files))
    views["Read me"].extend(current["Read me"]["values"][12:])
    return json.dumps({"version": 1, "pins": observed, "views": views},
                      sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _binding(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.:-]*", value):
        raise ValueError("Invalid identifier")


def _edition(doc, value):
    if type(value) is not tuple or len(value) != 3:
        raise ValueError("Invalid edition")
    artifact, revision, digest = value
    _binding(artifact)
    _binding(revision)
    if artifact == doc or type(digest) is not str or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Invalid edition digest or identity")


def _reservation(value):
    if type(value) is not tuple or len(value) != 4:
        raise ValueError("Invalid reservation")
    for field in value[:3]:
        _binding(field)
    if value[3] is not None:
        _edition(value[0], value[3])


@_checked
def pointer_request(reservation, winner, tab, start, paragraph):
    """Build a native Docs CAS for the unique compact pointer in the trusted order."""
    _reservation(reservation)
    doc, revision, generation, previous = reservation
    if type(start) is not int or start < 1:
        raise ValueError("Invalid paragraph offset")
    _binding(tab)
    _edition(doc, winner)
    if previous and (previous[0] == winner[0] or previous[2] == winner[2]):
        raise ValueError("Reuse the existing immutable edition")

    def marker(value):
        return '"roster_publication":' + json.dumps(
            {"generation": generation, "snapshot": value}, separators=(",", ":"))

    old = marker(previous)
    if paragraph.count('"roster_publication":') != 1 or paragraph.count(old) != 1:
        raise ValueError("Missing or ambiguous pointer")
    offset = start + len(paragraph.split(old)[0].encode("utf-16-le")) // 2
    return {"document_id": doc, "write_control": {"requiredRevisionId": revision},
            "requests": [
                {"deleteContentRange": {"range": {
                    "tabId": tab, "startIndex": offset, "endIndex": offset + len(old)}}},
                {"insertText": {"location": {"tabId": tab, "index": offset},
                                "text": marker(winner)}}]}


@_checked
def publish_version(store, reservation, expected, staged):
    """Host reads trusted metadata. replace_pointer must enforce Docs requiredRevisionId.

    A reservation is a unique, never-reused claim generation in the pointer
    document. Retirement replaces that generation under CAS. An uncertain
    response never triggers a second submission inside this operation.
    """
    _reservation(reservation)
    doc, revision, generation, previous = reservation
    if type(staged) is not tuple or len(staged) != 2:
        raise ValueError("Invalid staged reference")
    artifact, edition = staged
    _binding(artifact)
    _binding(edition)
    if artifact == doc or artifact in {pin["id"] for pin in expected.values()}:
        raise ValueError("Snapshot must be separate")
    body = roster_version(expected, *store.capture())
    winner = (artifact, edition, sha256(body).hexdigest())

    def verify():
        owner, actual_revision, data = store.private_snapshot(artifact)
        if owner is not True or actual_revision != edition or data != body:
            raise ValueError("Snapshot drift")

    verify()
    state = store.private_pointer(doc)
    _reservation(state)
    if state[0] == doc and state[1] and state[2:] == (generation, winner):
        return "unchanged"
    if state != reservation:
        raise ValueError("Stale reservation")
    if previous and (previous[0] == artifact or previous[2] == winner[2]):
        raise ValueError("Reconcile existing version before staging a duplicate")
    try:
        store.replace_pointer(doc, revision, generation, previous, winner)
    except TimeoutError:
        pass
    actual = store.private_pointer(doc)
    _reservation(actual)
    if (actual[0] != doc or not actual[1] or actual[1] == revision
            or actual[2:] != (generation, winner)):
        raise ValueError("Publication uncertain or superseded")
    verify()
    return "verified"


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = snapshot(root)
    if len(sys.argv) > 2:
        result = plan(result, json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")))
    print(json.dumps(result))
