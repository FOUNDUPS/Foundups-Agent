# -*- coding: utf-8 -*-
"""Offline regression tests for YT-DAE-S17: Video Creation Lab DAEmon wiring & Chrome/Edge hold repairs."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import io
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List
import urllib.request

import pytest

from modules.communication.livechat.src.ooda_activity_signal import (
    dismiss_passive_studio_promo_dialogs,
    is_glic_or_internal_browser_url,
)
from modules.communication.livechat.src.studio_stall import (
    _active_studio,
    rectify_safe_studio_stall,
)
from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
    _bind_primary_page_target,
)
from modules.platform_integration.youtube_shorts_scheduler.src import (
    dae_vitals,
    studio_dom_uploader as uploader,
    video_lab_daily_feeder as feeder,
)
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_feeder_policy import (
    DailyFeederLedger,
)


def test_run_daily_feeder_cycle_filters_by_browser_acquires_pc_video_and_isolates_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    roster = [
        {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA", "browser": {"comment_browser": "chrome", "preferred_port": 9222}, "roles": ["shorts"]},
        {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw", "browser": {"preferred_browser": "chrome"}, "roles": ["shorts"]},
        {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA", "browser": {"comment_browser": "edge", "preferred_port": 9223}, "roles": ["shorts"]},
        {"key": "us_story_time", "id": "UCfo9NxwyjAQvaVn3cEjXT4g", "browser": {"preferred_port": 9223}, "shorts": {"made_for_kids": True}, "roles": ["shorts"]},
    ]
    monkeypatch.setattr(
        "modules.infrastructure.shared_utilities.youtube_channel_registry.get_channels_readonly",
        lambda role=None: list(roster),
    )

    def _fake_eval(ch: Dict[str, Any], **_kw: Any) -> Dict[str, Any]:
        if ch["key"] == "us_story_time":
            return {"wsp15_queue": [], "wsp15_next_action": {"stage": "channel_complete_timeout"}}
        return {"wsp15_queue": [{"stage": "video_lab_daily_mint", "mps_score": 12}], "wsp15_next_action": {"stage": "video_lab_daily_mint"}}

    calls: List[Dict[str, Any]] = []

    def _fake_mint(ch: Dict[str, Any], **kw: Any) -> Dict[str, Any]:
        calls.append({"key": ch["key"], "acquire": kw.get("acquire_missing_pc_video"), "upload": kw.get("upload_to_studio")})
        if ch["key"] == "move2japan":
            raise RuntimeError("transient_ytdlp_timeout")
        return {
            "ok": True,
            "status": "scheduled_studio" if ch["key"] == "undaodu" else "uploaded_unlisted",
            "channel_key": ch["key"],
            "youtube_video_id": "Vid0102Test",
            "job_id": f"20261227__{ch['key']}__abc1234567",
        }

    monkeypatch.setattr(feeder, "evaluate_channel_wsp15_spool_with_daily_feeder", _fake_eval)
    monkeypatch.setattr(feeder, "execute_daily_channel_mint", _fake_mint)

    chrome_res = feeder.run_daily_feeder_cycle(
        browser="chrome",
        upload_to_studio=True,
        ledger=DailyFeederLedger(tmp_path / "ledger.json"),
    )
    assert chrome_res["ok"] is True
    assert chrome_res["browser"] == "chrome"
    assert set(chrome_res["channels"].keys()) == {"undaodu", "move2japan"}
    assert chrome_res["channels"]["undaodu"]["status"] == "scheduled_studio"
    assert chrome_res["channels"]["move2japan"]["status"] == "mint_or_upload_failed"
    assert "transient_ytdlp_timeout" in chrome_res["channels"]["move2japan"]["error"]
    assert all(c["acquire"] is True and c["upload"] is True for c in calls)

    calls.clear()
    edge_res = feeder.run_daily_feeder_cycle(
        browser="edge",
        upload_to_studio=True,
        ledger=DailyFeederLedger(tmp_path / "ledger2.json"),
    )
    assert set(edge_res["channels"].keys()) == {"antifafm", "us_story_time"}
    assert edge_res["channels"]["antifafm"]["status"] == "uploaded_unlisted"
    assert edge_res["channels"]["us_story_time"]["status"] == "skipped_not_eligible"
    assert [c["key"] for c in calls] == ["antifafm"]


def test_auto_moderator_dae_video_lab_phase_runs_under_browser_lock_without_active_studio_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from modules.communication.livechat.src.auto_moderator_dae import AutoModeratorDAE

    monkeypatch.setenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "true")
    monkeypatch.setattr(
        "modules.communication.livechat.src.automation_gates.stop_active",
        lambda _scope="global": False,
    )

    observed_active_studio: List[Any] = []
    observed_lock_held: List[bool] = []
    lock = asyncio.Lock()

    def _fake_cycle(**kw: Any) -> Dict[str, Any]:
        observed_active_studio.append(_active_studio.get())
        observed_lock_held.append(lock.locked())
        assert kw["browser"] == "edge"
        assert kw["upload_to_studio"] is True
        assert kw["acquire_missing_pc_video"] is True
        return {
            "ok": True,
            "browser": "edge",
            "channels": {
                "antifafm": {
                    "ok": True,
                    "status": "uploaded_unlisted",
                    "youtube_video_id": "AntifaLego1",
                    "job_id": "20261227__antifafm__1122334455",
                },
                "foundups": {
                    "ok": True,
                    "status": "scheduled_studio",
                    "youtube_video_id": "FoundupMash",
                    "job_id": "20261227__foundups__5566778899",
                },
            },
        }

    monkeypatch.setattr(feeder, "run_daily_feeder_cycle", _fake_cycle)

    dummy_dae = SimpleNamespace(
        _live_stream_pending=False,
        _live_chat_active=False,
        _get_confirmed_live_channel=lambda: None,
    )
    summary = asyncio.run(
        AutoModeratorDAE._execute_video_lab_daily_feeder_phase(
            dummy_dae,
            browser_name="edge",
            browser_lock=lock,
            cycle_count=3,
        )
    )
    assert summary["status"] == "complete"
    assert summary["minted"] == 2
    assert summary["uploaded"] == 2
    assert summary["scheduled"] == 1
    assert observed_active_studio == [None]
    assert observed_lock_held == [True]
    assert lock.locked() is False


def test_bind_primary_page_target_switches_off_chrome_glic_and_preserves_fake_drivers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert is_glic_or_internal_browser_url("https://gemini.google.com/glic?hl=en-US") is True
    assert is_glic_or_internal_browser_url("https://studio.youtube.com/channel/UC-LSSlOZwpGIRIYihaz8zCw/comments/inbox") is False

    cdp_targets = [
        {"type": "other", "id": "D7DC8E776239278AEF3FD4BF58600E49", "url": "https://gemini.google.com/glic?hl=en-US"},
        {"type": "page", "id": "C9CE1E43737ABF2458790EA2EC1B1CFC", "url": "https://studio.youtube.com/channel/UC-LSSlOZwpGIRIYihaz8zCw/comments/inbox"},
    ]

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            self.close()

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda url, timeout=1.5: _Resp(json.dumps(cdp_targets).encode("utf-8")),
    )

    class _Driver:
        def __init__(self, handles: List[str], current_h: str, current_u: str) -> None:
            self.window_handles = handles
            self.current_window_handle = current_h
            self.current_url = current_u
            self.switched: List[str] = []

        @property
        def switch_to(self):
            drv = self

            class _Sw:
                def window(self, h: str) -> None:
                    drv.current_window_handle = h
                    drv.switched.append(h)

            return _Sw()

    live_drv = _Driver(
        ["D7DC8E776239278AEF3FD4BF58600E49", "C9CE1E43737ABF2458790EA2EC1B1CFC"],
        "D7DC8E776239278AEF3FD4BF58600E49",
        "https://gemini.google.com/glic?hl=en-US",
    )
    _bind_primary_page_target(live_drv, 9222)
    assert live_drv.current_window_handle == "C9CE1E43737ABF2458790EA2EC1B1CFC"
    assert live_drv.switched == ["C9CE1E43737ABF2458790EA2EC1B1CFC"]

    # Unit-test double with synthetic handles must NOT be switched even if host :9222 responds
    fake_drv = _Driver(["tab-unit-test"], "tab-unit-test", "https://example.test")
    _bind_primary_page_target(fake_drv, 9222)
    assert fake_drv.switched == []


def test_rectify_safe_studio_stall_dismisses_welcome_promo_dialog_but_retains_real_012_draft() -> None:
    class _WelcomeEditorDriver:
        def __init__(self, *, save_disabled: bool = True) -> None:
            self.current_url = "https://studio.youtube.com/video/q1-pCuMuEio/edit"
            self.title = "Video details - YouTube Studio"
            self.welcome_open = True
            self.save_disabled = save_disabled

        def get(self, url: str) -> None:
            self.current_url = url

        def execute_script(self, script: str, *_a: Any) -> Any:
            if "welcome-dialog" in script:
                if self.welcome_open:
                    self.welcome_open = False
                    return 1
                return 0
            if "PAcreator_chat_streaming" in script:
                return False
            # DETAIL_SNAPSHOT_SCRIPT
            return {
                "channel_id": "UCVSmg5aOhP4tnQ9KFUg97qA",
                "url": self.current_url,
                "save_present": True,
                "save_disabled": self.save_disabled,
                "prompt_open": self.welcome_open,
                "made_for_kids": False,
                "audience_ready": True,
                "title": "Antifa FM Track",
                "description": "Clean saved description #AntifaFMcom",
            }

    clean_drv = _WelcomeEditorDriver(save_disabled=True)
    assert dismiss_passive_studio_promo_dialogs(None) == 0
    res = rectify_safe_studio_stall("edge", driver=clean_drv)
    assert res["rectified"] is True
    assert res["action"] == "returned_from_clean_editor"
    assert res["dismissed_promo_dialogs"] == 1
    assert clean_drv.current_url == "https://studio.youtube.com/channel/UCVSmg5aOhP4tnQ9KFUg97qA/videos/short"

    dirty_drv = _WelcomeEditorDriver(save_disabled=False)
    res_dirty = rectify_safe_studio_stall("edge", driver=dirty_drv)
    assert res_dirty["rectified"] is False
    assert res_dirty["reason"] == "unsaved_editor_draft_or_dialog"


def test_uploader_falls_back_from_inbox_and_releases_pretransfer_lease_on_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from modules.platform_integration.youtube_shorts_scheduler.tests.test_studio_dom_uploader import (
        MOVE2JAPAN_ID,
        UNDAODU_ID,
        _FakeQueue,
        _FakeStudioDriver,
    )

    sample = tmp_path / "cut.mp4"
    sample.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0102" * 64)
    monkeypatch.setattr(uploader, "require_public_gate", lambda: None)
    monkeypatch.setattr(
        uploader,
        "get_channel_config",
        lambda key: {"id": UNDAODU_ID, "name": "UnDaoDu", "handle": "@undaodu", "preferred_port": 9222} if key == "undaodu" else None,
    )
    monkeypatch.setattr(uploader, "configured_audience", lambda _cid: False)

    # 1. confirm_index_catalog_channel blocks with studio_source_unverified (e.g. sitting on /comments/inbox) -> fallback aligns & uploads
    async def _inbox_unverified(driver, channel_id, content_type, handle, *, on_blocked=None, **_kw):
        if on_blocked:
            on_blocked("studio_source_unverified")
        return False

    monkeypatch.setattr(uploader.channel_config, "confirm_index_catalog_channel", _inbox_unverified, raising=False)
    monkeypatch.setattr(uploader, "align_brand_account_fallback", lambda *_a, **_kw: True)

    ok_drv = _FakeStudioDriver(native_id=UNDAODU_ID, video_id="FromInbox01")
    ok_q = _FakeQueue()
    up_res = uploader.upload_video_via_studio_dom(
        channel_key="undaodu",
        video_path=sample,
        title="0102 Condensed Archive Session",
        description="Condensed livestream archive cut #UnDaoDu #0102",
        made_for_kids=False,
        ledger_path=tmp_path / "uploads.json",
        driver_factory=lambda _: ok_drv,
        page_targets_fn=lambda _: [{"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/comments/inbox"}],
        command_queue=ok_q,
        sleep_fn=lambda _: None,
    )
    assert up_res.video_id == "FromInbox01"
    assert ok_q.lease is None

    # 2. Pre-send_keys mismatch releases temporary lease so DAEmon is not permanently held
    wrong_drv = _FakeStudioDriver(native_id=MOVE2JAPAN_ID)
    pre_q = _FakeQueue()
    monkeypatch.setattr(uploader, "align_brand_account_fallback", lambda *_a, **_kw: True)
    with pytest.raises(uploader.StudioUploadBlocked, match="native_channel_mismatch"):
        uploader.upload_video_via_studio_dom(
            channel_key="undaodu",
            video_path=sample,
            title="0102 Condensed Archive Session",
            description="Condensed livestream archive cut #UnDaoDu #0102",
            made_for_kids=False,
            ledger_path=tmp_path / "uploads2.json",
            driver_factory=lambda _: wrong_drv,
            page_targets_fn=lambda _: [{"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{MOVE2JAPAN_ID}/videos/short"}],
            command_queue=pre_q,
            sleep_fn=lambda _: None,
        )
    assert wrong_drv.state["sent_file"] is None
    assert pre_q.lease is None
    assert pre_q.finished is True


def test_refresh_all_channels_memex_projects_video_lab_daily_mint_when_enabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "true")
    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.video_lab_feeder_policy.DEFAULT_FEEDER_LEDGER",
        tmp_path / "feeder_ledger.json",
    )
    roster = [
        {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA", "name": "antifaFM", "roles": ["shorts"], "content_types": ["short"]},
        {"key": "us_story_time", "id": "UCfo9NxwyjAQvaVn3cEjXT4g", "name": "Us Story Time", "shorts": {"made_for_kids": True}, "roles": ["shorts"], "content_types": ["short"]},
    ]
    monkeypatch.setattr(
        "modules.infrastructure.shared_utilities.youtube_channel_registry.get_channels_readonly",
        lambda role=None: list(roster),
    )
    monkeypatch.setattr(
        feeder,
        "discover_channel_mint_candidate",
        lambda ch, **_kw: (
            {
                "strategy": "antifafm_song_catalog",
                "content_type": "short",
                "source_channel_key": "antifafm",
                "source_id": "song-1",
                "lineage_key": "song:song-1:lego_short",
                "pc_media_ready": True,
                "topic_tags": ["antifaFM"],
            }
            if ch.get("key") == "antifafm"
            else None
        ),
    )
    sched_dir = tmp_path / "sched"
    idx_dir = tmp_path / "idx"
    sched_dir.mkdir()
    idx_dir.mkdir()
    (sched_dir / "channel_schedule_cache.json").write_text(
        json.dumps({
            "antifafm": {"channel_id": "UCVSmg5aOhP4tnQ9KFUg97qA", "inventory_complete": True, "last_unlisted_count": 0},
            "us_story_time": {"channel_id": "UCfo9NxwyjAQvaVn3cEjXT4g", "inventory_complete": True, "last_unlisted_count": 0},
        }),
        encoding="utf-8",
    )
    (idx_dir / "_channel_index_audit.json").write_text(
        json.dumps({
            "antifafm": {"channel_id": "UCVSmg5aOhP4tnQ9KFUg97qA", "settled_empty": True},
            "us_story_time": {"channel_id": "UCfo9NxwyjAQvaVn3cEjXT4g", "settled_empty": True},
        }),
        encoding="utf-8",
    )

    memex = dae_vitals.refresh_all_channels_memex(
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        persist=True,
    )
    antifa_stages = [t["stage"] for t in memex["channels"]["antifafm"]["wsp15_queue"]]
    assert "video_lab_daily_mint" in antifa_stages
    assert memex["channels"]["us_story_time"]["all_goals_complete"] is True
    assert memex["channels"]["us_story_time"]["wsp15_next_action"]["stage"] == "channel_complete_timeout"


def test_dae_video_lab_auto_governor_turns_on_and_off_with_backoff_disk_and_anti_highlight_hygiene(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import timedelta
    from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_mint_renderer import (
        compose_mint_metadata,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        is_highlight_title,
    )

    ch_entry = {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw", "timezone": "Asia/Tokyo"}
    fake_cand = {
        "strategy": "top_view_cohort_highlights",
        "content_type": "short",
        "source_channel_key": "move2japan",
        "source_id": "dUQ90udCvIU",
        "lineage_key": "clip:dUQ90udCvIU:0:50",
        "title_seed": "Highlight 7:46:58 - 7:51:58 from Move2Japan is live!",
        "source_title": "Highlight 7:46:58 - 7:51:58 from Move2Japan is live!",
        "topic_tags": ["Highlight", "JapanLife"],
        "pc_media_ready": True,
        "media_path": str(tmp_path / "dUQ90udCvIU.mp4"),
        "start_sec": 0.0,
        "end_sec": 50.0,
    }
    monkeypatch.setattr(feeder, "discover_channel_mint_candidate", lambda *_a, **_kw: dict(fake_cand))
    led = DailyFeederLedger(tmp_path / "gov_ledger.json")
    now = datetime(2026, 12, 27, 1, 0, tzinfo=timezone.utc)  # 10:00 JST

    # 1. 'auto' mode turns OFF when 20-video pipe is full (deficit <= 0) AND unlisted reserve >= min_unlisted_buffer (3)
    monkeypatch.setenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "auto")
    assert feeder.feeder_runtime_mode() == "auto"
    assert feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=4, total_pipe_deficit=0, ledger=led, now_utc=now
    ) is None

    # 2. 'auto' mode turns ON automatically when scheduled pipe drops below 20 (deficit > 0) -> auto_pipe_replenish (MPS=12)
    on_task = feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=4, total_pipe_deficit=6, ledger=led, now_utc=now
    )
    assert on_task is not None and on_task["trigger"] == "auto_pipe_replenish" and on_task["mps_score"] == 12

    # 3. 'auto' mode escalates to P0 (MPS=16) when unlisted buffer is depleted (< 3) and pipe has deficit
    p0_task = feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=1, total_pipe_deficit=6, ledger=led, now_utc=now
    )
    assert p0_task is not None and p0_task["trigger"] == "unlisted_buffer_depleted" and p0_task["mps_score"] == 16

    # 4. Auto-scheduled channel is NOT false-locked by historical channel unlisted count (66), but staging-only is capped at 12
    assert feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=66, total_pipe_deficit=4, ledger=led, now_utc=now,
    ) is not None
    staging_pol = {"schema_version": "video_lab_feeder_policy.v1", "channels": {"move2japan": {"enabled": True, "auto_schedule_upload": False}}}
    assert feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=12, total_pipe_deficit=8, policy=staging_pol, ledger=led,
        now_utc=now, feeder_enabled_override="true",
    ) is None

    # 5. Failure circuit-breaker & exponential backoff turns OFF during cooldown and trips daily cap at 3 failures
    brk1 = led.record_failure("move2japan", error="RuntimeError:ytdlp_429", base_backoff_sec=1800, channel_tz="Asia/Tokyo", now_utc=now)
    assert brk1["failures_today"] == 1
    assert feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=1, total_pipe_deficit=6, ledger=led, now_utc=now + timedelta(minutes=10)
    ) is None
    assert feeder.evaluate_daily_feeder_wsp15_task(
        ch_entry, unlisted_known=True, unlisted_count=1, total_pipe_deficit=6, ledger=led, now_utc=now + timedelta(minutes=35)
    ) is not None
    led.record_failure("move2japan", error="RuntimeError:ytdlp_429", base_backoff_sec=1800, channel_tz="Asia/Tokyo", now_utc=now + timedelta(minutes=36))
    led.record_failure("move2japan", error="RuntimeError:ytdlp_429", base_backoff_sec=1800, channel_tz="Asia/Tokyo", now_utc=now + timedelta(hours=3))
    in_b, reason = led.is_in_failure_backoff("move2japan", max_failures_per_day=3, channel_tz="Asia/Tokyo", now_utc=now + timedelta(hours=10))
    assert (in_b, reason) == (True, "daily_failure_cap_reached")
    assert led.is_in_failure_backoff("move2japan", max_failures_per_day=3, channel_tz="Asia/Tokyo", now_utc=now + timedelta(hours=16)) == (False, None)

    # 6. Low free-disk floor (< min_free_disk_gb) blocks mint before yt-dlp/ffmpeg runs (using real stop_active('scheduling'))
    led_clean = DailyFeederLedger(tmp_path / "disk_ledger.json")
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "ABSENT_STOP_FILE"))
    monkeypatch.setenv("YT_VIDEO_LAB_MIN_FREE_DISK_GB", "999999")
    low_disk = feeder.execute_daily_channel_mint(ch_entry, staging_dir=tmp_path / "staged", ledger=led_clean, now_utc=now)
    assert low_disk["ok"] is False and low_disk["status"] == "blocked_low_disk_space"

    # 7. Anti-Highlight metadata hygiene: minted titles/tags never emit 'Highlight' or '#Highlight'
    prof = feeder.resolve_channel_feeder_profile(ch_entry)
    title, desc = compose_mint_metadata(prof, fake_cand)
    assert is_highlight_title(title) is False
    assert "highlight" not in title.lower()
    assert "#highlight" not in desc.lower()
    assert "#Japanlife" in desc and "#Move2Japan" in desc
