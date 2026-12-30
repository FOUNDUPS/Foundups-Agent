"""Synthetic operator inputs only; no live workbook values or receipts."""
from io import BytesIO
import json
import subprocess
from zipfile import ZipFile

import pytest

from modules.foundups.pfmall import score_roster_check as check
from modules.foundups.pfmall.score_overlay import FoundUpScoreCatalog
from modules.foundups.public_catalog_projector.src.projector import generate_projection


AS_OF = "2026-01-01"


def sources():
    registry = {"entities": [{
        "foundup_id": "sample", "display_name": "Sample", "stage": "incubating",
        "portfolio_status": "portfolio_candidate",
        "mall_entry_status": "listed", "public_surface_status": "discoverable", "portfolio_ready": True,
    }]}
    scores = {"as_of": AS_OF, "records": [{"foundup_id": "sample", "eligibility": "public_catalog",
              "evidence_scope": "public_safe", "aliases": ["sample_item"], "wsp15_mps": 0}]}
    return {"registry": registry, "member": [{"foundup_id": "channel", "canonical_foundup_id": "sample"}],
            "legacy_member": [{"foundup_id": "sample"}], "portfolio": generate_projection(registry),
            "scores": scores, "score_export": FoundUpScoreCatalog.from_dict(scores).export_public_safe_view(AS_OF)}


def receipt(ids):
    return {"schema_version": "1", "source_revision": "1" * 40, "foundup_ids": ids}


def candidates(*pairs):
    return {"schema_version": "1", "source_revision": "fixture-v1",
            "rows": [{"id": k, "status": v} for k, v in pairs]}


def documented_intake(*entries):
    return dict(candidates(("staged", "candidate")), schema_version="2", project_intake=list(entries))


def test_dispositions_keep_registered_intake_worksheet_and_scoring_separate():
    src = sources()
    menu = [(3, "worksheet_only", "12")]
    prior = check.reconcile_snapshot(menu, src, AS_OF, receipt(["sample"]), candidates(("staged", "candidate")))
    evidence = {"id": "sample", "evidence_date": AS_OF, "reference": "EXAMPLE-INTAKE"}
    result = check.reconcile_snapshot(menu, src, AS_OF, receipt(["sample"]), documented_intake(evidence))
    for key in ("findings", "finding_counts", "counts", "views"):
        assert result[key] == prior[key]
    details = {d["id"]: d for d in result["dispositions"]}
    assert details["sample"]["disposition"] == "documented_intake_without_worksheet_row"
    assert details["sample"]["worksheet_state"] == "absent"
    assert details["sample"]["candidate_decision"] is None
    assert details["sample"]["project_intake"] == {"status": "documented", "evidence_date": AS_OF,
                                                  "reference": "EXAMPLE-INTAKE"}
    assert details["sample"]["worksheet_mps"] is None and details["sample"]["catalog_mps"] == 0
    assert details["worksheet_only"]["disposition"] == "worksheet_without_catalog_score"
    assert details["worksheet_only"]["worksheet_mps"] == 12 and details["worksheet_only"]["catalog_mps"] is None
    assert details["staged"]["disposition"] == "candidate_without_catalog_score"
    assert details["staged"]["worksheet_mps"] is None and details["staged"]["score_status"] == "unknown"
    assert details["staged"]["project_intake"] == {"status": "unknown"}
    original = next(d for d in prior["dispositions"] if d["id"] == "sample")
    assert original["disposition"] == "worksheet_missing_intake_unconfirmed"
    assert original["project_intake"] == {"status": "unknown"}


@pytest.mark.parametrize("changes", [
    {"evidence_date": "2025-02-29"}, {"evidence_date": "20250101"},
    {"evidence_date": "2026-01-02"}, {"reference": "https://example.invalid/private"},
    {"score": 19}, {"id": "unregistered"},
])
def test_unqualified_project_intake_never_becomes_evidence_or_identity(changes):
    entry = {"id": "sample", "reference": "EXAMPLE-1", "evidence_date": AS_OF, **changes}
    result = check.reconcile_snapshot([], sources(), AS_OF, receipt(["sample"]), documented_intake(entry))
    assert result["finding_counts"]["invalid_project_intake"] == 1
    assert all(r["project_intake_evidence"] == {"status": "unknown"} for r in result["rows"])
    assert result["views"] == {"public": ["sample"], "member": ["sample"], "fex": ["sample"]}


