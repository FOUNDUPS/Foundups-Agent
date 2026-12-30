"""Explicit per-channel cadence uses a complete calendar, including outstanding claims."""
from datetime import datetime

import pytest

from modules.infrastructure.shared_utilities import youtube_channel_registry as registry
from modules.platform_integration.youtube_shorts_scheduler.src import channel_config
from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import get_peak_slots_et
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker, channel_daily_cap
from modules.platform_integration.youtube_shorts_scheduler.tests.test_calendar_reservations import (
    CHANNEL, DATE, FIRST, SECOND, THIRD, ZONE, _qualify, _row,
)

GRID = ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00"]


@pytest.fixture
def cadence(monkeypatch):
    row = registry._normalize_channel(dict(id=CHANNEL, key="sample", timezone="Asia/Tokyo",
                                          shorts={"interval_hours": 4, "max_per_day": 6}))
    monkeypatch.setattr(registry, "get_channels", lambda role=None: [row])
    monkeypatch.setattr(channel_config, "get_channels", lambda role=None: [row])
    monkeypatch.setenv("SHORTS_PEAK_SLOTS_ET", "09:00,16:00")
    return row


def test_interval_overrides_legacy_windows_only_for_enrolled_channel(cadence):
    assert cadence["shorts"]["interval_hours"] == 4
    assert get_peak_slots_et(CHANNEL) == get_peak_slots_et("sample") == GRID
    assert channel_daily_cap(CHANNEL, 8) == 6 and channel_daily_cap(CHANNEL, 2) == 2
    assert get_peak_slots_et("other") == ["09:00", "16:00"]
    assert channel_daily_cap("other", 8) == 3
    from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import MOVE2JAPAN_CHANNEL_ID
    cadence.update(id=MOVE2JAPAN_CHANNEL_ID, key="move2japan")
    config = channel_config._build_channel_config()["move2japan"]
    assert config["time_slots"] == GRID and config["max_per_day"] == 6
    assert get_peak_slots_et(MOVE2JAPAN_CHANNEL_ID) == GRID
    assert channel_daily_cap(MOVE2JAPAN_CHANNEL_ID, 8) == 6


@pytest.mark.parametrize("bad", [True, 0, 1, 5, "4", None])
def test_invalid_explicit_interval_is_not_silently_ignored(cadence, bad):
    cadence["shorts"]["interval_hours"] = bad
    with pytest.raises(ValueError, match="interval_hours"):
        get_peak_slots_et(CHANNEL)


def test_fill_nearest_slots_and_resume_without_moving_bookings(cadence, tmp_path):
    zone = "Asia/Tokyo"
    when = datetime(2099, 1, 5)
    tracker = _qualify(ScheduleTracker(CHANNEL, tmp_path), [_row(FIRST, DATE, "10:00 PM")], zone)
    def next_slot(tracker):
        return tracker.get_next_available_slot(["08:00"], 8, when, datetime(2099, 1, 7), zone)
    assert next_slot(tracker) == (DATE, "2:00 PM")
    tracker.reserve_slot(SECOND, *next_slot(tracker), zone)
    again = ScheduleTracker(CHANNEL, tmp_path)
    assert again.resume_calendar(zone)
    assert next_slot(again) == (DATE, "6:00 PM")
    again.reserve_slot(THIRD, *next_slot(again), zone)
    assert next_slot(again) == ("Jan 6, 2099", "2:00 AM")
    assert again.occupied_slots == tracker.occupied_slots


def test_recheck_manual_booking_and_stale_claim_inside_lock(cadence, tmp_path):
    start = datetime(2099, 1, 5)
    rows = [_row(FIRST, DATE, "1:45 AM")]
    tracker = _qualify(ScheduleTracker(CHANNEL, tmp_path), rows)
    stale = _qualify(ScheduleTracker(CHANNEL, tmp_path), rows)
    assert tracker.get_next_available_slot(GRID, 6, start, start, ZONE) == (DATE, "8:00 AM")
    with pytest.raises(ValueError, match="calendar_slot_occupied"):
        tracker.reserve_slot(SECOND, DATE, "4:00 AM", ZONE)
    with pytest.raises(ValueError, match="cadence"):
        tracker.reserve_slot(SECOND, DATE, "9:00 AM", ZONE)
    tracker.reserve_slot(SECOND, DATE, "8:00 AM", ZONE)
    cadence["shorts"]["max_per_day"] = 2
    with pytest.raises(ValueError, match="cap_exceeded"):
        stale.reserve_slot(THIRD, DATE, "4:00 PM", ZONE)


