"""Offline, DEVELOPMENT-ONLY policy trajectory comparisons; no policy selection.

Every equivalence claim is restricted to the explicitly recorded public suite.
No runtime/provider is imported or called. The existing referee owns gameplay.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
from pathlib import Path
import re
import time

from . import arena, experiment as lab

VERSION = "layer-command-policy-diagnostics-1"
ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SEEDS = tuple(range(91001,91009))


def default_probes():
    """Public scripted probes, never represented as new model discoveries."""
    candidates = [copy.deepcopy(lab.INITIAL),dict(style="aggressive",parameters=dict(
        objective_weight=.55,aggression=.75,repair_threshold=.3,scout_bias=.2))]
    for values in itertools.product((.35,1.),(.1,1.),(.25,.95),(.05,1.)):
        candidates.append(dict(style="objective",parameters=dict(zip(lab.PARAMETERS,values))))
    unique, seen = [],set()
    for policy in candidates:
        key=lab.digest(policy["parameters"])
        if key not in seen:
            unique.append(dict(id=f"probe-{len(unique):02}",policy=policy))
            seen.add(key)
    return unique


def canonical_trajectory(record):
    """Accepted joint actions only; priority order and observation hashes are inert.

    WAIT is retained as an accepted action. No outcome/state hashes or policy
    labels participate. Input must first pass the owner's replay verification.
    """
    result=[]
    for tick in record["final_state"]["audit"]:
        joint={}
        for team in arena.TEAMS:
            actions=copy.deepcopy(tick["orders"][team]["orders"])
            # Normalize numeric JSON spelling (1 vs 1.0), preserving coordinates.
            for action in actions:
                if action["action"] == "MOVE":
                    action["x"],action["y"]=float(action["x"]),float(action["y"])
            joint[team]=sorted(actions,key=lambda item:item["unit_id"])
        result.append(joint)
    return result


def first_difference(left,right):
    """Zero-based decision turn, including a trajectory-length difference."""
    for index in range(max(len(left),len(right))):
        if index >= len(left) or index >= len(right) or left[index] != right[index]:
            return index
    return None


def _sources():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
            (Path(arena.__file__),Path(lab.__file__),Path(__file__))}


def _validate(policies,seeds,wall_seconds,config):
    policies=default_probes() if policies is None else policies
    if type(policies) is not list or not 1 <= len(policies) <= 32:
        raise ValueError("require 1..32 policies")
    result=[]
    for index,row in enumerate(policies):
        if type(row) is dict and set(row)=={"id","policy"}:
            name,policy=row["id"],row["policy"]
        else:
            name,policy=f"policy-{index:02}",row
        if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}",name):
            raise ValueError("invalid diagnostic policy ID")
        result.append(dict(id=name,policy=lab.validate_policy(policy)))
    if len({r["id"] for r in result}) != len(result):
        raise ValueError("duplicate diagnostic policy ID")
    seeds=list(DEFAULT_SEEDS) if seeds is None else seeds
    if (type(seeds) not in (list,tuple) or not 1 <= len(seeds) <= 16
            or any(type(s) is not int or not 0 <= s < 2**48 for s in seeds)
            or len(set(seeds)) != len(seeds)):
        raise ValueError("require 1..16 distinct explicitly public development seeds")
    sealed=set(lab.FINAL_SEEDS).union(*map(set,lab.VALIDATION_SEEDS))
    if sealed.intersection(seeds):
        raise ValueError("known laboratory sealed seeds cannot be declared public development")
    if type(wall_seconds) is not int or not 1 <= wall_seconds <= 300:
        raise ValueError("require 1..300 wall seconds")
    return result,list(seeds),arena.validate_config(config)


def _write(path,value):
    pending=path.with_name(path.name+".pending")
    pending.write_text(json.dumps(value,sort_keys=True,allow_nan=False),encoding="utf-8")
    pending.replace(path)


def run(output,policies=None,development_seeds=None,wall_seconds=300,config=None):
    """New output only; compare every policy to the first on one frozen suite.

    Raw policies or {id,policy} rows are accepted. Caller explicitly declares all
    supplied seeds PUBLIC DEVELOPMENT, never sealed campaign/validation data.
    """
    policies,seeds,config=_validate(policies,development_seeds,wall_seconds,config)
    output=Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("diagnostic artifacts must be outside the repository")
    references=[dict(id=style,policy=lab.validate_policy(dict(style=style,parameters=arena.STYLES[style])))
                for style in lab.STYLES]
    sources=_sources()
    contract=dict(version=VERSION,source_hashes=sources,config=config,config_hash=arena.config_hash(config),
                  policies=policies,development_seeds=seeds,seed_role="PUBLIC_DEVELOPMENT_ONLY",
                  references=references,sides=list(arena.TEAMS),wall_seconds=wall_seconds,
                  signature="joint accepted actions by decision turn, team and sorted unit_id; excludes bundle bindings/hashes/labels",
                  limitation="exact only within this tested suite; not global equivalence or policy selection")
    output.mkdir(parents=True,exist_ok=False)
    (output/"replays").mkdir()
    _write(output/"contract.json",contract)
    deadline=time.monotonic()+wall_seconds
    baseline={}
    results,comparisons=[],[]
    report=dict(version=VERSION,contract_digest=lab.digest(contract),status="incomplete",reason=None,
                matches_completed=0,policies=results,comparisons=comparisons,groups=[],
                provider_calls=0,production_promotion=False,policy_selected=False,
                limitation=contract["limitation"])
    try:
        snapshot=output/"source-snapshot"
        snapshot.mkdir()
        for name,digest in sources.items():
            raw=Path(__file__).with_name(name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise RuntimeError("diagnostic source drift before snapshot")
            (snapshot/name).write_bytes(raw)
        _write(snapshot/"contract.json",contract)
        for row in policies:
            signatures,fitness,contexts=[],[],[]
            for opponent in references:
                for seed in seeds:
                    for side in arena.TEAMS:
                        if time.monotonic() >= deadline:
                            raise TimeoutError("diagnostic wall cap")
                        if _sources() != sources:
                            raise RuntimeError("diagnostic source drift")
                        other="B" if side=="A" else "A"
                        record=lab.play(seed,{side:row["policy"],other:opponent["policy"]},config,deadline=deadline)
                        if not lab.verify_replay(record):
                            raise RuntimeError("diagnostic replay mismatch")
                        if time.monotonic() >= deadline:
                            raise TimeoutError("diagnostic wall cap")
                        trajectory=canonical_trajectory(record)
                        key=(seed,opponent["id"],side)
                        signature=lab.digest(trajectory)
                        signatures.append(dict(context=key,trajectory=signature))
                        winner=record["final_state"]["winner"]
                        fitness.append(.5 if winner=="draw" else float(winner==side))
                        name=f"{row['id']}-{opponent['id']}-{seed}-{side}.json"
                        _write(output/"replays"/name,record)
                        report["matches_completed"]+=1
                        if row is policies[0]:
                            baseline[key]=(trajectory,winner)
                        previous,previous_winner=baseline[key]
                        difference=first_difference(previous,trajectory)
                        contexts.append(dict(seed=seed,opponent=opponent["id"],side=side,
                                             first_difference_turn=difference,same_trajectory=difference is None,
                                             matched_outcome=previous_winner==winner))
            suite=lab.digest(signatures)
            results.append(dict(id=row["id"],policy_digest=lab.digest(row["policy"]),
                                fitness=sum(fitness)/len(fitness),suite_trajectory_digest=suite,group="group-"+suite))
            comparisons.append(dict(policy_id=row["id"],baseline_id=policies[0]["id"],contexts=contexts,
                same_trajectory_count=sum(c["same_trajectory"] for c in contexts),
                changed_match_count=sum(not c["same_trajectory"] for c in contexts),
                matched_outcome_count=sum(c["matched_outcome"] for c in contexts),total_contexts=len(contexts)))
        if _sources() != sources:
            raise RuntimeError("diagnostic source drift")
        groups={}
        for row in results:
            groups.setdefault(row["group"],[]).append(row["id"])
        report["groups"]=[dict(id=key,policies=members) for key,members in groups.items()]
        report.update(status="complete",reason="public_development_suite_finished")
    except (TimeoutError,RuntimeError,ValueError,KeyError) as exc:
        report.update(status="incomplete",reason=str(exc),groups=[])
    # Persist a bounded truthful partial receipt; failures cannot nominate a policy.
    if len(json.dumps(report).encode("utf-8")) > 2*1024*1024:
        raise RuntimeError("diagnostic report exceeded bound")
    if report["status"] == "complete" and _sources() != sources:
        report.update(status="incomplete",reason="diagnostic source drift at completion",groups=[])
    _write(output/"report.json",report)
    report["wre_observation"]=lab._record_wre(output,dict(kind="public_development_policy_diagnostics",
        contract_digest=report["contract_digest"],status=report["status"],matches_completed=report["matches_completed"],
        policy_count=len(policies),tested_groups=len(report["groups"]),provider_calls=0,
        production_promotion=False,global_equivalence_claim=False,policy_selected=False))
    _write(output/"report.json",report)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--policies",type=Path,help="public JSON list of raw policies or named {id,policy} rows")
    parser.add_argument("--seeds",type=int,nargs="+",help="explicit PUBLIC DEVELOPMENT seeds only")
    parser.add_argument("--wall-seconds",type=int,default=300)
    args=parser.parse_args(argv)
    policies=None
    if args.policies is not None:
        if args.policies.stat().st_size > 65536:
            parser.error("policy input exceeds 64KiB")
        policies=json.loads(args.policies.read_text(encoding="utf-8"),object_pairs_hook=lab._unique_object,parse_constant=lab._reject_constant)
    report=run(args.output,policies,args.seeds,args.wall_seconds)
    print(json.dumps({k:report[k] for k in ("status","reason","matches_completed","provider_calls","groups")},sort_keys=True))
    return 0 if report["status"]=="complete" else 2


if __name__=="__main__":
    raise SystemExit(main())
