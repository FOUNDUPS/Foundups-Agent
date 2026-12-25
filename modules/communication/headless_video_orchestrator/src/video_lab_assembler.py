# -*- coding: utf-8 -*-
"""Video Lab Shorts-UI-safe editorial archival assembler (S03-LAB) and multi-act story stitcher (S04-LAB).

Strictly media editor/assembler only (<450 lines per WSP 62). Zero hardcoded channel IDs, ranking,
scheduling, live YouTube uploads, or analytics/WRE promotion.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import tempfile
import textwrap
from typing import Any, Mapping, Optional, Sequence

from PIL import Image, ImageDraw, ImageFont

from .antifafm_staging import verify_rendered_output
from .media_signal_audit import (
    _decode_pcm_samples,
    measure_ebur128_loudness_and_true_peak,
    probe_media_artifact,
    run_media_cmd,
    sha256_file,
)

FORBIDDEN_CAPTION_SOURCES = frozenset(
    {"", "none", "gemini_summary_not_verbatim", "studio_ask_summary", "unverified_summary"}
)


@dataclass(frozen=True)
class EditorialSegmentSpec:
    """Single source-trimmed archival or B-roll segment for portrait editorial assembly."""

    source_path: str
    start_sec: float
    end_sec: float
    header_left: str
    header_right: str
    credit_line: str
    gain_db: Optional[float] = None
    fade_in_sec: float = 0.045
    fade_out_sec: float = 0.045
    layout_mode: str = "auto"
    caption_y: Optional[int] = None


@dataclass(frozen=True)
class VerbatimCaptionCue:
    """Render-timeline verbatim caption cue (never from non-verbatim summaries)."""

    start_sec: float
    end_sec: float
    text: str
    provenance_source: str = "verified_transcript_or_srt"


@dataclass(frozen=True)
class EndCardSpec:
    """Closing editorial question/provenance card with Shorts-safe margins and subtle drift."""

    duration_sec: float
    badge_left: str
    badge_right: str
    eyebrow: str
    headline: str
    provenance_subline: str
    credit_line: str
    ambient_bed_db: float = -34.0


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        if bold
        else ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    )
    for fp in candidates:
        if Path(fp).is_file():
            return ImageFont.truetype(fp, size=size)
    return ImageFont.load_default()


def _measure_segment_rms(path: Path, start_sec: float, end_sec: float) -> float:
    sr, _, samples = _decode_pcm_samples(path, sample_rate=16000, mono=True)
    i0 = max(0, int(round(start_sec * sr)))
    i1 = min(len(samples), max(i0 + 1, int(round(end_sec * sr))))
    chunk = samples[i0:i1]
    if not chunk:
        return 0.05
    return max(1e-4, math.sqrt(sum((x / 32768.0) ** 2 for x in chunk) / len(chunk)))


def _draw_segment_overlay_png(path: Path, seg: EditorialSegmentSpec, caption_text: str, *, mode: str = "framed_archival") -> None:
    """Render 1080x1920 RGBA Shorts-UI-safe overlay (all text x<=888, y<=1440)."""
    portrait_card = mode in {"full_bleed_portrait", "safe_rail_portrait"}
    f_hdr = _load_font(27 if portrait_card else 28, bold=True)
    f_yr = _load_font(26 if portrait_card else 28, bold=True)
    f_cred = _load_font(23 if portrait_card else 24, bold=False)
    f_cap = _load_font(42 if portrait_card else 44, bold=True)
    y_cursor = seg.caption_y if seg.caption_y is not None else (945 if mode == "safe_rail_portrait" else 1045)
    if y_cursor < 250 or y_cursor > 1260:
        raise ValueError(f"caption_y={y_cursor} violates Shorts safe-zone [250..1260]")

    if portrait_card:
        img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        if mode == "safe_rail_portrait":
            draw.rectangle([70, 254, 830, 1602], outline=(229, 154, 60, 190), width=2)
        draw.rounded_rectangle([56, 108, 904, 240], radius=16, fill=(11, 19, 27, 198), outline=(229, 154, 60, 195), width=2)
        draw.text((76, 124), seg.header_left.upper(), font=f_hdr, fill=(229, 154, 60, 255))
        yr_bbox = draw.textbbox((0, 0), seg.header_right, font=f_yr)
        draw.text((884 - (yr_bbox[2] - yr_bbox[0]), 124), seg.header_right, font=f_yr, fill=(214, 222, 230, 255))
        draw.line([(76, 172), (884, 172)], fill=(229, 154, 60, 170), width=2)
        draw.text((76, 188), seg.credit_line, font=f_cred, fill=(186, 198, 210, 255))
        if caption_text.strip():
            wrapped = textwrap.wrap(caption_text.strip(), width=25)[:3]
            box_h = len(wrapped) * 58 + 26
            draw.rounded_rectangle([56, y_cursor - 14, 904, y_cursor + box_h - 14], radius=16, fill=(11, 19, 27, 212), outline=(229, 154, 60, 165), width=2)
            for line in wrapped:
                draw.text((76, y_cursor), line, font=f_cap, fill=(246, 246, 240, 255))
                y_cursor += 58
        img.save(path, format="PNG")
        return

    img = Image.new("RGBA", (1080, 1920), (11, 19, 27, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([72, 256, 888, 868], fill=(0, 0, 0, 0))
    draw.rectangle([70, 254, 890, 870], outline=(229, 154, 60, 190), width=2)
    draw.text((72, 128), seg.header_left.upper(), font=f_hdr, fill=(229, 154, 60, 255))
    yr_bbox = draw.textbbox((0, 0), seg.header_right, font=f_yr)
    draw.text((888 - (yr_bbox[2] - yr_bbox[0]), 128), seg.header_right, font=f_yr, fill=(214, 222, 230, 255))
    draw.line([(72, 182), (888, 182)], fill=(229, 154, 60, 170), width=3)
    draw.text((72, 896), seg.credit_line, font=f_cred, fill=(168, 182, 196, 255))
    if caption_text.strip():
        for line in textwrap.wrap(caption_text.strip(), width=26)[:3]:
            draw.text((74, y_cursor + 2), line, font=f_cap, fill=(0, 0, 0, 210))
            draw.text((72, y_cursor), line, font=f_cap, fill=(246, 246, 240, 255))
            y_cursor += 60
    img.save(path, format="PNG")


def _draw_end_card_png(path: Path, card: EndCardSpec) -> None:
    """Render 2160x3840 2x supersampled end card inside Shorts UI safe zones (x<=888, y<=1440 at 1x)."""
    img = Image.new("RGB", (2160, 3840), (11, 19, 27))
    draw = ImageDraw.Draw(img)
    f_badge = _load_font(54, bold=True)
    f_eye = _load_font(52, bold=True)
    f_head = _load_font(104, bold=True)
    f_sub = _load_font(50, bold=False)
    f_cred = _load_font(46, bold=False)

    draw.text((144, 256), card.badge_left.upper(), font=f_badge, fill=(229, 154, 60))
    rb = draw.textbbox((0, 0), card.badge_right, font=f_badge)
    draw.text((1776 - (rb[2] - rb[0]), 256), card.badge_right, font=f_badge, fill=(214, 222, 230))
    draw.line([(144, 364), (1776, 364)], fill=(229, 154, 60), width=6)

    draw.text((144, 1140), card.eyebrow.upper(), font=f_eye, fill=(229, 154, 60))
    y_h = 1260
    for ln in textwrap.wrap(card.headline.strip(), width=20)[:4]:
        draw.text((144, y_h), ln, font=f_head, fill=(246, 246, 240))
        y_h += 132
    y_h += 36
    for ln in textwrap.wrap(card.provenance_subline.strip(), width=36)[:3]:
        draw.text((144, y_h), ln, font=f_sub, fill=(180, 194, 208))
        y_h += 72
    draw.line([(144, 2660), (1776, 2660)], fill=(58, 76, 94), width=4)
    draw.text((144, 2710), card.credit_line, font=f_cred, fill=(186, 198, 210))
    img.save(path, format="PNG")


def assemble_editorial_short(
    *,
    job_id: str,
    target_channel_key: str,
    segments: Sequence[EditorialSegmentSpec],
    captions: Sequence[VerbatimCaptionCue],
    output_path: str | Path,
    made_for_kids: bool,
    contains_synthetic_media: bool,
    end_card: Optional[EndCardSpec] = None,
    max_duration_sec: float = 178.0,
    rights_state: str = "RIGHTS_VERIFIED",
    portable_artifact_refs: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """Assemble 1080x1920 30fps Short with seam fades, verbatim safe-zone captions, and decode QA."""
    if not segments:
        raise ValueError("At least one EditorialSegmentSpec is required")
    if not isinstance(made_for_kids, bool) or not isinstance(contains_synthetic_media, bool):
        raise ValueError("made_for_kids and contains_synthetic_media must be explicit booleans")
    for cue in captions:
        if cue.provenance_source.strip().lower() in FORBIDDEN_CAPTION_SOURCES:
            raise ValueError(f"Non-verbatim caption provenance refused: {cue.provenance_source!r}")
        if cue.end_sec <= cue.start_sec or not cue.text.strip():
            raise ValueError(f"Invalid caption cue: {cue}")

    out_file = Path(output_path).resolve()
    if out_file.exists():
        raise FileExistsError(f"Refusing to overwrite existing render: {out_file}")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    body_dur = sum(round(s.end_sec - s.start_sec, 6) for s in segments)
    total_dur = body_dur + (end_card.duration_sec if end_card else 0.0)
    if total_dur <= 0 or total_dur > max_duration_sec or total_dur >= 180.0:
        raise ValueError(f"Total duration {total_dur:.3f}s exceeds Shorts safety bound {max_duration_sec}s")

    target_rms = 0.11
    source_records: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="videolab-short-", dir=out_file.parent) as tmp_str:
        tmp = Path(tmp_str)
        part_files: list[Path] = []
        timeline_cursor = 0.0

        for seg_idx, seg in enumerate(segments):
            src_p = Path(seg.source_path).resolve()
            if seg.end_sec <= seg.start_sec:
                raise ValueError(f"Segment {seg_idx} end_sec <= start_sec")
            if seg.layout_mode not in {"auto", "framed_archival", "full_bleed_portrait", "safe_rail_portrait"}:
                raise ValueError(f"Unsupported layout_mode: {seg.layout_mode!r}")
            seg_dur = round(seg.end_sec - seg.start_sec, 3)
            src_probe = probe_media_artifact(src_p)
            src_sha = src_probe["sha256"]
            src_v = src_probe.get("video") or {}
            is_portrait_src = int(src_v.get("height") or 0) > int(src_v.get("width") or 0)
            eff_mode = ("full_bleed_portrait" if is_portrait_src else "framed_archival") if seg.layout_mode == "auto" else seg.layout_mode
            if seg.gain_db is not None:
                gain_db = float(seg.gain_db)
            else:
                rms = _measure_segment_rms(src_p, seg.start_sec, seg.end_sec)
                gain_db = max(-12.0, min(14.0, round(20.0 * math.log10(target_rms / rms), 2)))

            seg_t0, seg_t1 = timeline_cursor, round(timeline_cursor + seg_dur, 3)
            cuts_set = {seg_t0, seg_t1}
            for cue in captions:
                if cue.end_sec > seg_t0 + 1e-3 and cue.start_sec < seg_t1 - 1e-3:
                    cuts_set.add(round(max(seg_t0, cue.start_sec), 3))
                    cuts_set.add(round(min(seg_t1, cue.end_sec), 3))
            sub_points = sorted(cuts_set)

            sub_vids: list[Path] = []
            for sub_i in range(len(sub_points) - 1):
                st0, st1 = sub_points[sub_i], sub_points[sub_i + 1]
                sdur = round(st1 - st0, 3)
                if sdur < 0.03:
                    continue
                mid_t = 0.5 * (st0 + st1)
                active_txt = ""
                for cue in captions:
                    if cue.start_sec <= mid_t < cue.end_sec:
                        active_txt = cue.text
                        break
                ov_png = tmp / f"ov_{seg_idx:02d}_{sub_i:02d}.png"
                _draw_segment_overlay_png(ov_png, seg, active_txt, mode=eff_mode)
                src_sub_start = round(seg.start_sec + (st0 - seg_t0), 3)
                sub_mp4 = tmp / f"subv_{seg_idx:02d}_{sub_i:02d}.mp4"
                if eff_mode == "full_bleed_portrait":
                    vf = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,format=rgba[fg];[1:v]fps=30,format=rgba[ov];[fg][ov]overlay=0:0:shortest=1,format=yuv420p[vout]"
                elif eff_mode == "safe_rail_portrait":
                    vf = "[0:v]scale=756:1344:force_original_aspect_ratio=decrease,pad=756:1344:(ow-iw)/2:(oh-ih)/2:color=#0B131B,pad=1080:1920:72:256:color=#0B131B,setsar=1,fps=30,format=rgba[fg];[1:v]fps=30,format=rgba[ov];[fg][ov]overlay=0:0:shortest=1,format=yuv420p[vout]"
                else:
                    vf = "[0:v]scale=816:612:force_original_aspect_ratio=decrease,pad=816:612:(ow-iw)/2:(oh-ih)/2:color=#0B131B,setsar=1,fps=30,format=rgba[fg];[1:v]fps=30,format=rgba[ov];[ov][fg]overlay=72:256:shortest=1,format=yuv420p[vout]"
                run_media_cmd(
                    [
                        "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe",
                        "-ss", f"{src_sub_start:.3f}", "-t", f"{sdur:.3f}", "-i", str(src_p),
                        "-loop", "1", "-t", f"{sdur:.3f}", "-i", str(ov_png),
                        "-filter_complex", vf, "-map", "[vout]", "-an",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                        str(sub_mp4),
                    ],
                    timeout=90,
                )
                sub_vids.append(sub_mp4)

            if len(sub_vids) == 1:
                seg_vo = sub_vids[0]
            else:
                concat_v = tmp / f"segv_list_{seg_idx:02d}.txt"
                concat_v.write_text("\n".join(f"file '{p.as_posix()}'" for p in sub_vids) + "\n", encoding="utf-8")
                seg_vo = tmp / f"segv_{seg_idx:02d}.mp4"
                run_media_cmd(
                    ["ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe", "-f", "concat", "-safe", "0", "-i", str(concat_v), "-c", "copy", str(seg_vo)],
                    timeout=60,
                )

            fade_out_st = max(0.0, round(seg_dur - seg.fade_out_sec, 3))
            af = (
                f"volume={gain_db:.2f}dB,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"afade=t=in:st=0:d={seg.fade_in_sec:.3f},afade=t=out:st={fade_out_st:.3f}:d={seg.fade_out_sec:.3f},"
                "alimiter=limit=0.89:level=0"
            )
            seg_mux = tmp / f"part_{seg_idx:02d}.mp4"
            run_media_cmd(
                [
                    "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe",
                    "-i", str(seg_vo),
                    "-ss", f"{seg.start_sec:.3f}", "-t", f"{seg_dur:.3f}", "-i", str(src_p),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest",
                    str(seg_mux),
                ],
                timeout=90,
            )
            part_files.append(seg_mux)
            source_records.append(
                {
                    "segment_index": seg_idx,
                    "source_sha256": src_sha,
                    "source_window_sec": [seg.start_sec, seg.end_sec],
                    "render_window_sec": [seg_t0, seg_t1],
                    "applied_gain_db": gain_db,
                    "effective_layout": eff_mode,
                    "header_left": seg.header_left,
                    "header_right": seg.header_right,
                }
            )
            timeline_cursor = seg_t1

        if end_card is not None:
            card_png = tmp / "end_card.png"
            _draw_end_card_png(card_png, end_card)
            cdur = round(end_card.duration_sec, 3)
            cframes = max(2, int(round(cdur * 30)))
            z_step = 0.045 / max(1, cframes - 1)
            card_mp4 = tmp / "part_endcard.mp4"
            vf_card = (
                f"[0:v]zoompan=z='min(1.0+{z_step:.7f}*on,1.045)':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={cframes}:s=1080x1920:fps=30,format=yuv420p[cv]"
            )
            af_card = (
                f"lowpass=f=900,highpass=f=90,volume={end_card.ambient_bed_db:.1f}dB,"
                f"afade=t=in:st=0:d=0.12,afade=t=out:st={max(0.0, cdur - 0.55):.3f}:d=0.55"
            )
            run_media_cmd(
                [
                    "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe,lavfi",
                    "-loop", "1", "-i", str(card_png),
                    "-f", "lavfi", "-t", f"{cdur:.3f}", "-i", "anoisesrc=color=pink:r=48000:a=0.05",
                    "-filter_complex", vf_card, "-map", "[cv]", "-map", "1:a:0",
                    "-frames:v", str(cframes), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                    "-af", af_card, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest",
                    str(card_mp4),
                ],
                timeout=90,
            )
            part_files.append(card_mp4)

        inputs_cmd: list[str] = []
        fc_parts: list[str] = []
        for idx, pf in enumerate(part_files):
            inputs_cmd.extend(["-protocol_whitelist", "file,pipe", "-i", str(pf)])
            fc_parts.append(f"[{idx}:v:0]setpts=PTS-STARTPTS,fps=30,format=yuv420p[v{idx}]")
            fc_parts.append(f"[{idx}:a:0]asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{idx}]")
        fc_parts.append("".join(f"[v{i}][a{i}]" for i in range(len(part_files))) + f"concat=n={len(part_files)}:v=1:a=1[vfin][afin]")
        run_media_cmd(
            [
                "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                *inputs_cmd, "-filter_complex", ";".join(fc_parts),
                "-map", "[vfin]", "-map", "[afin]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
                str(out_file),
            ],
            timeout=180,
        )

    norm_rights = str(rights_state or "").strip().upper()
    if norm_rights not in {"RIGHTS_VERIFIED", "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY"}:
        raise PermissionError(f"Unsupported rights_state for editorial assembly: {rights_state!r}")
    verification = verify_rendered_output(out_file, expected_width=1080, expected_height=1920, expected_fps=30.0)
    if verification["status"] != "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED":
        raise RuntimeError(f"Editorial render failed technical QA: {verification['failure_reasons']}")
    ebur128 = measure_ebur128_loudness_and_true_peak(out_file)
    if ebur128["true_peak_dbtp"] is not None and ebur128["true_peak_dbtp"] > -0.5:
        raise RuntimeError(f"True peak {ebur128['true_peak_dbtp']} dBTP exceeds -0.5 dBTP ceiling")

    portable_verif = {k: v for k, v in verification.items() if k != "path"}
    holds = ["independent_non_author_av_review_pending"]
    if norm_rights != "RIGHTS_VERIFIED":
        holds.insert(0, "rights_pending_offline_review_only")
    manifest = {
        "schema_version": "video_lab_output.v1",
        "job_id": job_id,
        "target_channel_key": target_channel_key,
        "output_filename": out_file.name,
        "output_video_sha256": verification["sha256"],
        "output_size_bytes": verification["size_bytes"],
        "rights_state": norm_rights,
        "publish_eligible": False,
        "independent_non_author_av_verified": False,
        "release_hold_reasons": holds,
        "portable_artifact_refs": dict(portable_artifact_refs or {}),
        "disclosures": {"made_for_kids": made_for_kids, "contains_synthetic_media": contains_synthetic_media},
        "shorts_ui_safe_zone_enforced": {"max_text_right_x": 888, "max_caption_bottom_y": 1440},
        "ebur128_loudness": ebur128,
        "segments": source_records,
        "captions": [
            {"start_sec": c.start_sec, "end_sec": c.end_sec, "text": c.text, "provenance_source": c.provenance_source}
            for c in captions
        ],
        "verification": portable_verif,
    }
    manifest_path = out_file.with_suffix(".provenance.json")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {**manifest, "output_video_path": str(out_file), "manifest_path": str(manifest_path)}


def stitch_multi_act_story(
    act_paths: Sequence[str | Path],
    output_path: str | Path,
    *,
    expected_sha256s: Optional[Sequence[str]] = None,
    normalize_loudness_lufs: Optional[float] = None,
) -> dict[str, Any]:
    """Stitch 2..24 act MP4s with -c:v copy; separately re-encode audio ONLY if loudness normalization requested."""
    if len(act_paths) < 2 or len(act_paths) > 24:
        raise ValueError("act_paths must contain 2..24 act MP4 files")
    if expected_sha256s is not None and len(expected_sha256s) != len(act_paths):
        raise ValueError("expected_sha256s length mismatch")

    out_file = Path(output_path).resolve()
    if out_file.exists():
        raise FileExistsError(f"Refusing overwrite of stitched master: {out_file}")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    probes = [probe_media_artifact(Path(p).resolve()) for p in act_paths]
    if expected_sha256s is not None:
        for idx, (pr, exp) in enumerate(zip(probes, expected_sha256s)):
            if pr["sha256"].lower() != str(exp).strip().lower():
                raise ValueError(f"Act {idx} SHA256 mismatch")

    ref_v, ref_a = probes[0].get("video") or {}, probes[0].get("audio") or {}
    ref_sig = (
        ref_v.get("codec_name"), ref_v.get("width"), ref_v.get("height"), ref_v.get("pix_fmt"), ref_v.get("r_fps"),
        ref_a.get("codec_name"), ref_a.get("sample_rate"), ref_a.get("channels"),
    )
    if ref_v.get("codec_name") != "h264" or ref_a.get("codec_name") != "aac":
        raise ValueError("All acts must carry H.264 video and AAC audio")
    for idx, pr in enumerate(probes[1:], 1):
        v, a = pr.get("video") or {}, pr.get("audio") or {}
        sig = (v.get("codec_name"), v.get("width"), v.get("height"), v.get("pix_fmt"), v.get("r_fps"), a.get("codec_name"), a.get("sample_rate"), a.get("channels"))
        if sig != ref_sig:
            raise ValueError(f"Stream parity mismatch on act {idx}: {sig} != {ref_sig}")

    with tempfile.TemporaryDirectory(prefix="videolab-stitch-", dir=out_file.parent) as tmp_str:
        concat_txt = Path(tmp_str) / "acts.txt"
        concat_txt.write_text("\n".join(f"file '{Path(pr['path']).as_posix()}'" for pr in probes) + "\n", encoding="utf-8")
        cmd = [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:v", "copy",
        ]
        if normalize_loudness_lufs is None:
            cmd.extend(["-c:a", "copy"])
            audio_lossless = True
        else:
            target_i = float(normalize_loudness_lufs)
            if not (-24.0 <= target_i <= -12.0):
                raise ValueError("normalize_loudness_lufs must be in [-24.0, -12.0]")
            cmd.extend(["-af", f"loudnorm=I={target_i:.1f}:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k"])
            audio_lossless = False
        cmd.extend(["-movflags", "+faststart", str(out_file)])
        run_media_cmd(cmd, timeout=300)

    out_probe = probe_media_artifact(out_file)
    expected_dur = sum(float((p.get("video") or {}).get("duration_sec") or p["container_duration_sec"]) for p in probes)
    actual_dur = float((out_probe.get("video") or {}).get("duration_sec") or out_probe["container_duration_sec"])
    if abs(actual_dur - expected_dur) > 0.25:
        raise RuntimeError(f"Stitched duration {actual_dur:.3f}s diverged from sum {expected_dur:.3f}s")
    run_media_cmd(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-i", str(out_file), "-f", "null", "-"], timeout=180)

    receipt = {
        "schema_version": "video_lab_stitch_manifest.v1",
        "act_count": len(probes),
        "act_sha256s": [p["sha256"] for p in probes],
        "output_filename": out_file.name,
        "output_video_sha256": out_probe["sha256"],
        "duration_sec": round(actual_dur, 4),
        "video_stream_copied_lossless": True,
        "audio_stream_copied_lossless": audio_lossless,
        "normalized_loudness_target_lufs": normalize_loudness_lufs,
        "publish_eligible": False,
        "full_decode_passed": True,
    }
    manifest_path = out_file.with_suffix(".stitch_manifest.json")
    manifest_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return {**receipt, "output_video_path": str(out_file), "manifest_path": str(manifest_path)}
