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
    reconcile_merged_pr_vs_kitchen_tickets,
    verify_claim_mirror_recovery,
    verify_recipe_draft_binding,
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
    row = {"ticket_id": "T", "status": "OPEN", "revision": "before"}
    active = claim_row("worker-a", "op1", "before", "rev-1")
    claimed = enforce_claim_integrity(
        row, actor="worker-a", action="claim", claim_revision="before", expected_revision="before",
        operation_id="op1", readback_row=active, written_revision="rev-1",
    )
    assert claimed["accepted"] and claimed["resulting_claim"] == active
    assert not claimed["work_authority"]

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
        operation_id="op1", receipt_id="proof", written_revision="rev-2",
        readback_row=release_row(active),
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


def test_reconcile_merged_pr_vs_kitchen_tickets_models_real_discrepancies(snapshot):
    work_rows = [
        {
            "Ticket": "RD-MEMEX-2560",
            "Status": "OPEN",
            "pr": 2560,
            "failure_tags": ["CI_FAILED_SCOPE_GATE"],
        },
        {
            "Ticket": "MALL-PLAY-MOBILE-2565",
            "Status": "CLAIMED",
            "Owner": "agent-1",
            "pr": 2565,
            "failure_tags": ["HOLD_DO_NOT_MERGE"],
            "held_scopes": ["physical_iphone_acceptance"],
        },
        {
            "Ticket": "RD-WORKER-2554",
            "Status": "CLAIMED",
            "Owner": "agent-2",
            "pr": 2554,
            "held_scopes": ["platform_wsp62_monoliths"],
        },
        {
            "Ticket": "EDUIT-TILE-2571",
            "Status": "OPEN",
            "pr": 2571,
            "failure_tags": ["SECURITY_GATE_BLOCKED_UNVERIFIED"],
        },
    ]
    prs = [
        {"number": 2560, "state": "MERGED", "main_verified": True, "independent_review_verified": True, "headRefOid": "a" * 40},
        {"number": 2565, "state": "MERGED", "main_verified": True, "independent_review_verified": True, "headRefOid": "b" * 40},
        {"number": 2554, "state": "MERGED", "main_verified": True, "independent_review_verified": True, "headRefOid": "c" * 40},
        {"number": 2571, "state": "MERGED", "main_verified": False, "independent_review_verified": False, "headRefOid": "d" * 40},
    ]
    results = {r["ticket_id"]: r for r in reconcile_merged_pr_vs_kitchen_tickets(work_rows, prs)}

    # #2560 stale CI_FAILED_SCOPE_GATE after verified merge
    assert results["RD-MEMEX-2560"]["codes"] == ("stale_kitchen_after_verified_merge",)
    assert results["RD-MEMEX-2560"]["auto_close_allowed"] is False
    assert results["RD-MEMEX-2560"]["work_authority"] is False

    # #2565 and #2554 preserve held_scopes fail-closed
    for ticket_id, expected_hold in (
        ("MALL-PLAY-MOBILE-2565", ("physical_iphone_acceptance",)),
        ("RD-WORKER-2554", ("platform_wsp62_monoliths",)),
    ):
        assert results[ticket_id]["codes"] == ("stale_kitchen_after_verified_merge",)
        assert results[ticket_id]["held_scopes"] == expected_hold
        assert results[ticket_id]["reconciliation_action"] == "record_merge_receipt_preserve_holds"
        assert results[ticket_id]["auto_close_allowed"] is False
        assert results[ticket_id]["closure_allowed"] is False
        assert results[ticket_id]["work_authority"] is False

    # #2571 unverified main CI blocks closure, then verified rerun flags stale row
    assert results["EDUIT-TILE-2571"]["codes"] == ("post_merge_main_ci_unverified",)
    assert results["EDUIT-TILE-2571"]["closure_allowed"] is False
    prs[3].update(main_verified=True, independent_review_verified=True)
    rerun = {r["ticket_id"]: r for r in reconcile_merged_pr_vs_kitchen_tickets(work_rows, prs)}
    assert rerun["EDUIT-TILE-2571"]["codes"] == ("stale_kitchen_after_verified_merge",)

    # Wired into audit() without leaking raw ticket IDs or tags
    snapshot["work"].extend(work_rows)
    snapshot["claims"] = [{"Ticket": "MALL-PLAY-MOBILE-2565", "Owner": "agent-1"}, {"Ticket": "RD-WORKER-2554", "Owner": "agent-2"}]
    snapshot["prs"].extend(prs)
    audit_patterns = audit(snapshot)
    audit_codes = {p.error_message for p in audit_patterns}
    assert "stale_kitchen_after_verified_merge" in audit_codes
    serialized = json.dumps([p.to_dict() for p in audit_patterns])
    assert "RD-MEMEX-2560" not in serialized and "CI_FAILED_SCOPE_GATE" not in serialized


