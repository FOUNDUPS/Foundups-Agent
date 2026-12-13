"""Tests for FOUNDUP_MEMEX_CURRENT_STATE_ASSEMBLY_PHASE1 adapter."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from holo_index.memex_projection_adapter import project_foundup_memex_to_holoindex_shadow
from holo_index.memex_query_routing import build_memex_projection_query_receipt
from modules.communication.moltbot_bridge.src.foundup_memex_current_state import (
    assemble_foundup_memex_current_state,
)

from modules.communication.moltbot_bridge.src.foundup_memex_current_state import (
    TicketRevision, recall_foundup_memex_ticket,
)
from modules.communication.moltbot_bridge.tests.test_foundup_brain_current_state import (
    EXPIRED_NOW, FOUNDUP_ID, VALID_NOW, _identity, _roadmap, _snapshot,
)


import ast
from pathlib import Path
from unittest.mock import patch

from modules.communication.moltbot_bridge.src import foundup_memex_current_state as memex
from modules.communication.moltbot_bridge.src.foundup_brain_current_state import (
    FOUNDUP_BRAIN_VIEW_ACCEPTED,
    FOUNDUP_BRAIN_VIEW_REJECTED,
    FOUNDUP_BRAIN_VIEW_SCHEMA_VERSION,
    FoundUpBrainAssemblyResult,
    FoundUpBrainView,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
MODULE_PATH = (
    REPO_ROOT
    / "modules"
    / "communication"
    / "moltbot_bridge"
    / "src"
    / "foundup_memex_current_state.py"
)


def test_memex_aliases_preserve_existing_brain_contract() -> None:
    assert memex.FOUNDUP_MEMEX_VIEW_SCHEMA_VERSION == FOUNDUP_BRAIN_VIEW_SCHEMA_VERSION
    assert memex.FOUNDUP_MEMEX_VIEW_ACCEPTED == FOUNDUP_BRAIN_VIEW_ACCEPTED
    assert memex.FOUNDUP_MEMEX_VIEW_REJECTED == FOUNDUP_BRAIN_VIEW_REJECTED
    assert memex.FoundUpMemexView is FoundUpBrainView
    assert memex.FoundUpMemexAssemblyResult is FoundUpBrainAssemblyResult


def test_memex_adapter_delegates_exact_inputs_without_new_authority() -> None:
    sentinel = object()
    snapshot = object()
    identity = {"foundup_id": "foundups-agent", "name": "Foundups Agent"}
    roadmap = {"foundup_id": "foundups-agent", "roadmap_id": "r1"}
    outcomes = ({"foundup_id": "foundups-agent", "outcome_id": "o1"},)

    with patch.object(memex, "assemble_foundup_brain_current_state", return_value=sentinel) as delegate:
        result = memex.assemble_foundup_memex_current_state(
            foundup_id="foundups-agent",
            snapshot=snapshot,
            identity=identity,
            roadmap_state=roadmap,
            verified_outcomes=outcomes,
            now_iso="2026-07-14T00:00:00+00:00",
            resident_mode=True,
            legacy_single_foundup_compatibility=False,
            policy_foundup_scope=("foundups-agent",),
        )

    assert result is sentinel
    delegate.assert_called_once_with(
        foundup_id="foundups-agent",
        snapshot=snapshot,
        identity=identity,
        roadmap_state=roadmap,
        verified_outcomes=outcomes,
        now_iso="2026-07-14T00:00:00+00:00",
        resident_mode=True,
        legacy_single_foundup_compatibility=False,
        policy_foundup_scope=("foundups-agent",),
    )


def test_memex_adapter_has_no_execution_or_governance_imports() -> None:
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)

    forbidden = {
        "subprocess",
        "os",
        "requests",
        "httpx",
        "sqlite3",
        "modules.infrastructure.wre_core",
        "modules.infrastructure.instance_lock",
    }
    assert imported.isdisjoint(forbidden)

    source = MODULE_PATH.read_text(encoding="utf-8").lower()
    assert "cabr" in source
    assert "no cabr" in source
    assert "delegate" in source
    assert "authority is inferred" in source


NOW = datetime.fromisoformat(VALID_NOW)


def event(revision, status, seconds=0, **extra):
    return TicketRevision(revision, NOW - timedelta(seconds=seconds), {
        "schema": "0102_moshpit_ticket_v1", "id": "TEST-12", "project": "DEMO",
        "status": status, "task": "private prose", **extra,
    })


def recall(*events, **changes):
    args = dict(
        foundup_id=FOUNDUP_ID, project="DEMO", ticket_id="TEST-12", revisions=events,
        expected_revision="r2", project_scope={"DEMO": FOUNDUP_ID},
        work_order_bindings={("DEMO", "TEST-12"): "work-1"},
        now=NOW, snapshot=_snapshot(), identity=_identity(), roadmap_state=_roadmap(),
    )
    return recall_foundup_memex_ticket(**{**args, **changes})


def test_newer_reopen_survives_old_done_and_duplicate_reads():
    old = event("r1", "DONE", 10, verified=True)
    result = recall(event("r2", "REOPENED", owner="demo-worker"), old, old)
    assert [e["status"] for e in result["history"]] == ["DONE", "REOPENED"]
    assert result["reported_owner"] == "demo-worker"
    assert result["verified_work_outcomes"] == ()
    assert not result["work_authority"] and not result["memory_write"]
    assert "private prose" not in str(result)


def test_claims_are_scoped_and_done_does_not_certify_work():
    snapshot = _snapshot(worker_claims=[
        {"foundup_id": f, "work_order_id": w, "claim_id": f + w, "status": "ACTIVE"}
        for f, w in [(FOUNDUP_ID, "work-1"), ("other", "work-1"), (FOUNDUP_ID, "work-10")]
    ])
    result = recall(event("r2", "DONE", verification_receipt_id="forged"), snapshot=snapshot)
    assert result["active_claim_count"] == 1
    assert result["review_reasons"] == (
        "terminal_ticket_with_outstanding_work", "completion_without_verified_outcome",
    )


@pytest.mark.parametrize("changes,reason", [
    ({"expected_revision": "r3"}, "stale_ticket_revision"),
    ({"project_scope": {}}, "not_authorized"),
    ({"work_order_bindings": {}}, "not_bound"),
    ({"now": datetime.fromisoformat(EXPIRED_NOW)}, "snapshot_expired"),
    ({"verified_outcomes": ({"accepted": True},)}, "runtime_binding_required"),
])
def test_fail_closed(changes, reason):
    with pytest.raises(ValueError, match=reason):
        recall(event("r2", "DONE"), **changes)


def test_no_implicit_resolution_by_input_order():
    with pytest.raises(ValueError, match="ambiguous"):
        recall(event("r2", "OPEN"), event("r1", "DONE"))
    with pytest.raises(ValueError, match="contradictory"):
        recall(event("r2", "OPEN"), event("r2", "DONE"))
    with pytest.raises(ValueError, match="scope_mismatch"):
        recall(event("r2", "DONE", project="OTHER"))


def test_kitchen_id_resolves_to_scoped_brain_work_in_holoindex():
    snapshot = _snapshot(queue_items=[
        {"foundup_id": FOUNDUP_ID, "work_order_id": "work-1", "queue_item_id": "item-1"},
    ])
    ticket = recall(event("r2", "OPEN"), snapshot=snapshot)
    assert ticket["queued_count"] == 1
    brain = assemble_foundup_memex_current_state(
        foundup_id=FOUNDUP_ID, snapshot=snapshot, identity=_identity(),
        roadmap_state=_roadmap(), now_iso=VALID_NOW, policy_foundup_scope=(FOUNDUP_ID,),
    )
    assert brain.view.foundup_brain_view_id == ticket["brain_view_id"]
    projection = project_foundup_memex_to_holoindex_shadow(
        memex_view=brain.view.to_dict(), source_scope="foundup:" + FOUNDUP_ID,
        source_revision="test-revision", allowed_foundup_ids=(FOUNDUP_ID,),
        holoindex_generation_id="test-generation", now_iso=VALID_NOW,
    )
    receipt = build_memex_projection_query_receipt(query=ticket["holoindex_query"], projection=projection)
    assert receipt["retrieval_verdict"] == "FOUND"
    assert len(receipt["hits"]) == 1
    assert receipt["hits"][0]["evidence_ref"].endswith(":current_state")


def test_same_revision_polled_again_preserves_first_observation():
    res = recall(event("r1", "OPEN", 1), event("r2", "CLAIMED"), event("r1", "OPEN", 20))
    assert len(res["history"]) == 2
    assert res["history"][0]["observed_at"] == (NOW - timedelta(seconds=20)).isoformat()


def test_old_outcome_cannot_verify_reopened_attempt():
    from types import SimpleNamespace
    from modules.communication.moltbot_bridge.src.foundup_memex_ticket_recall import reconcile_ticket

    history = recall(event("r0", "DONE", 20), event("r1", "REOPENED", 10), event("r2", "DONE"))["history"]
    def proof(outcome_id):
        return dict(foundup_id=FOUNDUP_ID, work_order_id="work-1", scope_origin="verified_capability",
                    accepted=True, held_out_passed=True, head_sha="test-head", outcome_id=outcome_id,
                    verification_receipt_id="verifier", held_out_receipt_id="gate", verified_at=VALID_NOW)
    view = SimpleNamespace(current_state=dict(active_work=[], queued_work=[], work_state_revision="r"),
                           foundup_id=FOUNDUP_ID, snapshot_id="s", foundup_brain_view_id="v",
                           verified_outcomes=(proof("old"),))
    def check():
        return reconcile_ticket(view, history, ticket_id="TEST-12", work_order_id="work-1", expected_outcome_id="new")
    assert check()["review_reasons"] == ("completion_without_verified_outcome",)
    view.verified_outcomes += (proof("new"),)
    assert not check()["review_reasons"]
    assert [p["outcome_id"] for p in check()["current_revision_outcomes"]] == ["new"]


def test_reopened_ticket_cannot_be_closed_by_stale_revision_binding_in_recall():
    reopened = recall(
        event("r0", "DONE", 20),
        event("r1", "REOPENED", 10),
        expected_revision="r1",
        revision_outcomes={("DEMO", "TEST-12", "r0"): "old"},
    )
    assert reopened["reported_status"] == "REOPENED"
    assert reopened["current_revision_outcomes"] == ()
    assert not reopened["review_reasons"]

    reclosed = recall(
        event("r0", "DONE", 20),
        event("r1", "REOPENED", 10),
        event("r2", "DONE"),
        expected_revision="r2",
        revision_outcomes={("DEMO", "TEST-12", "r0"): "old"},
    )
    assert reclosed["reported_status"] == "DONE"
    assert reclosed["current_revision_outcomes"] == ()
    assert reclosed["review_reasons"] == ("completion_without_verified_outcome",)


def test_unchanged_revision_poll_does_not_duplicate_work_while_conflicts_stay_distinct():
    from types import SimpleNamespace
    from modules.communication.moltbot_bridge.src.foundup_memex_ticket_recall import reconcile_ticket

    snapshot = _snapshot(queue_items=[
        {"foundup_id": FOUNDUP_ID, "work_order_id": "work-1", "queue_item_id": "item-1"},
    ])
    res = recall(
        event("r1", "OPEN", 20),
        event("r1", "OPEN", 5),
        event("r2", "CLAIMED", owner="demo-worker"),
        snapshot=snapshot,
    )
    assert [e["revision"] for e in res["history"]] == ["r1", "r2"]
    assert res["history"][0]["observed_at"] == (NOW - timedelta(seconds=20)).isoformat()
    assert res["queued_count"] == 1
    assert res["active_claim_count"] == 0
    assert res["review_reasons"] == ()

    with pytest.raises(ValueError, match="contradictory_ticket_revision"):
        recall(
            event("r2", "CLAIMED", 5, owner="worker-a"),
            event("r2", "CLAIMED", owner="worker-b"),
        )

    missing_owner = recall(event("r2", "CLAIMED"))
    assert missing_owner["review_reasons"] == ("claim_owner_missing",)

    def proof(outcome_id, head_sha):
        return dict(
            foundup_id=FOUNDUP_ID, work_order_id="work-1", scope_origin="verified_capability",
            accepted=True, held_out_passed=True, head_sha=head_sha, outcome_id=outcome_id,
            verification_receipt_id="verifier", held_out_receipt_id="gate", verified_at=VALID_NOW,
        )

    conflict_view = SimpleNamespace(
        current_state=dict(
            active_work=[
                {"work_order_id": "work-1", "claim_id": "c1"},
                {"work_order_id": "work-1", "claim_id": "c2"},
            ],
            queued_work=[],
            work_state_revision="r",
        ),
        foundup_id=FOUNDUP_ID,
        snapshot_id="s",
        foundup_brain_view_id="v",
        verified_outcomes=(proof("o1", "head-a"), proof("o2", "head-b")),
    )
    conflict = reconcile_ticket(
        conflict_view,
        recall(event("r2", "DONE"))["history"],
        ticket_id="TEST-12",
        work_order_id="work-1",
        expected_outcome_id="o2",
    )
    assert conflict["review_reasons"] == (
        "terminal_ticket_with_outstanding_work",
        "multiple_claims",
        "multiple_verified_heads",
    )


def test_replayed_and_stale_outcome_receipts_and_readback_mismatch_fail_closed():
    from types import SimpleNamespace
    from modules.communication.moltbot_bridge.src.foundup_memex_ticket_recall import reconcile_ticket

    def proof(outcome_id, receipt_id, verified_at):
        return dict(
            foundup_id=FOUNDUP_ID,
            work_order_id="work-1",
            scope_origin="verified_capability",
            accepted=True,
            held_out_passed=True,
            head_sha="head-a",
            outcome_id=outcome_id,
            verification_receipt_id=receipt_id,
            held_out_receipt_id="gate-" + receipt_id,
            verified_at=verified_at,
        )

    done_history = recall(event("r2", "DONE"))["history"]
    reopened_history = recall(
        event("r0", "DONE", 30),
        event("r1", "REOPENED", 10),
        event("r2", "DONE", 0),
    )["history"]

    # Replayed receipt_id is rejected even when expected_outcome_id matches.
    view_replayed = SimpleNamespace(
        current_state=dict(active_work=[], queued_work=[], work_state_revision="r"),
        foundup_id=FOUNDUP_ID,
        snapshot_id="s",
        foundup_brain_view_id="v",
        verified_outcomes=(proof("o-cur", "rcpt-used", VALID_NOW),),
    )
    replayed = reconcile_ticket(
        view_replayed,
        done_history,
        ticket_id="TEST-12",
        work_order_id="work-1",
        expected_outcome_id="o-cur",
        consumed_receipt_ids=("rcpt-used",),
    )
    assert replayed["current_revision_outcomes"] == ()
    assert replayed["review_reasons"] == (
        "replayed_outcome_receipt",
        "completion_without_verified_outcome",
    )

    # Outcome verified before latest REOPENED event is rejected as stale.
    view_stale = SimpleNamespace(
        current_state=dict(active_work=[], queued_work=[], work_state_revision="r"),
        foundup_id=FOUNDUP_ID,
        snapshot_id="s",
        foundup_brain_view_id="v",
        verified_outcomes=(proof("o-stale", "rcpt-fresh", (NOW - timedelta(seconds=20)).isoformat()),),
    )
    stale = reconcile_ticket(
        view_stale,
        reopened_history,
        ticket_id="TEST-12",
        work_order_id="work-1",
        expected_outcome_id="o-stale",
    )
    assert stale["current_revision_outcomes"] == ()
    assert stale["review_reasons"] == (
        "stale_outcome_receipt",
        "completion_without_verified_outcome",
    )

    # Reciprocal work-order readback passes when valid draft matches, and flags mismatch otherwise.
    valid_readback = {
        "is_draft": True,
        "recipients": [],
        "ticket_id": "TEST-12",
        "work_order_id": "work-1",
        "revision": "r2",
    }
    clean = recall(
        event("r2", "OPEN"),
        work_order_readback=valid_readback,
    )
    assert clean["review_reasons"] == ()

    bad_readback = recall(
        event("r2", "OPEN"),
        work_order_readback={**valid_readback, "revision": "r1"},
    )
    assert bad_readback["review_reasons"] == ("admission_readback_mismatch",)


def test_memex_ticket_reconcile_merged_pr_and_preserved_holds():
    from types import SimpleNamespace
    from modules.communication.moltbot_bridge.src.foundup_memex_ticket_recall import (
        reconcile_merged_pr_vs_kitchen_tickets,
        reconcile_ticket,
    )

    pr_2560 = {"number": 2560, "state": "MERGED", "main_verified": True, "independent_review_verified": True}
    pr_2565 = {"number": 2565, "state": "MERGED", "main_verified": True, "independent_review_verified": True}
    pr_2554 = {"number": 2554, "state": "MERGED", "main_verified": True, "independent_review_verified": True}
    pr_2571_unverified = {"number": 2571, "state": "MERGED", "main_verified": False, "independent_review_verified": False}
    pr_2571_verified = {"number": 2571, "state": "MERGED", "main_verified": True, "independent_review_verified": True}

    res_2560 = reconcile_merged_pr_vs_kitchen_tickets(
        {"Ticket": "RD-MEMEX-2560", "Status": "OPEN", "failure_tags": ["CI_FAILED_SCOPE_GATE"]},
        pr_2560,
    )
    assert res_2560["reasons"] == ("stale_kitchen_after_verified_merge",)
    assert res_2560["auto_close_allowed"] is False

    res_2565 = reconcile_merged_pr_vs_kitchen_tickets(
        {"Ticket": "MALL-PLAY-MOBILE-2565", "Status": "CLAIMED", "held_scopes": ["physical_iphone_acceptance"]},
        pr_2565,
    )
    assert res_2565["reconciliation_action"] == "record_merge_receipt_preserve_holds"
    assert res_2565["held_scopes"] == ("physical_iphone_acceptance",)
    assert res_2565["closure_allowed"] is False and res_2565["auto_close_allowed"] is False

    res_2554 = reconcile_merged_pr_vs_kitchen_tickets(
        {"Ticket": "RD-WORKER-2554", "Status": "CLAIMED", "held_scopes": ["platform_wsp62_monoliths"]},
        pr_2554,
    )
    assert res_2554["reconciliation_action"] == "record_merge_receipt_preserve_holds"
    assert res_2554["held_scopes"] == ("platform_wsp62_monoliths",)

    assert reconcile_merged_pr_vs_kitchen_tickets({"Ticket": "EDUIT-2571", "Status": "OPEN"}, pr_2571_unverified)["reasons"] == (
        "post_merge_main_ci_unverified",
    )
    assert reconcile_merged_pr_vs_kitchen_tickets({"Ticket": "EDUIT-2571", "Status": "OPEN"}, pr_2571_verified)["reasons"] == (
        "stale_kitchen_after_verified_merge",
    )

    view = SimpleNamespace(
        current_state=dict(active_work=[], queued_work=[], work_state_revision="r"),
        foundup_id=FOUNDUP_ID, snapshot_id="s", foundup_brain_view_id="v", verified_outcomes=(),
    )
    rec = reconcile_ticket(
        view,
        recall(event("r2", "OPEN"))["history"],
        ticket_id="TEST-12",
        work_order_id="work-1",
        merged_pr=pr_2565,
        held_scopes=("physical_iphone_acceptance",),
        stale_tags=("HOLD_DO_NOT_MERGE",),
    )
    assert "stale_kitchen_after_verified_merge" in rec["review_reasons"]
    assert rec["work_authority"] is False
