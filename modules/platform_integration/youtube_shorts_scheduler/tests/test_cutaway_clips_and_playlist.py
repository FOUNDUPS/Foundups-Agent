# -*- coding: utf-8 -*-
"""Offline tests for Cutaway Clip Classifier, Studio ``"clips"`` Organizer & Daily Feeder B-Roll (S10)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
import pytest

from modules.platform_integration.youtube_shorts_scheduler.src.cutaway_clip_classifier import (
    CutawayClipsInventory,
    classify_upload_asset_role,
    reconcile_unscheduled_upload_slot,
)
from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import (
    ScheduleTracker,
)
from modules.platform_integration.youtube_shorts_scheduler.src.studio_cutaway_organizer import (
    StudioCutawayBlocked,
    designate_studio_cutaway_clip,
)
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_feeder_policy import (
    DailyFeederLedger,
    discover_channel_mint_candidate,
)


def test_classify_upload_asset_role_duration_playlist_and_longform() -> None:
    short_clip = classify_upload_asset_role(
        video_id="-N3r8tKFaio",
        channel_key="undaodu",
        channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
        title="Hidden Mountain Spring Pipe in the Rain",
        content_type="upload",
        duration_sec=18.74,
        playlists=(),
        visibility="scheduled",
    )
    assert short_clip["is_cutaway_clip"] is True
    assert "duration_below_min_standalone_upload" in short_clip["reasons"]
    assert short_clip["target_playlist"] == "clips"
    assert short_clip["target_visibility"] == "unlisted"
    assert short_clip["exclude_from_public_schedule"] is True

    playlist_clip = classify_upload_asset_role(
        video_id=" LongerClip01".strip(),
        channel_key="undaodu",
        title="95s Establishing Shot",
        content_type="upload",
        duration_sec=95.0,
        playlists=("Clips",),
        visibility="unlisted",
    )
    assert playlist_clip["is_cutaway_clip"] is True
    assert "in_clips_playlist" in playlist_clip["reasons"]

    normal_upload = classify_upload_asset_role(
        video_id="FullTalk001",
        channel_key="undaodu",
        title="0102 Architecture Deep Dive",
        content_type="upload",
        duration_sec=420.0,
        playlists=(),
        visibility="unlisted",
    )
    assert normal_upload["is_cutaway_clip"] is False
    assert normal_upload["asset_role"] == "standalone_upload"


def test_reconcile_unscheduled_upload_slot_purges_occupied_slot_and_reservation(tmp_path: Path) -> None:
    cid = "UC000000000000000000TEST"
    tracker_file = tmp_path / f"schedule_upload_{cid}.json"
    tracker_file.write_text(
        json.dumps({
            "channel_id": cid,
            "last_updated": "2026-12-25T23:41:48.409331",
            "schedule": {"Jan 20, 2027": 1, "Dec 26, 2026": 1},
            "video_ids": {
                "Jan 20, 2027": ["-N3r8tKFaio"],
                "Dec 26, 2026": ["9e_fUkPlAmQ"],
            },
            "occupied_slots": [
                {"video_id": "-N3r8tKFaio", "date": "Jan 20, 2027", "time": "1:30 AM", "timezone": "Asia/Tokyo"},
                {"video_id": "9e_fUkPlAmQ", "date": "Dec 26, 2026", "time": "9:00 PM", "timezone": "Asia/Tokyo"},
            ],
            "reservations": {
                "-N3r8tKFaio": {
                    "video_id": "-N3r8tKFaio",
                    "date": "Jan 20, 2027",
                    "time": "1:30 AM",
                    "timezone": "Asia/Tokyo",
                    "outcome": "unknown",
                },
                "9e_fUkPlAmQ": {
                    "video_id": "9e_fUkPlAmQ",
                    "date": "Dec 26, 2026",
                    "time": "9:00 PM",
                    "timezone": "Asia/Tokyo",
                    "outcome": "unknown",
                },
            },
        }),
        encoding="utf-8",
    )

    res = reconcile_unscheduled_upload_slot(cid, "-N3r8tKFaio", storage_dir=tmp_path)
    assert res["removed"] is True
    assert res["cleared_reservation"] is True
    assert len(res["removed_slots"]) == 1

    reloaded = ScheduleTracker(cid, storage_dir=tmp_path, persist=True, content_type="upload")
    assert not reloaded.is_video_scheduled("-N3r8tKFaio")
    assert "-N3r8tKFaio" not in reloaded.reservations
    assert "Jan 20, 2027" not in reloaded.schedule
    assert reloaded.is_video_scheduled("9e_fUkPlAmQ")
    assert reloaded.resume_calendar("Asia/Tokyo") is True


class _FakeCutawayDriver:
    def __init__(self, channel_id: str, *, wrong_channel_id: str = "") -> None:
        self.channel_id = wrong_channel_id or channel_id
        self.current_window_handle = "tab-studio-1"
        self.current_url = f"https://studio.youtube.com/channel/{self.channel_id}/videos/short"
        self.playlist_checked = False
        self.accordion_expanded = False
        self.visibility = "Scheduled"
        self.dirty = False
        self.saved_commits = 0
        self.detail_reads = 0

    def switch_to_window(self, h: str) -> None:
        self.current_window_handle = h

    @property
    def switch_to(self) -> Any:
        drv = self

        class _S:
            def window(self, h: str) -> None:
                drv.current_window_handle = h

        return _S()

    def get(self, url: str) -> None:
        self.current_url = url

    def execute_script(self, script: str, *args: Any) -> Any:
        if "window.ytcfg?.get?.('CHANNEL_ID') || window.yt?.config_?.CHANNEL_ID || null;" in script and "titleBox" not in script:
            return self.channel_id
        if "const titleBox = document.querySelector('#title-textarea #textbox');" in script:
            self.detail_reads += 1
            hydrating = self.detail_reads == 1
            return {
                "channel_id": self.channel_id,
                "url": self.current_url,
                "title": "Hidden Mountain Spring Pipe in the Rain",
                "description": "Rainy woods mountain spring cutaway.\n\n#MountainSpring #Nature",
                "video_el_duration": None if hydrating else 18.738,
                "info_text": "Video link\nhttps://youtu.be/-N3r8tKFaio" if hydrating else "Video link\nhttps://youtu.be/-N3r8tKFaio\n0:00 / 0:19\nFilename\nC0022.MP4",
                "visibility_text": self.visibility,
                "playlists_text": "clips" if self.playlist_checked else "Select",
                "save_disabled": not self.dirty,
            }
        if "ytcp-video-metadata-playlists ytcp-text-dropdown-trigger" in script:
            return True
        if "ytcp-playlist-dialog tp-yt-paper-dialog" in script:
            return True
        if "const wanted = new Set(arguments[0]);" in script:
            was = self.playlist_checked
            self.playlist_checked = True
            self.dirty = True
            return {"matched_name": "clips", "already_checked": was}
        if "ytcp-button.done-button" in script:
            return True
        if "#select-button" in script and "ytcp-video-metadata-visibility" in script:
            return True
        if "ytcp-video-visibility-edit-popup tp-yt-paper-dialog" in script:
            return True
        if "#first-container-expand-button" in script:
            self.accordion_expanded = True
            return True
        if 'tp-yt-paper-radio-button[name="UNLISTED"]' in script:
            if not self.accordion_expanded:
                return False
            self.visibility = "Unlisted"
            self.dirty = True
            return True
        if "popup.querySelector('ytcp-button#save-button')" in script:
            return True
        if "return 'already_saved'" in script:
            if not self.dirty:
                return "already_saved"
            self.dirty = False
            self.saved_commits += 1
            return "clicked"
        if "btn.hasAttribute('disabled')" in script:
            return not self.dirty
        return None


class _FakeQueue:
    def __init__(self, tmp_path: Path) -> None:
        self.command_path = tmp_path / "012_manifest.json"
        self.acknowledgement_path = tmp_path / "012_manifest_ack.json"
        self.leases: Dict[str, Any] = {}
        self.released = False

    def studio_handoff(self, browser: str) -> Any:
        return self.leases.get(browser)

    def pause_studio(self, browser: str, channel_id: str, video_id: str, handle: str, *, reason: str) -> Dict[str, Any]:
        lease = {"browser": browser, "channel_id": channel_id, "video_id": video_id, "handle": handle, "reason": reason}
        self.leases[browser] = lease
        return lease

    def finish_studio_handoff(self, lease: Dict[str, Any], *, catalog_verified: bool) -> bool:
        if catalog_verified:
            self.leases.pop(lease["browser"], None)
            self.released = True
            return True
        return False


def test_designate_studio_cutaway_clip_assigns_clips_reverts_scheduled_and_cleans_slot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import modules.platform_integration.youtube_shorts_scheduler.src.studio_cutaway_organizer as org

    cid = "UC000000000000000000TEST"
    monkeypatch.setattr(org, "require_public_gate", lambda: None)
    monkeypatch.setattr(
        org,
        "get_channel_config",
        lambda key: {"id": cid, "preferred_port": 9222, "handle": "@UnDaoDu"} if key == "undaodu" else None,
    )
    monkeypatch.setattr(org.channel_config, "_studio_source", None, raising=False)

    tracker_file = tmp_path / f"schedule_upload_{cid}.json"
    tracker_file.write_text(
        json.dumps({
            "channel_id": cid,
            "last_updated": "2026-12-25T23:41:48.409331",
            "schedule": {"Jan 20, 2027": 1},
            "video_ids": {"Jan 20, 2027": ["-N3r8tKFaio"]},
            "occupied_slots": [
                {"video_id": "-N3r8tKFaio", "date": "Jan 20, 2027", "time": "1:30 AM", "timezone": "Asia/Tokyo"}
            ],
            "reservations": {},
        }),
        encoding="utf-8",
    )

    drv = _FakeCutawayDriver(cid)
    queue = _FakeQueue(tmp_path)
    inv_path = tmp_path / "cutaway_clips_inventory.json"

    res = designate_studio_cutaway_clip(
        channel_key="undaodu",
        video_id="-N3r8tKFaio",
        inventory_path=inv_path,
        tracker_storage_dir=tmp_path,
        driver_factory=lambda _b: drv,
        page_targets_fn=lambda _p: [{"type": "page", "id": "tab-studio-1", "url": drv.current_url}],
        command_queue=queue,
        sleep_fn=lambda _s: None,
    )

    assert res["ok"] is True
    assert res["status"] == "designated_cutaway_clip"
    assert res["playlist_assigned"] == "clips"
    assert res["previous_visibility"] == "Scheduled"
    assert res["visibility"] == "unlisted"
    assert res["visibility_action"]["expanded_schedule_accordion"] is True
    assert res["persisted_readback_verified"] is True
    assert res["schedule_slot_cleanup"]["removed"] is True
    assert res["scheduling_hold_command_id"].startswith("cutaway-hold-")
    assert res["dae_lease_released"] is True
    assert queue.released is True
    assert drv.saved_commits == 1

    inv = CutawayClipsInventory(inv_path)
    assert inv.is_cutaway_clip("-N3r8tKFaio")
    clip = inv.get_clip("-N3r8tKFaio")
    assert clip is not None
    assert clip["filename"] == "C0022.MP4"
    assert clip["visibility_scope"] == "principal_only"


def test_designate_studio_cutaway_clip_fails_closed_on_brand_account_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import modules.platform_integration.youtube_shorts_scheduler.src.studio_cutaway_organizer as org

    cid = "UC000000000000000000TEST"
    monkeypatch.setattr(org, "require_public_gate", lambda: None)
    monkeypatch.setattr(
        org,
        "get_channel_config",
        lambda _k: {"id": cid, "preferred_port": 9222, "handle": "@UnDaoDu"},
    )
    drv = _FakeCutawayDriver(cid, wrong_channel_id="UC-LSSlOZwpGIRIYihaz8zCw")
    queue = _FakeQueue(tmp_path)

    async def _pretend_aligned(*_a: Any, **_kw: Any) -> bool:
        return True

    with pytest.raises(StudioCutawayBlocked, match="detail_channel_mismatch"):
        designate_studio_cutaway_clip(
            channel_key="undaodu",
            video_id="-N3r8tKFaio",
            inventory_path=tmp_path / "inv.json",
            tracker_storage_dir=tmp_path,
            driver_factory=lambda _b: drv,
            page_targets_fn=lambda _p: [{"type": "page", "id": "tab-studio-1", "url": drv.current_url}],
            confirm_channel_fn=_pretend_aligned,
            command_queue=queue,
            sleep_fn=lambda _s: None,
        )
    assert drv.playlist_checked is False
    assert drv.saved_commits == 0


def test_daily_feeder_skips_cutaways_as_primary_source_and_supplies_broll_paths(tmp_path: Path) -> None:
    idx_root = tmp_path / "video_index"
    (idx_root / "undaodu").mkdir(parents=True)
    cache_dir = tmp_path / "video_cache"
    cache_dir.mkdir(parents=True)

    # 19s cutaway clip + 600s full talk
    (idx_root / "undaodu" / "-N3r8tKFaio.json").write_text(
        json.dumps({"video_id": "-N3r8tKFaio", "title": "Hidden Mountain Spring Pipe in the Rain", "duration_sec": 18.74}),
        encoding="utf-8",
    )
    (idx_root / "undaodu" / "FullTalk001.json").write_text(
        json.dumps({"video_id": "FullTalk001", "title": "0102 Emergence Architecture Lecture", "duration_sec": 600.0}),
        encoding="utf-8",
    )
    (cache_dir / "-N3r8tKFaio.mp4").write_bytes(b"fake-mp4-bytes")
    (cache_dir / "FullTalk001.mp4").write_bytes(b"fake-mp4-bytes")

    inv_path = tmp_path / "cutaway_clips_inventory.json"
    inv = CutawayClipsInventory(inv_path)
    inv.upsert_clip(
        video_id="-N3r8tKFaio",
        channel_key="undaodu",
        channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
        title="Hidden Mountain Spring Pipe in the Rain",
        description="Rainy mountain woods stream #MountainSpring",
        duration_sec=18.74,
        playlists=["clips"],
    )

    cand = discover_channel_mint_candidate(
        {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA", "timezone": "Asia/Tokyo"},
        ledger=DailyFeederLedger(tmp_path / "ledger.json"),
        index_root=idx_root,
        video_cache_dir=cache_dir,
        catalog_path=tmp_path / "empty_cat.json",
        cutaway_inventory_path=inv_path,
    )
    assert cand is not None
    assert cand["source_id"] == "FullTalk001"

    broll: List[Path] = inv.select_cutaway_media_paths(
        video_cache_dir=cache_dir,
        topic_hints=["rain", "mountain"],
        max_clips=2,
    )
    assert broll == [cache_dir / "-N3r8tKFaio.mp4"]