def test_verify_recipe_draft_binding_and_claim_mirror_recovery():
    # Edit-in-place rotates message_id on the same stable draft_id -> single recipe, 0 duplicates.
    edited = verify_recipe_draft_binding(
        [
            {"draft_id": "r-stable-1", "message_id": "msg-1", "ticket_id": "K-1", "owner": "0102-TERTIA", "status": "DRAFT"},
            {"draft_id": "r-stable-1", "message_id": "msg-2", "ticket_id": "K-1", "owner": "0102-TERTIA", "status": "DRAFT"},
        ],
        expected_draft_id="r-stable-1",
        expected_ticket_id="K-1",
        expected_owner="0102-TERTIA",
        previous_message_id="msg-1",
    )
    assert edited["valid"] is True
    assert edited["decision"] == "ADMITTED"
    assert edited["message_id"] == "msg-2"
    assert edited["message_id_rotated"] is True
    assert edited["recipe_count"] == 1
    assert edited["duplicate_dispatches"] == 0

    # Predecessor-only owner/order mismatch -> HOLD_FOR_CORRECTION.
    predecessor = verify_recipe_draft_binding(
        [{"draft_id": "r-old", "message_id": "msg-old", "ticket_id": "ONBOARD-1", "owner": "GENERIC", "predecessor_only": True, "status": "DRAFT"}],
        expected_draft_id="r-old",
        expected_ticket_id="BUILD-2",
        expected_owner="0102-TERTIA",
    )
    assert predecessor["valid"] is False
    assert predecessor["decision"] == "HOLD_FOR_CORRECTION"
    assert {"predecessor_only_draft", "order_mismatch", "owner_mismatch"} <= set(predecessor["reasons"])

    # Multi-recipient draft fails closed.
    multi_rcpt = verify_recipe_draft_binding(
        [{"draft_id": "r-rcpt", "message_id": "msg-9", "ticket_id": "K-2", "owner": "0102-W3", "To": ["a@example.invalid", "b@example.invalid"]}],
        expected_draft_id="r-rcpt",
        expected_ticket_id="K-2",
        expected_owner="0102-W3",
    )
    assert multi_rcpt["valid"] is False
    assert "multi_recipient_or_external_draft" in multi_rcpt["reasons"]

    # An attempt alone cannot elect a winner.
    attempts = [dict(actor=a, claim_revision="before", operation_id=op)
                for a, op in (("worker-a", "op1"), ("worker-b", "op2"))]
    row = {"ticket_id": "T", "status": "OPEN", "revision": "before"}
    args = dict(root_drive_row=row, required_revision="before")
    assert not verify_claim_mirror_recovery(attempts, **args)["accepted"]
    observed = claim_row("worker-b", "op2")
    for order in (attempts, attempts[::-1]):
        result = verify_claim_mirror_recovery(order, **args, written_revision="after",
                                              readback_row=observed)
        assert result["winners"] == ("worker-b",)
        assert len(result["rejected"]) == 1
        assert result["work_authority"] is False
    legacy = dict(ticket_id="T", owner="worker-b", released=False, unique=True)
    kwargs = dict(**args, action="mirror", legacy_gmail_claim=legacy, operation_id="op2",
                  written_revision="after", readback_row=observed)
    assert verify_claim_mirror_recovery(**kwargs)["mirror_count"] == 1
    for change in (dict(unique=False), dict(ticket_id="X"), dict(released=True)):
        assert not verify_claim_mirror_recovery(**dict(kwargs, legacy_gmail_claim=legacy | change))["accepted"]


def claim_row(actor="A", op="op", before="before", after="after"):
    return dict(ticket_id="T", status="CLAIMED", owner=actor, claimant=actor, active=True,
                claim_state="ACTIVE", claim_op_id=op, claim_revision=before, revision=after)


