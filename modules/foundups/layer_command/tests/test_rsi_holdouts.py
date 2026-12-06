"""Independent RSI/arena acceptance cases; no provider or shared-store access.

Real arena, replay and SQLite checks are separate from explicitly substituted
evaluation/clock fixtures used only to check experiment control flow.
"""
from __future__ import annotations

import copy
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import arena
from modules.foundups.layer_command.src import experiment as lab


def bundle(state, team, orders=()):
    observation = arena.observe(state, team)
    return {"version": arena.VERSION, "team": team, "turn": state["turn"],
            "observation_version": observation["observation_version"],
            "orders": list(orders)}


def commit(state, a=(), b=()):
    return {"A": bundle(state, "A", a), "B": bundle(state, "B", b)}


class ArenaIndependentHoldouts(unittest.TestCase):
    def test_hidden_draft_positions_resources_seed_do_not_change_own_projection(self):
        a = arena.reset("independent-private", {"rosters": {"A": ["armor"], "B": ["armor"]}})
        b = arena.reset("different-private", {"rosters": {"A": ["armor"], "B": ["rover", "support"]}})
        b["materials"]["B"] = 0
        for unit in b["units"]:
            if unit["team"] == "B":
                unit["x"], unit["y"] = .99, .99
        self.assertNotEqual(a["config_hash"], b["config_hash"])
        self.assertEqual(arena.observe(a, "A"), arena.observe(b, "A"))
        self.assertEqual(arena.baseline_policy(arena.observe(a, "A")),
                         arena.baseline_policy(arena.observe(b, "A")))

    def test_hidden_and_nonexistent_target_have_same_diagnostic_and_no_mutation(self):
        state = arena.reset("independent-target")
        snapshot = copy.deepcopy(state)
        errors = []
        for target in ("B0", "not-an-entity"):
            with self.assertRaises(ValueError) as error:
                arena.step(state, commit(state, [{"unit_id": "A0", "action": "ENGAGE", "target_id": target}]))
            errors.append(str(error.exception))
            self.assertEqual(state, snapshot)
        self.assertEqual(errors[0], errors[1])

    def test_bad_second_team_cannot_apply_first_teams_valid_move(self):
        state = arena.reset("independent-atomic")
        snapshot = copy.deepcopy(state)
        unit = arena.observe(state, "A")["own_units"][0]
        orders = commit(state, [{"unit_id": unit["id"], "action": "MOVE",
                                 "x": unit["x"] + .001, "y": unit["y"]}])
        orders["B"]["turn"] = True
        with self.assertRaises(ValueError):
            arena.step(state, orders)
        self.assertEqual(state, snapshot)

    def test_four_individually_legal_observations_exceed_three_command_points(self):
        state = arena.reset("independent-bandwidth")
        snapshot = copy.deepcopy(state)
        orders = [{"unit_id": unit["id"], "action": "OBSERVE"}
                  for unit in arena.observe(state, "A")["own_units"]]
        with self.assertRaises(ValueError):
            arena.step(state, commit(state, orders))
        self.assertEqual(state, snapshot)

    def test_simultaneous_reciprocal_hits_can_destroy_both_attackers(self):
        config = {"rosters": {"A": ["armor"], "B": ["armor"]},
                  "unit_stats": {"armor": {"hp": 4, "damage": 4, "accuracy": 1,
                                             "evasion": 0, "reach": .2, "vision": 1}}}
        witnessed = False
        for seed in range(20):
            state = arena.reset(seed, config)
            for unit in state["units"]:
                unit["x"], unit["y"] = (.45 if unit["team"] == "A" else .55), .5
            result = arena.step(state, commit(state,
                [{"unit_id": "A0", "action": "ENGAGE", "target_id": "B0"}],
                [{"unit_id": "B0", "action": "ENGAGE", "target_id": "A0"}]))
            if all(result["last_events"][team][0]["damage"] == 4 for team in ("A", "B")):
                self.assertEqual([unit["hp"] for unit in result["units"]], [0, 0])
                witnessed = True
        self.assertTrue(witnessed, "the fixed synthetic seed set must exercise reciprocal hits")

    def test_dead_support_cannot_repair_or_spend_material(self):
        config = {"rosters": {"A": ["armor", "support"], "B": ["armor"]},
                  "unit_stats": {"armor": {"damage": 4, "accuracy": 1, "evasion": 0,
                                             "reach": .2, "vision": 1},
                                 "support": {"hp": 4, "evasion": 0, "repair_reach": .2}}}
        witnessed = False
        for seed in range(20):
            state = arena.reset(seed, config)
            for unit in state["units"]:
                unit["x"], unit["y"] = (.55 if unit["team"] == "B" else .45), .5
                if unit["id"] == "A0":
                    unit["hp"] = 1
            result = arena.step(state, commit(state,
                [{"unit_id": "A1", "action": "REPAIR", "target_id": "A0"}],
                [{"unit_id": "B0", "action": "ENGAGE", "target_id": "A1"}]))
            by_id = {unit["id"]: unit for unit in result["units"]}
            if by_id["A1"]["hp"] == 0:
                self.assertEqual(by_id["A0"]["hp"], 1)
                self.assertEqual(result["materials"]["A"], state["materials"]["A"])
                witnessed = True
        self.assertTrue(witnessed)

    def test_replay_rejects_changed_seed_and_equivalent_order_prefix(self):
        state = arena.reset("independent-replay", {"horizon": 1})
        state = arena.step(state, commit(state, [{"unit_id": "A0", "action": "WAIT"}]))
        record = arena.export_replay(state)
        self.assertEqual(arena.replay(json.loads(json.dumps(record))), state)
        changed_seed = copy.deepcopy(record)
        changed_seed["seed"] = "different"
        with self.assertRaises(ValueError):
            arena.replay(changed_seed)
        changed_orders = copy.deepcopy(record)
        changed_orders["turns"][0]["orders"]["A"]["orders"] = []
        with self.assertRaises(ValueError):
            arena.replay(changed_orders)


