# -*- coding: utf-8 -*-
"""YouTube Studio DOM Cutaway Clip & ``"clips"`` Playlist Organizer (S10).

Coordinates browser attachment, ``VerificationGate``, sanctioned ``OperatorCommandQueue``
leases, Brand-Account channel alignment, ``studio_cutaway_dom`` detail designation,
persisted reload readback, ``schedule_upload_<channel_id>.json`` slot cleanup, and
``CutawayClipsInventory`` registration.
"""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence
import uuid

from . import channel_config
from .channel_config import CHROME_PORT, EDGE_PORT, get_channel_config
from .cutaway_clip_classifier import (
    CutawayClipsInventory,
    classify_upload_asset_role,
    load_cutaway_policy,
    reconcile_unscheduled_upload_slot,
)
from .studio_cutaway_dom import (
    StudioCutawayBlocked,
    StudioCutawayError,
    assign_playlist_on_detail_page,
    click_detail_header_save_and_wait,
    inspect_studio_video_cutaway_state,
    revert_detail_visibility_to_unlisted,
    scan_upload_catalog_cutaway_candidates,
)
from .studio_upload_guard import VIDEO_ID_RE
from .studio_upload_wizard import align_brand_account_fallback, read_native_channel_id
from .video_policy import require_public_gate

logger = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[4]

__all__ = [
    "StudioCutawayBlocked",
    "StudioCutawayError",
    "assign_playlist_on_detail_page",
    "clear_cutaway_scheduling_hold",
    "designate_studio_cutaway_clip",
    "enqueue_cutaway_scheduling_hold",
    "inspect_studio_video_cutaway_state",
    "revert_detail_visibility_to_unlisted",
    "scan_upload_catalog_cutaway_candidates",
]


def _browser_for_port(port: int) -> str:
    if port == CHROME_PORT:
        return "chrome"
    if port == EDGE_PORT:
        return "edge"
    raise StudioCutawayBlocked(f"unsupported_browser_port:{port}")


def _is_clean_shorts_catalog(driver: Any, handle: str, channel_id: str) -> bool:
    studio_src = getattr(channel_config, "_studio_source", None)
    if callable(studio_src):
        src = studio_src(driver, handle, [channel_id])
        return bool(src and src[0] == channel_id and src[2] == "catalog")
    return bool(
        driver.current_window_handle == handle
        and read_native_channel_id(driver) == channel_id
        and str(driver.current_url or "").startswith(
            f"https://studio.youtube.com/channel/{channel_id}/videos/short"
        )
    )


def enqueue_cutaway_scheduling_hold(
    channel_id: str,
    video_ids: Sequence[str],
    *,
    ttl_seconds: int = 86400,
    command_path: Optional[Path] = None,
    acknowledgement_path: Optional[Path] = None,
) -> str:
    """Enqueue an ``OperatorCommandQueue`` ``set_video_policy`` scheduling hold for cutaway clips."""
    from modules.communication.livechat.src.operator_command_queue import (
        enqueue_operator_command,
    )

    clean_ids = sorted({str(v).strip() for v in video_ids if VIDEO_ID_RE.fullmatch(str(v or "").strip())})
    if not clean_ids:
        raise ValueError("cutaway_scheduling_hold_requires_video_ids")
    cmd_id = f"cutaway-hold-{channel_id[-6:]}-{clean_ids[0]}-{uuid.uuid4().hex[:8]}"
    cmd = {
        "id": cmd_id,
        "action": "set_video_policy",
        "payload": {
            "channel_ids": [channel_id],
            "video_ids": clean_ids,
            "scheduling_enabled": False,
            "ttl_seconds": max(60, min(86400, int(ttl_seconds))),
            "context": "0102 cutaway clip in clips playlist; keep Unlisted out of standalone schedule.",
        },
    }
    return enqueue_operator_command(
        cmd,
        command_path=command_path,
        acknowledgement_path=acknowledgement_path,
    )


def clear_cutaway_scheduling_hold(
    policy_id: str,
    *,
    command_path: Optional[Path] = None,
    acknowledgement_path: Optional[Path] = None,
) -> str:
    """Enqueue ``clear_video_policy`` for a previously placed cutaway scheduling hold."""
    from modules.communication.livechat.src.operator_command_queue import (
        enqueue_operator_command,
    )

    clean_pid = str(policy_id or "").strip()
    if not clean_pid:
        raise ValueError("policy_id_required")
    cmd = {
        "id": f"clear-{clean_pid[:48]}-{uuid.uuid4().hex[:8]}",
        "action": "clear_video_policy",
        "payload": {"policy_id": clean_pid},
    }
    return enqueue_operator_command(
        cmd,
        command_path=command_path,
        acknowledgement_path=acknowledgement_path,
    )


