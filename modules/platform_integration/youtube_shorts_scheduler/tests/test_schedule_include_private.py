"""
Mock-only tests for SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1.

Proves the flag-gated PRIVATE pass on YouTubeShortsScheduler.run_scheduling_cycle:

  * flag OFF (default) -> ONLY the UNLISTED pass runs (navigate is called with
    "UNLISTED" and NEVER with "PRIVATE").  <-- the MUST-FAIL guard
  * flag ON  -> BOTH the UNLISTED and PRIVATE passes run (navigate called with
    each), and a [PRIVATE->PUBLIC] log fires per private video scheduled.
  * the edit-page visibility guard ACCEPTS "private" only when the private pass
    is active, and still REJECTS it on the unlisted pass.

NO live browser: driver/DOM are synthetic; preview uses an inert tracker and live
scope fixtures use the real tracker in a disposable canonical directory with a
synthetic qualified calendar. The scheduler is built with __new__ so __init__
(which connects config) is bypassed. Submission remains unknown, not verified.

NON-VACUITY: test_flag_off_never_navigates_private FAILS if the PRIVATE pass runs
while the flag is off (it asserts navigate is NEVER called with PRIVATE). Reverting
_resolve_visibility_targets to always include PRIVATE makes that test fail.
"""

import asyncio
import logging
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import (
    YouTubeShortsScheduler,
)


class _FakeTracker:
    """Minimal stand-in for ScheduleTracker.

    Hands out a unique slot per call (so the loop never thinks slots are
    exhausted) and records increments. Shared across passes, exactly like the
    real single self.tracker.
    """

    def __init__(self):
        self.increments = []
        self._scheduled_ids = set()
        self.reservations = {}
        self._n = 0

    def log_schedule_report(self):
        pass

    def is_video_scheduled(self, video_id):
        return video_id in self._scheduled_ids

    def get_next_available_slot(self, time_slots, max_per_day, channel_tz=None):
        self._n += 1
        # Distinct date per allocation so the per-day cap never short-circuits
        # the test (the cap itself is exercised by the dedicated tracker tests).
        return (f"Jan {self._n:02d}, 2026", "5:30 AM")

    def increment(self, date_str, video_id):
        self.increments.append((date_str, video_id))
        self._scheduled_ids.add(video_id)

    def remove_video(self, video_id):
        self._scheduled_ids.discard(video_id)


class _RecordingDOM:
    """Mock DOM that records navigate_to_shorts_with_fallback visibility args.

    get_unlisted_videos returns the UNLISTED roster ONCE then empties (so the
    continuous batch loop terminates). The scheduler's own private scrape reads
    self.driver.execute_script, which we stub to return the PRIVATE roster once.
    """

    def __init__(self, unlisted_rows, private_rows, edit_vis="unlisted"):
        self.navigate_calls = []  # list of visibility strings
        self._unlisted = list(unlisted_rows)
        self._unlisted_served = False
        self._edit_vis = edit_vis

    # --- navigation / filter ---
    def navigate_to_shorts_with_fallback(self, channel_id, visibility, use_ui_tars=True):
        self.navigate_calls.append(visibility)
        return True

    def read_visibility_filter_state(self):
        return {"detected": None, "chip_texts": []}

    def set_page_size(self, n):
        pass

    def click_back_to_shorts_list(self):
        pass

    # --- UNLISTED scrape (delegated to by the scheduler for the unlisted pass) ---
    def get_unlisted_videos(self):
        if self._unlisted_served:
            return []
        self._unlisted_served = True
        return list(self._unlisted)

    # --- edit page / scheduling ---
    def begin_policy_cycle(self):
        self._policy_cycle_attempts = 0

    def begin_policy_edit(self, channel_id, video_id, *, allow_metadata=True):
        assert channel_id == "UC" + "a" * 22
        self.session = SimpleNamespace(channel_id=channel_id, video_id=video_id,
                                       original={"title": "Authoritative detail title", "description": "Detail body"})
        return self.session

    def _policy_edit(self):
        return self.session

    def navigate_to_video(self, video_id):
        self.driver.current_url = f"https://studio.youtube.com/video/{video_id}/edit"

    def read_edit_page_visibility(self):
        return self._edit_vis

    def schedule_video(self, date_str, time_str):
        self._policy_before_schedule_submit(self.session)
        # Distinct production boundaries: reserve first, then enter submission.
        self._policy_on_schedule_submitting(self.session)
        return True

    def schedule_editor_clean_after_submit(self):
        return True

    def human_delay(self, base, variance):
        return 0.0


