# -*- coding: utf-8 -*-
"""Unit and integration tests for MAGADOOM Quake III Arena PC Speaker Sound Announcer."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
from typing import List, Tuple
import urllib.error
import wave

import pytest

from modules.communication.livechat.src import event_handler as event_handler_mod
from modules.communication.livechat.src.chat_poller import ChatPoller
from modules.communication.livechat.src.event_handler import EventHandler
from modules.gamification.whack_a_magat.src.quake_pattern_vocalizer import (
    ALL_DUKE_NUKEM_LINES,
    DUKE_NUKEM_ARSENAL,
    _HAS_DSP_LIBS,
    _apply_terminal_hell_glide,
    _apply_terminal_pitch_glide,
    _psychoacoustic_loudness_maximize,
    decompose_callout_into_acts,
    normalize_for_vocalizer_phonetics,
    select_duke_nukem_line,
)
from modules.gamification.whack_a_magat.src.quake_sound_announcer import (
    QuakeCalloutSpec,
    QuakeSoundAnnouncer,
    _DISABLED_API_PROVIDERS,
    _build_arena_stinger_wav_bytes,
    _synthesize_gemini_tts_wav,
    build_quake_callout,
    is_pc_sound_enabled,
    reset_api_circuit_breakers,
    sanitize_handle_for_speech,
)
from modules.gamification.whack_a_magat.src import timeout_announcer as timeout_announcer_mod
from modules.gamification.whack_a_magat.src.timeout_announcer import TimeoutManager
from modules.gamification.whack_a_magat.src import whack as whack_mod
from modules.gamification.whack_a_magat.src.whack import (
    ActionsRepo,
    ProfilesRepo,
    _update_rank_and_level,
    get_profile,
)


@pytest.fixture(autouse=True)
def _isolate_magadoom_state_and_mcp(monkeypatch: pytest.MonkeyPatch) -> None:
    """Guarantee tests never touch live data/magadoom_scores.db or spawn live MCP background threads."""
    monkeypatch.setattr(whack_mod, "_profiles_repo", ProfilesRepo(persist=False))
    monkeypatch.setattr(whack_mod, "_actions_repo", ActionsRepo())
    monkeypatch.setattr(timeout_announcer_mod, "observe_timeout", lambda *a, **kw: None)
    monkeypatch.setattr(timeout_announcer_mod, "observe_spree", lambda *a, **kw: None)
    monkeypatch.setattr(event_handler_mod, "MCP_AVAILABLE", False)
    reset_api_circuit_breakers()


def test_sanitize_handle_for_speech_handles_ecosystem_names_and_attacks() -> None:
    assert sanitize_handle_for_speech("@UnDaoDu") == "Un Dao Du"
    assert sanitize_handle_for_speech("Move2Japan") == "Move 2 Japan"
    assert sanitize_handle_for_speech("antifaFM") == "Antifa F M"
    assert sanitize_handle_for_speech("Foundups") == "Found Ups"
    assert sanitize_handle_for_speech("https://evil.example/payload TrollKing99!!!") == "Troll King99"
    assert sanitize_handle_for_speech("'; Start-Process calc.exe; #") == "Start Process calc exe"
    assert sanitize_handle_for_speech("!!!", fallback="Intruder") == "Intruder"
    assert sanitize_handle_for_speech("faggot123", fallback="Intruder") == "Intruder"
    assert len(sanitize_handle_for_speech("A" * 100)) <= 28


def test_vocalizer_phonetic_normalization_prevents_ups_and_dayoh_bugs() -> None:
    text = "Found Ups just announced! Un Dao Du and Move 2 Japan on Antifa F M! B F G 9000 for 24 hours!"
    norm = normalize_for_vocalizer_phonetics(text)
    assert "Foundupps" in norm and "Found Ups" not in norm
    assert "Un Dow Doo" in norm
    assert "Move to Japan" in norm
    assert "Antifa F.M." in norm
    assert "B.F.G. nine thousand" in norm
    assert "twenty-four hours" in norm


def test_decompose_callout_into_multi_act_duke_quake_hell_registers() -> None:
    apoc = build_quake_callout(
        mod_name="UnDaoDu", target_name="BNevilleEdits", duration_sec=86400,
        new_rank="MASTER", new_title="Legend in Making",
    )
    acts = decompose_callout_into_acts(
        apoc.script, event_kind=apoc.event_kind,
        mod_spoken=apoc.mod_spoken, target_spoken=apoc.target_spoken,
    )
    assert [a.role for a in acts] == ["herald", "apocalypse", "duke_swagger", "hell_drop"]
    assert "Foundupps just announced!" in acts[0].sapi_xml and "Un Dow Doo" in acts[0].sapi_xml
    assert acts[1].plain_text == "APOCALYPSE!"
    assert acts[2].add_shotgun_cock_after is True and "twenty-four hours" in acts[2].sapi_xml
    assert acts[3].plain_text == "See you in hell." and 'pitch absmiddle="-10"' in acts[3].sapi_xml

    multi = build_quake_callout(
        mod_name="UnDaoDu", target_name="Bot2", duration_sec=300,
        multi_count=2, streak=5, rotation_index=0,
    )
    assert multi.duke_line == "Let God sort 'em out!"
    m_acts = decompose_callout_into_acts(
        multi.script, event_kind=multi.event_kind, mod_spoken=multi.mod_spoken,
        target_spoken=multi.target_spoken, duke_line=multi.duke_line,
    )
    assert [a.role for a in m_acts] == ["herald", "spree_high", "duke_finisher"]
    assert m_acts[1].plain_text == "KILLING SPREE!"
    assert 'pitch absmiddle="+5"' in m_acts[1].sapi_xml and 'pitch absmiddle="+8"' in m_acts[1].sapi_xml
    assert m_acts[1].add_shotgun_cock_after is True
    assert m_acts[2].plain_text == "Let God sort 'em out!"
    assert "Let God sort them out!" in m_acts[2].sapi_xml

    assert len(ALL_DUKE_NUKEM_LINES) == 20
    rotated = [select_duke_nukem_line("DOUBLE WHACK! KILLING SPREE!", rotation_index=i) for i in range(len(DUKE_NUKEM_ARSENAL["spree"]))]
    assert "Let God sort 'em out!" in rotated and len(set(rotated)) == len(DUKE_NUKEM_ARSENAL["spree"])

    if _HAS_DSP_LIBS:
        import numpy as np
        dummy = (0.18 * np.sin(np.linspace(0.0, 220.0 * 2.0 * np.pi, 44100, dtype=np.float32))).astype(np.float32)
        assert len(_apply_terminal_hell_glide(dummy, drop_semitones=-1.7)) > len(dummy)
        assert len(_apply_terminal_pitch_glide(dummy, shift_semitones=+1.5)) < len(dummy)
        loud = _psychoacoustic_loudness_maximize(dummy, target_rms_db=-8.8, ceiling=0.97, boost_db=4.8)
        assert float(np.sqrt(np.mean(loud * loud))) > float(np.sqrt(np.mean(dummy * dummy))) * 2.0
        assert float(np.max(np.abs(loud))) <= 0.985


def test_build_quake_callout_rank_up_and_24h_apocalypse_banish() -> None:
    spec = build_quake_callout(
        mod_name="UnDaoDu", target_name="MegaTroll", duration_sec=86400,
        multi_count=1, streak=4, new_rank="HUNTER", new_title="Seasoned Warrior",
    )
    assert spec.event_kind == "apocalypse" and spec.priority == 3
    assert "Un Dao Du ranked up to HUNTER! Now Seasoned Warrior!" in spec.script
    assert "APOCALYPSE! Banish Mega Troll for 24 hours! See you in hell!" in spec.script


def test_build_quake_callout_multi_whacks_sprees_and_durations() -> None:
    double_spec = build_quake_callout(mod_name="Move2Japan", target_name="Bot2", duration_sec=300, multi_count=2, streak=5)
    assert "DOUBLE WHACK!" in double_spec.script and "KILLING SPREE!" in double_spec.script
    assert double_spec.priority == 2

    bfg_spec = build_quake_callout(mod_name="Foundups", target_name="SpamLord", duration_sec=999999, multi_count=1, streak=1)
    assert "B F G 9000! Banish Spam Lord permanently! See you in hell!" in bfg_spec.script
    assert bfg_spec.priority == 3

    first_blood = build_quake_callout(mod_name="UnDaoDu", target_name="RookieTroll", duration_sec=10, multi_count=1, streak=1)
    assert "FIRST BLOOD!" in first_blood.script and "HUMILIATION!" in first_blood.script


def test_procedural_arena_stinger_gemini_adapter_and_402_circuit_breaker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for kind in ("apocalypse", "rank_up", "frag"):
        raw = _build_arena_stinger_wav_bytes(kind)
        assert raw[:4] == b"RIFF" and len(raw) > 2000

    captured_req = {}

    class FakeResp(io.BytesIO):
        status = 200
        def __enter__(self): return self
        def __exit__(self, *exc): return False

    def fake_urlopen(req, timeout=6):
        captured_req["url"] = req.full_url
        captured_req["body"] = json.loads(req.data.decode("utf-8"))
        pcm = b"\x00\x01" * 2400
        payload = {"steps": [{"type": "model_output", "content": [{"type": "audio", "mime_type": "audio/l16", "data": base64.b64encode(pcm).decode("ascii")}]}]}
        return FakeResp(json.dumps(payload).encode("utf-8"))

    monkeypatch.setenv("MAGADOOM_GEMINI_API_KEY", "unit-test-placeholder")
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    out_wav = tmp_path / "gemini_out.wav"
    assert _synthesize_gemini_tts_wav("APOCALYPSE!", out_wav) is True
    assert captured_req["body"]["model"] == "gemini-3.8-flash-tts"
    assert captured_req["body"]["generation_config"]["speech_config"][0]["voice"] == "Algenib"
    assert out_wav.read_bytes()[:4] == b"RIFF"

    calls = {"count": 0}

    def failing_402_urlopen(_req, timeout=6):
        calls["count"] += 1
        raise urllib.error.HTTPError("https://example.test", 402, "Payment Required", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", failing_402_urlopen)
    assert _synthesize_gemini_tts_wav("APOCALYPSE!", tmp_path / "fail1.wav") is False
    assert "gemini" in _DISABLED_API_PROVIDERS
    assert _synthesize_gemini_tts_wav("APOCALYPSE!", tmp_path / "fail2.wav") is False
    assert calls["count"] == 1


def test_synthesize_callout_wav_dsp_and_sha256_cache(tmp_path: Path) -> None:
    synth_calls: List[str] = []

    def fake_voice_synth(script: str, out_path: Path) -> Tuple[bool, str]:
        synth_calls.append(script)
        out_path.write_bytes(_build_arena_stinger_wav_bytes("rank_up"))
        return True, "fake_tts"

    announcer = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "cache", provider="gemini", enabled=True,
        player_fn=lambda _p: True, voice_synth_fn=fake_voice_synth,
    )
    spec = build_quake_callout(
        mod_name="UnDaoDu", target_name="DoomImp", duration_sec=86400,
        new_rank="HUNTER", new_title="Shadow Warrior",
    )
    wav1, backend1, cached1 = announcer.synthesize_callout_wav(spec)
    assert wav1.is_file() and backend1 == "fake_tts" and cached1 is False and len(synth_calls) == 1
    with wave.open(str(wav1), "rb") as wf:
        assert wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getnframes() > 4000

    wav2, backend2, cached2 = announcer.synthesize_callout_wav(spec)
    assert wav2 == wav1 and backend2 == "cache" and cached2 is True and len(synth_calls) == 1


def test_historical_live_time_cutoff_across_announcer_poller_and_event_handler(tmp_path: Path) -> None:
    ann = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "live_cache", enabled=True, cooldown_sec=0.0, player_fn=lambda _p: True,
        voice_synth_fn=lambda _s, out: (out.write_bytes(_build_arena_stinger_wav_bytes("frag")) or True, "mock"),
    )
    old_iso = (datetime.now(timezone.utc) - timedelta(minutes=4)).isoformat()
    live_iso = datetime.now(timezone.utc).isoformat()

    skipped = ann.announce_whack(mod_name="UnDaoDu", target_name="HistoricalTroll", duration_sec=86400, event_timestamp=old_iso, blocking=True)
    assert skipped["queued"] is False and skipped["reason"] == "historical_event_skipped"

    played = ann.announce_whack(mod_name="UnDaoDu", target_name="LiveTroll", duration_sec=86400, event_timestamp=live_iso, blocking=True)
    assert played["queued"] is True and played["played"] is True

    poller = ChatPoller(youtube_service=None, live_chat_id="lc_1", channel_name="UnDaoDu")
    assert poller._is_historical_event(live_iso) is True
    poller.first_poll = False
    assert poller._is_historical_event(old_iso) is True
    assert poller._is_historical_event(live_iso) is False
    poller.reset_polling_state()
    assert poller.first_poll is True

    eh = EventHandler(memory_dir=str(tmp_path / "eh_mem"))
    try:
        assert eh.mcp_integration is None
        ban_skip = eh.handle_ban_event({"target_name": "OldTroll", "duration_seconds": 86400, "published_at": old_iso})
        assert ban_skip["skip"] is True and ban_skip["reason"] == "old_buffered_ban"
    finally:
        eh.cleanup()


def test_cooldown_env_fallback_and_queue_full_priority_eviction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MAGADOOM_SOUND_COOLDOWN_SEC", "invalid_number")
    ann_cfg = QuakeSoundAnnouncer(cache_dir=tmp_path / "env_cache", enabled=False)
    assert ann_cfg.cooldown_sec == 1.5
    updated = ann_cfg.set_volume(1.45, loudness_boost_db=6.5)
    assert updated == {"volume": 1.45, "loudness_boost_db": 6.5}
    assert ann_cfg.get_health_status()["volume"] == 1.45

    a_q = QuakeSoundAnnouncer(cache_dir=tmp_path / "q_cache", enabled=True, cooldown_sec=0.0, max_queue_size=1)
    low_spec = build_quake_callout(mod_name="Mod", target_name="T1", duration_sec=60, streak=2)
    high_spec = build_quake_callout(mod_name="Mod", target_name="T2", duration_sec=86400, streak=3)
    a_q._queue.put_nowait(low_spec)

    assert a_q._try_enqueue(low_spec) == (False, "queue_full")
    assert a_q._try_enqueue(high_spec) == (True, "evicted_older")
    assert a_q.get_health_status()["dropped_count"] == 2
    popped = a_q._queue.get_nowait()
    a_q._queue.task_done()
    assert popped == high_spec

    a_q._queue.put_nowait(None)
    assert a_q._try_enqueue(high_spec) == (False, "shutting_down")


def test_cooldown_priority_worker_playback_and_shutdown(tmp_path: Path) -> None:
    played_files: List[Path] = []

    def fake_voice(_s: str, out_path: Path) -> Tuple[bool, str]:
        out_path.write_bytes(_build_arena_stinger_wav_bytes("frag"))
        return True, "fake_tts"

    announcer = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "cache", enabled=True, cooldown_sec=10.0,
        player_fn=lambda p: (played_files.append(p) or True), voice_synth_fn=fake_voice,
    )
    try:
        assert announcer.announce_whack(mod_name="UnDaoDu", target_name="TrollA", duration_sec=60)["queued"] is True
        r2 = announcer.announce_whack(mod_name="UnDaoDu", target_name="TrollB", duration_sec=60)
        assert r2["queued"] is False and r2["reason"] == "cooldown"

        r3 = announcer.announce_whack(
            mod_name="UnDaoDu", target_name="BossTroll", duration_sec=86400,
            new_rank="HUNTER", new_title="Shadow Warrior",
        )
        assert r3["queued"] is True and r3["priority"] == 3
        announcer._queue.join()
        health = announcer.get_health_status()
        assert health["played_count"] == 2 and health["dropped_count"] == 1 and len(played_files) == 2
    finally:
        announcer.shutdown(timeout=2.0)


def test_pytest_isolation_guard_and_timeout_manager_integration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("MAGADOOM_PC_SOUND_FORCE_IN_PYTEST", raising=False)
    monkeypatch.setenv("MAGADOOM_PC_SOUND_ENABLED", "1")
    assert is_pc_sound_enabled() is False

    captured: List[QuakeCalloutSpec] = []
    custom_announcer = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "cache", enabled=True, cooldown_sec=0.0, player_fn=lambda _p: True,
        voice_synth_fn=lambda _s, out: (out.write_bytes(_build_arena_stinger_wav_bytes("apocalypse")) or True, "mock"),
    )

    def spy_announce(**kwargs):
        captured.append(build_quake_callout(
            mod_name=kwargs["mod_name"], target_name=kwargs["target_name"], duration_sec=kwargs["duration_sec"],
            multi_count=kwargs.get("multi_count", 1), streak=kwargs.get("streak", 1),
            new_rank=kwargs.get("new_rank"), new_title=kwargs.get("new_title"),
        ))
        kw = dict(kwargs)
        kw.pop("event_timestamp", None)
        return custom_announcer.announce_whack(**kw, blocking=True)

    monkeypatch.setattr(timeout_announcer_mod, "announce_whack_on_pc_speakers", spy_announce)
    manager = TimeoutManager(memory_dir=str(tmp_path / "mem"))

    first_res = manager.record_timeout(
        mod_id="test_user_new_mod", mod_name="Move2Japan",
        target_id="test_user_t1", target_name="RookieBot", duration=10, timestamp="2027-01-02T00:00:00Z",
    )
    assert first_res["level_up"] is None
    assert "FIRST BLOOD!" in captured[-1].script and "ranked up" not in captured[-1].script

    for idx, ts in enumerate(("2027-01-02T00:00:12Z", "2027-01-02T00:00:24Z", "2027-01-02T00:00:36Z", "2027-01-02T00:00:48Z"), start=2):
        manager.record_timeout(
            mod_id="test_user_new_mod", mod_name="Move2Japan",
            target_id=f"test_user_t{idx}", target_name=f"TrollBot{idx}", duration=60, timestamp=ts,
        )
    assert "KILLING SPREE!" in captured[-1].script

    manager.record_timeout(
        mod_id="test_user_new_mod", mod_name="Move2Japan",
        target_id="test_user_t6", target_name="LateBot", duration=60, timestamp="2027-01-02T00:10:48Z",
    )
    assert "KILLING SPREE!" not in captured[-1].script and "FIRST BLOOD!" in captured[-1].script

    mod_id = "test_user_quake_undaodu"
    profile = get_profile(mod_id, "UnDaoDu")
    profile.score = profile.monthly_score = 950
    _update_rank_and_level(profile)
    assert profile.rank == "SLAYER"

    res = manager.record_timeout(
        mod_id=mod_id, mod_name="UnDaoDu",
        target_id="test_user_troll_99", target_name="HellSpawn99", duration=86400, reason="24h Banish Test",
    )
    assert res["level_up"] is not None and "RANKED UP to HUNTER" in res["level_up"]
    assert res["sound_event"]["played"] is True
    assert "Un Dao Du ranked up to HUNTER! Now Shadow Warrior!" in captured[-1].script
    assert "APOCALYPSE! Banish Hell Spawn99 for 24 hours! See you in hell!" in captured[-1].script