def test_six_slots_then_full_including_pending(cadence, tmp_path):
    start = datetime(2099, 1, 5)
    tracker = _qualify(ScheduleTracker(CHANNEL, tmp_path))
    for i, clock in enumerate(("12:00 AM", "4:00 AM", "8:00 AM", "12:00 PM", "4:00 PM", "8:00 PM")):
        slot = tracker.get_next_available_slot(GRID, 8, start, start, ZONE)
        assert slot == (DATE, clock)
        tracker.reserve_slot(str(i) * 11, *slot, ZONE)
    assert tracker.get_next_available_slot(GRID, 8, start, start, ZONE) is None
    assert not tracker.occupied_slots


def test_spring_dst_skips_three_elapsed_hours_and_requires_exact_calendar(cadence, tmp_path):
    day = datetime(2030, 3, 10)
    tracker = ScheduleTracker(CHANNEL, tmp_path)
    with pytest.raises(ValueError, match="calendar"):
        tracker.get_next_available_slot(GRID, 6, day, day, ZONE)
    _qualify(tracker, [_row(FIRST, "Mar 10, 2030", "12:00 AM")])
    assert tracker.get_next_available_slot(GRID, 6, day, day, ZONE) == ("Mar 10, 2030", "8:00 AM")


@pytest.fixture
def varied(cadence):
    config = {"first_date": "2099-01-05", "timezone": "Asia/Tokyo",
              "earliest": "20:00", "latest": "22:00"}
    cadence["shorts"]["start_window"] = config
    assert registry._normalize_channel(cadence)["shorts"]["start_window"] == config
    return config


