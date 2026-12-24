"""Layer 1 regressions: dual short/upload 20-pipe floor, upload ScheduleTracker isolation, and heartbeat loop truth."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

from modules.communication.livechat.src.youtube_dae_heartbeat import YouTubeDAEHeartbeat
from modules.platform_integration.youtube_shorts_scheduler.scripts import launch as launch_mod
from modules.platform_integration.youtube_shorts_scheduler.src import scheduler as sched_mod
from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import ContentPageScheduler
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory import collect_unlisted_inventory
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker


def test_upload_tracker_uses_isolated_file_and_unlocks_videos_tab(monkeypatch, tmp_path):
    """ScheduleTracker(content_type='upload') persists separately and delegates /videos/upload to upload scheduler."""
    cid = "UCVSmg5aOhP4tnQ9KFUg97qA"
    shorts_tracker = ScheduleTracker(cid, storage_dir=tmp_path, persist=False)
    upload_tracker = ScheduleTracker(cid, storage_dir=tmp_path, persist=False, content_type="upload")
    assert shorts_tracker.tracker_file.name == f"schedule_{cid}.json"
    assert upload_tracker.tracker_file.name == f"schedule_upload_{cid}.json"

    driver = MagicMock()
    driver.current_url = f"https://studio.youtube.com/channel/{cid}/videos/upload"
    cps = ContentPageScheduler(driver, dom=MagicMock())
    cps.get_video_rows_with_data = lambda: [{"video_id": "v1111111111", "visibility": "Unlisted"}]

    # Shorts tracker must still fail closed on /videos/upload
    held = asyncio.run(cps.schedule_all_visible(tracker=shorts_tracker, time_slots=["08:00"], max_videos=4))
    assert held["reason"] == "calendar_detail_handoff_unavailable"

    # Upload tracker delegates to YouTubeShortsScheduler(..., content_type="upload")
    captured = {}

    class _FakeUploadOwner:
        def __init__(self, key, *, content_type="short"):
            captured["key"] = key
            captured["content_type"] = content_type
            self.max_per_day = 6

        async def run_scheduling_cycle(self, video_ids=None, max_videos=0):
            captured["video_ids"] = video_ids
            captured["max_videos"] = max_videos
            return {
                "channel_id": cid,
                "status": "verified",
                "saved_state_verified": True,
                "total_scheduled": 1,
                "total_errors": 0,
                "scheduled": [{"video_id": "v1111111111", "independent": True}],
                "reserved_ids": ["v1111111111"],
                "submitted_ids": ["v1111111111"],
            }

    monkeypatch.setattr(sched_mod, "YouTubeShortsScheduler", _FakeUploadOwner)
    ok = asyncio.run(cps.schedule_all_visible(tracker=upload_tracker, time_slots=["08:00"], max_per_day=4, max_videos=4))
    assert captured == {
        "key": "antifafm",
        "content_type": "upload",
        "video_ids": ["v1111111111"],
        "max_videos": 4,
    }
    assert ok["total_scheduled"] == 1


def test_collect_unlisted_inventory_accepts_upload_route():
    cid = "UCVSmg5aOhP4tnQ9KFUg97qA"
    driver = MagicMock()
    driver.current_window_handle = "h1"
    driver.execute_script.return_value = {
        "list_present": True,
        "filter_present": True,
        "channel_id": cid,
        "native_channel_count": 1,
        "url": f"https://studio.youtube.com/channel/{cid}/videos/upload",
        "chip_texts": ["Visibility: Unlisted"],
        "search_text": "",
        "loading": False,
        "empty": False,
        "previous_page": False,
        "next_page": False,
        "rows": [
            {
                "video_id": "h1ghl1ght01",
                "title": "August 7, 2026",
                "schedule_text": "Unlisted",
                "date_text": "Aug 7, 2026",
                "date_label": "Uploaded Aug 7, 2026",
            }
        ],
    }
    dom = SimpleNamespace(driver=driver)
    inv = collect_unlisted_inventory(dom, cid, content_type="upload")
    assert inv["complete"] is True
    assert inv["selection_basis"] == "all_unlisted_uploads"
    assert inv["video_ids"] == ["h1ghl1ght01"]


def test_refill_rotation_ranks_combined_shorts_and_uploads_toward_20_floor(monkeypatch, tmp_path):
    """_refill_rotation combines confirmed Shorts + Upload future counts when YT_VIDEO_PROCESSING_ENABLED=true."""
    monkeypatch.setenv("YT_VIDEO_PROCESSING_ENABLED", "true")
    monkeypatch.setattr(
        "modules.communication.livechat.src.operator_command_queue.get_unresolved_scheduling_claims",
        lambda _cid: [],
    )

    counts = {
        ("UCSNTUXjAgpd4sgWYP0xoJgw", "short"): 18,
        ("UCSNTUXjAgpd4sgWYP0xoJgw", "upload"): 5,
        ("UCVSmg5aOhP4tnQ9KFUg97qA", "short"): 2,
        ("UCVSmg5aOhP4tnQ9KFUg97qA", "upload"): 4,
    }

    class _FakeTracker:
        def __init__(self, cid, content_type="short"):
            self.cid = cid
            self.ct = content_type
            self.tracker_file = tmp_path / f"{content_type}_{cid}.json"
            self.tracker_file.write_text("{}", encoding="utf-8")

        def confirmed_future_count(self, _tz, *, unresolved=()):
            return counts[(self.cid, self.ct)]

    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker.ScheduleTracker",
        _FakeTracker,
    )
    ordered, observed = launch_mod._refill_rotation(["foundups", "antifafm"], 20)
    assert observed == {"foundups": 23, "antifafm": 6}
    assert ordered == ["antifafm", "foundups"]


def test_heartbeat_warns_when_browser_loop_held_or_awaiting_handoff(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dae = SimpleNamespace(
        _browser_loop_states={
            "chrome": {"state": "running"},
            "edge": {"state": "operator_handoff_required", "reason": "scheduler_handoff_required"},
        }
    )
    hb = YouTubeDAEHeartbeat(dae_instance=dae, enable_ai_overseer=False)
    hb.start_time = hb.start_time.replace(year=hb.start_time.year - 1)
    asyncio.run(hb._pulse())
    payload = json.loads((tmp_path / "logs/youtube_dae_heartbeat.jsonl").read_text(encoding="utf-8").strip())
    assert payload["status"] == "warning"
    assert payload["browser_loops"]["edge"]["state"] == "operator_handoff_required"
