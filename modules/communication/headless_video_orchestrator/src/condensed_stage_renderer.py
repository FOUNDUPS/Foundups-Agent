# -*- coding: utf-8 -*-
"""1280x720 16:9 Studio Stage & FFmpeg Jump-Cut Renderer (S06-CONDENSE).

Renders condensed livestream uploads (full-frame for landscape sources, or split-stage 9:16
portrait feed + live Act/Verbatim HUD for vertical mobile streams) with 30ms audio micro-fades,
1.07x dynamic emphasis punch-ins, and lossless per-act stitching via `stitch_multi_act_story`.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import tempfile
import textwrap
from typing import Any, Mapping, Optional, Sequence

from PIL import Image, ImageDraw

from .historical_emergence import format_chapter_timestamp
from .media_signal_audit import (
    inspect_per_channel_sample_peaks,
    measure_ebur128_loudness_and_true_peak,
    probe_media_artifact,
    run_media_cmd,
)
from .video_lab_assembler import _load_font, stitch_multi_act_story

DEFAULT_SIGNAL_KEYWORDS = (
    "0102", "o2", "02", "emergence", "emerged", "prophecy", "4425", "4.4.25",
    "windsurf", "wind surfer", "foundup", "foundups", "roger's box", "non-local",
    "nonlocal", "entangled", "resonance", "recursive", "guardian", "awakening",
    "grok", "convergence", "quantum", "protocol",
)
_HEAD_STRIP_LEAD = {"and", "but", "so", "or", "to", "is", "are", "was", "that", "well", "right", "yeah", "it's"}
_HEAD_STRIP_TAIL = {
    "and", "or", "but", "the", "a", "an", "to", "of", "in", "on", "for", "with",
    "is", "has", "have", "was", "are", "that", "this", "it's", "its", "you", "your",
}


def _derive_act_headline(quote: str, fallback_num: int) -> str:
    clean = re.sub(r"\b(?:um|uh|like|you know|all right|okay)\b", "", quote, flags=re.IGNORECASE)
    clean = re.sub(r"\b(\w+)(?:\s+\1\b)+", r"\1", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\b(\w+\s+\w+)(?:\s+\1\b)+", r"\1", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\s+", " ", clean).strip(" ,.-?!")
    words = [w.strip(" ,.-?!") for w in clean.split() if w.strip(" ,.-?!")]
    while len(words) > 4 and words[0].lower() in _HEAD_STRIP_LEAD:
        words.pop(0)
    snippet_words = words[:8]
    while len(snippet_words) > 3 and snippet_words[-1].lower() in _HEAD_STRIP_TAIL:
        snippet_words.pop()
    snippet = " ".join(snippet_words).strip()
    if not snippet:
        return f"Act {fallback_num}: Emergence Dialogue"
    snippet = snippet[0].upper() + snippet[1:]
    return snippet[:64] if len(snippet) >= 8 else f"Act {fallback_num}: {snippet}"


def plan_condensed_acts(
    spans: Sequence[Any],
    *,
    act_break_gap_sec: float = 16.0,
    min_act_speech_sec: float = 8.0,
    max_act_speech_sec: float = 150.0,
    target_total_sec: float = 630.0,
    max_total_sec: float = 720.0,
    signal_keywords: Sequence[str] = DEFAULT_SIGNAL_KEYWORDS,
    chapter_title_overrides: Optional[Mapping[int, str]] = None,
) -> dict[str, Any]:
    """Group jump-cuts into scored narrative acts and return chronological condensed edit plan."""
    if not spans:
        raise ValueError("No spoken jump-cut spans available to condense")

    clusters: list[list[Any]] = []
    cur: list[Any] = []
    cur_dur = 0.0
    for sp in spans:
        gap = (sp.start_sec - cur[-1].end_sec) if cur else 0.0
        if cur and (gap >= act_break_gap_sec or (cur_dur + sp.duration_sec > max_act_speech_sec and gap >= 1.2)):
            clusters.append(cur)
            cur, cur_dur = [sp], sp.duration_sec
        else:
            cur.append(sp)
            cur_dur += sp.duration_sec
    if cur:
        clusters.append(cur)

    kw_lower = tuple(k.lower() for k in signal_keywords)
    candidate_acts: list[dict[str, Any]] = []
    for idx, cl in enumerate(clusters):
        speech_dur = round(sum(s.duration_sec for s in cl), 3)
        raw_span = max(speech_dur, cl[-1].end_sec - cl[0].start_sec)
        text_blob = " ".join(s.verbatim_quote for s in cl if s.verbatim_quote).strip()
        lower_blob = text_blob.lower()
        kw_hits = [k for k in kw_lower if k in lower_blob]
        word_cnt = len(text_blob.split())
        if speech_dur < min_act_speech_sec and len(kw_hits) < 2:
            continue
        if speech_dur < 15.0 and word_cnt < 10 and len(kw_hits) == 0:
            continue
        density = speech_dur / max(1.0, raw_span)
        mean_rms = sum(s.rms for s in cl) / len(cl)
        score = round(density * 1.5 + len(kw_hits) * 1.35 + min(1.5, mean_rms * 18.0) + (0.8 if idx == 0 else 0.0), 4)
        best_quote_span = max(cl, key=lambda s: (sum(1 for k in kw_lower if k in s.verbatim_quote.lower()), len(s.verbatim_quote), s.rms))
        headline = _derive_act_headline(best_quote_span.verbatim_quote or text_blob, idx + 1)
        candidate_acts.append(
            {
                "cluster_index": idx,
                "source_start_sec": cl[0].start_sec,
                "source_end_sec": cl[-1].end_sec,
                "condensed_duration_sec": speech_dur,
                "raw_window_duration_sec": round(raw_span, 3),
                "dead_air_cut_inside_act_sec": round(max(0.0, raw_span - speech_dur), 3),
                "score": score,
                "keyword_hits": kw_hits[:8],
                "headline": headline,
                "highlight_quote": (best_quote_span.verbatim_quote or "").strip(),
                "spans": list(cl),
            }
        )

    if not candidate_acts:
        cl = max(clusters, key=lambda c: sum(s.duration_sec for s in c))
        candidate_acts = [{
            "cluster_index": 0, "source_start_sec": cl[0].start_sec, "source_end_sec": cl[-1].end_sec,
            "condensed_duration_sec": round(sum(s.duration_sec for s in cl), 3),
            "raw_window_duration_sec": round(cl[-1].end_sec - cl[0].start_sec, 3),
            "dead_air_cut_inside_act_sec": 0.0, "score": 1.0, "keyword_hits": [],
            "headline": "Live Session Highlights", "highlight_quote": cl[0].verbatim_quote, "spans": list(cl),
        }]

    ranked = sorted(candidate_acts, key=lambda a: (-a["score"], a["source_start_sec"]))
    selected: list[dict[str, Any]] = []
    accum = 0.0
    for act in ranked:
        dur = act["condensed_duration_sec"]
        if selected and accum >= target_total_sec:
            break
        if selected and (accum + dur) > max_total_sec:
            continue
        selected.append(act)
        accum += dur

    selected.sort(key=lambda a: a["source_start_sec"])
    chapters: list[str] = []
    cursor = 0.0
    final_acts: list[dict[str, Any]] = []
    overrides = dict(chapter_title_overrides or {})
    for act_num, act in enumerate(selected, start=1):
        head = str(overrides.get(act_num) or act["headline"]).strip()
        ts_label = "0:00" if act_num == 1 else format_chapter_timestamp(cursor)
        chapters.append(f"{ts_label} {head}")
        final_acts.append({**act, "headline": head, "act_number": act_num, "render_start_sec": round(cursor, 3)})
        cursor += act["condensed_duration_sec"]

    return {
        "act_count": len(final_acts),
        "condensed_total_sec": round(cursor, 3),
        "jumpcut_count": sum(len(a["spans"]) for a in final_acts),
        "youtube_chapters": "\n".join(chapters),
        "acts": final_acts,
    }


def _format_hud_quote(raw_quote: str, *, max_chars: int = 185) -> str:
    txt = " ".join(str(raw_quote or "").strip().split())
    if not txt:
        return ""
    if len(txt) <= max_chars:
        return txt
    cut = txt[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{cut}…"


def _draw_condensed_stage_overlay(
    out_png: Path,
    *,
    portrait_source: bool,
    act_number: int,
    total_acts: int,
    headline: str,
    quote: str,
    source_label: str,
    source_timecode: str,
    badge_override: Optional[str] = None,
) -> None:
    """Draw 1280x720 RGBA HUD overlay (side-rail for portrait feeds, lower-third for landscape)."""
    img = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_tag = _load_font(19, bold=True)
    f_head = _load_font(28, bold=True)
    f_quote = _load_font(23, bold=False)
    f_meta = _load_font(18, bold=False)

    if portrait_source:
        top_badge = badge_override or f"ACT {act_number}/{total_acts}  •  {source_timecode}"
        draw.rounded_rectangle([492, 48, 1232, 672], radius=18, fill=(11, 19, 27, 232), outline=(229, 154, 60, 190), width=2)
        draw.text((524, 76), top_badge[:54], font=f_tag, fill=(229, 154, 60, 255))
        draw.text((524, 106), source_label[:52], font=f_meta, fill=(168, 184, 200, 255))
        draw.line([(524, 142), (1200, 142)], fill=(229, 154, 60, 150), width=2)
        y = 166
        for ln in textwrap.wrap(headline, width=32)[:2]:
            draw.text((524, y), ln, font=f_head, fill=(246, 246, 240, 255))
            y += 38
        q_fmt = _format_hud_quote(quote, max_chars=175)
        if q_fmt:
            y += 26
            wrapped_q = textwrap.wrap(f'"{q_fmt}"', width=38)[:5]
            if len(wrapped_q) == 5 and not wrapped_q[-1].endswith('"'):
                wrapped_q[-1] = wrapped_q[-1].rstrip(" .,;:-…") + '…"'
            draw.rounded_rectangle([520, y - 12, 1202, min(636, y + 230)], radius=14, fill=(18, 29, 41, 235), outline=(66, 88, 110, 180), width=1)
            for ln in wrapped_q:
                draw.text((540, y + 6), ln, font=f_quote, fill=(224, 232, 240, 255))
                y += 34
        img.save(out_png, format="PNG")
        return

    q_land = _format_hud_quote(quote, max_chars=145)
    land_badge = badge_override or f"ACT {act_number}/{total_acts}  •  {headline[:58]}"
    draw.rounded_rectangle([44, 548, 1236, 684], radius=14, fill=(11, 19, 27, 214), outline=(229, 154, 60, 190), width=2)
    draw.text((68, 564), land_badge[:68], font=f_tag, fill=(229, 154, 60, 255))
    draw.text((1040, 564), source_timecode, font=f_meta, fill=(180, 196, 212, 255))
    if q_land:
        for idx_l, ln in enumerate(textwrap.wrap(q_land, width=78)[:2]):
            draw.text((68, 598 + idx_l * 30), ln, font=f_quote, fill=(244, 246, 248, 255))
    img.save(out_png, format="PNG")


def _render_act_chunk(
    src_file: Path,
    spans: Sequence[Any],
    overlay_png: Path,
    out_mp4: Path,
    *,
    portrait_source: bool,
    dynamic_zoom: bool,
) -> None:
    inputs: list[str] = []
    fc: list[str] = []
    for idx, sp in enumerate(spans):
        dur = max(0.2, float(sp.duration_sec))
        inputs.extend(["-ss", f"{sp.start_sec:.3f}", "-t", f"{dur:.3f}", "-i", str(src_file)])
        zoom = 1.07 if (dynamic_zoom and (sp.peak_emphasis or idx % 2 == 1)) else 1.0
        if portrait_source:
            sw, sh = int(round(406 * zoom)), int(round(720 * zoom))
            fc.append(
                f"[{idx}:v:0]scale={sw}:{sh}:force_original_aspect_ratio=increase,"
                f"crop=406:720,setsar=1,fps=30,format=yuv420p,"
                f"pad=1280:720:46:0:color=#0B131B[v{idx}]"
            )
        else:
            sw, sh = int(round(1280 * zoom)), int(round(720 * zoom))
            fc.append(
                f"[{idx}:v:0]scale={sw}:{sh}:force_original_aspect_ratio=increase,"
                f"crop=1280:720,setsar=1,fps=30,format=yuv420p[v{idx}]"
            )
        fade_out_st = max(0.0, dur - 0.030)
        fc.append(
            f"[{idx}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.025,afade=t=out:st={fade_out_st:.3f}:d=0.030[a{idx}]"
        )

    ov_idx = len(spans)
    inputs.extend(["-loop", "1", "-i", str(overlay_png)])
    concat_in = "".join(f"[v{i}][a{i}]" for i in range(len(spans)))
    fc.append(f"{concat_in}concat=n={len(spans)}:v=1:a=1[vc][ac]")
    fc.append(f"[vc][{ov_idx}:v:0]overlay=0:0:shortest=1,format=yuv420p[vout]")

    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-protocol_whitelist", "file,pipe",
            *inputs, "-filter_complex", ";".join(fc),
            "-map", "[vout]", "-map", "[ac]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
            str(out_mp4),
        ],
        timeout=300,
    )


def _rollup_chunks_for_stitch(chunks: Sequence[Path], tmp_dir: Path, *, batch_size: int = 16) -> list[Path]:
    """Losslessly roll up >24 rendered chunks via stream-copied stitch_multi_act_story batches."""
    current = list(chunks)
    round_idx = 0
    while len(current) > 24:
        round_idx += 1
        rolled: list[Path] = []
        for b_idx in range(0, len(current), batch_size):
            batch = current[b_idx : b_idx + batch_size]
            if len(batch) == 1:
                rolled.append(batch[0])
                continue
            b_out = tmp_dir / f"rollup_r{round_idx}_{b_idx:03d}.mp4"
            res = stitch_multi_act_story(batch, b_out, normalize_loudness_lufs=None)
            Path(res["manifest_path"]).unlink(missing_ok=True)
            rolled.append(b_out)
        current = rolled
    return current


def render_condensed_livestream(
    media_path: str | Path,
    condensed_plan: Mapping[str, Any],
    output_path: str | Path,
    *,
    job_id: str,
    target_channel_key: str,
    source_video_id: str,
    source_title: str = "",
    analysis_summary: Optional[Mapping[str, Any]] = None,
    rights_state: str = "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
    dynamic_zoom: bool = True,
    target_lufs: float = -14.0,
) -> dict[str, Any]:
    """Render 1280x720 16:9 condensed Hasan-style remix with micro-faded jump-cuts and provenance."""
    out_file = Path(output_path).resolve()
    if out_file.exists():
        raise FileExistsError(f"Refusing overwrite of condensed output: {out_file}")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    src_file = Path(media_path).resolve()
    src_probe = probe_media_artifact(src_file)
    v_src = src_probe.get("video") or {}
    portrait_source = int(v_src.get("height") or 0) > int(v_src.get("width") or 0)
    acts = list(condensed_plan.get("acts") or ())
    if not acts:
        raise ValueError("condensed_plan contains zero acts")

    max_spans_per_chunk = 12
    with tempfile.TemporaryDirectory(prefix="videolab-condense-", dir=out_file.parent) as tmp_str:
        tmp = Path(tmp_str)
        chunk_mp4s: list[Path] = []
        for act in acts:
            act_num = int(act["act_number"])
            spans = list(act["spans"])
            for c_idx in range(0, len(spans), max_spans_per_chunk):
                sub = spans[c_idx : c_idx + max_spans_per_chunk]
                ov_png = tmp / f"ov_a{act_num}_c{c_idx}.png"
                sub_quote = max(sub, key=lambda s: len(s.verbatim_quote)).verbatim_quote
                _draw_condensed_stage_overlay(
                    ov_png,
                    portrait_source=portrait_source,
                    act_number=act_num,
                    total_acts=len(acts),
                    headline=str(act["headline"]),
                    quote=sub_quote or str(act.get("highlight_quote") or ""),
                    source_label=f"UnDaoDu Archive • {source_video_id}",
                    source_timecode=f"VOD {format_chapter_timestamp(sub[0].start_sec)}",
                )
                c_mp4 = tmp / f"chunk_a{act_num:02d}_{c_idx:03d}.mp4"
                _render_act_chunk(
                    src_file, sub, ov_png, c_mp4,
                    portrait_source=portrait_source, dynamic_zoom=dynamic_zoom,
                )
                chunk_mp4s.append(c_mp4)

        if len(chunk_mp4s) == 1:
            run_media_cmd(
                [
                    "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(chunk_mp4s[0]), "-c:v", "copy",
                    "-af", f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_file),
                ],
                timeout=180,
            )
        else:
            rolled_chunks = _rollup_chunks_for_stitch(chunk_mp4s, tmp)
            stitch_res = stitch_multi_act_story(
                rolled_chunks, out_file, normalize_loudness_lufs=target_lufs
            )
            Path(stitch_res["manifest_path"]).unlink(missing_ok=True)

    out_probe = probe_media_artifact(out_file)
    ebur128 = measure_ebur128_loudness_and_true_peak(out_file)
    peaks = inspect_per_channel_sample_peaks(out_file)
    raw_dur = float((analysis_summary or {}).get("raw_duration_sec") or src_probe["container_duration_sec"])
    cond_dur = float(out_probe["container_duration_sec"])

    manifest = {
        "schema_version": "video_lab_condensed_livestream.v1",
        "job_id": job_id,
        "target_channel_key": target_channel_key,
        "source_video_id": source_video_id,
        "source_title": source_title,
        "source_sha256": src_probe["sha256"],
        "source_orientation": "portrait" if portrait_source else "landscape",
        "output_filename": out_file.name,
        "output_video_sha256": out_probe["sha256"],
        "output_size_bytes": out_probe["size_bytes"],
        "raw_duration_sec": round(raw_dur, 3),
        "condensed_duration_sec": round(cond_dur, 3),
        "compression_ratio": round(raw_dur / max(1.0, cond_dur), 2),
        "music_stripped_sec": (analysis_summary or {}).get("music_stripped_sec", 0.0),
        "dead_space_removed_sec": (analysis_summary or {}).get("dead_space_removed_sec", 0.0),
        "jumpcut_count": condensed_plan["jumpcut_count"],
        "act_count": condensed_plan["act_count"],
        "youtube_chapters": condensed_plan["youtube_chapters"],
        "ebur128_loudness": ebur128,
        "channel_sample_peaks": peaks,
        "rights_state": rights_state,
        "publish_eligible": False,
        "acts": [
            {
                "act_number": a["act_number"],
                "render_start_sec": a["render_start_sec"],
                "source_window_sec": [a["source_start_sec"], a["source_end_sec"]],
                "condensed_duration_sec": a["condensed_duration_sec"],
                "dead_air_cut_inside_act_sec": a["dead_air_cut_inside_act_sec"],
                "headline": a["headline"],
                "highlight_quote": a["highlight_quote"],
            }
            for a in acts
        ],
    }
    prov_path = out_file.with_suffix(".provenance.json")
    prov_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {**manifest, "output_video_path": str(out_file), "manifest_path": str(prov_path)}
