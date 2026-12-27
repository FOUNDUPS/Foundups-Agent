# -*- coding: utf-8 -*-
"""YouTube DAE WSP 15 Goal-Gated Daily Content Feeder (``video_lab_daily_mint`` — S09B/S11/S18).

Integrates ``headless_video_orchestrator`` multi-LIVE ``16:9`` mashups, ``9:16`` Shorts, and
AntifaFM ~300-song LEGO/LIVE-clip MVs with ``studio_dom_uploader``, ``studio_dom_scheduler``,
and ``video_social_announcer`` under dynamic dual-pipe ``auto`` DAE governance.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib, logging, os, re
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from modules.communication.headless_video_orchestrator.src import (
    acquire_owned_livestream, load_or_refresh_live_streams_catalog, plan_daily_digestion_schedule,
)
from modules.communication.livechat.src.automation_gates import stop_active

from .studio_dom_scheduler import schedule_video_via_studio_dom
from .studio_dom_uploader import upload_video_via_studio_dom
from .video_lab_feeder_policy import (
    REPO_ROOT, DailyFeederLedger, discover_channel_mint_candidate, load_feeder_policy, resolve_channel_feeder_profile,
)
from .video_lab_live_mashup import resolve_dynamic_content_type, resolve_or_acquire_candidate_media
from .video_lab_mint_renderer import (
    check_free_disk_budget, compose_mint_metadata, render_mint_candidate_media, sanitize_studio_text as _sanitize_studio_text,
)

logger = logging.getLogger(__name__)
DEFAULT_STAGING_DIR = REPO_ROOT / "memory" / "video_lab" / "daily_staged"
_compose_mint_metadata = compose_mint_metadata


def feeder_runtime_mode(override: Optional[bool | str] = None) -> str:
    """Resolve Video Lab governor mode: ``'off'`` | ``'auto'`` | ``'force'``."""
    if override is False:
        return "off"
    raw = (str(override) if isinstance(override, str) else os.getenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "false")).strip().lower()
    if override is True:
        return "auto" if raw == "auto" else "force"
    if raw == "auto":
        return "auto"
    return "force" if raw in {"1", "true", "yes", "on"} else "off"


def feeder_runtime_enabled(override: Optional[bool | str] = None) -> bool:
    """Master runtime switch for DAE daily content minting (default off in offline runs)."""
    return feeder_runtime_mode(override) != "off"


def resolve_channel_browser(channel_entry: Mapping[str, Any]) -> str:
    """Resolve canonical browser ('chrome' | 'edge') across registry & test schemas."""
    b_cfg = channel_entry.get("browser") if isinstance(channel_entry.get("browser"), Mapping) else {}
    port = int(b_cfg.get("preferred_port") or 0) if str(b_cfg.get("preferred_port") or "").isdigit() else 0
    return str(
        b_cfg.get("preferred_browser")
        or b_cfg.get("comment_browser")
        or ("edge" if port == 9223 else ("chrome" if port == 9222 else ""))
        or "chrome"
    ).strip().lower()


def evaluate_daily_feeder_wsp15_task(
    channel_entry: Mapping[str, Any],
    *,
    unlisted_known: bool,
    unlisted_count: int,
    total_pipe_deficit: int,
    policy: Optional[Mapping[str, Any]] = None,
    ledger: Optional[DailyFeederLedger] = None,
    index_root: Optional[Path] = None,
    video_cache_dir: Optional[Path] = None,
    catalog_path: Optional[Path] = None,
    live_catalog_path: Optional[Path] = None,
    content_type_override: Optional[str] = None,
    song_data_root: Optional[Path] = None,
    song_rotation_ledger_path: Optional[Path] = None,
    now_utc: Optional[datetime] = None,
    feeder_enabled_override: Optional[bool | str] = None,
) -> Optional[Dict[str, Any]]:
    """Return WSP 15 ``video_lab_daily_mint`` task dict when eligible, else ``None``."""
    from .dae_vitals import score_wsp15

    mode = feeder_runtime_mode(feeder_enabled_override)
    if mode == "off":
        return None
    profile = resolve_channel_feeder_profile(channel_entry, policy=policy)
    if not profile["enabled"]:
        return None

    led = ledger or DailyFeederLedger()
    min_buf = int(profile.get("min_unlisted_buffer", 3))
    max_backlog = int(profile.get("max_unlisted_backlog", 12))
    auto_sched = bool(profile.get("auto_schedule_upload", False))
    if auto_sched:
        if led.unscheduled_mint_count(profile["channel_key"]) >= max_backlog:
            return None
    elif unlisted_known and unlisted_count >= max_backlog:
        return None
    if mode == "auto" and total_pipe_deficit <= 0 and (auto_sched or (unlisted_known and unlisted_count >= min_buf)):
        return None
    in_backoff, _reason = led.is_in_failure_backoff(
        profile["channel_key"], max_failures_per_day=profile["max_failures_per_day"],
        channel_tz=profile["timezone"], now_utc=now_utc,
    )
    if in_backoff:
        return None
    allowed, minted_today, day_key = led.can_mint_today(
        profile["channel_key"], max_per_day=profile["max_per_day"], channel_tz=profile["timezone"], now_utc=now_utc,
    )
    if not allowed:
        return None

    cand = discover_channel_mint_candidate(
        channel_entry, policy=policy, ledger=led, index_root=index_root, video_cache_dir=video_cache_dir,
        catalog_path=catalog_path, live_catalog_path=live_catalog_path, content_type_override=content_type_override,
        song_data_root=song_data_root, song_rotation_ledger_path=song_rotation_ledger_path,
    )
    if cand is None:
        return None

    unlisted_starved = bool(unlisted_known and unlisted_count < min_buf and total_pipe_deficit > 0)
    wsp15 = score_wsp15(3, 5, 4, 4) if unlisted_starved else score_wsp15(3, 3, 3, 3)
    trigger = "unlisted_buffer_depleted" if unlisted_starved else ("auto_pipe_replenish" if mode == "auto" else "daily_goal_gated_mint")

    return {
        "stage": "video_lab_daily_mint",
        "question": "Has today's fresh Video Lab daily content been minted for this channel?",
        "skill": "headless_video_orchestrator",
        "trigger": trigger,
        "day_key": day_key,
        "minted_today": minted_today,
        "candidate_preview": {
            "strategy": cand["strategy"],
            "content_type": cand["content_type"],
            "source_channel_key": cand["source_channel_key"],
            "source_id": cand["source_id"],
            "lineage_key": cand["lineage_key"],
            "pc_media_ready": cand["pc_media_ready"],
            "topic_tags": cand.get("topic_tags") or [],
        },
        **wsp15,
    }


def evaluate_channel_wsp15_spool_with_daily_feeder(
    channel_entry: Mapping[str, Any],
    *,
    video_lab_enabled: Optional[bool] = None,
    feeder_policy: Optional[Mapping[str, Any]] = None,
    feeder_ledger: Optional[DailyFeederLedger] = None,
    video_cache_dir: Optional[Path] = None,
    catalog_path: Optional[Path] = None,
    song_data_root: Optional[Path] = None,
    song_rotation_ledger_path: Optional[Path] = None,
    **spool_kwargs: Any,
) -> Dict[str, Any]:
    """Compose ``dae_vitals.evaluate_channel_wsp15_spool`` with ``video_lab_daily_mint`` (Open-Closed)."""
    from .dae_vitals import evaluate_channel_wsp15_spool

    base = evaluate_channel_wsp15_spool(dict(channel_entry), **spool_kwargs)
    sched = base.get("scheduling") or {}
    unlisted_known = bool(sched.get("unlisted_known"))
    unlisted_count = int(sched.get("unlisted_backlog") or 0)
    short_def = int(((sched.get("short") or {}).get("pipe_deficit")) or 0)
    upload_def = int(((sched.get("upload") or {}).get("pipe_deficit")) or 0)
    prof = resolve_channel_feeder_profile(channel_entry, policy=feeder_policy)
    dyn_ct, eff_def = resolve_dynamic_content_type(
        prof, channel_entry, short_deficit=short_def, upload_deficit=upload_def
    )
    now_ts = float(base.get("evaluated_at_ts") or datetime.now(timezone.utc).timestamp())

    feeder_task = evaluate_daily_feeder_wsp15_task(
        channel_entry, unlisted_known=unlisted_known, unlisted_count=unlisted_count,
        total_pipe_deficit=eff_def, policy=feeder_policy, ledger=feeder_ledger,
        index_root=spool_kwargs.get("index_root"), video_cache_dir=video_cache_dir,
        catalog_path=catalog_path, content_type_override=dyn_ct, song_data_root=song_data_root,
        song_rotation_ledger_path=song_rotation_ledger_path,
        now_utc=datetime.fromtimestamp(now_ts, tz=timezone.utc), feeder_enabled_override=video_lab_enabled,
    )
    if feeder_task is None:
        return base

    queue = list(base.get("wsp15_queue") or [])
    queue.append(feeder_task)
    queue.sort(key=lambda t: (-int(t["mps_score"]), -int(t["importance"]), -int(t["deferability"])))
    base["wsp15_queue"] = queue
    base["wsp15_next_action"] = queue[0]
    base["all_goals_complete"] = False
    return base


def execute_daily_channel_mint(
    channel_entry: Mapping[str, Any],
    *,
    staging_dir: Optional[str | Path] = None,
    policy: Optional[Mapping[str, Any]] = None,
    ledger: Optional[DailyFeederLedger] = None,
    index_root: Optional[str | Path] = None,
    video_cache_dir: Optional[str | Path] = None,
    catalog_path: Optional[str | Path] = None,
    live_catalog_path: Optional[str | Path] = None,
    content_type_override: Optional[str] = None,
    song_data_root: Optional[str | Path] = None,
    song_rotation_ledger_path: Optional[str | Path] = None,
    scheduler_mem_dir: Optional[str | Path] = None,
    cutaway_inventory_path: Optional[str | Path] = None,
    use_cutaway_broll: bool = False,
    visual_clip_paths: Sequence[str | Path] = (),
    visual_rights_verified: bool = False,
    acquire_missing_pc_video: bool = False,
    upload_to_studio: bool = False,
    schedule_on_studio: Optional[bool] = None,
    announce_on_social: Optional[bool] = None,
    should_stop: Optional[Callable[[], bool]] = None,
    uploader_fn: Optional[Callable[..., Any]] = None,
    scheduler_fn: Optional[Callable[..., Any]] = None,
    social_announcer_fn: Optional[Callable[..., Any]] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Render, optionally upload + immediately schedule on Studio, and queue/dispatch social announcement."""
    if stop_active("scheduling") or stop_active("global"):
        return {"ok": False, "status": "blocked_stop_active"}
    _stopping = lambda: bool(callable(should_stop) and should_stop()) or stop_active("scheduling") or stop_active("global")
    if callable(should_stop) and should_stop():
        return {"ok": False, "status": "deferred_stop_or_live"}

    profile = resolve_channel_feeder_profile(channel_entry, policy=policy)
    ch_key = profile["channel_key"]
    if not profile["enabled"]:
        return {"ok": False, "status": "disabled_by_policy", "channel_key": ch_key, "reason": profile.get("reason")}

    led = ledger or DailyFeederLedger()
    in_backoff, backoff_reason = led.is_in_failure_backoff(
        ch_key, max_failures_per_day=profile["max_failures_per_day"], channel_tz=profile["timezone"], now_utc=now_utc,
    )
    if in_backoff:
        return {"ok": False, "status": "deferred_failure_backoff", "channel_key": ch_key, "reason": backoff_reason}
    allowed, minted_today, day_key = led.can_mint_today(
        ch_key, max_per_day=profile["max_per_day"], channel_tz=profile["timezone"], now_utc=now_utc
    )
    if not allowed:
        return {"ok": True, "status": "daily_quota_reached", "channel_key": ch_key, "day_key": day_key, "minted_today": minted_today}

    out_base = Path(staging_dir or DEFAULT_STAGING_DIR).resolve()
    disk_ok, free_gb = check_free_disk_budget(out_base, min_free_gb=profile["min_free_disk_gb"])
    if not disk_ok:
        return {"ok": False, "status": "blocked_low_disk_space", "channel_key": ch_key, "free_disk_gb": free_gb}

    idx_path = Path(index_root) if index_root is not None else None
    cache_path = Path(video_cache_dir) if video_cache_dir is not None else None
    cand = discover_channel_mint_candidate(
        channel_entry, policy=policy, ledger=led, index_root=idx_path, video_cache_dir=cache_path,
        catalog_path=catalog_path, live_catalog_path=live_catalog_path, content_type_override=content_type_override,
        song_data_root=song_data_root, song_rotation_ledger_path=song_rotation_ledger_path, cutaway_inventory_path=cutaway_inventory_path,
    )
    if cand is None:
        return {"ok": False, "status": "no_unconsumed_candidate", "channel_key": ch_key}

    strategy, content_type = str(cand["strategy"]), str(cand["content_type"])
    media_p, mashup_paths, defer_res = resolve_or_acquire_candidate_media(
        cand, ch_key=ch_key, cache_path=cache_path, acquire_missing_pc_video=acquire_missing_pc_video,
        upload_to_studio=upload_to_studio, stopping_fn=_stopping, should_stop=should_stop, acquire_fn=acquire_owned_livestream,
    )
    if defer_res is not None:
        return defer_res
    if _stopping():
        return {"ok": False, "status": "deferred_stop_or_live", "channel_key": ch_key}

    digest_tok = hashlib.sha256(f"{ch_key}|{day_key}|{cand['lineage_key']}".encode("utf-8")).hexdigest()[:10]
    job_id = f"{day_key.replace('-', '')}__{ch_key}__{digest_tok}"
    out_root = out_base / ch_key
    out_root.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_root / f"{job_id}.mp4"
    out_mp4.unlink(missing_ok=True)

    rendered = render_mint_candidate_media(
        profile=profile, candidate=cand, job_id=job_id, out_mp4=out_mp4, ledger=led,
        media_path=media_p, mashup_media_paths=mashup_paths, video_cache_dir=cache_path, song_rotation_ledger_path=song_rotation_ledger_path,
        cutaway_inventory_path=cutaway_inventory_path, use_cutaway_broll=use_cutaway_broll,
        visual_clip_paths=visual_clip_paths, visual_rights_verified=visual_rights_verified, policy=policy,
    )
    out_sha = str(rendered["output_video_sha256"])
    yt_chapters = str(rendered.get("youtube_chapters") or "")
    title, description = compose_mint_metadata(
        profile, cand, index_root=idx_path, youtube_chapters=yt_chapters
    )

    slot_preview = None
    if re.fullmatch(r"UC[\w-]{22}", profile["channel_id"], re.ASCII):
        try:
            slot_preview = plan_daily_digestion_schedule(
                channel_id=profile["channel_id"], channel_tz=profile["timezone"], content_type=content_type,
                candidates=[{"job_id": job_id, "format": content_type, "source_video_id": cand["source_id"], "output_video_sha256": out_sha}],
                max_per_day=1, tracker_storage_dir=scheduler_mem_dir,
            )
        except Exception:
            slot_preview = None

    eff_schedule = bool(schedule_on_studio) if isinstance(schedule_on_studio, bool) else (bool(upload_to_studio) and bool(profile.get("auto_schedule_upload", False)) and (uploader_fn is None or scheduler_fn is not None))
    eff_announce = bool(announce_on_social) if isinstance(announce_on_social, bool) else bool(profile.get("announce_social", False) and upload_to_studio)
    yt_vid, upload_status, scheduled_receipt, social_receipt = None, "staged_local", None, None

    if upload_to_studio:
        if _stopping():
            out_mp4.unlink(missing_ok=True)
            return {"ok": False, "status": "deferred_stop_or_live", "channel_key": ch_key}
        up_fn = uploader_fn or upload_video_via_studio_dom
        up_kw: Dict[str, Any] = {
            "channel_key": ch_key, "video_path": out_mp4, "title": title, "description": description,
            "made_for_kids": False, "visibility": "unlisted", "content_type": content_type, "allow_public": False,
        }
        if up_fn is upload_video_via_studio_dom and eff_schedule:
            up_kw["release_dae_lease"] = False
        up_res = up_fn(**up_kw)
        yt_vid = getattr(up_res, "video_id", None) if not isinstance(up_res, Mapping) else up_res.get("video_id")
        upload_status = "uploaded_unlisted"

        if eff_schedule and yt_vid:
            if _stopping():
                if up_kw.get("release_dae_lease") is False:
                    from modules.communication.livechat.src.operator_command_queue import OperatorCommandQueue
                    _q = OperatorCommandQueue(None)
                    _l = _q.studio_handoff(resolve_channel_browser(channel_entry))
                    if _l and _l.get("reason") == "operator_edit" and _l.get("channel_id") == profile["channel_id"]:
                        _q.finish_studio_handoff(_l, catalog_verified=True)
                scheduled_receipt = {"saved_state_verified": False, "deferred_to_phase3": True, "error": "deferred_stop_or_live"}
            else:
                sch_fn = scheduler_fn or schedule_video_via_studio_dom
                try:
                    sch_res = sch_fn(
                        channel_key=ch_key, video_ids=[str(yt_vid)], content_type=content_type, update_metadata=False,
                        tracker_storage_dir=Path(scheduler_mem_dir) if scheduler_mem_dir is not None else None,
                        release_dae_lease=True,
                    )
                    scheduled_receipt = sch_res.to_dict() if hasattr(sch_res, "to_dict") else dict(sch_res)
                    if scheduled_receipt.get("saved_state_verified"):
                        upload_status = "scheduled_studio"
                except Exception as sch_exc:
                    logger.warning("[VIDEO-LAB] Post-upload Studio schedule deferred to Phase 3 for %s (%s): %s", ch_key, yt_vid, sch_exc)
                    scheduled_receipt = {"saved_state_verified": False, "deferred_to_phase3": True, "error": f"{type(sch_exc).__name__}:{sch_exc}"}

    if eff_announce and yt_vid:
        try:
            ann_fn = social_announcer_fn
            if ann_fn is None:
                from modules.platform_integration.social_media_orchestrator.src.video_social_announcer import (
                    queue_or_dispatch_video_announcement,
                )

                ann_fn = queue_or_dispatch_video_announcement
            first_sched = ((scheduled_receipt or {}).get("scheduled") or [None])[0] or {}
            social_receipt = ann_fn(
                channel_key=ch_key, channel_id=profile["channel_id"], video_id=str(yt_vid),
                title=title, description=description, content_type=content_type,
                visibility="scheduled" if upload_status == "scheduled_studio" else "unlisted",
                schedule_et=first_sched.get("schedule_et"), scheduled_date=first_sched.get("date"),
                scheduled_time=first_sched.get("time"),
                platforms=tuple(profile.get("social_platforms") or ("linkedin", "x_twitter", "facebook")),
            )
        except Exception as soc_exc:
            logger.warning("[VIDEO-LAB] Social announcement queue/dispatch error for %s: %s", yt_vid, soc_exc)
            social_receipt = {"ok": False, "error": str(soc_exc)}

    receipt = led.record_mint(
        ch_key, lineage_key=cand["lineage_key"], job_id=job_id, strategy=strategy, source_id=str(cand["source_id"]),
        output_video_sha256=out_sha, output_path=out_mp4, content_type=content_type, youtube_video_id=yt_vid,
        status=upload_status, channel_tz=profile["timezone"], now_utc=now_utc,
    )
    return {
        "ok": True, "status": upload_status, "channel_key": ch_key, "content_type": content_type,
        "job_id": job_id, "strategy": strategy, "source_id": cand["source_id"], "lineage_key": cand["lineage_key"],
        "output_path": str(out_mp4), "output_video_sha256": out_sha, "title": title, "description": description,
        "youtube_chapters": yt_chapters, "youtube_video_id": yt_vid, "slot_preview": slot_preview,
        "scheduled_receipt": scheduled_receipt, "social_announcement": social_receipt, "receipt": receipt,
    }


