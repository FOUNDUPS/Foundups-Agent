"""Private phase use is once-only, paired, source-bound and never retention."""
import copy
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from modules.foundups.layer_command.src import regional_phase as p, regional_splits as s
from modules.foundups.layer_command.src import regional_evaluation as e, region


def staged(tmp_path, candidate=None):
    ledger=tmp_path/'ledger';output=tmp_path/'candidate'
    s.create_ledger(ledger,e.contract('phase-fixture'))
    s.allocate(ledger,output,candidate or region.DEFAULT)
    return output,ledger


def test_real_tie_is_verified_not_retained_and_cannot_open_test(tmp_path):
    output,ledger=staged(tmp_path)
    summary=p.consume_phase(output,ledger,'validation')
    assert summary['matches']==16 and summary['policy_retained'] is False
    assert summary==p.verify_phase(output,ledger,'validation')
    use,intent,packet,_,_=p._binding(output,ledger,'validation')
    report=json.loads((use/'report.json').read_text())
    assert report['gain']==0 and report['gate_passed'] is False
    assert len(report['candidate']['rows'])==len(report['control']['rows'])==8
    assert not any(seed in json.dumps(summary) for values in packet['splits'].values() for seed in values)
    before={str(f):f.read_bytes() for f in ledger.rglob('*') if f.is_file()}
    with patch.object(e,'_evaluate',side_effect=AssertionError('must not generate more games')):
        assert p.consume_phase(output,ledger,'validation')==summary
        with pytest.raises(ValueError,match='gate'):p.consume_phase(output,ledger,'test')
    assert before=={str(f):f.read_bytes() for f in ledger.rglob('*') if f.is_file()}


def test_intent_precedes_effect_and_interruption_cannot_retry(tmp_path):
    output,ledger=staged(tmp_path)
    use,intent,*_=p._binding(output,ledger,'validation')
    def fail(*args):
        assert json.loads((use/'intent.json').read_text())==intent
        assert (ledger/'phase-use.lock').is_file()
        raise OSError('unknown effect')
    with patch.object(e,'_evaluate',side_effect=fail) as effect:
        with pytest.raises(OSError):p.consume_phase(output,ledger,'validation')
        with pytest.raises(ValueError,match='incomplete'):p.consume_phase(output,ledger,'validation')
        assert effect.call_count==1
    assert use.is_dir() and not (use/'receipt.json').exists()
    assert not (ledger/'phase-use.lock').exists()
    with pytest.raises(ValueError):p.consume_phase(output,ledger,'test')
    assert len(s._load(ledger)[3])==4


def test_active_allocator_or_phase_lock_is_preserved(tmp_path):
    output,ledger=staged(tmp_path)
    for filename in ('phase-use.lock','allocator.lock'):
        path=ledger/filename;path.write_text('other-owner')
        with pytest.raises((ValueError,FileExistsError)):p.consume_phase(output,ledger,'validation')
        assert path.read_text()=='other-owner'
        path.unlink()
    with pytest.raises(ValueError):p.consume_phase(output,ledger,'development')
    assert not list(ledger.glob('use-*'))


@pytest.mark.parametrize('gain,a,b,passed',[(.25,.75,.5,True),(0,.5,.5,False),(-.25,.5,.5,False),(.25,.25,1,False)])
def test_fixed_decision_requires_positive_gain_and_no_side_regression(gain,a,b,passed):
    control=dict(side_fitness={'A':.5,'B':.5})
    candidate=dict(side_fitness={'A':a,'B':b})
    with patch.object(p.lab,'paired_gain',return_value=gain):
        assert p._report({'phase':'validation'},control,candidate)['gate_passed'] is passed


def test_test_requires_verified_validation_before_claim_or_games(tmp_path):
    output,ledger=staged(tmp_path)
    with patch.object(e,'_evaluate',side_effect=AssertionError('must not play')):
        with pytest.raises(ValueError,match='incomplete'):p.consume_phase(output,ledger,'test')
    assert not list(ledger.glob('use-*'))


def test_positive_validation_test_pair_and_tamper_rejection(tmp_path):
    candidate={**copy.deepcopy(region.DEFAULT),'build_order':['squad','squad','squad','screen','armor','battery'],
               'upgrade_tick':4,'reserve':15}
    output,ledger=staged(tmp_path,candidate)
    p.consume_phase(output,ledger,'validation')
    assert p._verified(output,ledger,'validation')['gate_passed']
    summary=p.consume_phase(output,ledger,'test')
    assert summary['phase']=='test' and summary['policy_retained'] is False
    assert len(s._load(ledger)[3])==4
    use,intent,*_=p._binding(output,ledger,'test')
    original=(use/'report.json').read_bytes()
    report=json.loads(original);report['policy_retained']=True
    (use/'report.json').write_text(json.dumps(report))
    with pytest.raises(ValueError,match='report'):p.verify_phase(output,ledger,'test')
    (use/'report.json').write_bytes(original)
    bad=copy.deepcopy(intent);bad['decision']='always pass'
    (use/'intent.json').write_text(json.dumps(bad))
    with pytest.raises(ValueError,match='binding'):p.verify_phase(output,ledger,'test')
    (use/'intent.json').write_text(json.dumps(intent))
    assert p.verify_phase(output,ledger,'test')==summary
    validation_use,*_=p._binding(output,ledger,'validation')
    original_validation=(validation_use/'report.json').read_bytes()
    invalid=json.loads(original_validation);invalid['gate_passed']=False
    (validation_use/'report.json').write_text(json.dumps(invalid))
    with pytest.raises(ValueError,match='report'):p.verify_phase(output,ledger,'test')
    (validation_use/'report.json').write_bytes(original_validation)


def test_foreign_incomplete_canonical_use_never_overwritten(tmp_path):
    output,ledger=staged(tmp_path)
    use,*_=p._binding(output,ledger,'validation');use.mkdir();marker=use/'unknown.pending';marker.write_text('keep')
    with patch.object(e,'_evaluate',side_effect=AssertionError('must not play')):
        with pytest.raises(ValueError,match='incomplete'):p.consume_phase(output,ledger,'validation')
    assert marker.read_text()=='keep'
