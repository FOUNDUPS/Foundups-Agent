import asyncio
from pathlib import Path
from unittest.mock import Mock

from holo_index.monitoring.root_violation_monitor.src.root_violation_monitor import (
    GemmaRootViolationMonitor,
)


def _write(path: Path, content: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_scan_root_violations_allows_repo_level_configs(tmp_path):
    _write(tmp_path / "firebase.json")
    _write(tmp_path / "firestore.rules")
    _write(tmp_path / "firestore.indexes.json")
    _write(tmp_path / ".firebaserc")
    _write(tmp_path / "pyrightconfig.json")
    _write(tmp_path / "check_port_sentinel.py", "print('probe')\n")

    monitor = GemmaRootViolationMonitor(repo_root=tmp_path)
    monitor.telemetry_logger = None

    result = asyncio.run(monitor.scan_root_violations())
    violations = {item["filename"]: item for item in result["violations"]}

    assert "firebase.json" not in violations
    assert "firestore.rules" not in violations
    assert "firestore.indexes.json" not in violations
    assert ".firebaserc" not in violations
    assert "pyrightconfig.json" not in violations
    assert violations["check_port_sentinel.py"]["violation_type"] == "script_in_root"


def test_target_location_routes_root_operator_scripts(tmp_path):
    monitor = GemmaRootViolationMonitor(repo_root=tmp_path)

    assert (
        monitor._determine_target_location_qwen("check_port_sentinel.py", {})
        == "scripts/verification/check_port_sentinel.py"
    )
    assert (
        monitor._determine_target_location_qwen("fix_openclaw_auth.py", {})
        == "scripts/fix_openclaw_auth.py"
    )
    assert (
        monitor._determine_target_location_qwen("check_discord_logs.sh", {})
        == "scripts/verification/check_discord_logs.sh"
    )


def test_refactoring_rejection_preserves_root_file_and_its_caller(tmp_path, monkeypatch):
    from holo_index.qwen_advisor.orchestration import autonomous_refactoring

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "check_helper.py"
    caller = tmp_path / "caller.py"
    _write(source, "def value(): return 6\n")
    _write(caller, "from check_helper import value\n")
    before = {path.name: path.read_bytes() for path in (source, caller)}
    worker = object.__new__(autonomous_refactoring.AutonomousRefactoringOrchestrator)
    worker.repo_root = tmp_path
    worker.qwen_engine = None
    worker.analyze_module_dependencies = lambda _: {
        "import_references": [(str(caller), 1, "from check_helper import value")]
    }
    worker.store_refactoring_pattern = Mock()
    monkeypatch.setattr(
        autonomous_refactoring, "AutonomousRefactoringOrchestrator", lambda _: worker
    )
    monitor = object.__new__(GemmaRootViolationMonitor)
    monitor.root_path = tmp_path

    accepted = asyncio.run(monitor._apply_qwen_refactoring(source, source.name))

    assert accepted is False
    assert {path.name: path.read_bytes() for path in (source, caller)} == before
    assert not (tmp_path / "scripts").exists()
    recorded = worker.store_refactoring_pattern.call_args.kwargs["results"]
    assert recorded["success"] is False
    assert recorded["tasks_completed"] == 0
