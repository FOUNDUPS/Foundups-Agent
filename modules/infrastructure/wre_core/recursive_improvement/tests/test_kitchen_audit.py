"""Synthetic checks for the read-only Kitchen comparison."""

from datetime import datetime, timedelta, timezone
from io import StringIO
import json

import pytest

from modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit import (
    audit,
    build_trash_can_learning_records,
    emit_trash_can_learning_to_engine,
    enforce_claim_integrity,
    main,
    verify_work_order_admission,
)
from modules.infrastructure.wre_core.recursive_improvement.src.learning import RecursiveLearningEngine


@pytest.fixture
def snapshot():
    return dict(
        menu=[{
            "Key": "sample", "Kitchen order": "EXAMPLE", "scope": "public",
            "Ready?": "Yes", "Subdomain?": "Yes", "Landing page?": "Yes",
            "Pop-up?": "Yes", "Theme skill?": "Yes", "Mall opens?": "Yes",
            "identity": True, "guest": True, "member": True, "tenant": True, "tls": True,
            "pr": 100, "reviewed_head": "a" * 40,
        }],
        work=[{"Ticket": "EXAMPLE", "Status": "DONE", "Owner": "worker"}],
        claims=[], pr_review=[],
        prs=[dict(number=100, state="MERGED", main_verified=True, headRefOid="a" * 40)],
    )


def codes(snapshot):
    return {p.error_message for p in audit(snapshot)}


def test_consistent_snapshot_is_read_only(snapshot):
    before = json.dumps(snapshot)
    assert audit(snapshot) == []
    assert json.dumps(snapshot) == before


@pytest.mark.parametrize("owners", [[], ["someone"], ["worker", "worker"]])
def test_claim_agreement(snapshot, owners):
    snapshot["work"][0]["Status"] = "CLAIMED"
    snapshot["claims"] = [dict(Ticket="EXAMPLE", Owner=o) for o in owners]
    assert "claim_disagreement" in codes(snapshot)


def test_private_values_never_returned(snapshot):
    snapshot["claims"] = [dict(Ticket="private", Owner="secret")]
    result = json.dumps([p.to_dict() for p in audit(snapshot)])
    assert "orphan_claim" in result and "secret" not in result and "private" not in result


def test_open_pr_cannot_complete_work(snapshot):
    snapshot["prs"][0].update(state="OPEN", mergeStateStatus="DIRTY")
    assert {"open_pr", "blocked_pr", "review_pending", "completion_conflict"} <= codes(snapshot)


@pytest.mark.parametrize("field", ["tls", "guest", "member", "identity", "tenant", "Pop-up?",
                                   "Theme skill?", "Mall opens?", "Landing page?", "Subdomain?"])
def test_no_single_signal_implies_ready(snapshot, field):
    del snapshot["menu"][0][field]
    assert "completion_conflict" in codes(snapshot)


def test_review_head_and_main_must_be_verified(snapshot):
    snapshot["prs"][0].update(headRefOid="b" * 40, main_verified="true")
    assert {"head_review_needed", "merge_unverified", "completion_conflict"} <= codes(snapshot)


def test_duplicate_rows_and_unknown_pr(snapshot):
    snapshot["menu"] *= 2
    snapshot["prs"][0]["state"] = "OPEN"
    assert {"duplicate_menu_id", "untracked_pr"} <= codes(snapshot)


def test_hold_is_never_ready(snapshot):
    snapshot["menu"][0]["scope"] = "hold"
    assert "hold_conflict" in codes(snapshot)