class _FakeDriver:
    """Stubs execute_script for the scheduler-side PRIVATE row scrape.

    Returns the private roster once (per PRIVATE navigation), then []. The
    scheduler calls execute_script(<private scrape JS>); we ignore the JS text
    and serve the roster based on the active filter recorded by the DOM mock.
    """

    def __init__(self, dom, private_rows):
        self._dom = dom
        self.current_window_handle = "scheduler"
        self._private = list(private_rows)
        self._private_served = False

    def execute_script(self, script, *args):
        from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import DETAIL_SNAPSHOT_SCRIPT, SCHEDULE_SNAPSHOT_SCRIPT
        if script in (DETAIL_SNAPSHOT_SCRIPT, SCHEDULE_SNAPSHOT_SCRIPT):
            return dict(channel_id="UC" + "a" * 22, url=self.current_url, title="Fixture", description="Body",
                        prompt_open=False, save_disabled=True, earnings_notice=None)
        if self._private_served:
            return []
        self._private_served = True
        return list(self._private)


def _make_scheduler(unlisted_rows, private_rows, dry_run=True, edit_vis="unlisted"):
    s = YouTubeShortsScheduler.__new__(YouTubeShortsScheduler)
    s.channel_key = "move2japan"
    s.channel_id = "UC" + "a" * 22
    s.channel_name = "TestChannel"
    s.channel_tz = "America/New_York"
    s.time_slots = ["5:30 AM"]
    s.max_per_day = 3
    s.dry_run = dry_run
    if dry_run:
        s.tracker = _FakeTracker()
    else:
        # Scope tests use real persistence/reservations in a patched disposable
        # canonical directory. Inventory parsing has separate owner fixtures.
        from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker
        s.tracker = ScheduleTracker(s.channel_id)
        async def fresh_empty_calendar():
            from modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory import collect_scheduled_inventory
            page = {'channel_id': s.channel_id,
                'url': f'https://studio.youtube.com/channel/{s.channel_id}/videos/short',
                'chip_texts': ['Has schedule'], 'search_text': '', 'loading': False,
                'empty': True, 'previous_page': False, 'next_page': False, 'rows': []}
            inventory_dom = SimpleNamespace(driver=SimpleNamespace(execute_script=lambda _: page))
            inventory = collect_scheduled_inventory(inventory_dom, s.channel_id)
            assert s.tracker.sync_from_youtube([], inventory=inventory)
            s.tracker.bind_calendar_timezone(s.channel_tz)
            return True
        s._sync_scheduled_videos = AsyncMock(side_effect=fresh_empty_calendar)
    dom = _RecordingDOM(unlisted_rows, private_rows, edit_vis=edit_vis)
    s.dom = dom
    s.driver = _FakeDriver(dom, private_rows)
    dom.driver = s.driver
    # ensure_healthy_connection() is called at cycle start; force it healthy.
    s.ensure_healthy_connection = lambda: True
    return s


def _run(s, **kwargs):
    return asyncio.run(s.run_scheduling_cycle(update_metadata=False, **kwargs))


