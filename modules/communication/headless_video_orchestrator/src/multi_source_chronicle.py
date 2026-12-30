# -*- coding: utf-8 -*-
"""Multi-Source Condensed Chronicle Mashup Assembler (S07-TRILOGY).

Condenses 2..12 distinct historical livestreams/sections into a single 1280x720 16:9
documentary upload with Part divider cards, true full-VOD timecode offsets, per-source
music/dead-air stripping, excluded off-topic intervals, unified 0:00 YouTube chapters,
fail-closed rights_state propagation, and lossless per-chunk stitching (-14.0 LUFS).
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import textwrap
from typing import Any, Mapping, Optional, Sequence

from PIL import Image, ImageDraw

from .condensed_stage_renderer import (
    DEFAULT_SIGNAL_KEYWORDS,
    _draw_condensed_stage_overlay,
    _render_act_chunk,
    _rollup_chunks_for_stitch,
    plan_condensed_acts,
)
from .historical_emergence import format_chapter_timestamp
from .livestream_condenser import JumpCutSpan, analyze_speech_and_dead_space
from .media_signal_audit import (
    inspect_per_channel_sample_peaks,
    measure_ebur128_loudness_and_true_peak,
    probe_media_artifact,
    run_media_cmd,
)
from .video_lab_assembler import _load_font, stitch_multi_act_story


@dataclass(frozen=True)
class ChronicleSourceSpec:
    """Declarative specification for one source recording inside a multi-video chronicle."""

    video_id: str
    media_path: str
    caption_path: Optional[str] = None
    part_label: str = ""
    part_title: str = ""
    part_subtitle: str = ""
    source_offset_sec: float = 0.0
    full_raw_duration_sec: Optional[float] = None
    excluded_local_ranges: Sequence[tuple[float, float]] = ()
    strip_music: bool = True
    min_pause_cut_sec: float = 0.42
    breath_pad_sec: float = 0.09
    target_duration_sec: float = 450.0
    max_duration_sec: float = 560.0
    chapter_title_overrides: Optional[Mapping[int, str]] = None
    rights_state: str = "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY"


def _shift_json3_captions(caption_path: Path, offset_sec: float, out_path: Path) -> Optional[Path]:
    """Shift full-VOD JSON3 tStartMs timestamps by -offset_sec for sectioned downloads."""
    if not caption_path.is_file():
        return None
    if offset_sec <= 0.0:
        return caption_path
    raw = json.loads(caption_path.read_text(encoding="utf-8"))
    events = raw.get("events")
    if not isinstance(events, list):
        return caption_path
    off_ms = int(round(offset_sec * 1000.0))
    shifted: list[dict[str, Any]] = []
    for ev in events:
        if not isinstance(ev, Mapping):
            continue
        t_ms = int(ev.get("tStartMs") or 0)
        d_ms = int(ev.get("dDurationMs") or 3000)
        if (t_ms + d_ms) <= off_ms:
            continue
        new_ev = dict(ev)
        new_ev["tStartMs"] = max(0, t_ms - off_ms)
        shifted.append(new_ev)
    out_path.write_text(json.dumps({"events": shifted}, ensure_ascii=False), encoding="utf-8")
    return out_path


def _filter_excluded_spans(
    spans: Sequence[JumpCutSpan],
    excluded_ranges: Sequence[tuple[float, float]],
) -> list[JumpCutSpan]:
    if not excluded_ranges:
        return list(spans)
    kept: list[JumpCutSpan] = []
    for sp in spans:
        if any(sp.end_sec > r0 and sp.start_sec < r1 for r0, r1 in excluded_ranges):
            continue
        kept.append(sp)
    return kept


def _render_part_divider_mp4(
    out_mp4: Path,
    tmp_dir: Path,
    *,
    part_idx: int,
    part_label: str,
    part_title: str,
    part_subtitle: str,
    source_ref: str,
    duration_sec: float = 2.6,
) -> float:
    """Render a 1280x720 30fps H.264/AAC obsidian-and-gold Part Title Card."""
    img = Image.new("RGB", (2560, 1440), (11, 19, 27))
    draw = ImageDraw.Draw(img)
    f_eye = _load_font(42, bold=True)
    f_head = _load_font(76, bold=True)
    f_sub = _load_font(40, bold=False)
    f_ref = _load_font(34, bold=False)

    draw.rounded_rectangle([120, 108, 2440, 1332], radius=36, fill=(14, 24, 35), outline=(229, 154, 60), width=4)
    draw.text((200, 190), part_label.upper()[:64], font=f_eye, fill=(229, 154, 60))
    draw.line([(200, 268), (2360, 268)], fill=(229, 154, 60), width=4)

    y = 360
    for ln in textwrap.wrap(part_title.strip(), width=34)[:3]:
        draw.text((200, y), ln, font=f_head, fill=(246, 246, 240))
        y += 98
    if part_subtitle.strip():
        y += 32
        for ln in textwrap.wrap(part_subtitle.strip(), width=64)[:3]:
            draw.text((200, y), ln, font=f_sub, fill=(192, 206, 220))
            y += 58

    draw.line([(200, 1180), (2360, 1180)], fill=(58, 78, 98), width=3)
    draw.text((200, 1216), source_ref[:86], font=f_ref, fill=(168, 184, 200))

    png_path = tmp_dir / f"divider_p{part_idx:02d}.png"
    img.save(png_path, format="PNG")
    dur = round(max(1.2, float(duration_sec)), 3)
    fade_out_st = max(0.2, dur - 0.35)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-t", f"{dur:.3f}", "-i", str(png_path),
            "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "aevalsrc=0.0004*sin(2*PI*110*t):s=48000:c=stereo",
            "-vf", f"scale=1280:720:flags=lanczos,fps=30,format=yuv420p,fade=t=in:st=0:d=0.30,fade=t=out:st={fade_out_st:.3f}:d=0.30",
            "-af", "aformat=sample_fmts=fltp:channel_layouts=stereo",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
            str(out_mp4),
        ],
        timeout=90,
    )
    return float(probe_media_artifact(out_mp4)["container_duration_sec"])


def condense_multi_source_chronicle(
    sources: Sequence[ChronicleSourceSpec],
    output_path: str | Path,
    *,
    job_id: str,
    target_channel_key: str,
    chronicle_title: str,
    source_archive_label: Optional[str] = None,
    signal_keywords: Sequence[str] = DEFAULT_SIGNAL_KEYWORDS,
    divider_duration_sec: float = 2.6,
    max_spans_per_chunk: int = 12,
    dynamic_zoom: bool = True,
    target_lufs: float = -14.0,
) -> dict[str, Any]:
    """Condense and mash 2..12 source recordings into one 1280x720 16:9 chronicle upload."""
    if len(sources) < 2 or len(sources) > 12:
        raise ValueError("condense_multi_source_chronicle requires 2..12 ChronicleSourceSpec entries")
    if max_spans_per_chunk < 1:
        raise ValueError("max_spans_per_chunk must be >= 1")

    out_file = Path(output_path).resolve()
    if out_file.exists():
        raise FileExistsError(f"Refusing overwrite of chronicle output: {out_file}")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    all_rights_verified = all(s.rights_state == "RIGHTS_VERIFIED" for s in sources)
    eff_rights = "RIGHTS_VERIFIED" if all_rights_verified else "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY"

    with tempfile.TemporaryDirectory(prefix="videolab-chronicle-", dir=out_file.parent) as tmp_str:
        tmp = Path(tmp_str)
        prepared_parts: list[dict[str, Any]] = []
        for idx, spec in enumerate(sources, start=1):
            src_file = Path(spec.media_path).resolve()
            src_probe = probe_media_artifact(src_file)
            v_src = src_probe.get("video") or {}
            portrait = int(v_src.get("height") or 0) > int(v_src.get("width") or 0)
            eff_cap: Optional[Path] = None
            if spec.caption_path:
                eff_cap = _shift_json3_captions(
                    Path(spec.caption_path).resolve(),
                    spec.source_offset_sec,
                    tmp / f"shifted_cap_{idx:02d}.json3",
                )
            analysis = analyze_speech_and_dead_space(
                src_file,
                video_id=spec.video_id,
                caption_path=eff_cap,
                strip_music=spec.strip_music,
                min_pause_cut_sec=spec.min_pause_cut_sec,
                breath_pad_sec=spec.breath_pad_sec,
            )
            filtered_spans = _filter_excluded_spans(analysis["spans"], spec.excluded_local_ranges)
            plan = plan_condensed_acts(
                filtered_spans,
                target_total_sec=spec.target_duration_sec,
                max_total_sec=spec.max_duration_sec,
                signal_keywords=signal_keywords,
                chapter_title_overrides=spec.chapter_title_overrides,
            )
            prepared_parts.append(
                {
                    "part_number": idx,
                    "spec": spec,
                    "src_file": src_file,
                    "src_probe": src_probe,
                    "portrait": portrait,
                    "analysis": analysis,
                    "plan": plan,
                }
            )

        total_global_acts = sum(int(p["plan"]["act_count"]) for p in prepared_parts)
        chunk_mp4s: list[Path] = []
        chapters: list[str] = []
        part_receipts: list[dict[str, Any]] = []
        timeline_cursor = 0.0
        global_act_num = 0

        for part in prepared_parts:
            p_idx = int(part["part_number"])
            spec: ChronicleSourceSpec = part["spec"]
            plan = part["plan"]
            part_label = spec.part_label or f"PART {p_idx}"
            part_title = spec.part_title or f"Archive Recording {spec.video_id}"
            part_start = round(timeline_cursor, 3)

            archive_badge = (source_archive_label or f"{target_channel_key.upper()} First-Party Live Archive").strip()
            div_mp4 = tmp / f"p{p_idx:02d}_divider.mp4"
            div_dur = _render_part_divider_mp4(
                div_mp4,
                tmp,
                part_idx=p_idx,
                part_label=part_label,
                part_title=part_title,
                part_subtitle=spec.part_subtitle,
                source_ref=f"{archive_badge}  •  Video ID: {spec.video_id}",
                duration_sec=divider_duration_sec,
            )
            chunk_mp4s.append(div_mp4)
            ts_part = "0:00" if len(chapters) == 0 else format_chapter_timestamp(timeline_cursor)
            chapters.append(f"{ts_part} {part_label} — {part_title}")
            timeline_cursor += div_dur

            part_acts_out: list[dict[str, Any]] = []
            for act_i, act in enumerate(plan["acts"]):
                global_act_num += 1
                act_render_start = round(timeline_cursor, 3)
                if act_i > 0:
                    chapters.append(f"{format_chapter_timestamp(timeline_cursor)} {act['headline']}")
                spans = list(act["spans"])
                for c_idx in range(0, len(spans), max_spans_per_chunk):
                    sub = spans[c_idx : c_idx + max_spans_per_chunk]
                    ov_png = tmp / f"ov_p{p_idx:02d}_a{global_act_num:02d}_c{c_idx:03d}.png"
                    sub_quote = max(sub, key=lambda s: len(s.verbatim_quote)).verbatim_quote
                    true_vod_t = spec.source_offset_sec + float(sub[0].start_sec)
                    tc_str = f"VOD {format_chapter_timestamp(true_vod_t)}"
                    short_part = part_label.split("•")[0].strip()
                    _draw_condensed_stage_overlay(
                        ov_png,
                        portrait_source=part["portrait"],
                        act_number=global_act_num,
                        total_acts=total_global_acts,
                        headline=str(act["headline"]),
                        quote=sub_quote or str(act.get("highlight_quote") or ""),
                        source_label=f"{part_label} • {spec.video_id}",
                        source_timecode=tc_str,
                        badge_override=f"{short_part}  •  ACT {global_act_num}/{total_global_acts}  •  {tc_str}",
                    )
                    c_mp4 = tmp / f"p{p_idx:02d}_a{global_act_num:02d}_{c_idx:03d}.mp4"
                    _render_act_chunk(
                        part["src_file"],
                        sub,
                        ov_png,
                        c_mp4,
                        portrait_source=part["portrait"],
                        dynamic_zoom=dynamic_zoom,
                    )
                    chunk_mp4s.append(c_mp4)
                    timeline_cursor += float(probe_media_artifact(c_mp4)["container_duration_sec"])

                part_acts_out.append(
                    {
                        "global_act_number": global_act_num,
                        "render_start_sec": act_render_start,
                        "source_vod_window_sec": [
                            round(spec.source_offset_sec + float(act["source_start_sec"]), 3),
                            round(spec.source_offset_sec + float(act["source_end_sec"]), 3),
                        ],
                        "condensed_duration_sec": act["condensed_duration_sec"],
                        "headline": act["headline"],
                        "highlight_quote": act["highlight_quote"],
                    }
                )

            raw_full = float(spec.full_raw_duration_sec or part["analysis"]["raw_duration_sec"])
            part_receipts.append(
                {
                    "part_number": p_idx,
                    "part_label": part_label,
                    "part_title": part_title,
                    "source_video_id": spec.video_id,
                    "source_sha256": part["src_probe"]["sha256"],
                    "source_offset_sec": round(spec.source_offset_sec, 3),
                    "full_livestream_duration_sec": round(raw_full, 3),
                    "analyzed_window_duration_sec": part["analysis"]["raw_duration_sec"],
                    "music_stripped_sec": part["analysis"]["music_stripped_sec"],
                    "dead_space_removed_sec": part["analysis"]["dead_space_removed_sec"],
                    "part_render_start_sec": part_start,
                    "condensed_speech_sec": plan["condensed_total_sec"],
                    "jumpcut_count": plan["jumpcut_count"],
                    "act_count": plan["act_count"],
                    "rights_state": spec.rights_state,
                    "acts": part_acts_out,
                }
            )

        rolled_chunks = _rollup_chunks_for_stitch(chunk_mp4s, tmp)
        stitch_res = stitch_multi_act_story(rolled_chunks, out_file, normalize_loudness_lufs=target_lufs)
        Path(stitch_res["manifest_path"]).unlink(missing_ok=True)

    out_probe = probe_media_artifact(out_file)
    ebur128 = measure_ebur128_loudness_and_true_peak(out_file)
    peaks = inspect_per_channel_sample_peaks(out_file)
    total_full_raw = round(sum(p["full_livestream_duration_sec"] for p in part_receipts), 3)
    total_analyzed_raw = round(sum(p["analyzed_window_duration_sec"] for p in part_receipts), 3)
    cond_dur = round(float(out_probe["container_duration_sec"]), 3)

    manifest = {
        "schema_version": "video_lab_multi_source_chronicle.v1",
        "job_id": job_id,
        "target_channel_key": target_channel_key,
        "chronicle_title": chronicle_title,
        "source_count": len(part_receipts),
        "source_video_ids": [p["source_video_id"] for p in part_receipts],
        "output_filename": out_file.name,
        "output_video_sha256": out_probe["sha256"],
        "output_size_bytes": out_probe["size_bytes"],
        "combined_full_livestream_duration_sec": total_full_raw,
        "combined_analyzed_window_duration_sec": total_analyzed_raw,
        "condensed_duration_sec": cond_dur,
        "full_trilogy_compression_ratio": round(total_full_raw / max(1.0, cond_dur), 2),
        "window_compression_ratio": round(total_analyzed_raw / max(1.0, cond_dur), 2),
        "total_music_stripped_sec": round(sum(p["music_stripped_sec"] for p in part_receipts), 3),
        "total_dead_space_removed_sec": round(sum(p["dead_space_removed_sec"] for p in part_receipts), 3),
        "total_jumpcut_count": sum(int(p["jumpcut_count"]) for p in part_receipts),
        "total_act_count": total_global_acts,
        "youtube_chapters": "\n".join(chapters),
        "ebur128_loudness": ebur128,
        "channel_sample_peaks": peaks,
        "rights_state": eff_rights,
        "publish_eligible": False,
        "parts": part_receipts,
    }
    prov_path = out_file.with_suffix(".provenance.json")
    prov_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {**manifest, "output_video_path": str(out_file), "manifest_path": str(prov_path)}
