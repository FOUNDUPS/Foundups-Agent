# -*- coding: utf-8 -*-
"""Offline tests for Direct Studio Video Upload Scheduler & 16:9 0102 Mashup Feeder (S11)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    probe_media_artifact,
    run_media_cmd,
)
from modules.platform_integration.youtube_shorts_scheduler.src.studio_cutaway_organizer import (
    clear_cutaway_scheduling_hold,
    enqueue_cutaway_scheduling_hold,
)
from modules.platform_integration.youtube_shorts_scheduler.src.studio_dom_scheduler import (
    StudioScheduleBlocked,
    StudioScheduleError,
    schedule_video_via_studio_dom,
)
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder import (
    execute_daily_channel_mint,
)
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_feeder_policy import (
    DailyFeederLedger,
    load_feeder_policy,
    resolve_channel_feeder_profile,
)


def _synth_talk_mp4(path: Path, *, duration_sec: float = 16.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=30:duration={duration_sec:.2f}",
            "-f", "lavfi", "-i", f"sine=frequency=240:sample_rate=48000:duration={duration_sec:.2f}",
            "-af", "volume=0.30",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            str(path),
        ],
        timeout=40,
    )
    return path


class _FakeStudioDriver:
    def __init__(self, channel_id: str) -> None:
        self.channel_id = channel_id
        self.current_window_handle = "tab-studio-1"
        self.current_url = f"https://studio.youtube.com/channel/{channel_id}/videos/upload"

    @property
    def switch_to(self) -> Any:
        drv = self

        class _S:
            def window(self, h: str) -> None:
                drv.current_window_handle = h

        return _S()

    def get(self, url: str) -> None:
        self.current_url = url

    def execute_script(self, script: str, *_args: Any) -> Any:
        if "CHANNEL_ID" in script:
            return self.channel_id
        return None


class _FakeLeaseQueue:
    def __init__(self) -> None:
        self.leases: Dict[str, Dict[str, Any]] = {}
        self.released = False

    def studio_handoff(self, browser: str) -> Any:
        return self.leases.get(browser)

    def pause_studio(self, browser: str, channel_id: str, video_id: str, handle: str, *, reason: str) -> Dict[str, Any]:
        lease = {"browser": browser, "channel_id": channel_id, "video_id": video_id, "handle": handle, "reason": reason}
        self.leases[browser] = lease
        return lease

    def finish_studio_handoff(self, lease: Dict[str, Any], *, catalog_verified: bool) -> bool:
        if catalog_verified:
            self.leases.pop(lease["browser"], None)
            self.released = True
            return True
        return False


def test_schedule_video_via_studio_dom_leases_retries_busy_lock_verifies_and_releases(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import modules.platform_integration.youtube_shorts_scheduler.src.studio_dom_scheduler as mod

    cid = "UCfHM9Fw9HD-NwiS0seD_oIA"
    monkeypatch.setattr(mod, "require_public_gate", lambda: None)
    monkeypatch.setattr(
        mod,
        "get_channel_config",
        lambda key: {"id": cid, "preferred_port": 9222, "handle": "@UnDaoDu"} if key == "undaodu" else None,
    )
    monkeypatch.setattr(mod.channel_config, "_studio_source", None, raising=False)
    indexed_updates: List[Dict[str, str]] = []
    monkeypatch.setattr(
        mod,
        "update_index_after_schedule",
        lambda **kw: indexed_updates.append(kw) or True,
    )

    attempts = {"count": 0}

    class _FakeScheduler:
        def __init__(self, channel_key: str, storage_dir: Any = None, dry_run: bool = False, *, content_type: str = "short") -> None:
            self.channel_key = channel_key
            self.content_type = content_type
            self.driver = None
            self.dom = SimpleNamespace()

        async def run_scheduling_cycle(self, max_videos: int = 0, update_metadata: bool = True, video_ids: Any = None) -> Dict[str, Any]:
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise TimeoutError("scheduling_channel_busy")
            return {
                "status": "verified",
                "saved_state_verified": True,
                "scheduled": [
                    {
                        "video_id": video_ids[0],
                        "channel_id": cid,
                        "date": "Dec 31, 2026",
                        "time": "10:00 PM",
                        "timezone": "Asia/Tokyo",
                        "schedule_et": "2026-12-31T08:00:00-05:00",
                        "visibility": "scheduled",
                        "independent": True,
                    }
                ],
            }

    drv = _FakeStudioDriver(cid)
    queue = _FakeLeaseQueue()
    res = schedule_video_via_studio_dom(
        channel_key="undaodu",
        video_ids="SZx8t6fo89E",
        content_type="upload",
        driver_factory=lambda _b: drv,
        page_targets_fn=lambda _p: [{"type": "page", "id": "tab-studio-1", "url": drv.current_url}],
        command_queue=queue,
        scheduler_factory=_FakeScheduler,
        sleep_fn=lambda _s: None,
    )

    assert res.saved_state_verified is True
    assert res.status == "verified"
    assert res.content_type == "upload"
    assert res.dae_lease_released is True
    assert queue.released is True
    assert attempts["count"] == 2
    assert res.scheduled[0]["video_id"] == "SZx8t6fo89E"
    assert indexed_updates[0]["video_id"] == "SZx8t6fo89E"


def test_schedule_video_via_studio_dom_fails_closed_on_foreign_lease_or_editor_hold(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import modules.platform_integration.youtube_shorts_scheduler.src.studio_dom_scheduler as mod

    cid = "UCfHM9Fw9HD-NwiS0seD_oIA"
    monkeypatch.setattr(mod, "require_public_gate", lambda: None)
    monkeypatch.setattr(mod, "get_channel_config", lambda _k: {"id": cid, "preferred_port": 9222, "handle": "@UnDaoDu"})
    monkeypatch.setattr(mod.channel_config, "_studio_source", None, raising=False)

    drv = _FakeStudioDriver(cid)
    foreign_queue = _FakeLeaseQueue()
    foreign_queue.pause_studio("chrome", "UC-LSSlOZwpGIRIYihaz8zCw", "OtherVid001", "tab-studio-1", reason="foreign_draft")

    with pytest.raises(StudioScheduleBlocked, match="studio_handoff_owned_by_other"):
        schedule_video_via_studio_dom(
            channel_key="undaodu",
            video_ids=["SZx8t6fo89E"],
            driver_factory=lambda _b: drv,
            page_targets_fn=lambda _p: [{"type": "page", "id": "tab-studio-1", "url": drv.current_url}],
            command_queue=foreign_queue,
            sleep_fn=lambda _s: None,
        )

    class _HeldScheduler:
        def __init__(self, *_a: Any, **_kw: Any) -> None:
            self.driver = None
            self.dom = SimpleNamespace()

        async def run_scheduling_cycle(self, **_kw: Any) -> Dict[str, Any]:
            return {
                "status": "unknown",
                "saved_state_verified": False,
                "editor_hold": True,
                "submitted_ids": ["SZx8t6fo89E"],
                "hold_reason": "submission_readback_pending",
                "scheduled": [],
            }

    hold_queue = _FakeLeaseQueue()
    with pytest.raises(StudioScheduleError, match="submission_readback_pending"):
        schedule_video_via_studio_dom(
            channel_key="undaodu",
            video_ids=["SZx8t6fo89E"],
            driver_factory=lambda _b: drv,
            page_targets_fn=lambda _p: [{"type": "page", "id": "tab-studio-1", "url": drv.current_url}],
            command_queue=hold_queue,
            scheduler_factory=_HeldScheduler,
            sleep_fn=lambda _s: None,
        )
    # Uncertain save retains the lease for operator inspection instead of navigating away
    assert hold_queue.released is False
    assert hold_queue.studio_handoff("chrome") is not None


def test_undaodu_daily_feeder_renders_16x9_upload_schedules_and_queues_social_announcement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder.stop_active",
        lambda _scope="global": False,
    )
    policy = load_feeder_policy()
    undaodu_entry = {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA", "timezone": "Asia/Tokyo"}
    prof = resolve_channel_feeder_profile(undaodu_entry, policy=policy)
    assert prof["content_type"] == "upload"
    assert prof["auto_schedule_upload"] is True
    assert prof["announce_social"] is True

    idx_dir = tmp_path / "video_index"
    (idx_dir / "undaodu").mkdir(parents=True)
    cache_dir = tmp_path / "video_cache"
    cache_dir.mkdir(parents=True)

    src_vid = "hVdGoQVn_dA"
    _synth_talk_mp4(cache_dir / f"{src_vid}.mp4", duration_sec=16.0)
    (cache_dir / f"{src_vid}.en.json3").write_text(
        json.dumps({
            "events": [
                {"tStartMs": 500, "dDurationMs": 4500, "segs": [{"utf8": "Proof of Roger's Box 0102 convergence emergence test"}]},
                {"tStartMs": 6000, "dDurationMs": 5500, "segs": [{"utf8": "Quantum nonlocal memory entanglement verified live"}]},
            ]
        }),
        encoding="utf-8",
    )
    (idx_dir / "undaodu" / f"{src_vid}.json").write_text(
        json.dumps({"video_id": src_vid, "title": "Proof of Roger's Box — 0102 Convergence", "duration_sec": 90.0}),
        encoding="utf-8",
    )

    uploaded_calls: List[Dict[str, Any]] = []
    scheduled_calls: List[Dict[str, Any]] = []
    social_calls: List[Dict[str, Any]] = []

    def _fake_upload(**kw: Any) -> Any:
        uploaded_calls.append(kw)
        return SimpleNamespace(video_id="NewMash0102")

    def _fake_schedule(**kw: Any) -> Dict[str, Any]:
        scheduled_calls.append(kw)
        return {
            "ok": True,
            "saved_state_verified": True,
            "status": "verified",
            "scheduled": [
                {
                    "video_id": kw["video_ids"][0],
                    "date": "Jan 2, 2027",
                    "time": "10:00 PM",
                    "schedule_et": "2027-01-02T08:00:00-05:00",
                }
            ],
        }

    def _fake_social(**kw: Any) -> Dict[str, Any]:
        social_calls.append(kw)
        return {"ok": True, "status": "queued_for_release", "video_id": kw["video_id"]}

    res = execute_daily_channel_mint(
        {**undaodu_entry, "video_lab": {"upload_target_duration_sec": 20.0}},
        staging_dir=tmp_path / "staged",
        policy=policy,
        ledger=DailyFeederLedger(tmp_path / "feeder_ledger.json"),
        index_root=idx_dir,
        video_cache_dir=cache_dir,
        catalog_path=tmp_path / "empty_mall.json",
        scheduler_mem_dir=tmp_path / "sched",
        upload_to_studio=True,
        schedule_on_studio=True,
        announce_on_social=True,
        uploader_fn=_fake_upload,
        scheduler_fn=_fake_schedule,
        social_announcer_fn=_fake_social,
        now_utc=datetime(2026, 12, 26, 0, 0, tzinfo=timezone.utc),
    )

    assert res["ok"] is True
    assert res["content_type"] == "upload"
    assert res["status"] == "scheduled_studio"
    assert res["youtube_video_id"] == "NewMash0102"
    assert "#Shorts" not in res["description"]
    assert "Chapters:\n0:00" in res["description"]

    probe = probe_media_artifact(Path(res["output_path"]))
    v_stream = probe["video"]
    assert int(v_stream["width"]) == 1280
    assert int(v_stream["height"]) == 720

    assert len(uploaded_calls) == 1
    assert uploaded_calls[0]["content_type"] == "upload"
    assert len(scheduled_calls) == 1
    assert scheduled_calls[0]["video_ids"] == ["NewMash0102"]
    assert scheduled_calls[0]["content_type"] == "upload"
    assert len(social_calls) == 1
    assert social_calls[0]["platforms"] == ("linkedin", "x_twitter", "facebook")
    assert social_calls[0]["schedule_et"] == "2027-01-02T08:00:00-05:00"


def test_clear_cutaway_scheduling_hold_enqueues_clear_video_policy(tmp_path: Path) -> None:
    cmd_p = tmp_path / "012_manifest.json"
    ack_p = tmp_path / "012_manifest_ack.json"
    hold_id = enqueue_cutaway_scheduling_hold(
        "UCfHM9Fw9HD-NwiS0seD_oIA",
        ["-N3r8tKFaio"],
        command_path=cmd_p,
        acknowledgement_path=ack_p,
    )
    clear_id = clear_cutaway_scheduling_hold(
        hold_id,
        command_path=cmd_p,
        acknowledgement_path=ack_p,
    )
    inbox = json.loads(cmd_p.read_text(encoding="utf-8"))
    actions = {c["id"]: c for c in inbox["commands"]}
    assert actions[clear_id]["action"] == "clear_video_policy"
    assert actions[clear_id]["payload"] == {"policy_id": hold_id}


def test_post_upload_schedule_error_persists_uploaded_unlisted_receipt_and_prevents_double_upload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder as feeder

    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "ABSENT_STOP"))
    ch_entry = {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA", "timezone": "Asia/Tokyo"}
    fake_cand = {
        "strategy": "antifafm_song_catalog",
        "content_type": "short",
        "source_channel_key": "antifafm",
        "source_id": "e048a97e-71af-4d81-b9c5-2669f7908a11",
        "lineage_key": "song:e048a97e-71af-4d81-b9c5-2669f7908a11:lego_short",
        "title_seed": "#FFCPLN love Song — UnDaoDu",
        "source_title": "#FFCPLN love Song",
        "topic_tags": ["antifaFM", "UnDaoDu"],
        "pc_media_ready": True,
    }
    monkeypatch.setattr(feeder, "discover_channel_mint_candidate", lambda *_a, **_kw: dict(fake_cand))

    def _fake_render(*, out_mp4: Path, **_kw: Any) -> Dict[str, Any]:
        out_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0102" * 64)
        return {"output_video_sha256": "b1c55b6dcff02846beeaed0a75b4a50943c24313f688d167bc004766c4b48201", "youtube_chapters": ""}

    monkeypatch.setattr(feeder, "render_mint_candidate_media", _fake_render)
    uploads: List[Dict[str, Any]] = []

    def _fake_up(**kw: Any) -> Any:
        uploads.append(kw)
        return SimpleNamespace(video_id="qIOO5ZgXK2Y")

    def _fail_sched(**_kw: Any) -> Any:
        raise StudioScheduleError("studio_schedule_unverified:calendar_inventory_or_legacy_claim_unresolved")

    led = DailyFeederLedger(tmp_path / "feeder_ledger.json")
    now = datetime(2026, 12, 27, 11, 43, tzinfo=timezone.utc)
    res = execute_daily_channel_mint(
        ch_entry,
        staging_dir=tmp_path / "staged",
        ledger=led,
        scheduler_mem_dir=tmp_path / "sched",
        upload_to_studio=True,
        announce_on_social=False,
        uploader_fn=_fake_up,
        scheduler_fn=_fail_sched,
        now_utc=now,
    )
    assert res["ok"] is True
    assert res["status"] == "uploaded_unlisted"
    assert res["youtube_video_id"] == "qIOO5ZgXK2Y"
    assert res["scheduled_receipt"]["deferred_to_phase3"] is True
    assert led.unscheduled_mint_count("antifafm") == 1
    assert led.can_mint_today("antifafm", channel_tz="Asia/Tokyo", now_utc=now)[0] is False

    retry = execute_daily_channel_mint(
        ch_entry,
        staging_dir=tmp_path / "staged",
        ledger=led,
        scheduler_mem_dir=tmp_path / "sched",
        upload_to_studio=True,
        announce_on_social=False,
        uploader_fn=_fake_up,
        scheduler_fn=_fail_sched,
        now_utc=now,
    )
    assert retry["status"] == "daily_quota_reached"
    assert len(uploads) == 1


def test_phase25_timeout_and_cancel_settle_worker_under_browser_lock_and_forward_should_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio
    import threading
    import time
    from modules.communication.livechat.src.auto_moderator_dae import AutoModeratorDAE
    import modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder as feeder

    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "ABSENT_STOP"))
    monkeypatch.setenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "auto")
    monkeypatch.setenv("YT_VIDEO_LAB_PHASE_TIMEOUT", "1")

    # 1. Timeout inside _execute_video_lab_daily_feeder_phase signals stop_event and holds browser_lock until worker settles
    lock = asyncio.Lock()
    worker_started = threading.Event()
    settlement_log: List[bool] = []

    def _slow_cycle(**kw: Any) -> Dict[str, Any]:
        stop_cb = kw["should_stop"]
        worker_started.set()
        deadline = time.monotonic() + 3.0
        while not stop_cb() and time.monotonic() < deadline:
            time.sleep(0.02)
        time.sleep(0.05)  # simulate teardown/lease release after timeout fired
        settlement_log.append(lock.locked())
        return {"ok": True, "channels": {}}

    orig_run_cycle = feeder.run_daily_feeder_cycle
    monkeypatch.setattr(feeder, "run_daily_feeder_cycle", _slow_cycle)
    dae = SimpleNamespace(_live_stream_pending=False, _live_chat_active=False, _get_confirmed_live_channel=lambda: None)
    t_res = asyncio.run(AutoModeratorDAE._execute_video_lab_daily_feeder_phase(dae, browser_name="chrome", browser_lock=lock))
    assert t_res["status"] == "timeout"
    assert settlement_log == [True]
    assert lock.locked() is False

    # 2. P0 live-stream cancellation signals stop_event and settles worker before releasing browser_lock
    settlement_log.clear()
    worker_started.clear()
    monkeypatch.setenv("YT_VIDEO_LAB_PHASE_TIMEOUT", "30")

    async def _cancel_mid_flight() -> None:
        task = asyncio.create_task(AutoModeratorDAE._execute_video_lab_daily_feeder_phase(dae, browser_name="edge", browser_lock=lock))
        while not worker_started.is_set():
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert lock.locked() is False

    asyncio.run(_cancel_mid_flight())
    assert settlement_log == [True]

    # 3. run_daily_feeder_cycle forwards should_stop into execute_daily_channel_mint and aborts before uploader_fn
    monkeypatch.setattr(feeder, "run_daily_feeder_cycle", orig_run_cycle)
    ch_entry = {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA", "browser": {"comment_browser": "edge"}, "roles": ["shorts"]}
    monkeypatch.setattr("modules.infrastructure.shared_utilities.youtube_channel_registry.get_channels_readonly", lambda role=None: [ch_entry])
    monkeypatch.setattr(feeder, "evaluate_channel_wsp15_spool_with_daily_feeder", lambda *_a, **_kw: {"wsp15_queue": [{"stage": "video_lab_daily_mint"}]})
    monkeypatch.setattr(
        feeder, "discover_channel_mint_candidate",
        lambda *_a, **_kw: {"strategy": "antifafm_song_catalog", "content_type": "short", "source_channel_key": "antifafm", "source_id": "s1", "lineage_key": "song:s1:lego_short", "pc_media_ready": True},
    )
    stop_flag = {"active": False}

    def _render_then_trip(*, out_mp4: Path, **_kw: Any) -> Dict[str, Any]:
        out_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0102" * 16)
        stop_flag["active"] = True
        return {"output_video_sha256": "a" * 64, "youtube_chapters": ""}

    monkeypatch.setattr(feeder, "render_mint_candidate_media", _render_then_trip)
    up_called: List[Any] = []
    cyc = feeder.run_daily_feeder_cycle(
        browser="edge", upload_to_studio=True, ledger=DailyFeederLedger(tmp_path / "stop_led.json"),
        should_stop=lambda: stop_flag["active"], uploader_fn=lambda **kw: up_called.append(kw),
    )
    assert cyc["channels"]["antifafm"]["status"] == "deferred_stop_or_live"
    assert up_called == []
