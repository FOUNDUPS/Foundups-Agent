# -*- coding: utf-8 -*-
"""Offline unit & FFmpeg tests for Multi-Channel LIVE-to-Mashup Pipeline & Dual-Pipe Pivot (YT-DAE-S18)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

from modules.communication.headless_video_orchestrator.src import (
    acquire_owned_livestream,
    discover_completed_channel_lives,
    load_or_refresh_live_streams_catalog,
    parse_iso8601_duration,
    probe_media_artifact,
)
from modules.communication.headless_video_orchestrator.src.media_signal_audit import (
    run_media_cmd,
)
from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
    get_priority_historical_unindexed_video_ids,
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
from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_live_mashup import (
    resolve_dynamic_content_type,
)


def _synth_live_mp4(path: Path, *, duration_sec: float = 14.0, freq_hz: int = 240) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=30:duration={duration_sec:.2f}",
            "-f", "lavfi", "-i", f"sine=frequency={freq_hz}:sample_rate=48000:duration={duration_sec:.2f}",
            "-af", "volume=0.30",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            str(path),
        ],
        timeout=40,
    )
    return path


def _synth_mp3(path: Path, *, duration_sec: float = 7.0, freq_hz: int = 330) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=frequency={freq_hz}:sample_rate=44100:duration={duration_sec:.2f}",
            "-af", "volume=0.32",
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(path),
        ],
        timeout=30,
    )
    return path


class _FakeYouTubeLiveAPI:
    def __init__(self, cid: str, items: List[Dict[str, Any]]) -> None:
        self._cid = cid
        self._items = items

    def channels(self) -> Any:
        cid = self._cid

        class _C:
            def list(self, **_kw: Any) -> Any:
                return SimpleNamespace(
                    execute=lambda: {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": f"UU{cid[2:]}"}}}]}
                )

        return _C()

    def playlistItems(self) -> Any:
        items = self._items

        class _P:
            def list(self, **_kw: Any) -> Any:
                return SimpleNamespace(
                    execute=lambda: {"items": [{"contentDetails": {"videoId": it["id"]}} for it in items]}
                )

        return _P()

    def videos(self) -> Any:
        items = self._items

        class _V:
            def list(self, **_kw: Any) -> Any:
                return SimpleNamespace(execute=lambda: {"items": list(items)})

        return _V()


def test_discover_completed_channel_lives_filters_active_shorts_foreign_and_held_ids(tmp_path: Path) -> None:
    assert parse_iso8601_duration("PT2H41M50S") == 9710.0
    assert parse_iso8601_duration("PT45S") == 45.0

    m2j_cid = "UC-LSSlOZwpGIRIYihaz8zCw"
    api_items = [
        {
            "id": "3GcnzyLATzA",
            "snippet": {"channelId": m2j_cid, "title": "Move2Japan Economy & Yen Outlook 2027", "publishedAt": "2026-12-26T10:00:00Z", "liveBroadcastContent": "none"},
            "status": {"privacyStatus": "public"},
            "contentDetails": {"duration": "PT2H4M47S"},
            "liveStreamingDetails": {"actualEndTime": "2026-12-26T12:04:47Z"},
        },
        {
            "id": "CX4oJw_IL6A",  # Held Content ID recording — must be excluded declaratively
            "snippet": {"channelId": m2j_cid, "title": "Merry Christmas stream", "publishedAt": "2026-12-25T10:00:00Z", "liveBroadcastContent": "none"},
            "status": {"privacyStatus": "public"},
            "contentDetails": {"duration": "PT7H29M1S"},
            "liveStreamingDetails": {"actualEndTime": "2026-12-25T17:29:01Z"},
        },
        {
            "id": "LiveNow0001",  # Still live — must be excluded
            "snippet": {"channelId": m2j_cid, "title": "Currently streaming", "publishedAt": "2026-12-27T10:00:00Z", "liveBroadcastContent": "live"},
            "status": {"privacyStatus": "public"},
            "contentDetails": {"duration": "PT1H0M0S"},
            "liveStreamingDetails": {},
        },
        {
            "id": "ShortClip01",  # Short < 600s — must be excluded
            "snippet": {"channelId": m2j_cid, "title": "Short clip", "publishedAt": "2026-12-24T10:00:00Z", "liveBroadcastContent": "none"},
            "status": {"privacyStatus": "public"},
            "contentDetails": {"duration": "PT52S"},
            "liveStreamingDetails": {"actualEndTime": "2026-12-24T10:01:00Z"},
        },
    ]

    lives = discover_completed_channel_lives(
        m2j_cid,
        "move2japan",
        youtube_service=_FakeYouTubeLiveAPI(m2j_cid, api_items),
        excluded_source_ids=("CX4oJw_IL6A",),
    )
    assert [r["video_id"] for r in lives] == ["3GcnzyLATzA"]
    assert lives[0]["duration_sec"] == 7487.0

    cat_file = tmp_path / "video_lab" / "live_streams_catalog.json"
    idx_root = tmp_path / "video_index"
    idx_root.mkdir(parents=True)
    state = load_or_refresh_live_streams_catalog(
        channels=[{"key": "move2japan", "id": m2j_cid, "roles": {"live_check": True}}],
        catalog_path=cat_file,
        allow_network=True,
        service_factory=lambda _cid: _FakeYouTubeLiveAPI(m2j_cid, api_items),
        excluded_source_ids=("CX4oJw_IL6A",),
    )
    assert [r["video_id"] for r in state["channels"]["move2japan"]["lives"]] == ["3GcnzyLATzA"]

    # Feeds unindexed completed LIVEs directly into Phase 2 Ask Studio priority queue
    unindexed = get_priority_historical_unindexed_video_ids(
        m2j_cid, "move2japan", index_root=idx_root, live_catalog_path=cat_file
    )
    assert unindexed == ["3GcnzyLATzA"]


def test_export_own_video_via_studio_dom_and_acquire_fallback_under_studio_lease(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess
    import modules.communication.headless_video_orchestrator.src.livestream_condenser as lc
    import modules.platform_integration.youtube_shorts_scheduler.src.channel_config as cc

    fup_cid = "UCSNTUXjAgpd4sgWYP0xoJgw"
    vid = "zp1d6FkJA9g"
    monkeypatch.setattr(lc, "resolve_ytdlp_binary", lambda *_a: "fake-ytdlp.exe")
    monkeypatch.setattr(lc, "resolve_sequence_channel_id", lambda *_a, **_kw: fup_cid)
    monkeypatch.setattr(cc, "get_channel_config", lambda _k: {"id": fup_cid, "preferred_port": 9223, "handle": "@FoundUps"})

    orig_subproc_run = subprocess.run

    def _fake_ytdlp_auth_gate(cmd: Any, *a: Any, **kw: Any) -> Any:
        first = str(cmd[0]) if isinstance(cmd, (list, tuple)) and cmd else str(cmd)
        if "ytdlp" in first.lower() or "yt-dlp" in first.lower():
            return SimpleNamespace(returncode=1, stdout="", stderr="ERROR: Sign in to confirm you're not a bot. Use --cookies")
        return orig_subproc_run(cmd, *a, **kw)

    monkeypatch.setattr(subprocess, "run", _fake_ytdlp_auth_gate)

    leases: Dict[str, Any] = {}

    class _Queue:
        def studio_handoff(self, b: str) -> Any:
            return leases.get(b)

        def pause_studio(self, b: str, cid: str, v: str, h: str, *, reason: str) -> Dict[str, Any]:
            leases[b] = {"browser": b, "channel_id": cid, "video_id": v, "handle": h, "reason": reason}
            return leases[b]

        def finish_studio_handoff(self, lease: Dict[str, Any], *, catalog_verified: bool) -> bool:
            if catalog_verified:
                leases.pop(lease["browser"], None)
                return True
            return False

    class _StudioExportDriver:
        def __init__(self) -> None:
            self.current_window_handle = "tab-edge-1"
            self.current_url = f"https://studio.youtube.com/channel/{fup_cid}/videos/live"
            self.dl_dir: Path | None = None

        @property
        def switch_to(self) -> Any:
            drv = self
            return SimpleNamespace(window=lambda h: setattr(drv, "current_window_handle", h))

        def execute_cdp_cmd(self, _cmd: str, params: Dict[str, Any]) -> None:
            self.dl_dir = Path(params["downloadPath"])

        def get(self, url: str) -> None:
            self.current_url = url

        def execute_script(self, script: str, *_a: Any) -> Any:
            if "CHANNEL_ID" in script:
                return fup_cid
            if "download" in script.lower() and "menuitem" in script.lower():
                assert self.dl_dir is not None
                _synth_live_mp4(self.dl_dir / f"{vid}_studio.mp4", duration_sec=6.0)
                return True
            return True

    import modules.communication.headless_video_orchestrator.src.live_stream_harvester as harv

    orig_export = harv.export_own_video_via_studio_dom
    q = _Queue()
    monkeypatch.setattr(
        harv,
        "export_own_video_via_studio_dom",
        lambda v_id, **kw: orig_export(
            v_id,
            driver_factory=lambda _b: _StudioExportDriver(),
            page_targets_fn=lambda _p: [{"type": "page", "id": "tab-edge-1", "url": f"https://studio.youtube.com/channel/{fup_cid}/videos/live"}],
            command_queue=q,
            sleep_fn=lambda _s: None,
            **kw,
        ),
    )

    acq = acquire_owned_livestream(
        vid,
        channel_key="foundups",
        cache_dir=tmp_path / "cache",
        allow_studio_dom_export=True,
    )
    assert acq["export_source"] == "youtube_studio_creator_download"
    assert Path(acq["media_path"]).is_file()
    assert leases == {}


def test_dual_pipe_auto_pivot_switches_antifafm_and_move2japan_between_short_and_upload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "NO_STOP"))
    monkeypatch.setenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "auto")
    pol = load_feeder_policy()

    # 1. antifaFM Shorts full (21/20 -> short_deficit=0), Videos starving (6/20 -> upload_deficit=14) -> pivots to 16:9 'upload'!
    antifa_entry = {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA", "content_types": ["short", "upload"]}
    antifa_prof = resolve_channel_feeder_profile(antifa_entry, policy=pol)
    ct, eff_def = resolve_dynamic_content_type(antifa_prof, antifa_entry, short_deficit=0, upload_deficit=14)
    assert (ct, eff_def) == ("upload", 14)

    # When both Shorts (21/20) and Videos (20/20) are full -> deficit 0 (governor turns OFF!)
    assert resolve_dynamic_content_type(antifa_prof, antifa_entry, short_deficit=0, upload_deficit=0) == ("short", 0)

    # Verify antifaFM 16:9 landscape upload music video renders 1280x720 cleanly
    song_root = tmp_path / "songs"
    _synth_mp3(song_root / "suno_audio_cache" / "s1.mp3", duration_sec=7.0)
    conn = sqlite3.connect(str(song_root / "ffcpln_lyrics.db"))
    conn.execute("CREATE TABLE unique_lyrics (lyrics_hash TEXT PRIMARY KEY, lyrics TEXT, canonical_title TEXT, word_count INT, created_at TEXT)")
    conn.execute("CREATE TABLE song_lyrics_map (song_id TEXT PRIMARY KEY, lyrics_hash TEXT, title TEXT, artist TEXT, confidence REAL, style TEXT, duration_sec INT, transcribed_at TEXT)")
    conn.execute("INSERT INTO unique_lyrics VALUES ('h1', 'Radio rising\nSignal clear', 'Radio Rising', 4, '2026-12-27')")
    conn.execute("INSERT INTO song_lyrics_map VALUES ('s1', 'h1', 'Radio Rising', 'UnDaoDu', 0.95, 'rock', 7, '2026-12-27')")
    conn.commit()
    conn.close()

    up_mv = execute_daily_channel_mint(
        {**antifa_entry, "video_lab": {"upload_target_duration_sec": 6.0}},
        staging_dir=tmp_path / "staged",
        content_type_override="upload",
        ledger=DailyFeederLedger(tmp_path / "antifa_led.json"),
        song_data_root=song_root,
        song_rotation_ledger_path=tmp_path / "rot.json",
        scheduler_mem_dir=tmp_path / "sched",
    )
    assert up_mv["ok"] is True and up_mv["content_type"] == "upload"
    assert "#Shorts" not in up_mv["description"]
    v_probe = probe_media_artifact(Path(up_mv["output_path"]))["video"]
    assert (int(v_probe["width"]), int(v_probe["height"])) == (1280, 720)

    # 2. Move2Japan pivots to 'upload' when Shorts reach 20/20 and Videos are at 11/20; HornetHunter stays 'short'-only
    m2j_entry = {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw", "content_types": ["short", "upload"]}
    assert resolve_dynamic_content_type(resolve_channel_feeder_profile(m2j_entry, policy=pol), m2j_entry, short_deficit=0, upload_deficit=9) == ("upload", 9)
    hh_entry = {"key": "hornethunter", "id": "UC_lY08knSkEV5FCZj9Xf37A", "content_types": ["short"]}
    assert resolve_dynamic_content_type(resolve_channel_feeder_profile(hh_entry, policy=pol), hh_entry, short_deficit=0, upload_deficit=15) == ("short", 0)


def test_multi_live_chronicle_mashup_renders_two_lives_and_enforces_channel_appropriate_filters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "NO_STOP"))
    idx_dir = tmp_path / "video_index"
    cache_dir = tmp_path / "video_cache"
    lab_dir = tmp_path / "video_lab"
    idx_dir.mkdir()
    cache_dir.mkdir()
    lab_dir.mkdir()

    # Live catalog for FoundUps + UnDaoDu includes 1 inappropriate adult toy LIVE ('drZPTffGAqY'), 1 held ID ('CX4oJw_IL6A'),
    # and 2 channel-appropriate FoundUps/0102 LIVEs ('zp1d6FkJA9g' on foundups + 'c6pgHrAhHYQ' on undaodu).
    live_cat = {
        "schema_version": "live_streams_catalog.v1",
        "channels": {
            "foundups": {
                "channel_id": "UCSNTUXjAgpd4sgWYP0xoJgw",
                "lives": [
                    {"video_id": "drZPTffGAqY", "title": "Foundups NEW Hentai Toys", "duration_sec": 4325.0, "visibility": "public"},
                    {"video_id": "zp1d6FkJA9g", "title": "Foundups LAUNCHING 2027 programmable Blockchain & 0102", "duration_sec": 1800.0, "visibility": "public"},
                ],
            },
            "undaodu": {
                "channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA",
                "lives": [
                    {"video_id": "c6pgHrAhHYQ", "title": "UnDaoDu cooking with AI pArtifact HPC.foundups.com", "duration_sec": 1800.0, "visibility": "public"},
                ],
            },
        },
    }
    live_cat_p = lab_dir / "live_streams_catalog.json"
    live_cat_p.write_text(json.dumps(live_cat), encoding="utf-8")

    _synth_live_mp4(cache_dir / "zp1d6FkJA9g.mp4", duration_sec=16.0, freq_hz=230)
    _synth_live_mp4(cache_dir / "c6pgHrAhHYQ.mp4", duration_sec=16.0, freq_hz=290)
    for vid, quote_a, quote_b in (
        ("zp1d6FkJA9g", "FoundUps 2027 programmable blockchain replaces centralized startups", "0102 autonomous agents build fractal mall foundups"),
        ("c6pgHrAhHYQ", "Cooking pArtifact on HPC FoundUps decentralized compute", "RedDog and OpenClaw coordinate 0102 builders live"),
    ):
        (cache_dir / f"{vid}.en.json3").write_text(
            json.dumps({
                "events": [
                    {"tStartMs": 400, "dDurationMs": 5000, "segs": [{"utf8": quote_a}]},
                    {"tStartMs": 6500, "dDurationMs": 5500, "segs": [{"utf8": quote_b}]},
                ]
            }),
            encoding="utf-8",
        )

    fup_entry = {"key": "foundups", "id": "UCSNTUXjAgpd4sgWYP0xoJgw", "timezone": "UTC", "video_lab": {"upload_target_duration_sec": 30.0}}
    led = DailyFeederLedger(tmp_path / "fup_ledger.json")
    cand = discover_channel_mint_candidate(
        fup_entry, ledger=led, index_root=idx_dir, video_cache_dir=cache_dir,
        catalog_path=tmp_path / "empty_mall.json", live_catalog_path=live_cat_p,
    )
    assert cand is not None
    assert cand["is_multi_live_mashup"] is True
    mashed_ids = [s["source_id"] for s in cand["mashup_sources"]]
    assert mashed_ids == ["zp1d6FkJA9g", "c6pgHrAhHYQ"]
    assert "drZPTffGAqY" not in mashed_ids

    res = execute_daily_channel_mint(
        fup_entry,
        staging_dir=tmp_path / "staged",
        ledger=led,
        index_root=idx_dir,
        video_cache_dir=cache_dir,
        catalog_path=tmp_path / "empty_mall.json",
        live_catalog_path=live_cat_p,
        scheduler_mem_dir=tmp_path / "sched",
        now_utc=datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc),
    )
    assert res["ok"] is True
    assert res["content_type"] == "upload"
    assert res["lineage_key"].startswith("mashup:zp1d6FkJA9g:")
    assert "Chapters:\n0:00 PART 1" in res["description"]
    assert "PART 2" in res["description"]
    assert "https://www.youtube.com/watch?v=zp1d6FkJA9g" in res["description"]
    assert "https://www.youtube.com/watch?v=c6pgHrAhHYQ" in res["description"]
    out_probe = probe_media_artifact(Path(res["output_path"]))
    assert (int(out_probe["video"]["width"]), int(out_probe["video"]["height"])) == (1280, 720)
