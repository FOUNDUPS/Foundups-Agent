"""Bounded, local policy-search experiment. Never executes model-supplied code.

The referee, evaluator, objective and test splits are frozen before proposals.
Local selection is research evidence, not WRE production promotion.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import time
from typing import Any

from . import arena

VERSION = "layer-command-policy-lab-1"
PARAMETERS = ("objective_weight", "aggression", "repair_threshold", "scout_bias")
STYLES = ("objective", "aggressive", "support", "recon")
INITIAL = {"style": "objective", "parameters": {
    "objective_weight": 0.65, "aggression": 0.45,
    "repair_threshold": 0.4, "scout_bias": 0.4,
}}
TRAIN_SEEDS = (101, 202)
# Fresh validation batch per generation. Never send its seeds to a proposer.
VALIDATION_SEEDS = ((3001, 3002), (4001, 4002))
# Evaluated once, after proposal/selection has completely stopped.
FINAL_SEEDS = (5001, 5002, 5003, 5004)
MIN_GAIN = 0.025


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _reject_constant(value):
    raise ValueError("nonfinite JSON constant")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def parse_json(text: str) -> Any:
    if type(text) is not str or len(text) > 12000:
        raise ValueError("bounded JSON text required")
    try:
        return json.loads(text, parse_constant=_reject_constant,
                          object_pairs_hook=_unique_object)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds decoder limit") from exc


def validate_policy(value: Any) -> dict:
    if type(value) is not dict or set(value) != {"style", "parameters"}:
        raise ValueError("policy requires exactly style and parameters")
    if type(value["style"]) is not str or value["style"] not in STYLES:
        raise ValueError("unknown policy style")
    parameters = value["parameters"]
    if type(parameters) is not dict or set(parameters) != set(PARAMETERS):
        raise ValueError("all four policy parameters are required")
    if any(type(x) not in (int, float) or not 0 <= x <= 1 or not math.isfinite(x)
           for x in parameters.values()):
        raise ValueError("policy parameters must be finite numbers in [0,1]")
    return copy.deepcopy(value)


def validate_proposal(text: str) -> dict:
    value = parse_json(text)
    if type(value) is not dict or set(value) != {"policy", "reflection"}:
        raise ValueError("proposal requires exactly policy and reflection")
    if type(value["reflection"]) is not str or not 1 <= len(value["reflection"]) <= 1800:
        raise ValueError("bounded reflection required")
    return {"policy": validate_policy(value["policy"]), "reflection": value["reflection"]}


def frozen_contract(config: dict) -> dict:
    here = Path(__file__)
    paths = {"arena": Path(arena.__file__), "evaluator": here,
             "runtime_adapter": here.with_name("runtime_adapter.py"),
             "advisory_owner": here.parents[4] / "scripts" / "advisory_model_once.py"}
    return {"version": VERSION, "config": copy.deepcopy(config),
            "config_hash": arena.config_hash(config),
            "source_hashes": {k: hashlib.sha256(p.read_bytes()).hexdigest()
                              for k, p in paths.items()},
            "fitness": "win=1; draw=0.5; loss=0; equal weight per seed/opponent/side",
            "min_training_gain": MIN_GAIN, "min_validation_gain": MIN_GAIN,
            "final_requirement": "gain >= 0; one final evaluation; never retry",
            "train_seeds": list(TRAIN_SEEDS),
            "validation_seeds": [list(s) for s in VALIDATION_SEEDS],
            "final_seeds": list(FINAL_SEEDS)}


def assert_frozen(contract: dict) -> None:
    if frozen_contract(contract["config"]) != contract:
        raise RuntimeError("frozen referee/evaluator/config contract changed")


def _terminal(state):
    return state["ended"]


def play(seed: int, policies: dict, config: dict, *, deadline: float | None = None) -> dict:
    policies = {team: validate_policy(policies[team]) for team in ("A", "B")}
    state = arena.reset(seed, config)
    hashes = [arena.audit_hash(state)]
    orders = []
    while not _terminal(state):
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("experiment wall cap")
        bundles = {team: arena.baseline_policy(arena.observe(state, team),
                   style=policies[team]["style"], parameters=policies[team]["parameters"])
                   for team in ("A", "B")}
        state = arena.step(state, bundles)
        orders.append(copy.deepcopy(bundles))
        hashes.append(arena.audit_hash(state))
        if len(orders) > 60:
            raise RuntimeError("referee exceeded frozen horizon")
    return {"seed": seed, "config": copy.deepcopy(config), "policies": policies,
            "orders": orders, "state_hashes": hashes, "final_state": state}


def verify_replay(record: dict) -> bool:
    state = arena.reset(record["seed"], record["config"])
    hashes = [arena.audit_hash(state)]
    for bundles in record["orders"]:
        state = arena.step(state, bundles)
        hashes.append(arena.audit_hash(state))
    return (_terminal(state) and hashes == record["state_hashes"]
            and state == record["final_state"])


def evaluate(policy: dict, seeds: tuple, config: dict, *, output: Path | None = None,
             label: str = "evaluation", deadline: float | None = None) -> dict:
    policy = validate_policy(policy)
    rows = []
    for opponent_style in STYLES:
        reference = {"style": opponent_style, "parameters": copy.deepcopy(INITIAL["parameters"])}
        # Reference presets must be real distinct opponents, not labels on one policy.
        reference["parameters"].update({
            "objective": {"objective_weight": 1.0, "aggression": 0.25},
            "aggressive": {"objective_weight": 0.3, "aggression": 1.0},
            "support": {"objective_weight": 0.7, "repair_threshold": 0.85},
            "recon": {"objective_weight": 0.7, "scout_bias": 1.0},
        }[opponent_style])
        for seed in seeds:
            for side in ("A", "B"):
                other = "B" if side == "A" else "A"
                replay = play(seed, {side: policy, other: reference}, config, deadline=deadline)
                state = replay["final_state"]
                winner = state["winner"]
                result = 0.5 if winner in (None, "draw") else float(winner == side)
                if not verify_replay(replay):
                    raise RuntimeError("replay mismatch")
                row = {"seed": seed, "opponent": opponent_style, "side": side,
                       "fitness": result, "winner": winner, "turns": state["turn"],
                       "final_hash": replay["state_hashes"][-1]}
                row["surviving_cost"] = {team: sum(
                    state["config"]["unit_stats"][u["kind"]]["cost"]
                    for u in state["units"] if u["team"] == team and u["hp"] > 0)
                    for team in ("A", "B")}
                if output is not None:
                    name = f"{label}-{opponent_style}-{seed}-{side}.json"
                    (output / name).write_text(json.dumps(replay, sort_keys=True,
                        allow_nan=False), encoding="utf-8")
                    row["replay"] = name
                rows.append(row)
    return {"policy_digest": digest(policy), "matches": len(rows),
            "fitness": sum(row["fitness"] for row in rows) / len(rows),
            "draw_rate": sum(row["winner"] in (None, "draw") for row in rows) / len(rows),
            "average_turns": sum(row["turns"] for row in rows) / len(rows),
            "rows": rows}


def paired_gain(control: dict, treatment: dict) -> float:
    def index(report):
        rows = report["rows"]
        result = {(r["seed"], r["opponent"], r["side"]): r["fitness"] for r in rows}
        if not rows or len(result) != len(rows):
            raise ValueError("empty or duplicate evaluation schedule")
        return result
    a, b = index(control), index(treatment)
    if a.keys() != b.keys():
        raise ValueError("paired evaluation schedules differ")
    return sum(b[k] - a[k] for k in a) / len(a)


def development_history(history: list) -> list:
    """Bound reflection context independently of JSON escaping and earlier responses."""
    return [{**{k: row.get(k) for k in ("generation", "training_gain", "validation_gain",
                                      "accepted", "reason")},
             "reflection_excerpt": row.get("proposal", {}).get("reflection", "")[:240]}
            for row in history[:2]]


def proposal_prompt(incumbent: dict, summary: dict, history: list) -> str:
    # No hidden state, test inputs, final results, local files or runtime secrets.
    return ("Design one policy for a fictional strategy-game laboratory. "
        "You are a proposer; the fixed referee and evaluator decide acceptance. "
        "No real military facts or tactics. No tools, code, files, commands or rule changes. "
        "Return strict JSON only with exactly policy and reflection. "
        "policy has style (objective/aggressive/support/recon) and parameters with exactly "
        "objective_weight, aggression, repair_threshold, scout_bias, all numbers 0..1. "
        "reflection is a short testable reason. Objective controls geometric capture; "
        "aggression controls visible-target engagement; repair_threshold controls support "
        "repair; scout_bias controls scout movement. Higher win rate against a frozen league "
        "is the goal. Equal resources; armor is expensive; sensing is partial; turns simultaneous. "
        "Current policy: " + json.dumps(incumbent) + ". Public training aggregate: " +
        json.dumps({k: summary[k] for k in ("matches", "fitness", "draw_rate", "average_turns")}) +
        ". Earlier development outcomes: " + json.dumps(development_history(history)))


def _record_wre(output: Path, payload: dict) -> dict:
    from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
    path = output / "pattern_memory.db"
    memory = PatternMemory(db_path=path)
    try:
        memory.record_learning_event(event_id="lc_" + digest(payload)[:24],
            skill_name="layer_command_policy_research", event_type="research_observation",
            description=json.dumps(payload, sort_keys=True, allow_nan=False))
        count = len(memory.get_evolution_history("layer_command_policy_research"))
    finally:
        memory.close()
    return {"owner": "WRE PatternMemory.record_learning_event", "path": path.name,
            "research_events": count, "production_promotion": False,
            "skill_outcome_write": False, "shared_memory_write": False}


def _checkpoint(output: Path, history: list, evidence: list) -> None:
    """Persist paid-call evidence before any subsequent parsing/evaluation can fail."""
    payload = {"history": history, "provider_evidence": evidence,
               "local_research_selection": False, "production_promotion": False}
    pending = output / "progress.pending"
    pending.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False),
                       encoding="utf-8")
    pending.replace(output / "progress.json")


def _run(output: Path, *, runtime=None, generations: int = 2, wall_seconds: int = 300) -> dict:
    if type(generations) is not int or not 1 <= generations <= 2:
        raise ValueError("generations must be 1 or 2")
    if type(wall_seconds) is not int or not 1 <= wall_seconds <= 600:
        raise ValueError("wall_seconds must be 1..600")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    replays = output / "replays"
    replays.mkdir()
    deadline = time.monotonic() + wall_seconds
    config = arena.validate_config()
    contract = frozen_contract(config)
    (output / "contract.json").write_text(json.dumps(contract, indent=2), encoding="utf-8")
    incumbent = copy.deepcopy(INITIAL)
    history = []
    evidence = []
    _checkpoint(output, history, evidence)
    initial_train = evaluate(INITIAL, TRAIN_SEEDS, config, output=replays,
                             label="initial-train", deadline=deadline)
    train = initial_train
    stopped = "generation_cap"
    for generation in range(generations):
        assert_frozen(contract)
        if time.monotonic() >= deadline:
            stopped = "wall_cap"
            break
        if runtime is None:
            # Transparent deterministic controls test the harness, never masquerade as model work.
            proposal = {"policy": {"style": "aggressive" if generation == 0 else "objective",
                        "parameters": {"objective_weight": 0.4 if generation == 0 else 1.0,
                         "aggression": 0.9 if generation == 0 else 0.15,
                         "repair_threshold": 0.6, "scout_bias": 0.6}},
                        "reflection": "Scripted harness control, not an AI-generated proposal."}
        else:
            if deadline - time.monotonic() < 90:
                stopped = "wall_cap_before_provider"
                break
            response = runtime.ask(proposal_prompt(incumbent, train, history), role="proposer")
            evidence.append(response.get("evidence", {}))
            _checkpoint(output, history, evidence)
            if not response.get("ok"):
                stopped = "provider_blocked"
                history.append({"generation": generation, "accepted": False,
                                "reason": response.get("reason", "provider_unavailable")})
                _checkpoint(output, history, evidence)
                break
            try:
                proposal = validate_proposal(response.get("content"))
            except (ValueError, TypeError):
                history.append({"generation": generation, "accepted": False,
                                "reason": "invalid_proposal"})
                _checkpoint(output, history, evidence)
                continue
        proposal = validate_proposal(json.dumps(proposal))
        candidate = proposal["policy"]
        candidate_train = evaluate(candidate, TRAIN_SEEDS, config, output=replays,
                                   label=f"g{generation}-train", deadline=deadline)
        train_gain = paired_gain(train, candidate_train)
        valid_gain = None
        accepted = False
        if train_gain >= MIN_GAIN:
            seeds = VALIDATION_SEEDS[generation]
            valid_control = evaluate(incumbent, seeds, config, output=replays,
                                     label=f"g{generation}-valid-control", deadline=deadline)
            valid_candidate = evaluate(candidate, seeds, config, output=replays,
                                       label=f"g{generation}-valid-candidate", deadline=deadline)
            valid_gain = paired_gain(valid_control, valid_candidate)
            accepted = valid_gain >= MIN_GAIN
        row = {"generation": generation, "proposal": proposal,
               "parent_digest": digest(incumbent), "candidate_digest": digest(candidate),
               "training_gain": train_gain, "validation_gain": valid_gain,
               "accepted": accepted, "reason": "local_development_gain" if accepted else "insufficient_gain"}
        history.append(row)
        _checkpoint(output, history, evidence)
        if accepted:
            incumbent, train = copy.deepcopy(candidate), candidate_train
        assert_frozen(contract)
    # A separate context can challenge development claims; it cannot authorize promotion.
    review = None
    review_ok = runtime is None
    if runtime is not None and stopped != "provider_blocked" and deadline - time.monotonic() >= 90:
        response = runtime.ask("Review a fictional game-policy experiment as an advisory critic. "
            "No tools/code/actions. The fixed deterministic tests remain authoritative. "
            "Return strict JSON with exactly accept (Boolean), reason (short string). "
            "Reject unsupported claims of general learning or balance. Development evidence: " +
            json.dumps({"initial": INITIAL, "candidate": incumbent,
                        "history": development_history(history)}),
            role="reviewer")
        evidence.append(response.get("evidence", {}))
        _checkpoint(output, history, evidence)
        try:
            review = parse_json(response.get("content")) if response.get("ok") else None
            review_ok = (type(review) is dict and set(review) == {"accept", "reason"}
                         and type(review["accept"]) is bool and type(review["reason"]) is str
                         and 1 <= len(review["reason"]) <= 1800 and review["accept"])
        except (ValueError, TypeError):
            review_ok = False
        if not response.get("ok"):
            stopped = "reviewer_blocked"
    # Final test is never fed into proposals or used for another retry.
    assert_frozen(contract)
    final_control = evaluate(INITIAL, FINAL_SEEDS, config, output=replays,
                             label="final-control", deadline=deadline)
    final_candidate = evaluate(incumbent, FINAL_SEEDS, config, output=replays,
                               label="final-candidate", deadline=deadline)
    final_gain = paired_gain(final_control, final_candidate)
    selected = any(h.get("accepted") for h in history) and final_gain >= 0 and review_ok
    report = {"version": VERSION, "contract_digest": digest(contract), "mode":
              "guarded_model_proposals" if runtime else "scripted_harness_control",
              "initial_policy": INITIAL, "local_candidate": incumbent,
              "retained_policy": incumbent if selected else INITIAL,
              "local_research_selection": selected, "final_paired_gain": final_gain,
              "positive_held_out_gain": final_gain > 0, "history": history,
              "final_control": final_control, "final_candidate": final_candidate,
              "stop_reason": stopped, "provider_evidence": evidence,
              "advisory_review": review,
              "advisory_review_satisfied": review_ok if runtime is not None else None,
              "balance_audit": {"draw_rate": final_candidate["draw_rate"],
                                "average_turns": final_candidate["average_turns"],
                                "scope": "fixed toy roster and four scripted reference policies; uncalibrated"},
              "boundaries": {"trained_weights": False, "model_code_execution": False,
                  "automatic_rules_changes": False, "production_promotion": False,
                  "native_openclaw_or_hermes_execution": False,
                  "autonomous_software_improvement_proved": False}}
    report["wre_memory"] = _record_wre(output, {
        "version": VERSION, "mode": report["mode"], "contract_digest": digest(contract),
        "policy_digest": digest(report["retained_policy"]), "final_gain": final_gain,
        "local_research_selection": selected, "production_promotion": False})
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True,
                                                  allow_nan=False), encoding="utf-8")
    return report


def run(output: Path, *, runtime=None, generations: int = 2, wall_seconds: int = 300) -> dict:
    try:
        return _run(output, runtime=runtime, generations=generations, wall_seconds=wall_seconds)
    except TimeoutError:
        # Completed replay files are retained; an incomplete experiment cannot select a policy.
        report = {"version": VERSION, "mode": "guarded_model_proposals" if runtime else
                  "scripted_harness_control", "stop_reason": "wall_cap",
                  "local_research_selection": False, "final_paired_gain": None,
                  "production_promotion": False, "incomplete": True}
        progress = Path(output) / "progress.json"
        if progress.exists():
            report.update(json.loads(progress.read_text(encoding="utf-8")))
        (Path(output) / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new isolated run directory")
    parser.add_argument("--provider", choices=("scripted", "openrouter"), default="scripted")
    parser.add_argument("--model", help="explicit model route for existing guarded owner")
    parser.add_argument("--generations", type=int, default=2)
    args = parser.parse_args()
    runtime = None
    if args.provider == "openrouter":
        if not args.model:
            parser.error("--model required for paid provider")
        from .runtime_adapter import AdvisoryRuntime
        runtime = AdvisoryRuntime(model=args.model)
    report = run(args.output, runtime=runtime, generations=args.generations)
    print(json.dumps({"mode": report["mode"], "stop_reason": report["stop_reason"],
                      "selected": report["local_research_selection"],
                      "held_out_gain": report["final_paired_gain"],
                      "report": str(args.output / "report.json")}))
    return 2 if report["stop_reason"] in {"provider_blocked", "reviewer_blocked", "wall_cap",
                                          "wall_cap_before_provider"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
