"""Tests for First Operational Test & Read-Only Dual-Run Reconciliation Harness."""

from __future__ import annotations

from pathlib import Path
import hashlib
import pytest

try:
    from modules.communication.moltbot_bridge.src.kitchen_wave_adapter import (
        WaveBoundaryViolation,
        validate_kitchen_storage_sink,
    )
    from modules.communication.moltbot_bridge.src.kitchen_wave_dual_run import (
        DriveGmailKitchenSnapshot,
        DriveGmailTicketRecord,
        _minimal_png_bytes,
        run_first_operational_pilot,
    )
    from modules.infrastructure.database.src.db_manager import DatabaseManager
except ImportError as exc:
    pytest.skip(f"Portable engine/wave modules unavailable: {exc}", allow_module_level=True)


@pytest.fixture(autouse=True)
def reset_db_singleton():
    DatabaseManager.reset_for_tests()
    yield
    DatabaseManager.reset_for_tests()


def test_first_operational_pilot_full_lifecycle_and_readonly_reconciliation(tmp_path: Path):
    class SyntheticFixtureScanner:
        """Accept only this test's generated PNG; not a malware scanner."""

        calls = 0

        def scan(self, raw_bytes: bytes, *, detected_mime: str, sha256_digest: str):
            assert raw_bytes == _minimal_png_bytes()
            assert detected_mime == "image/png"
            assert sha256_digest == hashlib.sha256(raw_bytes).hexdigest()
            self.calls += 1
            return {"verdict": "CLEAN", "detail": "synthetic_fixture_only"}

    scanner = SyntheticFixtureScanner()
    result = run_first_operational_pilot(
        tmp_path, attachment_scanner=scanner, ticket_id="WAVE-PILOT-001"
    )
    assert scanner.calls == 1  # Invalid magic is rejected before scanner use.

    assert result["ot_body"] == "Pilot scope [auditor] [builder]"
    assert result["inline_reply_body"] == "Verify OT anchor"
    assert result["catchup_versions"] == [2, 3]
    assert result["playback_version"] == 2
    assert result["quarantined_status"] == 400
    assert result["attachment_download_headers"]["x-content-type-options"] == "nosniff"
    assert result["attachment_download_headers"]["content-security-policy"] == "sandbox"
    assert result["revocation_statuses"] == (403, 403)
    assert result["self_audit_status"] == 403

    rec = result["reconciliation"]
    assert rec["reconciled"] is True
    assert rec["authority_mode"] == "READ_ONLY_SHADOW"
    assert rec["drive_gmail_mutations"] == 0
    assert rec["mismatches"] == []
    assert rec["moshpit_stakeholder_count"] >= 8
    assert rec["tickets"][0]["wave_status"] == "INTEGRATED"
    assert rec["tickets"][0]["work_ledger_status"] == "MERGED"
    assert rec["tickets"][0]["builder_agent_id"] == "0102-builder"
    assert rec["tickets"][0]["auditor_agent_id"] == "0102-auditor"
    assert rec["tickets"][0]["audit_verdict"] == "PASS"


@pytest.mark.parametrize("scanner", [None, object()])
def test_pilot_rejects_unconfigured_scanner_before_creating_state(tmp_path: Path, scanner):
    with pytest.raises(ValueError, match="pilot_attachment_scanner_required"):
        run_first_operational_pilot(tmp_path, attachment_scanner=scanner)
    assert list(tmp_path.iterdir()) == []


def test_dual_run_snapshot_refuses_mutable_mode_and_gotjunk_sink():
    with pytest.raises(ValueError, match="read_only=True"):
        DriveGmailKitchenSnapshot(
            snapshot_id="bad-snap",
            tickets=(
                DriveGmailTicketRecord(
                    ticket_id="T-1",
                    expected_status="INTEGRATED",
                    expected_builder_agent_id="0102-builder",
                    expected_auditor_agent_id="0102-auditor",
                    expected_audit_verdict="PASS",
                    expected_ledger_status="MERGED",
                    min_moshpit_events=1,
                ),
            ),
            read_only=False,
        )

    with pytest.raises(WaveBoundaryViolation):
        validate_kitchen_storage_sink("gotjunk_kitchen_pilot")