def test_ambiguous_project_intake_never_attests_an_entry():
    entry = {"id": "sample", "reference": "EXAMPLE-1", "evidence_date": AS_OF}
    result = check.reconcile_snapshot([], sources(), AS_OF, intake_input=documented_intake(entry, entry))
    assert {"source": "project_intake", "reason": "duplicate_id", "id": "sample"} in result["findings"]
    assert all(r["project_intake_evidence"] == {"status": "unknown"} for r in result["rows"])
    assert "EXAMPLE-1" not in check.canonical_json(result)


def test_private_dispositions_stay_out_of_summary_and_audience_output(tmp_path, monkeypatch, capsys):
    src = sources()
    src["portfolio"]["entities"] = []
    evidence = {"id": "sample", "reference": "EXAMPLE-PRIVATE", "evidence_date": AS_OF}
    book = tmp_path / "fixture.xlsx"
    book.write_bytes(workbook())
    def snapshot(*_):
        result = check.reconcile_snapshot([(2, "sample", "0")], src, AS_OF, receipt(["sample"]),
                                          documented_intake(evidence))
        return {"binding": {}, "snapshot": "fixture-binding", **result}

    monkeypatch.setattr(check, "inspect_snapshot", snapshot)
    base_args = ["check", "--workbook", str(book), "--reference-date", AS_OF]
    for args in ([], ["--view", "public"], ["--view", "member"], ["--view", "fex"]):
        monkeypatch.setattr("sys.argv", base_args + args)
        check.main()
        output = capsys.readouterr().out
        assert "EXAMPLE-PRIVATE" not in output and "dispositions" not in output
    monkeypatch.setattr("sys.argv", base_args + ["--details"])
    check.main()
    details = json.loads(capsys.readouterr().out)
    scope, = [d for d in details["dispositions"] if d["reason"] == "score_scope_without_projection"]
    assert scope["disposition"] == "score_scope_needs_projection_review"
    assert scope["score_eligibility"] == "public_catalog" and scope["catalog_mps"] == 0


def workbook(value="0", extra=""):
    out = BytesIO()
    with ZipFile(out, "w") as z:
        ns = check.SHEET_NS["s"]
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Menu" r:id="sheet"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="sheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{ns}"><si><t>MPS</t></si></sst>')
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Key</t></is></c><c r="B1" t="s"><v>0</v></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>sample</t></is></c><c r="B2">{extra}<v>{value}</v></c></row></sheetData></worksheet>')
    return out.getvalue()


def test_actual_reconciliation_with_explicit_project_and_presentation_boundaries():
    src = sources()
    assert len(src["portfolio"]["entities"]) == 1
    result = check.reconcile_snapshot([(2, "sample", "0")], src, AS_OF, receipt(["sample"]))
    sample, = [r for r in result["rows"] if r["id"] == "sample"]
    assert sample["worksheet_mps"] == sample["score_mps"] == 0
    assert sample["in_legacy_member"] and sample["in_video_member"] and sample["fex_score_eligible"]
    assert result["counts"]["video_presented_rows"] == result["counts"]["video_explicit_canonical"] == 1
    assert result["views"] == {"public": ["sample"], "member": ["sample"], "fex": ["sample"]}
    assert not result["findings"]
    assert check.reconcile_snapshot([], src, AS_OF)["counts"]["fex_identity_eligible"] is None


def test_withdrawal_and_private_evidence_never_qualify_a_score():
    src = sources()
    src["scores"]["records"][0]["evidence_scope"] = "private_only"
    src["scores"]["records"][0]["summary_note"] = "synthetic-private-note"
    result = check.reconcile_snapshot([(2, "sample", "")], src, AS_OF, receipt(["sample"]),
                                      candidates(("sample", "withdrawn"), ("new_idea", "candidate")))
    sample, = [r for r in result["rows"] if r["id"] == "sample"]
    assert sample["worksheet_mps"] is None and sample["score_mps"] == 0
    assert result["views"] == {"public": [], "member": [], "fex": []}
    assert not sample["fex_identity_eligible"] and not sample["fex_score_eligible"]
    assert "synthetic-private-note" not in check.canonical_json(result)
    assert result["finding_counts"]["serialized_score_drift"] == 1
    new, = [r for r in result["rows"] if r["id"] == "new_idea"]
    assert new["reviewed_intake"] == "candidate" and new["score_status"] == "unknown" and new["score_mps"] is None


