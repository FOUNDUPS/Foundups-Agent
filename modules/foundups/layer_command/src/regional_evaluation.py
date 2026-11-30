"""Fixed public-development comparisons; no policy retention or model execution."""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import time
from . import arena, experiment as lab, region, replay_export

VERSION = 'layer-command-regional-development-3'
REPO = Path(__file__).resolve().parents[4]


def references():
    balanced=region.validate_policy(region.DEFAULT)
    economy={**copy.deepcopy(balanced),'upgrade_tick':4,'reserve':16,
             'build_order':['squad','scout','squad','screen','battery','armor']}
    return [dict(id='fixed_balanced',policy=balanced),dict(id='fixed_economy',policy=region.validate_policy(economy))]


def contract(namespace):
    region.require(type(namespace) is str and 1<=len(namespace)<=64 and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in namespace),'Invalid public namespace')
    owners=(Path(arena.__file__),Path(region.__file__),Path(lab.__file__),Path(replay_export.__file__),Path(__file__))
    return dict(version=VERSION,ruleset=region.VERSION,namespace=namespace,
        source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in owners},
        scenario_digest=lab.digest(dict(sectors=region.SECTORS,catalog=region.CATALOG,horizon=region.HORIZON,supply=region.SUPPLY)),
        references=references(),seeds=[f'{namespace}:public-development:{i}' for i in range(2)],
        phase='PUBLIC_DEVELOPMENT',fitness='win=1; draw=0.5; loss=0; equal seed/opponent/side weights',
        production_metrics='PRE_PHASE_CAPACITY_WITH_ADMITTED_START_CANCEL',
        games_per_policy=8,max_games=16,wall_seconds=120,policy_retention=False,
        validation_test_status='NOT_ADMITTED')


def assert_contract(value):
    region.require(type(value) is dict and lab.digest(value)==lab.digest(contract(value.get('namespace'))),'Regional evaluation source/contract drift')


def metrics(frames,side,orders):
    """Count processing intervals, including completion but excluding cancellation.

    Inputs come from one verified replay. New capacity starts the following phase.
    Only winner determines fitness; these production metrics are descriptive.
    """
    region.require(side in region.TEAMS and len(frames)==region.HORIZON+1 and
        len(orders)==region.HORIZON,'Invalid metric input')
    final=frames[-1];other='B' if side=='A' else 'A';held=slots=capacity=0
    for before,frame,bundles in zip(frames,frames[1:],orders):
        held+=sum(s['home'] is None and s['owner']==side and not s['contested'] for s in frame['sectors'])
        factory=before['factories'][side];occupied=len(factory['queue'])
        production=bundles[side]['production']
        if production is not None:
            if production['action']=='cancel':
                region.require(any(q['id']==production['job_id'] for q in factory['queue']),'Unknown metric cancellation')
                occupied-=1
            else:
                region.require(production['action'] in ('build','upgrade'),'Unknown metric production')
                occupied+=1
        region.require(0<=occupied<=factory['level'],'Invalid metric occupancy')
        slots+=occupied;capacity+=factory['level']
    return dict(fitness=.5 if final['winner']=='draw' else float(final['winner']==side),
        influence_margin=final['scores'][side]-final['scores'][other],held_district_phases=held,
        occupied_slot_phases=slots,available_slot_phases=capacity,
        final_credits=copy.deepcopy(final['economy'][side]),
        produced_units=sum(u['team']==side for u in final['units'])-len(region.INITIAL_ROSTER),
        drone_losses=sum(u['team']==side and u['kind'] in region.AIR and u['hp']==0 for u in final['units']),
        crew_losses=sum(u['team']==side and u['kind']=='drone_team' and u['hp']==0 for u in final['units']),
        standby_drone_phases=sum(region.capabilities(f,side)['standby'] for f in frames[:-1]),
        surviving_units=sum(u['team']==side and u['hp']>0 for u in final['units']))


def _evaluate(policy, frozen, deadline):
    rows=[];records=[]
    for seed in frozen['seeds']:
        for opponent in frozen['references']:
            for side in region.TEAMS:
                if time.monotonic()>=deadline:raise TimeoutError('Regional evaluation wall cap')
                other='B' if side=='A' else 'A'
                record,view=region.play(seed,{side:policy,other:opponent['policy']})
                region.require(region.verify(record),'Regional owner replay failed')
                row=dict(seed=seed,opponent=opponent['id'],side=side,**metrics(view['frames'],side,record['orders']),
                    replay_sha256=lab.digest(record),replay_index=len(records))
                rows.append(row);records.append(record)
    return dict(policy_digest=lab.digest(policy),matches=len(rows),fitness=sum(r['fitness'] for r in rows)/len(rows),
        side_fitness={t:sum(r['fitness'] for r in rows if r['side']==t)/(len(rows)//2) for t in region.TEAMS},rows=rows),records


def compare(output,candidate,frozen):
    """Compare candidate with DEFAULT on one exact public side-paired schedule.

    Validate before work/writes; compute bounded games before creating output.
    A completed receipt is written last. Existing/partial outputs never reset.
    The result is development evidence only, even when gain is positive.
    """
    output=Path(output).resolve();candidate=region.validate_policy(candidate);assert_contract(frozen)
    region.require(output!=REPO and REPO not in output.parents,'Use outside-repository evaluation output')
    if output.exists():raise FileExistsError('Regional evaluation output must be new')
    source={name:Path(__file__).with_name(name).read_bytes() for name in frozen['source_hashes']}
    deadline=time.monotonic()+frozen['wall_seconds']
    control,a=_evaluate(region.DEFAULT,frozen,deadline)
    treatment,b=_evaluate(candidate,frozen,deadline)
    if time.monotonic()>=deadline:raise TimeoutError('Regional evaluation wall cap')
    assert_contract(frozen)
    report=dict(version=VERSION,phase='PUBLIC_DEVELOPMENT',contract_digest=lab.digest(frozen),
        control=control,candidate=treatment,gain=lab.paired_gain(control,treatment),
        matches=control['matches']+treatment['matches'],policy_retained=False,
        validation_test_executed=False,model_calls=0,production_promotion=False)
    output.mkdir(parents=True,exist_ok=False);snapshot=output/'source-snapshot';snapshot.mkdir()
    for name,raw in source.items():(snapshot/name).write_bytes(raw)
    replay_export._write(output/'contract.json',frozen)
    for role,records in [('control',a),('candidate',b)]:
        for index,record in enumerate(records):replay_export._write(output/f'{role}-{index:02d}.json',record)
    replay_export._write(output/'report.json',report)
    wre=lab._record_wre(output,dict(kind='regional_fixed_public_development',contract_digest=report['contract_digest'],
        gain=report['gain'],matches=report['matches'],policy_selected=False,provider_calls=0,production_promotion=False))
    replay_export._write(output/'receipt.json',dict(status='complete',report_digest=lab.digest(report),
        contract_digest=report['contract_digest'],wre_observation=wre,model_calls=0,policy_selected=False))
    return report
