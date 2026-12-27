"""Synthetic, socket-denied local staging regressions; no browser/provider startup."""
import asyncio
import base64
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import socket
import sqlite3
import sys
import types
from urllib.parse import quote

import pytest

from modules.platform_integration.social_media_orchestrator.src.wsp97_public_sanitizer import (
    PublicSanitizer, PublicPayloadRejected, canonical_url,
)
from modules.platform_integration.social_media_orchestrator.src.provenance_content_synthesizer import synthesize
from modules.platform_integration.social_media_orchestrator.src.publishing_rotation import (
    PublishingRotation, run_provenance_staging_cycle,
)

PUBLIC = 'https://example.org/source'
ON = {'REDDOG_PUBLISHING_ROTATION': 'true'}


@pytest.fixture(autouse=True)
def deny_network(monkeypatch):
    # Windows asyncio creates a private local control socket before the guard.
    loop = asyncio.new_event_loop()
    def denied(*args, **kwargs):
        raise AssertionError('network forbidden in synthetic staging tests')
    monkeypatch.setattr(socket.socket, 'connect', denied)
    monkeypatch.setattr(socket, 'create_connection', denied)
    monkeypatch.setattr(socket, 'getaddrinfo', denied)
    monkeypatch.delenv('REDDOG_PUBLISHING_ROTATION', raising=False)
    yield loop
    monkeypatch.undo()
    loop.close()


def packet():
    return dict(schema='provenance_packet.v1', item_id='synthetic-item', source_revision='fixture-v1',
        title='Synthetic documentary review', claims=[
            dict(label='VERIFIED_SOURCE', text='A fictional dated source exists.', citations=[PUBLIC]),
            dict(label='FOUNDER_OBSERVATION', text='A fictional founder offers an interpretation.', citations=[PUBLIC]),
            dict(label='UNRESOLVED', text='A fictional causal connection is unestablished.', citations=[PUBLIC])],
        monetary_qualifier='January monetary-system qualifier must remain separate.',
        rebuttal='July rebuttal credits the independently named author.',
        causality_boundary='Chronology alone does not establish causation.')


def safe():
    return PublicSanitizer([PUBLIC], private_identifiers=['private-fixture-record'])


def proof():
    return dict(resource='youtube_studio', owner='fixture-owner', observed_at=100000.0,
                p0=False, comments=False, scheduling=False, indexing=False)


def rotation(path, **overrides):
    kwargs = dict(job_provider=packet, activity_probe=proof, sanitizer=safe(), clock=lambda: 100000.0,
                  activity_owner='fixture-owner', destinations={'reddit': 'reddit:fixture', 'substack': 'substack:fixture'})
    kwargs.update(overrides)
    return PublishingRotation(path, **kwargs)


def rows(path):
    if not path.exists():
        return []
    with sqlite3.connect(path) as db:
        return db.execute('SELECT destination,content_sha256,state,provider_url,payload_json FROM publishing_rotation_ledger').fetchall()


@pytest.mark.parametrize('raw', [
    'https://docs.google.com/document/d/private-fixture-record/edit',
    'https://drive.google.com/open?id=private-fixture-record',
    'https://mail.google.com/mail/u/0/', 'person@example.org', '+1 202 555 0143',
    'skype:private-user', 'private-fixture-record', '1' + 'Z' * 35,
    'https://evil.example/redirect?to=https://example.org/source',
    '[safe](https://evil.example/)', '<a href="https://example.org/source">text</a>',
    '//evil.example/path', 'www.evil.example', 'data:text/plain,private',
    'https://example.org/source?next=https://docs.google.com/document/d/secret',
])
def test_private_and_unapproved_text_denied_without_echo(raw):
    for wrapped in (raw, {'metadata': {'caption': raw}}, {raw: 'metadata'}):
        with pytest.raises(PublicPayloadRejected) as error:
            safe().check(wrapped)
        assert raw not in str(error.value)


@pytest.mark.parametrize('encode', [
    lambda x: quote(x, safe=''), lambda x: quote(quote(x, safe=''), safe=''),
    lambda x: ''.join('&#%d;' % ord(c) for c in x),
    lambda x: ''.join(chr(92) + 'u%04x' % ord(c) for c in x),
    lambda x: base64.b64encode(x.encode()).decode(),
    lambda x: base64.b64encode(base64.b64encode(x.encode())).decode(),
])
def test_encoded_private_reference_denied(encode):
    with pytest.raises(PublicPayloadRejected):
        safe().check({'caption': encode('https://docs.google.com/document/d/private-fixture-record')})


@pytest.mark.parametrize('raw', ['person%40example.org', 'person%252540example.org',
    'a&#8203;@example.org', 'a%00@example.org', 'private%2Dfixture%2Drecord',
    'a' + chr(92) + 'u200b@example.org'])
def test_decoded_controls_and_contacts_denied(raw):
    with pytest.raises(PublicPayloadRejected):
        safe().check(raw)


