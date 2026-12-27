# -*- coding: utf-8 -*-
"""Multi-Channel LIVE-to-Mashup Selection, Dual-Pipe Pivot & Chronicle Renderer (YT-DAE-S18).

Connects ``live_stream_harvester`` completed LIVEs, channel-appropriate topic/exclusion
guards, dual-pipe ``upload`` <-> ``short`` deficit auto-pivoting, and multi-LIVE
``condense_multi_source_chronicle`` documentary assembly into Video Creation Lab.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import tempfile
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from modules.communication.headless_video_orchestrator.src import (
    ChronicleSourceSpec,
    build_digestion_candidates_from_index,
    check_duplicate_delivery,
    condense_multi_source_chronicle,
    load_or_refresh_live_streams_catalog,
    probe_media_artifact,
)
from modules.communication.headless_video_orchestrator.src.condensed_stage_renderer import (
    DEFAULT_SIGNAL_KEYWORDS,
)
from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    run_media_cmd,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
_VID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)
_SEC_SUFFIX_RE = re.compile(r"_(\d+)_(\d+)\.mp4$", re.IGNORECASE)


def load_mall_catalog_by_lane(catalog_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    if not catalog_path.is_file():
        return {}
    try:
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: Dict[str, List[Dict[str, Any]]] = {}
    for lane in (raw if isinstance(raw, list) else ()):
        if isinstance(lane, dict) and lane.get("foundup_id") and isinstance(lane.get("videos"), list):
            out[str(lane["foundup_id"]).strip().lower()] = [
                v for v in lane["videos"] if isinstance(v, dict) and _VID_RE.fullmatch(str(v.get("video_id") or ""))
            ]
    return out


def candidate_windows_for_video(
    vid: str,
    title: str,
    duration_sec: float,
    index_doc: Optional[Mapping[str, Any]],
    target_dur: float,
    *,
    content_type: str = "short",
    upload_window_span_sec: float = 600.0,
) -> List[Tuple[float, float, str]]:
    eff_total = max(target_dur, float(duration_sec or 180.0))
    if content_type == "upload":
        win_span = max(90.0, float(upload_window_span_sec or 600.0))
        if eff_total <= win_span * 1.25:
            return [(0.0, round(eff_total, 3), title or f"0102 Archive Mashup {vid}")]
        wins_up: List[Tuple[float, float, str]] = []
        if isinstance(index_doc, Mapping):
            try:
                dig = build_digestion_candidates_from_index(
                    index_doc, source_video_id=vid, total_duration_sec=eff_total, short_target_sec=min(60.0, target_dur)
                )
                for act in (dig.get("longform_acts") or dig.get("short_candidates") or ()):
                    st_a = max(0.0, float(act["start_sec"]))
                    end_a = min(eff_total, max(float(act["end_sec"]), st_a + win_span))
                    if end_a - st_a >= 45.0:
                        wins_up.append((round(st_a, 3), round(end_a, 3), str(act.get("topic") or title)))
            except Exception:
                pass
        cursor, part_num = 0.0, 1
        while cursor + 60.0 < eff_total:
            w_end = round(min(eff_total, cursor + win_span), 3)
            wins_up.append((round(cursor, 3), w_end, title if part_num == 1 else f"{title} (Part {part_num})"))
            cursor, part_num = w_end, part_num + 1
        return wins_up or [(0.0, round(min(eff_total, win_span), 3), title or f"0102 Archive Mashup {vid}")]

    if isinstance(index_doc, Mapping):
        try:
            dig = build_digestion_candidates_from_index(
                index_doc, source_video_id=vid, total_duration_sec=eff_total, short_target_sec=target_dur
            )
            wins = [
                (float(c["start_sec"]), float(c["end_sec"]), str(c.get("topic") or title))
                for c in (dig.get("short_candidates") or ())
                if float(c["end_sec"]) - float(c["start_sec"]) >= 8.0
            ]
            if wins:
                return wins
        except Exception:
            pass
    return [(0.0, round(min(eff_total, max(12.0, target_dur)), 3), title or f"Archive Cut {vid}")]


def resolve_or_acquire_candidate_media(
    cand: Mapping[str, Any],
    *,
    ch_key: str,
    cache_path: Optional[Path],
    acquire_missing_pc_video: bool,
    upload_to_studio: bool,
    stopping_fn: Any,
    should_stop: Any,
    acquire_fn: Any,
) -> Tuple[Optional[Path], List[Path], Optional[Dict[str, Any]]]:
    """Resolve local or acquired MP4 path(s) for single or multi-LIVE mashup candidates."""
    if str(cand["strategy"]) == "antifafm_song_catalog":
        return (None, [], None)
    eff_cache = cache_path or (REPO_ROOT / "memory" / "video_cache")
    items = list(cand.get("mashup_sources") or ()) if cand.get("is_multi_live_mashup") else [dict(cand)]
    paths: List[Path] = []
    for msrc in items:
        mp = Path(str(msrc["media_path"]))
        if not msrc.get("pc_media_ready"):
            if not acquire_missing_pc_video:
                return (
                    None,
                    [],
                    {
                        "ok": False,
                        "status": "deferred_awaiting_pc_cache",
                        "channel_key": ch_key,
                        "source_channel_key": msrc["source_channel_key"],
                        "source_id": msrc["source_id"],
                        "lineage_key": cand["lineage_key"],
                    },
                )
            if stopping_fn():
                return (None, [], {"ok": False, "status": "deferred_stop_or_live", "channel_key": ch_key})
            acq = acquire_fn(
                str(msrc["source_id"]),
                channel_key=str(msrc["source_channel_key"]),
                cache_dir=eff_cache,
                allow_studio_dom_export=upload_to_studio,
                should_stop=should_stop,
            )
            mp = Path(str(acq["media_path"]))
        paths.append(mp)
    return (paths[0], paths if cand.get("is_multi_live_mashup") else [], None)


def resolve_cached_media_for_video(cache_dir: Path, vid: str) -> Tuple[Path, bool, float]:
    """Locate ``<vid>.mp4`` or a pre-sliced ``<vid>_*_<start>_<end>.mp4`` cache file."""
    exact = cache_dir / f"{vid}.mp4"
    if exact.is_file() and exact.stat().st_size > 0:
        return (exact, True, 0.0)
    if cache_dir.is_dir():
        for alt in sorted(cache_dir.glob(f"{vid}_*.mp4")):
            if alt.is_file() and alt.stat().st_size > 0:
                m = _SEC_SUFFIX_RE.search(alt.name)
                offset = float(m.group(1)) if m else 0.0
                return (alt, True, offset)
    return (exact, False, 0.0)


def resolve_dynamic_content_type(
    profile: Mapping[str, Any],
    channel_entry: Mapping[str, Any],
    *,
    short_deficit: int,
    upload_deficit: int,
    content_type_override: Optional[str] = None,
) -> Tuple[str, int]:
    """Pick ``'upload'`` vs ``'short'`` dynamically based on channel deficits and supported types."""
    def_map = {"short": max(0, int(short_deficit)), "upload": max(0, int(upload_deficit))}
    if isinstance(content_type_override, str) and content_type_override.strip().lower() in {"short", "upload"}:
        ct = content_type_override.strip().lower()
        return (ct, def_map[ct])

    primary = str(profile.get("content_type") or "short").strip().lower()
    if primary not in {"short", "upload"}:
        primary = "short"
    raw_sup = profile.get("supported_content_types") or [primary]
    supported = [str(c).strip().lower() for c in raw_sup if str(c).strip().lower() in {"short", "upload"}] or [primary]

    reg_raw = channel_entry.get("content_types")
    if isinstance(reg_raw, Sequence) and not isinstance(reg_raw, (str, bytes)) and reg_raw:
        reg_set = {str(c).strip().lower() for c in reg_raw}
        filtered = [c for c in supported if c in reg_set]
        if filtered:
            supported = filtered

    if primary in supported and def_map[primary] > 0:
        return (primary, def_map[primary])
    for alt in supported:
        if def_map[alt] > 0:
            return (alt, def_map[alt])
    return (primary if primary in supported else supported[0], 0)


def resolve_live_catalog_path(
    *,
    live_catalog_path: Optional[str | Path] = None,
    index_root: Optional[Path] = None,
    video_cache_dir: Optional[Path] = None,
) -> Path:
    """Resolve ``live_streams_catalog.json`` hermetically inside ``tmp_path`` during tests."""
    if live_catalog_path is not None:
        return Path(live_catalog_path).resolve()
    if index_root is not None:
        return (Path(index_root).resolve().parent / "video_lab" / "live_streams_catalog.json")
    if video_cache_dir is not None:
        return (Path(video_cache_dir).resolve().parent / "video_lab" / "live_streams_catalog.json")
    return REPO_ROOT / "memory" / "video_lab" / "live_streams_catalog.json"


def collect_completed_live_pool(
    source_channels: Sequence[str],
    *,
    target_channel_key: str,
    idx_dir: Path,
    cache_dir: Path,
    live_catalog_path: Optional[str | Path],
    excluded_source_ids: Sequence[str],
    clean_title_fn: Any,
    seen_vids: set[Tuple[str, str]],
) -> List[Tuple[int, str, str, str, float, Optional[Dict[str, Any]], List[str]]]:
    """Load discovered completed LIVEs for ``source_channels`` without network side effects."""
    cat_p = resolve_live_catalog_path(
        live_catalog_path=live_catalog_path, index_root=idx_dir, video_cache_dir=cache_dir
    )
    if not cat_p.is_file():
        return []
    state = load_or_refresh_live_streams_catalog(
        catalog_path=cat_p,
        allow_network=False,
        excluded_source_ids=excluded_source_ids,
    )
    excluded = {str(x).strip() for x in (excluded_source_ids or ()) if str(x).strip()}
    out: List[Tuple[int, str, str, str, float, Optional[Dict[str, Any]], List[str]]] = []
    ch_map = state.get("channels") or {}
    for sc in source_channels:
        rows = ((ch_map.get(sc) or {}).get("lives")) or ()
        for rec in rows:
            if not isinstance(rec, Mapping):
                continue
            vid = str(rec.get("video_id") or "").strip()
            if not _VID_RE.fullmatch(vid) or vid in excluded or (sc, vid) in seen_vids:
                continue
            jf = idx_dir / sc / f"{vid}.json"
            idoc = None
            if jf.is_file():
                try:
                    loaded = json.loads(jf.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        idoc = loaded
                except (OSError, ValueError):
                    idoc = None
            vtitle = clean_title_fn(str(rec.get("title") or ""), idoc, vid)
            dur = float(rec.get("duration_sec") or (idoc or {}).get("duration_sec") or 1800.0)
            tier = (0 if sc == target_channel_key else 1) if idoc is not None else (1 if sc == target_channel_key else 2)
            seen_vids.add((sc, vid))
            out.append((tier, sc, vid, vtitle, dur, idoc, ["Live Broadcast"]))
    return out


def bundle_multi_live_mashup_candidate(
    scored_candidates: Sequence[Tuple[int, int, Dict[str, Any]]],
    *,
    profile: Mapping[str, Any],
    ledger: Any,
) -> Dict[str, Any]:
    """Bundle 2..N distinct LIVE/archive sources into a ``multi_live_chronicle`` mashup candidate."""
    primary = dict(scored_candidates[0][2])
    if primary.get("content_type") != "upload":
        return primary
    if str(profile.get("mashup_mode") or "").strip().lower() != "multi_live_chronicle":
        return primary
    max_src = max(1, min(4, int(profile.get("mashup_max_sources") or 1)))
    if max_src < 2:
        return primary

    want_ready = bool(primary.get("pc_media_ready"))
    selected: List[Dict[str, Any]] = [primary]
    seen_ids = {str(primary["source_id"])}
    for _r_flag, _score, cand in scored_candidates[1:]:
        if len(selected) >= max_src:
            break
        sid = str(cand.get("source_id") or "")
        if not sid or sid in seen_ids:
            continue
        if want_ready and not bool(cand.get("pc_media_ready")):
            continue
        selected.append(dict(cand))
        seen_ids.add(sid)

    if len(selected) < 2:
        return primary

    ch_key = str(profile["channel_key"])
    parts_tok = "+".join(
        f"{c['source_id']}:{int(round(float(c['start_sec'])))}-{int(round(float(c['end_sec'])))}"
        for c in selected
    )
    comp_lineage = f"mashup:{parts_tok}"
    if ledger.is_lineage_consumed(ch_key, comp_lineage):
        return primary

    merged_tags: List[str] = []
    for c in selected:
        for t in (c.get("topic_tags") or ()):
            if str(t) not in merged_tags:
                merged_tags.append(str(t))

    lead_titles = [str(c.get("title_seed") or c.get("source_title") or c["source_id"]).strip() for c in selected]
    mash_seed = f"{lead_titles[0][:46]} + {lead_titles[1][:34]}"
    primary["is_multi_live_mashup"] = True
    primary["lineage_key"] = comp_lineage
    primary["title_seed"] = mash_seed
    primary["topic_tags"] = merged_tags[:6]
    primary["pc_media_ready"] = all(bool(c.get("pc_media_ready")) for c in selected)
    primary["mashup_sources"] = [
        {
            "source_channel_key": c["source_channel_key"],
            "source_id": c["source_id"],
            "source_title": c.get("source_title") or c.get("title_seed") or c["source_id"],
            "title_seed": c.get("title_seed") or c.get("source_title") or c["source_id"],
            "media_path": c["media_path"],
            "caption_path": c.get("caption_path"),
            "pc_media_ready": bool(c.get("pc_media_ready")),
            "source_file_offset_sec": float(c.get("source_file_offset_sec") or 0.0),
            "start_sec": float(c["start_sec"]),
            "end_sec": float(c["end_sec"]),
            "lineage_key": c["lineage_key"],
        }
        for c in selected
    ]
    return primary


def render_multi_live_chronicle_upload(
    *,
    profile: Mapping[str, Any],
    candidate: Mapping[str, Any],
    job_id: str,
    out_mp4: Path,
    ledger: Any,
    resolved_media_paths: Sequence[Path],
    shift_json3_fn: Any,
) -> Dict[str, Any]:
    """Slice 2..N LIVE source windows and mash them via ``condense_multi_source_chronicle``."""
    ch_key = str(profile["channel_key"])
    sources_meta = list(candidate.get("mashup_sources") or ())
    if len(sources_meta) < 2 or len(resolved_media_paths) != len(sources_meta):
        raise ValueError("render_multi_live_chronicle_upload requires >=2 resolved mashup_sources")

    total_target = max(40.0, float(candidate.get("target_duration_sec") or profile.get("upload_target_duration_sec") or 240.0))
    per_part_target = max(18.0, round(total_target / len(sources_meta), 2))
    per_part_max = max(per_part_target + 35.0, round(per_part_target * 1.35, 2))
    strip_music = bool(candidate.get("strip_music", profile.get("strip_music", True)))
    sig_kws = tuple(profile.get("signal_keywords") or profile.get("topic_keywords") or DEFAULT_SIGNAL_KEYWORDS)
    archive_label = str(profile.get("archive_label") or f"{ch_key.upper()} First-Party Live Archive")

    with tempfile.TemporaryDirectory(prefix="videolab-multilive-", dir=out_mp4.parent) as tmp_str:
        tmp_dir = Path(tmp_str)
        specs: List[ChronicleSourceSpec] = []
        for idx, (smeta, src_mp4) in enumerate(zip(sources_meta, resolved_media_paths), start=1):
            probe = probe_media_artifact(src_mp4)
            full_dur = float(probe["container_duration_sec"])
            file_off = float(smeta.get("source_file_offset_sec") or 0.0)
            req_st = max(0.0, float(smeta.get("start_sec") or 0.0) - file_off)
            req_end = max(req_st + 12.0, float(smeta.get("end_sec") or full_dur) - file_off)
            st_s = min(req_st, max(0.0, full_dur - 10.0))
            win_end = min(full_dur, max(st_s + 10.0, req_end))

            work_mp4 = src_mp4
            work_cap = smeta.get("caption_path")
            eff_vod_offset = round(file_off + st_s, 3)
            if (win_end - st_s) < full_dur * 0.90 and full_dur > 180.0:
                sliced = tmp_dir / f"part_{idx:02d}_{smeta['source_id']}.mp4"
                run_media_cmd(
                    [
                        "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{st_s:.3f}", "-t", f"{max(10.0, win_end - st_s):.3f}",
                        "-i", str(src_mp4), "-c", "copy", "-movflags", "+faststart",
                        str(sliced),
                    ],
                    timeout=180,
                )
                work_mp4 = sliced
                work_cap_p = shift_json3_fn(
                    str(work_cap) if work_cap else None,
                    eff_vod_offset,
                    file_off + win_end,
                    tmp_dir / f"part_{idx:02d}.en.json3",
                )
                work_cap = str(work_cap_p) if work_cap_p else None
                eff_cap_offset = 0.0
            else:
                eff_cap_offset = file_off

            specs.append(
                ChronicleSourceSpec(
                    video_id=str(smeta["source_id"]),
                    media_path=str(work_mp4),
                    caption_path=str(work_cap) if work_cap else None,
                    part_label=f"PART {idx}  •  LIVE ARCHIVE",
                    part_title=str(smeta.get("title_seed") or smeta.get("source_title") or smeta["source_id"])[:72],
                    part_subtitle=f"Source broadcast: youtube.com/watch?v={smeta['source_id']}",
                    source_offset_sec=eff_cap_offset if work_cap and eff_cap_offset > 0 else eff_vod_offset,
                    full_raw_duration_sec=max(full_dur + file_off, win_end + file_off),
                    strip_music=strip_music,
                    target_duration_sec=per_part_target,
                    max_duration_sec=per_part_max,
                    rights_state="RIGHTS_VERIFIED",
                )
            )

        prov = condense_multi_source_chronicle(
            specs,
            out_mp4,
            job_id=job_id,
            target_channel_key=ch_key,
            chronicle_title=str(candidate.get("title_seed") or f"{ch_key.upper()} Live Mashup"),
            source_archive_label=archive_label,
            signal_keywords=sig_kws,
        )

    out_sha = str(prov["output_video_sha256"])
    dedup = check_duplicate_delivery(out_sha, ledger.known_output_sha256s())
    if not dedup["allow_upload"]:
        out_mp4.unlink(missing_ok=True)
        raise FileExistsError(f"Duplicate rendered chronicle SHA256 refused: {out_sha}")
    return {
        "output_video_sha256": out_sha,
        "youtube_chapters": str(prov.get("youtube_chapters") or ""),
        "provenance": prov,
    }
