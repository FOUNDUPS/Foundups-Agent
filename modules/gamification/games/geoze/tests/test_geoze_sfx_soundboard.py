# -*- coding: utf-8 -*-
"""Deterministic Unit & Integration Tests for `GEOZE` 70-Cue Soundboard & OBS/Speaker Router (`GEOZE-ONBOARD-20261212#SFX`)."""

from __future__ import annotations

import array
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from typing import Any, List
import wave

import pytest

from modules.gamification.games.geoze.src.sfx_resolver import (
    RESERVED_CANDIDATE_CUES,
    SFX_ASSETS_DIR,
    SILENT_EVENT_IDS,
    load_geoze_sfx_manifest,
    resolve_committed_turn_cues,
    verify_geoze_sfx_assets,
)
import modules.gamification.games.geoze.src.sfx_router as router_mod
from modules.gamification.games.geoze.src.sfx_router import (
    GeozeSfxRouter,
    reset_geoze_sfx_router_for_tests,
)
from modules.gamification.games.geoze.src.world_lore import MICRO_NPCS, ROOM_LORE
from modules.gamification.games.src.blood_games_bridge import verify_games_wasm_artifact
from modules.gamification.games.src.geoze_mud_db import (
    GeozeMudStore,
    reset_geoze_mud_store_for_tests,
)
from modules.gamification.games.src.geoze_mud_formatter import format_geoze_turn_reply
from modules.gamification.games.src.geoze_mud_kernel import (
    GEOZE_EV_GRAZED,
    GEOZE_EV_MOVED_SAFE,
    GEOZE_EV_SIPPED,
)
from modules.infrastructure.database.src.db_manager import DatabaseManager

SYNTH_M2J_ID = "UC-LSSlOZwpGIRIYihaz8zCw"
SYNTH_CHAT_ID = "LC_GEOZE_SFX_01"
EXPECTED_WASM_SHA256 = "bc31604d422faafaa94a9f499bd2d1d030e220d9a7f155fffa7b837194678203"


def _base_state(
    *, room: int = 0, hp: int = 3, max_hp: int = 3, hydration: int = 8,
    nutrition: int = 8, level: int = 1, food_bag: int = 1,
    hidden: bool = False, mode: str = "awake",
) -> dict:
    return {
        "room": room, "hp": hp, "max_hp": max_hp, "hydration": hydration,
        "nutrition": nutrition, "level": level, "vault_room": 5, "food_bag": food_bag,
        "flags": 0, "mode": mode, "wake_requested": False, "hidden": hidden,
        "p_unlocked": False, "tracked": False, "snared": False,
        "con": 12, "siz": 10, "dex": 13, "pow": 14, "xp": 0, "moves": 1,
        "armor": 0, "relics": 0, "npc_dmg": 0,
        "sk_forage": 58, "sk_stealth": 60, "sk_track": 52, "sk_crypto": 64,
    }


def _meta(
    event: int, *, turn_consumed: bool = True, leveled_up: int = 0,
    world_event: int = 0, roll: int = 42, tier: int = 3, dmg_flag: int = 0,
) -> dict:
    return {
        "event": event, "roll": roll, "tier": tier, "leveled_up": leveled_up,
        "hint_dir": 3, "world_event": world_event, "grace_renewed": False,
        "turn_consumed": turn_consumed, "dmg_flag": dmg_flag,
    }


@pytest.fixture
def isolated_sfx_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "geoze_sfx.sqlite3"
    sfx_data = tmp_path / "geoze_sfx_data"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_ENGINE", "sqlite")
    monkeypatch.setenv("FOUNDUPS_DB_PATH", str(db_file))
    monkeypatch.setenv("GEOZE_LIVECHAT_ENABLED", "true")
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan")
    monkeypatch.setenv("GEOZE_SFX_DATA_DIR", str(sfx_data))
    DatabaseManager.reset_for_tests()
    reset_geoze_mud_store_for_tests()
    reset_geoze_sfx_router_for_tests()
    yield tmp_path
    reset_geoze_sfx_router_for_tests()
    reset_geoze_mud_store_for_tests()
    DatabaseManager.reset_for_tests()


