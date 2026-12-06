"""Independent failure-path regression; synthetic provider, no network execution."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import experiment as lab


class ProgressCheckpointTests(unittest.TestCase):
    def test_successful_proposal_evidence_survives_later_evaluation_timeout(self):
        evidence = {
            "made_network_call": True,
            "usage_verified": True,
            "cost_accounting_complete": True,
            "usage": {"cost_microcredits": 123},
            "provider_call_receipt_id": "synthetic-checkpoint-call-1",
        }

        class FakeRuntime:
            def __init__(self):
                self.roles = []

            def ask(self, prompt, role):
                self.roles.append(role)
                return {"ok": True, "content": json.dumps({
                    "policy": copy.deepcopy(lab.INITIAL),
                    "reflection": "Synthetic test proposal; no actual provider call.",
                }), "evidence": copy.deepcopy(evidence)}

        runtime = FakeRuntime()
        with tempfile.TemporaryDirectory(prefix="layer-command-checkpoint-") as folder:
            output = Path(folder) / "run"
            labels = []

            def evaluate(policy, seeds, config, **kwargs):
                labels.append(kwargs["label"])
                if kwargs["label"] == "initial-train":
                    self.assertEqual(runtime.roles, [])
                    return dict(matches=16, fitness=.5, draw_rate=1., average_turns=60)
                # Independent oracle: evidence is durable before candidate evaluation.
                checkpoint = json.loads((output / "progress.json").read_text(encoding="utf-8"))
                self.assertEqual(checkpoint["provider_evidence"], [evidence])
                self.assertFalse(checkpoint["local_research_selection"])
                self.assertFalse(checkpoint["production_promotion"])
                raise TimeoutError("synthetic timeout after successful proposal")

            with patch.object(lab, "evaluate", side_effect=evaluate), patch.object(lab, "_record_wre") as memory:
                report = lab.run(output, runtime=runtime, generations=1, wall_seconds=300)
                memory.assert_not_called()

            self.assertEqual(labels, ["initial-train", "g0-train"])
            self.assertEqual(runtime.roles, ["proposer"])
            self.assertEqual(report["provider_evidence"], [evidence])
            self.assertEqual(report["stop_reason"], "wall_cap")
            self.assertTrue(report["incomplete"])
            self.assertFalse(report["local_research_selection"])
            self.assertFalse(report["production_promotion"])
            self.assertIsNone(report["final_paired_gain"])
            self.assertEqual(json.loads((output / "report.json").read_text(encoding="utf-8")), report)
            self.assertFalse((output / "progress.pending").exists())


if __name__ == "__main__":
    unittest.main()
