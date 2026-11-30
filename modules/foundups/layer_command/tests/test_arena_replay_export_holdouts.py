"""Independent ARENA5 projection checks; no model or development trials."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from modules.foundups.layer_command.src import arena
from modules.foundups.layer_command.src import arena_replay_export as exporter


class ArenaReplayExportHoldouts(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="lc-arena-view-holdout-")
        self.root = Path(self.folder.name)
        self.input = self.root / "record.json"

    def tearDown(self):
        self.folder.cleanup()

    def fixture(self, team="A", changed=False):
        other = "B" if team == "A" else "A"
        roster = {team: ["armor"], other: ["scout", "support"] if changed else ["scout"]}
        state = arena.reset("private-alternate" if changed else "private-original",
                            {"horizon": 2, "rosters": roster})
        while not state["ended"]:
            bundles = {}
            for side in arena.TEAMS:
                observation = arena.observe(state, side)
                orders = []
                if changed and side == other:
                    scout = observation["own_units"][0]
                    orders = [{"unit_id": scout["id"], "action": "MOVE",
                               "x": scout["x"], "y": scout["y"] + .01}]
                bundles[side] = {key: observation[key] for key in
                                 ("version", "team", "turn", "observation_version")}
                bundles[side]["orders"] = orders
            state = arena.step(state, bundles)
        return arena.export_replay(state)

    def write(self, value):
        self.input.write_text(json.dumps(value, allow_nan=False), encoding="utf-8")

    def test_hidden_orders_seed_and_enemy_draft_do_not_change_either_player_bundle(self):
        for team in arena.TEAMS:
            bundles = []
            for changed in (False, True):
                self.write(self.fixture(team, changed))
                bundles.append(exporter.export(self.input, self.root / f"{team}-{changed}", team))
            self.assertEqual(bundles[0], bundles[1])
            self.assertIsNone(bundles[0]["provenance"]["input_sha256"])
            for frame in bundles[0]["frames"]:
                self.assertEqual([unit["team"] for unit in frame["units"]], [team])
                self.assertEqual(frame["events"], [])
                self.assertIsInstance(frame["material"], int)

    def test_policy_agnostic_legal_record_is_accepted_without_profile_attestation(self):
        record = self.fixture(changed=True)
        self.write(record)
        bundle = exporter.export(self.input, self.root / "valid", "referee")
        self.assertEqual(len(bundle["frames"]), 3)
        contract = json.loads((self.root / "valid" / "contract.json").read_text())
        self.assertFalse(contract["policy_metadata_authenticated"])
        self.assertEqual(contract["source_format"], "ARENA5")
        self.assertNotIn("profile", json.dumps(bundle))
        self.assertNotIn("policy", json.dumps(bundle))
        self.assertEqual(bundle["frames"][-1]["winner"], arena.replay(record)["winner"])

    def test_order_prefix_tamper_partial_and_trailing_turn_fail_before_artifacts(self):
        record = self.fixture()
        variants = []
        altered = copy.deepcopy(record)
        altered["turns"][0]["orders"]["A"]["orders"] = [{"unit_id": "A0", "action": "WAIT"}]
        variants.append(altered)  # Same visible effects; accepted-order hash must still bind.
        partial = copy.deepcopy(record)
        partial["turns"] = partial["turns"][:1]
        variants.append(partial)
        trailing = copy.deepcopy(record)
        trailing["turns"].append(copy.deepcopy(trailing["turns"][-1]))
        variants.append(trailing)
        extra = copy.deepcopy(record)
        extra["profile"] = "unsupported-controller-claim"
        variants.append(extra)
        for index, variant in enumerate(variants):
            self.write(variant)
            target = self.root / f"invalid-{index}"
            with self.subTest(index=index), self.assertRaises(ValueError):
                exporter.export(self.input, target)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
