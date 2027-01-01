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

    # Simultaneous new claim attempts: strictly single winner.
    cas = verify_claim_mirror_recovery(
        [
            {"actor": "worker-1", "claim_revision": "rev-10"},
            {"actor": "worker-2", "claim_revision": "rev-10"},
        ],
        root_drive_row={"ticket_id": "K-1", "status": "OPEN", "revision": "rev-10"},
        required_revision="rev-10",
    )
    assert cas["accepted"] is True
    assert cas["winners"] == ("worker-1",)
    assert cas["rejected"] == ({"actor": "worker-2", "reason": "claim_already_active"},)

    # Legacy mirror recovery requires unique unreleased Gmail claim + required_revision + readback.
    mirror_ok = verify_claim_mirror_recovery(
        root_drive_row={"ticket_id": "HS-1", "status": "OPEN", "assigned_owner": "0102-TERTIA", "revision": "rev-5"},
        required_revision="rev-5",
        legacy_gmail_claim={"ticket_id": "HS-1", "owner": "0102-TERTIA", "released": False, "unique": True},
        readback_row={"ticket_id": "HS-1", "owner": "0102-TERTIA", "status": "CLAIMED", "revision": "rev-6"},
        action="mirror",
    )
    assert mirror_ok["accepted"] is True
    assert mirror_ok["mirror_count"] == 1

    mirror_forged_rel = verify_claim_mirror_recovery(
        root_drive_row={"ticket_id": "HS-1", "status": "CLAIMED", "owner": "0102-TERTIA", "revision": "rev-6"},
        required_revision="rev-6",
        action="release",
        actor="impostor",
    )
    assert mirror_forged_rel["accepted"] is False
    assert mirror_forged_rel["reasons"] == ("forged_owner_release",)


