# -*- coding: utf-8 -*-
"""R11 Short 1-frame ROI black-flash QA, 4-5 line verbatim caption fit, source-static freeze classification, and disjoint channel-variant planner (YT-VIDEO-LAB-20261224#S20)."""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import textwrap
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from .antifafm_song_catalog import AntifaFMSongRecord
from .media_signal_audit import probe_media_artifact

_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)

FOUNDUPS_CHANNEL_ID = "UCSNTUXjAgpd4sgWYP0xoJgw"
FOUNDUPS_PUBLIC_R11_VIDEO_ID = "t75gG4gMgVE"
R11_NAMED_CHANNEL_PRIORITY: Tuple[Tuple[str, str], ...] = (
    ("move2japan", "UC-LSSlOZwpGIRIYihaz8zCw"),
    ("undaodu", "UCfHM9Fw9HD-NwiS0seD_oIA"),
    ("antifafm", "UCVSmg5aOhP4tnQ9KFUg97qA"),
)
DISALLOWED_EXTERNAL_DOMAINS = ("move2japan.com", "www.move2japan.com")

_BLACK_INTERVAL_RE = re.compile(
    r"black_start:(?P<start>[0-9.]+)\s+black_end:(?P<end>[0-9.]+)\s+black_duration:(?P<dur>[0-9.]+)"
)
_FREEZE_START_RE = re.compile(r"lavfi\.freezedetect\.freeze_start:\s*(?P<start>[0-9.]+)")
_FREEZE_END_RE = re.compile(r"lavfi\.freezedetect\.freeze_end:\s*(?P<end>[0-9.]+)")


def fit_verbatim_caption_lines(
    caption_text: str,
    *,
    font_loader: Any,
    portrait_card: bool = False,
    x_left: int = 76,
    max_text_right_x: int = 888,
    y_cursor: int = 1045,
    max_caption_bottom_y: int = 1440,
) -> Dict[str, Any]:
    """Fit verbatim caption text without silent truncation inside Shorts safe zones (x<=888, y<=1440)."""
    cleaned = " ".join(str(caption_text or "").strip().split())
    if not cleaned:
        return {"lines": [], "font": font_loader(42 if portrait_card else 44, bold=True), "font_size": 44, "line_step": 60}

    expected_tokens = cleaned.split()
    max_line_px = max_text_right_x - x_left
    if max_line_px < 200 or y_cursor < 250 or y_cursor > max_caption_bottom_y:
        raise ValueError(f"Invalid Shorts caption safe-zone bounds: x_left={x_left}, y_cursor={y_cursor}")

    probe_img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    probe_draw = ImageDraw.Draw(probe_img)

    tiers: Tuple[Tuple[int, int, int, int], ...] = (
        ((42, 25, 58, 3) if portrait_card else (44, 26, 60, 3)),
        ((38, 28, 52, 4) if portrait_card else (40, 29, 54, 4)),
        ((34, 31, 46, 5) if portrait_card else (36, 33, 48, 5)),
        ((30, 35, 42, 6) if portrait_card else (32, 37, 44, 6)),
    )

    for font_size, base_width, line_step, max_lines in tiers:
        font = font_loader(font_size, bold=True)
        for width_chars in range(base_width + 3, max(16, base_width - 5), -1):
            wrapped = textwrap.wrap(cleaned, width=width_chars, break_long_words=False, break_on_hyphens=False)
            if not wrapped or len(wrapped) > max_lines:
                continue
            if " ".join(wrapped).split() != expected_tokens:
                continue
            widths_ok = True
            for ln in wrapped:
                bbox = probe_draw.textbbox((0, 0), ln, font=font)
                if (bbox[2] - bbox[0]) > max_line_px:
                    widths_ok = False
                    break
            if not widths_ok:
                continue
            pad_extra = 26 if portrait_card else 8
            bottom_y = y_cursor + len(wrapped) * line_step + pad_extra
            if bottom_y <= max_caption_bottom_y:
                return {
                    "lines": wrapped,
                    "font": font,
                    "font_size": font_size,
                    "line_step": line_step,
                    "bottom_y": bottom_y,
                }

    raise ValueError(
        f"verbatim_caption_safe_zone_overflow: {len(cleaned)} chars cannot fit without truncation inside "
        f"x<={max_text_right_x}, y<={max_caption_bottom_y}"
    )