def test_invalid_input_has_no_echo(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", StringIO('{"secret": 1}'))
    assert main() == 2
    assert json.loads(capsys.readouterr().out) == {"error": "invalid_snapshot"}


def test_all_open_prs_monitored_independently_of_menu(snapshot):
    for number in range(101, 139):
        snapshot["prs"].append(dict(number=number, state="OPEN", headRefOid="c" * 40))
        snapshot["pr_review"].append(dict(PR=str(number), Head="c" * 40))
    assert codes(snapshot) == {"open_pr", "review_pending"}
    snapshot["pr_review"].pop()
    snapshot["pr_review"][0]["Head"] = "d" * 40
    assert {"untracked_pr", "monitor_head_stale"} <= codes(snapshot)


def test_unavailable_monitor_is_not_no_monitors(snapshot):
    del snapshot["pr_review"]
    snapshot["prs"][0]["state"] = "OPEN"
    assert "pr_review_unavailable" in codes(snapshot)
    assert "untracked_pr" not in codes(snapshot)


def test_each_dependency_checked_including_legacy(snapshot):
    row = snapshot["menu"][0]
    row["pr_dependencies"] = [{"pr": 200, "reviewed_head": "b" * 40}]
    assert "pr_missing_or_ambiguous" in codes(snapshot)
    snapshot["prs"].append(dict(number=200, state="MERGED", main_verified=True, headRefOid="b" * 40))
    assert not codes(snapshot)
    snapshot["prs"][0]["state"] = "OPEN"
    assert "merge_unverified" in codes(snapshot)
    snapshot["prs"][0]["state"] = "MERGED"
    snapshot["prs"][1]["headRefOid"] = "c" * 40
    assert {"head_review_needed", "completion_conflict"} <= codes(snapshot)


@pytest.mark.parametrize("status", ["CLAIMED", "CLAIMED:worker 2026-01-01 12:00 JST"])
def test_absent_claim_source_is_not_a_disagreement(snapshot, status):
    snapshot["work"][0]["Status"] = status
    snapshot["menu"][0]["Ready?"] = "No"
    snapshot["claims"] = None
    assert codes(snapshot) == {"claims_unavailable"}
    del snapshot["claims"]
    assert codes(snapshot) == {"claims_unavailable"}
    snapshot["claims"] = []
    assert codes(snapshot) == {"claim_disagreement"}


def test_held_not_applicable(snapshot):
    snapshot["menu"] = [{"Key": "held", "scope": "hold", "Ready?": "N/A"}]
    assert not codes(snapshot)


def test_work_order_reconciliation_catches_can_20261213_001_drift(snapshot):
    # Clean bound work order passes without new violations.
    snapshot["work"][0].update(
        work_order_id="wo-example",
        draft_id="draft-example",
        expected_revision="rev-2",
        section="active_queue",
        Status="CLAIMED",
    )
    snapshot["claims"] = [{"Ticket": "EXAMPLE", "Owner": "worker"}]
    snapshot["menu"][0]["Ready?"] = "No"
    snapshot["work_orders"] = [{
        "work_order_id": "wo-example",
        "draft_id": "draft-example",
        "Ticket": "EXAMPLE",
        "status": "CLAIMED",
        "revision": "rev-2",
        "owner": "worker",
        "readback": {
            "is_draft": True,
            "recipients": [],
            "ticket_id": "EXAMPLE",
            "work_order_id": "wo-example",
            "draft_id": "draft-example",
            "revision": "rev-2",
            "owner": "worker",
        },
    }]
    snapshot["require_reciprocal_readback"] = True
    assert not codes(snapshot)

    # Reproduce CAN-20261213-001 drift: orphan work order, stale active row,
    # misplaced OPEN row, unkeyed row, duplicate work order, and readback mismatch.
    snapshot["work"].extend([
        {"Ticket": "SCORE-1", "Status": "OPEN", "section": "archive_history"},
        {"Ticket": "   ", "Status": "OPEN"},
        {"Ticket": "NOODLE-1", "Status": "DONE", "Owner": "worker", "expected_revision": "rev-3", "section": "active_queue"},
    ])
    snapshot["work_orders"].extend([
        {"work_order_id": "wo-openip-orphan", "draft_id": "d-orphan", "Ticket": "MISSING-TKT", "status": "OPEN", "readback_verified": False},
        {"work_order_id": "wo-noodle", "draft_id": "d-noodle", "Ticket": "NOODLE-1", "status": "ACTIVE", "revision": "rev-1", "owner": "other"},
        {"work_order_id": "wo-example", "draft_id": "d-dup", "Ticket": "EXAMPLE", "status": "CLAIMED", "revision": "rev-2", "readback": {"is_draft": False, "To": ["x@example.invalid"]}},
        {"work_order_id": "", "draft_id": "d-unkeyed", "Ticket": "EXAMPLE"},
    ])
    detected = codes(snapshot)
    assert {
        "orphan_work_order",
        "stale_active_work_order",
        "misplaced_open_row",
        "misplaced_terminal_row",
        "unkeyed_row",
        "duplicate_work_order",
        "work_order_owner_mismatch",
        "missing_reciprocal_readback",
        "admission_readback_mismatch",
    } <= detected
    serialized = json.dumps([p.to_dict() for p in audit(snapshot)])
    assert "MISSING-TKT" not in serialized and "x@example.invalid" not in serialized


def test_verify_work_order_admission_reciprocal_duplicate_and_replay_guards():
    now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    ticket_row = {
        "project": "RED_DOG",
        "ticket_id": "RD-WORKORDER-INTEGRITY-20261213",
        "work_order_id": "wo-rd-1",
        "draft_id": "r8426013940087870476",
        "revision": "1a26e514f43bf769",
        "receipt_id": "rcpt-001",
        "owner": "0102-ANTIGRAVITY",
        "observed_at": now.isoformat(),
    }
    readback = {
        "is_draft": True,
        "recipients": [],
        "ticket_id": "RD-WORKORDER-INTEGRITY-20261213",
        "work_order_id": "wo-rd-1",
        "draft_id": "r8426013940087870476",
        "revision": "1a26e514f43bf769",
        "owner": "0102-ANTIGRAVITY",
    }

    ok = verify_work_order_admission(
        ticket_row, readback, current_revision="1a26e514f43bf769", latest_observed_at=now - timedelta(seconds=5),
    )
    assert ok["admitted"] is True
    assert ok["reasons"] == ()
    assert ok["work_authority"] is False

    # Missing reciprocal readback fails closed.
    missing = verify_work_order_admission(ticket_row, None)
    assert missing["admitted"] is False
    assert "missing_reciprocal_readback" in missing["reasons"]

    # Non-draft or external recipients or mismatched ticket fails closed.
    bad_rb = verify_work_order_admission(
        ticket_row,
        {**readback, "is_draft": False, "To": ["outsider@example.invalid"], "ticket_id": "OTHER"},
    )
    assert bad_rb["admitted"] is False
    assert {"non_draft_work_order", "external_recipients_present", "admission_readback_mismatch"} <= set(bad_rb["reasons"])

    # Duplicate revision/key cannot create duplicate work orders.
    dup = verify_work_order_admission(
        ticket_row,
        readback,
        existing_work_orders=[{
            "project": "RED_DOG",
            "ticket_id": "RD-WORKORDER-INTEGRITY-20261213",
            "work_order_id": "wo-rd-1",
            "draft_id": "r8426013940087870476",
            "revision": "1a26e514f43bf769",
        }],
    )
    assert dup["admitted"] is False
    assert {"duplicate_work_order", "duplicate_revision_key"} <= set(dup["reasons"])

    # Stale and replayed receipts fail closed.
    replay = verify_work_order_admission(
        {**ticket_row, "observed_at": (now - timedelta(seconds=30)).isoformat()},
        readback,
        consumed_receipt_ids=("rcpt-001",),
        current_revision="rev-newer",
        latest_observed_at=now,
    )
    assert replay["admitted"] is False
    assert {"replayed_receipt", "stale_receipt"} <= set(replay["reasons"])


def test_enforce_claim_integrity_preserves_existing_claims_and_rejects_forged_releases():
    claimed = enforce_claim_integrity(
        None, actor="worker-a", action="claim", claim_revision="rev-1", expected_revision="rev-1",
    )
    assert claimed["accepted"] is True
    active = claimed["resulting_claim"]
    assert active["owner"] == "worker-a"

    # Competing claim preserves existing claim intact.
    competing = enforce_claim_integrity(
        active, actor="worker-b", action="claim", claim_revision="rev-2", expected_revision="rev-2",
    )
    assert competing["accepted"] is False
    assert competing["reasons"] == ("claim_already_active",)
    assert competing["resulting_claim"] == active

    # Forged owner release rejected, preserving existing claim.
    forged = enforce_claim_integrity(
        active, actor="worker-b", action="release", claim_revision="rev-1", expected_revision="rev-1",
    )
    assert forged["accepted"] is False
    assert forged["reasons"] == ("forged_owner_release",)
    assert forged["resulting_claim"] == active

    # Stale claim_revision release rejected, preserving existing claim.
    stale_rel = enforce_claim_integrity(
        active, actor="worker-a", action="release", claim_revision="rev-0", expected_revision="rev-1",
    )
    assert stale_rel["accepted"] is False
    assert stale_rel["reasons"] == ("stale_owner_release",)
    assert stale_rel["resulting_claim"] == active

    # Matching owner + revision release succeeds.
    released = enforce_claim_integrity(
        active, actor="worker-a", action="release", claim_revision="rev-1", expected_revision="rev-1",
    )
    assert released["accepted"] is True
    assert released["resulting_claim"]["status"] == "RELEASED"


@pytest.mark.asyncio
async def test_trash_can_structured_learning_emission_reuses_recursive_engine(tmp_path):
    bad_snapshot = {
        "menu": [],
        "work": [{"Ticket": "OPENIP-1", "Status": "OPEN", "section": "archive"}],
        "claims": [],
        "pr_review": [],
        "prs": [],
        "work_orders": [{"work_order_id": "wo-orphan", "Ticket": "MISSING", "status": "OPEN"}],
    }
    patterns = audit(bad_snapshot)
    records = build_trash_can_learning_records(
        patterns,
        can_id="CAN-20261213-001",
        root_cause="missing_reciprocal_admission_readback",
        repair_ticket="RD-WORKORDER-INTEGRITY-20261213",
        regression_ref="test_work_order_reconciliation_catches_can_20261213_001_drift",
        evidence_refs=("HS-001", "OPENIP-FAIL-001"),
    )
    assert records
    assert all(r["schema"] == "trash_can_learning_v1" for r in records)
    assert all(r["learning_only"] is True and r["dispatch_authority"] is False and r["deletion_action"] is False for r in records)

    engine = RecursiveLearningEngine.__new__(RecursiveLearningEngine)
    engine.project_root = tmp_path
    engine.memory_root = tmp_path / "memory"
    engine.memory_root.mkdir(parents=True, exist_ok=True)
    engine.error_patterns = {}
    engine.solutions = {}
    engine.improvements = {}
    engine.cot_traces = {}
    engine.parallel_enabled = False
    engine.mcp_servers = {}
    engine.metrics = {
        "errors_processed": 0, "patterns_extracted": 0, "solutions_generated": 0,
        "improvements_applied": 0, "tokens_saved": None, "total_tokens_saved": 0,
        "token_reduction_measured": False, "learning_velocity": 0.1,
        "cot_reasoning_steps": 0, "test_time_compute": 0,
    }
    improvements = await emit_trash_can_learning_to_engine(
        engine,
        patterns,
        can_id="CAN-20261213-001",
        root_cause="missing_reciprocal_admission_readback",
        repair_ticket="RD-WORKORDER-INTEGRITY-20261213",
        regression_ref="test_work_order_reconciliation_catches_can_20261213_001_drift",
        evidence_refs=("HS-001", "OPENIP-FAIL-001"),
    )
    assert len(improvements) == len(patterns)
    assert all(imp.applied is False for imp in improvements)
    assert engine.metrics["errors_processed"] == len(patterns)