def _load_existing_video_index(channel_key: str, video_id: str, index_root: Optional[Path]) -> Optional[Dict[str, Any]]:
    root = Path(index_root) if index_root is not None else (REPO_ROOT / "memory" / "video_index")
    jf = root / str(channel_key).strip().lower() / f"{video_id}.json"
    if not jf.is_file():
        return None
    try:
        doc = json.loads(jf.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


def _release_lease_to_shorts(
    driver: Any,
    handle: str,
    channel_id: str,
    command_queue: Any,
    lease: Optional[Dict[str, Any]],
    has_handoff_api: bool,
    release_dae_lease: bool,
    sleep_fn: Callable[[float], None],
) -> bool:
    if not (release_dae_lease and has_handoff_api and lease is not None):
        return not has_handoff_api
    driver.get(f"https://studio.youtube.com/channel/{channel_id}/videos/short")
    for _ in range(20):
        sleep_fn(0.5)
        if _is_clean_shorts_catalog(driver, handle, channel_id):
            return bool(command_queue.finish_studio_handoff(lease, catalog_verified=True))
    return False


def designate_studio_cutaway_clip(
    *,
    channel_key: str,
    video_id: str,
    playlist_name: Optional[str] = None,
    create_playlist_if_missing: Optional[bool] = None,
    force_cutaway: bool = False,
    register_scheduling_hold: bool = True,
    release_dae_lease: bool = True,
    policy: Optional[Mapping[str, Any]] = None,
    inventory_path: Optional[Path] = None,
    tracker_storage_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    driver_factory: Optional[Callable[[str], Any]] = None,
    page_targets_fn: Optional[Callable[[int], list[dict]]] = None,
    confirm_channel_fn: Optional[Callable[..., Any]] = None,
    command_queue: Optional[Any] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Designate a short Studio upload clip into ``"clips"`` + ``Unlisted`` with persisted readback."""
    norm_key = str(channel_key or "").strip().lower()
    if not VIDEO_ID_RE.fullmatch(str(video_id or "")):
        raise ValueError(f"invalid_video_id:{video_id}")
    cfg = get_channel_config(norm_key)
    if not isinstance(cfg, dict) or not cfg.get("id"):
        raise ValueError(f"unknown_channel_key:{channel_key}")
    require_public_gate()

    channel_id = str(cfg["id"])
    cut_pol = load_cutaway_policy(policy)
    target_pl = str(playlist_name or cut_pol["default_playlist_name"]).strip() or "clips"
    allow_create = cut_pol["create_playlist_if_missing"] if create_playlist_if_missing is None else bool(create_playlist_if_missing)
    port = int(cfg.get("preferred_port") or CHROME_PORT)
    browser = _browser_for_port(port)

    if page_targets_fn is None:
        from modules.infrastructure.foundups_selenium.src.youtube_verification import (
            VerificationGate,
            _auth_page,
            _page_targets,
        )

        if VerificationGate(port)._path().exists():
            raise StudioCutawayBlocked("verification_gate_active")
        pages = [p for p in _page_targets(port) if p.get("type") == "page"]
        if any(_auth_page(str(p.get("url") or "")) for p in pages):
            raise StudioCutawayBlocked("google_auth_challenge_open")
    else:
        pages = [p for p in page_targets_fn(port) if p.get("type") == "page"]

    studio_pages = [p for p in pages if str(p.get("url") or "").startswith("https://studio.youtube.com/")]
    if len(studio_pages) != 1 or not studio_pages[0].get("id"):
        raise StudioCutawayBlocked(f"studio_tab_count_invalid:{len(studio_pages)}")
    handle = str(studio_pages[0]["id"])

    if command_queue is None:
        from modules.communication.livechat.src.operator_command_queue import (
            OperatorCommandQueue,
        )

        command_queue = OperatorCommandQueue(None)

    lease: Optional[Dict[str, Any]] = None
    has_handoff_api = hasattr(command_queue, "studio_handoff") and hasattr(command_queue, "pause_studio")
    if has_handoff_api:
        existing_lease = command_queue.studio_handoff(browser)
        if existing_lease is not None:
            if (
                existing_lease.get("channel_id") != channel_id
                or existing_lease.get("handle") != handle
                or existing_lease.get("reason") != "operator_edit"
            ):
                raise StudioCutawayBlocked("studio_handoff_owned_by_other")
            lease = existing_lease
        else:
            lease = command_queue.pause_studio(browser, channel_id, video_id, handle, reason="operator_edit")

    owns_driver = False
    if driver_factory is None:
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
            connect_chrome_with_retry,
            connect_edge_with_retry,
        )

        connect_fn = connect_chrome_with_retry if browser == "chrome" else connect_edge_with_retry
        driver = connect_fn(max_retries=2, relaunch_on_fail=False)
        owns_driver = True
    else:
        driver = driver_factory(browser)
    if driver is None:
        raise StudioCutawayBlocked("browser_attach_failed")

    try:
        if driver.current_window_handle != handle:
            driver.switch_to.window(handle)

        if read_native_channel_id(driver) != channel_id:
            align_fn = confirm_channel_fn or getattr(channel_config, "confirm_index_catalog_channel", None)
            reasons: List[str] = []
            if callable(align_fn):
                aligned = asyncio.run(
                    align_fn(driver, channel_id, "upload", handle, on_blocked=reasons.append, role="shorts")
                )
            else:
                aligned = align_brand_account_fallback(
                    driver, channel_id, str(cfg.get("handle") or ""), "upload", sleep_fn
                )
            if aligned is not True:
                raise StudioCutawayBlocked(f"channel_alignment_failed:{','.join(reasons) or 'blocked'}")

        before = inspect_studio_video_cutaway_state(driver, channel_id, video_id, navigate=True, sleep_fn=sleep_fn)
        idoc = _load_existing_video_index(norm_key, video_id, index_root)
        existing_pls = [target_pl] if target_pl.casefold() in before["playlists_text"].casefold() else []
        role_eval = classify_upload_asset_role(
            video_id=video_id,
            channel_key=norm_key,
            channel_id=channel_id,
            title=before["title"],
            description=before["description"],
            content_type="upload",
            duration_sec=before["duration_sec"],
            playlists=[target_pl] if force_cutaway else existing_pls,
            visibility=before["visibility_text"],
            index_doc=idoc,
            policy=policy,
        )

        if not role_eval["is_cutaway_clip"] and not force_cutaway:
            lease_released = _release_lease_to_shorts(
                driver, handle, channel_id, command_queue, lease, has_handoff_api, release_dae_lease, sleep_fn
            )
            return {
                "ok": True,
                "status": "skipped_not_cutaway",
                "video_id": video_id,
                "channel_key": norm_key,
                "duration_sec": before["duration_sec"],
                "asset_role": role_eval["asset_role"],
                "dae_lease_released": lease_released,
            }

        pl_res = assign_playlist_on_detail_page(
            driver,
            target_pl,
            accepted_names=cut_pol["playlist_names"],
            create_if_missing=allow_create,
            sleep_fn=sleep_fn,
        )
        vis_res = revert_detail_visibility_to_unlisted(
            driver,
            current_visibility_text=before["visibility_text"],
            sleep_fn=sleep_fn,
        )
        save_clicked = click_detail_header_save_and_wait(driver, sleep_fn)

        after = inspect_studio_video_cutaway_state(driver, channel_id, video_id, navigate=True, sleep_fn=sleep_fn)
        matched_pl = pl_res["matched_playlist"]
        pl_confirmed = (
            matched_pl.casefold() in after["playlists_text"].casefold()
            or "playlist" in after["playlists_text"].casefold()
        )
        vis_confirmed = after["visibility_text"].strip().lower() == "unlisted"
        if not (pl_confirmed and vis_confirmed and after["save_disabled"] is True):
            raise StudioCutawayError(
                f"persisted_readback_failed:pl={after['playlists_text']!r},vis={after['visibility_text']!r},saved={after['save_disabled']}"
            )

        slot_cleanup = reconcile_unscheduled_upload_slot(
            channel_id, video_id, storage_dir=tracker_storage_dir, clear_reservation=True
        )
        final_eval = classify_upload_asset_role(
            video_id=video_id,
            channel_key=norm_key,
            channel_id=channel_id,
            title=after["title"],
            description=after["description"],
            content_type="upload",
            duration_sec=after["duration_sec"] or before["duration_sec"],
            playlists=[matched_pl],
            visibility="unlisted",
            index_doc=idoc,
            policy=policy,
        )
        inv = CutawayClipsInventory(inventory_path or cut_pol["inventory_path"])
        inv_rec = inv.upsert_clip(
            video_id=video_id,
            channel_key=norm_key,
            channel_id=channel_id,
            title=after["title"],
            description=after["description"],
            duration_sec=after["duration_sec"] or before["duration_sec"],
            filename=after["filename"] or before["filename"],
            playlists=[matched_pl],
            visibility="unlisted",
            previous_visibility=before["visibility_text"],
            facets=final_eval["facets"],
            studio_persisted_readback=True,
        )

        hold_cmd_id: Optional[str] = None
        if register_scheduling_hold:
            try:
                hold_cmd_id = enqueue_cutaway_scheduling_hold(
                    channel_id,
                    [video_id],
                    command_path=getattr(command_queue, "command_path", None),
                    acknowledgement_path=getattr(command_queue, "acknowledgement_path", None),
                )
            except Exception as hold_exc:
                logger.warning("[CUTAWAY] Scheduling hold enqueue skipped: %s", hold_exc)

        lease_released = _release_lease_to_shorts(
            driver, handle, channel_id, command_queue, lease, has_handoff_api, release_dae_lease, sleep_fn
        )

        return {
            "ok": True,
            "status": "designated_cutaway_clip",
            "video_id": video_id,
            "channel_key": norm_key,
            "channel_id": channel_id,
            "title": after["title"],
            "filename": inv_rec["filename"],
            "duration_sec": inv_rec["duration_sec"],
            "playlist_assigned": matched_pl,
            "playlist_action": pl_res,
            "previous_visibility": before["visibility_text"],
            "visibility": "unlisted",
            "visibility_action": vis_res,
            "save_clicked": save_clicked,
            "persisted_readback_verified": True,
            "schedule_slot_cleanup": slot_cleanup,
            "scheduling_hold_command_id": hold_cmd_id,
            "dae_lease_released": lease_released,
            "inventory_record": inv_rec,
        }
    finally:
        if owns_driver and driver is not None:
            try:
                driver.service.stop()
            except Exception:
                pass