def _run_black_and_freeze_probe(
    media_path: Path,
    *,
    start_sec: Optional[float] = None,
    duration_sec: Optional[float] = None,
    roi: Optional[Tuple[int, int, int, int]] = None,
    min_black_sec: float = 0.02,
    min_freeze_sec: float = 2.5,
    total_dur_fallback: float = 0.0,
) -> Dict[str, Any]:
    cmd: List[str] = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "info", "-protocol_whitelist", "file,pipe"]
    if start_sec is not None and start_sec > 0:
        pre = max(0.0, round(start_sec - 2.0, 3))
        lead = round(start_sec - pre, 6)
        cmd.extend(["-ss", f"{pre:.3f}", "-i", str(media_path)])
        end_trim = f":end={lead + duration_sec:.6f}" if duration_sec is not None else ""
        vf_parts = [f"trim=start={lead:.6f}{end_trim},setpts=PTS-STARTPTS"]
    else:
        cmd.extend(["-i", str(media_path)])
        vf_parts = [f"trim=start=0:end={duration_sec:.6f},setpts=PTS-STARTPTS"] if duration_sec is not None else []

    if roi is not None:
        rx, ry, rw, rh = (int(v) for v in roi)
        vf_parts.append(f"crop={rw}:{rh}:{rx}:{ry}")
    vf_parts.append(f"blackdetect=d={min_black_sec:.3f}:pix_th=0.05:pic_th=0.92")
    vf_parts.append(f"freezedetect=n=0.001:d={min_freeze_sec:.2f}")
    cmd.extend(["-vf", ",".join(vf_parts), "-an", "-f", "null", "-"])

    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, creationflags=_SUBPROCESS_FLAGS,
    )
    log = proc.stderr or ""
    blacks = [
        (round(float(m.group("start")), 4), round(float(m.group("end")), 4), round(float(m.group("dur")), 4))
        for m in _BLACK_INTERVAL_RE.finditer(log)
    ]
    f_starts = [float(m.group("start")) for m in _FREEZE_START_RE.finditer(log)]
    f_ends = [float(m.group("end")) for m in _FREEZE_END_RE.finditer(log)]
    freezes: List[Tuple[float, float]] = []
    for idx, fs in enumerate(f_starts):
        fe = f_ends[idx] if idx < len(f_ends) else max(fs, float(duration_sec or total_dur_fallback or fs))
        if fe >= fs:
            freezes.append((round(fs, 4), round(fe, 4)))
    return {"returncode": proc.returncode, "blacks": blacks, "freezes": freezes}


