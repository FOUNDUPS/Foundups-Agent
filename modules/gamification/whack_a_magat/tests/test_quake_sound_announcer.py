# -*- coding: utf-8 -*-
"""Unit and integration tests for MAGADOOM Quake III Arena PC Speaker Sound Announcer."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import List, Tuple
import wave

import pytest

from modules.gamification.whack_a_magat.src.quake_sound_announcer import (
    QuakeCalloutSpec,
    QuakeSoundAnnouncer,
    _build_arena_stinger_wav_bytes,
    _synthesize_gemini_tts_wav,
    build_quake_callout,
    is_pc_sound_enabled,
    sanitize_handle_for_speech,
)
from modules.gamification.whack_a_magat.src.timeout_announcer import TimeoutManager
from modules.gamification.whack_a_magat.src.whack import _update_rank_and_level, get_profile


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


def test_build_quake_callout_rank_up_and_24h_apocalypse_banish() -> None:
    spec = build_quake_callout(
        mod_name="UnDaoDu",
        target_name="MegaTroll",
        duration_sec=86400,
        multi_count=1,
        streak=4,
        new_rank="HUNTER",
        new_title="Seasoned Warrior",
    )
    assert spec.event_kind == "apocalypse"
    assert spec.priority == 3
    assert "Un Dao Du ranked up to HUNTER! Now Seasoned Warrior!" in spec.script
    assert "APOCALYPSE! Banish Mega Troll for 24 hours! See you in hell!" in spec.script


def test_build_quake_callout_multi_whacks_sprees_and_durations() -> None:
    double_spec = build_quake_callout(
        mod_name="Move2Japan",
        target_name="Bot2",
        duration_sec=300,
        multi_count=2,
        streak=5,
    )
    assert "DOUBLE WHACK!" in double_spec.script
    assert "KILLING SPREE!" in double_spec.script
    assert double_spec.priority == 2

    bfg_spec = build_quake_callout(
        mod_name="Foundups",
        target_name="SpamLord",
        duration_sec=999999,
        multi_count=1,
        streak=1,
    )
    assert "B F G 9000! Banish Spam Lord permanently! See you in hell!" in bfg_spec.script
    assert bfg_spec.priority == 3

    first_blood = build_quake_callout(
        mod_name="UnDaoDu",
        target_name="RookieTroll",
        duration_sec=10,
        multi_count=1,
        streak=1,
    )
    assert "FIRST BLOOD!" in first_blood.script
    assert "HUMILIATION!" in first_blood.script


def test_procedural_arena_stinger_and_gemini_38_tts_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for kind in ("apocalypse", "rank_up", "frag"):
        raw = _build_arena_stinger_wav_bytes(kind)
        assert raw[:4] == b"RIFF"
        assert len(raw) > 2000

    # Verify Gemini 3.8 Flash TTS Interactions v1beta payload and raw PCM -> WAV wrapping
    captured_req = {}

    class FakeResp(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(req, timeout=12):
        captured_req["url"] = req.full_url
        captured_req["body"] = json.loads(req.data.decode("utf-8"))
        pcm = b"\x00\x01" * 2400
        resp_payload = {
            "steps": [{
                "type": "model_output",
                "content": [{"type": "audio", "mime_type": "audio/l16", "data": base64.b64encode(pcm).decode("ascii")}],
            }]
        }
        return FakeResp(json.dumps(resp_payload).encode("utf-8"))

    monkeypatch.setenv("MAGADOOM_GEMINI_API_KEY", "unit-test-placeholder")
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    out_wav = tmp_path / "gemini_out.wav"
    assert _synthesize_gemini_tts_wav("APOCALYPSE!", out_wav) is True
    assert captured_req["body"]["model"] == "gemini-3.8-flash-tts"
    assert captured_req["body"]["generation_config"]["speech_config"][0]["voice"] == "Algenib"
    assert out_wav.read_bytes()[:4] == b"RIFF"


def test_synthesize_callout_wav_dsp_and_sha256_cache(tmp_path: Path) -> None:
    synth_calls: List[str] = []

    def fake_voice_synth(script: str, out_path: Path) -> Tuple[bool, str]:
        synth_calls.append(script)
        out_path.write_bytes(_build_arena_stinger_wav_bytes("rank_up"))
        return True, "fake_tts"

    announcer = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "cache",
        provider="gemini",
        enabled=True,
        player_fn=lambda _p: True,
        voice_synth_fn=fake_voice_synth,
    )

    spec = build_quake_callout(
        mod_name="UnDaoDu",
        target_name="DoomImp",
        duration_sec=86400,
        new_rank="HUNTER",
        new_title="Shadow Warrior",
    )
    wav1, backend1, cached1 = announcer.synthesize_callout_wav(spec)
    assert wav1.is_file()
    assert backend1 == "fake_tts"
    assert cached1 is False
    assert len(synth_calls) == 1

    with wave.open(str(wav1), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getnframes() > 4000

    wav2, backend2, cached2 = announcer.synthesize_callout_wav(spec)
    assert wav2 == wav1
    assert backend2 == "cache"
    assert cached2 is True
    assert len(synth_calls) == 1


def test_cooldown_priority_worker_playback_and_shutdown(tmp_path: Path) -> None:
    played_files: List[Path] = []

    def fake_voice(script: str, out_path: Path) -> Tuple[bool, str]:
        out_path.write_bytes(_build_arena_stinger_wav_bytes("frag"))
        return True, "fake_tts"

    announcer = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "cache",
        enabled=True,
        cooldown_sec=10.0,
        player_fn=lambda p: (played_files.append(p) or True),
        voice_synth_fn=fake_voice,
    )
    try:
        r1 = announcer.announce_whack(mod_name="UnDaoDu", target_name="TrollA", duration_sec=60)
        assert r1["queued"] is True

        r2 = announcer.announce_whack(mod_name="UnDaoDu", target_name="TrollB", duration_sec=60)
        assert r2["queued"] is False
        assert r2["reason"] == "cooldown"

        r3 = announcer.announce_whack(
            mod_name="UnDaoDu",
            target_name="BossTroll",
            duration_sec=86400,
            new_rank="HUNTER",
            new_title="Shadow Warrior",
        )
        assert r3["queued"] is True
        assert r3["priority"] == 3

        announcer._queue.join()
        health = announcer.get_health_status()
        assert health["played_count"] == 2
        assert health["dropped_count"] == 1
        assert len(played_files) == 2
    finally:
        announcer.shutdown(timeout=2.0)


def test_pytest_isolation_guard_and_timeout_manager_integration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("MAGADOOM_PC_SOUND_FORCE_IN_PYTEST", raising=False)
    monkeypatch.setenv("MAGADOOM_PC_SOUND_ENABLED", "1")
    assert is_pc_sound_enabled() is False

    def mock_synth(_s: str, out: Path) -> Tuple[bool, str]:
        out.write_bytes(_build_arena_stinger_wav_bytes("apocalypse"))
        return True, "mock"

    captured: List[QuakeCalloutSpec] = []
    custom_announcer = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "cache",
        enabled=True,
        cooldown_sec=0.0,
        player_fn=lambda _p: True,
        voice_synth_fn=mock_synth,
    )

    def spy_announce(**kwargs):
        captured.append(
            build_quake_callout(
                mod_name=kwargs["mod_name"],
                target_name=kwargs["target_name"],
                duration_sec=kwargs["duration_sec"],
                multi_count=kwargs.get("multi_count", 1),
                streak=kwargs.get("streak", 1),
                new_rank=kwargs.get("new_rank"),
                new_title=kwargs.get("new_title"),
            )
        )
        return custom_announcer.announce_whack(**kwargs, blocking=True)

    monkeypatch.setattr(
        "modules.gamification.whack_a_magat.src.timeout_announcer.announce_whack_on_pc_speakers",
        spy_announce,
    )

    mod_id = "mod_quake_test_undaodu"
    profile = get_profile(mod_id, "UnDaoDu")
    profile.score = 950
    profile.monthly_score = 950
    _update_rank_and_level(profile)
    assert profile.rank == "SLAYER"

    manager = TimeoutManager(memory_dir=str(tmp_path / "mem"))
    res = manager.record_timeout(
        mod_id=mod_id,
        mod_name="UnDaoDu",
        target_id="troll_chan_99",
        target_name="HellSpawn99",
        duration=86400,
        reason="24h Banish Test",
    )
    assert res["level_up"] is not None
    assert "RANKED UP to HUNTER" in res["level_up"]
    assert res["sound_event"]["played"] is True
    assert len(captured) == 1
    assert "Un Dao Du ranked up to HUNTER! Now Shadow Warrior!" in captured[0].script
    assert "APOCALYPSE! Banish Hell Spawn99 for 24 hours! See you in hell!" in captured[0].script
