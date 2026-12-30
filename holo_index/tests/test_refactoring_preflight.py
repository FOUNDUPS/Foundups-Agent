"""Check relocation plans on disposable files without starting a model."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from holo_index.qwen_advisor.orchestration.autonomous_refactoring import (
    AutonomousRefactoringOrchestrator,
    RefactoringPlan,
    RefactoringTask,
)


class RefactoringPreflightTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "old" / "helper.py"
        self.source.parent.mkdir()
        self.source.write_text("def value(): return 6\n", encoding="utf-8")
        self.target = self.root / "new" / "helper.py"
        self.caller = self.root / "client.py"
        self.caller.write_text("from old.helper import value as read\n", encoding="utf-8")
        # The planner and executor only need these fields. Skip model and memory setup.
        self.worker = object.__new__(AutonomousRefactoringOrchestrator)
        self.worker.repo_root = self.root
        self.worker.qwen_engine = None

    def single_file_plan(self, refs=()):
        return self.worker.generate_file_relocation_plan(
            str(self.source), str(self.target), {"import_references": refs}
        )

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def assert_rejected(self, plan, *missing, auto=True):
        before = self.snapshot()
        with patch("subprocess.run") as command, patch("builtins.input", return_value="y") as prompt:
            result = self.worker.execute_with_supervision(plan, auto_approve=auto)
        self.assertFalse(result["success"])
        self.assertEqual(result["tasks_completed"], 0)
        self.assertEqual(result["tasks_failed"], len(missing))
        for name in missing:
            self.assertIn(name, " ".join(result["errors"]))
        self.assertEqual(before, self.snapshot())
        command.assert_not_called()
        prompt.assert_not_called()

    def test_import_repair_and_test_are_not_silently_completed(self):
        plan = self.single_file_plan([(str(self.caller), 1, "from old.helper import value as read")])
        self.assert_rejected(plan, "update_import", "run_tests")

    def test_move_with_no_references_still_requires_verification(self):
        self.caller.unlink()
        self.assert_rejected(self.single_file_plan(), "run_tests")

    def test_bulk_cleanup_cannot_precede_verification(self):
        plan = self.worker.generate_refactoring_plan(
            str(self.source), str(self.target.parent), {"import_references": [], "wsp_violations": []}
        )
        self.assert_rejected(plan, "run_tests", auto=False)

    def test_unknown_step_after_move_blocks_whole_plan(self):
        plan = self.single_file_plan()
        plan.tasks[-1].task_type = "unknown_step"
        self.assert_rejected(plan, "unknown_step")

    def test_supported_filesystem_tasks_still_work(self):
        plan = self.single_file_plan()
        plan.tasks = plan.tasks[:2]
        expected = self.source.read_bytes()
        result = self.worker.execute_with_supervision(plan, auto_approve=True)
        self.assertTrue(result["success"])
        self.assertEqual(result["tasks_completed"], 2)
        self.assertEqual(self.target.read_bytes(), expected)
        self.assertFalse(self.source.exists())

    def test_failed_move_never_runs_plan_supplied_command(self):
        missing = str(self.root / "absent.py")
        task = RefactoringTask("move_file", missing, str(self.target), "missing", "", [])
        plan = RefactoringPlan([task], 1, [], [], "do-not-execute")
        with patch("subprocess.run") as command:
            result = self.worker.execute_with_supervision(plan, auto_approve=True)
        self.assertFalse(result["success"])
        self.assertEqual(result["tasks_failed"], 1)
        self.assertTrue(result["errors"])
        command.assert_not_called()

    def test_empty_plan_cannot_report_success(self):
        plan = self.single_file_plan()
        plan.tasks.clear()
        result = self.worker.execute_with_supervision(plan, auto_approve=True)
        self.assertFalse(result["success"])
        self.assertTrue(result["errors"])

    def test_rejection_after_directory_creation_reports_partial_progress(self):
        plan = self.single_file_plan()
        plan.tasks = plan.tasks[:2]
        with patch("builtins.input", side_effect=["y", "n"]), patch("subprocess.run") as command:
            result = self.worker.execute_with_supervision(plan)
        self.assertFalse(result["success"])
        self.assertEqual(result["tasks_completed"], 1)
        self.assertIn("Partial execution", " ".join(result["errors"]))
        self.assertTrue(self.target.parent.is_dir())
        self.assertFalse(self.target.exists())
        self.assertTrue(self.source.exists())
        command.assert_not_called()

    def test_failed_move_prevents_following_cleanup(self):
        plan = self.single_file_plan()
        plan.tasks[1].source_path = str(self.root / "absent.py")
        plan.tasks[-1] = RefactoringTask("cleanup", str(self.source.parent), "", "", "", [])
        with patch("subprocess.run") as command:
            result = self.worker.execute_with_supervision(plan, auto_approve=True)
        self.assertFalse(result["success"])
        self.assertEqual(result["tasks_completed"], 1)
        self.assertEqual(result["tasks_failed"], 1)
        self.assertIn("Partial execution", " ".join(result["errors"]))
        self.assertTrue(self.source.exists())
        command.assert_not_called()
