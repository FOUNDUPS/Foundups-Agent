"""Meaningful acceptance checks for the fictional headless arena only."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location("layer_command_arena", Path(__file__).parents[1] / "src" / "arena.py")
arena = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(arena)


def bundle(state, team, orders=()):
    obs = arena.observe(state, team)
    return dict(version=arena.VERSION, team=team, turn=state["turn"],
                observation_version=obs["observation_version"], orders=list(orders))


def committed(state, a=(), b=()):
    return {"A": bundle(state, "A", a), "B": bundle(state, "B", b)}


def match(seed="acceptance", config=None):
    state = arena.reset(seed, config)
    while not state["ended"]:
        orders = {t: arena.baseline_policy(arena.observe(state, t)) for t in arena.TEAMS}
        state = arena.step(state, orders)
    return state


class ArenaAcceptance(unittest.TestCase):
    def test_full_match_reproduces_and_replays_serialized_record(self):
        state = match()
        self.assertEqual(state, match())
        self.assertLessEqual(state["turn"], 60)
        self.assertIn(state["winner"], ("A", "B", "draw"))
        record = json.loads(json.dumps(arena.export_replay(state)))
        replayed = arena.replay(record)
        self.assertEqual(state, replayed)
        self.assertEqual(arena.audit_hash(state), arena.audit_hash(replayed))

    def test_initial_draft_cost_and_spatial_budget(self):
        state = arena.reset(1)
        self.assertEqual(state["spent"], {"A": 19, "B": 19})
        self.assertGreater(arena.UNIT_STATS["armor"]["cost"], arena.UNIT_STATS["rover"]["cost"])
        self.assertEqual(len(state["units"]), 8)
        self.assertTrue(all(0 <= u["x"] <= 1 and 0 <= u["y"] <= 1 for u in state["units"]))

    def test_config_overrides_are_detached_and_hash_is_canonical(self):
        config = {"unit_stats": {"armor": {"hp": 15}}}
        normalized = arena.validate_config(config)
        config["unit_stats"]["armor"]["hp"] = 1
        self.assertEqual(normalized["unit_stats"]["armor"]["hp"], 15)
        self.assertEqual(arena.config_hash(normalized), arena.config_hash(dict(reversed(list(normalized.items())))))

    def test_invalid_configs(self):
        bad = [[], {"unknown": 1}, {"horizon": 61}, {"horizon": True}, {"command_points": 0},
               {"rosters": {"A": [], "B": ["armor"]}}, {"recruitment_budget": 2},
               {"rosters": {"A": ["fake"], "B": ["rover"]}}, {"objective": {"x": .5}},
               {"objective": {"x": float("nan"), "y": .5, "radius": .1}},
               {"unit_stats": {"unknown": {}}}, {"unit_stats": {"armor": {"hp": True}}},
               {"unit_stats": {"armor": {"accuracy": float("inf")}}},
               {"unit_stats": {"armor": {"vision": 10**1000}}},
               {"unit_stats": {"armor": {"captures": 1}}}, {"region": ""}]
        for config in bad:
            with self.subTest(config=str(config)[:100]), self.assertRaises(ValueError):
                arena.reset(1, config)
        with self.assertRaises(ValueError):
            arena.reset(True)

    def test_observation_and_step_do_not_mutate(self):
        state = arena.reset("pure")
        before = copy.deepcopy(state)
        obs = arena.observe(state, "A")
        obs["own_units"][0]["x"] = 99
        obs["unit_stats"]["armor"]["hp"] = 99
        arena.step(state, committed(state))
        self.assertEqual(state, before)

    def test_hidden_state_does_not_change_projection_or_version(self):
        state = arena.reset("private")
        hidden = copy.deepcopy(state)
        for unit in hidden["units"]:
            if unit["team"] == "B":
                unit.update(x=.99, y=.99, hp=1)
        hidden["seed"] = "private-other"
        hidden["materials"]["B"] = 0
        hidden["last_events"]["B"] = [{"secret": 1}]
        self.assertEqual(arena.observe(state, "A"), arena.observe(hidden, "A"))
        different_draft = arena.reset("private", {"rosters": {"A": list(arena.UNIT_STATS), "B": ["rover"]}})
        self.assertEqual(arena.observe(state, "A"), arena.observe(different_draft, "A"))
        self.assertNotIn("seed", arena.observe(state, "A"))
        with self.assertRaises(ValueError):
            arena.observe(state, "C")

    def test_invalid_orders_reject_whole_step_without_mutation(self):
        state = arena.reset(1)
        base = committed(state)
        variants = []
        for order in [dict(unit_id="A0", action="MOVE", x=float("nan"), y=.5),
                      dict(unit_id="A0", action="MOVE", x=.99, y=.99),
                      dict(unit_id="B0", action="WAIT"), dict(unit_id="A0", action="NO"),
                      dict(unit_id="A0", action="WAIT", extra=True),
                      dict(unit_id="A0", action="ENGAGE", target_id="B0"),
                      dict(unit_id="A2", action="ENGAGE", target_id="B0"),
                      dict(unit_id="A3", action="REPAIR", target_id="A3")]:
            variant = copy.deepcopy(base)
            variant["A"]["orders"] = [order]
            variants.append(variant)
        duplicate = copy.deepcopy(base)
        duplicate["A"]["orders"] = [dict(unit_id="A0", action="WAIT")] * 2
        variants.append(duplicate)
        over = copy.deepcopy(base)
        over["A"]["orders"] = [dict(unit_id=f"A{i}", action="OBSERVE") for i in range(4)]
        variants.append(over)
        stale = copy.deepcopy(base)
        stale["A"]["turn"] = True
        variants.append(stale)
        for orders in variants:
            with self.subTest(orders=orders["A"]["orders"]), self.assertRaises(ValueError):
                arena.step(state, orders)
            self.assertEqual(state, arena.reset(1))
        with self.assertRaises(ValueError):
            arena.step(state, {"A": base["A"]})

    def test_continuous_diagonal_move_and_order_dictionary_order(self):
        state = arena.reset(2)
        orders = committed(state, [dict(unit_id="A1", action="MOVE", x=.18, y=state["units"][1]["y"]+.02)])
        forward = arena.step(state, orders)
        backward = arena.step(state, dict(reversed(list(orders.items()))))
        self.assertEqual(forward, backward)
        moved = next(u for u in forward["units"] if u["id"] == "A1")
        self.assertEqual(moved["x"], .18)
        self.assertNotEqual(moved["y"], state["units"][1]["y"])

    def test_simultaneous_damage_both_destroyed_units_fire(self):
        config = {"rosters": {t: ["rover"] for t in arena.TEAMS},
                  "unit_stats": {"rover": {"vision": 1., "reach": 1., "damage": 25, "accuracy": 1., "evasion": 0.}}}
        # Find a seed with two hits, without depending on a lucky fixed seed.
        for seed in range(50):
            state = arena.reset(seed, config)
            orders = committed(state, [dict(unit_id="A0", action="ENGAGE", target_id="B0")],
                               [dict(unit_id="B0", action="ENGAGE", target_id="A0")])
            result = arena.step(state, orders)
            if all(u["hp"] == 0 for u in result["units"]):
                self.assertTrue(all(result["last_events"][t][0]["damage"] == 25 for t in arena.TEAMS))
                break
        else:
            self.fail("No simultaneous two-hit fixture found")

    def test_post_move_target_range_is_rechecked(self):
        state = arena.reset(3)
        a, b = state["units"][1], state["units"][5]
        a.update(x=.4, y=.5)
        b.update(x=.51, y=.5)
        orders = committed(state, [dict(unit_id="A1", action="ENGAGE", target_id="B1")],
                           [dict(unit_id="B1", action="MOVE", x=.59, y=.5)])
        result = arena.step(state, orders)
        self.assertEqual(result["units"][5]["hp"], b["hp"])
        self.assertEqual(result["last_events"]["A"][0]["available"], False)

    def test_observe_action_extends_one_turn_footprint(self):
        state = arena.reset(4)
        scout, enemy = state["units"][2], state["units"][4]
        scout.update(x=.2, y=.5)
        enemy.update(x=.6, y=.5)
        self.assertNotIn("B0", [u["id"] for u in arena.observe(state, "A")["enemies"]])
        result = arena.step(state, committed(state, [dict(unit_id="A2", action="OBSERVE")]))
        self.assertIn("B0", [u["id"] for u in arena.observe(result, "A")["enemies"]])
        after = arena.step(result, committed(result))
        self.assertNotIn("B0", [u["id"] for u in arena.observe(after, "A")["enemies"]])

    def test_repair_clamp_material_and_no_resurrection(self):
        state = arena.reset(5)
        support, target = state["units"][3], state["units"][1]
        support.update(x=.4, y=.5)
        target.update(x=.42, y=.5, hp=7)
        result = arena.step(state, committed(state, [dict(unit_id="A3", action="REPAIR", target_id="A1")]))
        self.assertEqual(result["units"][1]["hp"], 8)
        self.assertEqual(result["materials"]["A"], 5)
        target["hp"] = 0
        with self.assertRaises(ValueError):
            arena.step(state, committed(state, [dict(unit_id="A3", action="REPAIR", target_id="A1")]))

    def test_only_capture_roles_score_and_contest(self):
        state = arena.reset(6)
        state["units"][2].update(x=.5, y=.5)
        state["units"][3].update(x=.5, y=.5)
        result = arena.step(state, committed(state))
        self.assertEqual(result["scores"], {"A": 0, "B": 0})
        state["units"][0].update(x=.5, y=.5)
        result = arena.step(state, committed(state))
        self.assertEqual(result["scores"], {"A": 1, "B": 0})
        state["units"][4].update(x=.5, y=.5)
        self.assertEqual(arena.step(state, committed(state))["scores"], {"A": 0, "B": 0})

    def test_score_victory_and_horizon_draw(self):
        state = arena.reset(7, {"score_target": 1})
        state["units"][0].update(x=.5, y=.5)
        result = arena.step(state, committed(state))
        self.assertTrue(result["ended"])
        self.assertEqual(result["winner"], "A")
        with self.assertRaises(ValueError):
            arena.step(result, committed(result))
        state = arena.reset(8, {"horizon": 1})
        self.assertEqual(arena.step(state, committed(state))["winner"], "draw")

    def test_replay_detects_hash_and_equivalent_order_tampering(self):
        state = arena.reset(9)
        state = arena.step(state, committed(state, [dict(unit_id="A0", action="WAIT")]))
        record = arena.export_replay(state)
        changed = copy.deepcopy(record)
        changed["turns"][0]["audit_hash"] = "wrong"
        with self.assertRaises(ValueError):
            arena.replay(changed)
        changed = copy.deepcopy(record)
        changed["turns"][0]["orders"]["A"]["orders"] = []
        with self.assertRaises(ValueError):
            arena.replay(changed)

    def test_policy_parameters_and_styles_are_bounded(self):
        observation = arena.observe(arena.reset(10), "A")
        for style in arena.STYLES:
            result = arena.baseline_policy(observation, style)
            self.assertLessEqual(len(result["orders"]), 3)
        for parameters in [[], {"unknown": 0}, {"aggression": True}, {"scout_bias": float("nan")},
                           {"objective_weight": float("inf")}, {"repair_threshold": -1}, {"aggression": 10**1000}]:
            with self.subTest(parameters=str(parameters)[:80]), self.assertRaises(ValueError):
                arena.baseline_policy(observation, parameters=parameters)
        with self.assertRaises(ValueError):
            arena.baseline_policy(observation, "unknown")


if __name__ == "__main__":
    unittest.main()
