"""Contract tests for dynamic FoundUp score overlay in public/member."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]
MEMBER_DIR = REPO_ROOT / "public" / "member"


def test_public_scores_artifact_valid_and_no_hardcoded_scores_in_html_or_engine():
    scores_path = MEMBER_DIR / "discovery" / "foundup-scores.json"
    assert scores_path.is_file()
    payload = json.loads(scores_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1.0.0"
    assert payload["rubric_version"] == "ecosystem_scope_4factor_draft_v1"
    assert payload["record_count"] == len(payload["records"]) > 0
    assert "trade" not in payload["scores"]
    assert "teachme" not in payload["scores"]

    index_html = (MEMBER_DIR / "index.html").read_text(encoding="utf-8")
    assert "wsp15_mps" not in index_html
    assert "foundup-scores.json" not in index_html

    planes_js = (MEMBER_DIR / "js" / "mall-planes.js").read_text(encoding="utf-8")
    assert "/member/discovery/foundup-scores.json" in planes_js
    assert "private_hold" in planes_js

    sw_js = (MEMBER_DIR / "member-sw.js").read_text(encoding="utf-8")
    assert "foundup-scores\\.json" in sw_js or "foundup-scores.json" in sw_js


def test_mall_score_overlay_vm_suite():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js runtime not found on PATH")
    script = Path(__file__).with_name("mall_score_overlay_vm.mjs")
    proc = subprocess.run(
        [node, str(script)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "mall_score_overlay_vm.mjs: 5 passed." in proc.stdout
