"""Local PWA adapter: real referee/projection; no model or provider calls."""
import copy
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import threading
from unittest.mock import patch

import pytest
from modules.foundups.layer_command.src import arena, experiment as lab, local_web as web


class Feed:
    def read(self):
        return copy.deepcopy(lab.INITIAL), {'status':'Scheduled research ready','games':768}


def test_showcase_uses_referee_and_single_perspective_without_research_mutation(tmp_path):
    sentinel=tmp_path/'worker-state.json';sentinel.write_text('{"untouched":true}')
    session=web.Showcase(tmp_path,Feed(),limit=2)
    for index in range(1,3):
        packet=session.next();assert packet['round']==index and packet['model_calls']==0
        assert not packet['research_selection'] and packet['view']['perspective']=='A'
        source=json.loads((session.root/f'match-{index:03d}/source.json').read_text())
        assert lab.verify_replay(source) and source['seed'].startswith('web-showcase:')
        state=arena.reset(source['seed'],source['config'])
        for number,frame in enumerate(packet['view']['frames']):
            obs=arena.observe(state,'A')
            assert frame['units']==obs['own_units']+obs['enemies']
            assert not {'seed','policies','orders','audit'} & frame.keys()
            if number<len(source['orders']):state=arena.step(state,source['orders'][number])
        assert packet['view']['provenance']['input_sha256'] is None
        both=session.spectator['view']
        assert both['perspective']=='referee' and len(both['provenance']['input_sha256'])==64
        assert {u['team'] for u in both['frames'][0]['units']}=={'A','B'}
        assert len(both['frames'][0]['units'])==8
        state=arena.reset(source['seed'],source['config'])
        for number,frame in enumerate(both['frames']):
            assert [(u['id'],u['hp'],u['x'],u['y']) for u in frame['units']]==[(u['id'],u['hp'],u['x'],u['y']) for u in state['units']]
            if number<len(source['orders']):state=arena.step(state,source['orders'][number])
    with pytest.raises(OverflowError):session.next()
    assert sentinel.read_text()=='{"untouched":true}'
    assert not list(tmp_path.rglob('native-budget.json'))


def test_failed_history_cannot_create_a_showcase(tmp_path):
    for limit in (True,0,65):
        with pytest.raises(ValueError):web.Showcase(tmp_path,Feed(),limit=limit)
    with pytest.raises(ValueError):web.Showcase(web.REPO,Feed())
    class Unavailable:
        def read(self):raise ValueError('unverified history')
    session=web.Showcase(tmp_path,Unavailable())
    with pytest.raises(ValueError):session.next()
    assert session.sequence==0 and not session.root.exists()


def test_feed_refuses_escaped_history_before_owner_entry(tmp_path):
    (tmp_path/'worker-state.json').write_text(json.dumps(dict(schema='layer_command_local_worker_state.v1',parent_history=str(tmp_path.parent/'elsewhere'),parent_runtime=str(tmp_path/'runtime'))))
    with patch.object(web.campaign,'_history') as owner:
        with pytest.raises(ValueError,match='leaves'):web.ResearchFeed(tmp_path).read()
        owner.assert_not_called()
    with pytest.raises(ValueError):web.ResearchFeed(web.REPO)


def test_http_controls_are_local_bounded_and_do_not_serve_research_files(tmp_path):
    session=web.Showcase(tmp_path,Feed(),limit=2);session.next()
    server=web.build_server(tmp_path,0,session=session)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    host=f'127.0.0.1:{server.server_port}'
    def request(path,method='GET',body=None,headers=None):
        conn=HTTPConnection('127.0.0.1',server.server_port,timeout=10)
        conn.request(method,path,body=body,headers=headers or {})
        response=conn.getresponse();raw=response.read();result=(response.status,dict(response.getheaders()),raw);conn.close();return result
    try:
        status,headers,raw=request('/api/status');assert status==200 and json.loads(raw)['games']==768
        assert headers['Cache-Control']=='no-store' and 'Access-Control-Allow-Origin' not in headers
        for path in ('/.env','/src/local_web.py','/../worker-state.json','/frontend/%2e%2e/worker-state.json'):
            assert request(path)[0]==404
        assert request('/api/status',headers={'Host':'attacker.invalid'})[0]==403
        assert json.loads(request('/api/spectator')[2])['view']['perspective']=='referee'
        assert json.loads(request('/api/showcase')[2])['view']['perspective']=='A'
        for origin in (None,'null','https://attacker.invalid'):
            h={'Content-Type':'application/json'}
            if origin:h['Origin']=origin
            for path in ('/api/next','/api/spectator/next','/api/region/next'):
                assert request(path,'POST','{}',h)[0]==403
        good={'Origin':'http://'+host,'Content-Type':'application/json'}
        coach={'team':'A','production':1,'aggression':1,'risk':1}
        assert request('/api/region/next','POST',json.dumps(coach),good)[0]==400
        for body in ('null','[]','{"seed":7}','x'*65):assert request('/api/next','POST',body,good)[0]==400
        assert session.sequence==1
        created=request('/api/spectator/next','POST','{}',good)
        assert created[0]==200 and json.loads(created[2])['view']['perspective']=='referee'
        assert json.loads(request('/api/showcase')[2])['view']['perspective']=='A'
        assert request('/api/next','POST','{}',good)[0]==409
        assert request('/frontend/replay/?live=1')[0]==200
        assert request('/frontend/replay/local.mjs')[1]['Content-Type']=='text/javascript'
        assert request('/frontend/replay/manifest.webmanifest')[1]['Content-Type']=='application/manifest+json'
        assert request('/frontend/game/')[0]==200
        assert request('/')[1]['Location']=='/frontend/region/'
        regional=request('/api/region/next','POST','{}',good)
        assert regional[0]==200 and json.loads(regional[2])['view']['perspective']=='A'
        for perspective in ('A','B','regional_spectator'):
            projected=json.loads(request('/api/region/'+perspective)[2])['view']
            assert projected['perspective']==perspective
            expected={'A','B'} if perspective=='regional_spectator' else {perspective}
            assert set(projected['frames'][0]['economy'])==expected
        assert json.loads(request('/api/region')[2])['model_calls']==0
        assert request('/frontend/region/')[0]==200
    finally:server.shutdown();server.server_close();thread.join(timeout=5)