@pytest.fixture(autouse=True)
def _clear_flag(monkeypatch, tmp_path):
    monkeypatch.setattr('modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker.TRACKER_DIR', tmp_path / 'calendar')
    monkeypatch.setenv('YT_AUTOMATION_STOP_FILE', str(tmp_path / 'STOP'))
    monkeypatch.setenv('YT_AUTOMATION_ENABLED', 'true')
    monkeypatch.delenv("YT_SCHEDULE_INCLUDE_PRIVATE", raising=False)
    # Keep optional side-channels off for deterministic mock runs.
    monkeypatch.delenv("YT_SCHEDULER_DO_SYNC", raising=False)
    monkeypatch.delenv("YT_SCHEDULER_POST_AUDIT", raising=False)
    yield


# ---------------------------------------------------------------------------
# Flag resolution (unit)
# ---------------------------------------------------------------------------

def test_resolve_targets_default_unlisted_only():
    s = YouTubeShortsScheduler.__new__(YouTubeShortsScheduler)
    assert s._resolve_visibility_targets() == ["UNLISTED"]


def test_resolve_targets_flag_on(monkeypatch):
    monkeypatch.setenv("YT_SCHEDULE_INCLUDE_PRIVATE", "1")
    s = YouTubeShortsScheduler.__new__(YouTubeShortsScheduler)
    assert s._resolve_visibility_targets() == ["UNLISTED", "PRIVATE"]


def test_resolve_targets_flag_non_one_is_off(monkeypatch):
    # Spec is strict equality to "1"; anything else stays UNLISTED-only.
    monkeypatch.setenv("YT_SCHEDULE_INCLUDE_PRIVATE", "true")
    s = YouTubeShortsScheduler.__new__(YouTubeShortsScheduler)
    assert s._resolve_visibility_targets() == ["UNLISTED"]


# ---------------------------------------------------------------------------
# Flag OFF -> UNLISTED-only (MUST-FAIL guard)
# ---------------------------------------------------------------------------

def test_flag_off_runs_only_unlisted_pass():
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[{"video_id": "p0000000001", "title": "P one"}],
    )
    results = _run(s)
    assert results["visibility_targets"] == ["UNLISTED"]
    # navigate called with UNLISTED, NEVER with PRIVATE
    assert "UNLISTED" in s.dom.navigate_calls
    assert "PRIVATE" not in s.dom.navigate_calls


def test_flag_off_never_navigates_private():
    """MUST-FAIL guard: if the private pass ever runs while the flag is off,
    navigate would be called with 'PRIVATE' and this assertion fails."""
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[{"video_id": "p0000000001", "title": "P one"}],
    )
    _run(s)
    assert s.dom.navigate_calls.count("PRIVATE") == 0


def test_flag_off_no_private_scheduled():
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[{"video_id": "p0000000001", "title": "P one"}],
    )
    results = _run(s)
    scheduled_ids = {v["video_id"] for v in results["scheduled"]}
    assert scheduled_ids == {"u0000000001"}
    assert "p0000000001" not in scheduled_ids


# ---------------------------------------------------------------------------
# Flag ON -> UNLISTED + PRIVATE passes
# ---------------------------------------------------------------------------

def test_flag_on_runs_both_passes(monkeypatch):
    monkeypatch.setenv("YT_SCHEDULE_INCLUDE_PRIVATE", "1")
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[{"video_id": "p0000000001", "title": "P one"}],
    )
    results = _run(s)
    assert results["visibility_targets"] == ["UNLISTED", "PRIVATE"]
    assert "UNLISTED" in s.dom.navigate_calls
    assert "PRIVATE" in s.dom.navigate_calls
    scheduled_ids = {v["video_id"] for v in results["scheduled"]}
    assert {"u0000000001", "p0000000001"} <= scheduled_ids


