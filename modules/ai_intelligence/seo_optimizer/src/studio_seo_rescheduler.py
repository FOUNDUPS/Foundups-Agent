# -*- coding: utf-8 -*-
"""Canonical Studio SEO Optimizer & Zero-Unlisted Low-View Rescheduler.

Integrates fast-typed, context-implicit Ask Studio (Gemini) indexing with
Blood `seo_kernel.wasm` candidate prioritization and `SEOAutoResearchLedger`.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytz

from .autoresearch_ledger import (
    SEOAutoResearchLedger,
    env_truthy,
    is_protected_video,
    persistence_allowed,
    score_video_seo_copy,
    zero_unlisted_reschedule_enabled,
)
from .seo_wasm_bridge import compute_reschedule_priority
from .studio_surface_advisor import (
    emit_dae_cube_signal,
    is_studio_row_description_missing,
    weave_ecosystem_seo_links,
)

logger = logging.getLogger(__name__)


async def ensure_unlisted_ask_seo_before_schedule(
    scheduler: Any,
    *,
    video_id: str,
    original_title: str,
    original_description: str,
    content_type: str = "short",
    base_dir: Optional[Path] = None,
) -> bool:
    """Acquire a fast-typed, context-implicit Ask Studio SEO index on the open editor when missing or weak."""
    if scheduler.dry_run or getattr(scheduler, "driver", None) is None or is_protected_video(video_id):
        return False
    from modules.ai_intelligence.video_indexer.src.copy_review import (
        audit_video_seo,
        build_seo_ask_prompt,
        load_channel_rsi_signals,
        seo_enhance_enabled,
    )
    from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import (
        StudioAskIndexer,
        _extract_verified_reframe_payload,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import (
        get_index_base_dir,
        load_index_json,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import is_highlight_title

    if not StudioAskIndexer._is_real_webdriver(scheduler.driver):
        return False

    idx_root = Path(base_dir) if base_dir is not None else get_index_base_dir()
    existing_idx = load_index_json(channel_key=scheduler.channel_key, video_id=video_id, base_dir=idx_root)
    has_verified = bool(_extract_verified_reframe_payload(existing_idx or {}, video_id, scheduler.channel_key))
    orig_is_hl = is_highlight_title(original_title)
    issues = audit_video_seo(
        original_title, original_description, video_id=video_id, content_type=content_type, index=existing_idx
    )
    blood_seo = score_video_seo_copy(original_title, original_description, content_type=content_type)
    needs_live_ask = (not has_verified) and (
        orig_is_hl or seo_enhance_enabled() or bool(issues) or blood_seo["score_bp"] < 7500
    )
    if not needs_live_ask:
        return False

    try:
        from modules.ai_intelligence.video_indexer.src.video_index_store import VideoIndexStore
        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_id

        ch_entry = get_channel_by_id(scheduler.channel_id)
        rsi = load_channel_rsi_signals(scheduler.channel_key, base_dir=idx_root)
        short_prompt = build_seo_ask_prompt(
            original_title,
            video_id,
            content_type=content_type,
            channel_entry=ch_entry,
            winning_topics=rsi.get("winning_topics") or (),
            on_video_page=True,
        )
        t0 = time.monotonic()
        ask_owner = StudioAskIndexer(driver=scheduler.driver)
        ask_owner._current_content_type = content_type
        ask_res = await ask_owner.ask_about_video(
            video_id,
            prompt=short_prompt,
            channel_entry=ch_entry,
            channel_id=scheduler.channel_id,
            content_type=content_type,
            skip_channel_nav=True,
        )
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        if not ask_res.success:
            return False
        if persistence_allowed(idx_root):
            store = VideoIndexStore(base_path=str(idx_root / scheduler.channel_key))
            store.save_index(
                video_id,
                ask_owner._ask_result_to_index_data(ask_res, channel_key=scheduler.channel_key, content_type=content_type),
            )
        try:
            ask_owner._close_ask_studio_panel()
        except Exception:
            pass
        logger.info(
            "[SEO-OPTIMIZER] %s Ask Studio SEO acquired on open editor in %dms (prompt=%d chars, base_seo=%dbp)",
            video_id,
            elapsed_ms,
            len(short_prompt),
            blood_seo["score_bp"],
        )
        return True
    except Exception as exc:
        logger.warning("[SEO-OPTIMIZER] Pre-schedule Ask Studio skipped for %s: %s", video_id, exc)
        return False


async def run_zero_unlisted_seo_reschedule_pass(
    scheduler: Any,
    *,
    max_candidates: int = 2,
    base_dir: Optional[Path] = None,
    stop_event: Any = None,
) -> Dict[str, Any]:
    """When 0 unlisted videos remain, audit view cohorts, score Blood lift, and re-SEO/reschedule low-view videos."""
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import (
        _weave_ask_hashtags,
        get_index_base_dir,
        load_index_json,
    )

    idx_root = Path(base_dir) if base_dir is not None else get_index_base_dir()
    ct = getattr(scheduler, "content_type", "short") or "short"
    summary: Dict[str, Any] = {
        "channel_key": scheduler.channel_key,
        "channel_id": scheduler.channel_id,
        "content_type": ct,
        "status": "skipped",
        "optimized": [],
        "rescheduled": [],
        "skipped": [],
        "errors": [],
        "measure_accounting": {},
    }
    if scheduler.dry_run or not zero_unlisted_reschedule_enabled() or getattr(scheduler, "driver", None) is None:
        return summary

    from modules.ai_intelligence.video_indexer.src.copy_review import (
        audit_video_seo,
        build_seo_ask_prompt,
        compose_seo_copy,
    )
    from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import (
        StudioAskIndexer,
        _extract_verified_reframe_payload,
    )
    from modules.ai_intelligence.video_indexer.src.video_index_store import VideoIndexStore
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_id
    from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import verify_schedule_target_access
    from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import ContentPageScheduler
    from modules.platform_integration.youtube_shorts_scheduler.src.low_view_recovery import (
        _published_age,
        compute_relative_view_cohort,
        extract_top_performer_insights,
        numeric_views,
        persist_rsi_cohort_insights,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory import collect_public_inventory

    driver, dom = scheduler.driver, scheduler.dom
    ledger = SEOAutoResearchLedger(scheduler.channel_key, base_dir=idx_root)
    cps = ContentPageScheduler(driver, dom)
    if not cps.navigate_to_content(scheduler.channel_key, content_type=ct, visibility="PUBLIC"):
        summary["status"] = "public_navigation_failed"
        return summary

    inv_kw = {"content_type": ct} if ct != "short" else {}
    should_stop = stop_event.is_set if stop_event is not None and hasattr(stop_event, "is_set") else None
    inventory = collect_public_inventory(dom, scheduler.channel_id, should_stop=should_stop, **inv_kw)
    pub_rows = list(inventory.get("videos") or ())
    if not pub_rows:
        summary["status"] = "no_public_videos"
        return summary

    cohort = compute_relative_view_cohort(pub_rows)
    measure_report = ledger.evaluate_checkpoints(pub_rows)
    insights = extract_top_performer_insights(scheduler.channel_key, pub_rows, cohort=cohort, base_dir=idx_root)
    for tag, gain in (measure_report.get("promoted_hashtags") or {}).items():
        if tag not in insights["winning_hashtags"] and gain > 0:
            insights["winning_hashtags"] = ([tag] + insights["winning_hashtags"])[:5]
    if persistence_allowed(idx_root):
        persist_rsi_cohort_insights(scheduler.channel_key, insights, base_dir=idx_root)
    summary["cohort"] = cohort
    summary["measure_accounting"] = measure_report

    tz_name = scheduler.channel_tz or "America/New_York"
    now_tz = datetime.now(pytz.timezone(tz_name))
    cutoff = cohort.get("cutoff_views")
    eff_cutoff = max(1, int(cutoff)) if isinstance(cutoff, (int, float)) else 10
    eligible: List[Dict[str, Any]] = []
    for row in pub_rows:
        vid = str(row.get("video_id") or "").strip()
        views = numeric_views(row.get("views_text")) if "views_text" in row else row.get("views")
        missing_desc = is_studio_row_description_missing(row)
        if not vid or not isinstance(views, int) or (views >= eff_cutoff and not missing_desc):
            continue
        blocked = 1 if ledger.is_in_cooldown(vid) else 0
        if blocked:
            summary["skipped"].append({"video_id": vid, "reason": "cooldown_or_protected"})
            continue
        age_days = _published_age(row, now_tz, tz_name)
        if age_days is not None and age_days < 1 and not missing_desc:
            summary["skipped"].append({"video_id": vid, "reason": "published_under_24h"})
            continue
        age_f = float(age_days if age_days is not None else 1.0)
        row_title = str(row.get("title") or "")
        row_desc = "" if missing_desc else str(row.get("description_text") or "")
        seo_eval = score_video_seo_copy(row_title, row_desc, content_type=ct)
        prio = compute_reschedule_priority(
            views, eff_cutoff, int(round(max(1.0, age_f) * 100)), seo_eval["score_bp"], 0
        )
        if missing_desc:
            prio = max(prio, 9600)
        if prio <= 0:
            continue
        eligible.append({
            "video_id": vid,
            "views": views,
            "age_days": age_f,
            "title": row_title,
            "priority": prio,
            "seo_score_bp": seo_eval["score_bp"],
            "missing_description": missing_desc,
        })

    eligible.sort(key=lambda c: (-c["priority"], c["views"], -c["age_days"]))
    targets = eligible[: max(1, int(max_candidates))]
    if not targets:
        summary["status"] = "no_low_view_candidates_due"
        return summary

    ch_entry = get_channel_by_id(scheduler.channel_id)
    store = VideoIndexStore(base_path=str(idx_root / scheduler.channel_key))
    ask_owner = StudioAskIndexer(driver=driver)
    public_reschedule = env_truthy("YT_PUBLIC_RESCHEDULE_APPLY", "0")

    for cand in targets:
        if should_stop and should_stop():
            break
        vid = cand["video_id"]
        try:
            dom.navigate_to_video(vid)
            await _sleep_brief()
            if not verify_schedule_target_access(driver, scheduler.channel_id, vid).get("verified"):
                summary["errors"].append(f"{vid}:editor_access_unverified")
                continue
            vis_before = str(dom.read_edit_page_visibility() or "public").strip().lower()
            session = dom.begin_policy_edit(scheduler.channel_id, vid, allow_metadata=True)
            orig_title = str(session.original.get("title") or cand["title"] or "")
            orig_desc = str(session.original.get("description") or "")

            short_prompt = build_seo_ask_prompt(
                orig_title,
                vid,
                content_type=ct,
                channel_entry=ch_entry,
                winning_topics=insights.get("winning_topics") or (),
                on_video_page=True,
            )
            t0 = time.monotonic()
            ask_owner._current_content_type = ct
            ask_res = await ask_owner.ask_about_video(
                vid,
                prompt=short_prompt,
                channel_entry=ch_entry,
                channel_id=scheduler.channel_id,
                content_type=ct,
                skip_channel_nav=True,
            )
            ask_ms = int((time.monotonic() - t0) * 1000)
            if not ask_res.success:
                summary["errors"].append(f"{vid}:{ask_res.error or 'ask_failed'}")
                continue

            idx_data = ask_owner._ask_result_to_index_data(ask_res, channel_key=scheduler.channel_key, content_type=ct)
            if persistence_allowed(idx_root):
                store.save_index(vid, idx_data)
                saved_idx = load_index_json(channel_key=scheduler.channel_key, video_id=vid, base_dir=idx_root) or {}
            else:
                saved_idx = idx_data if isinstance(idx_data, dict) else {}
            try:
                ask_owner._close_ask_studio_panel()
            except Exception:
                pass
            payload = _extract_verified_reframe_payload(saved_idx, vid, scheduler.channel_key)
            if not payload:
                summary["errors"].append(f"{vid}:payload_unverified")
                continue

            seo_issues = audit_video_seo(orig_title, orig_desc, video_id=vid, content_type=ct, index=saved_idx)
            if not seo_issues:
                seo_issues = ["seo_title_ask_upgrade_recommended", "seo_description_thin"]
            new_title, seo_desc = compose_seo_copy(
                orig_title,
                orig_desc,
                payload,
                vid,
                content_type=ct,
                seo_issues=seo_issues,
                allow_title_upgrade=True,
                allow_description_upgrade=True,
                channel_id=scheduler.channel_id,
                channel_key=scheduler.channel_key,
            )
            new_desc = _weave_ask_hashtags(
                seo_desc,
                payload,
                scheduler.channel_key,
                original_title=orig_title,
                original_description=orig_desc,
                base_dir=idx_root,
                content_type=ct,
            )
            new_desc = weave_ecosystem_seo_links(
                new_desc,
                channel_id=scheduler.channel_id,
                channel_key=scheduler.channel_key,
                channel_entry=ch_entry,
            )

            if new_title != orig_title:
                dom.edit_title(new_title)
            if new_desc != orig_desc:
                dom.edit_description(new_desc)

            slot_str: Optional[str] = None
            action_label = "zero_unlisted_re_seo"
            if public_reschedule:
                next_slot = scheduler.tracker.get_next_available_slot(
                    scheduler.time_slots, scheduler.max_per_day, channel_tz=tz_name
                )
                if next_slot:
                    d_str, t_str = next_slot
                    if dom.schedule_video(d_str, t_str):
                        slot_str = f"{d_str} @ {t_str}"
                        action_label = "zero_unlisted_re_seo_and_reschedule"
                        summary["rescheduled"].append({"video_id": vid, "slot": slot_str, "new_title": new_title})

            if slot_str is None:
                if new_title == orig_title and new_desc == orig_desc:
                    summary["skipped"].append({"video_id": vid, "reason": "copy_unchanged"})
                    continue
                if not dom.click_save():
                    summary["errors"].append(f"{vid}:save_failed")
                    continue

            applied_tags = list(
                dict.fromkeys(re.findall(r"#\w{2,40}", new_desc.split("[Ask Studio video index ", 1)[0]))
            )
            receipt = ledger.record_intervention(
                channel_id=scheduler.channel_id,
                video_id=vid,
                action=action_label,
                views_before=cand["views"],
                age_days_before=cand["age_days"],
                title_before=orig_title,
                title_after=new_title,
                description_before=orig_desc,
                description_after=new_desc,
                visibility_before=vis_before,
                applied_hashtags=applied_tags,
                topics=ask_res.topics,
                scheduled_slot=slot_str,
                content_type=ct,
                prompt_chars=len(short_prompt),
                ask_elapsed_ms=ask_ms,
            )
            summary["optimized"].append({
                "video_id": vid,
                "experiment_id": receipt["experiment_id"],
                "views_before": cand["views"],
                "priority": cand["priority"],
                "old_title": orig_title,
                "new_title": new_title,
                "scheduled_slot": slot_str,
                "ask_elapsed_ms": ask_ms,
                "repaired_empty_description": not bool(orig_desc.strip()),
            })
            emit_dae_cube_signal(
                "empty_description_repaired" if not orig_desc.strip() else "seo_enhancement_complete",
                source_dae="seo_optimizer_dae",
                metadata={
                    "channel_key": scheduler.channel_key,
                    "video_id": vid,
                    "scheduled_slot": slot_str,
                    "experiment_id": receipt["experiment_id"],
                },
            )
            if slot_str:
                emit_dae_cube_signal(
                    "social_amplification_trigger",
                    source_dae="seo_optimizer_dae",
                    metadata={"channel_key": scheduler.channel_key, "video_id": vid, "slot": slot_str},
                )
        except Exception as exc:
            logger.warning("[SEO-OPTIMIZER] %s optimization failed: %s", vid, exc)
            summary["errors"].append(f"{vid}:{type(exc).__name__}")

    summary["status"] = "optimized" if summary["optimized"] else "completed_no_writes"
    return summary


async def _sleep_brief(sec: float = 1.0) -> None:
    if "PYTEST_CURRENT_TEST" in os.environ:
        await asyncio.sleep(0)
    else:
        await asyncio.sleep(sec)
