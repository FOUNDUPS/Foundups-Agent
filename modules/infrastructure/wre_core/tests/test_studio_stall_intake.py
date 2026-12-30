import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from modules.communication.livechat.src import studio_stall as stall
from modules.infrastructure.foundups_vision.src import ui_tars_bridge
from modules.infrastructure.wre_core.src.daemon_self_audit_loop import DaemonSelfAuditLoop


@pytest.fixture
def intake(tmp_path, monkeypatch):
    repo = tmp_path / "checkout"
    log = repo / "logs" / "foundups_agent.log"
    log.parent.mkdir(parents=True)
    monkeypatch.setenv("OPENCLAW_SELF_AUDIT_RUNTIME_ROOT", str(tmp_path / "resident"))
    monkeypatch.setenv("OPENCLAW_SELF_AUDIT_LOG_GLOBS", "logs/*.log")
    monkeypatch.setattr(ui_tars_bridge, "diagnose_studio_stall", lambda _: {"status": "unavailable"})
    observation = dict(browser="chrome", phase="scheduling", outcome="blocked_or_failed", reason="other_dialog",
                       visual="not_observed", channel=None, submitted=2, verified=1, observed_at=100)
    return DaemonSelfAuditLoop(repo), log, observation


def rows(path):
    return list(map(json.loads, path.read_text(encoding="utf8").splitlines()))


def test_partial_write_replay_and_recurrence(intake):
    loop, log, row = intake
    line = f"2026-01-01 00:00:00 - {stall.__name__} - WARNING - {stall.MARKER}{json.dumps(row)}"
    log.write_text(line[:-10], encoding="utf8")
    assert loop.scan_once() == 0
    with log.open("a", encoding="utf8") as stream:
        stream.write(line[-10:] + "\n")
    assert loop.scan_once() == 1
    with ThreadPoolExecutor(2) as workers:
        ids = list(workers.map(lambda _: loop.record_studio_review(log, row), range(2)))
    loop.record_studio_review(log, dict(row, observed_at=101))
    tickets = rows(loop.task_log_path)
    assert len(tickets) == len(rows(loop.improvement_job_log_path)) == 2
    assert ids == [tickets[0]["ticket_id"]] * 2
    assert tickets[1]["research"] == {"prior_matching_episodes": 1, "last_related_ticket": ids[0],
                                     "unverified_submission_lower_bound": 1, "repair_verified": False}
    assert all(r["improvement_job_id"] and not r["auto_fix_attempted"] for r in tickets)


def test_evidence_survives_unavailable_model_and_proposal(intake, monkeypatch):
    loop, log, row = intake
    def offline(*args, **kwargs):
        raise OSError("offline")
    monkeypatch.setattr(ui_tars_bridge, "diagnose_studio_stall", offline)
    monkeypatch.setattr(loop, "_emit_improvement_proposal", offline)
    loop.record_studio_review(log, row)
    ticket, = rows(loop.task_log_path)
    assert ticket["diagnosis"]["status"] == "unavailable"
    assert ticket["improvement_direction"] == "proposal_unavailable"


def test_spoofed_logger_and_unbounded_content_are_rejected(intake):
    loop, log, row = intake
    assert stall.read_stall(f"date - other - WARNING - {stall.MARKER}{json.dumps(row)}") is None
    for change in ({"reason": "Studio user-supplied text"}, {"verified": True}, {"url": "external"}):
        with pytest.raises(ValueError):
            loop.record_studio_review(log, dict(row, **change))
    assert not loop.task_log_path.exists()



def test_schedule_stall_records_owning_channel_and_typed_cause(caplog):
    channel_id = "UC" + "a" * 22
    row = {"channel_id": channel_id, "hold_reason": "editor_state_unverified", "total_errors": 1}
    stall.report_schedule_stall({}, "edge", "blocked_or_failed", {"channels": {"fixture": row}}, 0, 0)
    payload = json.loads(caplog.records[-1].message.split(stall.MARKER)[1])
    assert payload["channel"] == channel_id and payload["reason"] == "editor_state_unverified"



def test_proposal_uses_model_selector_without_awarding_repair_credit(intake, monkeypatch):
    loop, log, row = intake
    ticket = loop.record_studio_review(log, row)
    proposal, = rows(loop.improvement_job_log_path)
    review = proposal["repair_review"]
    assert review["ticket_id"] == ticket and review["improvement_job_id"] == proposal["job"]["job_id"]
    assert review["repair_state"] == "OBSERVED" and review["ready_to_advance"] is False and review["dry_run"] is True
    assert review["builder_run_receipt"] is review["retained_repair_receipt"] is review["independent_verifier_receipt"] is None
    assert all(value["purpose"] == "evaluation" and value["selection_receipt_id"]
               for value in review["evaluation_candidates"].values())
    from modules.ai_intelligence.ai_gateway.src import model_intelligence_catalog as catalog
    def offline():
        raise RuntimeError("unavailable")
    monkeypatch.setattr(catalog, "build_canonical_model_catalog", offline)
    next_ticket = loop.record_studio_review(log, dict(row, observed_at=102))
    assert rows(loop.improvement_job_log_path)[-1]["repair_review"] == {
        "ticket_id": next_ticket, "status": "route_evaluation_unavailable"}



@pytest.mark.parametrize("channel,expected", [
    ({"failed": 0}, None),
    ({"failed": 1}, "index_video_failed"),
    ({"failed": 0, "pass_errors": {"short": "private error body"}}, "index_pass_failed"),
    ({"error": "private error body"}, "index_pass_failed"),
    ({"failed": True}, "index_result_unverified"),
])
def test_indexer_aggregate_error_shapes_do_not_clear_the_episode(channel, expected):
    channel_id = "UC" + "a" * 22
    result = {"channels": {channel_id: channel}, "total_indexed": 0}
    assert stall.index_failure(result) == ((expected, channel_id) if expected else None)


def test_operator_stop_and_disabled_indexing_are_neutral():
    assert stall.index_failure({"skipped": True}) is None
    assert stall.index_failure({"skipped": True, "reason": "STOP file active"}) is None
    assert stall.index_failure({"skipped": True, "error": "worker error"}) == ("index_worker_failed", None)


@pytest.mark.parametrize("reason", ["ask_studio_timeout", "ask_unchanged_unverified",
                                    "visibility_monetization_warning", "submission_readback_pending"])
def test_prior_sibling_error_does_not_hide_stalled_editor_or_repeat(caplog, reason):
    channel = "UC" + "b" * 22
    scheduled = [{"video_id": "saved", "independent": True}]
    first = {"total_errors": 1, "error": "private details", "channel_id": "UC" + "a" * 22}
    target = {"channel_id": channel, "scheduled": scheduled, "submitted_ids": ["saved"]}
    if reason != "submission_readback_pending":
        target.update(editor_hold=True, hold_reason=reason)
    if reason in ("submission_readback_pending", "visibility_monetization_warning"):
        target["submitted_ids"].append("pending")
    episodes = {}
    for repeated in (False, True):
        assert stall.report_schedule_stall(episodes, "edge", "blocked_or_failed",
                                           {"channels": {"previous": first, "current": target}},
                                           len(target["submitted_ids"]), 1) is repeated
    event, = [r.message for r in caplog.records if r.message.startswith(stall.MARKER)]
    payload = json.loads(event[len(stall.MARKER):])
    assert payload["channel"] == channel and payload["reason"] == reason
    assert "private details" not in event
