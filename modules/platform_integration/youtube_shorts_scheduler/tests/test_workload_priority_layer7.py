# -*- coding: utf-8 -*-
"""Layer 7 regression tests for zero-hardcoding workload-aware channel priority,
empty-audit exponential backoff (Us Story Time / HornetHunter.com), high-unlisted
backlog ordering (Move2Japan), and Ask Studio indexing backlog priority + adaptive
batch boost (FoundUps & UnDaoDu)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from modules.ai_intelligence.video_indexer.src import studio_ask_indexer
from modules.platform_integration.youtube_shorts_scheduler.scripts import launch as launch_mod
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker


def _write_stub(ch_dir: Path, video_id: str) -> None:
    ch_dir.mkdir(parents=True, exist_ok=True)
    (ch_dir / f"{video_id}.json").write_text(
        json.dumps({"video_id": video_id, "indexer": "scheduler_stub", "metadata": {}}),
        encoding="utf-8",
    )


def _write_ask(ch_dir: Path, video_id: str) -> None:
    ch_dir.mkdir(parents=True, exist_ok=True)
    (ch_dir / f"{video_id}.json").write_text(
        json.dumps({
            "video_id": video_id,
            "transcript_source": "gemini_summary",
            "metadata": {"provenance": {"provider": "youtube_studio_ask"}},
        }),
        encoding="utf-8",
    )


def test_refill_rotation_demotes_verified_empty_channels_below_active_backlogs(monkeypatch):
    """Channels audited at 0 unlisted videos (e.g. Us Story Time / HornetHunter) must NEVER jump
    ahead of Move2Japan / UnDaoDu / antifaFM solely because 0 scheduled < 20 target."""
    from modules.communication.livechat.src import operator_command_queue as queue

    channels_meta = {
        "hornethunter": {"id": "UC_lY08knSkEV5FCZj9Xf37A", "timezone": "Asia/Tokyo", "content_types": ["short", "upload"]},
        "move2japan": {"id": "UC-LSSlOZwpGIRIYihaz8zCw", "timezone": "Asia/Tokyo", "content_types": ["short", "upload"]},
        "undaodu": {"id": "UCfHM9Fw9HD-NwiS0seD_oIA", "timezone": "Asia/Tokyo", "content_types": ["short", "upload"]},
        "us_story_time": {"id": "UCfo9NxwyjAQvaVn3cEjXT4g", "timezone": "America/New_York", "content_types": ["short", "upload"]},
        "antifafm": {"id": "UCVSmg5aOhP4tnQ9KFUg97qA", "timezone": "America/New_York", "content_types": ["short", "upload"]},
        "foundups": {"id": "UCSNTUXjAgpd4sgWYP0xoJgw", "timezone": "America/New_York", "content_types": ["short", "upload"]},
    }
    scheduled_counts = {
        "UC_lY08knSkEV5FCZj9Xf37A": 0,   # HornetHunter: 0 scheduled, 0 unlisted!
        "UC-LSSlOZwpGIRIYihaz8zCw": 19,  # Move2Japan: 19 scheduled, 1149 unlisted!
        "UCfHM9Fw9HD-NwiS0seD_oIA": 11,  # UnDaoDu: 11 scheduled, 86 unlisted!
        "UCfo9NxwyjAQvaVn3cEjXT4g": 0,   # Us Story Time: 0 scheduled, 0 unlisted!
        "UCVSmg5aOhP4tnQ9KFUg97qA": 13,  # antifaFM: 13 scheduled, 10 unlisted!
        "UCSNTUXjAgpd4sgWYP0xoJgw": 24,  # FoundUps: 24 scheduled, 20 unlisted!
    }
    schedule_cache = {
        "hornethunter": {"channel_id": "UC_lY08knSkEV5FCZj9Xf37A", "inventory_complete": True, "last_unlisted_count": 0},
        "move2japan": {"channel_id": "UC-LSSlOZwpGIRIYihaz8zCw", "inventory_complete": True, "last_unlisted_count": 1149},
        "undaodu": {"channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA", "inventory_complete": True, "last_unlisted_count": 86},
        "us_story_time": {"channel_id": "UCfo9NxwyjAQvaVn3cEjXT4g", "inventory_complete": True, "last_unlisted_count": 0},
        "antifafm": {"channel_id": "UCVSmg5aOhP4tnQ9KFUg97qA", "inventory_complete": True, "last_unlisted_count": 10},
        "foundups": {"channel_id": "UCSNTUXjAgpd4sgWYP0xoJgw", "inventory_complete": True, "last_unlisted_count": 20},
    }

    monkeypatch.setenv("YT_VIDEO_PROCESSING_ENABLED", "false")
    monkeypatch.setattr(launch_mod, "get_channel_by_key", lambda k: channels_meta[k])
    monkeypatch.setattr(queue, "get_unresolved_scheduling_claims", lambda _cid: [])
    monkeypatch.setattr(ScheduleTracker, "__init__", lambda self, cid, **kw: setattr(self, "cid", cid))
    monkeypatch.setattr(ScheduleTracker, "confirmed_future_count", lambda self, tz, **kw: scheduled_counts[self.cid])

    chrome_order, _ = launch_mod._refill_rotation(
        ["hornethunter", "move2japan", "undaodu"], 20, schedule_cache=schedule_cache
    )
    assert chrome_order == ["undaodu", "move2japan", "hornethunter"]

    edge_order, _ = launch_mod._refill_rotation(
        ["us_story_time", "foundups", "antifafm"], 20, schedule_cache=schedule_cache
    )
    assert edge_order == ["antifafm", "foundups", "us_story_time"]

    # When both UnDaoDu and Move2Japan meet >= 20, Move2Japan (1149 unlisted) ranks FIRST ahead of UnDaoDu (86 unlisted)
    scheduled_counts["UCfHM9Fw9HD-NwiS0seD_oIA"] = 22
    scheduled_counts["UC-LSSlOZwpGIRIYihaz8zCw"] = 22
    chrome_surplus_order, _ = launch_mod._refill_rotation(
        ["hornethunter", "undaodu", "move2japan"], 20, schedule_cache=schedule_cache
    )
    assert chrome_surplus_order == ["move2japan", "undaodu", "hornethunter"]


def test_empty_channel_cooldown_scales_exponentially_and_resets_on_new_upload(monkeypatch):
    monkeypatch.setattr(launch_mod, "_SKIP_COOLDOWN_SECONDS", 1800)
    monkeypatch.setattr(launch_mod, "_MAX_EMPTY_COOLDOWN_SECONDS", 14400)
    cid = "UCfo9NxwyjAQvaVn3cEjXT4g"
    cache = {}

    now = [100_000.0]
    monkeypatch.setattr(launch_mod._time, "time", lambda: now[0])

    # Pass 1 empty -> 30m (1800s) cooldown
    launch_mod._record_channel_result("us_story_time", cache, 0, 0, channel_id=cid, inventory_complete=True)
    assert cache["us_story_time"]["consecutive_empty_passes"] == 1
    assert launch_mod._channel_empty_cooldown_seconds(cache["us_story_time"]) == 1800.0
    now[0] += 1900.0
    assert not launch_mod._should_skip_channel("us_story_time", cache, channel_id=cid)

    # Pass 2 empty -> 60m (3600s) cooldown
    launch_mod._record_channel_result("us_story_time", cache, 0, 0, channel_id=cid, inventory_complete=True)
    assert cache["us_story_time"]["consecutive_empty_passes"] == 2
    assert launch_mod._channel_empty_cooldown_seconds(cache["us_story_time"]) == 3600.0
    now[0] += 2400.0  # 40m elapsed -> still skipped under 60m adaptive backoff!
    assert launch_mod._should_skip_channel("us_story_time", cache, channel_id=cid)

    # New unlisted upload appears -> streak resets immediately to 0!
    launch_mod._record_channel_result("us_story_time", cache, 3, 0, channel_id=cid, inventory_complete=True)
    assert cache["us_story_time"]["consecutive_empty_passes"] == 0
    assert not launch_mod._should_skip_channel("us_story_time", cache, channel_id=cid)


def test_indexing_priority_ranks_foundups_and_undaodu_first_with_adaptive_boost_and_demotes_empty(tmp_path, monkeypatch):
    index_root = tmp_path / "video_index"
    # Populate realistic local artifact distributions:
    # Chrome: UnDaoDu (60 stubs, 5 ask) vs Move2Japan (70 stubs, 15 ask, 1149 unlisted scheduling pressure) vs HornetHunter (0 stubs, 8 ask, 0 unlisted)
    for i in range(60):
        _write_stub(index_root / "undaodu", f"ud_stub_{i:04d}")
    for i in range(5):
        _write_ask(index_root / "undaodu", f"ud_ask_{i:04d}")

    for i in range(70):
        _write_stub(index_root / "move2japan", f"m2j_stub_{i:04d}")
    for i in range(15):
        _write_ask(index_root / "move2japan", f"m2j_ask_{i:04d}")

    for i in range(8):
        _write_ask(index_root / "hornethunter", f"hh_ask_{i:04d}")

    # Edge: FoundUps (65 stubs, 10 ask, pipe >= 20 met) vs antifaFM (40 stubs, 15 ask) vs Us Story Time (0 files, 0 unlisted)
    for i in range(65):
        _write_stub(index_root / "foundups", f"fu_stub_{i:04d}")
    for i in range(10):
        _write_ask(index_root / "foundups", f"fu_ask_{i:04d}")

    for i in range(40):
        _write_stub(index_root / "antifafm", f"afm_stub_{i:04d}")
    for i in range(15):
        _write_ask(index_root / "antifafm", f"afm_ask_{i:04d}")

    schedule_cache = {
        "move2japan": {"channel_id": "UC-LSSlOZwpGIRIYihaz8zCw", "inventory_complete": True, "last_unlisted_count": 1149},
        "undaodu": {"channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA", "inventory_complete": True, "last_unlisted_count": 86},
        "hornethunter": {"channel_id": "UC_lY08knSkEV5FCZj9Xf37A", "inventory_complete": True, "last_unlisted_count": 0},
        "foundups": {"channel_id": "UCSNTUXjAgpd4sgWYP0xoJgw", "inventory_complete": True, "last_unlisted_count": 20},
        "antifafm": {"channel_id": "UCVSmg5aOhP4tnQ9KFUg97qA", "inventory_complete": True, "last_unlisted_count": 10},
        "us_story_time": {"channel_id": "UCfo9NxwyjAQvaVn3cEjXT4g", "inventory_complete": True, "last_unlisted_count": 0},
    }

    chrome_channels = [
        {"key": "hornethunter", "id": "UC_lY08knSkEV5FCZj9Xf37A", "timezone": "Asia/Tokyo"},
        {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw", "timezone": "Asia/Tokyo"},
        {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA", "timezone": "Asia/Tokyo"},
    ]
    edge_channels = [
        {"key": "us_story_time", "id": "UCfo9NxwyjAQvaVn3cEjXT4g", "timezone": "America/New_York"},
        {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA", "timezone": "America/New_York"},
        {"key": "foundups", "id": "UCSNTUXjAgpd4sgWYP0xoJgw", "timezone": "America/New_York"},
    ]

    chrome_ranked = studio_ask_indexer._prioritize_indexing_channels(
        chrome_channels, index_root, base_budget=3, schedule_cache=schedule_cache, audit_cache={}
    )
    assert [r["channel_key"] for r in chrome_ranked] == ["undaodu", "move2japan", "hornethunter"]
    assert chrome_ranked[0]["adaptive_budget"] == 6  # UnDaoDu boosted from 3 -> 6!
    assert chrome_ranked[-1]["is_empty_tier"] == 1 and chrome_ranked[-1]["adaptive_budget"] == 1

    edge_ranked = studio_ask_indexer._prioritize_indexing_channels(
        edge_channels, index_root, base_budget=3, schedule_cache=schedule_cache, audit_cache={}
    )
    assert [r["channel_key"] for r in edge_ranked] == ["foundups", "antifafm", "us_story_time"]
    assert edge_ranked[0]["adaptive_budget"] == 6  # FoundUps boosted from 3 -> 6!
    assert edge_ranked[-1]["is_empty_tier"] == 1 and edge_ranked[-1]["adaptive_budget"] == 1


@pytest.mark.asyncio
async def test_run_video_indexing_cycle_skips_empty_cooldown_channel_without_failing(tmp_path, monkeypatch):
    index_root = tmp_path / "video_index"
    index_root.mkdir(parents=True)
    _write_stub(index_root / "foundups", "fu_stub_0001")

    now_ts = 500_000.0
    monkeypatch.setattr(studio_ask_indexer.time, "time", lambda: now_ts)
    audit_cache = {
        "us_story_time": {
            "channel_id": "UCfo9NxwyjAQvaVn3cEjXT4g",
            "last_indexed": 0,
            "consecutive_empty_passes": 2,
            "settled_empty": True,
            "last_checked_ts": now_ts - 600.0,  # 10m ago (< 60m streak-2 cooldown)
        }
    }
    studio_ask_indexer._save_index_audit_cache(index_root, audit_cache)

    monkeypatch.setattr(studio_ask_indexer, "INDEX_ROOT", index_root)
    monkeypatch.setenv("YT_VIDEO_INDEXING_ENABLED", "true")
    monkeypatch.setattr(studio_ask_indexer, "_stop_active", lambda: False)
    monkeypatch.setattr(studio_ask_indexer, "_consume_reindex_signal", lambda: False)

    from modules.infrastructure.shared_utilities import youtube_channel_registry as reg
    edge_list = [
        {"key": "us_story_time", "id": "UCfo9NxwyjAQvaVn3cEjXT4g", "content_types": ["short"], "timezone": "America/New_York"},
        {"key": "foundups", "id": "UCSNTUXjAgpd4sgWYP0xoJgw", "content_types": ["short"], "timezone": "America/New_York"},
    ]
    monkeypatch.setattr(reg, "group_channels_by_browser", lambda role=None: {"edge": edge_list})
    monkeypatch.setattr(
        studio_ask_indexer,
        "get_channel_by_id",
        lambda cid: next((c for c in edge_list if c["id"] == cid), {"content_types": ["short"]}),
    )

    visited = []

    async def _fake_index(self, channel_id, force_reindex=False, content_type="upload"):
        visited.append((channel_id, content_type, self.max_videos_per_cycle))
        return {
            "channel_id": channel_id,
            "content_type": content_type,
            "indexed": 2,
            "skipped": 0,
            "failed": 0,
            "videos": ["v1", "v2"],
        }

    monkeypatch.setattr(studio_ask_indexer.StudioAskIndexer, "index_channel_videos", _fake_index)

    res = await studio_ask_indexer.run_video_indexing_cycle(
        driver=SimpleNamespace(),
        browser="edge",
        max_videos_per_channel=3,
    )
    # Only FoundUps was visited in the browser; Us Story Time was skipped via empty_catalog_cooldown!
    assert [v[0] for v in visited] == ["UCSNTUXjAgpd4sgWYP0xoJgw"]
    assert res["total_indexed"] == 2
    assert res["channels"]["UCfo9NxwyjAQvaVn3cEjXT4g"]["passes"]["short"]["skipped_reason"] == "empty_catalog_cooldown"
