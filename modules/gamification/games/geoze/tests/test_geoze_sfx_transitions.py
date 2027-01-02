# -*- coding: utf-8 -*-
"""Dynamic Sink-Transition, Mute/Cancel & OBS Ambience Expiry Tests (`GEOZE-ONBOARD-20261212#SFX` R4)."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import threading
from typing import List

import pytest

from modules.gamification.games.geoze.src.sfx_resolver import SFX_ASSETS_DIR
from modules.gamification.games.geoze.src.sfx_router import (
    GeozeSfxRouter,
    reset_geoze_sfx_router_for_tests,
)
from modules.gamification.games.src.geoze_mud_kernel import (
    GEOZE_EV_MOVED_SAFE,
    GEOZE_EV_SIPPED,
)


def _st(room: int = 0, hp: int = 3, hydration: int = 8) -> dict:
    return {
        "room": room, "hp": hp, "max_hp": 3, "hydration": hydration, "nutrition": 8,
        "level": 1, "vault_room": 5, "food_bag": 1, "flags": 0, "mode": "awake",
        "wake_requested": False, "hidden": False, "p_unlocked": False,
        "tracked": False, "snared": False, "con": 12, "siz": 10, "dex": 13, "pow": 14,
        "xp": 0, "moves": 1, "armor": 0, "relics": 0, "npc_dmg": 0,
        "sk_forage": 58, "sk_stealth": 60, "sk_track": 52, "sk_crypto": 64,
    }


def _meta(event: int) -> dict:
    return {
        "event": event, "roll": 42, "tier": 3, "leveled_up": 0, "hint_dir": 3,
        "world_event": 0, "grace_renewed": False, "turn_consumed": True, "dmg_flag": 0,
    }


def test_speaker_to_obs_transition_drains_or_defers_and_cancels_queued_cues(tmp_path: Path) -> None:
    obs_active = [False]
    played: List[str] = []
    cancels: List[str] = []
    in_flight_started = threading.Event()
    release_in_flight = threading.Event()

    def slow_player(wav_path: Path) -> bool:
        played.append(wav_path.stem)
        in_flight_started.set()
        release_in_flight.wait(timeout=1.5)
        return True

    router = GeozeSfxRouter(
        data_dir=tmp_path / "trans_spk_obs", enabled=True, sink_mode="auto", allow_in_tests=True,
        speaker_player=slow_player, speaker_canceller=lambda: cancels.append("purge"),
        obs_running_fn=lambda: obs_active[0], obs_verified_fn=lambda: obs_active[0],
        transition_drain_sec=0.06,
    )
    try:
        r1 = router.emit_committed_turn(receipt_key="t1", turn_version=1, prev_state=_st(0), new_state=_st(1), meta=_meta(GEOZE_EV_MOVED_SAFE))
        assert r1["emitted"] is True and r1["sink"] == "pc_speaker" and in_flight_started.wait(timeout=1.5)
        r2 = router.emit_committed_turn(receipt_key="t2", turn_version=2, prev_state=_st(1), new_state=_st(2), meta=_meta(GEOZE_EV_SIPPED))
        assert r2["emitted"] is True and r2["sink"] == "pc_speaker"

        obs_active[0] = True
        r3_deferred = router.emit_committed_turn(receipt_key="t3", turn_version=3, prev_state=_st(2), new_state=_st(3), meta=_meta(GEOZE_EV_SIPPED))
        assert r3_deferred["emitted"] is False and r3_deferred["reason"] == "deferred_speaker_draining"
        assert cancels != [] and not (tmp_path / "trans_spk_obs" / "obs_events.json").exists()

        release_in_flight.set()
        assert router._speaker_idle_event.wait(timeout=1.0) and len(played) == 1
        r3_obs = router.emit_committed_turn(receipt_key="t3", turn_version=3, prev_state=_st(2), new_state=_st(3), meta=_meta(GEOZE_EV_SIPPED))
        assert r3_obs["emitted"] is True and r3_obs["sink"] == "obs" and len(played) == 1
    finally:
        release_in_flight.set()
        router.shutdown(timeout=1.0)
        reset_geoze_sfx_router_for_tests()


def test_obs_to_speaker_fallback_and_explicit_mute_stop_all_audio(tmp_path: Path) -> None:
    obs_active = [True]
    played: List[str] = []
    cancels: List[str] = []
    sfx_dir = tmp_path / "trans_obs_spk"
    router = GeozeSfxRouter(
        data_dir=sfx_dir, enabled=True, ambience_enabled=True, sink_mode="auto", allow_in_tests=True,
        speaker_player=lambda p: (played.append(p.stem) or True),
        speaker_canceller=lambda: cancels.append("purge"),
        obs_running_fn=lambda: obs_active[0], obs_verified_fn=lambda: obs_active[0],
    )
    try:
        # 1. Active OBS turn with ambience
        r_obs = router.emit_committed_turn(
            receipt_key="o1", turn_version=1, prev_state=_st(0), new_state=_st(2), meta=_meta(GEOZE_EV_MOVED_SAFE),
        )
        assert r_obs["emitted"] is True and r_obs["sink"] == "obs" and played == []
        pkt1 = json.loads((sfx_dir / "obs_events.json").read_text(encoding="utf-8"))
        assert pkt1["stop_all"] is False and pkt1["active_sink"] == "obs"

        # 2. OBS drops offline -> router publishes `stop_all: true, active_sink: 'pc_speaker'` BEFORE speaker plays!
        obs_active[0] = False
        r_spk = router.emit_committed_turn(
            receipt_key="o2", turn_version=2, prev_state=_st(2), new_state=_st(2, hydration=9),
            meta=_meta(GEOZE_EV_SIPPED), blocking=True,
        )
        assert r_spk["emitted"] is True and r_spk["sink"] == "pc_speaker" and len(played) == 1
        pkt_stop = json.loads((sfx_dir / "obs_events.json").read_text(encoding="utf-8"))
        assert pkt_stop["stop_all"] is True and pkt_stop["active_sink"] == "pc_speaker" and pkt_stop["recent_events"] == []

        # 3. Re-enable OBS, emit, then explicit `set_muted(True)` -> publishes `stop_all: true, muted: true` and blocks playback!
        obs_active[0] = True
        router.emit_committed_turn(
            receipt_key="o3", turn_version=3, prev_state=_st(2), new_state=_st(3), meta=_meta(GEOZE_EV_MOVED_SAFE),
        )
        stop_res = router.set_muted(True)
        assert stop_res["obs_stop_published"] is True
        pkt_mute = json.loads((sfx_dir / "obs_events.json").read_text(encoding="utf-8"))
        assert pkt_mute["stop_all"] is True and pkt_mute["muted"] is True
        r_muted = router.emit_committed_turn(
            receipt_key="o4", turn_version=4, prev_state=_st(3), new_state=_st(4),
            meta=_meta(GEOZE_EV_SIPPED), blocking=True,
        )
        assert r_muted["emitted"] is False and r_muted["sink"] == "none" and len(played) == 1
    finally:
        router.shutdown(timeout=1.0)
        reset_geoze_sfx_router_for_tests()


_OBS_VM_HARNESS_JS = r"""
const assert = require('assert'), fs = require('fs'), vm = require('vm');
const script = fs.readFileSync(process.argv[2], 'utf8').split('<script>')[1].split('</script>')[0];
let nowMs = 100000, nextResp = { ok: true, pkt: null };
const el = () => ({ classList: { add() {}, remove() {} }, addEventListener() {}, textContent: '' });
class FakeAudio {
  constructor(src) { this.src = src; this.paused = true; this.loop = false; this.volume = 1; }
  addEventListener() {}
  play() { this.paused = false; return Promise.resolve(); }
  pause() { this.paused = true; }
}
const win = { location: { search: '?test_hook=1&ambience=1&ambience_ttl_ms=4000' } };
vm.runInNewContext(script, {
  window: win, URLSearchParams, Audio: FakeAudio, Number, Boolean, Math, Array, Set, Promise,
  Date: { now: () => nowMs }, document: { getElementById: el },
  setTimeout: (fn) => { fn(); return 1; }, clearTimeout: () => {}, setInterval: () => 1,
  encodeURIComponent,
  fetch: async () => {
    if (nextResp.throwErr) throw new Error('ENOENT');
    return { ok: nextResp.ok, json: async () => nextResp.pkt };
  },
});
const hook = win.__geozeObsSoundboardTest;
(async () => {
  nextResp = { ok: true, pkt: { seq: 5, active_sink: 'obs', volume: 0.5, ambience_enabled: true, ambience_ttl_ms: 4000, updated_utc_ms: nowMs,
    recent_events: [{ seq: 5, receipt_key: 'r1', feedback_cues: ['sip_dew'], ambience_cue: 'amb_moss_dome', pause_ambience: false, emitted_utc_ms: nowMs }] } };
  await hook.poll();
  assert.strictEqual(hook.getState().currentAmbienceId, 'amb_moss_dome');
  assert.strictEqual(hook.getState().ambiencePaused, false);
  nowMs += 5000;
  await hook.poll();
  assert.strictEqual(hook.getState().ambiencePaused, true);
  nextResp = { ok: true, pkt: { seq: 6, active_sink: 'obs', volume: 0.5, ambience_enabled: true, ambience_ttl_ms: 4000, updated_utc_ms: nowMs,
    recent_events: [{ seq: 6, receipt_key: 'r2', feedback_cues: ['move_creep'], ambience_cue: 'amb_hydra_rapids', pause_ambience: false, emitted_utc_ms: nowMs }] } };
  await hook.poll();
  assert.strictEqual(hook.getState().ambiencePaused, false);
  nextResp = { ok: false, pkt: null };
  await hook.poll(); await hook.poll(); await hook.poll();
  assert.strictEqual(hook.getState().ambiencePaused, true);
  nowMs += 500;
  nextResp = { ok: true, pkt: { seq: 1, active_sink: 'obs', volume: 0.5, ambience_enabled: true, ambience_ttl_ms: 4000, updated_utc_ms: nowMs,
    recent_events: [{ seq: 1, receipt_key: 'r2', feedback_cues: ['move_creep'], ambience_cue: 'amb_moss_dome', pause_ambience: false, emitted_utc_ms: nowMs }] } };
  await hook.poll();
  assert.strictEqual(hook.getState().ambiencePaused, true);
  nowMs += 200;
  nextResp = { ok: true, pkt: { seq: 2, active_sink: 'obs', volume: 0.5, ambience_enabled: true, ambience_ttl_ms: 4000, updated_utc_ms: nowMs,
    recent_events: [{ seq: 2, receipt_key: 'r3', feedback_cues: ['sip_dew'], ambience_cue: 'amb_moss_dome', pause_ambience: false, emitted_utc_ms: nowMs }] } };
  await hook.poll();
  assert.strictEqual(hook.getState().ambiencePaused, false);
  nextResp = { ok: true, pkt: { seq: 3, active_sink: 'pc_speaker', stop_all: true, muted: true, updated_utc_ms: nowMs, recent_events: [] } };
  await hook.poll();
  assert.strictEqual(hook.getState().ambiencePaused, true);
  assert.strictEqual(hook.getState().activeVoicesCount, 0);
  // Stale packet with new seq (pktSeq > lastSeq, pktAgeMs > ttlMs) must advance lastSeq without playing or restarting ambience
  const staleTs = nowMs;
  nowMs += 9000;
  nextResp = { ok: true, pkt: { seq: 10, active_sink: 'obs', volume: 0.5, ambience_enabled: true, ambience_ttl_ms: 4000, updated_utc_ms: staleTs,
    recent_events: [{ seq: 10, receipt_key: 'r_stale', feedback_cues: ['death'], ambience_cue: 'amb_moss_dome', pause_ambience: false, emitted_utc_ms: staleTs }] } };
  await hook.poll();
  assert.strictEqual(hook.getState().lastSeq, 10);
  assert.strictEqual(hook.getState().ambiencePaused, true);
  assert.strictEqual(hook.getState().activeVoicesCount, 0);
  console.log('OBS_OVERLAY_TRANSITIONS_OK');
})();
"""


def test_obs_html_overlay_ambience_ttl_missing_ipc_mute_and_daemon_restart(tmp_path: Path) -> None:
    node_bin = shutil.which("node")
    assert node_bin is not None, "node runtime required for OBS HTML poll verification"
    html_path = SFX_ASSETS_DIR / "geoze_obs_soundboard.html"
    harness = tmp_path / "run_obs_overlay_vm.js"
    harness.write_text(_OBS_VM_HARNESS_JS, encoding="utf-8")
    proc = subprocess.run([node_bin, str(harness), str(html_path)], capture_output=True, text=True, timeout=10, check=True)
    assert "OBS_OVERLAY_TRANSITIONS_OK" in proc.stdout
