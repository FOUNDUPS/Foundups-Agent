"""Pre-change & post-change characterization tests for YouTubeStudioDOM earnings-appeal extraction (YT-DAE-MODULARITY-20261228 S01)."""

from __future__ import annotations

import inspect
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import (
    DOMSelectors,
    YouTubeStudioDOM,
    _emit_oops_signal,
    classify_visibility_filter,
)


EXPECTED_APPEAL_METHODS = (
    "inspect_earnings_notice_state",
    "submit_no_ad_earnings_appeal",
    "save_verified_metadata",
    "save_reframed_metadata_and_appeal",
)

EXPECTED_SIGNATURES = {
    "inspect_earnings_notice_state": ["self", "channel_id", "video_id"],
    "submit_no_ad_earnings_appeal": ["self", "channel_id", "video_id", "handle"],
    "save_verified_metadata": ["self", "channel_id", "video_id", "new_title", "new_description", "handle"],
    "save_reframed_metadata_and_appeal": ["self", "channel_id", "video_id", "new_title", "new_description", "handle"],
}

EXPECTED_DOM_METHOD_NAMES = frozenset({
    "__init__",
    "_apply_bound_audience",
    "_apply_filter_via_dom",
    "_check_blocked_save_audience",
    "_clear_visibility_filter_chips",
    "_click_oops_switch_account",
    "_click_viewport_point",
    "_edit_description_unchecked",
    "_edit_title_unchecked",
    "_focus_and_select_all_input",
    "_guard_policy_save",
    "_has_non_bmp_chars",
    "_log_available_accounts",
    "_native_header_save",
    "_navigate_shorts_with_url_filter",
    "_open_filter_ui",
    "_policy_edit",
    "_policy_reloaded_snapshot",
    "_readback_policy_save",
    "_schedule_video_workflow",
    "_set_text_via_js",
    "_stage_policy_field",
    "_submit_policy_save",
    "_uncheck_other_visibility_checkboxes",
    "_visibility_checkbox_label",
    "_visibility_chip_matches",
    "_visibility_controls_ready",
    "_wait_for_page_content",
    "_write_policy_fields",
    "async_sleep",
    "begin_policy_cycle",
    "begin_policy_edit",
    "capture_diagnostic_screenshot",
    "check_driver_health",
    "click_back_to_shorts_list",
    "click_done",
    "click_first_video_edit_button",
    "click_next_page",
    "click_save",
    "detect_oops_page",
    "diagnose_failure",
    "diagnose_with_ui_tars",
    "dismiss_youtube_notifications",
    "edit_description",
    "edit_title",
    "ensure_visibility_filter",
    "get_browser_state",
    "get_current_description",
    "get_current_title",
    "get_scheduled_videos",
    "get_scheduled_videos_detailed",
    "get_target_channel_name",
    "get_unlisted_videos",
    "get_video_rows",
    "handle_oops_page",
    "has_next_page",
    "human_delay",
    "inspect_earnings_notice_state",
    "link_short_related_video",
    "navigate_to_shorts",
    "navigate_to_shorts_with_fallback",
    "navigate_to_video",
    "navigate_with_oops_recovery",
    "open_scheduled_edit_popup",
    "open_visibility_dialog",
    "prepare_schedule_audit",
    "read_clean_schedule",
    "read_edit_page_visibility",
    "read_scheduled_inventory",
    "read_visibility_filter_state",
    "reschedule_open_set_save",
    "safe_click",
    "save_reframed_metadata_and_appeal",
    "save_verified_metadata",
    "schedule_editor_clean_after_submit",
    "schedule_video",
    "select_schedule_option",
    "set_description",
    "set_page_size",
    "set_schedule_date",
    "set_schedule_time",
    "set_title",
    "sort_by_date_oldest",
    "submit_no_ad_earnings_appeal",
    "update_video_tags",
    "verify_schedule_picker",
    "verify_schedule_timezone",
    "verify_shorts_listed",
    "verify_visibility_filter",
    "wait_for_clickable",
    "wait_for_element",
})


def _make_dom(driver=None):
    if driver is None:
        driver = MagicMock()
    dom = YouTubeStudioDOM(driver, capture_diagnostics=False)
    dom.human_delay = lambda base, spread=0.0: 0.0
    return dom