def test_70_original_sfx_assets_sha256_html_overlays_and_untouched_wasm_abi() -> None:
    report = verify_geoze_sfx_assets(verify_sha256=True)
    assert report["asset_count"] == 70
    assert report["audible_events"] == 43 and report["silent_events"] == 5
    assert report["world_events"] == 6 and report["room_ambience"] == 8 and report["npc_cues"] == 8
    for html_name in ("Soundboard.html", "geoze_obs_soundboard.html"):
        html_path = SFX_ASSETS_DIR / html_name
        assert html_path.is_file()
        raw_html = html_path.read_text(encoding="utf-8").lower()
        assert "http://" not in raw_html and "https://" not in raw_html
    wasm_info = verify_games_wasm_artifact()
    assert wasm_info["sha256"] == EXPECTED_WASM_SHA256 and wasm_info["host_imports"] == 0


def test_48_outcome_events_and_6_world_events() -> None:
    mf = load_geoze_sfx_manifest()
    st_prev = _base_state(room=0, hp=3, hydration=6, nutrition=6, food_bag=1)
    for ev_id in range(1, 49):
        plan = resolve_committed_turn_cues(
            receipt_key=f"rcpt_ev_{ev_id}", turn_version=ev_id, prev_state=st_prev,
            new_state=st_prev, meta=_meta(ev_id, turn_consumed=(ev_id not in {1, 2, 5, 7, 9, 26})),
        )
        expected_cue = mf["events"][str(ev_id)]["cue"]
        if ev_id in SILENT_EVENT_IDS:
            assert expected_cue is None and plan.primary_cue is None and not plan.has_audible_feedback
        else:
            assert plan.primary_cue == expected_cue and expected_cue in plan.feedback_cues
        assert all(reserved not in plan.feedback_cues for reserved in RESERVED_CANDIDATE_CUES)
    for wev in range(1, 7):
        wplan = resolve_committed_turn_cues(
            receipt_key=f"rcpt_wev_{wev}", turn_version=100 + wev,
            prev_state=st_prev, new_state=st_prev, meta=_meta(16, world_event=wev),
        )
        assert wplan.overlay_cue == mf["world_events"][str(wev)]


def test_8_rooms_8_npc_entrances_and_threshold_overlays() -> None:
    mf = load_geoze_sfx_manifest()
    for room_id in range(8):
        origin_room = (room_id + 1) % 8
        rplan = resolve_committed_turn_cues(
            receipt_key=f"rcpt_room_{room_id}", turn_version=200 + room_id,
            prev_state=_base_state(room=origin_room), new_state=_base_state(room=room_id, hidden=False),
            meta=_meta(GEOZE_EV_MOVED_SAFE), ambience_enabled=True,
        )
        assert rplan.npc_cue == mf["npc_cue"][str(room_id)]
        assert rplan.ambience_cue == mf["room_ambience"][str(room_id)] and not rplan.pause_ambience
        hidden_plan = resolve_committed_turn_cues(
            receipt_key=f"rcpt_hide_{room_id}", turn_version=300 + room_id,
            prev_state=_base_state(room=room_id), new_state=_base_state(room=room_id, hidden=True),
            meta=_meta(21), ambience_enabled=True,
        )
        assert hidden_plan.npc_cue is None and hidden_plan.pause_ambience is True
    assert resolve_committed_turn_cues(
        receipt_key="hc1", turn_version=10, prev_state=_base_state(hydration=3),
        new_state=_base_state(hydration=2), meta=_meta(GEOZE_EV_MOVED_SAFE),
    ).overlay_cue == "hydration_warning"
    assert resolve_committed_turn_cues(
        receipt_key="hc2", turn_version=11, prev_state=_base_state(hydration=2),
        new_state=_base_state(hydration=1), meta=_meta(GEOZE_EV_MOVED_SAFE),
    ).overlay_cue is None
    assert resolve_committed_turn_cues(
        receipt_key="nc1", turn_version=12, prev_state=_base_state(nutrition=3),
        new_state=_base_state(nutrition=2), meta=_meta(GEOZE_EV_MOVED_SAFE),
    ).overlay_cue == "hunger_warning"
    assert resolve_committed_turn_cues(
        receipt_key="lv1", turn_version=13, prev_state=_base_state(level=1),
        new_state=_base_state(level=2), meta=_meta(GEOZE_EV_GRAZED, leveled_up=2),
    ).overlay_cue == "level_up"
    assert resolve_committed_turn_cues(
        receipt_key="fd1", turn_version=14, prev_state=_base_state(food_bag=1),
        new_state=_base_state(food_bag=3), meta=_meta(32),
    ).overlay_cue == "food_found"
    assert resolve_committed_turn_cues(
        receipt_key="hu1", turn_version=15, prev_state=_base_state(hp=2),
        new_state=_base_state(hp=3), meta=_meta(GEOZE_EV_SIPPED),
    ).overlay_cue == "health_gain"
    assert resolve_committed_turn_cues(
        receipt_key="hd1", turn_version=16, prev_state=_base_state(hp=3),
        new_state=_base_state(hp=2), meta=_meta(33),
    ).overlay_cue == "health_loss"


