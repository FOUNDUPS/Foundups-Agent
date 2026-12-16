"""Fixture-backed contract tests for ClassAction graph, intake adapters, and WSP 49/104."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from modules.foundups.classaction.src.graph_contract import (
    ROOT_TILE_ID,
    build_classaction_graph,
    project_public_graph,
    validate_classaction_graph,
)
from modules.foundups.classaction.src.intake_adapters import (
    SYNTHETIC_CLAIMANT_FIXTURES,
    SYNTHETIC_PROPOSAL_FIXTURES,
    ClaimantIntakeAdapter,
    FeedbackIntakeAdapter,
    ProposalIntakeAdapter,
    Stage1SyntheticError,
)
from modules.foundups.tests.test_foundup_ai_hooks_daemon_contract_compliance import (
    validate_foundup_readme,
)

MODULE_DIR = Path(__file__).resolve().parents[1]

def test_guest_research_asset_matches_approved_editions_and_case_membership():
    from modules.foundups.classaction.src.guest_research import build_guest_research
    from modules.foundups.classaction.src.public_editions import PUBLIC_EDITIONS_BY_ID

    served = json.loads((MODULE_DIR.parents[2] / "public/classaction/open-research.json").read_text(encoding="utf-8"))
    assert served == build_guest_research()
    tiles = served["tiles"]
    assert all(t["visibility_scope"] == "public" for t in tiles.values())
    for tile in tiles.values():
        case_id = tile["metadata"].get("classaction_case_id")
        if case_id:
            visible = tile["children_tile_ids"] + tile["dag_edges"]["cross_links"]
            assert {tiles[t]["metadata"]["doc_id"] for t in visible if tiles[t]["metadata"].get("doc_id")} == {
                k for k, v in PUBLIC_EDITIONS_BY_ID.items() if case_id in v["applicable_case_ids"]
                and v["visibility_class"] == "PUBLIC_APPROVED" and v["open_access_tier"] == "PUBLIC_OPEN"
            }
    assert "reaction_id" not in json.dumps(served)
    assert "CUBE-CA-003" in {t["metadata"].get("classaction_case_id") for t in tiles.values()}
    assert "CUBE-CA-004" in {t["metadata"].get("classaction_case_id") for t in tiles.values()}
    assert "tile:classaction:TILE-PLUS-PROPOSE" in tiles[ROOT_TILE_ID]["children_tile_ids"]


class TestClassActionManifestAndDocs:
    def test_readme_passes_surface_contract(self):
        readme = (MODULE_DIR / "README.md").read_text(encoding="utf-8")
        assert validate_foundup_readme(readme) == []

    def test_manifest_fields_valid(self):
        manifest = json.loads((MODULE_DIR / "foundup_manifest.json").read_text(encoding="utf-8"))
        assert manifest["foundup_id"] == "classaction"
        assert manifest["routing_prefix"] == "/f/classaction"
        assert manifest["data_namespace"] == "idb_classaction"
        assert manifest["entry_url"] == "/classaction/"
        assert manifest["launch_readiness"] == "conditional"
        assert manifest["build_contract"]["readiness"]["autonomous_execution_ready"] is False
        assert manifest["execution_routing"]["declarative_only"] is True
        assert manifest["execution_routing"]["can_self_authorize"] is False


class TestClassActionGraphContract:
    def test_canonical_graph_validates_cleanly(self):
        graph = build_classaction_graph()
        assert validate_classaction_graph(graph) == []
        assert graph["namespace"] == "sector.classaction.foundups"
        for cid in ("CUBE-CA-001", "CUBE-CA-002", "CUBE-CA-003", "CUBE-CA-004"):
            assert f"tile:case:{cid}" in graph["tiles"]
        for i in range(6):
            assert f"tile:doc:TILE-DOC-0{i}" in graph["tiles"]

    def test_visual_cubes_grant_no_wsp80_authority(self):
        graph = build_classaction_graph()
        for tile in graph["tiles"].values():
            assert tile["wsp80_orchestration_authority"] is False

    def test_public_projection_exposes_all_six_docs_and_strips_restricted_fields(self):
        graph = build_classaction_graph()
        pub = project_public_graph(graph)
        assert validate_classaction_graph(pub) == []
        for i in range(6):
            node = pub["tiles"][f"tile:doc:TILE-DOC-0{i}"]
            assert node["visibility_class"] == "PUBLIC_APPROVED"
        for tid in (
            "tile:counsel:LEGAL-ETHICS-WORKPRODUCT",
            "tile:counsel:OUTREACH-STRATEGY-MATRIX",
            "tile:counsel:FORMS-PROVISIONING",
        ):
            node = pub["tiles"][tid]
            assert "restricted_body" not in node
            assert node.get("public_preview_only") is True

    def test_detects_containment_cycle(self):
        graph = build_classaction_graph()
        broken = copy.deepcopy(graph)
        broken["tiles"]["tile:doc:TILE-DOC-01"]["children_tile_ids"] = ["tile:case:CUBE-CA-001"]
        errors = validate_classaction_graph(broken)
        assert any("cycle" in e.lower() or "mismatch" in e.lower() for e in errors)

    def test_detects_public_leak_if_restricted_field_retained(self):
        pub = project_public_graph(build_classaction_graph())
        pub["tiles"]["tile:counsel:LEGAL-ETHICS-WORKPRODUCT"]["restricted_body"] = "LEAKED"
        errors = validate_classaction_graph(pub)
        assert any("leak" in e.lower() for e in errors)

    def test_case_scoping_separates_spacex_and_nvidia(self):
        graph = build_classaction_graph()
        c1 = graph["tiles"]["tile:case:CUBE-CA-001"]
        c2 = graph["tiles"]["tile:case:CUBE-CA-002"]
        assert "nvidia" not in json.dumps(c1).lower()
        assert "spacex" not in json.dumps(c2).lower()
        assert "starlink" not in json.dumps(c2).lower()


class TestStage1SyntheticBoundary:
    def test_claimant_accepts_registered_fixture_and_is_idempotent(self):
        adapter = ClaimantIntakeAdapter()
        payload = copy.deepcopy(SYNTHETIC_CLAIMANT_FIXTURES["FIXTURE-CA-001-SYNTHETIC"])
        r1 = adapter.submit_stage1_synthetic(
            fixture_id="FIXTURE-CA-001-SYNTHETIC",
            payload=payload,
            idempotency_key="idem-1",
        )
        r2 = adapter.submit_stage1_synthetic(
            fixture_id="FIXTURE-CA-001-SYNTHETIC",
            payload=payload,
            idempotency_key="idem-1",
        )
        assert r1.receipt_id == r2.receipt_id
        assert r1.simulated is True
        assert r1.sanitized_metadata["live_transmitted"] is False
        assert adapter.contract.forms_endpoint_verified is False

    def test_claimant_rejects_arbitrary_text_and_attachments(self):
        adapter = ClaimantIntakeAdapter()
        payload = copy.deepcopy(SYNTHETIC_CLAIMANT_FIXTURES["FIXTURE-CA-001-SYNTHETIC"])
        payload["claimant_label"] = "John Doe Real Person"
        with pytest.raises(Stage1SyntheticError, match="arbitrary_text_rejected"):
            adapter.submit_stage1_synthetic(
                fixture_id="FIXTURE-CA-001-SYNTHETIC",
                payload=payload,
                idempotency_key="idem-2",
            )
        with pytest.raises(Stage1SyntheticError, match="attachments_disabled"):
            adapter.submit_stage1_synthetic(
                fixture_id="FIXTURE-CA-001-SYNTHETIC",
                payload={**SYNTHETIC_CLAIMANT_FIXTURES["FIXTURE-CA-001-SYNTHETIC"], "attachments": ["a.pdf"]},
                idempotency_key="idem-3",
            )

    def test_proposal_and_feedback_exercise_failure_and_retry(self):
        prop = ProposalIntakeAdapter()
        payload = copy.deepcopy(SYNTHETIC_PROPOSAL_FIXTURES["FIXTURE-PROP-SYNTHETIC-01"])
        with pytest.raises(RuntimeError, match="simulated_provider_unavailable"):
            prop.submit_stage1_synthetic(
                fixture_id="FIXTURE-PROP-SYNTHETIC-01",
                payload=payload,
                idempotency_key="prop-1",
                simulate_failure=True,
            )
        ok = prop.submit_stage1_synthetic(
            fixture_id="FIXTURE-PROP-SYNTHETIC-01",
            payload=payload,
            idempotency_key="prop-1",
            simulate_failure=False,
        )
        assert ok.status == "SYNTHETIC_DEMO_ACCEPTED"

        fb = FeedbackIntakeAdapter()
        with pytest.raises(Stage1SyntheticError):
            fb.submit_stage1_synthetic(
                fixture_id="FIXTURE-FEEDBACK-SYNTHETIC",
                issue_code="FREEFORM-USER-TEXT",
                idempotency_key="fb-1",
            )
        fb_ok = fb.submit_stage1_synthetic(
            fixture_id="FIXTURE-FEEDBACK-SYNTHETIC",
            issue_code="SYNTHETIC-MOBILE-REFLOW",
            idempotency_key="fb-2",
        )
        assert fb_ok.simulated is True

