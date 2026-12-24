"""Tests for the approved-public-entries-only Check out our FoundUps Mall footer."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

MEMBER_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_ROOT = MEMBER_ROOT.parent


def test_full_mall_has_no_duplicate_homepage_shelf():
    projection = (MEMBER_ROOT / "js/mall-video-projection.js").read_text(encoding="utf-8")
    footer_js = (MEMBER_ROOT / "js/mall-approved-footer.js").read_text(encoding="utf-8")
    footer_css = (MEMBER_ROOT / "css/mall-approved-footer.css").read_text(encoding="utf-8")

    assert "window.mallApprovedFooter?.mount?.()" not in projection
    assert "/member/css/mall-approved-footer.css" not in projection
    homepage = (PUBLIC_ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="discovery"' in homepage
    assert "Check out our FoundUps" in footer_js
    assert "Enter Play FoundUps" in footer_js
    assert "/f/public_catalog.json" in footer_js
    assert "[data-mall-video-scope] .mall-approved-footer" in footer_css


def test_public_catalog_excludes_hidden_and_unapproved_entries():
    catalog = json.loads((PUBLIC_ROOT / "f/public_catalog.json").read_text(encoding="utf-8"))
    ids = {item["foundup_id"] for item in catalog["entities"]}
    assert ids, "public_catalog.json must have approved public entries"
    for blocked in ("the_affair", "getk", "ride", "shop", "layer_command", "labs", "agent_market"):
        assert blocked not in ids, f"{blocked} leaked into public_catalog.json"


def test_wikitube_and_overview_decks_preserved():
    wikitube = json.loads((MEMBER_ROOT / "mall-public-video-catalog.json").read_text(encoding="utf-8"))
    assert "hpc" in wikitube and len(wikitube["hpc"]["lane"]["videos"]) > 0
    overview = (PUBLIC_ROOT / "overview/index.html").read_text(encoding="utf-8")
    assert "What’s a FoundUp?" in overview or "What's a FoundUp?" in overview


@pytest.mark.skipif(not shutil.which("node"), reason="Node is required for Mall approved footer VM tests")
def test_mall_approved_footer_vm_suite():
    script = Path(__file__).with_name("mall_approved_footer_vm.mjs")
    result = subprocess.run(
        ["node", str(script)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Mall approved footer runtime: 7 passed." in result.stdout, result.stdout + result.stderr
