"""Check a private Menu workbook against one immutable Git revision, without writes.

Run `python -B -m modules.foundups.pfmall.score_roster_check --help` from the
repository root. Pass --workbook and --reference-date. An optional --revision
defaults to HEAD. Repeat a run with --expect-snapshot to check every input byte,
the revision, reference date, sheet and contract version. --details includes
private worksheet identities and diagnostics. --view emits only one audience's
qualified IDs. Keep all input receipts and operator output outside the repo.
Version 1 intake receipts remain readable. Version 2 adds a project_intake
list of registered IDs, ISO evidence dates and plain private reference keys.
Only --details reveals these references and dispositions explaining the original
findings. They do not supply a worksheet entry, score or audience decision.
Summary exit codes: 0 consistent, 1 drift, 2 unreadable or changed binding.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from modules.foundups.public_catalog_projector.src.projector import generate_projection, rule_A_allowlist_only
from .member_catalog_export import is_legacy_mall_eligible
from .score_overlay import (
    DEFAULT_EXPLICIT_ALIASES, DEFAULT_PUBLIC_SCORES_PATH, DEFAULT_SCORE_CATALOG_PATH,
    FoundUpScoreCatalog, reconcile_foundup_roster,
)


VERSION = "2"
INPUTS = {
    "registry": "modules/foundups/foundup_registry.json",
    "member": "public/member/mall-video-catalog.json",
    "legacy_member": "public/member/mall-catalog.json",
    "portfolio": "public/f/public_catalog.json",
    "scores": DEFAULT_SCORE_CATALOG_PATH.as_posix(),
    "score_export": DEFAULT_PUBLIC_SCORES_PATH.as_posix(),
}
SHEET_NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
KEY = re.compile(r"[a-z0-9][a-z0-9_-]*")
CELL = re.compile(r"([A-Z]+)([1-9][0-9]*)")


def canonical_json(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _xml(archive, name):
    info = archive.getinfo(name)
    if info.file_size > 32 * 1024 * 1024:
        raise ValueError("Workbook XML part exceeds input limit")
    return ET.fromstring(archive.read(info))


def read_menu(data, sheet_name="Menu"):
    """Read literal Key and MPS cells. Formula, boolean and error cells are never evaluated."""
    return read_columns(data, sheet_name, ("Key", "MPS"))


def read_columns(data, sheet_name, fields):
    """Read named literal columns in order, preserving original worksheet row numbers."""
    with ZipFile(BytesIO(data)) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError("Duplicate workbook parts")
        sheets = _xml(archive, "xl/workbook.xml").findall("s:sheets/s:sheet", SHEET_NS)
        selected = [s for s in sheets if s.get("name") == sheet_name]
        if len(selected) != 1:
            raise ValueError("Expected one named worksheet")
        rels = [r for r in _xml(archive, "xl/_rels/workbook.xml.rels") if r.get("Id") == selected[0].get(REL_ID)]
        if len(rels) != 1 or rels[0].get("TargetMode", "Internal") != "Internal":
            raise ValueError("Expected an internal worksheet part")
        target = rels[0].get("Target", "")
        part = PurePosixPath(target.lstrip("/") if target.startswith("/") else "xl/" + target)
        if part.parent != PurePosixPath("xl/worksheets") or part.suffix != ".xml":
            raise ValueError("Invalid worksheet relationship")
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared = ["".join(si.itertext()) for si in _xml(archive, "xl/sharedStrings.xml").findall("s:si", SHEET_NS)]
        rows = _xml(archive, str(part)).findall("s:sheetData/s:row", SHEET_NS)

    def literal(cell):
        if cell.find("s:f", SHEET_NS) is not None:
            return None
        kind = cell.get("t", "n")
        value = cell.findtext("s:v", "", SHEET_NS)
        if kind == "s":
            return shared[int(value)] if value.isascii() and value.isdigit() and int(value) < len(shared) else None
        if kind == "inlineStr":
            return "".join(t.text or "" for t in cell.findall("s:is//s:t", SHEET_NS))
        return value if kind in ("n", "str") else None

    columns = None
    entries = []
    previous = 0
    for row in rows:
        number = int(row.attrib["r"])
        if number <= previous:
            raise ValueError("Ambiguous worksheet row coordinates")
        previous = number
        cells = {}
        for cell in row.findall("s:c", SHEET_NS):
            loc = CELL.fullmatch(cell.get("r", ""))
            if not loc or int(loc[2]) != number or loc[1] in cells:
                raise ValueError("Ambiguous worksheet cell coordinates")
            cells[loc[1]] = cell
        if columns is None:
            labels = [(col, literal(cell)) for col, cell in cells.items()]
            if not set(fields).issubset(label for _, label in labels):
                continue
            matches = [[col for col, label in labels if label == name] for name in fields]
            if any(len(cols) != 1 for cols in matches):
                raise ValueError("Ambiguous worksheet headers")
            columns = [cols[0] for cols in matches]
        else:
            values = [literal(cells[col]) if col in cells else "" for col in columns]
            if cells and any(cell.find("s:v", SHEET_NS) is not None or cell.find("s:is", SHEET_NS) is not None
                             or cell.find("s:f", SHEET_NS) is not None for cell in cells.values()):
                entries.append((number, *values))
    if columns is None:
        raise ValueError("Missing " + " and ".join(fields) + " headers")
    return entries


def _unique(rows, key, source, findings):
    grouped = defaultdict(list)
    for i, row in enumerate(rows):
        value = row.get(key) if isinstance(row, dict) else None
        if not isinstance(value, str) or not KEY.fullmatch(value):
            findings.append({"reason": "invalid_id", "source": source, "index": i})
        else:
            grouped[value].append(row)
    for value, group in grouped.items():
        if len(group) > 1:
            findings.append({"reason": "duplicate_id", "source": source, "id": value})
    return {key: group[0] for key, group in grouped.items() if len(group) == 1}


def _fex_ids(receipt):
    if receipt is None:
        return None
    if not isinstance(receipt, dict) or receipt.get("schema_version") != "1":
        raise ValueError("Invalid FEX receipt")
    ids = receipt.get("foundup_ids")
    if (not re.fullmatch("[0-9a-f]{40}", str(receipt.get("source_revision", "")))
            or not isinstance(ids, list) or any(not isinstance(k, str) or not KEY.fullmatch(k) for k in ids)
            or len(ids) != len(set(ids))):
        raise ValueError("Invalid FEX receipt")
    return set(ids)


def _reviewed_candidates(receipt, findings):
    if receipt is None:
        return {}
    if (not isinstance(receipt, dict) or receipt.get("schema_version") not in ("1", "2")
            or not isinstance(receipt.get("source_revision"), str) or not receipt["source_revision"].strip()
            or not isinstance(receipt.get("rows"), list)):
        raise ValueError("Invalid reviewed candidate receipt")
    unique = _unique(receipt["rows"], "id", "intake", findings)
    candidates = {}
    for key, row in unique.items():
        if set(row) != {"id", "status"} or row["status"] not in ("candidate", "held", "withdrawn"):
            findings.append({"source": "intake", "reason": "invalid_candidate", "id": key})
        else:
            candidates[key] = row["status"]
    return candidates


def _project_intake(receipt, registry, as_of, findings):
    """Dated operator references are separate from worksheet rows and candidate decisions."""
    if receipt is None or receipt["schema_version"] != "2":
        return {}
    entries = receipt.get("project_intake")
    if not isinstance(entries, list):
        raise ValueError("Expected a project_intake list in the version 2 receipt")
    evidence = {}
    for key, row in _unique(entries, "id", "project_intake", findings).items():
        recorded = row.get("evidence_date")
        reference = row.get("reference")
        try:
            day = date.fromisoformat(recorded) if isinstance(recorded, str) else None
        except ValueError:
            day = None
        if (set(row) != {"id", "evidence_date", "reference"} or key not in registry
                or day is None or day.isoformat() != recorded or day > as_of
                or not isinstance(reference, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", reference)):
            findings.append({"source": "project_intake", "reason": "invalid_project_intake", "id": key})
            continue
        evidence[key] = {"status": "documented", "evidence_date": recorded, "reference": reference}
    return evidence


def _disposition(reason, row, score_eligibility):
    evidence = row["project_intake_evidence"]
    if reason == "missing_intake":
        kind = ("documented_intake_without_worksheet_row" if evidence["status"] == "documented"
                else "worksheet_missing_intake_unconfirmed")
    elif reason == "missing_score":
        if row["worksheet_rows"]:
            kind = "worksheet_without_catalog_score"
        else:
            kind = row["reviewed_intake"] + "_without_catalog_score"
    else:
        kind = "score_scope_needs_projection_review"
    return {"id": row["id"], "reason": reason, "disposition": kind,
            "worksheet_state": "present" if row["worksheet_rows"] else "absent",
            "worksheet_mps": row["worksheet_mps"], "catalog_mps": row["score_mps"],
            "score_status": row["score_status"], "score_eligibility": score_eligibility,
            "candidate_decision": row["reviewed_intake"],
            "project_intake": evidence}


def reconcile_snapshot(menu, inputs, reference_date, fex_input=None, intake_input=None):
    """Private operator result. The FEX input intersection is diagnostic and grants no access."""
    as_of = date.fromisoformat(reference_date)
    findings = []
    candidates = _reviewed_candidates(intake_input, findings)
    score_input = inputs["scores"]
    score_rows = _unique(score_input["records"], "foundup_id", "scores", findings)
    catalog = FoundUpScoreCatalog.from_dict(dict(score_input, records=list(score_rows.values())))
    aliases = dict(DEFAULT_EXPLICIT_ALIASES)
    for rec in catalog.records:
        for alias in rec.aliases:
            if alias in aliases and aliases[alias] != rec.foundup_id:
                raise ValueError("Conflicting explicit score alias")
            aliases[alias] = rec.foundup_id

    intake = defaultdict(list)
    rejected_mps = set()
    for number, raw_key, raw_mps in menu:
        key = raw_key.strip() if isinstance(raw_key, str) else ""
        if not KEY.fullmatch(key):
            findings.append({"source": "worksheet", "row": number, "reason": "invalid_key"})
            continue
        if raw_mps == "":
            value = None
        elif isinstance(raw_mps, str) and re.fullmatch(r"[0-9]{1,2}", raw_mps) and int(raw_mps) <= 20:
            value = int(raw_mps)
        else:
            findings.append({"source": "worksheet", "row": number, "id": key, "reason": "invalid_mps"})
            rejected_mps.add(number)
            value = None
        intake[aliases.get(key, key)].append((number, key, value))
    duplicate_intake = set()
    for key, group in intake.items():
        if len({v[1] for v in group}) != len(group):
            duplicate_intake.add(key)
            findings.append({"source": "worksheet", "reason": "duplicate_worksheet_key", "id": key,
                             "rows": [v[0] for v in group]})

    registry = _unique(inputs["registry"]["entities"], "foundup_id", "registry", findings)
    project_intake = _project_intake(intake_input, registry, as_of, findings)
    legacy = _unique(inputs["legacy_member"], "foundup_id", "legacy_member", findings)
    presented = {key for key in legacy if is_legacy_mall_eligible(key, registry)}
    for key in sorted(legacy.keys() - presented):
        findings.append({"source": "legacy_member", "reason": "unqualified_presented_id", "id": key})
    member_items = _unique(inputs["member"], "foundup_id", "member", findings)
    member = set()
    for item in member_items.values():
        identity = item.get("canonical_foundup_id")
        if identity is None:  # An existing presentation/channel, not an admitted project identity.
            continue
        if isinstance(identity, str) and is_legacy_mall_eligible(identity, registry):
            member.add(identity)
        else:
            findings.append({"source": "member", "reason": "unqualified_canonical", "id": item["foundup_id"]})

    projection = inputs["portfolio"]
    if projection.get("projection") != "public_catalog" or projection.get("schema_version") != "1.0.0":
        raise ValueError("Unsupported public projection")
    published = _unique(projection["entities"], "foundup_id", "portfolio", findings)
    eligible = {r["foundup_id"]: r for r in generate_projection(dict(inputs["registry"], entities=list(registry.values())))["entities"]}
    pending = sorted(eligible.keys() - published.keys())
    permitted = _fex_ids(fex_input)
    public_ids = set()
    for key, row in published.items():
        if key not in eligible or rule_A_allowlist_only({"entities": [row]}) or canonical_json(row) != canonical_json(eligible[key]):
            findings.append({"source": "portfolio", "reason": "unqualified_public_record", "id": key})
        else:
            public_ids.add(key)
    fex = None if permitted is None else public_ids & permitted
    held = {k for k, status in candidates.items() if status in ("held", "withdrawn")}
    if fex is not None:
        fex -= held
    if permitted is not None:
        for key in sorted(permitted - public_ids):
            findings.append({"source": "fex", "reason": "owner_input_without_public_record", "id": key})

    unique_intake = {item[1] for key, items in intake.items() if key not in duplicate_intake
                     for item in items if item[0] not in rejected_mps}
    report = reconcile_foundup_roster(
        kitchen_rows=[{"key": k} for k in sorted(unique_intake)], registry_entities=list(registry.values()),
        mall_catalog_items=list(member_items.values()), public_catalog_entities=[published[k] for k in sorted(public_ids)],
        score_catalog=catalog, alias_map=aliases, reference_date=reference_date,
    )
    reconciled = {r.canonical_id: r for r in report.rows}
    matrix = []
    for key in sorted(set(reconciled) | set(score_rows) | set(intake) | set(candidates) | set(legacy)):
        rec = catalog.get(key)
        group = intake.get(key, [])
        preferred = next((r for r in group if r[1] == key), group[0] if len(group) == 1 else None)
        observed = preferred[2] if preferred and key not in duplicate_intake else None
        current = rec.wsp15_mps if rec else None
        if not group and rec:
            findings.append({"reason": "missing_intake", "source": "worksheet", "id": key})
        if (group or key in candidates) and not rec:
            findings.append({"reason": "missing_score", "source": "scores", "id": key})
        if preferred and preferred[0] not in rejected_mps and key not in duplicate_intake and rec and observed != current:
            findings.append({"reason": "mps_drift", "source": "scores", "id": key})
        scored_public = bool(rec and rec.is_public_safe() and rec.eligibility == "public_catalog")
        scored_member = bool(rec and rec.is_public_safe() and rec.eligibility == "member_catalog")
        registered_parent = registry.get(key, {}).get("parent_foundup_id")
        if registered_parent and rec and rec.parent_id != registered_parent:
            findings.append({"reason": "registered_parent_drift", "source": "scores", "id": key})
        if (scored_public and key not in public_ids) or (scored_member and key not in (member | presented)):
            findings.append({"reason": "score_scope_without_projection", "source": "scores", "id": key})
        qualified_parent = True
        if rec and rec.parent_id and rec.is_public_safe():
            parent = catalog.get(rec.parent_id)
            qualified_parent = bool(parent and parent.is_public_safe() and parent.foundup_id not in held
                                    and (parent.foundup_id in public_ids if parent.eligibility == "public_catalog"
                                         else parent.foundup_id in member | presented))
            if not qualified_parent:
                findings.append({"reason": "unqualified_export_parent", "source": "scores", "id": key})
        matrix.append({"id": key, "worksheet_rows": [{"row": n, "key": k, "mps": v} for n, k, v in group],
                       "worksheet_mps": observed, "reviewed_intake": candidates.get(key),
                       "project_intake_evidence": project_intake.get(key, {"status": "unknown"}),
                       "score_mps": current, "score_status": rec.effective_status(reference_date) if rec else "unknown",
                       "parent_id": reconciled[key].parent_id if key in reconciled else (rec.parent_id if rec else None),
                       "in_registry": key in registry, "in_legacy_member": key in presented,
                       "in_video_member": key in member, "in_portfolio": key in published,
                       "pending_portfolio_review": key in pending,
                       "fex_identity_eligible": None if fex is None else key in fex,
                       "fex_score_eligible": None if fex is None else key in fex and scored_public and qualified_parent})
    expected_export = catalog.export_public_safe_view(reference_date=catalog.as_of)
    if canonical_json(expected_export) != canonical_json(inputs["score_export"]):
        findings.append({"reason": "serialized_score_drift", "source": "score_export"})
    by_id = {row["id"]: row for row in matrix}
    dispositions = []
    for finding in findings:
        if finding["reason"] in ("missing_intake", "missing_score", "score_scope_without_projection"):
            key = finding["id"]
            record = catalog.get(key)
            dispositions.append(_disposition(finding["reason"], by_id[key], record.eligibility if record else "unknown"))
    return {
        "counts": {"worksheet_rows": len(menu), "worksheet_identities": len(intake), "score_records": len(score_rows),
                   "reviewed_intake": len(candidates), "registry": len(registry),
                   "legacy_presented_rows": len(legacy), "legacy_qualified": len(presented),
                   "video_presented_rows": len(member_items), "video_explicit_canonical": len(member),
                   "public_portfolio": len(published), "pending_portfolio_review": len(pending),
                   "fex_identity_eligible": None if fex is None else len(fex),
                   "fex_score_eligible": None if fex is None else sum(row["fex_score_eligible"] for row in matrix),
                   "score_export_expected": expected_export["record_count"],
                   "score_export_excluded": expected_export["excluded_non_public_count"]},
        "finding_counts": dict(sorted(Counter(f["reason"] for f in findings).items())),
        "rows": matrix, "findings": findings, "dispositions": dispositions,
        "views": {"public": sorted(public_ids - held), "member": sorted((member | presented) - held),
                  "fex": None if fex is None else sorted(fex)},
    }


def inspect_snapshot(workbook, repo, revision, reference_date, sheet="Menu", expect_snapshot=None,
                     fex_bytes=None, intake_bytes=None):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL)
    head = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode("ascii").strip()
    source = {k: git("show", head + ":" + path) for k, path in INPUTS.items()}
    binding = {"version": VERSION, "revision": head, "reference_date": reference_date, "sheet": sheet,
               "sha256": {k: sha256(v).hexdigest() for k, v in {"workbook": workbook, **source}.items()}}
    if fex_bytes is not None:
        binding["sha256"]["fex_input"] = sha256(fex_bytes).hexdigest()
    if intake_bytes is not None:
        binding["sha256"]["intake_input"] = sha256(intake_bytes).hexdigest()
    digest = sha256(canonical_json(binding).encode("utf-8")).hexdigest()
    if expect_snapshot is not None and digest != expect_snapshot:
        raise ValueError("Snapshot binding mismatch")
    result = reconcile_snapshot(read_menu(workbook, sheet), {k: json.loads(v) for k, v in source.items()},
                                reference_date, json.loads(fex_bytes) if fex_bytes is not None else None,
                                json.loads(intake_bytes) if intake_bytes is not None else None)
    return {"snapshot": digest, "binding": binding, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--reference-date", required=True)
    parser.add_argument("--sheet", default="Menu")
    parser.add_argument("--fex-input", type=Path, help="Optional private, revision-tagged owner allowlist")
    parser.add_argument("--intake-input", type=Path,
                        help="Private reviewed candidates (v1) and optional dated project intake references (v2)")
    parser.add_argument("--expect-snapshot")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--details", action="store_true",
                       help="Include private row-level findings, dated intake references and their dispositions on stdout")
    modes.add_argument("--view", choices=("public", "member", "fex"), help="Return only this audience's qualified IDs")
    args = parser.parse_args()
    try:
        report = inspect_snapshot(args.workbook.read_bytes(), args.repo, args.revision, args.reference_date,
                                  args.sheet, args.expect_snapshot, args.fex_input.read_bytes() if args.fex_input else None,
                                  args.intake_input.read_bytes() if args.intake_input else None)
    except (ValueError, TypeError, KeyError, OSError, BadZipFile, ET.ParseError, subprocess.CalledProcessError) as exc:
        parser.exit(2, "Snapshot binding mismatch.\n" if str(exc) == "Snapshot binding mismatch"
                    else "Could not reconcile the supplied snapshot. Check input format, paths, and revision.\n")
    if args.view:
        ids = report["views"][args.view]
        print(canonical_json({"audience": args.view, "state": "unprovided" if ids is None else "available", "ids": ids}))
        return 0
    if not args.details:
        for key in ("rows", "findings", "binding", "views", "dispositions"):
            del report[key]
    print(canonical_json(report))
    return int(bool(report["finding_counts"]))


if __name__ == "__main__":
    raise SystemExit(main())
