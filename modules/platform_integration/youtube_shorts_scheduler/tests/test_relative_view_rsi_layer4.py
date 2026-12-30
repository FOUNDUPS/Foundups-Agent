"""Layer 4 tests: Channel-relative view-distribution RSI (no hardcoded <100 lock-in),
top-performer winning hashtag mining, and dual short/upload Public enhancement & rescheduling."""

import asyncio
from datetime import datetime, timedelta, timezone
import json
from types import SimpleNamespace
from unittest.mock import Mock

from modules.platform_integration.youtube_shorts_scheduler.src import (
    low_view_recovery as recovery,
    schedule_inventory,
    schedule_tracker,
)


NOW = datetime.now(timezone.utc)
CHANNEL = "UC" + "r" * 22
ZONE = "America/New_York"


def _date_label(value):
    return f"{value:%b} {value.day}, {value.year}"


def test_relative_view_cohort_scales_dynamically_for_1000_vs_100000_channel():
    """012 invariant: when low is 1,000 and top is 100,000, 1,000-view videos MUST NOT be excluded by a <100 rule."""
    rows = [
        {"video_id": "low1000aaaa", "views_text": "1,000 views", "title": "Early clip"},
        {"video_id": "low1200bbbb", "views_text": "1.2K views", "title": "Second clip"},
        {"video_id": "mid5000cccc", "views_text": "5,000 views", "title": "Mid clip"},
        {"video_id": "top25000ddd", "views_text": "25K views", "title": "Breakout #LiveMusic"},
        {"video_id": "top100000ee", "views_text": "100K views", "title": "Viral Anthem #Accountability"},
    ]
    cohort = recovery.compute_relative_view_cohort(rows)
    cutoff = cohort["cutoff_views"]
    assert cutoff > 1200, f"Expected dynamic cutoff > 1200, got {cutoff}"
    assert recovery.low_views("1,000 views", cutoff=cutoff) == 1000
    assert recovery.low_views("1.2K views", cutoff=cutoff) == 1200
    assert recovery.low_views("100K views", cutoff=cutoff) is None
    assert "top100000ee" in cohort["top_video_ids"]


def test_top_performer_insights_extracts_and_persists_winning_hashtags(tmp_path):
    idx_dir = tmp_path / "video_index"
    ch_dir = idx_dir / "antifafm"
    ch_dir.mkdir(parents=True)
    (ch_dir / "top100000ee.json").write_text(
        json.dumps(
            {
                "video_id": "top100000ee",
                "channel": "antifafm",
                "metadata": {"topics": ["Political commentary", "Original song"]},
            }
        ),
        encoding="utf-8",
    )
    rows = [
        {"video_id": "low1000aaaa", "views_text": "1,000 views", "title": "Quiet highlight"},
        {"video_id": "mid4000bbbb", "views_text": "4,000 views", "title": "Mid highlight"},
        {"video_id": "top100000ee", "views_text": "100K views", "title": "Viral Song #SunkCost"},
    ]
    insights = recovery.extract_top_performer_insights("antifafm", rows, base_dir=idx_dir)
    assert "#SunkCost" in insights["winning_hashtags"]
    assert "#Politicalcommentary" in insights["winning_hashtags"]
    assert "Political commentary" in insights["winning_topics"]

    saved_path = recovery.persist_rsi_cohort_insights("antifafm", insights, base_dir=idx_dir)
    assert saved_path is not None and saved_path.exists()
    loaded_tags = recovery.extract_winning_channel_hashtags("antifafm", base_dir=idx_dir, max_tags=3)
    assert "#SunkCost" in loaded_tags
    assert "#Politicalcommentary" in loaded_tags


def test_zero_view_new_channel_keeps_zero_view_videos_eligible():
    rows = [
        {"video_id": "z1111111111", "views_text": "0 views"},
        {"video_id": "z2222222222", "views_text": "0"},
    ]
    cohort = recovery.compute_relative_view_cohort(rows)
    assert cohort["cutoff_views"] == 1
    assert recovery.low_views("0 views", cutoff=cohort["cutoff_views"]) == 0


