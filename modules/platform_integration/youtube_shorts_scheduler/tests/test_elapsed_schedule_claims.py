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