@pytest.mark.parametrize('raw', ['http://example.org/source', 'https://user@example.org/source',
    'https://example.org:443/source', 'https://example.org/%73ource', 'https://docs.google.com/'])
def test_noncanonical_or_private_allowlist_denied(raw):
    with pytest.raises(PublicPayloadRejected):
        canonical_url(raw)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), {1: 'key'}, {'x': object()}, 'a' * 64001], ids=['nan', 'inf', 'nonstring-key', 'nonjson', 'oversize'])
def test_nonjson_and_unbounded_payload_denied(value):
    with pytest.raises(PublicPayloadRejected):
        safe().serialize(value)


def test_valid_allowlisted_links_and_hashes():
    value = {'body': '[Source](' + PUBLIC + ')', 'sha256': 'a' * 64}
    assert json.loads(safe().serialize(value)) == value
    assert canonical_url('HTTPS://EXAMPLE.ORG/source') == PUBLIC


def test_deterministic_complete_derivatives_and_digest():
    first = synthesize(packet(), safe())
    assert first == synthesize(deepcopy(packet()), safe())
    assert first['packet_sha256'] == hashlib.sha256(safe().serialize(packet()).encode()).hexdigest()
    for draft in first['drafts'].values():
        for label in ('VERIFIED_SOURCE', 'FOUNDER_OBSERVATION', 'UNRESOLVED'):
            assert label in draft['body']
        for key in ('monetary_qualifier', 'rebuttal', 'causality_boundary'):
            assert packet()[key] in draft['body']
    assert 'TL;DR' in first['drafts']['reddit']['body']
    assert first['editorial_approval'] == 'PENDING_012'


@pytest.mark.parametrize('key', ['monetary_qualifier', 'rebuttal', 'causality_boundary'])
def test_missing_boundary_denied(key):
    value = packet(); value[key] = ''
    with pytest.raises(ValueError):
        synthesize(value, safe())


@pytest.mark.parametrize('assertion', ['Trout wrote Ethereum', 'proven appropriation',
    'whole-team continuity', 'SmallPlanet was a shipped prototype'])
def test_unsupported_historical_assertions_denied(assertion):
    value = packet(); value['claims'][0]['text'] = assertion
    with pytest.raises(ValueError, match='unsupported_historical_assertion'):
        synthesize(value, safe())


def test_missing_class_or_extra_private_field_denied():
    value = packet(); value['claims'][2]['label'] = 'VERIFIED_SOURCE'
    with pytest.raises(ValueError):
        synthesize(value, safe())
    value = packet(); value['private_source_id'] = 'private-fixture-record'
    with pytest.raises(ValueError):
        synthesize(value, safe())


def test_off_and_missing_dependencies_have_zero_effect(tmp_path):
    def forbidden():
        raise AssertionError('dependency must remain untouched')
    path = tmp_path / 'ledger.db'
    r = rotation(path, job_provider=forbidden, activity_probe=forbidden)
    assert r.cycle(env={})['state'] == 'OFF'
    assert run_provenance_staging_cycle(env=ON)['state'] == 'HELD'
    assert run_provenance_staging_cycle(env={})['state'] == 'OFF'
    assert not path.exists()


@pytest.mark.parametrize('mutation', [dict(p0=True), dict(comments=True), dict(scheduling=True),
    dict(indexing=True), dict(observed_at=99994), dict(observed_at=100001),
    dict(resource='other_browser'), dict(owner='wrong-owner'), dict(p0=0),
    dict(observed_at=float('nan'))])
def test_busy_stale_wrong_resource_or_owner_holds_before_job(tmp_path, mutation):
    state = proof(); state.update(mutation)
    def forbidden():
        raise AssertionError('job cannot start')
    path = tmp_path / 'held.db'
    assert rotation(path, activity_probe=lambda: state, job_provider=forbidden).cycle(env=ON)['state'] == 'HELD'
    assert not path.exists()


@pytest.mark.parametrize('stop_after', [1, 2, 3, 4])
def test_priority_arrival_rolls_back_whole_local_bundle(tmp_path, stop_after):
    calls = 0
    def changing():
        nonlocal calls
        calls += 1
        state = proof(); state['p0'] = calls > stop_after
        return state
    path = tmp_path / 'preempt.db'
    assert rotation(path, activity_probe=changing).cycle(env=ON)['state'] == 'HELD'
    assert rows(path) == []


@pytest.mark.parametrize('mode', ['stop', 'cancel', 'timeout', 'unknown'])
def test_stop_cancel_timeout_unknown_hold(tmp_path, mode):
    path = tmp_path / 'control.db'
    clock = [100000.0]
    def job():
        if mode == 'timeout':
            clock[0] += 11
        return packet()
    r = rotation(path, job_provider=job, clock=lambda: clock[0],
                 activity_probe=(lambda: None) if mode == 'unknown' else proof)
    env = dict(ON, STOP_SOCIAL_AUTOMATION='true') if mode == 'stop' else ON
    assert r.cycle(env=env, cancelled=lambda: mode == 'cancel')['state'] == 'HELD'
    assert not path.exists()


