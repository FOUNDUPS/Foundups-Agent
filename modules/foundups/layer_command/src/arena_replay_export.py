"""Explicit ARENA5-to-portable-view adapter; no policy/profile authentication.

The existing replay exporter owns frame projection and viewer schema. This
adapter verifies arena.export_replay records through arena.replay, not the
different six-field experiment.play record verifier.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

from . import arena, experiment as lab, replay_export as view

VERSION=view.VERSION
SOURCE_FORMAT="ARENA5"
_HASH=re.compile(r"[0-9a-f]{64}\Z")


def _source_bytes():
    return {p.name:p.read_bytes() for p in
            (Path(arena.__file__),Path(lab.__file__),Path(view.__file__),Path(__file__))}


def _load(path):
    if not path.is_file() or path.stat().st_size>view.INPUT_LIMIT:
        raise ValueError("ARENA5 input must be a file <=8MiB")
    raw=path.read_bytes()
    if len(raw)>view.INPUT_LIMIT:
        raise ValueError("ARENA5 input exceeds 8MiB")
    try:
        record=json.loads(raw.decode("utf-8"),object_pairs_hook=lab._unique_object,parse_constant=lab._reject_constant)
        json.dumps(record,allow_nan=False)  # Reject exponent overflow as well.
    except (UnicodeError,ValueError,TypeError,RecursionError) as exc:
        raise ValueError("invalid bounded ARENA5 JSON") from exc
    if type(record) is not dict or set(record)!={"version","seed","config","initial_hash","turns"}:
        raise ValueError("ARENA5 requires exactly five arena.export_replay fields")
    if (type(record["version"]) is not str or record["version"]!=arena.VERSION
            or type(record["seed"]) not in (str,int) or len(str(record["seed"]))>128
            or type(record["initial_hash"]) is not str or not _HASH.fullmatch(record["initial_hash"])):
        raise ValueError("invalid ARENA5 binding")
    config=arena.validate_config(record["config"])
    if config!=record["config"]:
        raise ValueError("normalized ARENA5 config required")
    turns=record["turns"]
    if type(turns) is not list or not 1<=len(turns)<=min(60,config["horizon"]):
        raise ValueError("invalid bounded ARENA5 turns")
    for tick in turns:
        if (type(tick) is not dict or set(tick)!={"orders","audit_hash"}
                or type(tick["audit_hash"]) is not str or not _HASH.fullmatch(tick["audit_hash"])):
            raise ValueError("invalid ARENA5 turn binding")
    try:
        final=arena.replay(record)
    except (ValueError,KeyError,TypeError,RecursionError) as exc:
        raise ValueError("owner ARENA5 replay verification failed") from exc
    if final["ended"] is not True:
        raise ValueError("ARENA5 replay must reach a terminal state")
    return record,final,hashlib.sha256(raw).hexdigest()


def export(input_path,output_path,perspective="A"):
    """Verify a terminal ARENA5 before writes; export one explicit perspective."""
    if type(perspective) is not str or perspective not in (*arena.TEAMS,"referee"):
        raise ValueError("perspective must be A, B or referee")
    input_path,output_path=Path(input_path).resolve(),Path(output_path).resolve()
    if output_path==view.ROOT or view.ROOT in output_path.parents:
        raise ValueError("ARENA5 export must remain outside the repository")
    if output_path.exists():
        raise FileExistsError("ARENA5 output must be new")
    sources=_source_bytes()
    hashes=view._hashes(sources)
    record,verified,input_sha=_load(input_path)
    state=arena.reset(record["seed"],record["config"])
    frames=[view._frame(state,perspective)]
    for tick in record["turns"]:
        state=arena.step(state,tick["orders"])
        frames.append(view._frame(state,perspective))
    if state!=verified or not state["ended"] or len(frames)>61:
        raise ValueError("ARENA5 reconstructed endpoints differ")
    bundle=dict(version=VERSION,perspective=perspective,ruleset=arena.VERSION,
                horizon=record["config"]["horizon"],objective=copy.deepcopy(record["config"]["objective"]),
                frames=frames,provenance=dict(input_sha256=input_sha if perspective=="referee" else None,
                    arena_sha256=hashes["arena.py"],exporter_sha256=hashes["arena_replay_export.py"],
                    verification="OWNER_REPLAY_VERIFIED"))
    if len(json.dumps(bundle,allow_nan=False).encode("utf-8"))>view.VIEW_LIMIT:
        raise ValueError("ARENA5 projected view exceeds 2MiB")
    if view._hashes(_source_bytes())!=hashes:
        raise RuntimeError("ARENA5 export source drift")
    # Validation, authoritative replay and projection all precede artifact creation.
    output_path.mkdir(parents=True,exist_ok=False)
    snapshot=output_path/"source-snapshot"
    snapshot.mkdir()
    for name,raw in sources.items():
        (snapshot/name).write_bytes(raw)
    contract=dict(version=VERSION,source_format=SOURCE_FORMAT,policy_metadata_authenticated=False,
                  perspective=perspective,input_sha256=input_sha,source_hashes=hashes,
                  ruleset=arena.VERSION,frames=len(frames),verification="OWNER_REPLAY_VERIFIED")
    view._write(output_path/"contract.json",contract)
    view._write(snapshot/"contract.json",contract)
    view._write(output_path/"replay.json",bundle)
    receipt=dict(status="complete",source_format=SOURCE_FORMAT,policy_metadata_authenticated=False,
                 contract_digest=lab.digest(contract),view_digest=lab.digest(bundle),input_sha256=input_sha,
                 perspective=perspective,frames=len(frames),provider_calls=0,production_promotion=False,policy_selected=False)
    receipt["wre_observation"]=lab._record_wre(output_path,dict(kind="verified_ARENA5_replay_export",
        source_format=SOURCE_FORMAT,policy_metadata_authenticated=False,contract_digest=receipt["contract_digest"],
        view_digest=receipt["view_digest"],perspective=perspective,frames=len(frames),provider_calls=0,
        production_promotion=False,policy_selected=False))
    view._write(output_path/"receipt.json",receipt)
    return bundle


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--perspective",choices=("A","B","referee"),default="A")
    args=parser.parse_args(argv)
    bundle=export(args.input,args.output,args.perspective)
    print(json.dumps(dict(status="complete",source_format=SOURCE_FORMAT,perspective=bundle["perspective"],
                          frames=len(bundle["frames"]),provider_calls=0)))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
