"""Once-only private regional comparisons; no policy retention or paid effects.

Canonical use paths live in the existing retirement ledger. A durable intent
precedes games; an incomplete use is unknown and cannot be retried elsewhere.
All replay inputs/results are private host evidence, never proposer context.
"""
from __future__ import annotations

import copy
from pathlib import Path
import time
import uuid
from . import region, regional_evaluation as evaluation, regional_splits as splits
from . import experiment as lab, replay_export, campaign

VERSION = 'layer-command-regional-phase-1'
DECISION = 'gain>0 AND candidate side fitness>=control on BOTH sides'


def _read(path):
    return campaign._read_json(path, limit=8*1024*1024)


def _binding(output, ledger, phase):
    region.require(phase in splits.PHASES, 'Unknown private phase')
    output=splits._path(output); ledger=splits._path(ledger)
    packet=splits.verify_private(output, ledger)
    base=_read(output/'base-contract.json')
    candidate=region.validate_policy(_read(output/'candidate.json'))
    region.require(lab.digest(candidate)==packet['candidate_digest'], 'Candidate changed during binding')
    intent=dict(version=VERSION, phase=phase, allocation_id=packet['allocation_id'],
        staged_packet_digest=lab.digest(packet), candidate_digest=lab.digest(candidate),
        control_digest=lab.digest(region.DEFAULT), references_digest=lab.digest(base['references']),
        evaluation_contract_digest=lab.digest(base), phase_input_digest=lab.digest(packet['splits'][phase]),
        consumer_sha256=splits._sha(Path(__file__)), decision=DECISION,
        matches=16, wall_seconds=120, policy_retained=False)
    if phase=='test':
        validation=_verified(output,ledger,'validation')
        region.require(validation['gate_passed'], 'Validation gate did not pass')
        intent['validation_report_digest']=lab.digest(validation)
    use=ledger/f'use-{packet["allocation_id"]}-{phase}'
    return use,intent,packet,base,candidate


def _report(intent, control, candidate):
    passed=lab.paired_gain(control,candidate)>0 and all(
        candidate['side_fitness'][side]>=control['side_fitness'][side] for side in region.TEAMS)
    return dict(version=VERSION, intent_digest=lab.digest(intent), phase=intent['phase'],
        control=control, candidate=candidate, gain=lab.paired_gain(control,candidate),
        gate_passed=passed, matches=16, model_calls=0, policy_retained=False,
        production_promotion=False)


def _summary(report):
    # Deliberately excludes scores, rows and private input IDs, including at WRE.
    return dict(version=VERSION, phase=report['phase'], status='VERIFIED_LOCAL_COMPARISON',
        report_digest=lab.digest(report), matches=16, model_calls=0,
        policy_retained=False, production_promotion=False)


def _verified(output, ledger, phase):
    use,intent,packet,base,candidate=_binding(output,ledger,phase)
    region.require(use.is_dir() and (use/'receipt.json').is_file() and
        not list(use.glob('*.pending')), 'Unknown/incomplete phase use; preserve without retry')
    region.require(lab.digest(_read(use/'intent.json'))==lab.digest(intent), 'Phase binding/source drift')
    expected_sources={**base['source_hashes'], 'regional_splits.py':splits._allocator_hash(),
                      'regional_phase.py':intent['consumer_sha256']}
    for name,digest in expected_sources.items():
        region.require(splits._sha(use/'source-snapshot'/name)==digest, 'Phase snapshot drift')
    saved=_read(use/'report.json'); results={}
    for role,policy in [('control',region.DEFAULT),('candidate',candidate)]:
        rows=[]
        for seed in packet['splits'][phase]:
            for opponent in base['references']:
                for side in region.TEAMS:
                    index=len(rows);record=_read(use/f'{role}-{index:02d}.json')
                    other='B' if side=='A' else 'A'
                    region.require(record['seed']==seed and lab.digest(record['policies'])==
                        lab.digest({side:policy,other:opponent['policy']}), 'Private replay schedule/policy drift')
                    region.require(region.verify(record), 'Private replay verification failed')
                    state=region.reset(seed);frames=[copy.deepcopy(state)]
                    for bundles in record['orders']:
                        state=region.step(state,bundles);frames.append(copy.deepcopy(state))
                    rows.append(dict(seed=seed,opponent=opponent['id'],side=side,
                        **evaluation.metrics(frames,side,record['orders']),
                        replay_sha256=lab.digest(record),replay_index=index))
        results[role]=dict(policy_digest=lab.digest(policy),matches=8,
            fitness=sum(r['fitness'] for r in rows)/8,
            side_fitness={t:sum(r['fitness'] for r in rows if r['side']==t)/4 for t in region.TEAMS},rows=rows)
    expected=_report(intent,results['control'],results['candidate'])
    region.require(lab.digest(saved)==lab.digest(expected), 'Private report/decision mismatch')
    receipt=_read(use/'receipt.json')
    region.require(lab.digest(receipt)==lab.digest(dict(status='complete',
        intent_digest=lab.digest(intent),report_digest=lab.digest(expected),model_calls=0,
        policy_retained=False)), 'Private completion mismatch')
    return expected


def verify_phase(output, ledger, phase):
    """Read-only replay verification; returns a public-safe, score-free summary."""
    ledger=splits._path(ledger)
    region.require(not (ledger/'phase-use.lock').exists(), 'Private phase runner active')
    return _summary(_verified(output,ledger,phase))


def consume_phase(output, ledger, phase):
    """Local research only: at most one 16-game comparison per reserved phase.

    Test requires a replay-verified successful validation on the same candidate,
    references, sources and decision. Completed uses are verified without new
    games; partial uses stop. Neither success nor test access selects a policy.
    """
    ledger=splits._path(ledger);lock=ledger/'phase-use.lock';token=uuid.uuid4().hex
    with lock.open('x',encoding='ascii') as handle:handle.write(token)
    try:
        use,intent,packet,base,candidate=_binding(output,ledger,phase)
        if use.exists():return _summary(_verified(output,ledger,phase))
        use.mkdir(exist_ok=False)
        # Canonical path + intent exist BEFORE the first game or research event.
        replay_export._write(use/'intent.json',intent)
        snapshot=use/'source-snapshot';snapshot.mkdir()
        for name in (*base['source_hashes'],'regional_splits.py','regional_phase.py'):
            (snapshot/name).write_bytes(Path(__file__).with_name(name).read_bytes())
        schedule=dict(seeds=packet['splits'][phase],references=base['references'])
        deadline=time.monotonic()+intent['wall_seconds']
        control,a=evaluation._evaluate(region.DEFAULT,schedule,deadline)
        treatment,b=evaluation._evaluate(candidate,schedule,deadline)
        region.require(time.monotonic()<deadline,'Private phase wall cap exceeded')
        region.require(lab.digest(_binding(output,ledger,phase)[1])==lab.digest(intent),'Source drift during phase')
        report=_report(intent,control,treatment)
        for role,records in [('control',a),('candidate',b)]:
            for i,record in enumerate(records):replay_export._write(use/f'{role}-{i:02d}.json',record)
        replay_export._write(use/'report.json',report)
        lab._record_wre(use,dict(kind='regional_private_phase',**_summary(report)))
        replay_export._write(use/'receipt.json',dict(status='complete',intent_digest=lab.digest(intent),
            report_digest=lab.digest(report),model_calls=0,policy_retained=False))
        return _summary(_verified(output,ledger,phase))
    finally:
        if lock.exists() and lock.read_text(encoding='ascii')==token:lock.unlink()