def test_regional_source_drift_and_session_cap_refuse_before_output(tmp_path):
    session=web.RegionalShowcase(tmp_path)
    session.sources['region.py']=b'drift'
    with pytest.raises(ValueError,match='source change'):session.next()
    assert not session.root.exists()
    session=web.RegionalShowcase(tmp_path);session.sequence=16
    with pytest.raises(OverflowError):session.next()
    assert not session.root.exists()


def test_coach_submission_compiles_one_team_plan_and_preserves_view_scope(tmp_path):
    session = web.Showcase(tmp_path, Feed())
    server = web.build_server(tmp_path, 0, session=session, regional_coach=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f'http://127.0.0.1:{server.server_port}'

    def request(path, payload=None, request_origin=origin):
        conn = HTTPConnection('127.0.0.1', server.server_port, timeout=20)
        try:
            headers = {'Origin': request_origin, 'Content-Type': 'application/json'}
            conn.request('GET' if payload is None else 'POST', path,
                         body=None if payload is None else json.dumps(payload), headers=headers)
            result = conn.getresponse()
            return result.status, json.loads(result.read())
        finally:
            conn.close()

    settings = {'team': 'B', 'production': 2, 'aggression': 2, 'risk': 0}
    try:
        assert request('/api/status')[1]['regional_coach'] is True
        assert request('/api/region/next', settings, 'http://other.invalid')[0] == 403
        assert request('/api/region/next', {**settings, 'risk': True})[0] == 400
        assert request('/api/region/next', {**settings, 'seed': 1})[0] == 400
        assert server.regional.sequence == 0
        status, packet = request('/api/region/next', settings)
        assert status == 200 and packet['model_calls'] == 0
        assert packet['view']['policy_source'] == 'HUMAN_COACHED_PLAN'
        orange = request('/api/region/B')[1]
        assert orange['round'] == packet['round'] == 1
        assert set(orange['view']['frames'][0]['factories']) == {'B'}
        source = json.loads((server.regional.root / 'match-001' / 'source.json').read_text(encoding='utf-8'))
        assert source['policies']['A'] == web.region.DEFAULT
        assert source['policies']['B']['upgrade_tick'] == 4
        assert source['policies']['B']['build_order'][0] == 'squad'
        assert source['policies']['B']['reserve'] == 24
        assert source['orders'][0]['B']['production'] == {'action': 'build', 'kind': 'squad'}
        assert server.regional.policies['B'] == web.region.DEFAULT
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_regional_local_policy_qualification_is_source_bound(tmp_path):
    packet=dict(schema='layer_command_regional_policy.v1',region_sha256='0'*64,policy_source='LOCAL_QWEN_CANDIDATES',policies={t:copy.deepcopy(web.region.DEFAULT) for t in ('A','B')})
    path=tmp_path/'regional-policy.json';path.write_text(json.dumps(packet))
    with pytest.raises(ValueError,match='qualification'):web.RegionalShowcase(tmp_path)
    packet['region_sha256']=hashlib.sha256(Path(web.region.__file__).read_bytes()).hexdigest();path.write_text(json.dumps(packet))
    session=web.RegionalShowcase(tmp_path);assert session.policy_source=='LOCAL_QWEN_CANDIDATES'
    assert session.policies==packet['policies']
    packet['policies']['B']['reserve']=True;path.write_text(json.dumps(packet))
    with pytest.raises(ValueError):web.RegionalShowcase(tmp_path)
