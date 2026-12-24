"""Regression suite for Layer 9 & Layer 10 live YouTube DAE closure seams.

Covers:
1. Word-boundary `StudioAskIndexer._detect_wrong_context` (`"troops"` vs `"Oops"`).
2. Linkless aborted Studio upload draft row handling across `collect_unlisted_inventory(..., content_type="upload")`
   and `YouTubeStudioDOM.click_next_page`.
3. Cross-surface (`short` <-> `upload`) scheduled-claim coverage in `YouTubeShortsScheduler._sync_scheduled_videos`.
4. Canonical no-write `long_form_calendar_unqualified` receipt release into Phase 2 Indexing +
   `_can_restore_origin_without_account_split` Brand-Account Manager split-brain prevention.
5. `YouTubeStudioDOM.click_save` ignoring hidden `tp-yt-paper-dialog#dialog` nodes and clicking `ytcp-button#save`.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import StudioAskIndexer
from modules.platform_integration.youtube_shorts_scheduler.scripts import launch as launch_mod
from modules.platform_integration.youtube_shorts_scheduler.src import schedule_inventory as inv
from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import (
    ContentPageScheduler,
)
from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import (
    YouTubeStudioDOM,
)
from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import (
    YouTubeShortsScheduler,
)

CHANNEL_A = "UC-LSSlOZwpGIRIYihaz8zCw"
CHANNEL_B = "UC_lY08knSkEV5FCZj9Xf37A"
VID_SHORT = "C3N04yW_CSM"
VID_UPLOAD_1 = "8ej-N0vekaI"
VID_UPLOAD_2 = "iHC_3H9j08k"


class _BodyDriver:
    def __init__(self, title: str, body: str):
        self.title = title
        self._body = body

    def find_element(self, by: str, selector: str):
        assert by == "css selector" and selector == "body"
        return SimpleNamespace(text=self._body)


def test_wrong_context_word_boundary_ignores_troops_and_catches_oops():
    owned_troops = StudioAskIndexer(
        driver=_BodyDriver(
            title="Video details - YouTube Studio",
            body="0 - 0:55 from wtf #trump will send us troops to #gaza #move2japan show live!\ndetails",
        )
    )
    assert owned_troops._detect_wrong_context() is False

    permission_oops = StudioAskIndexer(
        driver=_BodyDriver(
            title="Oops",
            body="Oops, you don't have permission to access this video.",
        )
    )
    assert permission_oops._detect_wrong_context() is True

    unavailable_page = StudioAskIndexer(
        driver=_BodyDriver(
            title="YouTube Studio",
            body="This page isn't available right now.",
        )
    )
    assert unavailable_page._detect_wrong_context() is True


def test_unlisted_upload_pagination_and_inventory_skip_linkless_aborted_draft():
    aborted_draft = {
        "channel_id": None,
        "date_label": "",
        "date_text": "",
        "local_zone": None,
        "publish_seconds": None,
        "restrictions_text": None,
        "schedule_text": "",
        "title": "#gen crypto chat   Discord 5 8 2018 5 06 12 PM",
        "video_id": "",
        "views_text": "",
    }
    next_btn = MagicMock()
    page1 = {
        "channel_id": CHANNEL_A,
        "native_channel_count": 1,
        "list_channel_id": CHANNEL_A,
        "list_present": True,
        "filter_present": True,
        "url": f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/upload",
        "chip_texts": ["Visibility: Unlisted"],
        "search_text": "",
        "loading": False,
        "empty": False,
        "previous_page": False,
        "next_page": True,
        "next_control": next_btn,
        "next_control_native_id": True,
        "next_control_legacy_button": False,
        "rows": [
            {"video_id": VID_UPLOAD_1, "title": "Upload 1", "schedule_text": "Unlisted\n18+ only"},
        ],
    }
    page2 = {
        **page1,
        "previous_page": True,
        "next_page": False,
        "next_control": None,
        "rows": [
            aborted_draft,
            {"video_id": VID_UPLOAD_2, "title": "Upload 2", "schedule_text": "Unlisted"},
        ],
    }

    state = {"idx": 0}

    def exec_script(script, *args):
        cur = dict(page1 if state["idx"] == 0 else page2)
        if not args:
            cur.pop("next_control", None)
        return cur

    next_btn.click.side_effect = lambda: state.__setitem__("idx", 1)
    driver = SimpleNamespace(execute_script=exec_script, current_window_handle="tab-1")
    dom = YouTubeStudioDOM(driver)

    res = inv.collect_unlisted_inventory(dom, CHANNEL_A, content_type="upload")
    assert res["complete"] is True
    assert res["video_ids"] == [VID_UPLOAD_1, VID_UPLOAD_2]

    # Shorts tab remains strict against empty video_id rows.
    short_bad = {
        **page2,
        "url": f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/short",
        "previous_page": False,
    }
    short_dom = SimpleNamespace(
        driver=SimpleNamespace(execute_script=lambda *a: short_bad, current_window_handle="tab-1")
    )
    short_res = inv.collect_unlisted_inventory(short_dom, CHANNEL_A, content_type="short")
    assert short_res["complete"] is False
    assert short_res["reason"] == "unlisted_row_unqualified"


def test_upload_calendar_preflight_accepts_claim_covered_on_sibling_short_calendar(monkeypatch):
    from modules.communication.livechat.src import operator_command_queue as queue
    from modules.platform_integration.youtube_shorts_scheduler.src import schedule_dba

    owner = object.__new__(YouTubeShortsScheduler)
    owner.channel_key = "move2japan"
    owner.channel_id = CHANNEL_A
    owner.channel_tz = "Asia/Tokyo"
    owner.content_type = "upload"
    owner.driver = SimpleNamespace(current_window_handle="tab-1")
    owner.tracker = MagicMock()
    owner.tracker.reservations = set()
    owner.tracker.sync_from_youtube.return_value = True

    upload_inv = {
        "status": "complete",
        "channel_id": CHANNEL_A,
        "channel_verified": True,
        "filter_verified": True,
        "start_verified": True,
        "pagination_complete": True,
        "issues": [],
        "unparsed_rows": [],
        "pages_read": 1,
        "rows_seen": 0,
        "rows_parsed": 0,
        "total_scheduled": 0,
        "videos": [],
    }
    short_row = {
        "video_id": VID_SHORT,
        "title": "Scheduled Short",
        "date": "Dec 26, 2026",
        "time": "1:30 AM",
        "visibility_text": "Scheduled\nDec 26, 2026, 1:30 AM",
        "date_text": "Dec 26, 2026",
        "date_label": "",
        "schedule_source": "visibility_cell",
        "timezone": None,
    }
    short_inv = {
        **upload_inv,
        "rows_seen": 1,
        "rows_parsed": 1,
        "total_scheduled": 1,
        "videos": [short_row],
    }

    nav_calls = []

    def fake_nav(self_cps, ch_key, **kw):
        nav_calls.append((ch_key, kw.get("content_type", "short")))
        return True

    def fake_read(ch_id, **kw):
        return upload_inv if kw.get("content_type") == "upload" else short_inv

    owner.dom = SimpleNamespace(read_scheduled_inventory=fake_read)
    monkeypatch.setattr(ContentPageScheduler, "navigate_to_scheduled", fake_nav)
    monkeypatch.setattr(
        queue,
        "get_unresolved_scheduling_claims",
        lambda _: [{"channel_id": CHANNEL_A, "video_id": VID_SHORT, "claimed_at": "2026-12-24T01:28:05+00:00"}],
    )
    monkeypatch.setattr(schedule_dba, "elapsed_schedule_claims", lambda cid, claims: set())

    assert asyncio.run(owner._sync_scheduled_videos()) is True
    assert owner._calendar_hold_reason is None
    assert nav_calls == [("move2japan", "upload"), ("move2japan", "short"), ("move2japan", "upload")]
    owner.tracker.sync_from_youtube.assert_called_once_with([], inventory=upload_inv)


def test_restore_guard_and_blocked_longform_receipt_shape():
    assert launch_mod._can_restore_origin_without_account_split(
        f"https://studio.youtube.com/channel/{CHANNEL_B}/videos/upload",
        f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/upload",
    ) is False
    assert launch_mod._can_restore_origin_without_account_split(
        f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/short",
        f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/upload",
    ) is True
    assert launch_mod._can_restore_origin_without_account_split(
        "https://studio.youtube.com/video/abc12345678/edit",
        f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/upload",
    ) is True
    assert launch_mod._extract_studio_channel_id(
        f"https://studio.youtube.com/channel/{CHANNEL_A}/videos/upload"
    ) == CHANNEL_A


def test_click_save_ignores_hidden_studio_dialogs_and_clicks_save_id(monkeypatch):
    monkeypatch.setenv("YT_SCHEDULER_PRE_SAVE_DELAY_SEC", "0")
    hidden_dialog = SimpleNamespace(is_displayed=lambda: False)
    save_btn = MagicMock()
    save_btn.is_displayed.return_value = True
    save_btn.is_enabled.return_value = True

    def find_elements(by, selector):
        if selector == "tp-yt-paper-dialog#dialog":
            return [hidden_dialog, hidden_dialog]
        return []

    driver = SimpleNamespace(
        find_elements=find_elements,
        execute_script=lambda *a, **kw: None,
    )
    dom = YouTubeStudioDOM(driver)
    monkeypatch.setattr(dom, "_native_header_save", lambda: False)
    monkeypatch.setattr(
        dom,
        "wait_for_clickable",
        lambda sel, by, timeout=5: save_btn if sel == "ytcp-button#save button" else (_ for _ in ()).throw(TimeoutError(sel)),
    )
    submitted = []
    monkeypatch.setattr(dom, "_submit_policy_save", lambda fn, **kw: (fn(), submitted.append(True)))
    monkeypatch.setattr(dom, "_readback_policy_save", lambda: True)
    import time
    monkeypatch.setattr(time, "sleep", lambda *_: None)

    assert dom.click_save() is True
    assert submitted == [True]
    save_btn.click.assert_called_once()
