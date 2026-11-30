"""Independent projection/event checks using only local referee fixtures."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from modules.foundups.layer_command.src import replay_export as exporter


class ReplayExportHoldouts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lc-independent-replay-export-")
        self.root = Path(self.temp.name)
        self.source = self.root / "source.json"

    def tearDown(self):
        self.temp.cleanup()

    def save(self, replay):
        self.source.write_text(json.dumps(replay, allow_nan=False), encoding="utf-8")

    def test_B_portable_bundle_is_independent_of_hidden_A_draft_and_seed(self):
        policies = {team: copy.deepcopy(exporter.lab.INITIAL) for team in exporter.arena.TEAMS}
        first = exporter.lab.play("hidden-source-one", policies,
                                  exporter.arena.validate_config({"horizon": 1}))
        self.save(first)
        first_input = self.source.read_bytes()
        one = exporter.export(self.source, self.root / "one", "B")
        second = exporter.lab.play("hidden-source-two", policies, exporter.arena.validate_config({
            "horizon": 1, "rosters": {"A": ["scout"], "B": ["armor", "rover", "scout", "support"]}}))
        self.save(second)
        self.assertNotEqual(first_input, self.source.read_bytes())
        two = exporter.export(self.source, self.root / "two", "B")
        self.assertEqual(one, two)
        self.assertIsNone(two["provenance"]["input_sha256"])
        for frame in two["frames"]:
            self.assertTrue(all(unit["team"] == "B" for unit in frame["units"]))
            self.assertIs(type(frame["material"]), int)
        receipt_one = json.loads((self.root / "one" / "receipt.json").read_text())
        receipt_two = json.loads((self.root / "two" / "receipt.json").read_text())
        self.assertNotEqual(receipt_one["input_sha256"], receipt_two["input_sha256"])

    def test_own_event_actor_may_die_without_revealing_hidden_target_position(self):
        stats = {kind: dict(hp=1, vision=1., reach=1., accuracy=1., evasion=0., damage=25)
                 for kind in ("armor", "rover")}
        config = exporter.arena.validate_config({"horizon": 1, "unit_stats": stats})
        replay = exporter.lab.play(91001, {team: exporter.lab.INITIAL for team in exporter.arena.TEAMS}, config)
        self.save(replay)
        missing_actor_seen = False
        for team in exporter.arena.TEAMS:
            bundle = exporter.export(self.source, self.root / team, team)
            terminal = bundle["frames"][-1]
            self.assertTrue(terminal["ended"])
            shown = {unit["id"] for unit in terminal["units"]}
            self.assertTrue(all(unit["hp"] > 0 for unit in terminal["units"]))
            for event in terminal["events"]:
                self.assertIs(type(event), str)
                actor = event.split()[0]
                self.assertTrue(actor.startswith(team))
                self.assertNotIn("target", event)
                self.assertNotIn("x=", event)
                self.assertNotIn("y=", event)
                missing_actor_seen |= actor not in shown
        self.assertTrue(missing_actor_seen)

    def test_forged_final_event_cannot_bypass_replay_verification_or_create_output(self):
        replay = exporter.lab.play(91002, {team: exporter.lab.INITIAL for team in exporter.arena.TEAMS},
                                   exporter.arena.validate_config({"horizon": 1}))
        replay["final_state"]["last_events"]["A"].append(dict(
            unit_id="B99", action="ENGAGE", available=True, damage=3))
        self.save(replay)
        before = self.source.read_bytes()
        output = self.root / "must-not-exist"
        with self.assertRaises(ValueError):
            exporter.export(self.source, output, "A")
        self.assertFalse(output.exists())
        self.assertEqual(self.source.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
