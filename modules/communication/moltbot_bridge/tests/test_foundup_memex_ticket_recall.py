"""Kitchen reports are evidence, never permission or verification."""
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