def test_restart_replay_and_unknown_outcome_are_fenced(tmp_path):
    path = tmp_path / 'replay.db'
    r = rotation(path)
    first = r.cycle(env=ON)
    assert first['state'] == 'DRAFT_STAGED' and len(rows(path)) == 2
    retry = rotation(path).cycle(env=ON)
    assert all(row['replay'] for row in retry['staged'])
    original = rows(path)
    r.hold_unknown(original[0][0], original[0][1])
    retry = rotation(path).cycle(env=ON)
    assert retry['state'] == 'HELD'
    assert len(rows(path)) == 2 and all(row[3] is None for row in rows(path))
    assert sum(row[2] == 'HELD' for row in rows(path)) == 1


def test_concurrent_workers_one_receipt_per_destination_digest(tmp_path):
    path = tmp_path / 'concurrent.db'
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: rotation(path).cycle(env=ON), range(2)))
    assert len(rows(path)) == 2
    assert all(r['state'] == 'DRAFT_STAGED' for r in outcomes)
    assert sum(row['replay'] for r in outcomes for row in r['staged']) == 2


def test_cap_and_cooldown_hold_distinct_content(tmp_path):
    path = tmp_path / 'caps.db'
    assert rotation(path).cycle(env=ON)['state'] == 'DRAFT_STAGED'
    changed = packet(); changed['title'] += ' changed'
    held = rotation(path, job_provider=lambda: changed).cycle(env=ON)
    assert held['state'] == 'HELD' and len(rows(path)) == 2
    later = rotation(path, job_provider=lambda: changed, platform_cap=1, cooldown_seconds=3600,
        clock=lambda: 104000.0, activity_probe=lambda: dict(proof(), observed_at=104000.0)).cycle(env=ON)
    assert later['state'] == 'HELD' and len(rows(path)) == 2


def test_actual_resident_entrypoint_calls_only_injected_local_stage(monkeypatch, deny_network):
    from modules.platform_integration.social_media_orchestrator.scripts import launch
    from modules.platform_integration.social_media_orchestrator.src import publishing_rotation as module
    # Replace the old provider-capable module BEFORE its lazy import in run().
    fake = types.ModuleType('modules.platform_integration.social_media_orchestrator.src.video_social_announcer')
    order = []
    fake.dispatch_due_video_announcements = lambda: order.append('existing-announcements') or {}
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    dae = object.__new__(launch.SocialMediaDAE)  # no real mixin/provider initialization
    dae.cadence_minutes = 15; dae.active = False; dae._stop_event = None
    dae._trigger_available = False; dae._trigger_mixin = None; dae._provenance_rotation = None
    original = module.run_provenance_staging_cycle
    def stage(*args, **kwargs):
        order.append('local-stage')
        assert original(*args, **kwargs)['state'] == 'OFF'
        dae.stop()
    monkeypatch.setattr(module, 'run_provenance_staging_cycle', stage)
    deny_network.run_until_complete(asyncio.wait_for(dae.run(), timeout=1))
    assert order == ['existing-announcements', 'local-stage'] and not dae.active


@pytest.mark.parametrize('value', [
    base64.b64encode(b'person@example.org\n').decode(),
    base64.b64encode(b'person@example.org\x00').decode(),
    {'phone': 2025550143}, {'phone': 2025550143.0},
    r'C:\Users\fictional\private\notes.txt', r'\\private-host\notes',
    '[source](http:evil.example/test)', '[source](/private/notes)',
])
def test_independent_review_privacy_regressions(value):
    with pytest.raises(PublicPayloadRejected):
        safe().check(value)


@pytest.mark.parametrize('value', ['https://example.org:0/source', 'https://localhost/source',
    'https://127.0.0.1/source', 'https://[::1]/source'])
def test_independent_review_nonpublic_host_and_port(value):
    with pytest.raises(PublicPayloadRejected):
        PublicSanitizer([value])


@pytest.mark.parametrize('path', [':memory:', 'file::memory:', 'file:receipt.db', ''])
def test_ephemeral_or_uri_ledger_not_admitted(path):
    with pytest.raises(ValueError, match='durable_local_ledger_required'):
        rotation(path)


@pytest.mark.parametrize('effect', ['provider_draft', 'web_publication', 'subscriber_send'])
def test_forged_remote_effect_approval_is_not_an_input_route(effect):
    value = packet()
    value['approval'] = dict(destination='reddit:other', content_sha256='a' * 64,
        effect_type=effect, approval_revision='forged', provider_authorization=True)
    with pytest.raises(ValueError, match='invalid_provenance_packet'):
        synthesize(value, safe())
