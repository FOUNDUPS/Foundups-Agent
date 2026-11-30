"""Private reservations are retired before exposure, never execution authority."""
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from modules.foundups.layer_command.src import regional_splits as s,regional_evaluation as e,region


def setup(tmp_path):
    ledger=tmp_path/'ledger';s.create_ledger(ledger,e.contract('split-fixture'));return ledger


def test_two_allocations_are_disjoint_bound_and_public_summary_has_no_ids(tmp_path):
    ledger=setup(tmp_path);all_ids=set()
    for i in range(2):
        output=tmp_path/f'candidate-{i}';summary=s.allocate(ledger,output,region.DEFAULT)
        packet=s.verify_private(output,ledger)
        ids={x for values in packet['splits'].values() for x in values}
        assert len(ids)==4 and not ids.intersection(all_ids);all_ids.update(ids)
        assert summary==s.public_summary(output,ledger)
        assert not any(seed in json.dumps(summary) for seed in ids)
        assert summary['execution_admitted'] is False and summary['retention_admitted'] is False
        packet['splits']['validation'].clear();assert len(s.verify_private(output,ledger)['splits']['validation'])==2
    assert len(s._load(ledger)[3])==8
    with pytest.raises(FileExistsError):s.create_ledger(ledger,e.contract('split-fixture'))


def test_existing_lock_and_unknown_pending_are_preserved(tmp_path):
    ledger=setup(tmp_path);lock=ledger/'allocator.lock';lock.write_text('other-owner')
    with pytest.raises(FileExistsError):s.allocate(ledger,tmp_path/'out',region.DEFAULT)
    assert lock.read_text()=='other-owner'
    lock.unlink();pending=ledger/'entry-001.json.pending';pending.write_text('unknown')
    with pytest.raises(ValueError,match='pending'):s.allocate(ledger,tmp_path/'out',region.DEFAULT)
    assert pending.read_text()=='unknown' and not (tmp_path/'out').exists()


def test_delivery_failure_burns_ids_and_same_path_cannot_retry(tmp_path):
    ledger=setup(tmp_path);output=tmp_path/'failed'
    with patch.object(s,'_deliver',side_effect=OSError('delivery failed')):
        with pytest.raises(OSError):s.allocate(ledger,output,region.DEFAULT)
    retired=set(s._load(ledger)[3]);assert len(retired)==4 and not output.exists()
    with pytest.raises(ValueError,match='already reserved'):s.allocate(ledger,output,region.DEFAULT)
    assert s._load(ledger)[3]==retired
    s.allocate(ledger,tmp_path/'next',region.DEFAULT);assert len(s._load(ledger)[3])==8


@pytest.mark.parametrize('file,change',[
    ('private-splits.json',lambda v:v.update(execution_admitted=True)),
    ('candidate.json',lambda v:v.update(reserve=30)),
    ('public-manifest.json',lambda v:v.update(retention_admitted=True)),
    ('receipt.json',lambda v:v.update(policy_selected=True)),
    ('base-contract.json',lambda v:v.update(max_games=999))])
def test_tampered_delivery_is_rejected(tmp_path,file,change):
    ledger=setup(tmp_path);out=tmp_path/'out';s.allocate(ledger,out,region.DEFAULT)
    path=out/file;value=json.loads(path.read_text());change(value);path.write_text(json.dumps(value))
    with pytest.raises(ValueError):s.verify_private(out,ledger)


def test_repeated_random_ids_refuse_before_reservation(tmp_path):
    ledger=setup(tmp_path)
    with patch.object(s.secrets,'token_hex',return_value='a'*32):
        with pytest.raises(ValueError,match='overlap'):s.allocate(ledger,tmp_path/'out',region.DEFAULT)
    assert s._load(ledger)[3]==set() and not (tmp_path/'out').exists()


def test_invalid_candidate_path_and_source_contract_refuse_before_writes(tmp_path):
    ledger=setup(tmp_path)
    with pytest.raises(ValueError):s.allocate(ledger,tmp_path/'bad',{**region.DEFAULT,'reserve':True})
    with pytest.raises(ValueError):s.allocate(ledger,ledger/'bad',region.DEFAULT)
    with pytest.raises(ValueError):s.create_ledger(s.REPO/'forbidden-private-ledger',e.contract('scope'))
    assert not list(ledger.glob('entry-*.json'))


def test_broken_chain_and_source_snapshot_are_detected(tmp_path):
    ledger=setup(tmp_path);out=tmp_path/'out';s.allocate(ledger,out,region.DEFAULT)
    (out/'source-snapshot/regional_splits.py').write_text('changed')
    with pytest.raises(ValueError,match='snapshot'):s.verify_private(out,ledger)
    row=ledger/'entry-001.json';value=json.loads(row.read_text());value['previous_digest']='bad';row.write_text(json.dumps(value))
    with pytest.raises(ValueError,match='chain'):s.allocate(ledger,tmp_path/'next',region.DEFAULT)


def test_public_summary_does_not_reread_untrusted_manifest_after_verification(tmp_path):
    ledger=setup(tmp_path);out=tmp_path/'out';s.allocate(ledger,out,region.DEFAULT)
    original=s.campaign._read_json;reads=[]
    def altered(path,**kwargs):
        if Path(path).name=='public-manifest.json':
            reads.append(str(path))
            if len(reads)>1:return {'private_seed_injection':'must-never-reach-public'}
        return original(path,**kwargs)
    with patch.object(s.campaign,'_read_json',side_effect=altered):
        summary=s.public_summary(out,ledger)
    assert len(reads)==1 and 'private_seed_injection' not in summary


def test_exhausted_ledger_does_not_extend_or_reuse_failed_reservations(tmp_path):
    ledger=setup(tmp_path)
    with patch.object(s,'_deliver',side_effect=OSError('known failed delivery')):
        for i in range(64):
            with pytest.raises(OSError):s.allocate(ledger,tmp_path/f'failed-{i}',region.DEFAULT)
        with pytest.raises(ValueError,match='cap'):s.allocate(ledger,tmp_path/'sixty-five',region.DEFAULT)
    assert len(s._load(ledger)[3])==256
