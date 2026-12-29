# -*- coding: utf-8 -*-
"""
Studio Highlight Metadata Repair and No-Ad Monetization Appeal Runners.

Extracted from studio_ask_indexer.py per WSP 62 (< 900 LOC ai_intelligence limit).
Resolves runtime collaborators through studio_ask_indexer so existing test monkeypatches hold.
"""

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from . import studio_ask_indexer as _sai


def _extract_verified_reframe_payload(index: Dict[str, Any], video_id: str, channel_key: str) -> Optional[str]:
    """Extract serialized bound Ask Studio JSON payload for reframing when creation fields are verified."""
    from .ask_answer import answer_summary, description_payload, response_digest, usable_creation_fields

    if not isinstance(index, dict) or index.get("video_id") != video_id or index.get("channel") != channel_key:
        return None
    try:
        payload = description_payload(index, video_id, channel_key)
        if usable_creation_fields(json.loads(payload)):
            return payload
    except Exception:
        pass

    origin = ((index.get("metadata") or {}).get("provenance") or {}) if isinstance(index.get("metadata"), dict) else {}
    raw = (index.get("gemini_summary") or {}).get("ask_response") if isinstance(index.get("gemini_summary"), dict) else None
    if (
        not isinstance(origin, dict)
        or origin.get("provider") != "youtube_studio_ask"
        or origin.get("requested_video_id") != video_id
        or origin.get("response_video_id") != video_id
        or origin.get("identity_verified") is not True
        or not isinstance(raw, str)
        or response_digest(raw) != origin.get("response_sha256")
        or not answer_summary(raw, video_id)
    ):
        return None
    try:
        parsed = json.loads(raw)
    except ValueError:
        return None
    if not usable_creation_fields(parsed):
        return None
    return (
        json.dumps(parsed, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


async def execute_highlight_metadata_repair(
    driver,
    *,
    channel_id: str,
    channel_key: str,
    video_id: str,
    content_type: str = "upload",
    index_root: Optional[Path] = None,
    indexer: Optional[Any] = None,
    force_reask: bool = False,
) -> Dict[str, Any]:
    """Repair a 'Highlight' video via Ask Studio (title + description + chapters + hashtags + signed index) and Save."""
    import asyncio
    from datetime import timezone
    from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import YouTubeStudioDOM
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import _weave_ask_hashtags
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        DETAIL_SNAPSHOT_SCRIPT,
        is_highlight_title,
        metadata_audit_issues,
    )
    from .copy_review import audit_video_seo, compose_seo_copy, observe_copy

    root = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or _sai.INDEX_ROOT)
    db_path = root / "metadata.sqlite3"
    ask_owner = indexer if indexer is not None else _sai.StudioAskIndexer(driver=driver)
    dom = YouTubeStudioDOM(driver, capture_diagnostics=False)
    store = _sai.VideoIndexStore(base_path=str(root / channel_key))
    idx_path = store.base_path / f"{video_id}.json"

    async def _ensure_clean_details_editor():
        editor_url = f"https://studio.youtube.com/video/{video_id}/edit"
        if getattr(driver, "current_url", "") != editor_url:
            dom.navigate_to_video(video_id)
            await asyncio.sleep(1.5)
        try:
            ask_owner._close_ask_studio_panel()
        except Exception:
            pass
        await asyncio.sleep(0.6)
        snap = driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        if isinstance(snap, dict) and snap.get("save_disabled") is True and snap.get("prompt_open") is True:
            driver.refresh()
            await asyncio.sleep(2.5)
            snap = driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        if isinstance(snap, dict) and snap.get("save_disabled") is True and snap.get("prompt_open") is False:
            return snap
        return None

    snap = await _ensure_clean_details_editor()
    if not isinstance(snap, dict):
        return {"ok": False, "status": "editor_not_clean", "video_id": video_id}

    current_title = str(snap.get("title") or "")
    current_desc = str(snap.get("description") or "")
    visible_body = current_desc.split("[Ask Studio video index ", 1)[0]
    has_hashtags = bool(re.search(r"(?<!\w)#\w{2,60}", visible_body))
    has_signed_block = "[Ask Studio video index " in current_desc
    if (
        not force_reask
        and not is_highlight_title(current_title)
        and not metadata_audit_issues(current_title, current_desc)
        and has_hashtags
        and has_signed_block
    ):
        if idx_path.is_file():
            try:
                cur_doc = json.loads(idx_path.read_text(encoding="utf-8"))
                if cur_doc.get("title") != current_title:
                    cur_doc["title"] = current_title
                    idx_path.write_text(json.dumps(cur_doc, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
        return {"ok": True, "status": "already_clean", "video_id": video_id, "new_title": current_title}

    existing_index: Optional[Dict[str, Any]] = None
    if idx_path.is_file():
        try:
            existing_index = json.loads(idx_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing_index = None

    payload = (
        None
        if force_reask
        else (_extract_verified_reframe_payload(existing_index, video_id, channel_key) if existing_index else None)
    )
    if not payload:
        prev_ct = getattr(ask_owner, "_current_content_type", None)
        ask_owner._current_content_type = content_type
        try:
            ask_res = await ask_owner.ask_about_video(
                video_id,
                channel_entry=_sai.get_channel_by_id(channel_id),
                channel_id=channel_id,
            )
        finally:
            ask_owner._current_content_type = prev_ct

        if not ask_res.success:
            return {
                "ok": False,
                "status": f"ask_highlight_failed:{ask_res.error or 'unknown'}",
                "video_id": video_id,
            }

        new_index_data = ask_owner._ask_result_to_index_data(
            ask_res,
            channel_key=channel_key,
            content_type=content_type,
        )
        store.save_index(video_id, new_index_data)
        try:
            existing_index = json.loads(idx_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing_index = None

        snap = await _ensure_clean_details_editor()
        if not isinstance(snap, dict):
            return {"ok": False, "status": "editor_not_clean_after_ask", "video_id": video_id}
        current_title = str(snap.get("title") or current_title)
        current_desc = str(snap.get("description") or current_desc)
        payload = _extract_verified_reframe_payload(existing_index, video_id, channel_key) if existing_index else None
        if not payload:
            return {"ok": False, "status": "highlight_payload_unverified", "video_id": video_id}

    seo_issues = audit_video_seo(
        current_title,
        current_desc,
        video_id=video_id,
        content_type=content_type,
        index=existing_index,
    )
    try:
        new_title, seo_desc = compose_seo_copy(
            current_title,
            current_desc,
            payload,
            video_id,
            content_type=content_type,
            seo_issues=seo_issues,
            allow_title_upgrade=True,
            allow_description_upgrade=True,
            channel_id=channel_id,
            channel_key=channel_key,
        )
        new_description = _weave_ask_hashtags(
            seo_desc,
            payload,
            channel_key,
            original_title=current_title if is_highlight_title(current_title) else "Highlight",
            original_description=current_desc,
            base_dir=root,
            content_type=content_type,
        )
    except ValueError as exc:
        return {"ok": False, "status": f"highlight_copy_invalid:{exc}", "video_id": video_id}

    outcome = dom.save_verified_metadata(
        channel_id,
        video_id,
        new_title,
        new_description,
        handle=getattr(driver, "current_window_handle", None),
    )
    if outcome.get("ok"):
        resp_sha = (
            (((existing_index or {}).get("metadata") or {}).get("provenance") or {}).get("response_sha256") or ""
        )
        try:
            observe_copy(channel_id, video_id, new_title, new_description, db_path=db_path, notice=None)
        except Exception:
            pass
        if idx_path.is_file():
            try:
                cur_doc = json.loads(idx_path.read_text(encoding="utf-8"))
                cur_doc["title"] = new_title
                cur_doc["description_sync"] = {
                    "status": str(outcome.get("status") or "verified"),
                    "channel": channel_key,
                    "video_id": video_id,
                    "response_sha256": str(resp_sha),
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "title_sha256": hashlib.sha256(new_title.encode("utf-8")).hexdigest(),
                    "description_sha256": hashlib.sha256(new_description.encode("utf-8")).hexdigest(),
                }
                idx_path.write_text(json.dumps(cur_doc, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
    return {**outcome, "video_id": video_id, "new_title": new_title}


async def execute_no_ad_reframe_and_appeal(
    driver,
    *,
    channel_id: str,
    channel_key: str,
    video_id: str,
    content_type: str = "short",
    index_root: Optional[Path] = None,
    indexer: Optional[Any] = None,
) -> Dict[str, Any]:
    """Reframe a 'No ad earnings' clip via Ask Studio (title + description + hashtags), save, and click Appeal."""
    import asyncio
    from datetime import timezone
    from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import YouTubeStudioDOM
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import DETAIL_SNAPSHOT_SCRIPT
    from .copy_review import (
        compose_no_ad_reframe_copy,
        has_submitted_appeal,
        observe_copy,
        record_monetization_appeal,
    )

    from modules.infrastructure.shared_utilities.youtube_channel_registry import is_coppa_kids_channel
    if is_coppa_kids_channel(channel_id=channel_id, channel_key=channel_key):
        return {
            "ok": False,
            "status": "coppa_made_for_kids_appeal_disallowed",
            "video_id": video_id,
        }

    root = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or _sai.INDEX_ROOT)
    db_path = root / "metadata.sqlite3"
    if has_submitted_appeal(channel_id, video_id, db_path=db_path):
        return {"ok": True, "status": "already_appealed", "video_id": video_id}

    ask_owner = indexer if indexer is not None else _sai.StudioAskIndexer(driver=driver)
    dom = YouTubeStudioDOM(driver, capture_diagnostics=False)
    store = _sai.VideoIndexStore(base_path=str(root / channel_key))
    idx_path = store.base_path / f"{video_id}.json"

    async def _ensure_clean_details_editor() -> bool:
        editor_url = f"https://studio.youtube.com/video/{video_id}/edit"
        if getattr(driver, "current_url", "") != editor_url:
            dom.navigate_to_video(video_id)
            await asyncio.sleep(1.5)
        try:
            ask_owner._close_ask_studio_panel()
        except Exception:
            pass
        await asyncio.sleep(0.6)
        snap = driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        if isinstance(snap, dict) and snap.get("save_disabled") is True and snap.get("prompt_open") is True:
            driver.refresh()
            await asyncio.sleep(2.5)
            snap = driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        return bool(isinstance(snap, dict) and snap.get("save_disabled") is True and snap.get("prompt_open") is False)

    if not await _ensure_clean_details_editor():
        return {"ok": False, "status": "editor_not_clean", "video_id": video_id}

    notice_state = dom.inspect_earnings_notice_state(channel_id, video_id)
    if notice_state.get("under_review"):
        record_monetization_appeal(
            channel_id,
            video_id,
            notice_state.get("title") or "",
            notice_state.get("description") or "",
            db_path=db_path,
            status="already_under_review",
            detail=str(notice_state.get("notice_text") or ""),
        )
        return {"ok": True, "status": "already_under_review", "video_id": video_id}
    if notice_state.get("earnings_notice") != "no_ad_earnings" and not notice_state.get("appeal_button_present"):
        return {"ok": True, "status": "notice_not_present", "video_id": video_id}

    current_title = str(notice_state.get("title") or "")
    current_desc = str(notice_state.get("description") or "")
    existing_index: Optional[Dict[str, Any]] = None
    if idx_path.is_file():
        try:
            existing_index = json.loads(idx_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing_index = None

    reframed_pair = None
    payload = _extract_verified_reframe_payload(existing_index, video_id, channel_key) if existing_index else None
    if payload:
        try:
            reframed_pair = compose_no_ad_reframe_copy(
                current_title,
                current_desc,
                payload,
                video_id,
                channel_id=channel_id,
                channel_key=channel_key,
                content_type=content_type,
                index=existing_index,
            )
        except ValueError:
            reframed_pair = None

    if reframed_pair is None:
        prev_ct = getattr(ask_owner, "_current_content_type", None)
        prev_force = getattr(ask_owner, "_force_no_ad_reframe", False)
        ask_owner._current_content_type = content_type
        ask_owner._force_no_ad_reframe = True
        try:
            ask_res = await ask_owner.ask_about_video(
                video_id,
                channel_entry=_sai.get_channel_by_id(channel_id),
                channel_id=channel_id,
            )
        finally:
            ask_owner._current_content_type = prev_ct
            ask_owner._force_no_ad_reframe = prev_force

        if not ask_res.success:
            return {
                "ok": False,
                "status": f"ask_reframe_failed:{ask_res.error or 'unknown'}",
                "video_id": video_id,
            }

        new_index_data = ask_owner._ask_result_to_index_data(
            ask_res,
            channel_key=channel_key,
            content_type=content_type,
        )
        store.save_index(video_id, new_index_data)
        try:
            existing_index = json.loads(idx_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing_index = None

        if not await _ensure_clean_details_editor():
            return {"ok": False, "status": "editor_not_clean_after_ask", "video_id": video_id}

        refreshed_state = dom.inspect_earnings_notice_state(channel_id, video_id)
        current_title = str(refreshed_state.get("title") or current_title)
        current_desc = str(refreshed_state.get("description") or current_desc)
        payload = _extract_verified_reframe_payload(existing_index, video_id, channel_key) if existing_index else None
        if not payload:
            return {"ok": False, "status": "reframe_payload_unverified", "video_id": video_id}
        try:
            reframed_pair = compose_no_ad_reframe_copy(
                current_title,
                current_desc,
                payload,
                video_id,
                channel_id=channel_id,
                channel_key=channel_key,
                content_type=content_type,
                index=existing_index,
            )
        except ValueError as exc:
            return {"ok": False, "status": f"reframe_copy_invalid:{exc}", "video_id": video_id}

    new_title, new_description = reframed_pair
    outcome = dom.save_reframed_metadata_and_appeal(
        channel_id,
        video_id,
        new_title,
        new_description,
        handle=getattr(driver, "current_window_handle", None),
    )
    if outcome.get("ok"):
        resp_sha = (
            (((existing_index or {}).get("metadata") or {}).get("provenance") or {}).get("response_sha256") or ""
        )
        appeal_rec = record_monetization_appeal(
            channel_id,
            video_id,
            new_title,
            new_description,
            db_path=db_path,
            status=str(outcome.get("status") or "appeal_submitted"),
            response_sha256=str(resp_sha),
            detail=json.dumps(outcome.get("appeal") or {}, ensure_ascii=False),
        )
        try:
            observe_copy(channel_id, video_id, new_title, new_description, db_path=db_path, notice=None)
        except Exception:
            pass
        if idx_path.is_file():
            try:
                cur_doc = json.loads(idx_path.read_text(encoding="utf-8"))
                cur_doc["title"] = new_title
                cur_doc["monetization_appeal"] = appeal_rec
                cur_doc["description_sync"] = {
                    "status": "verified",
                    "channel": channel_key,
                    "video_id": video_id,
                    "response_sha256": str(resp_sha),
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                }
                idx_path.write_text(json.dumps(cur_doc, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
    return {**outcome, "video_id": video_id, "new_title": new_title}
