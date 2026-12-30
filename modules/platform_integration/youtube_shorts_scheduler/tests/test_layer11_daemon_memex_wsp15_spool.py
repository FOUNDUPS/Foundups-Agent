# -*- coding: utf-8 -*-
"""Regression suite for Layer 11: DAEmon Stall Auto-Rectification, Unified Memex,
WSP 15 MPS Goal-Pivoting Spooler, 6h-12h Complete-Channel Timeout, Ask Studio Title/Description
Optimization, Scheduled-First Indexing, and 6-Process Verification Schema."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from modules.ai_intelligence.video_indexer.skillz.studio_ask_seo.seo_engine import (
    audit_video_seo,
    compose_seo_copy,
    execute_skill as execute_seo_skill,
)
from modules.ai_intelligence.video_indexer.src.ask_answer import response_digest
from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import StudioAskIndexer
from modules.communication.livechat.src.studio_stall import rectify_safe_studio_stall
from modules.communication.livechat.src.youtube_dae_heartbeat import (
    HeartbeatStatus,
    YouTubeDAEHeartbeat,
)
from modules.platform_integration.youtube_shorts_scheduler.skillz.dae_spool_pilot.executor import (
    execute_skill as execute_spool_skill,
)
from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
    evaluate_channel_wsp15_spool,
    get_scheduled_unindexed_video_ids,
    is_channel_in_complete_timeout,
    refresh_all_channels_memex,
    run_dae_process_schema_audit,
)
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import (
    ScheduleTracker,
)

CH_M2J = "UC-LSSlOZwpGIRIYihaz8zCw"
CH_STORY = "UCfo9NxwyjAQvaVn3cEjXT4g"
VID_1 = "b1Fn-NH_D5Q"
VID_2 = "C3N04yW_CSM"


def _write_ask_index(
    index_root,
    channel_key: str,
    video_id: str,
    *,
    title: str = "How Japan Residency Works: Complete Step-by-Step Guide",
    suggested_title: str = "How Japan Residency Works: Complete Step-by-Step Guide",
    title_optimized: bool | None = None,
    preoptimized: bool = False,
):
    ch_dir = index_root / channel_key
    ch_dir.mkdir(parents=True, exist_ok=True)
    ans = {
        "source_video_id": video_id,
        "content_category": "educational",
        "topics": ["Japan Residency", "Visa Rules"],
        "suggested_title": suggested_title,
        "viewer_description": (
            "Detailed breakdown of Japan residency requirements, municipal registration, "
            "and visa renewal timelines for long-term residents."
        ),
        "segments": [
            {"time": "0:00", "topic": "Residency Requirements", "summary": "Visa qualification overview."},
            {"time": "1:30", "topic": "Renewal Checklist", "summary": "Required documents at immigration."},
        ],
    }
    if title_optimized is not None:
        ans["title_optimized"] = title_optimized
    raw = json.dumps(ans, ensure_ascii=False, separators=(",", ":"))
    doc = {
        "video_id": video_id,
        "channel": channel_key,
        "title": title,
        "indexed_at": "2026-12-25T01:00:00+00:00",
        "transcript_source": "gemini_summary",
        "success": True,
        "metadata": {
            "retrieval_eligible": True,
            "topics": ans["topics"],
            "provenance": {
                "provider": "youtube_studio_ask",
                "capture": "settled_studio_edit_answer",
                "identity_verified": True,
                "requested_video_id": video_id,
                "response_video_id": video_id,
                "response_sha256": response_digest(raw),
            },
        },
        "gemini_summary": {"ask_response": raw},
    }
    if preoptimized:
        doc["preoptimization"] = {"unlisted_seo_ready": True}
    (ch_dir / f"{video_id}.json").write_text(json.dumps(doc), encoding="utf-8")
    return doc, raw


def test_rectify_safe_studio_stall_heals_oops_and_clean_catalog_while_preserving_012_drafts(monkeypatch):
    monkeypatch.setattr("modules.communication.livechat.src.studio_stall.time.sleep", lambda _s: None)

    # 1. Edge 'Oops' Brand-Account URL/cookie mismatch -> redirects to https://studio.youtube.com/
    class OopsDriver:
        current_url = "https://studio.youtube.com/channel/UCVSmg5aOhP4tnQ9KFUg97qA/comments/inbox"
        title = "Oops"

        def get(self, url):
            assert url == "https://studio.youtube.com/"
            self.current_url = "https://studio.youtube.com/channel/UCSNTUXjAgpd4sgWYP0xoJgw"
            self.title = "Channel dashboard - YouTube Studio"

    res_oops = rectify_safe_studio_stall("edge", driver=OopsDriver())
    assert res_oops["rectified"] is True
    assert res_oops["action"] == "healed_oops_brand_mismatch"

    # 2. Chrome stranded on clean /videos/upload catalog -> verified clean
    class CleanCatalogDriver:
        current_url = f"https://studio.youtube.com/channel/{CH_M2J}/videos/upload?filter=UNLISTED"
        title = "Channel content - YouTube Studio"

        def execute_script(self, _script):
            return False

    res_cat = rectify_safe_studio_stall("chrome", driver=CleanCatalogDriver())
    assert res_cat["rectified"] is True
    assert res_cat["action"] == "verified_clean_studio_surface"

    # 3. Unsaved 012 editor draft (save_disabled=False) -> MUST fail closed and preserve draft!
    class DirtyEditorDriver:
        current_url = f"https://studio.youtube.com/video/{VID_1}/edit"
        title = "Video details - YouTube Studio"
        navigated = False

        def execute_script(self, script):
            if "PAcreator_chat_streaming" in script:
                return False
            return {"save_disabled": False, "prompt_open": False, "channel_id": CH_M2J}

        def get(self, _url):
            self.navigated = True

    dirty_drv = DirtyEditorDriver()
    res_dirty = rectify_safe_studio_stall("chrome", driver=dirty_drv)
    assert res_dirty["rectified"] is False
    assert res_dirty["reason"] == "unsaved_editor_draft_or_dialog"
    assert dirty_drv.navigated is False

    # 4. Clean saved editor (save_disabled=True, prompt_open=False, no draft) -> returns to catalog
    class CleanEditorDriver:
        current_url = f"https://studio.youtube.com/video/{VID_1}/edit"
        title = "Video details - YouTube Studio"

        def execute_script(self, script):
            if "PAcreator_chat_streaming" in script:
                return False
            return {"save_disabled": True, "prompt_open": False, "channel_id": CH_M2J}

        def get(self, url):
            self.current_url = url

    res_clean_ed = rectify_safe_studio_stall("chrome", driver=CleanEditorDriver())
    assert res_clean_ed["rectified"] is True
    assert res_clean_ed["action"] == "returned_from_clean_editor"
    assert res_clean_ed["url"].endswith(f"/channel/{CH_M2J}/videos/short")


@pytest.mark.asyncio
async def test_heartbeat_escalates_persistent_stalls_to_critical_and_tracks_autonomous_fixes(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("YT_DAEMON_STALL_CRITICAL_SECONDS", "60")

    fake_dae = SimpleNamespace(
        current_video_id=None,
        _studio_activity={},
        _browser_loop_states={"edge": {"state": "held", "reason": "studio_source_unverified"}},
    )
    hb = YouTubeDAEHeartbeat(fake_dae, heartbeat_interval=30, enable_ai_overseer=False)

    # First pulse: stall < 60s -> WARNING
    await hb._pulse()
    assert hb.last_heartbeat.status == HeartbeatStatus.WARNING

    # Backdate stall start > 60s -> escalates to CRITICAL and counts error
    hb._stall_started_monotonic["edge"] -= 120.0
    await hb._pulse()
    assert hb.last_heartbeat.status == HeartbeatStatus.CRITICAL
    assert hb.total_errors_detected == 1

    # DAEmon supervisor rectifies Edge -> increments fixes_applied and returns to HEALTHY
    fake_dae._browser_loop_states["edge"] = {"state": "running"}
    hb.record_fix_applied("edge", "healed_oops_brand_mismatch")
    hb.start_time = hb.start_time.replace(year=hb.start_time.year - 1)  # uptime > 60s
    await hb._pulse()
    assert hb.total_fixes_applied == 1
    assert hb.last_heartbeat.fixes_applied == 1
    assert hb.last_heartbeat.status == HeartbeatStatus.HEALTHY


@pytest.mark.asyncio
async def test_verify_channel_context_prioritizes_owned_edit_surface_over_body_copy_words():
    class OwnedVideoWithPermissionWordDriver:
        title = "Video details - YouTube Studio"

        def find_element(self, by, selector):
            if selector == "body":
                return SimpleNamespace(
                    text="0 - 0:55 from stream: why citizens need no permission when service is unavailable"
                )
            return SimpleNamespace(text="")

    indexer = StudioAskIndexer(driver=OwnedVideoWithPermissionWordDriver())
    indexer._first_element = lambda _sels: SimpleNamespace(tag_name="ytcp-social-suggestions-textbox")
    assert await indexer._verify_channel_context(VID_1) is True

    class OopsPermissionPageDriver:
        title = "Oops"

        def find_element(self, by, selector):
            return SimpleNamespace(text="Oops, you don't have permission to view this page.")

    oops_indexer = StudioAskIndexer(driver=OopsPermissionPageDriver())
    oops_indexer._first_element = lambda _sels: None
    assert await oops_indexer._verify_channel_context(VID_1) is False


@pytest.mark.asyncio
async def test_ask_studio_title_optimization_upgrades_clip_range_and_ask_flagged_titles(tmp_path):
    idx, payload = _write_ask_index(
        tmp_path,
        "move2japan",
        VID_1,
        title="0 - 0:55 from wtf #trump will send us troops to #gaza #move2japan show live!",
        suggested_title="Why Foreign Policy Shifts Spark Expat Moves to Japan",
        title_optimized=False,
    )
    raw_title = "0 - 0:55 from wtf #trump will send us troops to #gaza #move2japan show live!"
    issues = audit_video_seo(
        raw_title,
        "Short clip",
        video_id=VID_1,
        content_type="short",
        index=idx,
    )
    assert "seo_title_ask_upgrade_recommended" in issues

    new_title, new_desc = compose_seo_copy(
        raw_title,
        "Short clip",
        payload,
        VID_1,
        content_type="short",
        seo_issues=issues,
    )
    assert new_title == "Why Foreign Policy Shifts Spark Expat Moves to Japan"
    assert "Detailed breakdown of Japan residency requirements" in new_desc

    q_res = await execute_seo_skill(
        action="ask_title_desc_question",
        title=raw_title,
        description="Short clip",
        video_id=VID_1,
        channel_key="move2japan",
        content_type="short",
        index=idx,
    )
    assert q_res["ok"] is True
    assert q_res["needs_title_upgrade"] is True
    assert q_res["needs_description_upgrade"] is True
    assert VID_1 in q_res["ask_prompt"]


def test_memex_continuity_wsp15_pivoting_and_complete_channel_6h_timeout(tmp_path, monkeypatch):
    sched_dir = tmp_path / "sched_mem"
    idx_dir = tmp_path / "video_index"
    sched_dir.mkdir(parents=True)
    idx_dir.mkdir(parents=True)
    monkeypatch.setenv("YT_COMPLETE_CHANNEL_TIMEOUT_SECONDS", "21600")

    # Seed ScheduleTracker for Move2Japan with 2 future scheduled Shorts (1 indexed, 1 unindexed)
    from datetime import datetime, timedelta
    import pytz

    now_jst = datetime.now(pytz.timezone("Asia/Tokyo"))
    d1 = now_jst + timedelta(days=2)
    d2 = now_jst + timedelta(days=3)
    date_1 = f"{d1.strftime('%b')} {d1.day}, {d1.year}"
    date_2 = f"{d2.strftime('%b')} {d2.day}, {d2.year}"
    tracker = ScheduleTracker(CH_M2J, storage_dir=sched_dir, content_type="short")
    tracker.schedule = {date_1: 1, date_2: 1}
    tracker.video_ids = {date_1: [VID_1], date_2: [VID_2]}
    tracker.occupied_slots = [
        {"video_id": VID_1, "date": date_1, "time": "9:15 AM", "timezone": "Asia/Tokyo"},
        {"video_id": VID_2, "date": date_2, "time": "9:15 PM", "timezone": "Asia/Tokyo"},
    ]
    tracker.save()
    _write_ask_index(idx_dir, "move2japan", VID_1)

    missing_ids = get_scheduled_unindexed_video_ids(
        CH_M2J, "move2japan", content_type="short", scheduler_mem_dir=sched_dir, index_root=idx_dir
    )
    assert missing_ids == [VID_2]

    m2j_entry = {
        "id": CH_M2J,
        "key": "move2japan",
        "name": "Move2Japan",
        "timezone": "Asia/Tokyo",
        "roles": ["shorts", "indexing", "comments"],
        "content_types": ["short", "upload"],
        "browser": {"preferred_browser": "chrome"},
    }
    sched_cache = {
        "move2japan": {
            "channel_id": CH_M2J,
            "inventory_complete": True,
            "last_unlisted_count": 15,
        },
        "us_story_time": {
            "channel_id": CH_STORY,
            "inventory_complete": True,
            "settled_empty": True,
            "last_unlisted_count": 0,
        },
    }
    (sched_dir / "channel_schedule_cache.json").write_text(json.dumps(sched_cache), encoding="utf-8")

    # Stage A: Move2Japan has <20 scheduled + 15 unlisted -> top WSP 15 task is schedule_refill (P0, MPS=17)
    ev_m2j = evaluate_channel_wsp15_spool(
        m2j_entry,
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        schedule_cache=sched_cache,
        comments_gate={"comments_stop_active": True, "comment_reactions": True},
        pipe_target=20,
    )
    assert ev_m2j["scheduling"]["short"]["horizon_end"] == f"{date_2} @ 9:15 PM"
    assert ev_m2j["scheduling"]["short"]["next_pickup_slot"] is not None
    assert ev_m2j["wsp15_next_action"]["stage"] == "schedule_refill"
    assert ev_m2j["wsp15_next_action"]["mps_score"] == 17
    assert ev_m2j["wsp15_next_action"]["priority"] == "P0"

    # Stage B: Once pipe target (e.g. pipe_target=2) is met on Shorts-only surface, pivots to scheduled_index_audit (P1, MPS=15)
    m2j_shorts_only = {**m2j_entry, "content_types": ["short"]}
    ev_pivot = evaluate_channel_wsp15_spool(
        m2j_shorts_only,
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        schedule_cache=sched_cache,
        comments_gate={"comments_stop_active": True},
        pipe_target=2,
    )
    assert ev_pivot["wsp15_next_action"]["stage"] == "scheduled_index_audit"
    assert ev_pivot["wsp15_next_action"]["mps_score"] == 15
    assert ev_pivot["wsp15_next_action"]["target_video_ids"] == [VID_2]

    # Stage C: Once VID_2 is also indexed, pivots to unlisted_pre_optimize (P1, MPS=13)
    _write_ask_index(idx_dir, "move2japan", VID_2)
    ev_preopt = evaluate_channel_wsp15_spool(
        m2j_shorts_only,
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        schedule_cache=sched_cache,
        comments_gate={"comments_stop_active": True},
        pipe_target=2,
    )
    assert ev_preopt["wsp15_next_action"]["stage"] == "unlisted_pre_optimize"
    assert ev_preopt["wsp15_next_action"]["mps_score"] == 13

    # Stage D: Us Story Time has 0 unlisted, 0 unindexed scheduled, 0 backlog -> P4 complete & 6h timeout!
    (idx_dir / "_channel_index_audit.json").write_text(
        json.dumps({"us_story_time": {"channel_id": CH_STORY, "settled_empty": True}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "modules.infrastructure.shared_utilities.youtube_channel_registry.get_channels_readonly",
        lambda role="shorts": [
            m2j_shorts_only,
            {
                "id": CH_STORY,
                "key": "us_story_time",
                "name": "Us Story Time",
                "timezone": "America/New_York",
                "roles": ["shorts", "indexing"],
                "content_types": ["short", "upload"],
                "browser": {"preferred_browser": "edge"},
            },
        ],
    )
    now_fixed = 1_800_000_000.0
    refresh_all_channels_memex(
        scheduler_mem_dir=sched_dir, index_root=idx_dir, now_ts=now_fixed, persist=True
    )
    in_to, rem = is_channel_in_complete_timeout(
        "us_story_time", channel_id=CH_STORY, scheduler_mem_dir=sched_dir, now_ts=now_fixed + 60.0
    )
    assert in_to is True
    assert rem == pytest.approx(21540.0, abs=1.0)


@pytest.mark.asyncio
async def test_six_process_verification_schema_and_dae_spool_pilot_skill_pass(tmp_path):
    sched_dir = tmp_path / "sched_mem"
    idx_dir = tmp_path / "video_index"
    sched_dir.mkdir(parents=True)
    idx_dir.mkdir(parents=True)

    report = await execute_spool_skill(
        action="verify_processes",
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        probe_ports=False,
    )
    assert report["ok"] is True
    assert set(report["schemas"]) == {
        "daemon_watchdog",
        "commenting_probe",
        "scheduling_memex",
        "scheduled_indexing",
        "ask_studio_title_desc_seo",
        "wsp15_spool_and_timeout",
    }
    for name, check in report["schemas"].items():
        assert check["ok"] is True, f"Process schema failed: {name} -> {check}"
