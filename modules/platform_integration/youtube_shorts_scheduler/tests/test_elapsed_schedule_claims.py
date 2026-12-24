"""Read-only WRE calendar recovery against a disposable on-disk database."""
import json

import pytest

CHANNEL, VIDEO, OTHER = 'UC' + 'a' * 22, 'a' * 11, 'b' * 11


@pytest.mark.parametrize("case", ["past", "future", "recent", "wrong_channel", "wrong_video", "duplicate",
                                   "prior", "preview", "failed", "failed_past", "failed_future",
                                   "missing_time", "missing_zone", "missing_store"])
def test_elapsed_request_requires_unique_past_evidence(tmp_path, case):
    from datetime import datetime, timedelta, timezone
    from modules.platform_integration.youtube_shorts_scheduler.src import schedule_dba
    from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory

    now = datetime(2026, 7, 10, tzinfo=timezone.utc)
    path = tmp_path / "memory.db"
    claim = {"channel_id": CHANNEL, "video_id": VIDEO, "claimed_at": (now - timedelta(days=8)).isoformat(),
             "outcome": "unknown"}
    if case == "missing_zone":
        claim["claimed_at"] = "2026-07-02T00:00:00"
    if case != "missing_store":
        db = PatternMemory(path)
        request = {"channel_id": "other" if case == "wrong_channel" else CHANNEL,
                   "video_id": OTHER if case == "wrong_video" else VIDEO,
                   "mode": "preview" if case == "preview" else "schedule",
                   "date_str": {"future": "Jul 15, 2026", "recent": "Jul 9, 2026"}.get(case, "Jul 3, 2026"),
                   "time_str": "" if case == "missing_time" else "11:30 PM"}
        result = {"reported_success": case != "failed", "verification_status": "independent_readback_required"}
        stamp = now - timedelta(days=9 if case == "prior" else 8) + timedelta(seconds=2)
        try:
            for i in range(2 if case in {"duplicate", "failed_past", "failed_future"} else 1):
                if i and case.startswith("failed_"):
                    result = {"reported_success": False, "verification_status": "failed"}
                    if case == "failed_future":
                        request["date_str"] = "Jul 24, 2026"
                db.conn.execute("""INSERT INTO skill_outcomes
                    (execution_id,skill_name,agent,timestamp,input_context,output_result,success,
                     pattern_fidelity,outcome_quality,execution_time_ms,step_count)
                    VALUES (?, 'youtube_shorts_scheduler_schedule', 'fixture', ?, ?, ?, 0, 0, 0, 0, 1)""",
                    (str(i), stamp.isoformat(), json.dumps(request), json.dumps(result)))
            db.conn.commit()
        finally:
            db.close()
    actual = schedule_dba.elapsed_schedule_claims(CHANNEL, [claim], db_path=path, now=now)
    assert actual == ({VIDEO} if case in {"past", "failed_past"} else set())
    assert claim["outcome"] == "unknown"


@pytest.mark.parametrize("case", ["eligible", "operator", "incomplete", "reserved", "overlap", "wrong_source",
                                   "wrong_filter", "other_video", "elapsed_unknown", "changed_claim", "stop"])
def test_preserve_history_until_both_fresh_inventories_agree(tmp_path, monkeypatch, case):
    from modules.communication.livechat.src import operator_command_queue as queue, operator_video_policy_owner as owner
    from modules.communication.livechat.src import video_policy, automation_gates
    from modules.platform_integration.youtube_shorts_scheduler.src import schedule_dba, schedule_tracker
    from modules.platform_integration.youtube_shorts_scheduler.tests.test_calendar_reservations import _inventory, _row
    from types import SimpleNamespace
    q = queue.OperatorCommandQueue(None, tmp_path / "in.json", tmp_path / "ack.json", tmp_path / "state.json")
    monkeypatch.setattr(automation_gates, "stop_active", lambda *_: case == "stop")
    monkeypatch.setattr(schedule_dba, "elapsed_schedule_claims",
                        lambda *_: set() if case == "elapsed_unknown" else {VIDEO})
    fake = SimpleNamespace(reservations={VIDEO: {}} if case == "reserved" else {}, is_video_scheduled=lambda _: False)
    monkeypatch.setattr(schedule_tracker, "ScheduleTracker", lambda *a, **kw: fake)
    claim = dict(channel_id=CHANNEL, video_id=VIDEO, content_sha256="a"*64,
                 policy_ids=["directive"] if case == "operator" else [], kind="save", outcome="unknown",
                 claimed_at="2026-01-01T00:00:00Z", fingerprints=dict(metadata="b"*64, scheduling="c"*64))
    q._atomic_write(q.state_path, dict(version=1, active_context=None, video_effect_claims=[claim]))
    old = q.state_path.read_bytes()
    scheduled = _inventory([_row(VIDEO, "Jan 5, 2099", "11:30 PM")] if case == "overlap" else [])
    if case == "incomplete":
        scheduled["pagination_complete"] = False
    v = OTHER if case == "other_video" else VIDEO
    unlisted = dict(complete=True, reason="observed", channel_id="UC"+"b"*22 if case == "wrong_source" else CHANNEL,
                    selection_basis="operator_title_rule" if case == "wrong_filter" else "all_unlisted_shorts",
                    diagnostics={"rows_seen": 1}, video_ids=[v], videos=[dict(video_id=v)])
    def reconcile():
        expected = dict(claim, content_sha256="d"*64) if case == "changed_claim" else claim
        return owner.archive_elapsed_schedule(q, CHANNEL, expected, unlisted=unlisted, scheduled=scheduled)
    assert reconcile() == (case == "eligible")
    if case != "eligible":
        assert old == q.state_path.read_bytes()
        return
    saved = q._read_json(q.state_path, {})
    assert saved["archived_schedule_attempts"][0]["claim"] == claim
    assert not saved["video_effect_claims"] and not reconcile()
    fingerprints = {k: video_policy.resolve_policy(saved, CHANNEL, VIDEO, k, 1)["fingerprint"] for k in claim["fingerprints"]}
    with pytest.raises(ValueError, match="already_claimed"):
        video_policy.reserve_effect(saved, "save", CHANNEL, VIDEO, claim["content_sha256"], [], fingerprints, 1)
    assert video_policy.reserve_effect(saved, "save", CHANNEL, VIDEO, "f"*64, [], fingerprints, 1)[1]["outcome"] == "unknown"
