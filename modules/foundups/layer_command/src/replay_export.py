"""Offline verified replay projection. Exports exactly one explicit perspective.

The browser artifact contains projected frames, never the source referee replay.
Provenance hashes are receipt bindings, not a browser authentication mechanism.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

from . import arena, experiment as lab

VERSION="layer-command-replay-view-1"
ROOT=Path(__file__).resolve().parents[4]
INPUT_LIMIT=8*1024*1024
VIEW_LIMIT=2*1024*1024
_HASH=re.compile(r"[0-9a-f]{64}\Z")


def _source_bytes():
    return {p.name:p.read_bytes() for p in (Path(arena.__file__),Path(lab.__file__),Path(__file__))}


def _hashes(values):
    return {name:hashlib.sha256(raw).hexdigest() for name,raw in values.items()}


def _load(path):
    if not path.is_file() or path.stat().st_size > INPUT_LIMIT:
        raise ValueError("replay input must be a file <=8MiB")
    raw=path.read_bytes()
    if len(raw) > INPUT_LIMIT:
        raise ValueError("replay input exceeds 8MiB")
    try:
        record=json.loads(raw.decode("utf-8"),object_pairs_hook=lab._unique_object,parse_constant=lab._reject_constant)
        # Also catches exponent overflow (1e999), which parse_constant does not.
        json.dumps(record,allow_nan=False)
    except (UnicodeError,ValueError,TypeError,RecursionError) as exc:
        raise ValueError("invalid bounded replay JSON") from exc
    keys={"seed","config","policies","orders","state_hashes","final_state"}
    if type(record) is not dict or set(record)!=keys:
        raise ValueError("replay requires exactly six experiment.play fields")
    if type(record["seed"]) not in (str,int) or len(str(record["seed"])) > 128:
        raise ValueError("invalid replay seed")
    config=arena.validate_config(record["config"])
    if config != record["config"]:
        raise ValueError("replay config must be normalized")
    if type(record["policies"]) is not dict or set(record["policies"])!=set(arena.TEAMS):
        raise ValueError("invalid replay policy roster")
    for policy in record["policies"].values():
        lab.validate_policy(policy)
    orders,hashes=record["orders"],record["state_hashes"]
    if (type(orders) is not list or not 1 <= len(orders) <= config["horizon"]
            or type(hashes) is not list or len(hashes)!=len(orders)+1
            or any(type(h) is not str or not _HASH.fullmatch(h) for h in hashes)
            or type(record["final_state"]) is not dict):
        raise ValueError("invalid bounded replay trajectory")
    try:
        verified=lab.verify_replay(record)
    except (ValueError,KeyError,TypeError,RecursionError) as exc:
        raise ValueError("owner replay verification failed") from exc
    if not verified:
        raise ValueError("owner replay verification failed")
    return record,hashlib.sha256(raw).hexdigest()


def _events(events):
    return [f"{event['unit_id']} ENGAGE: "+
            (f"damage {event['damage']}" if event["available"] else "unavailable")
            for event in events]


def _frame(state,perspective):
    if perspective in arena.TEAMS:
        observation=arena.observe(state,perspective)
        return dict(turn=observation["turn"],ended=observation["ended"],winner=observation["winner"],
                    scores=observation["scores"],units=observation["own_units"]+observation["enemies"],
                    material=observation["material"],events=_events(observation["events"]))
    units=[{**{k:unit[k] for k in ("id","team","kind","x","y","hp")},
            "max_hp":state["config"]["unit_stats"][unit["kind"]]["hp"]} for unit in state["units"]]
    return dict(turn=state["turn"],ended=state["ended"],winner=state["winner"],scores=copy.deepcopy(state["scores"]),
                units=units,material=copy.deepcopy(state["materials"]),
                events=_events([e for team in arena.TEAMS for e in state["last_events"][team]]))


def _write(path,value):
    pending=path.with_name(path.name+".pending")
    pending.write_text(json.dumps(value,sort_keys=True,allow_nan=False),encoding="utf-8")
    pending.replace(path)


def export(input_path,output_path,perspective="A"):
    """Validate/replay BEFORE writes, then create a new outside-repository run.

    Returns the same single-perspective bundle saved as replay.json. A/B frames
    use observe only. Referee frames are explicitly omniscient and include dead
    units; A/B observes living own units and current visible contacts only.
    """
    if type(perspective) is not str or perspective not in (*arena.TEAMS,"referee"):
        raise ValueError("perspective must be A, B or referee")
    input_path,output_path=Path(input_path).resolve(),Path(output_path).resolve()
    if output_path==ROOT or ROOT in output_path.parents:
        raise ValueError("replay export must remain outside the repository")
    if output_path.exists():
        raise FileExistsError("replay output must be new")
    source=_source_bytes()
    hashes=_hashes(source)
    record,input_sha=_load(input_path)
    state=arena.reset(record["seed"],record["config"])
    frames=[_frame(state,perspective)]
    for orders in record["orders"]:
        state=arena.step(state,orders)
        frames.append(_frame(state,perspective))
    if not state["ended"] or state!=record["final_state"] or len(frames)>61:
        raise ValueError("verified replay frame endpoints differ")
    bundle=dict(version=VERSION,perspective=perspective,ruleset=arena.VERSION,
                horizon=record["config"]["horizon"],objective=copy.deepcopy(record["config"]["objective"]),
                frames=frames,provenance=dict(input_sha256=input_sha if perspective=="referee" else None,arena_sha256=hashes["arena.py"],
                    exporter_sha256=hashes["replay_export.py"],verification="OWNER_REPLAY_VERIFIED"))
    if len(json.dumps(bundle,allow_nan=False).encode("utf-8")) > VIEW_LIMIT:
        raise ValueError("projected replay exceeds 2MiB")
    if _hashes(_source_bytes())!=hashes:
        raise RuntimeError("replay export source drift")
    # Everything above is read-only; invalid inputs leave no output directory.
    output_path.mkdir(parents=True,exist_ok=False)
    snapshot=output_path/"source-snapshot"
    snapshot.mkdir()
    for name,raw in source.items():
        (snapshot/name).write_bytes(raw)
    contract=dict(version=VERSION,perspective=perspective,input_sha256=input_sha,source_hashes=hashes,
                  ruleset=arena.VERSION,frames=len(frames),verification="OWNER_REPLAY_VERIFIED")
    _write(output_path/"contract.json",contract)
    _write(snapshot/"contract.json",contract)
    _write(output_path/"replay.json",bundle)
    receipt=dict(status="complete",contract_digest=lab.digest(contract),view_digest=lab.digest(bundle),
                 input_sha256=input_sha,perspective=perspective,frames=len(frames),provider_calls=0,
                 production_promotion=False,policy_selected=False)
    receipt["wre_observation"]=lab._record_wre(output_path,dict(kind="verified_single_perspective_replay_export",
        contract_digest=receipt["contract_digest"],view_digest=receipt["view_digest"],perspective=perspective,
        frames=len(frames),provider_calls=0,production_promotion=False,policy_selected=False))
    _write(output_path/"receipt.json",receipt)
    return bundle


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--perspective",choices=("A","B","referee"),default="A")
    args=parser.parse_args(argv)
    bundle=export(args.input,args.output,args.perspective)
    print(json.dumps(dict(status="complete",perspective=bundle["perspective"],frames=len(bundle["frames"]),provider_calls=0)))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