def test_eligible_but_unpublished_remains_pending_and_scope_cannot_be_promoted():
    src = sources()
    src["portfolio"]["entities"] = []
    r = check.reconcile_snapshot([], src, AS_OF, receipt(["sample"]))
    assert r["counts"]["pending_portfolio_review"] == 1 and r["counts"]["fex_identity_eligible"] == 0
    assert r["finding_counts"]["owner_input_without_public_record"] == 1
    src = sources()
    src["portfolio"]["entities"][0]["private_sentinel_field"] = "sensitive-fixture"
    r = check.reconcile_snapshot([], src, AS_OF, receipt(["sample"]))
    assert r["counts"]["fex_identity_eligible"] == 0 and "sensitive-fixture" not in check.canonical_json(r)
    assert check.reconcile_snapshot([], sources(), AS_OF, receipt([]))["counts"]["fex_identity_eligible"] == 0


def test_distinct_alias_work_priorities_and_rejected_duplicates_are_visible():
    src = sources()
    r = check.reconcile_snapshot([(3, "sample_item", "9"), (4, "sample", "0")], src, AS_OF)
    row, = [v for v in r["rows"] if v["id"] == "sample"]
    assert row["worksheet_mps"] == 0 and [v["mps"] for v in row["worksheet_rows"]] == [9, 0]
    assert "duplicate_worksheet_key" not in r["finding_counts"]
    r = check.reconcile_snapshot([(3, "sample", "1"), (4, "sample", "2"), (5, "", "4"),
                                  (6, "bad", "999")], src, AS_OF)
    assert r["finding_counts"]["duplicate_worksheet_key"] == 1
    assert {i["row"] for i in r["findings"] if "row" in i} == {5, 6}
    assert all(row["worksheet_mps"] is None for row in r["rows"])


@pytest.mark.parametrize("values", [("0", "invalid"), ("invalid", "0")])
def test_invalid_measurement_cannot_hide_duplicate_key(values):
    r = check.reconcile_snapshot([(3, "sample", values[0]), (4, "sample", values[1])], sources(), AS_OF)
    assert r["finding_counts"]["invalid_mps"] == r["finding_counts"]["duplicate_worksheet_key"] == 1
    sample, = [row for row in r["rows"] if row["id"] == "sample"]
    assert sample["worksheet_mps"] is None and len(sample["worksheet_rows"]) == 2


def test_literal_cells_only_and_binding_replay(tmp_path):
    assert check.read_menu(workbook()) == [(2, "sample", "0")]
    assert check.read_menu(workbook("")) == [(2, "sample", "")]
    assert check.read_menu(workbook(extra="<f>1-1</f>")) == [(2, "sample", None)]
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args]).strip()
    git("init", "-q")
    for name, data in sources().items():
        path = repo / check.INPUTS[name]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    git("add", ".")
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Fixture")
    head = git("rev-parse", "HEAD").decode()
    book = workbook()
    fex = json.dumps(receipt(["sample"])).encode()
    first = check.inspect_snapshot(book, repo, head, AS_OF, fex_bytes=fex)
    old_binding = dict(first["binding"], version="1")
    old_digest = check.sha256(check.canonical_json(old_binding).encode("utf-8")).hexdigest()
    assert first["binding"]["version"] == "2" and old_digest != first["snapshot"]
    with pytest.raises(ValueError, match="binding mismatch"):
        check.inspect_snapshot(book, repo, head, AS_OF, expect_snapshot=old_digest, fex_bytes=fex)
    assert check.inspect_snapshot(book, repo, head, AS_OF, expect_snapshot=first["snapshot"], fex_bytes=fex) == first
    for kw in [{"workbook": workbook("1"), "fex_bytes": fex}, {"workbook": book, "fex_bytes": None}]:
        with pytest.raises(ValueError, match="binding mismatch"):
            check.inspect_snapshot(repo=repo, revision=head, reference_date=AS_OF, expect_snapshot=first["snapshot"], **kw)
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "--allow-empty", "-qm", "New revision")
    with pytest.raises(ValueError, match="binding mismatch"):
        check.inspect_snapshot(book, repo, "HEAD", AS_OF, expect_snapshot=first["snapshot"], fex_bytes=fex)
    assert git("status", "--porcelain") == b""


def test_ambiguity_or_missing_parent_is_never_marked_safe():
    src = sources()
    src["scores"]["records"][0]["parent_id"] = "held_parent"
    src["scores"]["records"].append({"foundup_id": "held_parent", "eligibility": "private_hold"})
    src["portfolio"]["entities"] *= 2
    findings = check.reconcile_snapshot([], src, AS_OF, receipt(["sample"]))["finding_counts"]
    assert findings["duplicate_id"] == findings["unqualified_export_parent"] == 1