def _interval_overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def inspect_panel_black_flashes_and_source_freezes(
    rendered_path: str | Path,
    *,
    panel_roi: Optional[Tuple[int, int, int, int]] = None,
    source_segments: Sequence[Mapping[str, Any]] = (),
    allow_source_static_slides: bool = False,
    max_freeze_sec: float = 2.5,
    expected_fps: float = 30.0,
) -> Dict[str, Any]:
    """Detect >=1-frame ROI black panel flashes and classify source-static slides vs inserted renderer freezes."""
    target = Path(rendered_path).resolve()
    probe = probe_media_artifact(target)
    total_dur = float((probe.get("video") or {}).get("duration_sec") or probe["container_duration_sec"])
    min_black_sec = max(0.015, round(0.75 / max(12.0, float(expected_fps)), 4))

    out_scan = _run_black_and_freeze_probe(
        target, roi=panel_roi, min_black_sec=min_black_sec,
        min_freeze_sec=max_freeze_sec, total_dur_fallback=total_dur,
    )

    mapped_src_blacks: List[Tuple[float, float]] = []
    mapped_src_freezes: List[Tuple[float, float]] = []
    for seg in source_segments or ():
        src_p_raw = seg.get("source_path")
        if not src_p_raw or not Path(str(src_p_raw)).is_file():
            continue
        s0, s1 = float(seg["source_start_sec"]), float(seg["source_end_sec"])
        r0 = float(seg["render_start_sec"])
        seg_dur = max(0.05, round(s1 - s0, 4))
        src_scan = _run_black_and_freeze_probe(
            Path(str(src_p_raw)).resolve(),
            start_sec=s0,
            duration_sec=seg_dur,
            roi=None,
            min_black_sec=min_black_sec,
            min_freeze_sec=max(1.25, round(max_freeze_sec * 0.65, 2)),
            total_dur_fallback=seg_dur,
        )
        for bs, be, _ in src_scan["blacks"]:
            mapped_src_blacks.append((round(r0 + bs, 4), round(r0 + be, 4)))
        for fs, fe in src_scan["freezes"]:
            mapped_src_freezes.append((round(r0 + fs, 4), round(r0 + fe, 4)))

    inserted_blacks: List[Dict[str, float]] = []
    source_matched_blacks: List[Dict[str, float]] = []
    tol_b = max(0.07, 2.0 / max(12.0, float(expected_fps)))
    for bs, be, bdur in out_scan["blacks"]:
        matched = any(_interval_overlap(bs, be, sb0 - tol_b, sb1 + tol_b) > 0.0 for sb0, sb1 in mapped_src_blacks)
        rec = {"start_sec": bs, "end_sec": be, "duration_sec": bdur}
        if matched:
            source_matched_blacks.append(rec)
        else:
            inserted_blacks.append(rec)

    source_static_freezes: List[Dict[str, float]] = []
    unexplained_freezes: List[Dict[str, float]] = []
    tol_f = 0.30
    for fs, fe in out_scan["freezes"]:
        span = max(1e-4, fe - fs)
        covered = sum(_interval_overlap(fs, fe, sf0 - tol_f, sf1 + tol_f) for sf0, sf1 in mapped_src_freezes)
        rec = {"start_sec": fs, "end_sec": fe, "duration_sec": round(fe - fs, 4)}
        if allow_source_static_slides and (covered / span) >= 0.75:
            source_static_freezes.append(rec)
        else:
            unexplained_freezes.append(rec)

    failure_reasons: List[str] = []
    if out_scan["returncode"] != 0:
        failure_reasons.append("panel_roi_decode_failed")
    if inserted_blacks:
        failure_reasons.append("inserted_black_panel_flashes_detected")
    if unexplained_freezes:
        failure_reasons.append("unexplained_frozen_segments_detected")

    return {
        "ok": len(failure_reasons) == 0,
        "panel_roi": list(panel_roi) if panel_roi is not None else None,
        "min_black_duration_sec": min_black_sec,
        "allow_source_static_slides": bool(allow_source_static_slides),
        "inserted_black_panel_flash_count": len(inserted_blacks),
        "inserted_black_panel_flashes": inserted_blacks,
        "source_matched_black_intervals": source_matched_blacks,
        "source_static_freeze_count": len(source_static_freezes),
        "source_static_freeze_intervals": source_static_freezes,
        "unexplained_freeze_count": len(unexplained_freezes),
        "unexplained_freeze_intervals": unexplained_freezes,
        "failure_reasons": failure_reasons,
    }


