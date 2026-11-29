"""Independent offline budget/admission checks; no model or provider calls."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from modules.foundups.layer_command.src import commander_policy as commander
from modules.foundups.layer_command.src import replay_export


class CommanderHoldouts(unittest.TestCase):
    def policy(self, scout="baseline", roles=None):
        return dict(version=commander.VERSION, base_policy=copy.deepcopy(commander.lab.INITIAL),
                    role_order=list(roles or commander.ROLES), scout_action=scout)

    def test_eight_B_scout_wishes_admit_only_one_original_command(self):
        state = commander.arena.reset(92091, dict(horizon=1, command_points=1,
            recruitment_budget=24, rosters={"A": ["scout"], "B": ["scout"] * 8}))
        observation = commander.arena.observe(state, "B")
        before = copy.deepcopy(observation)
        orders = commander.orders(observation, self.policy("observe", ["scout", "support", "rover", "armor"]))
        self.assertEqual(observation, before)
        self.assertEqual(orders["observation_version"], observation["observation_version"])
        self.assertEqual(orders["orders"], [dict(unit_id="B0", action="OBSERVE")])
        self.assertEqual(set(orders), {"version", "team", "turn", "observation_version", "orders"})
        state = commander.arena.step(state, {"B": orders, "A": commander.arena.baseline_policy(
            commander.arena.observe(state, "A"))})
        record = commander.arena.export_replay(state)
        self.assertEqual(set(record), {"version", "seed", "config", "initial_hash", "turns"})
        self.assertEqual(commander.arena.replay(record), state)
        # This owner replay is intentionally not the six-key experiment replay.
        with tempfile.TemporaryDirectory(prefix="lc-commander-format-holdout-") as folder:
            source, output = Path(folder) / "source.json", Path(folder) / "view"
            source.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaises(ValueError):
                replay_export.export(source, output, "B")
            self.assertFalse(output.exists())

    def test_two_support_wishes_spend_only_one_real_material_point(self):
        config = dict(command_points=2, repair_material=1, horizon=6,
            rosters={team: ["armor", "support", "support", "scout"] for team in ("A", "B")},
            unit_stats={"armor": dict(hp=100, damage=1, accuracy=1., evasion=0., vision=1., reach=1.),
                        "support": dict(hp=100, repair_reach=1.), "scout": dict(hp=100)})
        state = commander.arena.reset(92092, config)
        for _ in range(3):
            state = commander.arena.step(state, {team: commander.arena.baseline_policy(
                commander.arena.observe(state, team)) for team in ("A", "B")})
            if any(u["team"] == "A" and u["kind"] == "armor" and u["hp"] < 100 for u in state["units"]):
                break
        observation = commander.arena.observe(state, "A")
        self.assertEqual(observation["material"], 1)
        self.assertTrue(any(u["kind"] == "armor" and u["hp"] < 100 for u in observation["own_units"]))
        policy = self.policy(roles=["support", "armor", "rover", "scout"])
        policy["base_policy"]["parameters"]["repair_threshold"] = 1.
        before = copy.deepcopy(observation)
        orders = commander.orders(observation, policy)
        self.assertEqual(observation, before)
        self.assertLessEqual(len(orders["orders"]), 2)
        self.assertEqual(sum(o["action"] == "REPAIR" for o in orders["orders"]), 1)
        state = commander.arena.step(state, {"A": orders, "B": commander.arena.baseline_policy(
            commander.arena.observe(state, "B"))})
        self.assertEqual(state["materials"]["A"], 0)

    def test_missing_scout_wish_override_uses_real_one_command_binding(self):
        config = dict(horizon=2, command_points=1, unit_stats={"scout": dict(speed=0.)})
        probe = commander.arena.reset(92093, config)
        scout = next(u for u in probe["units"] if u["team"] == "A" and u["kind"] == "scout")
        config["objective"] = dict(x=scout["x"], y=scout["y"], radius=.12)
        state = commander.arena.reset(92093, config)
        state = commander.arena.step(state, {team: commander.arena.baseline_policy(
            commander.arena.observe(state, team)) for team in ("A", "B")})
        observation = commander.arena.observe(state, "A")
        base = commander.arena.baseline_policy(observation)
        self.assertFalse(any(o["unit_id"] == scout["id"] for o in base["orders"]))
        roles = ["scout", "armor", "rover", "support"]
        observed = commander.orders(observation, self.policy("observe", roles))
        self.assertEqual(observed["orders"], [dict(unit_id=scout["id"], action="OBSERVE")])
        moved = commander.orders(observation, self.policy("move", roles))
        self.assertLessEqual(len(moved["orders"]), 1)
        self.assertFalse(any(o["unit_id"] == scout["id"] for o in moved["orders"]))
        for orders in (observed, moved):
            terminal = commander.arena.step(state, {"A": orders, "B": commander.arena.baseline_policy(
                commander.arena.observe(state, "B"))})
            self.assertTrue(terminal["ended"])


if __name__ == "__main__":
    unittest.main()
