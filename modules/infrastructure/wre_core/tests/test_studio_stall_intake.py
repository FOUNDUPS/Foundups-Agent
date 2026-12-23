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
