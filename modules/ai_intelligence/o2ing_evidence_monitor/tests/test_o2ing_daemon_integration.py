# -*- coding: utf-8 -*-
"""Integration tests for `main.py` `--o2ing-*` CLI hooks, `LiveChatCore`, and `YouTubeDAEHeartbeat`."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

from modules.ai_intelligence.o2ing_evidence_monitor.src import O2ingEvidenceMonitor, O2ingLiveStreamWatcher
from modules.communication.livechat.src.livechat_core import LiveChatCore
from modules.communication.livechat.src.youtube_dae_heartbeat import (
    HeartbeatStatus,
    YouTubeDAEHeartbeat,
    YouTubeHeartbeatData,
)

REPO_ROOT = Path(__file__).resolve().parents[4]


def test_main_py_o2ing_cli_hooks_operate_without_duplicate_entrypoint(tmp_path: Path):
    env = dict(os.environ)
    log_dir = tmp_path / "cli_o2ing_logs"
    env["YT_O2ING_LOG_DIR"] = str(log_dir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    for args in (
        ["--o2ing-start", "--o2ing-note", "We are O2ing CLI test"],
        ["--o2ing-mark", "choppy_audio", "--o2ing-note", "garbled frame"],
        ["--o2ing-mark", "o_for_zero_artifact", "--o2ing-note", "O1O2 observed"],
        ["--o2ing-end", "--o2ing-note", "End O2ing CLI test"],
    ):
        proc = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "main.py"), *args],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            check=True,
        )
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        assert "marker_type" in payload

    inbox_lines = (log_dir / "markers_inbox.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(inbox_lines) == 4
    recorded_types = [json.loads(ln)["marker_type"] for ln in inbox_lines]
    assert recorded_types == ["we_are_o2ing", "choppy_audio", "o_for_zero_artifact", "end_o2ing"]

    sum_proc = subprocess.run(
        [sys.executable, "-B", str(REPO_ROOT / "main.py"), "--o2ing-summary"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
        check=True,
    )
    raw_out = sum_proc.stdout
    json_body = raw_out[raw_out.index("{"):]
    assert json.loads(json_body)["status"] == "no_o2ing_summary_yet"


def test_livechat_core_forwards_realtime_o2ing_commands_and_ignores_capture_only_history(tmp_path: Path):
    async def _run() -> None:
        mon = O2ingEvidenceMonitor(
            log_dir=tmp_path / "livechat_o2ing",
            auto_detect_o2ing_stream=False,
            stream_watcher=O2ingLiveStreamWatcher(),
        )
        core = LiveChatCore(
            youtube_service=None,
            video_id="Yhh4wJGFHRw",
            live_chat_id="chat_test_123",
            channel_name="UnDaoDu",
            channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
            message_router=SimpleNamespace(route_message=lambda _m: None),
        )
        core.o2ing_monitor = mon
        core._log_to_user_file = MagicMock()

        # 1. Historical `_capture_only` message MUST NOT trigger "We are O2ing"
        await core.process_message({
            "id": "hist_1",
            "_capture_only": True,
            "snippet": {"displayMessage": "We are O2ing"},
            "authorDetails": {"displayName": "UnDaoDu", "channelId": "UCfHM9Fw9HD-NwiS0seD_oIA", "isChatOwner": True},
        })
        assert mon.o2ing_active is False

        # 2. Real-time owner message "We are O2ing" starts synchronized O2ing mode
        await core.process_message({
            "id": "live_1",
            "snippet": {"displayMessage": "We are O2ing live now"},
            "authorDetails": {"displayName": "UnDaoDu", "channelId": "UCfHM9Fw9HD-NwiS0seD_oIA", "isChatOwner": True},
        })
        assert mon.o2ing_active is True

        # 3. Participant report containing O1O2 artifact records `o_for_zero_artifact` without terminating session
        await core.process_message({
            "id": "live_2",
            "snippet": {"displayMessage": "Audio glitched and printed O1O2 instead of 0102"},
            "authorDetails": {"displayName": "StakeholderA", "channelId": "UC_stakeholder_1", "isChatOwner": False, "isChatModerator": False},
        })
        assert mon.stream_watcher.total_o_for_zero == 1
        assert mon.o2ing_active is True

        # 4. Real-time owner "End O2ing" closes session and writes summary
        await core.process_message({
            "id": "live_3",
            "snippet": {"displayMessage": "End O2ing"},
            "authorDetails": {"displayName": "UnDaoDu", "channelId": "UCfHM9Fw9HD-NwiS0seD_oIA", "isChatOwner": True},
        })
        assert mon.o2ing_active is False
        assert (tmp_path / "livechat_o2ing" / "latest_o2ing_summary.json").is_file()

    asyncio.run(_run())


def test_youtube_dae_heartbeat_emits_o2ing_evidence_monitor_snapshot(tmp_path: Path, monkeypatch):
    async def _run() -> None:
        monkeypatch.chdir(tmp_path)
        mon = O2ingEvidenceMonitor(
            log_dir=tmp_path / "hb_o2ing",
            auto_detect_o2ing_stream=False,
            stream_watcher=O2ingLiveStreamWatcher(),
        )
        mon.start_o2ing_session(note="heartbeat check")
        fake_dae = SimpleNamespace(
            current_video_id="Yhh4wJGFHRw",
            _studio_activity={},
            _browser_loop_states={},
            o2ing_monitor=mon,
        )
        hb_service = YouTubeDAEHeartbeat(fake_dae, heartbeat_interval=30, enable_ai_overseer=False)
        from datetime import datetime
        pulse = YouTubeHeartbeatData(
            timestamp=datetime.now(),
            status=HeartbeatStatus.HEALTHY,
            uptime_seconds=42.0,
            stream_active=True,
            stream_video_id="Yhh4wJGFHRw",
            memory_usage_mb=150.0,
            cpu_usage_percent=12.0,
            errors_detected=0,
            fixes_applied=0,
        )
        await hb_service._write_telemetry(pulse)
        hb_file = tmp_path / "logs" / "youtube_dae_heartbeat.jsonl"
        assert hb_file.is_file()
        row = json.loads(hb_file.read_text(encoding="utf-8").splitlines()[-1])
        assert row["o2ing_evidence_monitor"]["o2ing_active"] is True
        assert row["o2ing_evidence_monitor"]["markers_recorded"] == 1

    asyncio.run(_run())
