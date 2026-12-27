# -*- coding: utf-8 -*-
"""Media renderer & metadata composer for Video Lab daily feeder (WSP 62 split — S11).

Supports both ``content_type == "short"`` (``9:16`` editorial Shorts & LEGO/clip music videos)
and ``content_type == "upload"`` (``16:9`` ``1280x720`` condensed multi-act ``0102`` mashup
Video Uploads with dead-space jump-cuts, music stripping, and ``0:00`` YouTube chapters).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from modules.communication.headless_video_orchestrator.src import (
    AntifaFMSongRotationLedger,
    EditorialSegmentSpec,
    EndCardSpec,
    JumpCutSpan,
    analyze_speech_and_dead_space,
    assemble_editorial_short,
    check_duplicate_delivery,
    extract_verbatim_cues_from_video_index,
    plan_condensed_acts,
    probe_media_artifact,
    render_antifafm_music_video,
    render_condensed_livestream,
)
from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    run_media_cmd,
)

from .cutaway_clip_classifier import CutawayClipsInventory, load_cutaway_policy
from .index_weave import extract_winning_channel_hashtags
from .video_lab_feeder_policy import DailyFeederLedger
from .video_lab_live_mashup import render_multi_live_chronicle_upload


_HIGHLIGHT_PREFIX_RE = re.compile(
    r"(?i)^highlights?\s+(?:\d{1,2}:\d{2}(?::\d{2})?\s*[-–—]\s*\d{1,2}:\d{2}(?::\d{2})?\s+from\s+|from\s+)",
)


def sanitize_studio_text(value: str) -> str:
    """Strip ``<`` and ``>`` prohibited by YouTube Studio metadata validators."""
    return re.sub(r"[<>]", "", value or "").strip()


def strip_highlight_placeholder(value: str, fallback: str = "Archive Cut") -> str:
    """Remove Studio auto-'Highlight ... from' prefixes and standalone 'Highlight' words."""
    cleaned = _HIGHLIGHT_PREFIX_RE.sub("", sanitize_studio_text(value)).strip(" -|–—:")
    cleaned = re.sub(r"(?i)\bhighlights?\b", "Cut", cleaned)
    cleaned = " ".join(cleaned.split()).strip(" -|–—:")
    return cleaned if len(cleaned) >= 4 else fallback


def check_free_disk_budget(target_path: Path, min_free_gb: float = 8.0) -> Tuple[bool, float]:
    """Verify free disk GiB on ``target_path`` meets ``min_free_gb`` floor before caching/rendering."""
    env_raw = os.getenv("YT_VIDEO_LAB_MIN_FREE_DISK_GB", "").strip()
    floor_gb = max(0.0, float(env_raw) if env_raw else float(min_free_gb))
    if floor_gb <= 0.0:
        return (True, 999.0)
    probe_dir = target_path if target_path.exists() else target_path.parent
    while not probe_dir.exists() and probe_dir.parent != probe_dir:
        probe_dir = probe_dir.parent
    free_gb = round(shutil.disk_usage(probe_dir).free / float(1024 ** 3), 2)
    return (free_gb >= floor_gb, free_gb)


def compose_mint_metadata(
    profile: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    index_root: Optional[Path] = None,
    youtube_chapters: str = "",
) -> Tuple[str, str]:
    """Compose channel-authentic YouTube title & description (omitting ``#Shorts`` on ``upload``)."""
    ch_key = str(profile["channel_key"])
    strategy = str(candidate["strategy"])
    content_type = str(candidate.get("content_type") or profile.get("content_type") or "short").lower()
    default_tag = str(profile.get("default_hashtag") or f"#{ch_key}").strip()
    winning_tags = extract_winning_channel_hashtags(ch_key, base_dir=index_root, max_tags=3) if index_root else []
    topic_tags = [
        "#" + re.sub(r"[^A-Za-z0-9]", "", str(t).title())
        for t in (candidate.get("topic_tags") or ())
        if re.sub(r"[^A-Za-z0-9]", "", str(t))
        and re.sub(r"[^A-Za-z0-9]", "", str(t)).lower() not in {"highlight", "highlights"}
    ]
    tail_tags = [] if content_type == "upload" else ["#Shorts"]
    tags: List[str] = []
    for tag in [default_tag, *winning_tags, *topic_tags, *tail_tags]:
        clean_t = sanitize_studio_text(tag)
        if clean_t.startswith("#") and len(clean_t) > 2 and clean_t.lower() not in {x.lower() for x in tags}:
            tags.append(clean_t)
        if len(tags) >= 6:
            break

    raw_seed = strip_highlight_placeholder(str(candidate.get("title_seed") or ""), fallback=f"{ch_key.upper()} Archive Cut")
    if strategy == "antifafm_song_catalog":
        suffix = "antifaFM Visual Session" if content_type == "upload" else "antifaFM LEGO Session"
        title = f"{raw_seed} | {suffix}"[:96]
        brand_url = str(profile.get("brand_url") or "https://antifaFM.com")
        desc = (
            f"{raw_seed} — original rights-verified radio cut from {brand_url}.\n\n"
            f"Listen 24/7 at {brand_url}\n\n"
            + " ".join(tags)
        )
        return (sanitize_studio_text(title)[:98], sanitize_studio_text(desc)[:4800])

    src_id = str(candidate["source_id"])
    src_title = strip_highlight_placeholder(str(candidate.get("source_title") or raw_seed), fallback=raw_seed)
    has_eduit = any("eduit" in str(t).lower() or "esingularity" in str(t).lower() for t in (candidate.get("topic_tags") or ()))
    mashup_sources = list(candidate.get("mashup_sources") or ())
    if content_type == "upload":
        prefix = "EDUIT / FoundUps: " if has_eduit else ""
        badge_map = {"undaodu": "0102 Archive Mashup", "foundups": "FoundUps 0102 Digest", "move2japan": "Move2Japan Live Mashup", "antifafm": "antifaFM Live Mashup"}
        badge = "0102 Digest" if has_eduit else badge_map.get(ch_key, f"{ch_key.upper()} Live Mashup")
        seeded = f"{prefix}{raw_seed}".strip()
        title = (f"{seeded} | {badge}" if badge.lower() not in seeded.lower() else seeded)[:96]
        if len(title) < 16:
            title = f"{prefix}{src_title[:62]} | {badge}"[:96]
        chapters_block = f"\n\nChapters:\n{youtube_chapters.strip()}" if youtube_chapters.strip().startswith("0:00") else ""
        if len(mashup_sources) >= 2:
            src_lines = "\n".join(
                f"- Part {i}: \"{strip_highlight_placeholder(str(s.get('source_title') or s['source_id']))}\" — https://www.youtube.com/watch?v={s['source_id']}"
                for i, s in enumerate(mashup_sources, start=1)
            )
            src_block = f"Source livestreams mashed in this chronicle:\n{src_lines}"
        else:
            src_block = f"Original full livestream \"{src_title}\": https://www.youtube.com/watch?v={src_id}"
        desc = (
            f"{raw_seed} — condensed multi-act live archive mashup with dead air stripped for direct digestion."
            f"{chapters_block}\n\n"
            f"{src_block}\n\n"
            + " ".join(tags)
        )
    else:
        prefix = "EDUIT / FoundUps: " if has_eduit else ""
        title = f"{prefix}{raw_seed}"[:96]
        if len(title) < 12:
            title = f"{src_title[:76]} | Archive Cut"
        desc = (
            f"{raw_seed}\n\n"
            f"Condensed from original broadcast \"{src_title}\": https://www.youtube.com/watch?v={src_id}\n\n"
            + " ".join(tags)
        )
    return (sanitize_studio_text(title)[:98], sanitize_studio_text(desc)[:4800])


def _shift_json3_window(caption_path: Optional[str], win_start: float, win_end: float, dst_json3: Path) -> Optional[Path]:
    """Slice & shift a JSON3 caption file into ``[0, win_end - win_start]`` for bounded window analysis."""
    if not caption_path:
        return None
    cp = Path(caption_path)
    if not cp.is_file() or cp.suffix.lower() != ".json3":
        return cp if (cp.is_file() and win_start <= 0.5) else None
    try:
        raw = json.loads(cp.read_text(encoding="utf-8"))
        events = []
        start_ms = int(round(win_start * 1000))
        end_ms = int(round(win_end * 1000))
        for ev in (raw.get("events") or ()):
            if not isinstance(ev, dict) or "tStartMs" not in ev:
                continue
            t0 = int(ev.get("tStartMs") or 0)
            dur = int(ev.get("dDurationMs") or 3000)
            if t0 + dur <= start_ms or t0 >= end_ms:
                continue
            shifted = dict(ev)
            shifted["tStartMs"] = max(0, t0 - start_ms)
            events.append(shifted)
        dst_json3.write_text(json.dumps({"events": events}, ensure_ascii=False), encoding="utf-8")
        return dst_json3
    except (OSError, ValueError):
        return None


def render_mint_candidate_media(
    *,
    profile: Mapping[str, Any],
    candidate: Mapping[str, Any],
    job_id: str,
    out_mp4: Path,
    ledger: DailyFeederLedger,
    media_path: Optional[Path] = None,
    mashup_media_paths: Sequence[Path] = (),
    video_cache_dir: Optional[Path] = None,
    song_rotation_ledger_path: Optional[str | Path] = None,
    cutaway_inventory_path: Optional[str | Path] = None,
    use_cutaway_broll: bool = False,
    visual_clip_paths: Sequence[str | Path] = (),
    visual_rights_verified: bool = False,
    policy: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Render candidate media (``9:16`` Short or ``16:9`` condensed Video Upload) and verify SHA-256 uniqueness."""
    ch_key = str(profile["channel_key"])
    strategy = str(candidate["strategy"])
    content_type = str(candidate.get("content_type") or "short").lower()

    if strategy == "antifafm_song_catalog":
        song = candidate["song_record"]
        eff_clips = list(visual_clip_paths)
        eff_verified = bool(visual_rights_verified)
        want_clips = use_cutaway_broll or candidate.get("visual_mode") == "clip_montage" or profile.get("default_visual_mode") == "clip_montage"
        if not eff_clips and want_clips:
            cut_pol = load_cutaway_policy(policy)
            eff_clips = CutawayClipsInventory(cutaway_inventory_path or cut_pol["inventory_path"]).select_cutaway_media_paths(
                video_cache_dir=video_cache_dir, topic_hints=candidate.get("topic_tags") or (), max_clips=3
            )
            eff_verified = bool(eff_clips)
        v_mode = "clip_montage" if (eff_clips and eff_verified) else "lego_stepped"
        orient = "landscape" if content_type == "upload" else "portrait"
        prov = render_antifafm_music_video(
            song, out_mp4, visual_mode=v_mode, orientation=orient,
            visual_clip_paths=eff_clips, visual_rights_verified=eff_verified,
            max_duration_sec=float(candidate["end_sec"]), stepped_fps=8,
        )
        out_sha = str(prov["output_video_sha256"])
        dedup = check_duplicate_delivery(out_sha, ledger.known_output_sha256s())
        if not dedup["allow_upload"]:
            out_mp4.unlink(missing_ok=True)
            raise FileExistsError(f"Duplicate rendered video SHA256 refused: {out_sha}")
        fmt_rec = (
            ("clip_landscape" if content_type == "upload" else "clip_short")
            if v_mode == "clip_montage"
            else ("lego_landscape" if content_type == "upload" else "lego_short")
        )
        AntifaFMSongRotationLedger(song_rotation_ledger_path).record_production(
            song_id=song.song_id, format_kind=fmt_rec, output_video_sha256=out_sha, output_path=out_mp4,
        )
        return {"output_video_sha256": out_sha, "youtube_chapters": "", "provenance": prov}

    if content_type == "upload" and candidate.get("is_multi_live_mashup") and len(mashup_media_paths) >= 2:
        return render_multi_live_chronicle_upload(
            profile=profile, candidate=candidate, job_id=job_id, out_mp4=out_mp4,
            ledger=ledger, resolved_media_paths=mashup_media_paths, shift_json3_fn=_shift_json3_window,
        )

    assert media_path is not None
    probe = probe_media_artifact(media_path)
    full_dur = float(probe["container_duration_sec"])

    if content_type == "upload":
        st_s = max(0.0, min(float(candidate.get("start_sec") or 0.0), max(0.0, full_dur - 12.0)))
        win_end = min(full_dur, max(st_s + 12.0, float(candidate.get("end_sec") or full_dur)))
        target_dur = max(20.0, float(candidate.get("target_duration_sec") or profile.get("upload_target_duration_sec") or 180.0))
        strip_music = bool(candidate.get("strip_music", profile.get("strip_music", True)))

        with tempfile.TemporaryDirectory(prefix="videolab-win-", dir=out_mp4.parent) as tmp_str:
            tmp_dir = Path(tmp_str)
            work_mp4 = media_path
            work_cap = candidate.get("caption_path")
            if (win_end - st_s) < full_dur * 0.90 and full_dur > 180.0:
                sliced_mp4 = tmp_dir / "source_window.mp4"
                run_media_cmd(
                    [
                        "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{st_s:.3f}", "-t", f"{max(12.0, win_end - st_s):.3f}",
                        "-i", str(media_path), "-c", "copy", "-movflags", "+faststart",
                        str(sliced_mp4),
                    ],
                    timeout=180,
                )
                work_mp4 = sliced_mp4
                work_cap = _shift_json3_window(
                    str(work_cap) if work_cap else None, st_s, win_end, tmp_dir / "window.en.json3"
                )

            w_probe = probe_media_artifact(work_mp4)
            w_dur = float(w_probe["container_duration_sec"])
            analysis = analyze_speech_and_dead_space(
                work_mp4,
                video_id=str(candidate["source_id"]),
                caption_path=work_cap,
                strip_music=strip_music,
            )
            spans = list(analysis.get("spans") or ())
            if not spans:
                fallback_end = round(min(w_dur, target_dur), 3)
                spans = [
                    JumpCutSpan(
                        start_sec=0.0,
                        end_sec=max(4.0, fallback_end),
                        rms=0.05,
                        peak_emphasis=False,
                        verbatim_quote=str(candidate.get("title_seed") or ""),
                    )
                ]
            sig_kws = tuple(profile.get("signal_keywords") or profile.get("topic_keywords") or ())
            plan_kw: Dict[str, Any] = {
                "min_act_speech_sec": min(8.0, max(3.0, w_dur * 0.2)),
                "target_total_sec": target_dur,
                "max_total_sec": max(target_dur + 60.0, target_dur * 1.35),
            }
            if sig_kws:
                plan_kw["signal_keywords"] = sig_kws
            plan = plan_condensed_acts(spans, **plan_kw)
            prov = render_condensed_livestream(
                work_mp4,
                plan,
                out_mp4,
                job_id=job_id,
                target_channel_key=ch_key,
                source_video_id=str(candidate["source_id"]),
                source_title=str(candidate.get("source_title") or candidate.get("title_seed") or ""),
                analysis_summary=analysis,
            )
        out_sha = str(prov["output_video_sha256"])
        dedup = check_duplicate_delivery(out_sha, ledger.known_output_sha256s())
        if not dedup["allow_upload"]:
            out_mp4.unlink(missing_ok=True)
            raise FileExistsError(f"Duplicate rendered video SHA256 refused: {out_sha}")
        return {
            "output_video_sha256": out_sha,
            "youtube_chapters": str(prov.get("youtube_chapters") or ""),
            "provenance": prov,
        }

    st_s = max(0.0, min(float(candidate["start_sec"]), max(0.0, full_dur - 5.0)))
    end_s = min(full_dur, max(st_s + 4.0, min(float(candidate["end_sec"]), st_s + 56.0)))
    idoc = candidate.get("index_doc")
    cues = extract_verbatim_cues_from_video_index(idoc, clip_start_sec=st_s, clip_end_sec=end_s) if isinstance(idoc, Mapping) else []
    seg = EditorialSegmentSpec(
        source_path=str(media_path),
        start_sec=round(st_s, 3),
        end_sec=round(end_s, 3),
        header_left=ch_key.upper(),
        header_right=f"SRC {candidate['source_id'][:6]}",
        credit_line=f"Source: youtu.be/{candidate['source_id']}",
    )
    end_card = EndCardSpec(
        duration_sec=3.0,
        badge_left=ch_key.upper(),
        badge_right="0102 ARCHIVE",
        eyebrow="FULL BROADCAST LINK IN DESCRIPTION",
        headline=str(candidate["title_seed"])[:68],
        provenance_subline=f"Original recording: youtube.com/watch?v={candidate['source_id']}",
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
    dedup = check_duplicate_delivery(out_sha, ledger.known_output_sha256s())
    if not dedup["allow_upload"]:
        out_mp4.unlink(missing_ok=True)
        raise FileExistsError(f"Duplicate rendered video SHA256 refused: {out_sha}")
    return {"output_video_sha256": out_sha, "youtube_chapters": "", "provenance": prov}