def test_flag_on_private_to_public_log_fires(monkeypatch, caplog):
    monkeypatch.setenv("YT_SCHEDULE_INCLUDE_PRIVATE", "1")
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[{"video_id": "p0000000001", "title": "P one"}],
    )
    with caplog.at_level(logging.WARNING):
        _run(s)
    breadcrumbs = [
        r.getMessage() for r in caplog.records
        if r.getMessage().startswith("[PRIVATE->PUBLIC]")
    ]
    assert len(breadcrumbs) == 1, breadcrumbs
    assert "p0000000001" in breadcrumbs[0]
    # No breadcrumb for the unlisted video.
    assert all("u0000000001" not in b for b in breadcrumbs)


def test_flag_on_log_fires_once_per_private_video(monkeypatch, caplog):
    monkeypatch.setenv("YT_SCHEDULE_INCLUDE_PRIVATE", "1")
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[
            {"video_id": "p0000000001", "title": "P one"},
            {"video_id": "p0000000002", "title": "P two"},
        ],
    )
    with caplog.at_level(logging.WARNING):
        _run(s)
    breadcrumbs = [
        r.getMessage() for r in caplog.records
        if r.getMessage().startswith("[PRIVATE->PUBLIC]")
    ]
    assert len(breadcrumbs) == 2
    assert {"p0000000001", "p0000000002"} == {b.split()[1] for b in breadcrumbs}


# ---------------------------------------------------------------------------
# Edit-page visibility guard
# ---------------------------------------------------------------------------

def test_edit_guard_accepts_private_on_private_pass(monkeypatch):
    """Non-dry-run: a private edit-page video is scheduled (not skipped) when the
    private pass is active."""
    monkeypatch.setenv("YT_SCHEDULE_INCLUDE_PRIVATE", "1")
    s = _make_scheduler(
        unlisted_rows=[],  # skip straight to the private pass
        private_rows=[{"video_id": "p0000000001", "title": "P one"}],
        dry_run=False,
        edit_vis="private",
    )
    results = _run(s)
    assert results['submitted_ids'] == ['p0000000001']
    assert results['scheduled'] == [] and results['status'] == 'unknown'
    assert results['saved_state_verified'] is False
    s._sync_scheduled_videos.assert_awaited_once()
    # Not rejected as wrong visibility.
    assert not any(
        sk.get("video_id") == "p0000000001" and "Wrong visibility" in sk.get("reason", "")
        for sk in results["skipped"]
    )


def test_edit_guard_rejects_private_on_unlisted_pass():
    """Non-dry-run, flag OFF: a video that reads 'private' on the edit page during
    the UNLISTED pass is still rejected as wrong visibility (guard NOT relaxed)."""
    s = _make_scheduler(
        unlisted_rows=[{"video_id": "u0000000001", "title": "U one"}],
        private_rows=[],
        dry_run=False,
        edit_vis="private",  # edit page disagrees with the unlisted list filter
    )
    results = _run(s)
    scheduled_ids = {v["video_id"] for v in results["scheduled"]}
    assert "u0000000001" not in scheduled_ids
    assert any(
        sk.get("video_id") == "u0000000001" and "Wrong visibility" in sk.get("reason", "")
        for sk in results["skipped"]
    )


def test_notice_does_not_spend_a_slot_or_block_next_video(monkeypatch):
    from modules.platform_integration.youtube_shorts_scheduler.src import video_policy
    scheduler = _make_scheduler([dict(video_id=c * 11, title="Fixture") for c in "uv"], [], dry_run=False)
    monkeypatch.setattr("asyncio.sleep", AsyncMock())
    native = scheduler.driver.execute_script
    def snapshot(script, *args):
        result = native(script, *args)
        if script == video_policy.SCHEDULE_SNAPSHOT_SCRIPT and "u" * 11 in result["url"]:
            result["earnings_notice"] = "no_ad_earnings"
        return result
    scheduler.driver.execute_script = snapshot
    result = _run(scheduler, max_videos=1)
    assert result["submitted_ids"] == result["reserved_ids"] == ["v" * 11]
    assert {"video_id": "u" * 11, "reason": "no_ad_earnings", "visual": "native"} in result["skipped"]
    assert "u" * 11 not in scheduler.tracker.reservations