def _clean_snap(channel_id="UC_TEST", video_id="vid123", title="Old", description="Desc"):
    return {
        "channel_id": channel_id,
        "video_id": video_id,
        "save_disabled": True,
        "prompt_open": False,
        "earnings_notice": "limited_ads",
        "title": title,
        "description": description,
        "audience_ready": True,
        "made_for_kids": False,
    }


def test_public_surface_and_signature_parity():
    assert DOMSelectors is not None
    assert callable(classify_visibility_filter)
    assert callable(_emit_oops_signal)

    actual_methods = {
        name for name in dir(YouTubeStudioDOM)
        if not name.startswith("__") or name == "__init__"
        if callable(getattr(YouTubeStudioDOM, name, None))
    }
    assert EXPECTED_DOM_METHOD_NAMES.issubset(actual_methods)
    assert len(actual_methods) >= len(EXPECTED_DOM_METHOD_NAMES)

    for name, expected_params in EXPECTED_SIGNATURES.items():
        sig = inspect.signature(getattr(YouTubeStudioDOM, name))
        assert list(sig.parameters.keys()) == expected_params


def test_inspect_earnings_notice_state_schema(monkeypatch):
    import modules.platform_integration.youtube_shorts_scheduler.src.video_policy as vp

    monkeypatch.setattr(vp, "detail_identity", lambda snap, cid, vid: None)
    driver = MagicMock()
    driver.execute_script.side_effect = [
        _clean_snap(),
        {
            "notice_text": "No ad earnings",
            "appeal_button_present": True,
            "under_review": False,
        },
    ]
    dom = _make_dom(driver)
    res = dom.inspect_earnings_notice_state("UC_TEST", "vid123")
    assert res == {
        "earnings_notice": "limited_ads",
        "notice_text": "No ad earnings",
        "appeal_button_present": True,
        "under_review": False,
        "save_disabled": True,
        "prompt_open": False,
        "title": "Old",
        "description": "Desc",
        "audience_ready": True,
        "made_for_kids": False,
    }


def test_submit_no_ad_earnings_appeal_guards_and_happy_path(monkeypatch):
    import modules.platform_integration.youtube_shorts_scheduler.src.video_policy as vp

    monkeypatch.setattr(vp, "require_public_gate", lambda: None)
    monkeypatch.setattr(vp, "detail_identity", lambda snap, cid, vid: None)

    driver = MagicMock()
    driver.current_window_handle = "handle-a"
    dom = _make_dom(driver)

    # Guard: tab changed
    assert dom.submit_no_ad_earnings_appeal("UC_TEST", "vid123", handle="handle-b") == {
        "ok": False,
        "status": "editor_tab_changed",
    }

    # Guard: editor dirty
    dom.inspect_earnings_notice_state = lambda cid, vid: {
        "save_disabled": False,
        "prompt_open": False,
    }
    assert dom.submit_no_ad_earnings_appeal("UC_TEST", "vid123", handle="handle-a") == {
        "ok": False,
        "status": "editor_not_clean_before_appeal",
    }

    # Short-circuit: already under review
    dom.inspect_earnings_notice_state = lambda cid, vid: {
        "save_disabled": True,
        "prompt_open": False,
        "under_review": True,
        "notice_text": "Under review",
    }
    assert dom.submit_no_ad_earnings_appeal("UC_TEST", "vid123", handle="handle-a") == {
        "ok": True,
        "status": "already_under_review",
        "notice_text": "Under review",
    }

    # Short-circuit: appeal control missing
    dom.inspect_earnings_notice_state = lambda cid, vid: {
        "save_disabled": True,
        "prompt_open": False,
        "under_review": False,
        "earnings_notice": "limited_ads",
        "appeal_button_present": False,
        "notice_text": "No ad earnings",
    }
    assert dom.submit_no_ad_earnings_appeal("UC_TEST", "vid123", handle="handle-a") == {
        "ok": False,
        "status": "appeal_control_missing",
        "notice_text": "No ad earnings",
    }

    # Happy path: submit and confirm provider under review
    states = iter([
        {
            "save_disabled": True,
            "prompt_open": False,
            "under_review": False,
            "earnings_notice": "limited_ads",
            "appeal_button_present": True,
            "notice_text": "No ad earnings",
        },
        {
            "save_disabled": True,
            "prompt_open": False,
            "under_review": True,
            "earnings_notice": "under_review",
            "appeal_button_present": False,
            "notice_text": "Appeal submitted - under review",
        },
    ])
    dom.inspect_earnings_notice_state = lambda cid, vid: next(states)
    driver.execute_script.side_effect = [
        True,                                       # click Appeal
        True,                                       # dialog mounted
        None,                                       # check ack checkbox
        {"submitted": True, "caption": "Request"},  # submit click
        _clean_snap(),                              # modal closed clean
    ]
    res = dom.submit_no_ad_earnings_appeal("UC_TEST", "vid123", handle="handle-a")
    assert res["ok"] is True
    assert res["status"] == "appeal_submitted"
    assert res["provider_verified"] is True
    assert res["under_review"] is True


