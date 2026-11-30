"""Read-only public production projection over verified shared-account traces.

Only replay.json is portable. Raw input, source snapshots, contract and receipt
are host evidence. Public namespace admission is a context rule, not a signature.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import re
from . import arena, region, construction, shared_economy as shared
from . import experiment as lab, replay_export as view, campaign

VERSION='layer-command-production-view-1'
PUBLIC=re.compile(r'shared-public-[a-z0-9-]{1,64}\Z')


def _source_bytes():
    return {p.name:p.read_bytes() for p in (Path(m.__file__) for m in
        (arena,region,construction,shared,lab,view,campaign))}|{Path(__file__).name:Path(__file__).read_bytes()}


def _frame(state,teams):
    # Explicit keys prevent future owner metadata from leaking into a view.
    keys=('economy','base_level','unit_queue','sites','placements','ready_slots','ready_events')
    projected={}
    for team in teams:
        own=shared.observe(state,team);projected[team]={k:own[k] for k in keys}
    return dict(tick=state['regional']['tick'],teams=projected)


def project(record,*,perspective):
    region.require(type(perspective) is str and perspective in (*region.TEAMS,'spectator'),'Explicit A, B or spectator perspective required')
    region.require(type(record) is dict and type(record.get('seed')) is str and PUBLIC.fullmatch(record['seed']) is not None,
        'Only public production namespace traces may be exported')
    sources=_source_bytes();hashes=view._hashes(sources)
    region.require(shared.verify(record),'Shared owner verification failed')
    teams=region.TEAMS if perspective=='spectator' else (perspective,)
    state=shared.reset(record['seed']);frames=[_frame(state,teams)]
    for order in record['orders']:
        state=shared.step(state,order);frames.append(_frame(state,teams))
    region.require(state==record['final'] and len(frames)<=region.HORIZON+1,'Production projection endpoint mismatch')
    bundle=dict(version=VERSION,source_format=shared.VERSION,scope='PUBLIC_PRODUCTION_TRACE',perspective=perspective,
        horizon=region.HORIZON,completed_phases=len(record['orders']),terminal=state['regional']['ended'],
        auxiliary_capacity='HANDOFF_ONLY',frames=frames,
        provenance=dict(verification='OWNER_REPLAY_VERIFIED',source_hashes=hashes,input_sha256=None))
    region.require(len(json.dumps(bundle,allow_nan=False).encode('utf-8'))<=view.VIEW_LIMIT,'Production view exceeds 2MiB')
    region.require(view._hashes(_source_bytes())==hashes,'Production projection source drift')
    return bundle


def export(input_path,output_path,*,perspective):
    """Verify/qualify before writes; preserve existing or partial outputs."""
    input_path=Path(input_path).resolve();output_path=Path(output_path).resolve()
    region.require(output_path!=view.ROOT and view.ROOT not in output_path.parents,'Export must remain outside repository')
    if output_path.exists():raise FileExistsError('Production export output must be new')
    with input_path.open('rb') as handle:raw=handle.read(view.INPUT_LIMIT+1)
    region.require(len(raw)<=view.INPUT_LIMIT,'Production input exceeds 8MiB')
    try:
        record=json.loads(raw.decode('utf-8'),object_pairs_hook=lab._unique_object,parse_constant=lab._reject_constant)
        json.dumps(record,allow_nan=False)
    except (UnicodeError,ValueError,TypeError,RecursionError) as exc:
        raise ValueError('Invalid bounded production JSON') from exc
    sources=_source_bytes();hashes=view._hashes(sources)
    bundle=project(record,perspective=perspective)
    region.require(bundle['provenance']['source_hashes']==hashes and view._hashes(_source_bytes())==hashes,'Production export source drift')
    contract=dict(version=VERSION,perspective=perspective,source_format=shared.VERSION,source_hashes=hashes,
        input_sha256=hashlib.sha256(raw).hexdigest(),view_digest=lab.digest(bundle),frames=len(bundle['frames']),
        portable_file='replay.json',auxiliary_capacity='HANDOFF_ONLY')
    output_path.mkdir(parents=True,exist_ok=False);snapshot=output_path/'source-snapshot';snapshot.mkdir()
    for name,source in sources.items():(snapshot/name).write_bytes(source)
    (snapshot/'input.json').write_bytes(raw)
    view._write(output_path/'contract.json',contract);view._write(output_path/'replay.json',bundle)
    wre=lab._record_wre(output_path,dict(kind='public_production_trace_export',perspective=perspective,
        frames=len(bundle['frames']),view_digest=lab.digest(bundle),provider_calls=0,policy_selected=False,production_promotion=False))
    view._write(output_path/'receipt.json',dict(status='complete',contract_digest=lab.digest(contract),
        view_digest=lab.digest(bundle),wre_observation=wre,provider_calls=0,policy_selected=False,production_promotion=False))
    return bundle