def release_row(active):
    return dict(active, status="RELEASED", active=False, claim_state="RELEASED",
                revision="rev-2", receipt_id="proof")


@pytest.mark.parametrize("change", [
    {"claim_state": "ACTIVE", "claimant": "A", "owner": "parent"},
    {"scope": {"state": "CLAIMED", "claimant": "A"}},
    {"history": [{"claim": {"active": True}}]},
    {"claim_state": "RELEASED", "claimant": "A"},
    {"active": True, "expiry": "2000-01-01"}, {"active": 0},
    {"status": "BLOCKED"}, {"status": "VERIFY"}, {"status": "CLAIMED:worker"},
    {"status": "DONE"}, {"status": ""}, {"revision": "other"}, {"owner": "B"},
    {"assigned_owner": "B"}, {"ticket_id": ""}, {"id": "different"}, {"hold": True},
])
def test_raw_or_ineligible_claim_never_wins(change):
    row = dict(ticket_id="T", status="OPEN", revision="before") | change
    frozen = json.loads(json.dumps(row))
    result = enforce_claim_integrity(row, actor="A", action="claim", claim_revision="before",
                                     expected_revision="before", operation_id="op",
                                     readback_row=claim_row(), written_revision="after")
    assert not result["accepted"] and not result["work_authority"]
    assert row == result["resulting_claim"] == frozen


@pytest.mark.parametrize("change", [
    {"claim_op_id": "retry"}, {"owner": "B"}, {"claimant": "B"}, {"ticket_id": "X"},
    {"revision": "before"}, {"revision": "newer"}, {"claim_revision": "older"},
    {"claim_state": "RELEASED"}, {"active": 1}, {"scope": {"state": "ACTIVE"}},
])
def test_wrong_readback_cannot_win(change):
    row = dict(ticket_id="T", status="OPEN", revision="before")
    result = verify_claim_mirror_recovery(
        [dict(actor="A", claim_revision="before", operation_id="op")],
        root_drive_row=row, required_revision="before", readback_row=claim_row() | change,
        written_revision="after",
    )
    assert not result["accepted"] and not result["winners"]


def test_release_bound_to_owner_operation_receipt_and_fresh_readback():
    row = claim_row()
    args = dict(root_drive_row=row, required_revision="after", action="release", actor="A",
                operation_id="op", receipt_id="proof", written_revision="rev-2",
                readback_row=release_row(row))
    assert verify_claim_mirror_recovery(**args)["accepted"]
    for change in (dict(actor="B"), dict(operation_id="old"), dict(receipt_id=None),
                   dict(receipt_id="other"), dict(readback_row=None), dict(required_revision="stale"),
                   dict(action="unknown"), dict(root_drive_row=row | {"claimant": "B"})):
        assert not verify_claim_mirror_recovery(**(args | change))["accepted"]


def test_attempt_scope_replay_and_missing_record():
    attempt = dict(actor="A", claim_revision="before", operation_id="op")
    args = dict(root_drive_row=dict(ticket_id="T", status="OPEN", revision="before"),
                required_revision="before", written_revision="after", readback_row=claim_row())
    for attempts in ([attempt, attempt], [attempt | {"ticket_id": "X"}],
                     [attempt | {"observed_revision": "stale"}], [attempt | {"assigned_owner": "B"}]):
        assert not verify_claim_mirror_recovery(attempts, **args)["accepted"]
    for change in (dict(operation_id="other"), dict(actor="B"), dict(written_revision=None),
                   dict(root_drive_row=None), dict(root_drive_row=args["root_drive_row"] | {"scope": {}})):
        assert not verify_claim_mirror_recovery([attempt], **(args | change))["accepted"]


def test_assigned_actor_must_retain_assignment_and_prove_write():
    before = dict(ticket_id="T", status="OPEN", assigned_owner="A", revision="before")
    args = dict(actor="A", action="claim", operation_id="op", claim_revision="before",
                expected_revision="before", written_revision="after")
    assert not enforce_claim_integrity(before, **args)["accepted"]
    assert not enforce_claim_integrity(before, readback_row=claim_row(), **args)["accepted"]
    observed = claim_row() | {"assigned_owner": "A"}
    assert enforce_claim_integrity(before, readback_row=observed, **args)["accepted"]
    assert not enforce_claim_integrity(observed, readback_row=observed, **args)["accepted"]
