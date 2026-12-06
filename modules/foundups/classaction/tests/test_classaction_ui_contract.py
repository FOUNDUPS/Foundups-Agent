"""Static and Node VM verification for the non-hosted legacy Stage 1 mobile UI."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
UI_DIR = Path(__file__).parent / "fixtures" / "legacy"
VM_TEST = UI_DIR / "tests" / "classaction_ui_vm.mjs"


class TestClassActionUiContract:
    def test_required_static_files_exist(self):
        for rel in (
            "index.html",
            "css/classaction.css",
            "js/classaction-data.js",
            "js/classaction-gate.js",
            "js/classaction-app.js",
            "tests/classaction_ui_vm.mjs",
        ):
            assert (UI_DIR / rel).is_file(), f"Missing UI file: {rel}"

    def test_large_print_and_touch_targets_in_css(self):
        css = (UI_DIR / "css" / "classaction.css").read_text(encoding="utf-8")
        assert 'data-large-print="true"' in css
        assert "min-height: 44px" in css
        assert "min-width: 44px" in css

    def test_no_attachments_in_claimant_stage_1(self):
        app_js = (UI_DIR / "js" / "classaction-app.js").read_text(encoding="utf-8")
        assert 'type="file"' not in app_js

    def test_node_ui_vm_suite_passes(self):
        node = shutil.which("node")
        assert node, "node executable required to run classaction_ui_vm.mjs"
        res = subprocess.run(
            [node, str(VM_TEST)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"VM suite failed: {res.stdout}\n{res.stderr}"
        assert "CLASSACTION_UI_VM_ALL_PASSED" in res.stdout

