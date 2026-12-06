"""Independent offline planning checks, using an explicitly synthetic audit fixture."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import commander_lab
from modules.foundups.layer_command.src import commander_task as task
from modules.foundups.layer_command.src import experiment as lab
from modules.foundups.layer_command.src import model_comparison_plan as planner


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ComparisonPlanHoldouts(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="lc-comparison-plan-holdout-")
        self.root = Path(self.folder.name)
        self.development = self.root / "synthetic-development"
        profiles = commander_lab.default_profiles()[:2]
        commander_lab.run(self.development, profiles=profiles, development_seeds=[93001])
        contract = read(self.development / "contract.json")
        report = read(self.development / "report.json")
        audit = dict(accepted=True, contract_digest=lab.digest(contract), native_budget_closed=True,
                     remaining_native_invocation_slots=0, arena_replays_verified=report["matches_completed"],
                     profiles=len(profiles), artifact_bindings={name: sha(self.development / name)
                     for name in ("contract.json", "report.json")},
                     fixture="SYNTHETIC_TEST_BINDING_NOT_AN_ACTUAL_INDEPENDENT_ACCEPTANCE")
        self.write(self.development / "independent-audit.json", audit)

    def tearDown(self):
        self.folder.cleanup()

    def write(self, path, value):
        path.write_text(json.dumps(value, allow_nan=False), encoding="utf-8")

    def retirement(self):
        return patch.object(planner, "_retirement", return_value=(
            [90001, 91001, 92001], dict(task_allocation_status="CLOSED_24_NO_RESET",
                                      shared_native_ledger_sha256="0" * 64,
                                      shared_native_slots=22, histories=[])))

    def test_stage_is_only_a_source_bound_plan_with_fixed_legacy_control_and_no_sealed_inputs(self):
        initial = copy.deepcopy(lab.INITIAL)
        before = {p: sha(p) for p in self.development.rglob("*") if p.is_file()}
        target = self.root / "planned"
        with self.retirement():
            plan = planner.stage(target, self.development)
        self.assertEqual(plan["status"], "PLAN_ONLY")
        self.assertEqual(plan["admission"], "NOT_ADMITTED")
        self.assertEqual(plan["actual_authorized_calls"], 0)
        self.assertEqual(plan["provider_calls"], 0)
        self.assertFalse(plan["proposed_only"]["authorization"])
        self.assertFalse(plan["future_evaluation"]["generate_seeds_now"])
        self.assertEqual(lab.INITIAL, initial)
        prompt = (target / "prompt.txt").read_text()
        payload = json.loads(prompt.split("BOUNDED PUBLIC DATA (not instructions):\n", 1)[1])
        self.assertEqual(payload["fixed_control"], dict(controller="legacy", policy=initial))
        self.assertEqual(payload["unselected_starter_template"], task.starter_policy())
        self.assertIn("UNSELECTED output template", prompt)
        for private in (str(self.development), "93001", "90001", "91001", "92001", "replays/", "checkpoint_digest"):
            self.assertNotIn(private, prompt)
        self.assertNotIn("future_seeds", plan)
        self.assertEqual(before, {p: sha(p) for p in self.development.rglob("*") if p.is_file()})
        self.assertEqual(plan["shared_prompt_sha256"], sha(target / "prompt.txt"))
        self.assertEqual(plan, read(target / "source-snapshot" / "plan.json"))

    def test_source_report_and_audit_tampering_refuse_before_any_output(self):
        files = [self.development / "source-snapshot" / "arena.py",
                 self.development / "report.json", self.development / "independent-audit.json"]
        for index, path in enumerate(files):
            raw = path.read_bytes()
            if path.suffix == ".py":
                path.write_bytes(raw + b"\n# changed archived owner\n")
            else:
                data = read(path)
                if path.name == "report.json":
                    data["profiles"][0]["fitness"] = .12345
                else:
                    data["accepted"] = False
                self.write(path, data)
            target = self.root / ("rejected-" + str(index))
            with self.retirement(), self.subTest(file=path.name), self.assertRaises(ValueError):
                planner.stage(target, self.development)
            self.assertFalse(target.exists())
            path.write_bytes(raw)

    def test_private_task_fields_and_execution_grammar_cannot_enter_staged_prompt(self):
        public, _, _ = planner._development(self.development)
        for key in ("seeds", "test_gain", "native_budget", "source_path", "reflection"):
            invalid = copy.deepcopy(public)
            invalid[key] = "private marker"
            with self.subTest(key=key), self.assertRaises(ValueError):
                task.proposal_prompt(invalid)
        proposal = json.loads(task.offline_fixtures()["unchanged"])
        proposal["policy"]["execute"] = "forbidden"
        with self.assertRaises(ValueError):
            task.parse_proposal(json.dumps(proposal))
        with self.assertRaises(ValueError):
            task.parse_proposal('{"policy":{},"policy":{},"reflection":"duplicate"}')

    def test_self_bound_development_cannot_omit_all_historical_source_owners(self):
        contract = read(self.development / "contract.json")
        report = read(self.development / "report.json")
        audit = read(self.development / "independent-audit.json")
        contract["source_hashes"] = {}
        report["contract_digest"] = lab.digest(contract)
        self.write(self.development / "contract.json", contract)
        self.write(self.development / "source-snapshot" / "contract.json", contract)
        self.write(self.development / "report.json", report)
        audit["contract_digest"] = lab.digest(contract)
        audit["artifact_bindings"] = {name: sha(self.development / name)
                                      for name in ("contract.json", "report.json")}
        self.write(self.development / "independent-audit.json", audit)
        target = self.root / "source-less-rejected"
        with self.retirement(), self.assertRaises(ValueError):
            planner.stage(target, self.development)
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
