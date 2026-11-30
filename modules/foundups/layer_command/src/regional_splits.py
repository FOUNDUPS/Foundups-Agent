"""Source-bound private split reservations, without evaluation/retention authority.

Reuses existing atomic JSON, canonical digest, lock-claim and WRE owners. Every
reserved ID is retired before delivery; failed deliveries never free inputs.
Private means excluded from proposer/public context, not encrypted local storage.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import secrets
import uuid
from . import region,regional_evaluation as evaluation,replay_export,experiment as lab,campaign

VERSION='layer-command-regional-splits-1'
REPO=Path(__file__).resolve().parents[4]
PHASES=('validation','test')


def _path(path):
    path=Path(path).resolve()
    region.require(path!=REPO and REPO not in path.parents,'Use outside-repository split storage')
    return path


def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def _allocator_hash():return _sha(Path(__file__))


def create_ledger(path,base_contract):
    path=_path(path);evaluation.assert_contract(base_contract)
    if path.exists():raise FileExistsError('Private ledger must be new; never reset')
    header=dict(version=VERSION,ledger_id=uuid.uuid4().hex,root=str(path),max_allocations=64,
        allocator_sha256=_allocator_hash(),evaluation_contract_digest=lab.digest(base_contract))
    path.mkdir(parents=True,exist_ok=False)
    replay_export._write(path/'ledger.json',header)
    replay_export._write(path/'base-contract.json',base_contract)
    return copy.deepcopy(header)


def _load(path):
    if list(path.glob('*.pending')):raise ValueError('Unknown pending ledger effect; preserve without retry')
    header=campaign._read_json(path/'ledger.json',limit=16384)
    required={'version','ledger_id','root','max_allocations','allocator_sha256','evaluation_contract_digest'}
    region.require(type(header) is dict and set(header)==required and header['version']==VERSION and
        header['root']==str(path) and type(header['max_allocations']) is int and header['max_allocations']==64 and
        type(header['ledger_id']) is str and len(header['ledger_id'])==32 and all(c in '0123456789abcdef' for c in header['ledger_id']) and
        header['allocator_sha256']==_allocator_hash(),'Ledger identity/source mismatch')
    contract=campaign._read_json(path/'base-contract.json',limit=65536);evaluation.assert_contract(contract)
    region.require(lab.digest(contract)==header['evaluation_contract_digest'],'Ledger evaluation binding mismatch')
    files=sorted(path.glob('entry-*.json'));region.require(len(files)<=64,'Ledger cap exceeded')
    entries=[];retired=set();previous=None;outputs=set();allocation_ids=set()
    for index,file in enumerate(files,1):
        region.require(file.name==f'entry-{index:03d}.json','Ledger sequence gap')
        row=campaign._read_json(file,limit=32768)
        keys={'version','index','ledger_id','previous_digest','output_path','private_packet','digest'}
        region.require(type(row) is dict and set(row)==keys and type(row['index']) is int and row['index']==index and row['version']==VERSION and
            row['ledger_id']==header['ledger_id'] and row['previous_digest']==previous and
            row['digest']==lab.digest({k:v for k,v in row.items() if k!='digest'}),'Ledger chain mismatch')
        packet=row['private_packet'];_packet(packet,header)
        region.require(packet['allocation_id'] not in allocation_ids,'Duplicate allocation identity')
        ids=[seed for phase in PHASES for seed in packet['splits'][phase]]
        region.require(not retired.intersection(ids),'Retired split reused')
        region.require(type(row['output_path']) is str and row['output_path'] not in outputs,'Duplicate delivery path')
        retired.update(ids);outputs.add(row['output_path']);allocation_ids.add(packet['allocation_id']);previous=row['digest'];entries.append(row)
    return header,contract,entries,retired


def _packet(packet,header):
    keys={'version','allocation_id','candidate_digest','evaluation_contract_digest','splits','execution_admitted','retention_admitted'}
    region.require(type(packet) is dict and set(packet)==keys and packet['version']==VERSION and
        packet['execution_admitted'] is False and packet['retention_admitted'] is False and
        packet['evaluation_contract_digest']==header['evaluation_contract_digest'],'Invalid staged packet')
    for key in ('candidate_digest','allocation_id'):
        n=64 if key=='candidate_digest' else 32
        region.require(type(packet[key]) is str and len(packet[key])==n and all(c in '0123456789abcdef' for c in packet[key]),'Invalid packet identity')
    region.require(type(packet['splits']) is dict and set(packet['splits'])==set(PHASES),'Invalid split roles')
    ids=[];prefix='regional-sealed:'+header['ledger_id']+':'
    for phase in PHASES:
        seeds=packet['splits'][phase]
        region.require(type(seeds) is list and len(seeds)==2,'Require two IDs per private role')
        for seed in seeds:
            region.require(type(seed) is str and seed.startswith(prefix) and len(seed)==len(prefix)+32 and
                all(c in '0123456789abcdef' for c in seed[len(prefix):]),'Invalid private ID namespace')
        ids.extend(seeds)
    region.require(len(set(ids))==4,'Private split overlap')


def _manifest(packet,header,entry):
    return dict(version=VERSION,allocation_id=packet['allocation_id'],candidate_digest=packet['candidate_digest'],
        evaluation_contract_digest=header['evaluation_contract_digest'],ledger_entry_digest=entry['digest'],
        private_packet_digest=lab.digest(packet),split_counts={p:2 for p in PHASES},
        execution_admitted=False,retention_admitted=False)


def _deliver(output,packet,header,entry,candidate,contract):
    output.mkdir(parents=True,exist_ok=False);snapshot=output/'source-snapshot';snapshot.mkdir()
    for name in (*contract['source_hashes'],'regional_splits.py'):
        (snapshot/name).write_bytes(Path(__file__).with_name(name).read_bytes())
    replay_export._write(output/'candidate.json',candidate)
    replay_export._write(output/'base-contract.json',contract)
    replay_export._write(output/'private-splits.json',packet)
    manifest=_manifest(packet,header,entry);replay_export._write(output/'public-manifest.json',manifest)
    evaluation.assert_contract(contract);region.require(_allocator_hash()==header['allocator_sha256'],'Allocator source drift')
    wre=lab._record_wre(output,dict(kind='regional_private_split_reservation',allocation_id=packet['allocation_id'],
        candidate_digest=packet['candidate_digest'],ledger_entry_digest=entry['digest'],split_counts={p:2 for p in PHASES},
        stage_only=True,provider_calls=0,policy_selected=False,production_promotion=False))
    replay_export._write(output/'receipt.json',dict(status='STAGED_NOT_EXECUTABLE',manifest_digest=lab.digest(manifest),
        wre_observation=wre,provider_calls=0,policy_selected=False))


def allocate(ledger,output,candidate):
    ledger=_path(ledger);output=_path(output);candidate=region.validate_policy(candidate)
    region.require(ledger!=output and ledger not in output.parents and output not in ledger.parents,'Separate ledger and delivery trees required')
    if output.exists():raise FileExistsError('Private delivery must be new')
    lock=ledger/'allocator.lock';token=uuid.uuid4().hex
    with lock.open('x',encoding='ascii') as handle:handle.write(token)
    try:
        header,contract,entries,retired=_load(ledger)
        region.require(len(entries)<64,'Private allocation cap reached')
        region.require(not any(e['output_path']==str(output) for e in entries),'Delivery path already reserved; do not retry')
        packet=dict(version=VERSION,allocation_id=uuid.uuid4().hex,candidate_digest=lab.digest(candidate),
            evaluation_contract_digest=header['evaluation_contract_digest'],
            splits={p:['regional-sealed:'+header['ledger_id']+':'+secrets.token_hex(16) for _ in range(2)] for p in PHASES},
            execution_admitted=False,retention_admitted=False)
        _packet(packet,header)
        region.require(not retired.intersection(seed for phase in PHASES for seed in packet['splits'][phase]),'Retired seed collision')
        entry=dict(version=VERSION,index=len(entries)+1,ledger_id=header['ledger_id'],
            previous_digest=entries[-1]['digest'] if entries else None,output_path=str(output),private_packet=packet)
        entry['digest']=lab.digest(entry)
        # This durable reservation happens BEFORE any packet/summary delivery.
        replay_export._write(ledger/f'entry-{entry["index"]:03d}.json',entry)
        _deliver(output,packet,header,entry,candidate,contract)
        return copy.deepcopy(_manifest(packet,header,entry))
    finally:
        if lock.exists() and lock.read_text(encoding='ascii')==token:lock.unlink()


def verify_private(output,ledger):
    output=_path(output);ledger=_path(ledger)
    if (ledger/'allocator.lock').exists():raise ValueError('Allocation active; wait without overlap')
    header,contract,entries,_=_load(ledger)
    matches=[entry for entry in entries if entry['output_path']==str(output)]
    region.require(len(matches)==1,'Delivery reservation missing')
    entry=matches[0];packet=campaign._read_json(output/'private-splits.json',limit=16384)
    region.require(lab.digest(packet)==lab.digest(entry['private_packet']),'Private packet does not match retired reservation')
    candidate=region.validate_policy(campaign._read_json(output/'candidate.json',limit=16384))
    region.require(lab.digest(candidate)==packet['candidate_digest'],'Candidate binding mismatch')
    region.require(lab.digest(campaign._read_json(output/'base-contract.json',limit=65536))==lab.digest(contract),'Delivery contract drift')
    manifest=campaign._read_json(output/'public-manifest.json',limit=16384)
    region.require(lab.digest(manifest)==lab.digest(_manifest(packet,header,entry)),'Public manifest mismatch')
    receipt=campaign._read_json(output/'receipt.json',limit=16384)
    region.require(receipt['status']=='STAGED_NOT_EXECUTABLE' and receipt['manifest_digest']==lab.digest(manifest) and
        type(receipt.get('provider_calls')) is int and receipt['provider_calls']==0 and receipt.get('policy_selected') is False,'Delivery incomplete')
    expected={**contract['source_hashes'],'regional_splits.py':header['allocator_sha256']}
    for name,digest in expected.items():region.require(_sha(output/'source-snapshot'/name)==digest,'Split source snapshot mismatch')
    return copy.deepcopy(packet)


def public_summary(output,ledger):
    packet=verify_private(output,ledger)
    header,_,entries,_=_load(_path(ledger))
    entry=next(row for row in entries if row['output_path']==str(_path(output)))
    region.require(lab.digest(packet)==lab.digest(entry['private_packet']),'Reservation changed during summary')
    return copy.deepcopy(_manifest(packet,header,entry))
