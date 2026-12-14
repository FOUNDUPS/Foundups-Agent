"""Tests for First Operational Test & Read-Only Dual-Run Reconciliation Harness."""

from __future__ import annotations

from pathlib import Path
import pytest

try:
    from modules.communication.moltbot_bridge.src.kitchen_wave_adapter import (
        WaveBoundaryViolation,
        validate_kitchen_storage_sink,
    )
    from modules.communication.moltbot_bridge.src.kitchen_wave_dual_run import (
        DriveGmailKitchenSnapshot,
        DriveGmailTicketRecord,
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
    result = run_first_operational_pilot(tmp_path, ticket_id="WAVE-PILOT-001")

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
