# -*- coding: utf-8 -*-
"""LEGO stepped-plate & B-roll clip music-video factory for AntifaFM songs (S09A).

Reuses ``antifafm_staging.render_benchmark_excerpt`` (stop-motion stepped plates +
decode verification), ``HeadlessVideoOrchestrator.build_music_video`` (owned B-roll
clip montage + soundtrack muxing), and ``video_lab_assembler.stitch_multi_act_story``
(for >179s full-song landscape renders) with zero paid API calls.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import tempfile
import textwrap
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

from .antifafm_song_catalog import AntifaFMSongRecord
from .antifafm_staging import CutSpec, render_benchmark_excerpt, verify_rendered_output
from .media_signal_audit import (
    measure_ebur128_loudness_and_true_peak,
    probe_media_artifact,
    run_media_cmd,
    sha256_file,
)
from .orchestrator import HeadlessVideoOrchestrator, MusicVideoRequest
from .video_lab_assembler import stitch_multi_act_story

_PALETTES: Tuple[Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]], ...] = (
    ((214, 40, 40), (247, 127, 0), (252, 191, 73)),
    ((0, 119, 182), (0, 180, 216), (255, 183, 3)),
    ((114, 9, 183), (247, 37, 133), (76, 201, 240)),
    ((42, 157, 143), (233, 196, 106), (231, 111, 81)),
)


def _load_font(size: int, *, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = (
        ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        if bold
        else ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    )
    for fp in paths:
        if Path(fp).is_file():
            return ImageFont.truetype(fp, size=size)
    return ImageFont.load_default()


def _draw_lego_brick(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    color: Tuple[int, int, int],
    *,
    studs: int = 2,
) -> None:
    r, g, b = color
    hi = (min(255, r + 42), min(255, g + 42), min(255, b + 42))
    lo = (max(0, r - 48), max(0, g - 48), max(0, b - 48))
    draw.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=color, outline=lo, width=3)
    draw.line([(x + 6, y + 5), (x + w - 6, y + 5)], fill=hi, width=3)
    if studs > 0:
        stud_w = max(12, min(34, (w - 16) // max(1, studs * 2)))
        gap = w // (studs + 1)
        for i in range(1, studs + 1):
            sx = x + i * gap - stud_w // 2
            draw.rounded_rectangle([sx, y - 10, sx + stud_w, y + 2], radius=3, fill=color, outline=lo, width=2)
            draw.line([(sx + 2, y - 8), (sx + stud_w - 2, y - 8)], fill=hi, width=2)


def _render_lego_pose_png(
    out_path: Path,
    *,
    width: int,
    height: int,
    song: AntifaFMSongRecord,
    lyric_line: str,
    scene_idx: int,
    pose_idx: int,
) -> None:
    """Render 2x-oversampled deterministic LEGO brick-stage + minifig DJ + lyric card PNG."""
    portrait = height >= width
    c_main, c_sec, c_acc = _PALETTES[scene_idx % len(_PALETTES)]
    img = Image.new("RGB", (width, height), (14, 18, 28))
    draw = ImageDraw.Draw(img)

    # Studded dark LEGO baseplate background
    cell = 96
    for gy in range(36, height - 36, cell):
        for gx in range(36, width - 36, cell):
            draw.ellipse([gx, gy, gx + 34, gy + 34], fill=(22, 28, 42), outline=(34, 43, 62), width=2)

    # Safe-zone bounds (scaled 2x over 720x1280 or 1280x720)
    pad_x = 96 if portrait else 140
    max_x = (width - 260) if portrait else (width - 140)
    stage_w = max_x - pad_x

    # Header brick banner (antifaFM.com + Track Title)
    hdr_y = 140 if portrait else 96
    _draw_lego_brick(draw, pad_x, hdr_y, stage_w, 154, c_main, studs=6)
    f_badge = _load_font(34, bold=True)
    f_title = _load_font(44, bold=True)
    draw.text((pad_x + 28, hdr_y + 20), f"ANTIFAFM.COM  |  {song.artist.upper()}", font=f_badge, fill=(255, 240, 200))
    short_title = (song.title[:36] + "...") if len(song.title) > 39 else song.title
    draw.text((pad_x + 28, hdr_y + 72), short_title, font=f_title, fill=(255, 255, 255))

    # Animated 8-column LEGO brick audio equalizer + LEGO Minifig DJ centerpiece
    eq_base_y = (height // 2 + 120) if portrait else (height // 2 + 180)
    cols = 8
    col_w = max(56, (stage_w - (cols - 1) * 18) // cols)
    for col in range(cols):
        wave = 2 + int(round(3.5 * abs(math.sin((scene_idx * 1.7) + (col * 0.85) + (pose_idx * 0.95)))))
        bx = pad_x + col * (col_w + 18)
        for level in range(wave):
            by = eq_base_y - (level + 1) * 46
            b_col = c_acc if level >= wave - 1 else (c_sec if level >= 2 else c_main)
            _draw_lego_brick(draw, bx, by, col_w, 38, b_col, studs=2)

    # LEGO Minifig 0102 Radio DJ above turntable deck
    dj_cx = pad_x + stage_w // 2 + ((pose_idx % 3 - 1) * 18)
    dj_y = (height // 2 - 340) if portrait else (height // 2 - 220)
    bob = -14 if (pose_idx % 2 == 1) else 0
    # Minifig head + top stud
    _draw_lego_brick(draw, dj_cx - 64, dj_y + bob, 128, 112, (255, 209, 22), studs=1)
    # Sunglasses visor
    draw.rounded_rectangle([dj_cx - 52, dj_y + 30 + bob, dj_cx + 52, dj_y + 66 + bob], radius=8, fill=(16, 20, 30))
    draw.line([(dj_cx - 38, dj_y + 42 + bob), (dj_cx - 10, dj_y + 42 + bob)], fill=c_acc, width=5)
    draw.line([(dj_cx + 10, dj_y + 42 + bob), (dj_cx + 38, dj_y + 42 + bob)], fill=c_acc, width=5)
    # Minifig torso + articulated arms
    _draw_lego_brick(draw, dj_cx - 86, dj_y + 118 + bob, 172, 134, c_main, studs=0)
    f_emblem = _load_font(34, bold=True)
    draw.text((dj_cx - 42, dj_y + 162 + bob), "0102", font=f_emblem, fill=(255, 255, 255))
    arm_dy_l = -26 if pose_idx in (1, 2) else 10
    arm_dy_r = -26 if pose_idx in (0, 3) else 10
    _draw_lego_brick(draw, dj_cx - 140, dj_y + 136 + bob + arm_dy_l, 48, 88, c_sec, studs=0)
    _draw_lego_brick(draw, dj_cx + 92, dj_y + 136 + bob + arm_dy_r, 48, 88, c_sec, studs=0)

    # Karaoke Lyric LEGO Brick Plaque (Shorts-UI-safe bottom zone)
    lyric_y = (height - 760) if portrait else (height - 340)
    wrapped = textwrap.wrap(lyric_line.strip() or f"{song.title} — {song.artist}", width=24 if portrait else 44)[:3]
    card_h = max(160, 74 * len(wrapped) + 56)
    _draw_lego_brick(draw, pad_x, lyric_y, stage_w, card_h, (24, 32, 52), studs=6)
    f_lyric = _load_font(52 if portrait else 48, bold=True)
    ty = lyric_y + 30
    for line in wrapped:
        draw.text((pad_x + 34, ty), line, font=f_lyric, fill=(255, 248, 225))
        ty += 70

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def _build_scene_windows(
    song: AntifaFMSongRecord,
    *,
    excerpt_start_sec: float,
    target_duration_sec: float,
    min_scene_sec: float = 2.0,
    max_scene_sec: float = 6.0,
) -> List[Tuple[float, float, str]]:
    """Build contiguous ``(local_start_sec, duration_sec, lyric_cue)`` windows covering ``target_duration_sec``."""
    end_abs = excerpt_start_sec + target_duration_sec
    in_window = [
        (max(0.0, ts - excerpt_start_sec), txt)
        for ts, txt in song.timed_lyrics
        if (excerpt_start_sec - 2.0) <= ts < (end_abs - 0.5) and txt.strip()
    ]
    anchors: List[Tuple[float, str]] = []
    if not in_window or in_window[0][0] > 0.25:
        first_txt = in_window[0][1] if in_window else f"{song.title} • {song.artist}"
        anchors.append((0.0, first_txt))
    for rel_ts, txt in in_window:
        if not anchors or (rel_ts - anchors[-1][0]) >= min_scene_sec:
            anchors.append((round(rel_ts, 3), txt))

    windows: List[Tuple[float, float, str]] = []
    cursor = 0.0
    for idx, (_, txt) in enumerate(anchors):
        nxt = anchors[idx + 1][0] if idx + 1 < len(anchors) else target_duration_sec
        rem = round(nxt - cursor, 6)
        while rem > max_scene_sec + 0.5:
            windows.append((round(cursor, 6), round(max_scene_sec, 6), txt))
            cursor = round(cursor + max_scene_sec, 6)
            rem = round(nxt - cursor, 6)
        if rem > 0.05:
            windows.append((round(cursor, 6), round(rem, 6), txt))
            cursor = round(cursor + rem, 6)

    if not windows:
        windows = [(0.0, round(target_duration_sec, 6), f"{song.title} • {song.artist}")]
    else:
        last_st, last_dur, last_txt = windows[-1]
        drift = round(target_duration_sec - (last_st + last_dur), 6)
        if abs(drift) > 1e-5:
            windows[-1] = (last_st, round(max(0.2, last_dur + drift), 6), last_txt)
    return windows


def _render_lego_chunk(
    *,
    song: AntifaFMSongRecord,
    output_path: Path,
    orientation: str,
    excerpt_start_sec: float,
    chunk_duration_sec: float,
    stepped_fps: int,
    audio_fade_out_sec: float,
) -> Dict[str, Any]:
    plate_w, plate_h = (1440, 2560) if orientation == "portrait" else (2560, 1440)
    windows = _build_scene_windows(
        song,
        excerpt_start_sec=excerpt_start_sec,
        target_duration_sec=chunk_duration_sec,
    )
    lyric_src = song.lyric_source if song.lyric_source != "instrumental_or_untranscribed" else "track_header_fallback"
    with tempfile.TemporaryDirectory(prefix="lego-plates-", dir=output_path.parent) as tmp_dir:
        tmp = Path(tmp_dir)
        cuts: List[CutSpec] = []
        for s_idx, (st_sec, dur_sec, cue_txt) in enumerate(windows):
            pose_paths: List[str] = []
            for p_idx in range(4):
                p_file = tmp / f"s{s_idx:03d}_p{p_idx}.png"
                _render_lego_pose_png(
                    p_file,
                    width=plate_w,
                    height=plate_h,
                    song=song,
                    lyric_line=cue_txt,
                    scene_idx=s_idx,
                    pose_idx=p_idx,
                )
                pose_paths.append(str(p_file))
            cuts.append(
                CutSpec(
                    scene_id=f"lego_{s_idx:03d}",
                    start_sec=st_sec,
                    duration_sec=dur_sec,
                    source_paths=tuple(pose_paths),
                    stepped_fps=stepped_fps,
                    lyric_cue=cue_txt,
                    lyric_source=lyric_src,
                    lyric_confidence=song.lyric_confidence,
                )
            )
        return render_benchmark_excerpt(
            variant_id=f"lego-{song.song_id[:8]}",
            audio_path=song.audio_path,
            cuts=cuts,
            output_path=output_path,
            excerpt_start_sec=excerpt_start_sec,
            orientation=orientation,
            audio_fade_out_sec=audio_fade_out_sec,
        )


def render_antifafm_music_video(
    song: AntifaFMSongRecord,
    output_path: str | Path,
    *,
    visual_mode: str = "lego_stepped",
    orientation: str = "portrait",
    visual_clip_paths: Sequence[str | Path] = (),
    visual_rights_verified: bool = False,
    excerpt_start_sec: float = 0.0,
    max_duration_sec: Optional[float] = None,
    stepped_fps: int = 8,
    burn_clip_lyrics: bool = True,
) -> Dict[str, Any]:
    """Assemble an AntifaFM music video via LEGO stepped plates or owned B-roll clips."""
    if song.rights_state != "RIGHTS_VERIFIED":
        raise PermissionError(f"Song {song.song_id} lacks RIGHTS_VERIFIED state: {song.rights_state}")
    if visual_mode not in {"lego_stepped", "clip_montage"}:
        raise ValueError(f"Unsupported visual_mode: {visual_mode}")
    if visual_mode == "clip_montage" and visual_rights_verified is not True:
        raise PermissionError("clip_montage requires visual_rights_verified=True on owned visual clips")
    if orientation not in {"portrait", "landscape"}:
        raise ValueError("orientation must be 'portrait' or 'landscape'")

    target_out = Path(output_path).resolve()
    if target_out.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {target_out}")
    target_out.parent.mkdir(parents=True, exist_ok=True)

    audio_probe = probe_media_artifact(song.audio_path)
    full_audio_dur = float(audio_probe["container_duration_sec"])
    avail_dur = max(1.0, full_audio_dur - max(0.0, excerpt_start_sec))
    if orientation == "portrait":
        cap = min(avail_dur, float(max_duration_sec) if max_duration_sec else 58.0, 175.0)
    else:
        cap = min(avail_dur, float(max_duration_sec) if max_duration_sec else avail_dur)
    target_dur = round(max(4.0, cap), 3)

    if visual_mode == "lego_stepped":
        if target_dur < 179.0:
            manifest = _render_lego_chunk(
                song=song,
                output_path=target_out,
                orientation=orientation,
                excerpt_start_sec=excerpt_start_sec,
                chunk_duration_sec=target_dur,
                stepped_fps=stepped_fps,
                audio_fade_out_sec=min(1.0, target_dur * 0.1),
            )
            verification = manifest["verification"]
        else:
            # Split >179s landscape songs into <150s chunks and stitch via stitch_multi_act_story
            chunk_count = math.ceil(target_dur / 140.0)
            per_chunk = round(target_dur / chunk_count, 3)
            with tempfile.TemporaryDirectory(prefix="lego-acts-", dir=target_out.parent) as act_dir:
                act_root = Path(act_dir)
                act_files: List[Path] = []
                cursor = excerpt_start_sec
                rem = target_dur
                for idx in range(chunk_count):
                    c_dur = round(rem if idx == chunk_count - 1 else min(per_chunk, rem), 3)
                    c_out = act_root / f"act_{idx:02d}.mp4"
                    _render_lego_chunk(
                        song=song,
                        output_path=c_out,
                        orientation="landscape",
                        excerpt_start_sec=cursor,
                        chunk_duration_sec=c_dur,
                        stepped_fps=stepped_fps,
                        audio_fade_out_sec=1.0 if idx == chunk_count - 1 else 0.0,
                    )
                    act_files.append(c_out)
                    cursor = round(cursor + c_dur, 3)
                    rem = round(rem - c_dur, 3)
                stitch_multi_act_story(act_files, target_out, normalize_loudness_lufs=-14.0)
            probe = probe_media_artifact(target_out)
            verification = {
                "sha256": probe["sha256"],
                "size_bytes": probe["size_bytes"],
                "status": "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED",
            }
    else:
        if not visual_clip_paths:
            raise ValueError("clip_montage requires at least one visual_clip_path")
        with tempfile.TemporaryDirectory(prefix="clip-mv-", dir=target_out.parent) as tmp_mv:
            tmp = Path(tmp_mv)
            orch = HeadlessVideoOrchestrator()
            aspect = "shorts" if orientation == "portrait" else "landscape"
            mv_out = orch.build_music_video(
                MusicVideoRequest(
                    audio_path=song.audio_path,
                    visual_paths=[str(Path(p).resolve()) for p in visual_clip_paths],
                    output_dir=str(tmp),
                    aspect=aspect,
                    loop_video=True,
                    render_profile="staging_720p",
                    max_duration_sec=target_dur,
                    audio_fade_out_sec=min(1.0, target_dur * 0.1),
                )
            )
            built = Path(mv_out.output_path)
            if burn_clip_lyrics:
                out_w, out_h = (720, 1280) if orientation == "portrait" else (1280, 720)
                over_w, over_h = int(out_w * 1.10), int(out_h * 1.10)
                dx, dy = (over_w - out_w) // 2, (over_h - out_h) // 2
                windows = _build_scene_windows(
                    song, excerpt_start_sec=excerpt_start_sec, target_duration_sec=target_dur
                )
                ass_path = tmp / "lyrics.ass"
                _write_karaoke_ass(ass_path, song=song, windows=windows, width=out_w, height=out_h)
                ass_escaped = ass_path.as_posix().replace(":", "\\:")
                vf_chain = (
                    f"scale={over_w}:{over_h}:flags=lanczos,"
                    f"crop={out_w}:{out_h}:x='{dx}+{max(4, dx - 2)}*sin(t*0.9)':y='{dy}+{max(4, dy - 2)}*cos(t*0.7)',"
                    f"ass='{ass_escaped}'"
                )
                run_media_cmd(
                    [
                        "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(built),
                        "-vf", vf_chain,
                        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-r", "24", "-c:a", "copy",
                        "-movflags", "+faststart", str(target_out),
                    ],
                    timeout=180,
                )
            else:
                built.replace(target_out)
        if target_dur < 180.0:
            out_w, out_h = (720, 1280) if orientation == "portrait" else (1280, 720)
            verification = verify_rendered_output(
                target_out, expected_width=out_w, expected_height=out_h, expected_fps=24.0
            )
        else:
            p_info = probe_media_artifact(target_out)
            verification = {
                "sha256": p_info["sha256"],
                "size_bytes": p_info["size_bytes"],
                "status": "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED",
            }

    if verification.get("status") == "FAILED_TECHNICAL_VERIFICATION":
        reasons = ",".join(verification.get("failure_reasons") or ("unknown",))
        target_out.unlink(missing_ok=True)
        raise RuntimeError(f"FAILED_TECHNICAL_VERIFICATION:{reasons}")

    loudness = measure_ebur128_loudness_and_true_peak(target_out)
    provenance = {
        "schema_version": "antifafm_music_video.v1",
        "song_id": song.song_id,
        "title": song.title,
        "artist": song.artist,
        "style": song.style,
        "visual_mode": visual_mode,
        "orientation": orientation,
        "duration_sec": target_dur,
        "lyric_source": song.lyric_source,
        "rights_state": song.rights_state,
        "audio_rights_basis": song.audio_rights_basis,
        "output_filename": target_out.name,
        "output_video_sha256": sha256_file(target_out),
        "ebur128_loudness": loudness,
        "verification_status": verification.get("status"),
        "publish_eligible": False,
    }
    target_out.with_suffix(".provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )
    return provenance


def _ass_ts(seconds: float) -> str:
    cs = max(0, int(round(seconds * 100)))
    hrs, rem = divmod(cs, 360000)
    mins, rem = divmod(rem, 6000)
    secs, centis = divmod(rem, 100)
    return f"{hrs}:{mins:02d}:{secs:02d}.{centis:02d}"


def _write_karaoke_ass(
    ass_path: Path,
    *,
    song: AntifaFMSongRecord,
    windows: Sequence[Tuple[float, float, str]],
    width: int,
    height: int,
) -> None:
    margin_r = 140 if height >= width else 60
    margin_v = 260 if height >= width else 70
    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {width}\nPlayResY: {height}\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Badge,Arial,24,&H00B4EEFF,&H000000FF,&H00141822,&H96000000,-1,0,0,0,100,100,0,0,3,3,0,7,48,{margin_r},64,1\n"
        f"Style: Lyric,Arial,34,&H00FFFFFF,&H000000FF,&H0010141E,&HAA000000,-1,0,0,0,100,100,0,0,1,3,1,2,48,{margin_r},{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    total_end = windows[-1][0] + windows[-1][1] if windows else 10.0
    safe_hdr = f"antifaFM.com  |  {song.title} — {song.artist}".replace("{", "(").replace("}", ")")
    events = [f"Dialogue: 0,0:00:00.00,{_ass_ts(total_end)},Badge,,0,0,0,,{safe_hdr}"]
    for st, dur, txt in windows:
        clean = txt.replace("{", "(").replace("}", ")").replace("\n", " ")
        events.append(f"Dialogue: 0,{_ass_ts(st)},{_ass_ts(st + dur)},Lyric,,0,0,0,,{clean}")
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
