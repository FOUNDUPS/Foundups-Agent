"""DAEmon records progress. UI-TARS observes. Only the DAE requests a hold."""
import asyncio
import json
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock

from modules.communication.livechat.src import studio_stall as stall
from modules.communication.livechat.src.youtube_dae_heartbeat import YouTubeDAEHeartbeat

CHANNEL = "UC" + "b" * 22


def test_silent_pulse_observed_before_dae_holds_once(caplog):
    stop = threading.Event()
    activity = stall.StudioActivity("edge", "scheduling", stop)
    seen = []
    def observe():
        seen.append(stop.is_set())
        return "save_enabled"
    activity.mark(CHANNEL, "a" * 11, "schedule_requested", observe)
    stamp = time.monotonic()
    activity.started = stamp - 90
    episodes = {}
    asyncio.run(activity.check(episodes, stamp, 30))
    assert not seen and not stop.is_set()
    for _ in range(2):
        asyncio.run(activity.check(episodes, stamp - 80, 30))
    assert seen == [False] and stop.is_set()
    assert episodes["scheduling"]["reason"] == "heartbeat_missing"
    assert episodes["scheduling"]["visual"] == "save_enabled"
    assert caplog.text.count(stall.MARKER) == 1 and "a"*11 not in caplog.text


def test_repeated_stage_is_not_progress_and_late_vision_is_ignored():
    activity = stall.StudioActivity("chrome", "indexing", threading.Event())
    def late():
        activity.mark(CHANNEL, "v", "answer_received", None)
        return "save_disabled"
    activity.mark(CHANNEL, "v", "ask_requested", late)
    activity.vitals.last_heartbeat -= 600
    activity.mark(CHANNEL, "v", "ask_requested", None)
    assert activity.snapshot()["changes"] == 1
    asyncio.run(activity.check({}, time.monotonic(), 30))
    assert activity.snapshot()["changes"] == 2 and not activity.stop.is_set()
    activity.vitals.last_heartbeat -= 600
    reports = {}
    asyncio.run(activity.check(reports, time.monotonic(), 30))
    assert activity.stop.is_set() and reports["indexing"]["reason"] == "progress_stalled"
    assert reports["indexing"]["visual"] == "unavailable"


def test_activity_settled_or_chat_handoff_cancels_inspection():
    dae = SimpleNamespace()
    for live in (False, True):
        activity = stall.begin_studio(dae, "edge", "indexing", None)
        observer = Mock()
        asyncio.run(asyncio.to_thread(stall.studio_step, CHANNEL, "v", "ask_requested", observer))
        assert activity.snapshot()["changes"] == 1
        activity.vitals.last_heartbeat -= 600
        if live:
            activity.stop.set()
            assert stall.studio_halted()
        else:
            stall.finish_studio(dae, activity)
        asyncio.run(activity.check({}, time.monotonic(), 30))
        observer.assert_not_called()
        assert not activity.inspected
        if live:
            stall.finish_studio(dae, activity)
        assert not dae._studio_activity and not stall.studio_halted()


def test_writer_without_overseer_records_only_studio_progress(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dae = SimpleNamespace()
    service = YouTubeDAEHeartbeat(dae_instance=dae, enable_ai_overseer=False)
    activity = stall.begin_studio(dae, "edge", "scheduling", None)
    try:
        stall.studio_step(CHANNEL, "secret-clip", "editor_checked")
        asyncio.run(service._pulse())
        line = (tmp_path / "logs/youtube_dae_heartbeat.jsonl").read_text("utf-8")
        assert "secret-clip" not in line and CHANNEL not in line
        row = json.loads(line)["studio"]["edge"]
        assert row["stage"] == "editor_checked" and row["changes"] == 1
        assert service.last_pulse_at >= activity.started and not activity.stop.is_set()
    finally:
        stall.finish_studio(dae, activity)


def test_ai_observation_never_mutates_or_announces(monkeypatch):
    service = YouTubeDAEHeartbeat(dae_instance=SimpleNamespace(), enable_ai_overseer=False)
    service.ai_overseer = Mock()
    service.ai_overseer.monitor_daemon.return_value = {}
    service.overseer_skill_path = "fixture"
    async def recent(): return "untrusted observation"
    monkeypatch.setattr(service, "_get_recent_daemon_logs", recent)
    asyncio.run(service._run_ai_overseer_check())
    args = service.ai_overseer.monitor_daemon.call_args.kwargs
    assert args["auto_fix"] is False and args["announce_to_chat"] is False and args["chat_sender"] is None
    service.ai_overseer.check_rotation_stalls.assert_not_called()
