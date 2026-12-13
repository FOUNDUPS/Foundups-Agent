"""Tests for member inviteGate waitlist write verification and retry behavior."""
import shutil
import subprocess
from pathlib import Path

import pytest

MEMBER_ROOT = Path(__file__).resolve().parent.parent


def test_waitlist_error_and_retry_elements_exist():
    html = (MEMBER_ROOT / "index.html").read_text(encoding="utf-8")
    for token in (
        'id="gateWaitlistConfirmed"',
        'id="gateWaitlistError"',
        'id="gateWaitlistRetryBtn"',
        'id="gateWaitlistAlert"',
        'id="gateWaitlistNoEmailText"',
        "renderWaitlistStatus",
    ):
        assert token in html, f"missing {token}"


@pytest.mark.skipif(not shutil.which("node"), reason="Node is required for Mall waitlist VM tests")
def test_mall_waitlist_vm_suite():
    script = Path(__file__).with_name("mall_waitlist_vm.mjs")
    result = subprocess.run(
        ["node", str(script)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Mall waitlist runtime: 8 passed." in result.stdout, result.stdout + result.stderr
