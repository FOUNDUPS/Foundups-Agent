# -*- coding: utf-8 -*-
"""YouTube DAE WSP 15 Goal-Gated Daily Content Feeder (``video_lab_daily_mint`` — S09B).

Integrates ``headless_video_orchestrator`` (AntifaFM ~300-song LEGO/clip MV factory +
archive/livestream Shorts assembler) and ``studio_dom_uploader`` into the YouTube DAE
WSP 15 spooler with 1/day per-channel caps, lineage deduplication, and fail-closed safety.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from modules.communication.headless_video_orchestrator.src import (
    AntifaFMSongRotationLedger,
    EditorialSegmentSpec,
    EndCardSpec,
    acquire_owned_livestream,
    assemble_editorial_short,
    check_duplicate_delivery,
    extract_verbatim_cues_from_video_index,
    plan_daily_digestion_schedule,
    probe_media_artifact,
    render_antifafm_music_video,
)
from modules.communication.livechat.src.automation_gates import stop_active

from .cutaway_clip_classifier import CutawayClipsInventory, load_cutaway_policy
from .index_weave import extract_winning_channel_hashtags
from .studio_dom_uploader import upload_video_via_studio_dom
from .video_lab_feeder_policy import (
    REPO_ROOT,
    DailyFeederLedger,
    discover_channel_mint_candidate,
    resolve_channel_feeder_profile,
)

DEFAULT_STAGING_DIR = REPO_ROOT / "memory" / "video_lab" / "daily_staged"


def feeder_runtime_enabled(override: Optional[bool] = None) -> bool:
    """Master runtime switch for DAE daily content minting (default off in offline runs)."""
    if isinstance(override, bool):
        return override
    return os.getenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "false").strip().lower() in ("1", "true", "yes")


def _sanitize_studio_text(value: str) -> str:
    return re.sub(r"[<>]", "", value or "").strip()


def _compose_mint_metadata(
    profile: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    index_root: Optional[Path] = None,
) -> Tuple[str, str]:
    ch_key = str(profile["channel_key"])
    strategy = str(candidate["strategy"])
    default_tag = str(profile.get("default_hashtag") or f"#{ch_key}").strip()
    winning_tags = extract_winning_channel_hashtags(ch_key, base_dir=index_root, max_tags=3) if index_root else []
    topic_tags = [
        "#" + re.sub(r"[^A-Za-z0-9]", "", str(t).title())
        for t in (candidate.get("topic_tags") or ())
        if re.sub(r"[^A-Za-z0-9]", "", str(t))
    ]
    tags: List[str] = []
    for tag in [default_tag, *winning_tags, *topic_tags, "#Shorts"]:
        clean_t = _sanitize_studio_text(tag)
        if clean_t.startswith("#") and len(clean_t) > 2 and clean_t.lower() not in {x.lower() for x in tags}:
            tags.append(clean_t)
        if len(tags) >= 6:
            break

    raw_seed = _sanitize_studio_text(str(candidate.get("title_seed") or "Highlight"))
    if strategy == "antifafm_song_catalog":
        title = f"{raw_seed} | antifaFM LEGO Session"[:96]
        brand_url = str(profile.get("brand_url") or "https://antifaFM.com")
        desc = (
            f"{raw_seed} — original rights-verified radio cut from {brand_url}.\n\n"
            f"Listen 24/7 at {brand_url}\n\n"
            + " ".join(tags)
        )
    else:
        src_id = str(candidate["source_id"])
        src_title = _sanitize_studio_text(str(candidate.get("source_title") or raw_seed))
        prefix = "EDUIT / FoundUps: " if any("eduit" in t.lower() or "esingularity" in t.lower() for t in (candidate.get("topic_tags") or ())) else ""
        title = f"{prefix}{raw_seed}"[:96]
        if len(title) < 12:
            title = f"{src_title[:78]} | Highlight"
        desc = (
            f"{raw_seed}\n\n"
            f"Condensed from original broadcast \"{src_title}\": https://www.youtube.com/watch?v={src_id}\n\n"
            + " ".join(tags)
        )
    return (_sanitize_studio_text(title)[:98], _sanitize_studio_text(desc)[:4800])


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
    song_data_root: Optional[Path] = None,
    song_rotation_ledger_path: Optional[Path] = None,
    now_utc: Optional[datetime] = None,
    feeder_enabled_override: Optional[bool] = None,
) -> Optional[Dict[str, Any]]:
    """Return WSP 15 ``video_lab_daily_mint`` task dict when eligible, else ``None``."""
    from .dae_vitals import score_wsp15

    if not feeder_runtime_enabled(feeder_enabled_override):
        return None
    profile = resolve_channel_feeder_profile(channel_entry, policy=policy)
    if not profile["enabled"]:
        return None

    led = ledger or DailyFeederLedger()
    allowed, minted_today, day_key = led.can_mint_today(
        profile["channel_key"],
        max_per_day=profile["max_per_day"],
        channel_tz=profile["timezone"],
        now_utc=now_utc,
    )
    if not allowed:
        return None

    cand = discover_channel_mint_candidate(
        channel_entry,
        policy=policy,
        ledger=led,
        index_root=index_root,
        video_cache_dir=video_cache_dir,
        catalog_path=catalog_path,
        song_data_root=song_data_root,
        song_rotation_ledger_path=song_rotation_ledger_path,
    )
    if cand is None:
        return None

    min_buf = int(profile.get("min_unlisted_buffer", 3))
    unlisted_starved = bool(unlisted_known and unlisted_count < min_buf and total_pipe_deficit > 0)
    wsp15 = score_wsp15(3, 5, 4, 4) if unlisted_starved else score_wsp15(3, 3, 3, 3)
    trigger = "unlisted_buffer_depleted" if unlisted_starved else "daily_goal_gated_mint"

    return {
        "stage": "video_lab_daily_mint",
        "question": "Has today's fresh Video Lab daily content been minted for this channel?",
        "skill": "headless_video_orchestrator",
        "trigger": trigger,
        "day_key": day_key,
        "minted_today": minted_today,
        "candidate_preview": {
            "strategy": cand["strategy"],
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
    now_ts = float(base.get("evaluated_at_ts") or datetime.now(timezone.utc).timestamp())

    feeder_task = evaluate_daily_feeder_wsp15_task(
        channel_entry,
        unlisted_known=unlisted_known,
        unlisted_count=unlisted_count,
        total_pipe_deficit=short_def + upload_def,
        policy=feeder_policy,
        ledger=feeder_ledger,
        index_root=spool_kwargs.get("index_root"),
        video_cache_dir=video_cache_dir,
        catalog_path=catalog_path,
        song_data_root=song_data_root,
        song_rotation_ledger_path=song_rotation_ledger_path,
        now_utc=datetime.fromtimestamp(now_ts, tz=timezone.utc),
        feeder_enabled_override=video_lab_enabled,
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
    song_data_root: Optional[str | Path] = None,
    song_rotation_ledger_path: Optional[str | Path] = None,
    scheduler_mem_dir: Optional[str | Path] = None,
    cutaway_inventory_path: Optional[str | Path] = None,
    use_cutaway_broll: bool = False,
    visual_clip_paths: Sequence[str | Path] = (),
    visual_rights_verified: bool = False,
    acquire_missing_pc_video: bool = False,
    upload_to_studio: bool = False,
    uploader_fn: Optional[Callable[..., Any]] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Render (and optionally Unlisted-upload via Studio DOM) 1 daily video for ``channel_entry``."""
    if stop_active("global"):
        return {"ok": False, "status": "blocked_stop_active"}

    profile = resolve_channel_feeder_profile(channel_entry, policy=policy)
    ch_key = profile["channel_key"]
    if not profile["enabled"]:
        return {"ok": False, "status": "disabled_by_policy", "channel_key": ch_key, "reason": profile.get("reason")}

    led = ledger or DailyFeederLedger()
    allowed, minted_today, day_key = led.can_mint_today(
        ch_key, max_per_day=profile["max_per_day"], channel_tz=profile["timezone"], now_utc=now_utc
    )
    if not allowed:
        return {"ok": True, "status": "daily_quota_reached", "channel_key": ch_key, "day_key": day_key, "minted_today": minted_today}

    idx_path = Path(index_root) if index_root is not None else None
    cache_path = Path(video_cache_dir) if video_cache_dir is not None else None
    cand = discover_channel_mint_candidate(
        channel_entry, policy=policy, ledger=led, index_root=idx_path, video_cache_dir=cache_path,
        catalog_path=catalog_path, song_data_root=song_data_root,
        song_rotation_ledger_path=song_rotation_ledger_path, cutaway_inventory_path=cutaway_inventory_path,
    )
    if cand is None:
        return {"ok": False, "status": "no_unconsumed_candidate", "channel_key": ch_key}

    digest_tok = hashlib.sha256(f"{ch_key}|{day_key}|{cand['lineage_key']}".encode("utf-8")).hexdigest()[:10]
    job_id = f"{day_key.replace('-', '')}__{ch_key}__{digest_tok}"
    out_root = Path(staging_dir or DEFAULT_STAGING_DIR).resolve() / ch_key
    out_root.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_root / f"{job_id}.mp4"
    if out_mp4.exists():
        out_mp4.unlink()

    strategy = str(cand["strategy"])
    if strategy == "antifafm_song_catalog":
        song = cand["song_record"]
        eff_clips = list(visual_clip_paths)
        eff_verified = bool(visual_rights_verified)
        if not eff_clips and (use_cutaway_broll or profile.get("default_visual_mode") == "clip_montage"):
            cut_pol = load_cutaway_policy(policy)
            eff_clips = CutawayClipsInventory(cutaway_inventory_path or cut_pol["inventory_path"]).select_cutaway_media_paths(
                video_cache_dir=cache_path, topic_hints=cand.get("topic_tags") or (), max_clips=3
            )
            eff_verified = bool(eff_clips)
        v_mode = "clip_montage" if (eff_clips and eff_verified) else "lego_stepped"
        prov = render_antifafm_music_video(
            song, out_mp4, visual_mode=v_mode, orientation="portrait",
            visual_clip_paths=eff_clips, visual_rights_verified=eff_verified,
            max_duration_sec=float(cand["end_sec"]), stepped_fps=8,
        )
        out_sha = str(prov["output_video_sha256"])
        dedup = check_duplicate_delivery(out_sha, led.known_output_sha256s())
        if not dedup["allow_upload"]:
            out_mp4.unlink(missing_ok=True)
            raise FileExistsError(f"Duplicate rendered video SHA256 refused: {out_sha}")
        AntifaFMSongRotationLedger(song_rotation_ledger_path).record_production(
            song_id=song.song_id,
            format_kind="clip_short" if v_mode == "clip_montage" else "lego_short",
            output_video_sha256=out_sha,
            output_path=out_mp4,
        )
    else:
        media_p = Path(str(cand["media_path"]))
        if not cand["pc_media_ready"]:
            if not acquire_missing_pc_video:
                return {
                    "ok": False,
                    "status": "deferred_awaiting_pc_cache",
                    "channel_key": ch_key,
                    "source_channel_key": cand["source_channel_key"],
                    "source_id": cand["source_id"],
                    "lineage_key": cand["lineage_key"],
                }
            acq = acquire_owned_livestream(
                str(cand["source_id"]),
                channel_key=str(cand["source_channel_key"]),
                cache_dir=cache_path or (REPO_ROOT / "memory" / "video_cache"),
            )
            media_p = Path(str(acq["media_path"]))

        probe = probe_media_artifact(media_p)
        full_dur = float(probe["container_duration_sec"])
        st_s = max(0.0, min(float(cand["start_sec"]), max(0.0, full_dur - 5.0)))
        end_s = min(full_dur, max(st_s + 4.0, min(float(cand["end_sec"]), st_s + 56.0)))
        idoc = cand.get("index_doc")
        cues = extract_verbatim_cues_from_video_index(idoc, clip_start_sec=st_s, clip_end_sec=end_s) if isinstance(idoc, Mapping) else []
        seg = EditorialSegmentSpec(
            source_path=str(media_p),
            start_sec=round(st_s, 3),
            end_sec=round(end_s, 3),
            header_left=ch_key.upper(),
            header_right=f"SRC {cand['source_id'][:6]}",
            credit_line=f"Source: youtu.be/{cand['source_id']}",
        )
        end_card = EndCardSpec(
            duration_sec=3.0,
            badge_left=ch_key.upper(),
            badge_right="0102 ARCHIVE",
            eyebrow="FULL BROADCAST LINK IN DESCRIPTION",
            headline=str(cand["title_seed"])[:68],
            provenance_subline=f"Original recording: youtube.com/watch?v={cand['source_id']}",
            credit_line="FoundUps Video Lab • Verbatim Archive Cut",
        )
        prov = assemble_editorial_short(
            job_id=job_id,
            target_channel_key=ch_key,
            segments=[seg],
            captions=cues,
            output_path=out_mp4,
            made_for_kids=False,
            contains_synthetic_media=False,
            end_card=end_card,
        )
        out_sha = str(prov["output_video_sha256"])
        dedup = check_duplicate_delivery(out_sha, led.known_output_sha256s())
        if not dedup["allow_upload"]:
            out_mp4.unlink(missing_ok=True)
            raise FileExistsError(f"Duplicate rendered video SHA256 refused: {out_sha}")

    title, description = _compose_mint_metadata(profile, cand, index_root=idx_path)
    slot_preview = None
    if re.fullmatch(r"UC[\w-]{22}", profile["channel_id"], re.ASCII):
        try:
            slot_preview = plan_daily_digestion_schedule(
                channel_id=profile["channel_id"],
                candidates=[{"job_id": job_id, "format": cand["content_type"], "source_video_id": cand["source_id"], "output_video_sha256": out_sha}],
                channel_tz=profile["timezone"],
                content_type=str(cand["content_type"]),
                max_per_day=1,
                tracker_storage_dir=scheduler_mem_dir,
            )
        except Exception:
            slot_preview = None

    yt_vid: Optional[str] = None
    upload_status = "staged_local"
    if upload_to_studio:
        up_fn = uploader_fn or upload_video_via_studio_dom
        up_res = up_fn(
            channel_key=ch_key,
            video_path=out_mp4,
            title=title,
            description=description,
            made_for_kids=False,
            visibility="unlisted",
            content_type=str(cand["content_type"]),
            allow_public=False,
        )
        yt_vid = getattr(up_res, "video_id", None) if not isinstance(up_res, Mapping) else up_res.get("video_id")
        upload_status = "uploaded_unlisted"

    receipt = led.record_mint(
        ch_key,
        lineage_key=cand["lineage_key"],
        job_id=job_id,
        strategy=strategy,
        source_id=str(cand["source_id"]),
        output_video_sha256=out_sha,
        output_path=out_mp4,
        content_type=str(cand["content_type"]),
        youtube_video_id=yt_vid,
        status=upload_status,
        channel_tz=profile["timezone"],
        now_utc=now_utc,
    )
    return {
        "ok": True,
        "status": upload_status,
        "channel_key": ch_key,
        "job_id": job_id,
        "strategy": strategy,
        "source_id": cand["source_id"],
        "lineage_key": cand["lineage_key"],
        "output_path": str(out_mp4),
        "output_video_sha256": out_sha,
        "title": title,
        "description": description,
        "youtube_video_id": yt_vid,
        "slot_preview": slot_preview,
        "receipt": receipt,
    }