def test_upload_content_type_public_rsi_enhances_and_reschedules_1000_view_video(tmp_path, monkeypatch):
    """Long-form ('upload') 1,000-view Public highlight on a 100K-top channel is enhanced & rescheduled."""
    monkeypatch.setenv("YT_PUBLIC_RESCHEDULE_APPLY", "1")
    monkeypatch.setattr(recovery, "require_public_gate", lambda: None)
    monkeypatch.setattr(recovery, "scheduling_policy", lambda *a: {})
    monkeypatch.setattr(
        recovery,
        "verify_schedule_target_access",
        lambda driver, channel, vid: {"verified": channel == CHANNEL and vid == "low1000upld"},
    )

    future_date = _date_label(NOW + timedelta(days=2))
    sched_rows = [
        schedule_inventory.parse_scheduled_row(
            {
                "video_id": "sched50kupl",
                "title": "Scheduled Highlight",
                "schedule_text": f"Scheduled {future_date} at 8:00 PM",
            }
        )
    ]
    inv = dict(
        channel_id=CHANNEL,
        videos=sched_rows,
        status="complete",
        issues=[],
        unparsed_rows=[],
        pages_read=1,
        rows_seen=1,
        rows_parsed=1,
        total_scheduled=1,
        channel_verified=True,
        filter_verified=True,
        start_verified=True,
        pagination_complete=True,
    )
    tracker = schedule_tracker.ScheduleTracker(CHANNEL, storage_dir=tmp_path, content_type="upload")
    assert tracker.sync_from_youtube(sched_rows, inventory=inv)
    tracker.bind_calendar_timezone(ZONE)

    driver = SimpleNamespace(
        current_window_handle="own",
        current_url=f"https://studio.youtube.com/channel/{CHANNEL}/videos/upload",
    )
    session = SimpleNamespace(
        window_handle="own",
        video_id="low1000upld",
        original={"title": "5-Min Highlight Stream", "description": ""},
        staged={"title": "5-Min Highlight Stream", "description": "Enhanced"},
        verified_schedule=None,
    )
    dom = Mock(driver=driver, _policy_cycle_attempts=0)
    dom.begin_policy_edit.return_value = session
    dom.read_edit_page_visibility.return_value = "public"

    def submit(date, time):
        dom._policy_before_schedule_submit(session)
        slot = tracker._slot_instant(date, time, ZONE)
        session.verified_schedule = dict(
            channel_id=CHANNEL,
            video_id="low1000upld",
            date=date,
            time=time,
            timezone=ZONE,
            visibility="scheduled",
            independent=True,
            schedule_et=slot.isoformat(),
        )
        return True

    dom.schedule_video.side_effect = submit
    enhance_calls = []

    async def fake_update_meta(*, video_id, original_title, date_str, time_str, rsi_enhance=False):
        enhance_calls.append((video_id, rsi_enhance))
        return True

    scheduler = SimpleNamespace(
        _unlisted_handle="own",
        content_type="upload",
        channel_key="antifafm",
        channel_id=CHANNEL,
        tracker=tracker,
        channel_tz=ZONE,
        time_slots=["08:00", "12:00", "20:00"],
        max_per_day=3,
        dry_run=False,
        dom=dom,
        driver=driver,
        _guard_stream_request=Mock(),
        _update_video_metadata=fake_update_meta,
    )

    result = asyncio.run(
        recovery.apply_public_rsi(scheduler, {"video_id": "low1000upld", "views": 1000, "visibility": "public"})
    )
    assert result["status"] == "verified"
    assert result["reason"] == "public_enhanced_and_rescheduled"
    assert result["video_id"] == "low1000upld"
    assert result["views"] == 1000
    assert enhance_calls == [("low1000upld", True)]
    assert dom.schedule_video.call_count == 1