def test_actionable_audit_without_executable_handoff_rsi_regression():
    """CAN-YT-MODULARITY-DEBT-20261227 regression: actionable audits must map to tracked Kitchen tickets."""
    from modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit import (
        verify_actionable_audit_handoff,
    )

    audit_ref = "CAN-YT-MODULARITY-DEBT-20261227"
    unlinked_receipt = {
        "audit_id": audit_ref,
        "actionable": True,
        "roadmap_recorded": True,
        "ticket_id": "",
        "disposition": "ACTIONABLE",
    }

    # 1. Actionable receipt without ticket is detected; repeated ingestion does NOT duplicate counts; no raw ID leak.
    patterns = audit({
        "work": [],
        "claims": [],
        "menu": [],
        "prs": [],
        "actionable_audits": [unlinked_receipt, dict(unlinked_receipt)],
    })
    by_code = {p.error_message: p for p in patterns}
    assert "actionable_audit_without_executable_handoff" in by_code
    assert by_code["actionable_audit_without_executable_handoff"].frequency == 1
    assert audit_ref not in str(by_code["actionable_audit_without_executable_handoff"])

    # Feed into Trash Can RSI learning record builder: strictly learning-only, zero dispatch/deletion authority.
    records = build_trash_can_learning_records(
        [by_code["actionable_audit_without_executable_handoff"]],
        can_id=audit_ref,
        root_cause="actionable_audit_without_executable_handoff",
        repair_ticket="YT-DAE-MODULARITY-20261228",
        regression_ref="test_actionable_audit_without_executable_handoff_rsi_regression",
        evidence_refs=("3aec49c83436315f4b9561ebeea0c83bb344cbe7",),
    )
    assert records
    assert records[0]["schema"] == "trash_can_learning_v1"
    assert records[0]["dispatch_authority"] is False
    assert records[0]["deletion_action"] is False
    assert records[0]["learning_only"] is True

    # 2. Existing equivalent ticket is reused and existing CLAIMED row remains untouched.
    claimed_row = {
        "Ticket": "YT-DAE-MODULARITY-20261228",
        "Status": "CLAIMED",
        "Owner": "0102-ANTIGRAVITY-PC",
        "Location": "active_queue",
    }
    claimed_snapshot = dict(claimed_row)
    linked_receipt = {
        "audit_id": audit_ref,
        "actionable": True,
        "ticket_id": "YT-DAE-MODULARITY-20261228",
    }
    reused = verify_actionable_audit_handoff([linked_receipt, dict(linked_receipt)], [claimed_row])
    assert reused == {
        "status": "PASS",
        "ok": True,
        "missing_handoff_count": 0,
        "self_certified_count": 0,
        "independent_acceptance_missing_count": 0,
        "codes": (),
        "work_authority": False,
    }
    assert claimed_row == claimed_snapshot

    # 3. Unavailable work authority produces UNKNOWN.
    unknown = verify_actionable_audit_handoff([linked_receipt], None)
    assert unknown["status"] == "UNKNOWN"
    assert unknown["ok"] is False
    assert "actionable_audit_authority_unknown" in unknown["codes"]
    assert unknown["work_authority"] is False

    # 4. Audit evidence cannot self-certify completion without independent acceptance.
    self_cert = verify_actionable_audit_handoff(
        [{
            "audit_id": "AUDIT-SELF-1",
            "actionable": True,
            "ticket_id": "T-1",
            "self_certified": True,
            "status": "DONE",
        }],
        [{"Ticket": "T-1", "Status": "DONE", "independent_acceptance": False}],
    )
    assert self_cert["ok"] is False
    assert "actionable_audit_self_certified" in self_cert["codes"]
    assert "actionable_audit_independent_acceptance_missing" in self_cert["codes"]
    assert self_cert["work_authority"] is False

    # 5. Reviewer independence & exact work/revision acceptance through kitchen_audit.audit:
    #    (a) boolean flag alone, (b) blank reviewer identity, (c) author as reviewer,
    #    (d) wrong revision, and (e) valid distinct non-author acceptance on matching revision.
    done_receipt = {
        "audit_id": "AUDIT-DONE-GATE-1",
        "actionable": True,
        "ticket_id": "T-DONE",
    }

    def _audit_done_row(extra: dict) -> set[str]:
        row = {
            "Ticket": "T-DONE",
            "Status": "DONE",
            "section": "archive_history",
            **extra,
        }
        snap = {
            "work": [row],
            "claims": [],
            "menu": [{"Key": "held", "scope": "hold", "Ready?": "N/A"}],
            "pr_review": [],
            "prs": [],
            "actionable_audits": [done_receipt],
        }
        return {p.error_message for p in audit(snap)}

    # (a) Flag alone -> lacks reviewer/revision proof
    assert "actionable_audit_independent_acceptance_missing" in _audit_done_row({
        "independent_acceptance": True,
    })

    # (b) Blank reviewer identity -> rejected
    assert "actionable_audit_independent_acceptance_missing" in _audit_done_row({
        "Owner": "0102-ANTIGRAVITY-PC",
        "review_state": "PASS",
        "independent_reviewer": "   ",
        "candidate_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
        "reviewed_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
    })

    # (c) Author as reviewer (case-insensitive) -> self-review rejected
    self_review_codes = _audit_done_row({
        "Owner": "0102-ANTIGRAVITY-PC",
        "review_state": "PASS",
        "independent_reviewer": "0102-antigravity-pc",
        "candidate_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
        "reviewed_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
    })
    assert "actionable_audit_independent_acceptance_missing" in self_review_codes
    assert "actionable_audit_self_certified" in self_review_codes

    # (d) Wrong revision (stale review SHA != candidate SHA) -> rejected
    assert "actionable_audit_independent_acceptance_missing" in _audit_done_row({
        "Owner": "0102-ANTIGRAVITY-PC",
        "review_state": "PASS",
        "independent_reviewer": "0102-CODEX-PC",
        "candidate_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
        "reviewed_sha": "3aec49c83436315f4b9561ebeea0c83bb344cbe7",
    })

    # (e) Valid distinct non-author reviewer on matching ticket and exact revision -> PASS (0 violations)
    valid_done_row = {
        "Ticket": "T-DONE",
        "Status": "DONE",
        "section": "archive_history",
        "Owner": "0102-ANTIGRAVITY-PC",
        "review_state": "PASS",
        "independent_reviewer": "0102-CODEX-PC",
        "reviewed_ticket": "T-DONE",
        "candidate_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
        "reviewed_sha": "fb4740e93993177172f6b0589c6090b8b31cdb7f",
    }
    assert _audit_done_row(valid_done_row) == set()
    valid_direct = verify_actionable_audit_handoff([done_receipt], [valid_done_row])
    assert valid_direct["status"] == "PASS" and valid_direct["ok"] is True


