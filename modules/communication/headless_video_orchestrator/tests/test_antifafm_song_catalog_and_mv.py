# -*- coding: utf-8 -*-
"""Offline unit & FFmpeg integration tests for AntifaFM 300-song catalog & LEGO/clip MV factory."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import pytest

from modules.communication.headless_video_orchestrator.src.antifafm_song_catalog import (
    AntifaFMSongRecord,
    AntifaFMSongRotationLedger,
    discover_antifafm_songs,
)
from modules.communication.headless_video_orchestrator.src.lego_music_video_factory import (
    render_antifafm_music_video,
)
from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    run_media_cmd,
)


def _synth_mp3(path: Path, *, duration_sec: float = 6.0, freq_hz: int = 330) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=frequency={freq_hz}:sample_rate=44100:duration={duration_sec:.2f}",
            "-af", "volume=0.35",
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(path),
        ],
        timeout=30,
    )
    return path


def _synth_broll_mp4(path: Path, *, duration_sec: float = 4.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=24:duration={duration_sec:.2f}",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            str(path),
        ],
        timeout=30,
    )
    return path


def test_discover_songs_and_non_repeating_rotation_across_catalog(tmp_path: Path) -> None:
    audio_dir = tmp_path / "suno_audio_cache"
    _synth_mp3(audio_dir / "song-001.mp3", duration_sec=6.0)
    _synth_mp3(audio_dir / "song-002.mp3", duration_sec=6.0, freq_hz=440)
    _synth_mp3(audio_dir / "song-003.mp3", duration_sec=6.0, freq_hz=520)

    ffcpln_db = tmp_path / "ffcpln_lyrics.db"
    conn = sqlite3.connect(str(ffcpln_db))
    conn.execute(
        "CREATE TABLE unique_lyrics (lyrics_hash TEXT PRIMARY KEY, lyrics TEXT, canonical_title TEXT, word_count INT, created_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE song_lyrics_map (song_id TEXT PRIMARY KEY, lyrics_hash TEXT, title TEXT, artist TEXT, confidence REAL, style TEXT, duration_sec INT, transcribed_at TEXT)"
    )
    conn.execute(
        "INSERT INTO unique_lyrics VALUES ('h1', 'Wake up 0102\nBreak the wheel', 'Digital Dawn', 6, '2026-12-25')"
    )
    conn.execute(
        "INSERT INTO unique_lyrics VALUES ('h2', 'Antifa FM on the air\nSignal clear', 'Radio Signal', 7, '2026-12-25')"
    )
    conn.execute(
        "INSERT INTO song_lyrics_map VALUES ('song-001', 'h1', 'Digital Dawn (Remastered)', 'UnDaoDu', 0.94, 'synthwave', 6, '2026-12-25')"
    )
    conn.execute(
        "INSERT INTO song_lyrics_map VALUES ('song-002', 'h2', 'Radio Signal', 'UnDaoDu', 0.89, 'industrial', 6, '2026-12-25')"
    )
    conn.commit()
    conn.close()

    ms_db = tmp_path / "lyrics_cache.db"
    conn2 = sqlite3.connect(str(ms_db))
    conn2.execute(
        "CREATE TABLE modules_lyrics_cache (cache_key TEXT PRIMARY KEY, artist TEXT, title TEXT, lyrics_json TEXT, source TEXT, line_count INT, cached_at TEXT)"
    )
    conn2.execute(
        "INSERT INTO modules_lyrics_cache VALUES ('undaodu|digital dawn', 'UnDaoDu', 'digital dawn', ?, 'whisper-stt', 2, '2026-12-25')",
        (json.dumps([[500, "Wake up 0102"], [3000, "Break the wheel"]]),),
    )
    conn2.commit()
    conn2.close()

    songs = discover_antifafm_songs(
        audio_cache_dir=audio_dir,
        ffcpln_db_path=ffcpln_db,
        lyrics_cache_db_path=ms_db,
    )
    assert len(songs) == 3
    # Whisper-STT millisecond track ranks #1, proportional FFCPLN track #2, untranscribed MP3 #3
    assert [s.song_id for s in songs] == ["song-001", "song-002", "song-003"]
    assert songs[0].lyric_source == "whisper_stt_ms"
    assert songs[1].lyric_source == "ffcpln_lyrics_proportional"
    assert songs[2].lyric_source == "instrumental_or_untranscribed"

    ledger = AntifaFMSongRotationLedger(tmp_path / "rotation.json")
    picked_ids = []
    for idx in range(3):
        nxt = ledger.select_next_song(songs, format_kind="lego_short", allow_epoch_rollover=False)
        picked_ids.append(nxt.song_id)
        ledger.record_production(
            song_id=nxt.song_id,
            format_kind="lego_short",
            output_video_sha256=f"{idx:064x}",
            output_path=tmp_path / f"out_{idx}.mp4",
        )
    assert picked_ids == ["song-001", "song-002", "song-003"]

    with pytest.raises(StopIteration):
        ledger.select_next_song(songs, format_kind="lego_short", allow_epoch_rollover=False)

    # With allow_epoch_rollover=True, epoch advances to 2 and starts fresh at song-001
    rolled = ledger.select_next_song(songs, format_kind="lego_short", allow_epoch_rollover=True)
    assert rolled.song_id == "song-001"


def test_render_lego_stepped_and_clip_montage_music_videos(tmp_path: Path) -> None:
    mp3 = _synth_mp3(tmp_path / "track.mp3", duration_sec=6.0)
    broll = _synth_broll_mp4(tmp_path / "broll.mp4", duration_sec=3.5)
    song = AntifaFMSongRecord(
        song_id="04443c18-9996",
        title="Signal Over Noise",
        artist="UnDaoDu",
        style="electronic punk",
        audio_path=str(mp3),
        duration_sec=6.0,
        lyrics_text="First brick falls\nSecond brick rises",
        timed_lyrics=((0.4, "First brick falls"), (3.1, "Second brick rises")),
        lyric_source="whisper_stt_ms",
        lyric_confidence=0.95,
    )

    lego_out = tmp_path / "lego_short.mp4"
    lego_prov = render_antifafm_music_video(
        song,
        lego_out,
        visual_mode="lego_stepped",
        orientation="portrait",
        max_duration_sec=5.5,
        stepped_fps=8,
    )
    assert lego_out.is_file()
    assert lego_prov["verification_status"] == "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED"
    assert lego_prov["publish_eligible"] is False

    clip_out = tmp_path / "clip_short.mp4"
    with pytest.raises(PermissionError, match="visual_rights_verified"):
        render_antifafm_music_video(
            song,
            clip_out,
            visual_mode="clip_montage",
            orientation="portrait",
            visual_clip_paths=[broll],
            visual_rights_verified=False,
            max_duration_sec=5.5,
        )

    clip_prov = render_antifafm_music_video(
        song,
        clip_out,
        visual_mode="clip_montage",
        orientation="portrait",
        visual_clip_paths=[broll],
        visual_rights_verified=True,
        max_duration_sec=5.5,
        burn_clip_lyrics=True,
    )
    assert clip_out.is_file()
    assert clip_prov["verification_status"] == "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED"

    # Unverified rights must fail closed before FFmpeg
    unverified_song = AntifaFMSongRecord(
        song_id="bad-rights",
        title="Commercial Track",
        artist="SME",
        style="pop",
        audio_path=str(mp3),
        duration_sec=6.0,
        lyrics_text="",
        timed_lyrics=(),
        lyric_source="instrumental_or_untranscribed",
        lyric_confidence=None,
        rights_state="RIGHTS_PENDING_OFFLINE_REVIEW_ONLY",
    )
    with pytest.raises(PermissionError, match="RIGHTS_VERIFIED"):
        render_antifafm_music_video(unverified_song, tmp_path / "blocked.mp4")

    # Frozen/black B-roll must fail closed on technical verification and remove failed artifact
    frozen_broll = tmp_path / "frozen.mp4"
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=navy:s=1280x720:r=24:d=5.0",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            str(frozen_broll),
        ],
        timeout=30,
    )
    failed_out = tmp_path / "frozen_clip_short.mp4"
    with pytest.raises(RuntimeError, match="FAILED_TECHNICAL_VERIFICATION"):
        render_antifafm_music_video(
            song,
            failed_out,
            visual_mode="clip_montage",
            orientation="portrait",
            visual_clip_paths=[frozen_broll],
            visual_rights_verified=True,
            max_duration_sec=5.0,
            burn_clip_lyrics=False,
        )
    assert not failed_out.exists()
