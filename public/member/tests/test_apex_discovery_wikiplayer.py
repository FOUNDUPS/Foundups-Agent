"""Verification suite for apex FoundUps.com narrated Discovery + shared WikiTube adapter."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
PUBLIC_DIR = REPO_ROOT / "public"
TESTS_DIR = Path(__file__).resolve().parent


def test_apex_discovery_catalog_structure_and_privacy():
    catalog = json.loads((PUBLIC_DIR / "js" / "apex-discovery-catalog.json").read_text(encoding="utf-8"))
    assert catalog["schema_version"] == "apex_discovery_catalog.v1"
    assert catalog["core_deck_count"] == 3
    public = json.loads((PUBLIC_DIR / "f" / "public_catalog.json").read_text(encoding="utf-8"))
    approved_ids = {row["foundup_id"] for row in public["entities"]}
    projects = [row for row in catalog["items"] if row["kind"] == "portfolio_entry"]
    assert {row["foundup_id"] for row in projects} == approved_ids
    assert catalog["portfolio_entry_count"] == len(projects) == len(approved_ids)
    assert catalog["total_entries"] == len(catalog["items"]) == 3 + len(projects)
    assert all(row["public_visible"] and not row.get("staged_private") for row in catalog["items"])

    voice = catalog["voice_profile"]
    assert voice["engine"] == "kokoro-82m"
    assert voice["voice_id"] == "af_heart"

    core = [item for item in catalog["items"] if item["kind"] == "core_deck"]
    assert [(item["title"], item["revision"]) for item in core] == [
        ("What Is a FoundUp?", "r07"),
        ("What Is the FoundUp Mall?", "r02"),
        ("FoundUps Economic Engine", "r05"),
    ]

    # Audio 01..10 MP3 assets backing the default 10-slide Heart overview must exist.
    for idx in range(1, 11):
        assert (PUBLIC_DIR / "overview" / "audio" / f"{idx:02d}.mp3").is_file()

    # Zero leaked private prototype names, Drive links, or hardcoded CABR/WSP15 scores.
    raw = json.dumps(catalog).lower()
    for forbidden in ("the_affair", "getk", "wsp15_mps", "cabr_score", "docs.google", "drive.google"):
        assert forbidden not in raw, f"Forbidden token in apex discovery catalog: {forbidden}"


def test_apex_homepage_preserves_contracts_and_responsive_assets():
    index_html = (PUBLIC_DIR / "index.html").read_text(encoding="utf-8")
    for required in (
        'id="playFoundupsCta"',
        'id="enterBtn"',
        'id="disclaimerModal"',
        'href="/overview/"',
        'id="discovery"',
        "/member/js/mall-video-player.js?v=30",
        "/member/css/mall-video-player.css?v=30",
        "/js/apex-discovery-wikiplayer.js?v=2",
        "/css/apex-discovery-wikiplayer.css?v=1",
    ):
        assert required in index_html, f"Missing apex contract marker: {required}"

    css_text = (PUBLIC_DIR / "css" / "apex-discovery-wikiplayer.css").read_text(encoding="utf-8")
    assert "min-height: 44px;" in css_text
    assert "@media (max-width: 920px)" in css_text
    assert "@media (max-width: 400px)" in css_text

    assert (PUBLIC_DIR / "member" / "discovery" / "docs" / "mall.public.json").is_file()
    assert (PUBLIC_DIR / "member" / "discovery" / "docs" / "classaction.public.json").is_file()


def test_apex_discovery_wikiplayer_vm_suite():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js runtime not found on PATH")

    vm_script = TESTS_DIR / "apex_discovery_wikiplayer_vm.mjs"
    proc = subprocess.run(
        [node, str(vm_script)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "apex_discovery_wikiplayer_vm.mjs: 6 passed." in proc.stdout
