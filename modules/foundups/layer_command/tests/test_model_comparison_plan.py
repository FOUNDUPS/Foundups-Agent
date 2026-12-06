"""Stage-only planning tests. Independent-audit records here are explicit fixtures."""
import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import model_comparison_plan as p


class ModelComparisonPlanTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix="layer-command-plan-test-")
        self.root=Path(self.folder.name)
        self.dev=self.root/"development"
        self.output=self.root/"plan"
        p.commander_lab.run(self.dev,profiles=[p.commander_lab.default_profiles()[0]],development_seeds=[93001],wall_seconds=30)
        contract=p._read(self.dev/"contract.json")
        audit=dict(accepted=True,contract_digest=p.lab.digest(contract),native_budget_closed=True,
            remaining_native_invocation_slots=0,profiles=1,arena_replays_verified=8,
            artifact_bindings={name:p._sha(self.dev/name) for name in ("contract.json","report.json")})
        p.commander_lab._write(self.dev/"independent-audit.json",audit)
        self.retirement=patch.object(p,"_retirement",return_value=([1234567890123],
            dict(task_allocation_status="CLOSED_24_NO_RESET",historical_unknown_effects_preserved=True)))
        self.retirement.start()

    def tearDown(self):
        self.retirement.stop()
        self.folder.cleanup()

    def test_stages_only_unfunded_source_bound_private_plan_and_public_prompt(self):
        plan=p.stage(self.output,self.dev)
        self.assertEqual(plan["status"],"PLAN_ONLY")
        self.assertEqual(plan["admission"],"NOT_ADMITTED")
        self.assertEqual(plan["actual_authorized_calls"],0)
        self.assertEqual(plan["actual_spend_usd"],"0")
        self.assertIsNone(plan["proposed_only"]["conditional_usd_ceiling"])
        self.assertEqual(plan["proposed_only"]["pricing_status"],"UNPRICED_REQUIRES_ROUTE_METADATA")
        prompt=(self.output/"prompt.txt").read_text()
        for forbidden in ("93001","1234567890123",str(self.dev),"native-budget.json"):
            self.assertNotIn(forbidden,prompt)
        self.assertEqual(hashlib.sha256(prompt.encode()).hexdigest(),plan["shared_prompt_sha256"])
        self.assertEqual(p._sha(self.output/"prompt.txt"),plan["shared_prompt_sha256"])
        for name,digest in plan["source_hashes"].items():
            self.assertEqual(p._sha(self.output/"source-snapshot"/name),digest)
        self.assertFalse((self.output/"native-budget.json").exists())
        self.assertTrue((self.output/"schema.json").is_file())
        self.assertTrue((self.output/"examples.json").is_file())
        self.assertEqual(p._read(self.output/"private-retired-seeds.json")["seeds"],[93001,1234567890123])

    def test_invalid_profiles_or_source_or_report_refuse_before_mkdir(self):
        for profiles in ([],[dict(id="one",model="x")],
                         [dict(id="x",model="qwen/qwen3-coder",authorized=True),dict(id="y",model="other")]):
            with self.subTest(profiles=profiles),self.assertRaises(ValueError):
                p.stage(self.output,self.dev,profiles)
            self.assertFalse(self.output.exists())
        archive=self.dev/"source-snapshot"/"arena.py"
        archive.write_bytes(b"corrupted fixture archive")
        with self.assertRaises(ValueError): p.stage(self.output,self.dev)
        self.assertFalse(self.output.exists())

    def test_replay_hash_and_audit_report_join_refuse_before_outputs(self):
        replay=next((self.dev/"replays").iterdir())
        replay.write_text("tampered replay")
        with self.assertRaisesRegex(ValueError,"replay/profile"):
            p.stage(self.output,self.dev)
        self.assertFalse(self.output.exists())
        report=p._read(self.dev/"report.json")
        report["status"]="incomplete"
        p.commander_lab._write(self.dev/"report.json",report)
        with self.assertRaises(ValueError): p.stage(self.output,self.dev)
        self.assertFalse(self.output.exists())

    def test_metadata_profiles_do_not_create_authority_or_execution_surface(self):
        profiles=[dict(id="qwen-coder-venice",model="qwen/qwen3-coder"),
                  dict(id="sonnet46-anthropic",model="anthropic/claude-sonnet-4.6")]
        plan=p.stage(self.output,self.dev,profiles)
        self.assertEqual(plan["profiles"],profiles)
        self.assertFalse(plan["proposed_only"]["authorization"])
        self.assertEqual(plan["provider_calls"],0)
        self.assertFalse(hasattr(p,"run"))
        self.assertFalse(hasattr(p,"ask"))
        tree=ast.parse(Path(p.__file__).read_text())
        imports=[node.module or "" for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)]
        self.assertFalse(any("runtime" in name for name in imports))
        with self.assertRaises(FileExistsError): p.stage(self.output,self.dev,profiles)


if __name__=="__main__":
    unittest.main()
