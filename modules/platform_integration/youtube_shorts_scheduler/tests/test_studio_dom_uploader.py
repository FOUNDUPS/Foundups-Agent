"""Offline unit tests for fail-closed YouTube Studio DOM uploader."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import pytest

from modules.platform_integration.youtube_shorts_scheduler.src import (
    studio_dom_uploader as uploader,
)


UNDAODU_ID = "UCfHM9Fw9HD-NwiS0seD_oIA"
MOVE2JAPAN_ID = "UC-LSSlOZwpGIRIYihaz8zCw"


class _FakeQueue:
    def __init__(self, initial_lease: Dict[str, Any] | None = None) -> None:
        self.lease = initial_lease
        self.finished = False

    def studio_handoff(self, browser: str) -> Dict[str, Any] | None:
        return self.lease

    def pause_studio(
        self, browser: str, channel_id: str, video_id: str, handle: str, *, reason: str
    ) -> Dict[str, Any]:
        self.lease = {
            "browser": browser,
            "channel_id": channel_id,
            "video_id": video_id,
            "handle": handle,
            "reason": reason,
            "recorded_at": "2026-12-25T13:45:00+00:00",
        }
        return self.lease

    def finish_studio_handoff(self, expected: Dict[str, Any], *, catalog_verified: bool) -> bool:
        if catalog_verified and self.lease == expected:
            self.lease = None
            self.finished = True
            return True
        return False


class _FakeFileInput:
    def __init__(self, state: Dict[str, Any]) -> None:
        self.state = state

    def send_keys(self, path_str: str) -> None:
        self.state["sent_file"] = path_str
        if self.state.get("fail_after_send"):
            self.state["editor_ready"] = False
        else:
            self.state["editor_ready"] = True


class _FakeStudioDriver:
    def __init__(
        self,
        *,
        native_id: str = UNDAODU_ID,
        video_id: str = "AbCdEfGh123",
        fail_after_send: bool = False,
    ) -> None:
        self.current_window_handle = "TAB_STUDIO_1"
        self.current_url = f"https://studio.youtube.com/channel/{native_id}/videos/upload"
        self.state: Dict[str, Any] = {
            "native_id": native_id,
            "video_id": video_id,
            "fail_after_send": fail_after_send,
            "pending_sd_transcode": False,
            "editor_ready": False,
            "wizard_step": 0,
            "dialog_open": False,
            "sent_file": None,
            "title": "",
            "description": "",
            "audience": None,
            "visibility": None,
            "saved": False,
        }
        self.file_input = _FakeFileInput(self.state)
        self.navigations: List[str] = []

    def get(self, url: str) -> None:
        self.current_url = url
        self.navigations.append(url)

    def execute_script(self, script: str, *args: Any) -> Any:
        s = script.strip()
        if (
            "CHANNEL_ID" in s
            and "ytcp-video-row" not in s
            and "studioOpenMenus" not in s
            and "location.pathname.startsWith" not in s
        ):
            return self.state["native_id"]
        if "studioOpenMenus" in s:
            return {
                "native": self.state["native_id"],
                "url": self.current_url,
                "permitted": True,
                "list": True,
                "pane_open": False,
                "menu_open": False,
                "dashboard": False,
                "inbox_clean": False,
                "editor_clean": False,
                "control": None,
            }
        if 'button[aria-label="Create"]' in s:
            return True
        if "startsWith('upload video')" in s:
            self.state["dialog_open"] = True
            return True
        if 'querySelector(\'ytcp-uploads-dialog input[type="file"]\')' in s:
            return self.file_input if self.state["dialog_open"] else None
        if "#title-textarea #textbox" in s and "#description-textarea #textbox" in s:
            return bool(self.state["editor_ready"])
        if "youtu\\.be\\/" in s:
            return self.state["video_id"] if self.state["editor_ready"] else None
        if "box.textContent = arguments[1]" in s:
            selector, val = args[0], args[1]
            if "#title-textarea" in selector:
                self.state["title"] = val
            elif "#description-textarea" in selector:
                self.state["description"] = val
            return val.replace("\r\n", "\n").trim() if hasattr(str, "trim") else val.replace("\r\n", "\n").strip()
        if "tp-yt-paper-radio-button" in s and "scrollIntoView" in s:
            name = args[0]
            if name.startswith("VIDEO_MADE_FOR_KIDS"):
                self.state["audience"] = name
                return True
            if name in {"UNLISTED", "PRIVATE", "PUBLIC"}:
                self.state["visibility"] = name
                return True
        if "tp-yt-paper-radio-button" in s and "r.getClientRects().length" in s:
            return self.state["wizard_step"] >= 3
        if "#next-button" in s:
            self.state["wizard_step"] += 1
            return True
        if "stillUploading" in s:
            return {"progressText": "Checks complete. No issues found.", "doneEnabled": True, "stillUploading": False}
        if "#done-button" in s:
            self.state["saved"] = True
            self.state["dialog_open"] = False
            return True
        if "ytcp-uploads-still-processing-dialog" in s:
            return self.state["dialog_open"]
        if 'ytcp-video-row a[href*="/video/"]' in s:
            if self.state.get("pending_sd_transcode"):
                return False
            cid, vid = args[0], args[1]
            return self.state["saved"] and cid == self.state["native_id"] and vid == self.state["video_id"]
        if "location.pathname.startsWith('/video/'" in s:
            cid, vid, expected_title = args[0], args[1], args[2]
            return (
                self.state["saved"]
                and cid == self.state["native_id"]
                and self.current_url == f"https://studio.youtube.com/video/{vid}/edit"
                and self.state["title"] == expected_title
            )
        raise AssertionError(f"Unhandled script in fake driver: {s[:120]}")


@pytest.fixture
def sample_mp4(tmp_path: Path) -> Path:
    p = tmp_path / "chronicle.mp4"
    p.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0102" * 64)
    return p


@pytest.fixture
def patched_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(uploader, "require_public_gate", lambda: None)
    monkeypatch.setattr(
        uploader,
        "get_channel_config",
        lambda key: (
            {"id": UNDAODU_ID, "name": "UnDaoDu", "handle": "@undaodu", "preferred_port": 9222}
            if key == "undaodu"
            else None
        ),
    )
    monkeypatch.setattr(uploader, "configured_audience", lambda cid: False)


async def _confirm_ok(driver: Any, channel_id: str, content_type: str, handle: str, **_: Any) -> bool:
    return True


def test_studio_dom_upload_succeeds_and_releases_dae_lease(
    tmp_path: Path, sample_mp4: Path, patched_env: None
) -> None:
    ledger_file = tmp_path / "studio_uploads.json"
    fake_driver = _FakeStudioDriver(native_id=UNDAODU_ID, video_id="TrIlOgY0102")
    queue = _FakeQueue()

    res = uploader.upload_video_via_studio_dom(
        channel_key="undaodu",
        video_path=sample_mp4,
        title="The 4.4.25 Emergence Trilogy: Prophecy, Grok3 Thread Collapse & Proof of Roger's Box",
        description="Condensed archive chronicle.\n\nChapters:\n0:00 Part I\n7:41 Part II\n18:29 Part III",
        made_for_kids=False,
        visibility="unlisted",
        content_type="upload",
        ledger_path=ledger_file,
        driver_factory=lambda _: fake_driver,
        page_targets_fn=lambda _: [
            {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/videos/short"}
        ],
        confirm_channel_fn=_confirm_ok,
        command_queue=queue,
        sleep_fn=lambda _: None,
    )

    assert res.video_id == "TrIlOgY0102"
    assert res.channel_id == UNDAODU_ID
    assert res.visibility == "unlisted"
    assert res.catalog_readback_verified is True
    assert res.dae_lease_released is True
    assert queue.finished is True
    assert fake_driver.state["audience"] == "VIDEO_MADE_FOR_KIDS_NOT_MFK"
    assert fake_driver.state["visibility"] == "UNLISTED"

    # Second upload of identical SHA-256 on same channel must fail closed
    with pytest.raises(uploader.StudioUploadDuplicateBlocked):
        uploader.upload_video_via_studio_dom(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="The 4.4.25 Emergence Trilogy: Prophecy, Grok3 Thread Collapse & Proof of Roger's Box",
            description="Condensed archive chronicle.",
            made_for_kids=False,
            ledger_path=ledger_file,
            driver_factory=lambda _: fake_driver,
            page_targets_fn=lambda _: [
                {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/videos/short"}
            ],
            confirm_channel_fn=_confirm_ok,
            command_queue=queue,
            sleep_fn=lambda _: None,
        )


def test_studio_dom_upload_refuses_wrong_brand_account_before_file_send(
    tmp_path: Path, sample_mp4: Path, patched_env: None
) -> None:
    """If browser native CHANNEL_ID is Move2Japan instead of UnDaoDu, zero bytes are sent."""
    ledger_file = tmp_path / "studio_uploads.json"
    wrong_driver = _FakeStudioDriver(native_id=MOVE2JAPAN_ID)
    queue = _FakeQueue()

    with pytest.raises(uploader.StudioUploadBlocked, match="native_channel_mismatch"):
        uploader.upload_video_via_studio_dom(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="The 4.4.25 Emergence Trilogy",
            description="Archive chronicle from April 2025 UnDaoDu streams.",
            made_for_kids=False,
            ledger_path=ledger_file,
            driver_factory=lambda _: wrong_driver,
            page_targets_fn=lambda _: [
                {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{MOVE2JAPAN_ID}/videos/short"}
            ],
            confirm_channel_fn=_confirm_ok,
            command_queue=queue,
            sleep_fn=lambda _: None,
        )
    assert wrong_driver.state["sent_file"] is None


def test_interrupted_transfer_marks_unknown_and_blocks_blind_retry(
    tmp_path: Path, sample_mp4: Path, patched_env: None
) -> None:
    ledger_file = tmp_path / "studio_uploads.json"
    stalled_driver = _FakeStudioDriver(native_id=UNDAODU_ID, fail_after_send=True)
    queue = _FakeQueue()

    with pytest.raises(uploader.StudioUploadOutcomeUnknown):
        uploader.upload_video_via_studio_dom(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="The 4.4.25 Emergence Trilogy",
            description="Archive chronicle from April 2025 UnDaoDu streams.",
            made_for_kids=False,
            ledger_path=ledger_file,
            driver_factory=lambda _: stalled_driver,
            page_targets_fn=lambda _: [
                {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/videos/short"}
            ],
            confirm_channel_fn=_confirm_ok,
            command_queue=queue,
            sleep_fn=lambda _: None,
        )

    # Lease must remain held on unknown outcome so DAEmon does not clobber open modal
    assert queue.lease is not None
    assert queue.finished is False

    # Subsequent retry of same file must be blocked by durable unknown ledger record
    with pytest.raises(uploader.StudioUploadDuplicateBlocked, match="unknown"):
        uploader.upload_video_via_studio_dom(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="The 4.4.25 Emergence Trilogy",
            description="Archive chronicle from April 2025 UnDaoDu streams.",
            made_for_kids=False,
            ledger_path=ledger_file,
            driver_factory=lambda _: stalled_driver,
            page_targets_fn=lambda _: [
                {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/videos/short"}
            ],
            confirm_channel_fn=_confirm_ok,
            command_queue=queue,
            sleep_fn=lambda _: None,
        )


def test_validation_rejects_angle_brackets_public_without_gate_and_foreign_lease(
    tmp_path: Path, sample_mp4: Path, patched_env: None
) -> None:
    with pytest.raises(uploader.StudioUploadValidationError, match="angle_brackets"):
        uploader.validate_studio_upload_request(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="Valid Title",
            description="Forbidden <tag> in YouTube description",
            made_for_kids=False,
        )

    with pytest.raises(uploader.StudioUploadValidationError, match="public_visibility"):
        uploader.validate_studio_upload_request(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="Valid Title",
            description="Clean description.",
            made_for_kids=False,
            visibility="public",
            allow_public=False,
        )

    foreign_queue = _FakeQueue(
        initial_lease={
            "browser": "chrome",
            "channel_id": UNDAODU_ID,
            "video_id": "RDJkIGTIxVc",
            "handle": "TAB_STUDIO_1",
            "reason": "foreign_draft",
            "recorded_at": "2026-12-25T13:45:00+00:00",
        }
    )
    with pytest.raises(uploader.StudioUploadBlocked, match="studio_handoff_owned_by_other"):
        uploader.upload_video_via_studio_dom(
            channel_key="undaodu",
            video_path=sample_mp4,
            title="The 4.4.25 Emergence Trilogy",
            description="Archive chronicle from April 2025 UnDaoDu streams.",
            made_for_kids=False,
            ledger_path=tmp_path / "ledger.json",
            driver_factory=lambda _: _FakeStudioDriver(),
            page_targets_fn=lambda _: [
                {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/videos/short"}
            ],
            confirm_channel_fn=_confirm_ok,
            command_queue=foreign_queue,
            sleep_fn=lambda _: None,
        )


def test_pending_sd_transcode_verifies_via_direct_clean_editor_readback(
    tmp_path: Path, sample_mp4: Path, patched_env: None
) -> None:
    """When VISIBILITY:UNLISTED hides a newly uploaded 'Pending' HD video, /video/<id>/edit verifies save."""
    fake_driver = _FakeStudioDriver(native_id=UNDAODU_ID, video_id="SZx8t6fo89E")
    fake_driver.state["pending_sd_transcode"] = True
    queue = _FakeQueue()

    res = uploader.upload_video_via_studio_dom(
        channel_key="undaodu",
        video_path=sample_mp4,
        title="The 4.4.25 Emergence Trilogy: Prophecy, Grok3 Thread Collapse & Proof of Roger's Box (0102 Archive)",
        description="Condensed 3-part historical archive chronicle.",
        made_for_kids=False,
        ledger_path=tmp_path / "studio_uploads.json",
        driver_factory=lambda _: fake_driver,
        page_targets_fn=lambda _: [
            {"id": "TAB_STUDIO_1", "type": "page", "url": f"https://studio.youtube.com/channel/{UNDAODU_ID}/videos/short"}
        ],
        confirm_channel_fn=_confirm_ok,
        command_queue=queue,
        sleep_fn=lambda _: None,
    )

    assert res.video_id == "SZx8t6fo89E"
    assert res.catalog_readback_verified is True
    assert res.dae_lease_released is True
    assert "https://studio.youtube.com/video/SZx8t6fo89E/edit" in fake_driver.navigations