def run_daily_feeder_cycle(
    *,
    role: str = "shorts",
    browser: Optional[str] = None,
    upload_to_studio: bool = False,
    acquire_missing_pc_video: Optional[bool] = None,
    schedule_on_studio: Optional[bool] = None,
    announce_on_social: Optional[bool] = None,
    policy: Optional[Mapping[str, Any]] = None,
    ledger: Optional[DailyFeederLedger] = None,
    should_stop: Optional[Callable[[], bool]] = None,
    uploader_fn: Optional[Callable[..., Any]] = None,
    scheduler_fn: Optional[Callable[..., Any]] = None,
    social_announcer_fn: Optional[Callable[..., Any]] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Evaluate WSP 15 spool across registered channels and mint 1 daily video per eligible channel."""
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channels_readonly

    norm_browser = str(browser or "").strip().lower()
    eff_acquire = (
        acquire_missing_pc_video
        if isinstance(acquire_missing_pc_video, bool)
        else (upload_to_studio and os.getenv("YT_VIDEO_LAB_ACQUIRE_PC_VIDEO", "true").strip().lower() in ("1", "true", "yes"))
    )
    led = ledger or DailyFeederLedger()
    eff_mode = feeder_runtime_mode()
    cycle_mode: bool | str = eff_mode if eff_mode != "off" else "auto"
    roster_channels = list(get_channels_readonly(role=role) or ())
    if upload_to_studio and uploader_fn is None:
        try:
            pol_obj = dict(policy) if isinstance(policy, Mapping) else load_feeder_policy()
            defs = pol_obj.get("defaults") or {}
            load_or_refresh_live_streams_catalog(
                channels=roster_channels, allow_network=True,
                excluded_source_ids=tuple(defs.get("excluded_source_ids") or ()),
                min_duration_sec=float(defs.get("min_live_duration_sec") or 600.0),
            )
        except Exception as cat_exc:
            logger.debug("[VIDEO-LAB] Live catalog refresh skipped: %s", cat_exc)
    results: Dict[str, Any] = {}
    for ch in roster_channels:
        if not isinstance(ch, dict) or not ch.get("key"):
            continue
        if norm_browser in {"chrome", "edge"}:
            if resolve_channel_browser(ch) != norm_browser:
                continue
        key = str(ch["key"]).strip().lower()
        if callable(should_stop) and should_stop():
            results[key] = {"status": "deferred_stop_or_live"}
            break
        ev = evaluate_channel_wsp15_spool_with_daily_feeder(
            ch, video_lab_enabled=cycle_mode, feeder_policy=policy, feeder_ledger=led,
        )
        mint_tasks = [t for t in (ev.get("wsp15_queue") or ()) if t.get("stage") == "video_lab_daily_mint"]
        if not mint_tasks:
            results[key] = {"status": "skipped_not_eligible", "next_stage": (ev.get("wsp15_next_action") or {}).get("stage")}
            continue
        dyn_ct = str(((mint_tasks[0].get("candidate_preview") or {}).get("content_type")) or "").strip().lower() or None
        try:
            results[key] = execute_daily_channel_mint(
                ch, policy=policy, ledger=led, content_type_override=dyn_ct, acquire_missing_pc_video=eff_acquire,
                upload_to_studio=upload_to_studio, schedule_on_studio=schedule_on_studio,
                announce_on_social=announce_on_social, should_stop=should_stop, uploader_fn=uploader_fn,
                scheduler_fn=scheduler_fn, social_announcer_fn=social_announcer_fn, now_utc=now_utc,
            )
        except Exception as exc:
            prof = resolve_channel_feeder_profile(ch, policy=policy)
            brk = led.record_failure(
                key, error=f"{type(exc).__name__}:{exc}",
                base_backoff_sec=prof["failure_backoff_base_sec"],
                channel_tz=prof["timezone"], now_utc=now_utc,
            )
            logger.warning("[VIDEO-LAB] Daily feeder failed for %s (backoff until %s): %s", key, brk["cooldown_until_ts"], exc)
            results[key] = {"ok": False, "status": "mint_or_upload_failed", "channel_key": key, "error": f"{type(exc).__name__}:{exc}", "breaker": brk}
    return {"ok": True, "browser": norm_browser or None, "governor_mode": cycle_mode, "channels": results}


def _cli_main() -> int:
    import argparse, json
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key

    p = argparse.ArgumentParser(description="Bounded Video Lab daily channel feeder worker")
    p.add_argument("--channel-key")
    p.add_argument("--cycle", action="store_true")
    p.add_argument("--browser", choices=("chrome", "edge"))
    for fl in ("--acquire-missing-pc-video", "--upload-to-studio", "--schedule-on-studio", "--announce-social"):
        p.add_argument(fl, action="store_true")
    a = p.parse_args()
    sch_f, ann_f, acq_f = (True if a.schedule_on_studio else None), (True if a.announce_social else None), (True if a.acquire_missing_pc_video else None)
    if a.cycle:
        res = run_daily_feeder_cycle(browser=a.browser, upload_to_studio=bool(a.upload_to_studio), acquire_missing_pc_video=acq_f, schedule_on_studio=sch_f, announce_on_social=ann_f)
    elif a.channel_key:
        res = execute_daily_channel_mint(get_channel_by_key(a.channel_key) or {"key": a.channel_key}, acquire_missing_pc_video=bool(a.acquire_missing_pc_video), upload_to_studio=bool(a.upload_to_studio), schedule_on_studio=sch_f, announce_on_social=ann_f)
    else:
        p.error("Specify --channel-key <key> or --cycle")
        return 2
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main())