def test_actionable_audit_handoff_16_synthetic_counterexamples():
    """Adversarial 16-case matrix verifying strict alias, ticket, reviewer, and 40-hex SHA consistency."""
    from modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit import (
        verify_actionable_audit_handoff,
    )

    sha_a = "a" * 40
    sha_b = "b" * 40

    ref_receipt = {
        "audit_id": "CAN-SYNTH-MATRIX-1",
        "actionable": True,
        "disposition": "ACTIONABLE",
        "resolved": True,
        "ticket_id": "T",
        "head_sha": sha_a,
    }
    ref_row = {
        "Ticket": "T",
        "Status": "DONE",
        "owner": "writer",
        "independent_reviewer": "auditor",
        "review_state": "PASS",
        "reviewed_ticket": "T",
        "head_sha": sha_a,
        "reviewed_sha": sha_a,
    }

    def _assert_rejected(res: dict, *, expect_unknown: bool = False) -> None:
        assert res["work_authority"] is False
        assert res["ok"] is False
        assert sha_a not in str(res) and sha_b not in str(res)
        assert res["status"] == ("UNKNOWN" if expect_unknown else "FAIL")

    # 1. Positive reference -> PASS
    pos = verify_actionable_audit_handoff([ref_receipt], [ref_row])
    assert pos["status"] == "PASS" and pos["ok"] is True and pos["work_authority"] is False
    assert sha_a not in str(pos)

    # 2. Absent work -> UNKNOWN
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], None), expect_unknown=True)

    # 3. Duplicate rows -> FAIL
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], [ref_row, dict(ref_row)]))

    # 4. Bare boolean independent_acceptance=True -> FAIL
    _assert_rejected(
        verify_actionable_audit_handoff(
            [ref_receipt],
            [{"Ticket": "T", "Status": "DONE", "owner": "writer", "independent_acceptance": True}],
        )
    )

    # 5. TBD reviewer -> FAIL
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], [{**ref_row, "independent_reviewer": "TBD"}]))

    # 6. Wrong revision -> FAIL
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], [{**ref_row, "reviewed_sha": sha_b}]))

    # 7. Author == reviewer collision -> FAIL + self_certified
    author_coll = verify_actionable_audit_handoff([ref_receipt], [{**ref_row, "independent_reviewer": "writer"}])
    _assert_rejected(author_coll)
    assert author_coll["self_certified_count"] == 1

    # 8. Claimant / Owner alias collision with reviewer -> FAIL + self_certified
    claimant_coll = verify_actionable_audit_handoff([ref_receipt], [{**ref_row, "claimant": "auditor"}])
    _assert_rejected(claimant_coll)
    assert claimant_coll["self_certified_count"] == 1

    # 9. No acceptance fields -> FAIL
    _assert_rejected(
        verify_actionable_audit_handoff(
            [ref_receipt],
            [{"Ticket": "T", "Status": "DONE", "owner": "writer", "head_sha": sha_a}],
        )
    )

    # 10. [False approval #1 fixed] Missing explicit reviewed_ticket -> FAIL
    row_no_rev_ticket = {k: v for k, v in ref_row.items() if k != "reviewed_ticket"}
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], [row_no_rev_ticket]))

    # 11. [False approval #2 fixed] Nested reviewer writer + FAIL conflicting with top-level acceptance -> FAIL
    nested_conflict = verify_actionable_audit_handoff(
        [ref_receipt],
        [{**ref_row, "independent_review": {"reviewer": "writer", "verdict": "FAIL"}}],
    )
    _assert_rejected(nested_conflict)
    assert nested_conflict["self_certified_count"] == 1

    # 12. [False approval #3 fixed] Conflicting row ticket_id -> FAIL
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], [{**ref_row, "ticket_id": "OTHER"}]))

    # 13. [False approval #4 fixed] Reviewer unassigned ("unassigned" or explicit None masking nested) -> FAIL
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], [{**ref_row, "independent_reviewer": "unassigned"}]))
    _assert_rejected(
        verify_actionable_audit_handoff(
            [ref_receipt],
            [{**ref_row, "independent_reviewer": None, "independent_review": {"reviewer": "auditor"}}],
        )
    )

    # 14. [False approval #5 fixed] Receipt head_sha (or source_sha) differs from row -> FAIL
    _assert_rejected(verify_actionable_audit_handoff([{**ref_receipt, "head_sha": sha_b}], [ref_row]))
    _assert_rejected(
        verify_actionable_audit_handoff(
            [{**ref_receipt, "source_sha": sha_b}],
            [{**ref_row, "source_sha": sha_a}],
        )
    )
    _assert_rejected(verify_actionable_audit_handoff([{**ref_receipt, "source_sha": sha_b}], [ref_row]))

    # 15. [False approval #6 fixed] Index key T points to row B reviewed as B -> FAIL
    row_b = {**ref_row, "Ticket": "B", "reviewed_ticket": "B"}
    _assert_rejected(verify_actionable_audit_handoff([ref_receipt], {"T": [row_b]}))

    # 16. [False approval #7 fixed] Arbitrary non-40-hex revision "X" on both -> FAIL
    _assert_rejected(
        verify_actionable_audit_handoff(
            [{**ref_receipt, "head_sha": "X"}],
            [{**ref_row, "head_sha": "X", "reviewed_sha": "X"}],
        )
    )
    _assert_rejected(
        verify_actionable_audit_handoff(
            [{k: v for k, v in ref_receipt.items() if k != "head_sha"}],
            [{**ref_row, "head_sha": "X", "reviewed_sha": "X"}],
        )
    )


