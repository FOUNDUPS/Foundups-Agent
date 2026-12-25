# -*- coding: utf-8 -*-
"""Offline unit & FFmpeg integration tests for YouTube DAE daily content feeder (S09B)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import pytest

from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    run_media_cmd,
)
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder import (
    evaluate_channel_wsp15_spool_with_daily_feeder,
    execute_daily_channel_mint,
)
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_feeder_policy import (
    DailyFeederLedger,
    discover_channel_mint_candidate,
    load_feeder_policy,
    resolve_channel_feeder_profile,
)


def _synth_mp3(path: Path, *, duration_sec: float = 7.0, freq_hz: int = 330) -> Path:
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


def _synth_source_mp4(path: Path, *, duration_sec: float = 12.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=30:duration={duration_sec:.2f}",
            "-f", "lavfi", "-i", f"sine=frequency=280:sample_rate=48000:duration={duration_sec:.2f}",
            "-af", "volume=0.28",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            str(path),
        ],
        timeout=30,
    )
    return path


def test_declarative_policy_excludes_us_story_time_and_made_for_kids_without_hardcoding(tmp_path: Path) -> None:
    policy = load_feeder_policy()
    story = {
        "key": "us_story_time",
        "id": "UCfo9NxwyjAQvaVn3cEjXT4g",
        "name": "Us Story Time",
        "shorts": {"made_for_kids": True},
        "video_lab": {"custom_note": "preserved"},
    }
    prof = resolve_channel_feeder_profile(story, policy=policy)
    assert prof["enabled"] is False
    assert prof["custom_note"] == "preserved"

    # Even an arbitrary new channel marked made_for_kids=True is disabled declaratively
    new_kids = {
        "key": "preschool_alpha",
        "id": "UC1111111111111111111111",
        "shorts": {"made_for_kids": True},
        "video_lab": {"enabled": True},
    }
    assert resolve_channel_feeder_profile(new_kids, policy=policy)["enabled"] is False

    # With feeder enabled globally, us_story_time still reaches channel_complete_timeout
    sched_dir = tmp_path / "sched"
    idx_dir = tmp_path / "idx"
    sched_dir.mkdir()
    idx_dir.mkdir()
    (idx_dir / "_channel_index_audit.json").write_text(
        json.dumps({"us_story_time": {"channel_id": story["id"], "settled_empty": True}}),
        encoding="utf-8",
    )
    ev = evaluate_channel_wsp15_spool_with_daily_feeder(
        story,
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        schedule_cache={"us_story_time": {"channel_id": story["id"], "inventory_complete": True, "last_unlisted_count": 0}},
        comments_gate={"comments_stop_active": True},
        pipe_target=20,
        video_lab_enabled=True,
        feeder_policy=policy,
        feeder_ledger=DailyFeederLedger(tmp_path / "ledger.json"),
    )
    assert ev["all_goals_complete"] is True
    assert ev["wsp15_next_action"]["stage"] == "channel_complete_timeout"


def test_antifafm_daily_mint_rotates_songs_and_enforces_one_per_day_quota(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder.stop_active",
        lambda _scope="global": False,
    )
    song_root = tmp_path / "antifafm_data"
    _synth_mp3(song_root / "suno_audio_cache" / "track-a.mp3", duration_sec=7.0, freq_hz=330)
    _synth_mp3(song_root / "suno_audio_cache" / "track-b.mp3", duration_sec=7.0, freq_hz=440)

    conn = sqlite3.connect(str(song_root / "ffcpln_lyrics.db"))
    conn.execute("CREATE TABLE unique_lyrics (lyrics_hash TEXT PRIMARY KEY, lyrics TEXT, canonical_title TEXT, word_count INT, created_at TEXT)")
    conn.execute("CREATE TABLE song_lyrics_map (song_id TEXT PRIMARY KEY, lyrics_hash TEXT, title TEXT, artist TEXT, confidence REAL, style TEXT, duration_sec INT, transcribed_at TEXT)")
    conn.execute("INSERT INTO unique_lyrics VALUES ('ha', 'Brick by brick\nSignal rises', 'Brick Signal', 5, '2026-12-25')")
    conn.execute("INSERT INTO unique_lyrics VALUES ('hb', 'Second wave\nRadio free', 'Second Wave', 4, '2026-12-25')")
    conn.execute("INSERT INTO song_lyrics_map VALUES ('track-a', 'ha', 'Brick Signal', 'UnDaoDu', 0.96, 'punk', 7, '2026-12-25')")
    conn.execute("INSERT INTO song_lyrics_map VALUES ('track-b', 'hb', 'Second Wave', 'UnDaoDu', 0.92, 'synth', 7, '2026-12-25')")
    conn.commit()
    conn.close()

    ledger = DailyFeederLedger(tmp_path / "feeder_ledger.json")
    rot_path = tmp_path / "song_rotation.json"
    antifa_ch = {
        "key": "antifafm",
        "id": "UCVSmg5aOhP4tnQ9KFUg97qA",
        "name": "antifaFM",
        "timezone": "UTC",
        "video_lab": {"short_target_duration_sec": 6.0},
    }
    day1 = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)
    day2 = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)

    res1 = execute_daily_channel_mint(
        antifa_ch,
        staging_dir=tmp_path / "staged",
        ledger=ledger,
        song_data_root=song_root,
        song_rotation_ledger_path=rot_path,
        scheduler_mem_dir=tmp_path / "sched",
        now_utc=day1,
    )
    assert res1["ok"] is True
    assert res1["status"] == "staged_local"
    assert res1["source_id"] == "track-a"
    assert Path(res1["output_path"]).is_file()

    # Second call on the same day hits 1/day quota
    dup_day = execute_daily_channel_mint(
        antifa_ch,
        staging_dir=tmp_path / "staged",
        ledger=ledger,
        song_data_root=song_root,
        song_rotation_ledger_path=rot_path,
        scheduler_mem_dir=tmp_path / "sched",
        now_utc=day1,
    )
    assert dup_day["status"] == "daily_quota_reached"

    # Next day rotates to track-b without repeating track-a
    res2 = execute_daily_channel_mint(
        antifa_ch,
        staging_dir=tmp_path / "staged",
        ledger=ledger,
        song_data_root=song_root,
        song_rotation_ledger_path=rot_path,
        scheduler_mem_dir=tmp_path / "sched",
        now_utc=day2,
    )
    assert res2["ok"] is True
    assert res2["source_id"] == "track-b"
    assert res2["output_video_sha256"] != res1["output_video_sha256"]


def test_cross_archive_eduit_foundups_and_move2japan_hornet_routing_and_studio_upload(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder.stop_active",
        lambda _scope="global": False,
    )
    idx_dir = tmp_path / "video_index"
    cache_dir = tmp_path / "video_cache"
    idx_dir.mkdir()
    cache_dir.mkdir()

    # Catalog has an UnDaoDu non-EDUIT video and an UnDaoDu EDUIT/eSingularity video
    eduit_vid = "fk5ZwzIDIFk"
    other_vid = "zzzzzzzzzz1"
    hornet_vid = "HornetVid01"
    m2j_top_vid = "TopM2JVid02"
    catalog = [
        {
            "foundup_id": "undaodu",
            "videos": [
                {"video_id": other_vid, "title": "Quiet meditation walk in snow", "duration_seconds": 60},
                {"video_id": eduit_vid, "title": "Eduit: The vision for eSingularity", "duration_seconds": 120},
            ],
        },
        {
            "foundup_id": "move2japan",
            "videos": [
                {"video_id": hornet_vid, "title": "Tracking Giant Hornet Vespa Mandarinia nest", "duration_seconds": 90},
                {"video_id": m2j_top_vid, "title": "Best of Move2Japan: Buying an Akiya in Fukui", "duration_seconds": 90},
            ],
        },
    ]
    cat_path = tmp_path / "mall-video-catalog.json"
    cat_path.write_text(json.dumps(catalog), encoding="utf-8")

    # Move2Japan RSI view cohort ranks HornetVid01 #1 and TopM2JVid02 #2
    (idx_dir / "move2japan").mkdir()
    (idx_dir / "move2japan" / "_rsi_view_cohort.json").write_text(
        json.dumps({"top_video_ids": [hornet_vid, m2j_top_vid]}),
        encoding="utf-8",
    )

    ledger = DailyFeederLedger(tmp_path / "ledger.json")
    foundups_ch = {"key": "foundups", "id": "UCSNTUXjAgpd4sgWYP0xoJgw", "timezone": "UTC", "video_lab": {"short_target_duration_sec": 8.0}}
    m2j_ch = {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw", "timezone": "UTC"}
    hornet_ch = {"key": "hornethunter", "id": "UC_lY08knSkEV5FCZj9Xf37A", "timezone": "UTC"}

    # FoundUps discovers EDUIT video from undaodu archive, ignoring non-EDUIT meditation clip
    cand_fup = discover_channel_mint_candidate(
        foundups_ch, ledger=ledger, index_root=idx_dir, video_cache_dir=cache_dir, catalog_path=cat_path
    )
    assert cand_fup is not None
    assert cand_fup["source_channel_key"] == "undaodu"
    assert cand_fup["source_id"] == eduit_vid
    assert cand_fup["pc_media_ready"] is False

    # Move2Japan routes HornetVid01 away to HornetHunter and selects TopM2JVid02
    cand_m2j = discover_channel_mint_candidate(
        m2j_ch, ledger=ledger, index_root=idx_dir, video_cache_dir=cache_dir, catalog_path=cat_path
    )
    assert cand_m2j is not None
    assert cand_m2j["source_id"] == m2j_top_vid

    cand_hh = discover_channel_mint_candidate(
        hornet_ch, ledger=ledger, index_root=idx_dir, video_cache_dir=cache_dir, catalog_path=cat_path
    )
    assert cand_hh is not None
    assert cand_hh["source_id"] == hornet_vid

    # Cache EDUIT video on PC -> execute_daily_channel_mint renders Editorial Short and uploads as Unlisted
    _synth_source_mp4(cache_dir / f"{eduit_vid}.mp4", duration_sec=12.0)
    uploads_called = []

    def _fake_uploader(**kwargs):
        uploads_called.append(kwargs)
        return SimpleNamespace(video_id="UploadedEd1")

    mint_res = execute_daily_channel_mint(
        foundups_ch,
        staging_dir=tmp_path / "staged",
        ledger=ledger,
        index_root=idx_dir,
        video_cache_dir=cache_dir,
        catalog_path=cat_path,
        scheduler_mem_dir=tmp_path / "sched",
        upload_to_studio=True,
        uploader_fn=_fake_uploader,
        now_utc=datetime(2026, 12, 25, 14, 0, tzinfo=timezone.utc),
    )
    assert mint_res["ok"] is True
    assert mint_res["status"] == "uploaded_unlisted"
    assert mint_res["youtube_video_id"] == "UploadedEd1"
    assert "EDUIT / FoundUps:" in mint_res["title"]
    assert f"https://www.youtube.com/watch?v={eduit_vid}" in mint_res["description"]
    assert len(uploads_called) == 1
    assert uploads_called[0]["visibility"] == "unlisted"
    assert uploads_called[0]["allow_public"] is False


def test_wsp15_spool_elevates_feeder_when_unlisted_starved_and_defers_when_pipe_busy(tmp_path: Path, monkeypatch) -> None:
    sched_dir = tmp_path / "sched"
    idx_dir = tmp_path / "idx"
    sched_dir.mkdir()
    idx_dir.mkdir()
    cat_path = tmp_path / "mall.json"
    cat_path.write_text(
        json.dumps([{"foundup_id": "foundups", "videos": [{"video_id": "FupArch0001", "title": "FoundUps 0102 Architecture", "duration_seconds": 60}]}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.video_lab_feeder_policy.DEFAULT_MALL_CATALOG",
        cat_path,
    )
    fup_entry = {
        "id": "UCSNTUXjAgpd4sgWYP0xoJgw",
        "key": "foundups",
        "name": "FoundUps",
        "timezone": "UTC",
        "roles": ["shorts", "indexing"],
        "content_types": ["short"],
    }
    ledger = DailyFeederLedger(tmp_path / "ledger.json")

    # 1. Unlisted backlog depleted (0 < 3) and pipe_deficit > 0 -> P0 MPS=16 (unlisted_buffer_depleted)
    ev_starved = evaluate_channel_wsp15_spool_with_daily_feeder(
        fup_entry,
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        schedule_cache={"foundups": {"channel_id": fup_entry["id"], "inventory_complete": True, "last_unlisted_count": 0}},
        comments_gate={"comments_stop_active": True},
        pipe_target=20,
        video_lab_enabled=True,
        feeder_ledger=ledger,
        catalog_path=cat_path,
    )
    assert ev_starved["wsp15_next_action"]["stage"] == "video_lab_daily_mint"
    assert ev_starved["wsp15_next_action"]["mps_score"] == 16
    assert ev_starved["wsp15_next_action"]["trigger"] == "unlisted_buffer_depleted"

    # 2. Unlisted supply plentiful (10 >= 3) -> schedule_refill (17) & unlisted_pre_optimize (13) rank ahead of daily mint (12)
    ev_plentiful = evaluate_channel_wsp15_spool_with_daily_feeder(
        fup_entry,
        scheduler_mem_dir=sched_dir,
        index_root=idx_dir,
        schedule_cache={"foundups": {"channel_id": fup_entry["id"], "inventory_complete": True, "last_unlisted_count": 10}},
        comments_gate={"comments_stop_active": True},
        pipe_target=20,
        video_lab_enabled=True,
        feeder_ledger=ledger,
        catalog_path=cat_path,
    )
    stages = [t["stage"] for t in ev_plentiful["wsp15_queue"]]
    assert stages[0] == "schedule_refill"
    assert "video_lab_daily_mint" in stages
    mint_item = next(t for t in ev_plentiful["wsp15_queue"] if t["stage"] == "video_lab_daily_mint")
    assert mint_item["mps_score"] == 12
    assert mint_item["trigger"] == "daily_goal_gated_mint"
