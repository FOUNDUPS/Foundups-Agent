"""Offline WSP 95/109 contract tests. No executor or live search."""
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import pytest

OWNER = Path(__file__).resolve().parents[1]
PACKET = OWNER.parents[2] / "docs/foundups/intake/openip"
SKILL = OWNER / "skillz/defensive_publication"


@pytest.fixture
def example():
    return json.loads((SKILL / "example.json").read_text(encoding="utf-8"))


def test_packet_links_and_stage():
    assert {p.stem for p in PACKET.glob("*.md")} == set(
        "INTAKE_SOURCE OUTCOME SOLUTION PAIN POC_SCOPE PROTOTYPE_GATE "
        "SKILLS_MAP FOUNDUP_MANIFEST_DRAFT".split()
    )
    for path in [*PACKET.glob("*.md"), SKILL / "SKILLz.md"]:
        content = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", content):
            assert (path.parent / target).is_file(), target
    draft = (PACKET / "FOUNDUP_MANIFEST_DRAFT.md").read_text(encoding="utf-8")
    for value in ("skeleton_candidate", "TOKEN_DEFERRED", "SPECIFIED",
                  "idb_openip", "/f/openip"):
        assert f"| {value} |" in draft
    skill = (SKILL / "SKILLz.md").read_text(encoding="utf-8")
    assert "promotion_state: prototype" in skill.split("---")[1]
    assert "Stop at private review" in skill


def test_synthetic_chart_and_quarantine(example):
    assert example["synthetic"] is True
    source = example["source"]
    assert urlparse(source["url"]).hostname == "example.invalid"
    assert source["proof"] and source["pinpoint"] and source["passage"]
    assert date.fromisoformat(source["available"]) < date.fromisoformat(
        example["scope"]["comparison_date"]
    )
    assert example["ranked_keys"] == [source["key"]]
    assert [(r["status"], r["reference"]) for r in example["chart"]] == [
        ("direct", source["key"]), ("gap", None)
    ]
    assert example["contribution"]["status"] == "quarantined"
    assert example["receipt"]["disposition"] == "private_review"


def test_revision_and_fork_contract(example):
    fields = ("jurisdiction", "publication", "kind", "family", "revision")
    record = example["document"]
    rows = [record, dict(record), dict(record, revision="v2")]
    assert len({tuple(row[k] for k in fields) for row in rows}) == 2
    fork = example["fork"]
    for key in (
        "parent_foundup_id fork_type fork_reason differentiation_summary "
        "lineage_notes shared_assets independent_assets governance_boundary "
        "token_boundary repository revision license attribution upstream "
        "benefit_receipt consent"
    ).split():
        assert fork[key], key
    assert fork["parent_foundup_id"] != "openip"
    assert fork["token_boundary"] == "none inherited"
    assert fork["revision"] in fork["upstream"]