def test_router_default_off_and_obs_single_sink(isolated_sfx_env: Path) -> None:
    sfx_dir = isolated_sfx_env / "geoze_sfx_data"
    played_wavs: List[Path] = []
    default_router = GeozeSfxRouter(
        data_dir=sfx_dir, allow_in_tests=True, speaker_player=lambda p: (played_wavs.append(p) or True)
    )
    assert default_router.resolve_active_sink()[0] == "none"
    res_off = default_router.emit_committed_turn(
        receipt_key="r_off", turn_version=1, prev_state=_base_state(),
        new_state=_base_state(hydration=10), meta=_meta(GEOZE_EV_SIPPED), blocking=True,
    )
    assert res_off["emitted"] is False and played_wavs == [] and not (sfx_dir / "obs_events.json").exists()
    obs_router = GeozeSfxRouter(
        data_dir=sfx_dir, enabled=True, volume=0.65, sink_mode="auto", allow_in_tests=True,
        speaker_player=lambda p: (played_wavs.append(p) or True),
        obs_running_fn=lambda: True, obs_verified_fn=lambda: True,
    )
    assert obs_router.resolve_active_sink() == ("obs", "obs_verified_active")
    res_obs = obs_router.emit_committed_turn(
        receipt_key="r_obs_1", turn_version=2, prev_state=_base_state(room=0),
        new_state=_base_state(room=1), meta=_meta(11), blocking=True,
    )
    assert res_obs["emitted"] is True and res_obs["sink"] == "obs" and played_wavs == []
    obs_pkt = json.loads((sfx_dir / "obs_events.json").read_text(encoding="utf-8"))
    assert obs_pkt["seq"] == 1 and obs_pkt["recent_events"][0]["feedback_cues"] == ["predator_near", "npc_oribatid"]
    dup_obs = obs_router.emit_committed_turn(
        receipt_key="r_obs_1", turn_version=2, prev_state=_base_state(room=0),
        new_state=_base_state(room=1), meta=_meta(11),
    )
    assert dup_obs["emitted"] is False and dup_obs["reason"] == "duplicate_receipt"


