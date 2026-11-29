"""Offline PUBLIC DEVELOPMENT comparison of scripted commander grammars.

The existing arena alone owns admission, resolution and replay. No model,
runtime, policy selection, promotion or historical campaign mutation occurs.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import time

from . import arena, experiment as lab, policy_diagnostics as diagnostics
from . import commander_policy

VERSION = "layer-command-commander-lab-1"
ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SEEDS = tuple(range(92001, 92009))
ROLE_ORDERS = (
    ("armor", "rover", "scout", "support"),
    ("rover", "armor", "scout", "support"),
    ("support", "armor", "rover", "scout"),
    ("scout", "armor", "rover", "support"),
)
REPLAY_FORMAT = "ARENA_POLICY_AGNOSTIC_5_KEYS"


def default_profiles():
    rows = [dict(id="legacy-initial", controller="legacy", policy=copy.deepcopy(lab.INITIAL))]
    for index, order in enumerate(ROLE_ORDERS):
        for mode in ("baseline", "observe", "move"):
            rows.append(dict(id=f"commander-{index}-{mode}", controller="commander", policy=dict(
                version=commander_policy.VERSION, base_policy=copy.deepcopy(lab.INITIAL),
                role_order=list(order), scout_action=mode)))
    return rows


def _sources():
    paths = (Path(arena.__file__), Path(lab.__file__), Path(diagnostics.__file__),
             Path(commander_policy.__file__), Path(__file__))
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def _write(path, value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("utf-8")
    pending = path.with_name(path.name + ".pending")
    pending.write_bytes(raw)
    pending.replace(path)
    return hashlib.sha256(raw).hexdigest()


def _validate(profiles, seeds, wall_seconds):
    rows = default_profiles() if profiles is None else profiles
    if type(rows) is not list or not 1 <= len(rows) <= 32:
        raise ValueError("require 1..32 named controller profiles")
    profiles = []
    for row in rows:
        if type(row) is not dict or set(row) != {"id", "controller", "policy"}:
            raise ValueError("profile requires id, controller and policy")
        name, controller = row["id"], row["controller"]
        if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", name):
            raise ValueError("invalid commander profile ID")
        if type(controller) is not str or controller not in {"legacy", "commander"}:
            raise ValueError("unsupported controller")
        policy = (lab.validate_policy(row["policy"]) if controller == "legacy"
                  else commander_policy.validate_policy(row["policy"]))
        profiles.append(dict(id=name, controller=controller, policy=policy))
    if len({r["id"] for r in profiles}) != len(profiles):
        raise ValueError("duplicate commander profile ID")
    seeds = list(DEFAULT_SEEDS) if seeds is None else seeds
    if (type(seeds) not in (list, tuple) or not 1 <= len(seeds) <= 16
            or any(type(seed) is not int or not 0 <= seed < 2**48 for seed in seeds)
            or len(set(seeds)) != len(seeds)):
        raise ValueError("require 1..16 distinct PUBLIC DEVELOPMENT seeds")
    sealed = set(lab.FINAL_SEEDS).union(*map(set, lab.VALIDATION_SEEDS))
    if sealed.intersection(seeds):
        raise ValueError("known held-out laboratory seeds are not public development inputs")
    if type(wall_seconds) is not int or not 1 <= wall_seconds <= 300:
        raise ValueError("require 1..300 wall seconds")
    return profiles, list(seeds)


def _orders(observation, profile):
    if profile["controller"] == "commander":
        return commander_policy.orders(observation, profile["policy"])
    policy = profile["policy"]
    return arena.baseline_policy(observation, style=policy["style"], parameters=policy["parameters"])


def _play(seed, profiles_by_team, config, deadline):
    state = arena.reset(seed, config)
    while not state["ended"]:
        if time.monotonic() >= deadline:
            raise TimeoutError("commander laboratory wall cap")
        bundles = {team: _orders(arena.observe(state, team), profiles_by_team[team]) for team in arena.TEAMS}
        state = arena.step(state, bundles)
    record = arena.export_replay(state)
    verified = arena.replay(record)
    if verified != state or not verified["ended"]:
        raise RuntimeError("commander arena replay mismatch")
    if time.monotonic() >= deadline:
        raise TimeoutError("commander laboratory wall cap")
    return record, verified


def run(output, profiles=None, development_seeds=None, wall_seconds=300):
    """New outside-repo output only; all supplied seeds are exposed development.

    Profiles are exact {id, controller:'legacy'|'commander', policy} rows.
    Comparisons use the first profile as baseline. No winner is selected.
    """
    profiles, seeds = _validate(profiles, development_seeds, wall_seconds)
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("commander laboratory output must be outside the repository")
    config = arena.validate_config()
    references = [dict(id=style, controller="legacy", policy=lab.validate_policy(dict(
        style=style, parameters=copy.deepcopy(arena.STYLES[style])))) for style in lab.STYLES]
    sources = _sources()
    contract = dict(version=VERSION, source_hashes=sources, config=config,
        config_hash=arena.config_hash(config), profiles=profiles, references=references,
        development_seeds=seeds, seed_role="PUBLIC_DEVELOPMENT_ONLY", sides=list(arena.TEAMS),
        previously_exposed_public_seeds=sorted(set(seeds).intersection(range(91001, 91009))),
        wall_seconds=wall_seconds, replay_format=REPLAY_FORMAT,
        replay_schema="arena.export_replay; exactly version,seed,config,initial_hash,turns",
        viewer_compatibility="not an experiment policy replay; current replay exporter is incompatible",
        limitation="scripted development suite only; no global equivalence, selection or promotion")
    output.mkdir(parents=True, exist_ok=False)
    (output / "replays").mkdir()
    _write(output / "contract.json", contract)
    deadline = time.monotonic() + wall_seconds
    report = dict(version=VERSION, contract_digest=lab.digest(contract), status="incomplete",
        reason=None, matches_completed=0, profiles=[], comparisons=[], groups=[],
        provider_calls=0, policy_selected=False, production_promotion=False,
        attribution="scripted controller development; no model-generated policies",
        replay_format=REPLAY_FORMAT, limitation=contract["limitation"])
    _write(output / "report.json", report)
    baseline = {}
    try:
        snapshot = output / "source-snapshot"
        snapshot.mkdir()
        for name, digest in sources.items():
            raw = Path(__file__).with_name(name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise RuntimeError("commander source drift before snapshot")
            (snapshot / name).write_bytes(raw)
        _write(snapshot / "contract.json", contract)
        for profile in profiles:
            signatures, fitness, contexts = [], [], []
            for opponent in references:
                for seed in seeds:
                    for side in arena.TEAMS:
                        if _sources() != sources:
                            raise RuntimeError("commander source drift")
                        if time.monotonic() >= deadline:
                            raise TimeoutError("commander laboratory wall cap")
                        other = "B" if side == "A" else "A"
                        record, state = _play(seed, {side: profile, other: opponent}, config, deadline)
                        if _sources() != sources:
                            raise RuntimeError("commander source drift after match")
                        trajectory = diagnostics.canonical_trajectory(dict(final_state=state))
                        context = (seed, opponent["id"], side)
                        signatures.append(dict(context=context, trajectory=lab.digest(trajectory)))
                        winner = state["winner"]
                        fitness.append(.5 if winner == "draw" else float(winner == side))
                        name = f"{profile['id']}-{opponent['id']}-{seed}-{side}.json"
                        replay_hash = _write(output / "replays" / name, record)
                        report["matches_completed"] += 1
                        if profile is profiles[0]:
                            baseline[context] = (trajectory, winner)
                        previous, previous_winner = baseline[context]
                        difference = diagnostics.first_difference(previous, trajectory)
                        contexts.append(dict(seed=seed, opponent=opponent["id"], side=side,
                            profile_digest=lab.digest(profile), reference_digest=lab.digest(opponent),
                            replay=name, replay_sha256=replay_hash,
                            first_difference_turn=difference, same_trajectory=difference is None,
                            matched_outcome=previous_winner == winner, winner=winner))
            suite = lab.digest(signatures)
            report["profiles"].append(dict(id=profile["id"], controller=profile["controller"],
                profile_digest=lab.digest(profile), fitness=sum(fitness) / len(fitness),
                suite_trajectory_digest=suite, group="group-" + suite))
            report["comparisons"].append(dict(profile_id=profile["id"], baseline_id=profiles[0]["id"],
                contexts=contexts, total_contexts=len(contexts),
                same_trajectory_count=sum(c["same_trajectory"] for c in contexts),
                changed_match_count=sum(not c["same_trajectory"] for c in contexts),
                matched_outcome_count=sum(c["matched_outcome"] for c in contexts)))
        if _sources() != sources or time.monotonic() >= deadline:
            raise RuntimeError("commander completion source/deadline check failed")
        groups = {}
        for row in report["profiles"]:
            groups.setdefault(row["group"], []).append(row["id"])
        report.update(groups=[dict(id=key, profiles=members) for key, members in groups.items()],
                      status="complete", reason="public_development_suite_finished")
    except (TimeoutError, RuntimeError, ValueError, KeyError) as exc:
        report.update(status="incomplete", reason=str(exc), groups=[])
    _write(output / "report.json", report)
    report["wre_observation"] = lab._record_wre(output, dict(kind="commander_grammar_development",
        contract_digest=report["contract_digest"], simulation_status_at_observation=report["status"],
        matches_completed=report["matches_completed"], profile_count=len(profiles),
        provider_calls=0, policy_selected=False, production_promotion=False,
        global_equivalence_claim=False))
    if _sources() != sources or time.monotonic() >= deadline:
        report.update(status="incomplete", reason="commander final source/deadline check failed", groups=[])
    if len(json.dumps(report).encode("utf-8")) > 4 * 1024 * 1024:
        raise RuntimeError("commander report exceeded bound")
    _write(output / "report.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profiles", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--wall-seconds", type=int, default=300)
    args = parser.parse_args(argv)
    profiles = None
    if args.profiles is not None:
        if args.profiles.stat().st_size > 65536:
            parser.error("profile input exceeds 64 KiB")
        profiles = json.loads(args.profiles.read_text(encoding="utf-8"),
                             object_pairs_hook=lab._unique_object, parse_constant=lab._reject_constant)
    report = run(args.output, profiles, args.seeds, args.wall_seconds)
    print(json.dumps({key: report[key] for key in ("status", "reason", "matches_completed", "provider_calls", "groups")}))
    return 0 if report["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