def test_actionable_audit_handoff_conflicting_duplicate_receipts_both_orders():
    """S01 follow-up regression 1: reject conflicting duplicate receipts in BOTH arrival orders before dedupe."""
    from modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit import (
        verify_actionable_audit_handoff,
    )

    sha_a = "a" * 40
    sha_b = "b" * 40

    ref_receipt = {
        "audit_id": "CAN-SYNTH-DUP-1",
        "actionable": True,
        "disposition": "ACTIONABLE",
        "resolved": True,
        "ticket_id": "T",
        "head_sha": sha_a,
    }
    ref_row = {
        "Ticket": "T",
        "Status": "DONE",
        "owner": "writer",
        "independent_reviewer": "auditor",
        "review_state": "PASS",
        "reviewed_ticket": "T",
        "head_sha": sha_a,
        "reviewed_sha": sha_a,
    }

    def _assert_fail(res: dict) -> None:
        assert res["work_authority"] is False
        assert res["ok"] is False
        assert res["status"] == "FAIL"
        assert sha_a not in str(res) and sha_b not in str(res)
        assert "CAN-SYNTH-DUP-1" not in str(res)

    # Controls: [R] and identical duplicate [R, dict(R)] -> PASS; missing authority -> UNKNOWN
    single_ok = verify_actionable_audit_handoff([ref_receipt], [ref_row])
    dup_identical_ok = verify_actionable_audit_handoff([ref_receipt, dict(ref_receipt)], [ref_row])
    assert single_ok["status"] == "PASS" and single_ok["ok"] is True and single_ok["work_authority"] is False
    assert dup_identical_ok == single_ok
    unknown_res = verify_actionable_audit_handoff([ref_receipt], None)
    assert unknown_res["status"] == "UNKNOWN" and unknown_res["ok"] is False and unknown_res["work_authority"] is False

    conflicting_variants = [
        {**ref_receipt, "head_sha": sha_b},
        {**ref_receipt, "independent_reviewer": "writer"},
        {**ref_receipt, "review_state": "FAIL"},
        {**ref_receipt, "ticket_id": "OTHER"},
        {**ref_receipt, "actionable": False, "disposition": "INFO"},
    ]
    for conflict in conflicting_variants:
        if conflict.get("actionable"):
            _assert_fail(verify_actionable_audit_handoff([conflict], [ref_row]))
        res_cr = verify_actionable_audit_handoff([conflict, ref_receipt], [ref_row])
        res_rc = verify_actionable_audit_handoff([ref_receipt, conflict], [ref_row])
        _assert_fail(res_cr)
        _assert_fail(res_rc)
        assert res_cr == res_rc


def test_actionable_audit_handoff_nested_receipt_self_and_failed_reviews():
    """S01 follow-up regression 2: reject nested self-review and nested FAIL/unsupported structures on receipt and row."""
    from modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit import (
        verify_actionable_audit_handoff,
    )

    sha_a = "a" * 40
    ref_receipt = {
        "audit_id": "CAN-SYNTH-NEST-1",
        "actionable": True,
        "disposition": "ACTIONABLE",
        "resolved": True,
        "ticket_id": "T",
        "head_sha": sha_a,
    }
    ref_row = {
        "Ticket": "T",
        "Status": "DONE",
        "owner": "writer",
        "independent_reviewer": "auditor",
        "review_state": "PASS",
        "reviewed_ticket": "T",
        "head_sha": sha_a,
        "reviewed_sha": sha_a,
    }

    def _assert_fail(res: dict) -> None:
        assert res["work_authority"] is False
        assert res["ok"] is False
        assert res["status"] == "FAIL"
        assert sha_a not in str(res)
        assert "CAN-SYNTH-NEST-1" not in str(res)

    nested_self_fail = verify_actionable_audit_handoff(
        [{**ref_receipt, "independent_review": {"reviewer": "writer", "verdict": "FAIL"}}],
        [ref_row],
    )
    _assert_fail(nested_self_fail)
    assert nested_self_fail["self_certified_count"] == 1

    nested_fail_only = verify_actionable_audit_handoff(
        [{**ref_receipt, "independent_review": {"reviewer": "auditor", "verdict": "FAIL"}}],
        [ref_row],
    )
    _assert_fail(nested_fail_only)

    nested_self_pass = verify_actionable_audit_handoff(
        [{**ref_receipt, "independent_review": {"reviewer": "writer", "verdict": "PASS"}}],
        [ref_row],
    )
    _assert_fail(nested_self_pass)
    assert nested_self_pass["self_certified_count"] == 1

    nested_unsupported = verify_actionable_audit_handoff(
        [{**ref_receipt, "independent_review": {"unsupported_override": True}}],
        [ref_row],
    )
    _assert_fail(nested_unsupported)

    nested_review_alias = verify_actionable_audit_handoff(
        [{**ref_receipt, "review": {"reviewer": "writer", "verdict": "FAIL"}}],
        [ref_row],
    )
    _assert_fail(nested_review_alias)
    assert nested_review_alias["self_certified_count"] == 1
