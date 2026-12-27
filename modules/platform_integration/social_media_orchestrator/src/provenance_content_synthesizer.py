"""Deterministic private-review derivatives in the existing content owner.

No model, capture, provider, publication or approval verifier is invoked.
Caller evidence labels remain supplied assertions for independent review.
"""
from __future__ import annotations
import hashlib
import re
from .wsp97_public_sanitizer import PublicSanitizer, PublicPayloadRejected

_LABELS = ('VERIFIED_SOURCE', 'FOUNDER_OBSERVATION', 'UNRESOLVED')
_FIELDS = {'schema', 'item_id', 'source_revision', 'title', 'claims',
           'monetary_qualifier', 'rebuttal', 'causality_boundary'}
_BAD = re.compile(r'\b(?:wrote|invented|created)\s+Ethereum\b|proven appropriation|'
                  r'\b(?:whole|entire)[ -]team continuity\b|'
                  r'\bSmallPlanet (?:was|is) (?:a )?shipped prototype\b', re.I)

def synthesize(packet, sanitizer: PublicSanitizer):
    if type(packet) is not dict or set(packet) != _FIELDS or packet.get('schema') != 'provenance_packet.v1':
        raise ValueError('invalid_provenance_packet')
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}', packet.get('item_id', '')):
        raise ValueError('invalid_item_identity')
    for key in ('source_revision', 'title', 'monetary_qualifier', 'rebuttal', 'causality_boundary'):
        if not isinstance(packet[key], str) or not packet[key].strip() or len(packet[key]) > 10000:
            raise ValueError('missing_provenance_boundary')
    if type(packet['claims']) is not list or not 3 <= len(packet['claims']) <= 24:
        raise ValueError('invalid_claim_count')
    labels = set()
    for claim in packet['claims']:
        if type(claim) is not dict or set(claim) != {'label', 'text', 'citations'}:
            raise ValueError('invalid_claim_shape')
        if claim['label'] not in _LABELS or not isinstance(claim['text'], str) or not claim['text'].strip():
            raise ValueError('invalid_claim_classification')
        labels.add(claim['label'])
        if type(claim['citations']) is not list or not claim['citations']:
            raise ValueError('missing_claim_evidence')
        for url in claim['citations']:
            # A source reference must itself be an approved HTTPS URL.
            from .wsp97_public_sanitizer import canonical_url
            if canonical_url(url) not in sanitizer.allowed:
                raise PublicPayloadRejected('unapproved_public_link')
    if labels != set(_LABELS):
        raise ValueError('missing_epistemic_class')
    sanitizer.check(packet)
    serialized = sanitizer.serialize(packet)
    if _BAD.search(serialized):
        raise ValueError('unsupported_historical_assertion')
    revision = hashlib.sha256(serialized.encode()).hexdigest()
    sections = []
    for label in _LABELS:
        paragraphs = []
        for claim in packet['claims']:
            if claim['label'] == label:
                paragraphs.append(claim['text'] + '\n\nSources: ' + ' '.join(claim['citations']))
        sections.append('## ' + label + '\n\n' + '\n\n'.join(paragraphs))
    boundaries = ('## Required qualifications\n\n' + packet['monetary_qualifier'] + '\n\n'
                  + packet['rebuttal'] + '\n\n' + packet['causality_boundary'])
    essay = '# ' + packet['title'] + '\n\n' + '\n\n'.join(sections) + '\n\n' + boundaries
    discussion = ('# ' + packet['title'] + '\n\nTL;DR: Chronology and interpretation are separate. '
                  'The evidence below does not establish a causal transmission route.\n\n'
                  + '\n\n'.join(sections) + '\n\n' + boundaries
                  + '\n\nDiscussion: Which primary source would most improve this account?')
    result = {
        'schema': 'provenance_drafts.v1', 'item_id': packet['item_id'],
        'source_revision': packet['source_revision'], 'packet_sha256': revision,
        'capability': 'DRAFT_OR_HANDOFF_ONLY', 'editorial_approval': 'PENDING_012',
        'drafts': {'substack': {'title': packet['title'], 'body': essay},
                   'reddit': {'title': packet['title'], 'body': discussion}},
    }
    sanitizer.check(result)
    return result
