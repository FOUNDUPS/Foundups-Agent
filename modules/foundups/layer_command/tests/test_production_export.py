"""Explicit public production projections, privacy and read-only source evidence."""
import copy
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from modules.foundups.layer_command.src import production_export as e,shared_economy as s


IDLE={'A':dict(unit=None,site=None),'B':dict(unit=None,site=None)}
def record():
    first={'A':dict(unit=dict(action='build',kind='scout'),site=dict(action='start',socket='A-annex-1')),
           'B':dict(unit=None,site=dict(action='start',socket='B-annex-1'))}
    return s.trace('shared-public-export-fixture',[first]+[IDLE]*7)


@pytest.mark.parametrize('perspective,teams',[('A',{'A'}),('B',{'B'}),('spectator',{'A','B'})])
def test_explicit_perspectives_are_allowlisted_detached_and_seed_free(perspective,teams):
    source=record();original=copy.deepcopy(source);bundle=e.project(source,perspective=perspective)
    assert bundle['version']==e.VERSION and bundle['source_format']==s.VERSION
    assert bundle['completed_phases']==8 and bundle['horizon']==72 and bundle['terminal'] is False
    assert bundle['auxiliary_capacity']=='HANDOFF_ONLY' and bundle['provenance']['input_sha256'] is None
    assert all(set(f['teams'])==teams and f['tick']==i for i,f in enumerate(bundle['frames']))
    allowed={'economy','base_level','unit_queue','sites','placements','ready_slots','ready_events'}
    for frame in bundle['frames']:
        for team,projection in frame['teams'].items():
            assert set(projection)==allowed
            assert all(j['team']==team for j in projection['sites']+projection['ready_events'])
            assert all(p['team']==team for p in projection['placements'].values())
    forbidden={'seed','orders','hashes','final','scores','winner','policy','policies','observation_version','private_packet','ledger_id','allocation_id'}
    def inspect(value):
        if type(value) is dict:
            assert not forbidden.intersection(value)
            for child in value.values():inspect(child)
        elif type(value) is list:
            for child in value:inspect(child)
    inspect(bundle);assert source['seed'] not in json.dumps(bundle)
    bundle['frames'][0]['teams'][next(iter(teams))]['economy']['available']=999
    assert source==original


def test_hidden_opponent_actions_and_seed_cannot_change_identical_own_view():
    source=record();changed=copy.deepcopy(source['orders'])
    changed[0]['B']=dict(unit=dict(action='build',kind='squad'),site=None)
    other=s.trace('shared-public-different-hidden-source',changed)
    assert source!=other
    assert e.project(source,perspective='A')==e.project(other,perspective='A')
    assert e.project(source,perspective='spectator')!=e.project(other,perspective='spectator')


def test_completion_frame_and_next_phase_ready_handoff_do_not_grant_capacity():
    bundle=e.project(record(),perspective='spectator')
    for tick,frame in enumerate(bundle['frames']):
        for team,projection in frame['teams'].items():
            assert projection['base_level']==1
            assert projection['ready_slots']==int(tick>=6)
            assert len(projection['ready_events'])==int(tick==6)
            if tick==6:assert projection['ready_events'][0]['available_from']==7
    a=bundle['frames'][3]['teams']['A'];assert a['economy']['spent']==6 and a['unit_queue']==[]
    assert bundle['frames'][6]['teams']['A']['economy']['spent']==30


@pytest.mark.parametrize('perspective',[None,'referee','both',True,0])
def test_unrecognized_or_implicit_perspective_rejects(perspective):
    with pytest.raises(ValueError):e.project(record(),perspective=perspective)


@pytest.mark.parametrize('seed',[17,'regional-sealed:never-export','shared-private-validation','shared-public-','shared-public-a/secret'])
def test_non_public_namespaces_reject_before_owner_replay(seed):
    source={'seed':seed}
    with patch.object(s,'verify',side_effect=AssertionError('must reject before private replay')):
        with pytest.raises(ValueError):e.project(source,perspective='spectator')


def test_export_pins_raw_input_and_sources_but_only_view_is_portable(tmp_path):
    source=tmp_path/'input.json';raw=json.dumps(record()).encode();source.write_bytes(raw)
    output=tmp_path/'out';bundle=e.export(source,output,perspective='A')
    assert json.loads((output/'replay.json').read_text())==bundle
    assert source.read_bytes()==raw==(output/'source-snapshot/input.json').read_bytes()
    contract=json.loads((output/'contract.json').read_text());receipt=json.loads((output/'receipt.json').read_text())
    assert contract['input_sha256']==e.hashlib.sha256(raw).hexdigest()
    assert receipt['view_digest']==e.lab.digest(bundle) and receipt['status']=='complete'
    assert receipt['provider_calls']==0 and receipt['policy_selected'] is False
    with pytest.raises(FileExistsError):e.export(source,output,perspective='A')


def test_invalid_replay_or_duplicate_keys_leave_no_output(tmp_path):
    source=tmp_path/'input.json';output=tmp_path/'out';bad=record();bad['hashes'][-1]='f'*64
    source.write_text(json.dumps(bad))
    with pytest.raises(ValueError):e.export(source,output,perspective='spectator')
    assert not output.exists()
    source.write_text('{"seed":"shared-public-a","seed":"shared-public-b"}')
    with pytest.raises(ValueError):e.export(source,output,perspective='A')
    assert not output.exists()
    source.write_text('{"x":1e999}')
    with pytest.raises(ValueError):e.export(source,output,perspective='A')
    assert not output.exists()


def test_source_drift_projection_limits_and_repo_path_reject_before_write(tmp_path):
    source=tmp_path/'input.json';source.write_text(json.dumps(record()));output=tmp_path/'out'
    with patch.object(e.view,'VIEW_LIMIT',1):
        with pytest.raises(ValueError,match='2MiB'):e.export(source,output,perspective='A')
    with patch.object(e.view,'INPUT_LIMIT',4):
        with pytest.raises(ValueError,match='8MiB'):e.export(source,output,perspective='A')
    original=e._source_bytes;calls=[]
    def drift():
        calls.append(1);value=original()
        if len(calls)>1:value['production_export.py']+=b'changed'
        return value
    with patch.object(e,'_source_bytes',side_effect=drift):
        with pytest.raises(ValueError,match='drift'):e.export(source,output,perspective='A')
    with pytest.raises(ValueError):e.export(source,e.view.ROOT/'forbidden-production-export',perspective='A')
    assert not output.exists()


def test_partial_export_is_preserved_without_retry(tmp_path):
    source=tmp_path/'input.json';source.write_text(json.dumps(record()));output=tmp_path/'out'
    with patch.object(e.lab,'_record_wre',side_effect=OSError('unknown research write')):
        with pytest.raises(OSError):e.export(source,output,perspective='spectator')
    assert output.exists() and not (output/'receipt.json').exists()
    before={str(p):p.read_bytes() for p in output.rglob('*') if p.is_file()}
    with pytest.raises(FileExistsError):e.export(source,output,perspective='spectator')
    assert before=={str(p):p.read_bytes() for p in output.rglob('*') if p.is_file()}


def test_empty_and_terminal_trace_clock_bounds():
    first=e.project(s.trace('shared-public-empty',[]),perspective='A')
    assert len(first['frames'])==1 and first['completed_phases']==0 and first['terminal'] is False
    last=e.project(s.trace('shared-public-terminal',[IDLE]*72),perspective='spectator')
    assert len(last['frames'])==73 and last['terminal'] is True and last['frames'][-1]['tick']==72