def test_router_pc_speaker_fallback_mute_and_sealed_ci(
    isolated_sfx_env: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    sfx_dir = isolated_sfx_env / "geoze_sfx_spk"
    played_wavs: List[Path] = []
    spk_router = GeozeSfxRouter(
        data_dir=sfx_dir, enabled=True, volume=0.35, sink_mode="auto", allow_in_tests=True,
        speaker_player=lambda p: (played_wavs.append(p) or True),
        obs_running_fn=lambda: False, obs_verified_fn=lambda: False,
    )
    assert spk_router.resolve_active_sink() == ("pc_speaker", "obs_offline_fallback_speaker")
    res_spk = spk_router.emit_committed_turn(
        receipt_key="r_spk_1", turn_version=3, prev_state=_base_state(room=0),
        new_state=_base_state(room=3), meta=_meta(GEOZE_EV_MOVED_SAFE), blocking=True,
    )
    assert res_spk["emitted"] is True and res_spk["sink"] == "pc_speaker"
    assert not (sfx_dir / "obs_events.json").exists() and len(played_wavs) == 2
    for wav_p in played_wavs:
        with wave.open(str(wav_p), "rb") as wf:
            samples = array.array("h")
            samples.frombytes(wf.readframes(wf.getnframes()))
            assert wf.getsampwidth() == 2 and max(abs(s) for s in samples) > 100
    muted_router = GeozeSfxRouter(data_dir=sfx_dir, enabled=True, muted=True, allow_in_tests=True)
    assert muted_router.resolve_active_sink()[0] == "none"
    monkeypatch.delenv("GEOZE_SFX_DATA_DIR", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_PATH", ":memory:")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    with pytest.raises(PermissionError):
        GeozeSfxRouter(enabled=True, allow_in_tests=True)._validate_writable_data_dir()


def test_store_passive_views_and_committed_turn_emission(isolated_sfx_env: Path) -> None:
    emitted: List[dict] = []
    router = GeozeSfxRouter(
        data_dir=isolated_sfx_env / "store_sfx", enabled=True, volume=0.5, sink_mode="obs",
        allow_in_tests=True, obs_running_fn=lambda: True, obs_verified_fn=lambda: True,
    )
    orig_emit = router.emit_committed_turn
    router.emit_committed_turn = lambda **kw: (  # type: ignore[method-assign]
        emitted.append(res) or res if (res := orig_emit(**kw)).get("emitted") else res
    )
    clock = [10_000]
    store = GeozeMudStore(clock_ms=lambda: clock[0], cooldown_ms=3_000, backend="wasm", sfx_router=router)
    pid = "UC_SFX_TARDIGRADE"
    for i, silent_cmd in enumerate(("!GEOZE", "!geoze look", "!geoze invalid_verb", "!geoze sfx", "!geoze stats", "!geoze talk attack death")):
        reply = store.process_chat_command(
            text=silent_cmd, display_name="BearTester", author_id=pid,
            receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT_ID, message_id=f"sil_{i}",
        )
        assert reply is not None and len(reply) <= 200
        if silent_cmd == "!geoze sfx":
            assert "Soundboard: ON" in reply and "📺OBS" in reply
    assert emitted == []
    clock[0] += 5_000
    mv_reply = store.process_chat_command(
        text="!geoze east", display_name="BearTester", author_id=pid,
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT_ID, message_id="mv_1",
    )
    assert mv_reply is not None and len(emitted) == 1 and emitted[0]["cues"][:2] == ("predator_near", "npc_oribatid")
    assert store.process_chat_command(
        text="!geoze east", display_name="BearTester", author_id=pid,
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT_ID, message_id="mv_1",
    ) is None
    cd_reply = store.process_chat_command(
        text="!geoze graze", display_name="BearTester", author_id=pid,
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT_ID, message_id="cd_1",
    )
    assert cd_reply is not None and "cooldown" in cd_reply.lower() and len(emitted) == 1


def test_biological_lore_accuracy_and_committed_deltas() -> None:
    assert "adhesive" in MICRO_NPCS[4]["persona"].lower() and "0.1" not in MICRO_NPCS[4]["lines"]["greet"]
    assert "40,000-g" not in MICRO_NPCS[3]["lines"]["armor"].lower()
    assert "nine emerald" not in MICRO_NPCS[3]["lines"]["greet"].lower()
    assert "algal cell walls" in ROOM_LORE[6].lower()
    st_before = _base_state(hp=2, max_hp=3, hydration=3, nutrition=3, food_bag=1)
    st_after = _base_state(hp=3, max_hp=3, hydration=2, nutrition=2, food_bag=2)
    formatted = format_geoze_turn_reply("BearTester", st_after, _meta(GEOZE_EV_GRAZED), prev_st=st_before)
    assert len(formatted) <= 200
    for badge in ("❤️‍🩹+1HP", "🍄+1", "🟠HUNGRY", "💧LOW"):
        assert badge in formatted
    st_full = _base_state(hydration=10)
    capped_sip = format_geoze_turn_reply("BearTester", st_full, _meta(GEOZE_EV_SIPPED), prev_st=st_full)
    assert "💧MAX" in capped_sip and len(capped_sip) <= 200


def test_r2_silent_events_and_disabled_status_no_obs_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    for silent_ev in (1, 2, 5, 7, 31):
        plan = resolve_committed_turn_cues(
            receipt_key=f"sil_{silent_ev}", turn_version=1, prev_state=None,
            new_state=_base_state(room=2), meta={"event": silent_ev, "turn_consumed": True, "world_event": 2, "leveled_up": 1},
        )
        assert plan.feedback_cues == () and plan.npc_cue is None and plan.overlay_cue is None
    probe_calls: List[str] = []
    hb_file = tmp_path / "obs_heartbeat.json"
    hb_file.write_text(json.dumps({"ts_ms": (time.time() + 3600.0) * 1000.0}), encoding="utf-8")
    monkeypatch.setenv("GEOZE_SFX_OBS_HEARTBEAT_FILE", str(hb_file))
    disabled_router = GeozeSfxRouter(
        data_dir=tmp_path, enabled=False, allow_in_tests=True,
        obs_running_fn=lambda: probe_calls.append("run") or True,
    )
    assert disabled_router.get_status_summary()["enabled"] is False and probe_calls == []
    enabled_unverified = GeozeSfxRouter(
        data_dir=tmp_path, enabled=True, sink_mode="obs", allow_in_tests=True, obs_running_fn=lambda: True,
    )
    assert enabled_unverified.get_status_summary()["obs_sink_verified"] is False


def test_r2_obs_loopback_timeout_and_disconnect(monkeypatch: pytest.MonkeyPatch) -> None:
    router_mod._OBS_PROBE_CACHE.clear()
    ws_events: List[Any] = []

    class _FakeWs:
        def __init__(self, **kw: Any) -> None:
            ws_events.append(("init", kw.get("host"), kw.get("timeout")))
        def get_input_list(self) -> Any:
            return SimpleNamespace(inputs=[{"inputName": "GEOZE_Browser"}])
        def disconnect(self) -> None:
            ws_events.append(("disconnect",))

    fake_obs_mod = SimpleNamespace(
        OBS_CLIENT=True, obs=SimpleNamespace(ReqClient=_FakeWs),
        OBSController=lambda: SimpleNamespace(host="192.168.1.50", port=4455, password=""),
    )
    monkeypatch.setitem(sys.modules, "modules.platform_integration.antifafm_broadcaster.src.obs_controller", fake_obs_mod)
    monkeypatch.setitem(sys.modules, "modules.platform_integration.antifafm_broadcaster.src.obs_logging_guard", SimpleNamespace(install_obs_logging_guard=lambda: None))
    assert router_mod._probe_existing_obs_input_readonly("GEOZE_Browser") is False and ws_events == []
    router_mod._OBS_PROBE_CACHE.clear()
    fake_obs_mod.OBSController = lambda: SimpleNamespace(host="127.0.0.1", port=4455, password="")
    assert router_mod._probe_existing_obs_input_readonly("GEOZE_Browser") is True
    assert ws_events == [("init", "127.0.0.1", 1.0), ("disconnect",)]