def test_save_verified_metadata_and_appeal_chain(monkeypatch):
    import modules.platform_integration.youtube_shorts_scheduler.src.video_policy as vp

    monkeypatch.setattr(vp, "require_public_gate", lambda: None)
    monkeypatch.setattr(vp, "detail_identity", lambda snap, cid, vid: None)
    monkeypatch.setattr(vp, "audience_target", lambda cid: False)

    driver = MagicMock()
    driver.current_window_handle = "h1"
    driver.current_url = "https://studio.youtube.com/video/vid123/edit"
    dom = _make_dom(driver)

    # Guard: tab changed
    assert dom.save_verified_metadata("UC_TEST", "vid123", "New", "Desc", handle="h2") == {
        "ok": False,
        "status": "editor_tab_changed",
        "metadata_saved": False,
    }

    # Guard: dirty editor
    driver.execute_script.return_value = {**_clean_snap(), "save_disabled": False}
    assert dom.save_verified_metadata("UC_TEST", "vid123", "New", "Desc", handle="h1") == {
        "ok": False,
        "status": "editor_not_clean",
        "metadata_saved": False,
    }

    # Short-circuit: unchanged metadata
    driver.execute_script.return_value = _clean_snap(title="Same", description="SameDesc")
    res_same = dom.save_verified_metadata("UC_TEST", "vid123", "Same", "SameDesc", handle="h1")
    assert res_same == {
        "ok": True,
        "status": "matched_on_readback",
        "metadata_saved": True,
        "metadata_changed": False,
        "title": "Same",
    }

    # Changed metadata: verifies edit_title/edit_description/click_save sequence
    driver.execute_script.return_value = _clean_snap(title="Old", description="OldDesc")
    calls = []
    dom.begin_policy_edit = lambda cid, vid, allow_metadata=False: SimpleNamespace(
        original={"title": "Old", "description": "OldDesc"},
        required_audience=None,
    )
    dom.edit_title = lambda t: calls.append(("title", t))
    dom.edit_description = lambda d: calls.append(("desc", d))
    dom.click_save = lambda: (calls.append(("save", True)) or True)
    res_chg = dom.save_verified_metadata("UC_TEST", "vid123", "New", "NewDesc", handle="h1")
    assert res_chg == {
        "ok": True,
        "status": "verified",
        "metadata_saved": True,
        "metadata_changed": True,
        "title": "New",
    }
    assert calls == [("title", "New"), ("desc", "NewDesc"), ("save", True)]

    # Chain short-circuit on metadata save failure
    dom.save_verified_metadata = lambda *a, **kw: {"ok": False, "status": "metadata_save_failed"}
    dom.submit_no_ad_earnings_appeal = lambda *a, **kw: pytest.fail("must not appeal on save failure")
    assert dom.save_reframed_metadata_and_appeal("UC_TEST", "vid123", "T", "D", handle="h1") == {
        "ok": False,
        "status": "metadata_save_failed",
    }

    # Chain happy path
    dom.save_verified_metadata = lambda *a, **kw: {"ok": True, "metadata_changed": True}
    dom.submit_no_ad_earnings_appeal = lambda *a, **kw: {"ok": True, "status": "appeal_submitted"}
    chained = dom.save_reframed_metadata_and_appeal("UC_TEST", "vid123", "T", "D", handle="h1")
    assert chained == {
        "ok": True,
        "status": "appeal_submitted",
        "metadata_saved": True,
        "metadata_changed": True,
        "title": "T",
        "appeal": {"ok": True, "status": "appeal_submitted"},
    }
