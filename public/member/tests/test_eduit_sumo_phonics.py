"""Contract and Node VM tests for EDUIT Sumo Phonics interactive tile (EDUIT-TILE-20261209)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

MEMBER_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = MEMBER_DIR.parent.parent
TESTS_DIR = Path(__file__).resolve().parent


def _resolve_node() -> str | None:
    node = shutil.which("node")
    if node:
        return node
    win_default = Path(r"C:\Program Files\nodejs\node.exe")
    if win_default.exists():
        return str(win_default)
    return None


def test_no_duplicate_eduit_or_kids_episodes_catalog_cards():
    video_catalog = json.loads((MEMBER_DIR / "mall-video-catalog.json").read_text(encoding="utf-8"))
    video_ids = [item["foundup_id"] for item in video_catalog]
    assert video_ids.count("eduit") == 1
    assert video_ids.count("kids_episodes") == 1
    assert "sumophonics" not in video_ids
    assert "storytime" not in video_ids

    eduit = next(item for item in video_catalog if item["foundup_id"] == "eduit")
    assert eduit["launch_readiness"] == "discoverable_only"
    assert "storytime" in eduit["tags"]
    assert "sumophonics" in eduit["tags"]

    mall_catalog = json.loads((MEMBER_DIR / "mall-catalog.json").read_text(encoding="utf-8"))
    mall_ids = [item["foundup_id"] for item in mall_catalog]
    assert mall_ids.count("eduit") == 1
    assert mall_ids.count("kids_episodes") == 1
    assert "sumophonics" not in mall_ids


def test_sumo_phonics_asset_loaded_and_cached_at_current_sw_version():
    sw_text = (MEMBER_DIR / "member-sw.js").read_text(encoding="utf-8")
    version = re.search(r"const CACHE_NAME = 'pfmall-member-v(\d+)';", sw_text).group(1)
    assert f"'/member/js/eduit-sumo-phonics.js?v={version}'" in sw_text

    player_js = (MEMBER_DIR / "js" / "mall-video-player.js").read_text(encoding="utf-8")
    assert f"'/member/js/eduit-sumo-phonics.js?v={version}'" in player_js
    assert "loadEduitSumoPhonics" in player_js


def test_sumo_phonics_zero_mic_camera_pii_and_accessible_targets():
    src = (MEMBER_DIR / "js" / "eduit-sumo-phonics.js").read_text(encoding="utf-8")
    lowered = src.lower()
    for forbidden in ("getusermedia", "mediadevices", "speechrecognition", "localstorage", "sessionstorage", "indexeddb", "docs.google", "drive.google"):
        assert forbidden not in lowered, f"Forbidden capability or storage reference found: {forbidden}"

    assert "speechSynthesis" in src
    assert ".cancel" in src
    assert 'aria-live' in src
    assert 'aria-pressed' in src

    css = (MEMBER_DIR / "css" / "mall-video-player.css").read_text(encoding="utf-8")
    assert ".sumo-letter-btn" in css
    assert "min-height: 48px;" in css
    assert ":focus-visible" in css


def test_single_stage_player_and_field_wiring():
    player_js = (MEMBER_DIR / "js" / "mall-video-player.js").read_text(encoding="utf-8")
    field_js = (MEMBER_DIR / "js" / "mall-tile-field.js").read_text(encoding="utf-8")

    assert "stopInteractiveAudio" in player_js
    assert "disposeInteractiveCanvas" in player_js
    assert "admittedCanvasLeaf('interactive')" in player_js
    assert "eduit:sumophonics" in field_js
    assert "mall-tile-interactive-launch" in field_js


def test_eduit_sumo_phonics_vm_suite():
    node = _resolve_node()
    if not node:
        pytest.skip("Node.js runtime not found on PATH")

    vm_script = TESTS_DIR / "eduit_sumo_phonics_vm.mjs"
    proc = subprocess.run(
        [node, str(vm_script)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "eduit_sumo_phonics_vm.mjs: 7 passed." in proc.stdout
