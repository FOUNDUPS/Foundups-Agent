# -*- coding: utf-8 -*-
"""Offline tests for R11 Short black-flash elimination, 4-line Cue-31 fit, source-static slide classification, and channel-variant prep (S20)."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw
import pytest

from modules.communication.headless_video_orchestrator.src import (
    AntifaFMSongRecord,
    EditorialSegmentSpec,
    VerbatimCaptionCue,
    assemble_editorial_short,
    fit_verbatim_caption_lines,
    inspect_panel_black_flashes_and_source_freezes,
    plan_r11_channel_variants_and_shorts,
    resolve_r11_audio_bed_policy,
)
from modules.communication.headless_video_orchestrator.src.media_signal_audit import run_media_cmd
from modules.communication.headless_video_orchestrator.src.video_lab_assembler import _load_font


def _synth_static_slide_presentation_mp4(path: Path, *, duration_sec: float = 10.0) -> Path:
    """Synthesize a 1280x720 24fps H.264/AAC presentation slide MP4 (static >3.5s per slide + mid-GOP cuts)."""
    s1 = path.parent / "slide_a.png"
    s2 = path.parent / "slide_b.png"
    for p, color, label in ((s1, (26, 52, 84), "SLIDE A"), (s2, (48, 72, 44), "SLIDE B")):
        im = Image.new("RGB", (1280, 720), color)
        dr = ImageDraw.Draw(im)
        dr.rectangle([80, 80, 1200, 640], outline=(230, 180, 70), width=6)
        dr.text((140, 280), label, fill=(245, 245, 240))
        im.save(p, format="PNG")

    half = round(duration_sec * 0.5, 3)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe,lavfi",
            "-loop", "1", "-t", f"{half:.3f}", "-i", str(s1),
            "-loop", "1", "-t", f"{half:.3f}", "-i", str(s2),
            "-f", "lavfi", "-t", f"{duration_sec:.3f}", "-i", "sine=frequency=220:sample_rate=48000",
            "-filter_complex", "[0:v]fps=24,format=yuv420p[v0];[1:v]fps=24,format=yuv420p[v1];[v0][v1]concat=n=2:v=1:a=0[v];[2:a]volume=0.18,aformat=channel_layouts=stereo[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-g", "72", "-pix_fmt", "yuv420p", "-r", "24",
            "-c:a", "aac", "-b:a", "160k", "-shortest", str(path),
        ],
        timeout=90,
    )
    return path


def test_clip2_cue31_four_line_verbatim_fit_and_overflow_fail_closed() -> None:
    cue31 = "Imagine five thousand households spending roughly two million dollars a"
    fitted = fit_verbatim_caption_lines(
        cue31, font_loader=_load_font, portrait_card=False, x_left=72, max_text_right_x=888, y_cursor=1045, max_caption_bottom_y=1440
    )
    assert " ".join(fitted["lines"]).split() == cue31.split()
    assert "dollars" in fitted["lines"][-1] and fitted["lines"][-1].endswith("a")
    assert fitted["bottom_y"] <= 1440

    huge = " ".join(["untruncatable_verbatim_token"] * 30)
    with pytest.raises(ValueError, match="verbatim_caption_safe_zone_overflow"):
        fit_verbatim_caption_lines(huge, font_loader=_load_font)


def test_upfront_invalid_rights_refused_before_any_ffmpeg_invocation(tmp_path: Path) -> None:
    seg = EditorialSegmentSpec(
        source_path=str(tmp_path / "nonexistent.mp4"),
        start_sec=0.0, end_sec=4.0,
        header_left="FoundUps", header_right="ALPHA", credit_line="Source: R11",
    )
    with mock.patch("modules.communication.headless_video_orchestrator.src.video_lab_assembler.run_media_cmd") as m_cmd:
        with pytest.raises(PermissionError, match="Unsupported rights_state"):
            assemble_editorial_short(
                job_id="20270101__foundups__bad-rights__8f7f7db2cdd6",
                target_channel_key="move2japan",
                segments=[seg],
                captions=[],
                output_path=tmp_path / "out.mp4",
                made_for_kids=False,
                contains_synthetic_media=True,
                rights_state="INVALID_RIGHTS_ENUM",
            )
        assert m_cmd.call_count == 0


def test_mid_gop_static_slide_short_renders_zero_black_flashes_and_preserves_cue31(tmp_path: Path) -> None:
    src_mp4 = _synth_static_slide_presentation_mp4(tmp_path / "presentation.mp4", duration_sec=10.0)
    cues = [
        VerbatimCaptionCue(0.0, 1.9, "Imagine five thousand households spending roughly two million dollars a", "approved_r11_vtt_verbatim"),
        VerbatimCaptionCue(1.95, 3.8, "year on eggs, much of it leaving the local economy.", "approved_r11_vtt_verbatim"),
        VerbatimCaptionCue(3.85, 5.9, "And why stop at eggs? In Japan, mature laying hens, called oyadori or junkei,", "approved_r11_vtt_verbatim"),
    ]
    # Trim starting mid-GOP at 1.37s across static slides (>2.5s freeze in source)
    seg = EditorialSegmentSpec(
        source_path=str(src_mp4),
        start_sec=1.37, end_sec=7.47,
        header_left="Move2Japan", header_right="PROPOSED ALPHA MODEL",
        credit_line="Source: approved R11 presentation",
        gain_db=0.0, layout_mode="framed_archival",
    )
    out_mp4 = tmp_path / "repaired_short.mp4"

    # Without allow_source_static_slides=True, static presentation slides (>2.5s) remain gated off
    with pytest.raises(RuntimeError, match="unexplained_frozen_segments_detected"):
        assemble_editorial_short(
            job_id="20270101__move2japan__r11-short-strict__000000000000",
            target_channel_key="move2japan",
            segments=[seg], captions=cues, output_path=tmp_path / "strict_fail.mp4",
            made_for_kids=False, contains_synthetic_media=True,
            rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
            allow_source_static_slides=False,
        )

    # With allow_source_static_slides=True, source-static slides pass while inserted black flashes must be 0
    res = assemble_editorial_short(
        job_id="20270101__move2japan__r11-short-02__000000000000",
        target_channel_key="move2japan",
        segments=[seg], captions=cues, output_path=out_mp4,
        made_for_kids=False, contains_synthetic_media=True,
        rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
        allow_source_static_slides=True,
        intermittent_spoken_cta_hold=True,
    )
    qa = res["verification"]["panel_flash_and_freeze_qa"]
    assert qa["ok"] is True
    assert qa["inserted_black_panel_flash_count"] == 0
    assert res["publish_eligible"] is False
    assert res["intermittent_spoken_cta_hold"] is True
    assert "intermittent_spoken_cta_public_release_hold" in res["release_hold_reasons"]


def test_single_frame_black_panel_flash_and_unexplained_freeze_fail_closed(tmp_path: Path) -> None:
    src_mp4 = _synth_static_slide_presentation_mp4(tmp_path / "src_clean.mp4", duration_sec=6.0)
    # Inject a 1-frame (0.033s at t=2.0s) pure-black film-panel flash inside [72..888, 256..868] on a 1080x1920 navy frame
    flashed_mp4 = tmp_path / "flashed_1frame.mp4"
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe,lavfi",
            "-i", str(src_mp4),
            "-filter_complex",
            "[0:v]fps=30,scale=816:612,pad=1080:1920:72:256:color=#0B131B,"
            "drawbox=x=72:y=256:w=816:h=612:color=black:t=fill:enable='between(t,2.000,2.030)',format=yuv420p[v]",
            "-map", "[v]", "-map", "0:a:0",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-shortest", str(flashed_mp4),
        ],
        timeout=90,
    )
    qa_flash = inspect_panel_black_flashes_and_source_freezes(
        flashed_mp4,
        panel_roi=(72, 256, 816, 612),
        source_segments=[{"source_path": str(src_mp4), "source_start_sec": 0.0, "source_end_sec": 6.0, "render_start_sec": 0.0}],
        allow_source_static_slides=True,
        expected_fps=30.0,
    )
    assert qa_flash["ok"] is False
    assert qa_flash["inserted_black_panel_flash_count"] >= 1
    assert "inserted_black_panel_flashes_detected" in qa_flash["failure_reasons"]


def test_r11_channel_variant_priority_single_writer_music_rights_and_spoken_cta_hold(tmp_path: Path) -> None:
    src_sha = "8f7f7db2cdd68a0a890bc96759f39ada38d62a619cd06aaa885c7f59e90ec6f9"
    vtt_sha = "b8f139aa670d8df096dfdb4f926245e08dfaa53e5bfc724a23969ca42cfaf471"

    # 1. Default coordination: Move2Japan -> UnDaoDu -> Antifa FM, SOCIAL-R11 retained, narration_only, spoken CTA hold active
    plan = plan_r11_channel_variants_and_shorts(source_sha256=src_sha, vtt_sha256=vtt_sha)
    assert plan["foundups_original_lock"]["video_id"] == "t75gG4gMgVE"
    assert plan["foundups_original_lock"]["owner_title_locked"] is True
    assert plan["foundups_original_lock"]["upload_execution_permitted"] is False
    assert plan["intermittent_spoken_cta_hold"] is True
    dests = plan["ordered_named_destinations"]
    assert [d["channel_key"] for d in dests] == ["move2japan", "undaodu", "antifafm"]
    for d in dests:
        assert d["one_publishing_owner"] == "SOCIAL-R11-LAUNCH-20270101"
        assert d["upload_execution_permitted"] is False
        assert d["public_release_eligible"] is False
        assert d["max_permitted_visibility"] == "private"
        assert d["audio_policy"]["audio_mode"] == "narration_only"
        assert d["approved_primary_cta"] == "https://foundups.com"
        assert "intermittent_spoken_cta_public_release_hold" in d["release_hold_reasons"]

    # 2. Unverified or external music rejected fail-closed; missing local AntifaFM MP3 falls back to narration_only; verified local MP3 passes
    with pytest.raises(PermissionError, match="unverified_or_non_antifafm_music_refused"):
        resolve_r11_audio_bed_policy({"song_id": "ext1", "rights_state": "UNVERIFIED", "audio_rights_basis": "external", "audio_path": "x.mp3"})

    missing_song = AntifaFMSongRecord(
        song_id="afm_missing", title="Missing Local MP3", artist="UnDaoDu", style="Radio",
        audio_path=str(tmp_path / "absent.mp3"), duration_sec=60.0, lyrics_text="", timed_lyrics=(),
        lyric_source="none", lyric_confidence=None,
    )
    fb_pol = resolve_r11_audio_bed_policy(missing_song)
    assert fb_pol["audio_mode"] == "narration_only" and fb_pol["added_music"] is False

    local_mp3 = tmp_path / "owned_antifafm.mp3"
    local_mp3.write_bytes(b"ID3_SYNTHETIC_LOCAL_ASSET")
    valid_song = AntifaFMSongRecord(
        song_id="afm_001", title="Eat The Wrapper", artist="UnDaoDu", style="AntifaFM",
        audio_path=str(local_mp3), duration_sec=45.0, lyrics_text="", timed_lyrics=(),
        lyric_source="none", lyric_confidence=None,
    )

    # 3. Formal release receipt transfers single-writer upload eligibility ONLY for that qualified channel while keeping private spoken-CTA ceiling
    released_plan = plan_r11_channel_variants_and_shorts(
        source_sha256=src_sha,
        vtt_sha256=vtt_sha,
        formal_destination_releases={
            "move2japan": {
                "schema": "r11_destination_release.v1",
                "released_by_incumbent": True,
                "incumbent_ticket": "SOCIAL-R11-LAUNCH-20270101",
                "channel_id": "UC-LSSlOZwpGIRIYihaz8zCw",
                "oauth_channel_qualified": True,
                "source_sha256": src_sha,
                "dedupe_cleared": True,
            }
        },
        requested_music_by_channel={"antifafm": valid_song},
    )
    m2j, und, afm = released_plan["ordered_named_destinations"]
    assert m2j["one_publishing_owner"] == "YT-VIDEO-LAB-20261224" and m2j["upload_execution_permitted"] is True
    assert m2j["max_permitted_visibility"] == "private" and m2j["public_release_eligible"] is False
    assert und["one_publishing_owner"] == "SOCIAL-R11-LAUNCH-20270101" and und["upload_execution_permitted"] is False
    assert afm["audio_policy"]["audio_mode"] == "authorized_original_local_antifafm_music"
