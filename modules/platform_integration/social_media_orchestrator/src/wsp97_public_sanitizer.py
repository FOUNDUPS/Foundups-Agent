"""Bounded, effect-free public-payload admission. Rejection never echoes input."""
from __future__ import annotations
import base64
import html
import ipaddress
import json
import math
import re
import unicodedata
from urllib.parse import unquote, urlsplit, urlunsplit

class PublicPayloadRejected(ValueError):
    pass

_PRIVATE_HOSTS = ('docs.google.com', 'drive.google.com', 'mail.google.com', 'skype.com')
_LINK = re.compile(r'(?:https?://|//|www\.)[^\s<>"\']+', re.I)
_EMAIL = re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
_PHONE = re.compile(r'\+\d[\d ()-]{7,}\d|\b\d{3}[- .]\d{3,4}[- .]\d{4}\b|\b\d{10,15}\b')
_PRIVATE_ID = re.compile(r'\b(?:1[A-Za-z0-9_-]{24,80}|0B[A-Za-z0-9_-]{20,80})\b')
_B64 = re.compile(r'(?<![\w/-])[A-Za-z0-9_+-]{16,}={0,2}(?![\w/-])')

def _reject(code):
    raise PublicPayloadRejected(code)

def canonical_url(raw):
    if not isinstance(raw, str) or len(raw) > 2048 or re.search(r'[\s\\%]', raw):
        _reject('invalid_public_url')
    try:
        p = urlsplit(raw)
        port = p.port
    except ValueError:
        _reject('invalid_public_url')
    if (p.scheme.lower() != 'https' or not p.hostname or p.username or p.password or port is not None
            or not p.netloc.isascii() or p.hostname.lower() in _PRIVATE_HOSTS):
        _reject('invalid_public_url')
    if p.hostname.lower() == 'localhost' or p.hostname.lower().endswith(('.local', '.localhost')):
        _reject('nonpublic_source_host')
    try:
        ipaddress.ip_address(p.hostname)
    except ValueError:
        pass
    else:
        _reject('nonpublic_source_host')
    if any(p.hostname.lower().endswith('.' + h) for h in _PRIVATE_HOSTS):
        _reject('invalid_public_url')
    return urlunsplit(('https', p.netloc.lower(), p.path or '/', p.query, p.fragment))

def _decoded(raw):
    value = unicodedata.normalize('NFKC', raw)
    def visible(value):
        if any(unicodedata.category(c) in ('Cf', 'Cs') or (ord(c) < 32 and c not in '\n\r\t') for c in value):
            _reject('hidden_or_control_text')
    visible(value)
    for _ in range(8):
        nxt = html.unescape(unquote(value, errors='strict'))
        nxt = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), nxt)
        nxt = re.sub(r'\\x([0-9a-fA-F]{2})', lambda m: chr(int(m[1], 16)), nxt).replace(r'\/', '/')
        nxt = unicodedata.normalize('NFKC', nxt)
        visible(nxt)
        if nxt == value:
            return nxt
        value = nxt
    _reject('encoding_depth_exceeded')

class PublicSanitizer:
    """Exact URL allowlist is evidence scope, never publishing authority."""
    def __init__(self, allowed_urls, *, private_identifiers=()):
        if not isinstance(allowed_urls, (list, tuple)) or not 1 <= len(allowed_urls) <= 32:
            _reject('missing_public_allowlist')
        self.allowed = frozenset(canonical_url(u) for u in allowed_urls)
        if (not isinstance(private_identifiers, (list, tuple))
                or any(not isinstance(v, str) or not v for v in private_identifiers)):
            _reject('invalid_private_identifier_scope')
        self.private = tuple(_decoded(v).casefold() for v in private_identifiers)

    def _text(self, raw, depth=0):
        if not isinstance(raw, str) or len(raw) > 64000 or depth > 4:
            _reject('payload_bound_exceeded')
        try:
            text = _decoded(raw)
        except (ValueError, UnicodeError):
            _reject('invalid_encoded_text')
        if any(v in text.casefold() for v in self.private):
            _reject('private_identifier')
        if any(h in text.casefold() for h in _PRIVATE_HOSTS):
            _reject('private_source_reference')
        if _EMAIL.search(text) or _PHONE.search(text):
            _reject('private_contact')
        if re.search(r'(?:(?<![A-Za-z])[A-Za-z]:[\\/]|\\\\|(?:~|\.\.)/)', text):
            _reject('private_filesystem_reference')
        if re.search(r'\bhttps?:(?!//)', text, re.I):
            _reject('noncanonical_link')
        for target in re.findall(r'\]\(\s*([^\s)]+)', text):
            if canonical_url(target) not in self.allowed:
                _reject('unapproved_public_link')
        for match in _PRIVATE_ID.finditer(text):
            if not re.fullmatch(r'[a-fA-F0-9]{32,64}', match[0]):
                _reject('private_identifier')
        if re.search(r'\b(?:mailto|skype|javascript|data|vbscript|file|blob|ftp):', text, re.I):
            _reject('forbidden_scheme')
        for match in _LINK.finditer(text):
            target = match[0].rstrip('.,;:)]}')
            if canonical_url(target) not in self.allowed:
                _reject('unapproved_public_link')
        if re.search(r'<\s*/?\s*[A-Za-z!]', text):
            _reject('raw_html_not_admitted')
        for match in _B64.finditer(text):
            token = match[0]
            if len(token) > 4096:
                _reject('encoded_token_bound')
            if re.fullmatch(r'[a-fA-F0-9]{32,64}', token):
                continue
            try:
                decoded = base64.b64decode(token + '=' * (-len(token) % 4), altchars=b'-_', validate=True).decode('utf-8')
            except (ValueError, UnicodeError):
                continue
            if decoded:
                self._text(decoded, depth + 1)

    def check(self, value):
        """Check all values AND metadata keys; never silently redact evidence."""
        seen = 0
        def walk(item, depth=0):
            nonlocal seen
            seen += 1
            if seen > 4096 or depth > 12:
                _reject('payload_bound_exceeded')
            if isinstance(item, str):
                self._text(item)
            elif type(item) is int:
                self._text(str(item))
            elif item is None or type(item) is bool:
                return
            elif type(item) is float and math.isfinite(item):
                self._text(format(item, '.15g'))
            elif type(item) is list:
                for child in item:
                    walk(child, depth + 1)
            elif type(item) is dict:
                for key, child in item.items():
                    if not isinstance(key, str):
                        _reject('invalid_metadata_key')
                    self._text(key)
                    walk(child, depth + 1)
            else:
                _reject('unsupported_payload_value')
        walk(value)
        return value

    def serialize(self, value):
        self.check(value)
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