class ExperimentIndependentHoldouts(unittest.TestCase):
    def test_large_finite_integer_is_a_rejected_proposal_not_an_overflow(self):
        proposal = {"policy": copy.deepcopy(lab.INITIAL), "reflection": "Invalid integer fixture."}
        proposal["policy"]["parameters"]["aggression"] = 10 ** 1000
        with self.assertRaises(ValueError):
            lab.validate_proposal(json.dumps(proposal))

    def test_bounded_deep_json_is_rejected_without_escaping_as_recursion_error(self):
        # This stays below both the proposal text cap and the bridge response cap.
        text = "[" * 3900 + "0" + "]" * 3900
        self.assertLess(len(text), 8192)
        with self.assertRaises(ValueError):
            lab.validate_proposal(text)

    def test_actual_draws_have_half_fitness_on_complete_seed_opponent_side_schedule(self):
        report = lab.evaluate(lab.INITIAL, (811, 977), arena.validate_config({"horizon": 1}))
        expected = {(seed, opponent, side) for seed in (811, 977)
                    for opponent in lab.STYLES for side in ("A", "B")}
        self.assertEqual({(row["seed"], row["opponent"], row["side"]) for row in report["rows"]}, expected)
        self.assertEqual(len(report["rows"]), len(expected))
        self.assertTrue(all(row["fitness"] == .5 and row["winner"] == "draw" for row in report["rows"]))
        self.assertEqual((report["fitness"], report["draw_rate"]), (.5, 1.))
        self.assertEqual(lab.paired_gain(report, report), 0)

    def test_objective_mutation_breaks_frozen_contract(self):
        contract = lab.frozen_contract(arena.validate_config())
        contract["config"]["objective"]["radius"] = .2
        with self.assertRaises(RuntimeError):
            lab.assert_frozen(contract)

    def test_research_event_survives_actual_sqlite_reopen_without_skill_outcomes(self):
        payload = {"version": lab.VERSION, "local_research_selection": False,
                   "final_gain": 0., "production_promotion": False}
        with tempfile.TemporaryDirectory(prefix="lc-independent-memory-") as directory:
            output = Path(directory)
            receipt = lab._record_wre(output, payload)
            self.assertFalse(receipt["production_promotion"])
            self.assertFalse(receipt["shared_memory_write"])
            from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
            reopened = PatternMemory(db_path=output / "pattern_memory.db")
            try:
                history = reopened.get_evolution_history("layer_command_policy_research")
                self.assertEqual(len(history), 1)
                self.assertEqual(json.loads(history[0]["description"]), payload)
            finally:
                reopened.close()
            with closing(sqlite3.connect(output / "pattern_memory.db")) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM skill_outcomes").fetchone()[0], 0)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM skill_variations WHERE promoted = 1").fetchone()[0], 0)

    def test_expired_real_match_budget_does_not_play_a_turn(self):
        with self.assertRaises(TimeoutError):
            lab.play(19, {"A": lab.INITIAL, "B": lab.INITIAL},
                     arena.validate_config(), deadline=time.monotonic() - 1)

    def test_skipped_advisory_review_is_not_reported_as_satisfied(self):
        # Substituted fitness only checks orchestration; it is not gameplay evidence.
        events = []
        candidate = copy.deepcopy(lab.INITIAL)
        candidate["parameters"]["objective_weight"] = 1.

        def evaluation_fixture(policy, seeds, config, **_):
            events.append(("evaluate", tuple(seeds)))
            score = float(policy != lab.INITIAL)
            rows = [{"seed": seed, "opponent": opponent, "side": side, "fitness": score}
                    for seed in seeds for opponent in lab.STYLES for side in ("A", "B")]
            return {"rows": rows, "matches": len(rows), "fitness": score,
                    "draw_rate": 0., "average_turns": 1.}

        class RuntimeFixture:
            count = 0

            def ask(self, prompt, *, role):
                events.append(("ask", role))
                if role != "proposer":
                    raise AssertionError("the blocked provider must not receive a review request")
                self.count += 1
                if self.count == 2:
                    return {"ok": False, "reason": "explicit_fixture_block", "evidence": {"fixture": True}}
                return {"ok": True, "content": json.dumps({"policy": candidate,
                        "reflection": "Explicit control-flow fixture, not a model call."}),
                        "evidence": {"fixture": True}}

        with tempfile.TemporaryDirectory(prefix="lc-independent-flow-") as directory:
            with patch.object(lab, "evaluate", evaluation_fixture):
                report = lab.run(Path(directory) / "run", runtime=RuntimeFixture(), generations=2)
            self.assertIsNone(report["advisory_review"])
            self.assertIsNot(report["advisory_review_satisfied"], True)
            self.assertFalse(report["local_research_selection"])
            self.assertEqual(report["retained_policy"], lab.INITIAL)
            finals = [i for i, event in enumerate(events) if event == ("evaluate", tuple(lab.FINAL_SEEDS))]
            self.assertEqual(len(finals), 2, "one final suite, each control/treatment evaluated once")
            self.assertGreater(min(finals), max(i for i, event in enumerate(events) if event[0] == "ask"))
            self.assertFalse(report["boundaries"]["native_openclaw_or_hermes_execution"])
            self.assertFalse(report["boundaries"]["production_promotion"])


if __name__ == "__main__":
    unittest.main()
