"""Local-only provenance staging on the existing SocialMediaDAE cadence.

No provider transport exists here. Environment flags cannot enable publication.
Activity proof and source jobs are explicit owner-injected dependencies; absent
dependencies fail closed. Ledger transitions are not authority grants.
"""
from __future__ import annotations
import hashlib
import math
import os
from pathlib import Path
import re
import sqlite3
from .provenance_content_synthesizer import synthesize

def _on(value):
    return str(value).lower() in ('1', 'true', 'yes', 'on')

def _idle(probe, now, owner):
    try:
        s = probe()
        return (type(s) is dict and set(s) == {'resource', 'owner', 'observed_at', 'p0', 'comments', 'scheduling', 'indexing'}
                and s['resource'] == 'youtube_studio' and s['owner'] == owner
                and type(now) in (float, int) and math.isfinite(now)
                and type(s['observed_at']) in (float, int)
                and 0 <= now - s['observed_at'] <= 5
                and all(s[k] is False for k in ('p0', 'comments', 'scheduling', 'indexing')))
    except Exception:
        return False

class PublishingRotation:
    def __init__(self, ledger_path, *, job_provider, activity_probe, sanitizer,
                 destinations, clock, activity_owner, platform_cap=2, cooldown_seconds=86400):
        if (not isinstance(activity_owner, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}', activity_owner)
                or not isinstance(destinations, dict) or set(destinations) != {'reddit', 'substack'}
                or any(not re.fullmatch(r'(?:reddit|substack):[A-Za-z0-9_./-]{1,96}', d)
                       or not d.startswith(p + ':') for p, d in destinations.items())
                or type(platform_cap) is not int or not 1 <= platform_cap <= 3
                or type(cooldown_seconds) is not int or cooldown_seconds < 3600):
            raise ValueError('invalid_rotation_scope')
        if not ledger_path or str(ledger_path) == ':memory:' or str(ledger_path).lower().startswith('file:'):
            raise ValueError('durable_local_ledger_required')
        self.path, self.jobs, self.probe = Path(ledger_path), job_provider, activity_probe
        self.sanitizer, self.destinations, self.clock = sanitizer, dict(destinations), clock
        self.cap, self.cooldown = platform_cap, cooldown_seconds
        self.activity_owner = activity_owner

    def cycle(self, *, env=None, cancelled=lambda: False):
        env = os.environ if env is None else env
        if not _on(env.get('REDDOG_PUBLISHING_ROTATION', 'false')):
            return {'state': 'OFF', 'staged': [], 'live_enabled': False}
        started = self.clock()
        def permitted():
            now = self.clock()
            return (not _on(env.get('STOP_SOCIAL_AUTOMATION', 'false'))
                    and not cancelled() and type(started) in (float, int)
                    and type(now) in (float, int) and math.isfinite(started) and math.isfinite(now)
                    and 0 <= now - started <= 10
                    and _idle(self.probe, now, self.activity_owner))
        if not permitted():
            return {'state': 'HELD', 'staged': [], 'live_enabled': False}
        packet = self.jobs()
        if packet is None:
            return {'state': 'IDLE', 'staged': [], 'live_enabled': False}
        drafts = synthesize(packet, self.sanitizer)
        if not permitted():
            return {'state': 'HELD', 'staged': [], 'live_enabled': False}
        # Sanitize ALL staged metadata, including owner-selected destinations.
        self.sanitizer.check(drafts)
        self.sanitizer.check(self.destinations)
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        staged = []
        try:
            db.execute("""CREATE TABLE IF NOT EXISTS publishing_rotation_ledger(
              item_id TEXT NOT NULL, platform TEXT NOT NULL, destination TEXT NOT NULL,
              content_sha256 TEXT NOT NULL, state TEXT NOT NULL
                CHECK(state IN ('DRAFT_STAGED','REVIEW_APPROVED','PUBLISHED','HELD')),
              provider_url TEXT, cooldown_until REAL NOT NULL, created_at REAL NOT NULL,
              payload_json TEXT NOT NULL, UNIQUE(destination, content_sha256))""")
            db.execute('BEGIN IMMEDIATE')
            for platform, destination in self.destinations.items():
                if not permitted():
                    db.rollback()
                    return {'state': 'HELD', 'staged': [], 'live_enabled': False}
                payload = {'platform': platform, 'destination': destination,
                           'draft': drafts['drafts'][platform],
                           'packet_sha256': drafts['packet_sha256'],
                           'source_revision': drafts['source_revision']}
                wire = self.sanitizer.serialize(payload)
                digest = hashlib.sha256(wire.encode()).hexdigest()
                old = db.execute('SELECT state FROM publishing_rotation_ledger WHERE destination=? AND content_sha256=?',
                                 (destination, digest)).fetchone()
                if old:
                    staged.append({'platform': platform, 'content_sha256': digest, 'state': old['state'], 'replay': True})
                    continue
                now = self.clock()
                if type(now) not in (float, int) or not math.isfinite(now):
                    db.rollback()
                    return {'state': 'HELD', 'staged': [], 'live_enabled': False}
                count = db.execute('SELECT count(*) FROM publishing_rotation_ledger WHERE platform=? AND created_at>=?',
                                   (platform, (now // 86400) * 86400)).fetchone()[0]
                active = db.execute('SELECT 1 FROM publishing_rotation_ledger WHERE platform=? AND cooldown_until>? LIMIT 1',
                                    (platform, now)).fetchone()
                if count >= self.cap or active:
                    staged.append({'platform': platform, 'state': 'HELD', 'reason': 'platform_limit'})
                    continue
                db.execute('INSERT INTO publishing_rotation_ledger VALUES(?,?,?,?,?,?,?,?,?)',
                           (packet['item_id'], platform, destination, digest, 'DRAFT_STAGED',
                            None, now + self.cooldown, now, wire))
                staged.append({'platform': platform, 'content_sha256': digest, 'state': 'DRAFT_STAGED', 'replay': False})
            if not permitted():
                db.rollback()
                return {'state': 'HELD', 'staged': [], 'live_enabled': False}
            db.commit()
            state = 'DRAFT_STAGED' if all(r['state'] == 'DRAFT_STAGED' for r in staged) else 'HELD'
            return {'state': state, 'staged': staged, 'live_enabled': False}
        finally:
            db.close()

    def hold_unknown(self, destination, digest):
        """Retain an unknown downstream outcome; never retry a provider create."""
        if destination not in self.destinations.values() or not re.fullmatch(r'[a-f0-9]{64}', digest):
            raise ValueError('invalid_receipt_identity')
        with sqlite3.connect(self.path) as db:
            changed = db.execute("UPDATE publishing_rotation_ledger SET state='HELD' WHERE destination=? AND content_sha256=?",
                                 (destination, digest)).rowcount
            if changed != 1:
                raise ValueError('missing_staged_receipt')

def run_provenance_staging_cycle(rotation=None, *, env=None, cancelled=lambda: False):
    env = os.environ if env is None else env
    if not _on(env.get('REDDOG_PUBLISHING_ROTATION', 'false')):
        return {'state': 'OFF', 'staged': [], 'live_enabled': False}
    if rotation is None:
        return {'state': 'HELD', 'reason': 'missing_owner_dependencies', 'staged': [], 'live_enabled': False}
    return rotation.cycle(env=env, cancelled=cancelled)