def run_daily_feeder_cycle(
    *,
    role: str = "shorts",
    upload_to_studio: bool = False,
    policy: Optional[Mapping[str, Any]] = None,
    ledger: Optional[DailyFeederLedger] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Evaluate WSP 15 spool across registered channels and mint 1 daily video per eligible channel."""
    from modules.infrastructure.shared_utilities.youtube_channel_registry import (
        get_channels_readonly,
    )

    results: Dict[str, Any] = {}
    for ch in get_channels_readonly(role=role):
        if not isinstance(ch, dict) or not ch.get("key"):
            continue
        key = str(ch["key"]).strip().lower()
        ev = evaluate_channel_wsp15_spool_with_daily_feeder(
            ch,
            video_lab_enabled=True,
            feeder_policy=policy,
            feeder_ledger=ledger,
        )
        has_mint = any(t.get("stage") == "video_lab_daily_mint" for t in (ev.get("wsp15_queue") or ()))
        if not has_mint:
            results[key] = {"status": "skipped_not_eligible", "next_stage": (ev.get("wsp15_next_action") or {}).get("stage")}
            continue
        results[key] = execute_daily_channel_mint(
            ch, policy=policy, ledger=ledger, upload_to_studio=upload_to_studio, now_utc=now_utc
        )
    return {"ok": True, "channels": results}


def _cli_main() -> int:
    import argparse
    import json
    from modules.infrastructure.shared_utilities.youtube_channel_registry import (
        get_channel_by_key,
    )

    parser = argparse.ArgumentParser(description="Bounded Video Lab daily channel feeder worker")
    parser.add_argument("--channel-key", help="Single channel key to mint")
    parser.add_argument("--cycle", action="store_true", help="Run daily feeder cycle across all registered channels")
    parser.add_argument("--upload-to-studio", action="store_true")
    args = parser.parse_args()
    if args.cycle:
        res = run_daily_feeder_cycle(upload_to_studio=bool(args.upload_to_studio))
    elif args.channel_key:
        entry = get_channel_by_key(args.channel_key) or {"key": args.channel_key}
        res = execute_daily_channel_mint(entry, upload_to_studio=bool(args.upload_to_studio))
    else:
        parser.error("Specify --channel-key <key> or --cycle")
        return 2
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main())
