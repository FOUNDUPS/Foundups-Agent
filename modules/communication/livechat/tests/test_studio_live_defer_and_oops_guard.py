# -*- coding: utf-8 -*-
"""Offline unit tests for YouTube Studio Oops false-positive guard & selective LiveChat deferral."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict

import pytest

from modules.communication.livechat.src.multi_channel_coordinator import _is_oops_page
from modules.communication.livechat.src.studio_live_defer_guard import (
    is_studio_permission_oops_page,
    should_live_chat_defer_studio,
)


class _SnapDriver:
    def __init__(self, snapshot: Any) -> None:
        self._snapshot = snapshot

    def execute_script(self, _js: str) -> Any:
        if isinstance(self._snapshot, Exception):
            raise self._snapshot
        return self._snapshot


@pytest.mark.parametrize(
    "video_title",
    [
        "US Troops Deployed Near Border — FFCPLN Breakdown",
        "Infinite Loops & Whoops Moments in Tokyo",
        "Oops! They Said the Quiet Part Out Loud",
    ],
)
def test_authenticated_studio_catalog_with_troops_or_oops_in_titles_is_not_oops_page(
    video_title: str,
) -> None:
    drv = _SnapDriver(
        {
            "hasSurface": True,
            "hasApp": True,
            "hasSelectAccount": False,
            "title": "Channel content - YouTube Studio",
            "text": f"Channel content\nShorts\n{video_title}\nUnlisted\nDec 26, 2026",
        }
    )
    assert is_studio_permission_oops_page(drv) is False
    assert _is_oops_page(drv) is False


@pytest.mark.parametrize(
    "snapshot",
    [
        {
            "hasSurface": False,
            "hasApp": False,
            "hasSelectAccount": True,
            "title": "YouTube Studio",
            "text": "Switch account",
        },
        {
            "hasSurface": False,
            "hasApp": False,
            "hasSelectAccount": False,
            "title": "Oops",
            "text": "Oops, you don't have permission to view this page.",
        },
        {
            "hasSurface": False,
            "hasApp": True,
            "hasSelectAccount": False,
            "title": "YouTube Studio",
            "text": "You don\u2019t have permission to view this page.",
        },
    ],
)
def test_genuine_studio_permission_denial_surfaces_are_detected(snapshot: Dict[str, Any]) -> None:
    drv = _SnapDriver(snapshot)
    assert is_studio_permission_oops_page(drv) is True
    assert _is_oops_page(drv) is True


def test_selective_live_chat_defer_allows_studio_during_confirmed_24x7_radio_stream() -> None:
    chrome_roster = [
        {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw"},
        {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA"},
    ]
    edge_roster = [
        {"key": "foundups", "id": "UCSNTUXjAgpd4sgWYP0xoJgw"},
        {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA"},
    ]

    # Idle -> never deferred
    assert (
        should_live_chat_defer_studio(
            "chrome",
            live_stream_pending=False,
            live_chat_active=False,
            confirmed_live_channel_id=None,
            browser_channels=chrome_roster,
            env={},
        )
        is False
    )

    # Stream discovery pending -> brief fail-closed defer
    assert (
        should_live_chat_defer_studio(
            "chrome",
            live_stream_pending=True,
            live_chat_active=False,
            confirmed_live_channel_id=None,
            browser_channels=chrome_roster,
            env={},
        )
        is True
    )

    # Active live chat with unbound channel identity or empty roster -> fail-closed defer
    assert (
        should_live_chat_defer_studio(
            "chrome",
            live_stream_pending=False,
            live_chat_active=True,
            confirmed_live_channel_id=None,
            browser_channels=chrome_roster,
            env={},
        )
        is True
    )
    assert (
        should_live_chat_defer_studio(
            "chrome",
            live_stream_pending=False,
            live_chat_active=True,
            confirmed_live_channel_id="UCVSmg5aOhP4tnQ9KFUg97qA",
            browser_channels=[],
            env={},
        )
        is True
    )

    # Confirmed antifaFM 24/7 radio HTTP LiveChat -> neither Chrome nor Edge Studio is frozen by default
    for browser, roster in (("chrome", chrome_roster), ("edge", edge_roster)):
        assert (
            should_live_chat_defer_studio(
                browser,
                live_stream_pending=False,
                live_chat_active=True,
                confirmed_live_channel_id="UCVSmg5aOhP4tnQ9KFUg97qA",
                browser_channels=roster,
                env={},
            )
            is False
        )

    # Explicit same-browser lock defers Edge (hosts antifaFM) while Chrome continues
    same_env = {"YT_DEFER_SAME_BROWSER_STUDIO_ON_LIVE": "true"}
    assert (
        should_live_chat_defer_studio(
            "chrome",
            live_stream_pending=False,
            live_chat_active=True,
            confirmed_live_channel_id="UCVSmg5aOhP4tnQ9KFUg97qA",
            browser_channels=chrome_roster,
            env=same_env,
        )
        is False
    )
    assert (
        should_live_chat_defer_studio(
            "edge",
            live_stream_pending=False,
            live_chat_active=True,
            confirmed_live_channel_id="UCVSmg5aOhP4tnQ9KFUg97qA",
            browser_channels=edge_roster,
            env=same_env,
        )
        is True
    )


@pytest.mark.asyncio
async def test_try_rectify_stalled_browser_runs_on_chrome_while_antifafm_livechat_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from modules.communication.livechat.src.auto_moderator_dae import AutoModeratorDAE
    import modules.communication.livechat.src.studio_stall as stall_mod

    dae = object.__new__(AutoModeratorDAE)
    dae._live_stream_pending = False
    dae._live_chat_active = True
    dae._confirmed_live_channel_id = "UCVSmg5aOhP4tnQ9KFUg97qA"
    dae._browser_locks = {}
    dae._index_editor_holds = {"chrome": ("drv", {"catalog_hold": "channel_label"})}
    dae._browser_loop_states = {}
    fixes = []
    dae.heartbeat_service = SimpleNamespace(record_fix_applied=lambda b, a: fixes.append((b, a)))

    monkeypatch.setattr(
        stall_mod,
        "rectify_safe_studio_stall",
        lambda browser, should_stop=None: {
            "rectified": not bool(should_stop and should_stop()),
            "action": "recovered_clean_catalog",
        },
    )

    ok = await dae._try_rectify_stalled_browser("chrome")
    assert ok is True
    assert "chrome" not in dae._index_editor_holds
    assert fixes == [("chrome", "recovered_clean_catalog")]
