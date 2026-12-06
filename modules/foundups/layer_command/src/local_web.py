"""Loopback PWA adapter over the existing referee, history and replay owners.

Public showcase matches never enter research selection or invoke a model.
The existing research worker remains the sole owner of policy improvement.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import threading
import time
from urllib.parse import unquote, urlsplit
import uuid

from . import arena, campaign, experiment as lab, replay_export, region

MODULE = Path(__file__).resolve().parents[1]
REPO = MODULE.parents[2]
DEFAULT_ROOT = Path('O:/AgentData/RSI/scratch/layer-command-autonomous-local-20261103')

class CoachSettingsError(ValueError):
    """The local coach form supplied an invalid setting."""


def coach_plan(settings):
    """Compile three bounded choices into the existing regional policy grammar."""
    sliders = ('production', 'aggression', 'risk')
    if (type(settings) is not dict or set(settings) != {'team', *sliders}
            or settings['team'] not in region.TEAMS
            or any(type(settings[key]) is not int or not 0 <= settings[key] <= 2 for key in sliders)):
        raise CoachSettingsError('Choose a team and three settings from 0 to 2.')
    build_orders = (
        ['drone_team', 'scout', 'screen', 'squad', 'battery', 'protected_scout'],
        region.DEFAULT['build_order'],
        ['squad', 'squad', 'scout', 'drone_team', 'screen', 'protected_scout'],
    )
    return region.validate_policy({
        **region.DEFAULT,
        'upgrade_tick': (14, 8, 4)[settings['production']],
        'build_order': build_orders[settings['aggression']],
        'reserve': (24, 14, 4)[settings['risk']],
    })


class ResearchFeed:
    def __init__(self, root):
        self.root = Path(root).resolve()
        if self.root == REPO or REPO in self.root.parents:
            raise ValueError('research data must remain outside the repository')

    def read(self):
        worker = campaign._read_json(self.root / 'worker-state.json')
        if worker.get('schema') != 'layer_command_local_worker_state.v1':
            raise ValueError('unsupported local worker state')
        for key in ('parent_history', 'parent_runtime'):
            if not Path(worker[key]).resolve().is_relative_to(self.root):
                raise ValueError('worker path leaves its owner root')
        config = arena.validate_config()
        history, _ = campaign._history(Path(worker['parent_history']), config, Path(worker['parent_runtime']))
        if history['source_contract'].get('local_only') is not True:
            raise ValueError('local policy history required')
        saved = campaign._read_json(Path(worker['parent_history']).parent / 'checkpoint.json')
        epoch = worker['next_epoch']
        if type(epoch) is not int or not 1 <= epoch <= 99999:
            raise ValueError('invalid epoch counter')
        active = self.root / f'campaign-epoch{epoch:03d}' / 'checkpoint.json'
        status = 'Scheduled research ready'
        if active.exists():
            saved = campaign.load_campaign(active.parent)
            status = 'Research needs attention' if saved['status'] == 'halted' else 'Research evaluating' if saved['status'] == 'ready' else 'Research verification pending'
        summary = dict(status=status, epoch=epoch, batches=len(saved['batches']),
                       calls=saved['calls_used'], games=saved['matches_completed'],
                       retained=sum(b.get('accepted') is True for b in saved['batches']),
                       model='Qwen3.5-4B · LM Studio', provider_cost_usd='0',
                       method='Strategy search · fixed model weights')
        return copy.deepcopy(history['incumbent']), summary


class Showcase:
    def __init__(self, root, feed=None, limit=64):
        if Path(root).resolve() == REPO or REPO in Path(root).resolve().parents or type(limit) is not int or not 1 <= limit <= 64:
            raise ValueError('bounded outside-repository showcase session required')
        self.feed = feed or ResearchFeed(root)
        self.root = Path(root).resolve() / 'web-sessions' / uuid.uuid4().hex
        self.sequence = 0
        self.limit = limit
        self.last = None
        self.spectator = None
        self.lock = threading.Lock()

    def next(self, perspective='A'):
        if perspective not in ('A', 'referee'):
            raise ValueError('unsupported showcase perspective')
        if not self.lock.acquire(blocking=False):
            raise BlockingIOError('A match is already being prepared.')
        try:
            if self.sequence >= self.limit:
                raise OverflowError('This session has completed 64 showcase matches. Restart the local app for another session.')
            policy, _ = self.feed.read()
            self.sequence += 1
            opponent = campaign._references()[(self.sequence - 1) % len(campaign._references())]
            seed = f'web-showcase:{self.root.name}:{self.sequence}'
            record = lab.play(seed, {'A': policy, 'B': opponent['policy']}, arena.validate_config(), deadline=time.monotonic() + 5)
            folder = self.root / f'match-{self.sequence:03d}'
            folder.mkdir(parents=True, exist_ok=False)
            replay_export._write(folder / 'source.json', record)
            view = replay_export.export(folder / 'source.json', folder / 'faction-a', 'A')
            spectator = replay_export.export(folder / 'source.json', folder / 'spectator', 'referee')
            self.last = dict(view=view, round=self.sequence, limit=self.limit,
                             opponent=opponent['id'], kind='PUBLIC_SHOWCASE',
                             research_selection=False, model_calls=0)
            self.spectator = {**self.last, 'view': spectator}
            return copy.deepcopy(self.spectator if perspective == 'referee' else self.last)
        finally:
            self.lock.release()


class RegionalShowcase:
    """Bounded public regional games; never enters the legacy research selector."""
    def __init__(self, root):
        root=Path(root).resolve()
        if root==REPO or REPO in root.parents:
            raise ValueError('regional traces must remain outside the repository')
        self.root=root/'regional-sessions'/uuid.uuid4().hex
        self.sequence=0;self.last=None;self.views={};self.lock=threading.Lock()
        self.sources={p.name:p.read_bytes() for p in (Path(region.__file__),Path(arena.__file__),Path(__file__))}
        self.policies={t:region.validate_policy(region.DEFAULT) for t in arena.TEAMS}
        self.policy_source='SCRIPTED_REFERENCE'
        packet=root/'regional-policy.json'
        if packet.exists():
            value=campaign._read_json(packet,limit=16384)
            if (value.get('schema')!='layer_command_regional_policy.v1' or
                value.get('region_sha256')!=hashlib.sha256(Path(region.__file__).read_bytes()).hexdigest() or
                value.get('policy_source')!='LOCAL_QWEN_CANDIDATES' or set(value.get('policies',{}))!=set(arena.TEAMS)):
                raise ValueError('regional policy qualification is stale')
            self.policies={t:region.validate_policy(value['policies'][t]) for t in arena.TEAMS}
            self.policy_source=value['policy_source']

    def next(self, *, coach=None):
        policies = self.policies
        policy_source = self.policy_source
        if coach is not None:
            plan = coach_plan(coach)
            policies = {**self.policies, coach['team']: plan}
            policy_source = 'HUMAN_COACHED_PLAN'
        if not self.lock.acquire(blocking=False):raise BlockingIOError('A regional match is already being prepared.')
        try:
            if self.sequence>=16:raise OverflowError('This local session completed 16 regional matches. Restart the app for another session.')
            owners=(Path(region.__file__),Path(arena.__file__),Path(__file__))
            if any(p.read_bytes()!=self.sources[p.name] for p in owners):raise ValueError('Restart the local app after a regional source change.')
            number=self.sequence+1
            source,view=region.play(f'regional-showcase:{self.root.name}:{number}',policies)
            views=region._projections(source,(*arena.TEAMS,'regional_spectator'))
            if any(p.read_bytes()!=self.sources[p.name] for p in owners):raise ValueError('Regional source drift during replay.')
            for v in views.values():v['policy_source']=policy_source
            view=views['A']
            folder=self.root/f'match-{number:03d}';folder.mkdir(parents=True,exist_ok=False)
            snapshot=folder/'source-snapshot';snapshot.mkdir()
            hashes={}
            for name,raw in self.sources.items():
                (snapshot/name).write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
            replay_export._write(folder/'source.json',source);replay_export._write(folder/'view.json',view)
            for p,v in views.items():replay_export._write(folder/f'view-{p}.json',v)
            receipt=dict(kind='verified_public_regional_showcase',source_hashes=hashes,source_digest=lab.digest(source),view_digest=lab.digest(view),model_calls=0,policy_selected=False,production_promotion=False)
            if coach is not None:
                receipt['coach_settings'] = copy.deepcopy(coach)
            receipt['wre_observation']=lab._record_wre(folder,receipt)
            replay_export._write(folder/'receipt.json',receipt)
            self.sequence=number
            self.views={p:dict(view=v,round=number,limit=16,kind='REGIONAL_PUBLIC_SHOWCASE',model_calls=0,research_selection=False) for p,v in views.items()}
            self.last=dict(view=view,round=number,limit=16,kind='REGIONAL_PUBLIC_SHOWCASE',model_calls=0,research_selection=False)
            return copy.deepcopy(self.last)
        finally:self.lock.release()


def _assets():
    files = {}
    for path in (MODULE / 'frontend').rglob('*'):
        if path.is_file() and path.resolve().is_relative_to((MODULE / 'frontend').resolve()):
            url = '/' + path.relative_to(MODULE).as_posix()
            files[url] = path
            if path.name == 'index.html':
                files[url.removesuffix('index.html')] = path
    for name in ('map_demo.mjs', 'replay_view.mjs'):
        files['/src/' + name] = MODULE / 'src' / name
    return files


def build_server(root=DEFAULT_ROOT, port=8768, *, session=None, regional_root=None, regional_coach=False):
    showcase = session or Showcase(root)
    regional = RegionalShowcase(regional_root if regional_root is not None else root)
    assets = _assets()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def allowed(self, mutate=False):
            host = self.headers.get('Host', '')
            allowed = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
            return host in allowed and (not mutate or self.headers.get('Origin') == 'http://' + host)

        def reply(self, status, data, mime='application/json; charset=utf-8'):
            raw = json.dumps(data, allow_nan=False).encode() if not isinstance(data, bytes) else data
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if not self.allowed():
                return self.reply(403, dict(error='Use the local app address.'))
            path = unquote(urlsplit(self.path).path)
            if path == '/':
                self.send_response(302)
                self.send_header('Location', '/frontend/region/')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            try:
                if path == '/api/status':
                    if regional_coach:
                        return self.reply(200, {'regional_coach': True})
                    _, status = showcase.feed.read()
                    return self.reply(200, status)
                if path == '/api/showcase':
                    return self.reply(200, showcase.last) if showcase.last else self.reply(404, dict(error='No local match yet.'))
                if path == '/api/spectator':
                    return self.reply(200, showcase.spectator) if showcase.spectator else self.reply(404, dict(error='No local match yet.'))
                if path == '/api/region':
                    return self.reply(200, regional.last) if regional.last else self.reply(404, dict(error='No regional match yet.'))
                if path in ('/api/region/A','/api/region/B','/api/region/regional_spectator'):
                    packet=regional.views.get(path.rsplit('/',1)[1])
                    return self.reply(200,packet) if packet else self.reply(404,dict(error='No regional match yet.'))
                if path in assets:
                    file = assets[path]
                    mime = 'text/javascript' if file.suffix == '.mjs' else 'application/manifest+json' if file.suffix == '.webmanifest' else mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
                    return self.reply(200, file.read_bytes(), mime)
                return self.reply(404, dict(error='Not found.'))
            except (ValueError, OSError, KeyError, TypeError):
                return self.reply(503, dict(error='Verified local research history is unavailable.'))

        def do_POST(self):
            try:
                length = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                return self.reply(400, dict(error='Invalid request length.'))
            # Drain small rejected requests too: closing with unread body bytes
            # can reset the connection before Windows clients receive the denial.
            self.connection.settimeout(5)
            try:
                raw = self.rfile.read(min(max(length, 0), 4096))
            except OSError:
                return self.reply(400, dict(error='Incomplete request body.'))
            if not self.allowed(mutate=True):
                return self.reply(403, dict(error='Open controls from the local app.'))
            if self.path not in ('/api/next', '/api/spectator/next', '/api/region/next'):
                return self.reply(404, dict(error='Not found.'))
            try:
                if not 0 < length <= 64 or self.headers.get('Content-Type') != 'application/json' or self.headers.get('Transfer-Encoding'):
                    return self.reply(400, dict(error='Expected a small JSON request.'))
                payload = json.loads(raw)
                if self.path == '/api/region/next' and regional_coach and payload != {}:
                    if type(payload) is not dict:
                        raise CoachSettingsError('Expected a coach settings object.')
                    return self.reply(200, regional.next(coach=payload))
                if payload != {}:
                    return self.reply(400, dict(error='Match parameters are owned by the referee.'))
                if self.path=='/api/region/next':return self.reply(200,regional.next())
                return self.reply(200, showcase.next('referee' if self.path == '/api/spectator/next' else 'A'))
            except CoachSettingsError as exc:
                return self.reply(400, dict(error=str(exc)))
            except (BlockingIOError, OverflowError) as exc:
                return self.reply(409, dict(error=str(exc)))
            except (ValueError, OSError, KeyError, TypeError, TimeoutError):
                return self.reply(503, dict(error='Match preparation failed. Existing research is unchanged.'))

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.daemon_threads = True
    server.showcase = showcase
    server.regional = regional
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--port', type=int, default=8768)
    parser.add_argument('--regional-root', type=Path, help='Separate current-ruleset public sessions from preserved legacy worker/policy packets')
    parser.add_argument('--regional-coach', action='store_true', help='Enable explicit coach settings in the local regional viewer')
    args = parser.parse_args(argv)
    if args.regional_coach and args.regional_root is None:
        parser.error('--regional-coach requires a separate --regional-root')
    server = build_server(args.worker_root, args.port, regional_root=args.regional_root, regional_coach=args.regional_coach)
    if not args.regional_coach:
        server.showcase.next()
    server.regional.next()
    print(f'Layer Command: http://127.0.0.1:{server.server_port}/frontend/region/', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
