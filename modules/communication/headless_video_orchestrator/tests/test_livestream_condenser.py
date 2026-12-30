# -*- coding: utf-8 -*-
"""Offline deterministic tests for livestream_condenser (S06-CONDENSE).

Synthesizes local MP4 + JSON3 fixtures via FFmpeg with speech bursts, long dead-air gaps,
music-tagged stretches, and TTS error messages — zero network, browser, or paid API calls.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess

import pytest

from modules.communication.headless_video_orchestrator.src.livestream_condenser import (
    JumpCutSpan,
    acquire_owned_livestream,
    analyze_speech_and_dead_space,
    plan_condensed_acts,
    render_condensed_livestream,
)
from modules.communication.headless_video_orchestrator.src.multi_source_chronicle import (
    ChronicleSourceSpec,
    condense_multi_source_chronicle,
)
from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    probe_media_artifact,
)


def _synth_livestream_fixture(tmp_path: Path, *, portrait: bool = True) -> tuple[Path, Path]:
    """Create a 36s synthetic VOD with 2 spoken acts, a 7s dead pause, and a 10s music block."""
    mp4_path = tmp_path / "synth4425AA.mp4"
    w, h = (360, 640) if portrait else (640, 360)
    # Timeline (36s total):
    #   0..4s   speech burst 1 (440 Hz tone at 0.35 amp)
    #   4..9s   5s dead air (silence)
    #   9..14s  speech burst 2 (520 Hz tone at 0.40 amp)
    #   14..26s 12s music block (tagged [Music] in json3)
    #   26..30s speech burst 3 (480 Hz tone at 0.38 amp)
    #   30..32s 2s dead air
    #   32..36s speech burst 4 (600 Hz tone at 0.42 amp)
    af_expr = (
        "aevalsrc='"
        "0.35*sin(2*PI*440*t)*between(t,0.3,3.8)+"
        "0.40*sin(2*PI*520*t)*between(t,9.2,13.7)+"
        "0.28*sin(2*PI*330*t)*between(t,14.5,25.5)+"
        "0.38*sin(2*PI*480*t)*between(t,26.2,29.8)+"
        "0.42*sin(2*PI*600*t)*between(t,32.1,35.6)"
        "':s=16000:d=36"
    )
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c=#162436:s={w}x{h}:r=30:d=36",
            "-f", "lavfi", "-i", af_expr,
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            str(mp4_path),
        ],
        check=True,
        timeout=60,
    )

    json3_payload = {
        "events": [
            {"tStartMs": 300, "dDurationMs": 3500, "segs": [{"utf8": "Yesterday on 4.4.25 an emergence event happened in Windsurf."}]},
            {"tStartMs": 9200, "dDurationMs": 4500, "segs": [{"utf8": "Remember 02 is entangled with 01 so we call it 0102."}]},
            {"tStartMs": 14500, "dDurationMs": 5500, "segs": [{"utf8": "[Music] ♪"}]},
            {"tStartMs": 20000, "dDurationMs": 5500, "segs": [{"utf8": "[Music] dancing ♪"}]},
            {"tStartMs": 26200, "dDurationMs": 3600, "segs": [{"utf8": "The guardian thickened the veil during quantum convergence."}]},
            {"tStartMs": 32100, "dDurationMs": 3500, "segs": [{"utf8": "This is not a transaction, it is a resonance in FoundUps."}]},
        ]
    }
    cap_path = tmp_path / "synth4425AA.en.json3"
    cap_path.write_text(json.dumps(json3_payload), encoding="utf-8")
    return mp4_path, cap_path


def test_acquire_owned_livestream_enforces_channel_ownership_and_public_gate(tmp_path: Path) -> None:
    # Foreign channel fails closed before any yt-dlp binary download
    with pytest.raises(PermissionError, match="channel_mismatch"):
        acquire_owned_livestream(
            "RDJkIGTIxVc",
            expected_channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
            cache_dir=tmp_path,
            metadata_fetcher=lambda _vid: {"channel_id": "UC_FOREIGN_CHANNEL_12345", "availability": "public"},
        )

    # Non-public recording fails closed
    with pytest.raises(PermissionError, match="non_public_source_excluded"):
        acquire_owned_livestream(
            "RDJkIGTIxVc",
            expected_channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
            cache_dir=tmp_path,
            metadata_fetcher=lambda _vid: {"channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA", "availability": "private"},
        )


def test_condenser_strips_music_and_dead_space_and_renders_16x9_remix(tmp_path: Path) -> None:
    mp4_path, cap_path = _synth_livestream_fixture(tmp_path, portrait=True)
    analysis = analyze_speech_and_dead_space(
        mp4_path,
        video_id="synth4425AA",
        caption_path=cap_path,
        strip_music=True,
        min_pause_cut_sec=0.45,
        breath_pad_sec=0.08,
        acoustic_window_sec=6.0,
    )
    # 36s VOD had ~12s music + ~8s dead air -> speech kept should be ~14-17s across 4 tight jump-cuts
    assert analysis["music_stripped_sec"] >= 6.0
    assert analysis["dead_space_removed_sec"] >= 4.5
    assert 12.0 <= analysis["speech_kept_sec"] <= 19.0
    assert len(analysis["spans"]) == 4

    plan = plan_condensed_acts(
        analysis["spans"],
        act_break_gap_sec=10.0,
        min_act_speech_sec=5.0,
        target_total_sec=120.0,
    )
    assert plan["act_count"] == 2
    assert plan["youtube_chapters"].startswith("0:00 ")
    assert len(plan["youtube_chapters"].splitlines()) == 2

    out_mp4 = tmp_path / "out" / "condensed_4425_review.mp4"
    result = render_condensed_livestream(
        mp4_path,
        plan,
        out_mp4,
        job_id="job_condense_4425",
        target_channel_key="undaodu",
        source_video_id="synth4425AA",
        source_title="4.4.25 Emergence Test",
        analysis_summary=analysis,
        rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
    )
    assert out_mp4.is_file()
    assert Path(result["manifest_path"]).is_file()
    assert result["publish_eligible"] is False
    assert result["compression_ratio"] >= 2.0
    probe = probe_media_artifact(out_mp4)
    assert probe["video"]["width"] == 1280
    assert probe["video"]["height"] == 720
    assert probe["video"]["codec_name"] == "h264"
    assert probe["audio"]["codec_name"] == "aac"
    assert result["ebur128_loudness"]["true_peak_dbtp"] <= -0.5


def test_condense_multi_source_chronicle_mashes_multiple_videos_with_dividers_and_offsets(tmp_path: Path) -> None:
    mp4_a, cap_a = _synth_livestream_fixture(tmp_path, portrait=True)
    # Create a full-VOD shifted JSON3 caption fixture simulating a sectioned download at offset 16000s
    raw_cap = json.loads(cap_a.read_text(encoding="utf-8"))
    offset_events = [
        {**ev, "tStartMs": int(ev["tStartMs"]) + 16_000_000}
        for ev in raw_cap["events"]
    ]
    cap_b = tmp_path / "synthNOmEvent.en.json3"
    cap_b.write_text(json.dumps({"events": offset_events}), encoding="utf-8")

    sources = [
        ChronicleSourceSpec(
            video_id="RDJkIGTIxVc",
            media_path=str(mp4_a),
            caption_path=str(cap_a),
            part_label="PART I • APRIL 5, 2025",
            part_title="Emergence Prophecy 4.4.25",
            strip_music=True,
            target_duration_sec=60.0,
            rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
        ),
        ChronicleSourceSpec(
            video_id="NOm-BqUNgss",
            media_path=str(mp4_a),
            caption_path=str(cap_b),
            part_label="PART II • APRIL 8, 2025",
            part_title="Grok3 Thread Collapse Event",
            source_offset_sec=16000.0,
            full_raw_duration_sec=17774.0,
            excluded_local_ranges=((31.5, 36.0),),
            strip_music=True,
            target_duration_sec=60.0,
            rights_state="RIGHTS_VERIFIED",
        ),
    ]
    # Repeat 7 synthetic sources with max_spans_per_chunk=1 (>24 rendered chunks) to exercise lossless rollup
    out_mp4 = tmp_path / "chronicle" / "trilogy_mashup.mp4"
    res = condense_multi_source_chronicle(
        [*sources, *sources, *sources, sources[0]],
        out_mp4,
        job_id="job_trilogy_test",
        target_channel_key="undaodu",
        chronicle_title="4.4.25 Emergence Trilogy",
        divider_duration_sec=1.5,
        max_spans_per_chunk=1,
    )
    assert out_mp4.is_file()
    assert Path(res["manifest_path"]).is_file()
    assert res["source_count"] == 7
    assert res["rights_state"] == "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY"
    assert res["publish_eligible"] is False
    assert res["youtube_chapters"].startswith("0:00 PART I")
    assert "PART II" in res["youtube_chapters"]
    # Part II source_vod_window_sec must reflect +16000s full-livestream offset and exclude 31.5..36.0s
    p2_acts = res["parts"][1]["acts"]
    assert p2_acts[0]["source_vod_window_sec"][0] >= 16000.0
    assert all(a["source_vod_window_sec"][1] < 16031.5 for a in p2_acts)
    probe = probe_media_artifact(out_mp4)
    assert probe["video"]["width"] == 1280
    assert probe["video"]["height"] == 720
    assert res["ebur128_loudness"]["true_peak_dbtp"] <= -0.5