def test_window_varies_per_channel_and_date_with_stable_overnight_bounds(varied, cadence):
    from datetime import date, timedelta
    from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import channel_interval
    plan = channel_interval(CHANNEL)
    day = date(2099, 1, 5)
    assert not plan.slots_on(day - timedelta(days=1))
    cycles = [list(plan._cycle(day + timedelta(days=n))) for n in range(90)]
    assert all(len(row) == 6 and (20, 0) <= (row[0].hour, row[0].minute) <= (22, 0) for row in cycles)
    times = [slot for row in cycles for slot in row]
    gaps = {(b - a).total_seconds() // 60 for a, b in zip(times, times[1:])}
    assert len(gaps) > 3 and min(gaps) >= 180 and max(gaps) <= 300
    assert len({row[0].time() for row in cycles}) > 3 and all(t.minute % 15 == 0 for t in times)
    assert plan.slots_on(day) == channel_interval("sample").slots_on(day)
    cadence["id"] = "UC" + "b" * 22
    assert plan.slots_on(day) != channel_interval("sample").slots_on(day)


@pytest.mark.parametrize("day,bounds", [((2099, 1, 5), ("06:00", "08:00")),
                                        ((2099, 7, 5), ("07:00", "09:00"))])
def test_window_projects_to_eastern_and_resumes_same_bookings(varied, tmp_path, day, bounds):
    from datetime import timedelta
    from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import channel_interval
    start = datetime(*day)
    varied["first_date"] = start.date().isoformat()
    plan = channel_interval(CHANNEL)
    clocks = plan.slots_on(start)
    assert bounds[0] <= clocks[0] <= bounds[1]
    zone = "Asia/Tokyo"
    tracker = _qualify(ScheduleTracker(CHANNEL, tmp_path), [_row(FIRST, "Jan 2, 2099", "2:00 AM")], zone)
    def allocate(owner):
        return owner.get_next_available_slot(GRID, 8, start, start + timedelta(days=1), zone)
    first = allocate(tracker)
    assert 20 * 60 <= (datetime.strptime(first[1], "%I:%M %p").hour * 60 +
                       datetime.strptime(first[1], "%I:%M %p").minute) <= 22 * 60
    with pytest.raises(ValueError, match="cadence"):
        tracker.reserve_slot(SECOND, first[0], "2:00 PM", zone)
    tracker.reserve_slot(SECOND, *first, zone)
    again = ScheduleTracker(CHANNEL, tmp_path)
    assert again.resume_calendar(zone) and allocate(again) == allocate(tracker) != first
    assert again.occupied_slots == tracker.occupied_slots
    next_slot = allocate(again)
    varied["first_date"] = (start + timedelta(days=2)).date().isoformat()
    with pytest.raises(ValueError, match="cadence"):
        again.reserve_slot(THIRD, *next_slot, zone)


@pytest.mark.parametrize("bad", [None, {}, {"earliest": "20:01"}, {"latest": "20:00"},
                                 {"timezone": "Unknown"}, {"first_date": "invalid"}])
def test_window_rejects_bad_overrides(varied, cadence, bad):
    if bad:
        varied.update(bad)
    else:
        cadence["shorts"]["start_window"] = bad
    with pytest.raises(ValueError, match="start_window"):
        get_peak_slots_et(CHANNEL)


def test_enrollment_without_copy_profile_preserves_authorship(cadence):
    from modules.platform_integration.youtube_shorts_scheduler.src.content_generator import (
        get_channel_description, get_channel_title, get_standard_description,
    )
    cadence["shorts"].update(description_template="preserve", made_for_kids=False)
    config = channel_config._build_channel_config()["sample"]
    assert config["made_for_kids"] is False and config["id"] == CHANNEL
    assert get_channel_title("sample", "Original") == "Original"
    assert not get_channel_description("sample")
    assert not get_standard_description(config["description_template"])


def test_future_buffer_is_calendar_scoped_and_ignores_unresolved(tmp_path, cadence):
    from datetime import timedelta
    tracker = ScheduleTracker(CHANNEL, tmp_path)
    assert tracker.confirmed_future_count(ZONE) is None
    tracker.occupied_slots = [dict(video_id=v, date=DATE, time=s, timezone=ZONE)
                              for v, s in [(FIRST, "1:00 AM"), (SECOND, "6:00 AM"), (THIRD, "9:00 AM")]]
    tracker.schedule = {DATE: 3}
    tracker.video_ids = {DATE: [FIRST, SECOND, THIRD]}
    now = tracker._slot_instant(DATE, "1:00 AM", ZONE)
    assert tracker.confirmed_future_count(ZONE, now=now) == 2
    tracker.reservations[SECOND] = dict(tracker.occupied_slots[1], outcome="unknown")
    assert tracker.confirmed_future_count(ZONE, now=now) == 2
    assert tracker.confirmed_future_count(ZONE, now=now, unresolved=[SECOND]) == 1
    tracker.reservations[SECOND]["time"] = "6:30 AM"
    assert tracker.confirmed_future_count(ZONE, now=now) == 1
    assert tracker.reservations[SECOND]["time"] == "6:30 AM"
    assert tracker.confirmed_future_count(ZONE, now=now + timedelta(days=1)) == 0
    assert not tracker.calendar_ready
    tracker.schedule[DATE] = 4
    assert tracker.confirmed_future_count(ZONE, now=now) is None


def test_refill_uses_verified_count_and_keeps_unknown_channels(monkeypatch):
    from modules.platform_integration.youtube_shorts_scheduler.scripts import launch
    from modules.communication.livechat.src import operator_command_queue as queue
    records = {"near": 18, "full": 21, "low": 8, "empty": None, "also_low": 8}
    monkeypatch.setattr(launch, "get_channel_by_key", lambda k: dict(id=k, timezone=ZONE))
    reads = []
    def busy_once(native):
        reads.append(native)
        if len(reads) == 1:
            raise TimeoutError("manifest_owner_busy")
        return []
    monkeypatch.setattr(queue, "get_unresolved_scheduling_claims", busy_once)
    monkeypatch.setattr(ScheduleTracker, "__init__", lambda self, key: setattr(self, "key", key))
    monkeypatch.setattr(ScheduleTracker, "confirmed_future_count", lambda self, tz, **kw: records[self.key])
    order, counts = launch._refill_rotation(list(records), 20)
    assert order == ["empty", "low", "also_low", "near", "full"] and counts == records
    assert len(reads) == 1 + len(records)
    assert launch._refill_rotation(list(records), 0) == (list(records), {})