def resolve_r11_audio_bed_policy(
    requested_music_song: Optional[AntifaFMSongRecord | Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Enforce 012 R11 music rule: authorized local Antifa FM catalog asset ONLY, else strict narration_only."""
    if requested_music_song is None:
        return {
            "audio_mode": "narration_only",
            "added_music": False,
            "authorized_song_id": None,
            "audio_rights_basis": "original_r11_narration_without_added_music",
        }

    if isinstance(requested_music_song, AntifaFMSongRecord):
        rights_state = requested_music_song.rights_state
        basis = requested_music_song.audio_rights_basis
        audio_path = requested_music_song.audio_path
        song_id = requested_music_song.song_id
    elif isinstance(requested_music_song, Mapping):
        rights_state = str(requested_music_song.get("rights_state") or "")
        basis = str(requested_music_song.get("audio_rights_basis") or "")
        audio_path = str(requested_music_song.get("audio_path") or "")
        song_id = str(requested_music_song.get("song_id") or "")
    else:
        raise PermissionError("Invalid requested_music_song type")

    if rights_state != "RIGHTS_VERIFIED" or basis != "012_owned_suno_antifafm_catalog" or not song_id.strip():
        raise PermissionError("unverified_or_non_antifafm_music_refused")

    p = Path(audio_path)
    if not audio_path or "://" in audio_path or p.is_symlink() or not p.is_file():
        return {
            "audio_mode": "narration_only",
            "added_music": False,
            "authorized_song_id": None,
            "fallback_reason": "local_antifafm_asset_unavailable_using_narration_only",
            "audio_rights_basis": "original_r11_narration_without_added_music",
        }

    return {
        "audio_mode": "authorized_original_local_antifafm_music",
        "added_music": True,
        "authorized_song_id": song_id.strip(),
        "audio_path": str(p.resolve()),
        "audio_rights_basis": basis,
    }


def plan_r11_channel_variants_and_shorts(
    *,
    source_sha256: str,
    vtt_sha256: str,
    formal_destination_releases: Optional[Mapping[str, Mapping[str, Any]]] = None,
    spoken_cta_clearance: Optional[Mapping[str, Any]] = None,
    requested_music_by_channel: Optional[Mapping[str, Any]] = None,
    consumed_upload_lineages: Iterable[str] = (),
) -> Dict[str, Any]:
    """Coordinate disjoint R11 channel variants & Shorts with Move2Japan->UnDaoDu->AntifaFM priority and 1-owner-per-destination gate."""
    norm_src = str(source_sha256 or "").strip().lower()
    norm_vtt = str(vtt_sha256 or "").strip().lower()
    if not (re.fullmatch(r"[0-9a-f]{64}", norm_src) and re.fullmatch(r"[0-9a-f]{64}", norm_vtt)):
        raise ValueError("source_sha256 and vtt_sha256 must be 64-hex SHA-256 digests")

    cta_cleared = (
        isinstance(spoken_cta_clearance, Mapping)
        and spoken_cta_clearance.get("schema") == "r11_spoken_cta_public_clearance.v1"
        and spoken_cta_clearance.get("principal") == "012"
        and spoken_cta_clearance.get("cleared_for_public") is True
        and str(spoken_cta_clearance.get("source_sha256") or "").strip().lower() == norm_src
    )
    spoken_cta_hold = not cta_cleared
    releases = dict(formal_destination_releases or {})
    music_map = dict(requested_music_by_channel or {})
    consumed = {str(x).strip() for x in (consumed_upload_lineages or ()) if str(x).strip()}

    channel_specs: Dict[str, Dict[str, Any]] = {
        "move2japan": {
            "framing": "Local economy & Japan oyadori/junkei culinary tradition example (Chuck Chuck Chickens) + open-source FoundUps alpha model",
            "primary_cta": "https://foundups.com",
            "hashtags": ["#Move2Japan", "#Foundups", "#JapanEconomy", "#OpenSource", "#AIAgents"],
            "priority_shorts": ["r11-short-02-chuckchuck-oyadori", "r11-short-01-corporate-wrapper", "r11-short-03-roc-vs-roi"],
        },
        "undaodu": {
            "framing": "Founder & Return on Compute (ROC) vs ROI architecture question, strictly separating alpha proposals from measured results",
            "primary_cta": "https://foundups.com",
            "hashtags": ["#UnDaoDu", "#Foundups", "#ReturnOnCompute", "#OpenSource", "#AIAgents"],
            "priority_shorts": ["r11-short-03-roc-vs-roi", "r11-short-01-corporate-wrapper", "r11-short-02-chuckchuck-oyadori"],
        },
        "antifafm": {
            "framing": "Replacing closed corporate wrappers with open-source member-compute coordination; narration-only or verified local AntifaFM catalog",
            "primary_cta": "https://foundups.com",
            "hashtags": ["#antifaFM", "#Foundups", "#OpenSource", "#AIAgents", "#DistributedCompute"],
            "priority_shorts": ["r11-short-01-corporate-wrapper", "r11-short-03-roc-vs-roi", "r11-short-02-chuckchuck-oyadori"],
        },
    }

    plans: List[Dict[str, Any]] = []
    for rank, (ch_key, ch_id) in enumerate(R11_NAMED_CHANNEL_PRIORITY, start=1):
        spec = channel_specs[ch_key]
        if any(bad in spec["primary_cta"].lower() for bad in DISALLOWED_EXTERNAL_DOMAINS):
            raise ValueError(f"Disallowed domain in CTA for {ch_key}")

        audio_policy = resolve_r11_audio_bed_policy(music_map.get(ch_key))
        rel = releases.get(ch_key)
        lineage_key = f"r11:{ch_id}:{norm_src[:16]}"
        is_dup = lineage_key in consumed
        formally_released = (
            isinstance(rel, Mapping)
            and rel.get("schema") == "r11_destination_release.v1"
            and rel.get("released_by_incumbent") is True
            and rel.get("incumbent_ticket") == "SOCIAL-R11-LAUNCH-20270101"
            and rel.get("channel_id") == ch_id
            and rel.get("oauth_channel_qualified") is True
            and str(rel.get("source_sha256") or "").strip().lower() == norm_src
            and rel.get("dedupe_cleared") is True
            and not is_dup
        )

        holds: List[str] = ["independent_non_author_av_review_pending"]
        if spoken_cta_hold:
            holds.append("intermittent_spoken_cta_public_release_hold")
        if not formally_released:
            holds.append("destination_retained_by_social_r11_incumbent_or_oauth_unqualified")
        if is_dup:
            holds.append("duplicate_destination_lineage_blocked")

        plans.append({
            "priority_rank": rank,
            "channel_key": ch_key,
            "channel_id": ch_id,
            "one_publishing_owner": "YT-VIDEO-LAB-20261224" if formally_released else "SOCIAL-R11-LAUNCH-20270101",
            "preparation_owner": "YT-VIDEO-LAB-20261224",
            "destination_formally_released": formally_released,
            "upload_execution_permitted": formally_released,
            "duplicate_lineage_blocked": is_dup,
            "intermittent_spoken_cta_hold": spoken_cta_hold,
            "public_release_eligible": bool(formally_released and not spoken_cta_hold),
            "max_permitted_visibility": "private" if spoken_cta_hold else "unlisted_or_scheduled_per_grant",
            "audio_policy": audio_policy,
            "seo_framing": spec["framing"],
            "approved_primary_cta": spec["primary_cta"],
            "recommended_hashtags": spec["hashtags"],
            "priority_shorts": spec["priority_shorts"],
            "release_hold_reasons": holds,
        })

    return {
        "schema": "r11_channel_variant_and_short_coordination.v1",
        "source_sha256": norm_src,
        "vtt_sha256": norm_vtt,
        "foundups_original_lock": {
            "channel_key": "foundups",
            "channel_id": FOUNDUPS_CHANNEL_ID,
            "video_id": FOUNDUPS_PUBLIC_R11_VIDEO_ID,
            "state": "PUBLIC_ORIGINAL_COMPLETE_NO_REUPLOAD",
            "owner_title_locked": True,
            "disturb_captions_or_thumbnail": False,
            "upload_execution_permitted": False,
        },
        "intermittent_spoken_cta_hold": spoken_cta_hold,
        "ordered_named_destinations": plans,
    }


def draw_shorts_safe_segment_overlay_png(
    path: Path,
    seg: Any,
    caption_text: str,
    *,
    font_loader: Any,
    mode: str = "framed_archival",
    draw_chrome: bool = True,
) -> None:
    """Render 1080x1920 RGBA transparent Shorts-UI-safe overlay (zero black cutout under video, x<=888, y<=1440)."""
    portrait_card = mode in {"full_bleed_portrait", "safe_rail_portrait"}
    y_cursor = seg.caption_y if seg.caption_y is not None else (945 if mode == "safe_rail_portrait" else 1045)
    if y_cursor < 250 or y_cursor > 1260:
        raise ValueError(f"caption_y={y_cursor} violates Shorts safe-zone [250..1260]")

    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if draw_chrome:
        f_hdr = font_loader(27 if portrait_card else 28, bold=True)
        f_yr = font_loader(26 if portrait_card else 28, bold=True)
        f_cred = font_loader(23 if portrait_card else 24, bold=False)
        if portrait_card:
            if mode == "safe_rail_portrait":
                draw.rectangle([70, 254, 830, 1602], outline=(229, 154, 60, 190), width=2)
            draw.rounded_rectangle([56, 108, 904, 240], radius=16, fill=(11, 19, 27, 198), outline=(229, 154, 60, 195), width=2)
            draw.text((76, 124), seg.header_left.upper(), font=f_hdr, fill=(229, 154, 60, 255))
            yr_bbox = draw.textbbox((0, 0), seg.header_right, font=f_yr)
            draw.text((884 - (yr_bbox[2] - yr_bbox[0]), 124), seg.header_right, font=f_yr, fill=(214, 222, 230, 255))
            draw.line([(76, 172), (884, 172)], fill=(229, 154, 60, 170), width=2)
            draw.text((76, 188), seg.credit_line, font=f_cred, fill=(186, 198, 210, 255))
        else:
            draw.rectangle([70, 254, 890, 870], outline=(229, 154, 60, 190), width=2)
            draw.text((72, 128), seg.header_left.upper(), font=f_hdr, fill=(229, 154, 60, 255))
            yr_bbox = draw.textbbox((0, 0), seg.header_right, font=f_yr)
            draw.text((888 - (yr_bbox[2] - yr_bbox[0]), 128), seg.header_right, font=f_yr, fill=(214, 222, 230, 255))
            draw.line([(72, 182), (888, 182)], fill=(229, 154, 60, 170), width=3)
            draw.text((72, 896), seg.credit_line, font=f_cred, fill=(168, 182, 196, 255))

    if caption_text.strip():
        x_left = 76 if portrait_card else 72
        fitted = fit_verbatim_caption_lines(
            caption_text,
            font_loader=font_loader,
            portrait_card=portrait_card,
            x_left=x_left,
            max_text_right_x=884 if portrait_card else 888,
            y_cursor=y_cursor,
            max_caption_bottom_y=1440,
        )
        f_cap, step = fitted["font"], int(fitted["line_step"])
        if portrait_card:
            box_h = len(fitted["lines"]) * step + 26
            draw.rounded_rectangle([56, y_cursor - 14, 904, y_cursor + box_h - 14], radius=16, fill=(11, 19, 27, 212), outline=(229, 154, 60, 165), width=2)
            for line in fitted["lines"]:
                draw.text((76, y_cursor), line, font=f_cap, fill=(246, 246, 240, 255))
                y_cursor += step
        else:
            for line in fitted["lines"]:
                draw.text((74, y_cursor + 2), line, font=f_cap, fill=(0, 0, 0, 210))
                draw.text((72, y_cursor), line, font=f_cap, fill=(246, 246, 240, 255))
                y_cursor += step
    img.save(path, format="PNG")
