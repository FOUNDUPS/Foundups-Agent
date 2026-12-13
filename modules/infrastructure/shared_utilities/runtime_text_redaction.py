"""Bounded normalization and secret redaction for runtime text and values."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Mapping


_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [^-\r\n]*PRIVATE KEY-----.*?"
    r"(?:-----END [^-\r\n]*PRIVATE KEY-----|\Z)",
    re.IGNORECASE | re.DOTALL,
)
_SENSITIVE_ASSIGNMENT = re.compile(
    r"(?i)\b((?:(?:[a-z0-9]+[_-])*(?:api[_-]?key|access[_-]?token|"
    r"refresh[_-]?token|auth(?:orization)?|password|passwd|secret|private[_-]?key|"
    r"client[_-]?secret|cookie|session[_-]?id)(?:[_-][a-z0-9]+)*|token|"
    r"(?:[a-z0-9]+[_-])*(?:id|auth|session|oauth|csrf)[_-]?token))"
    r"\b\s*[:=](?!\s*\[REDACTED(?:_[A-Z]+)?\])\s*"
    r"(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s,;]+)"
)
_QUERY_SECRET = re.compile(
    r"(?i)([?&](?:api[_-]?key|access[_-]?token|token|auth|password|secret|signature)=)"
    r"(?!\[REDACTED\])[^&#\s]+"
)
_AUTH_HEADER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]+")
_COOKIE_HEADER = re.compile(
    r"(?i)\b(set-cookie|cookie)\s*:(?!\s*\[REDACTED\])\s*[^\r\n]+"
)
_CREDENTIAL_URL = re.compile(
    r"(?i)\b([a-z][a-z0-9+.-]*://[^\s/:@]+:)(?!\[REDACTED\])[^\s/@]+(@)"
)
_KNOWN_TOKEN = re.compile(
    r"(?i)\b(?:sk-[a-z0-9_-]{12,}|gh[opusr]_[a-z0-9_]{12,}|"
    r"ya29\.[a-z0-9_-]{12,}|AKIA[0-9A-Z]{16}|AIza[a-z0-9_-]{20,}|"
    r"xox[baprs]-[a-z0-9-]{12,})\b"
)
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_SENSITIVE_MAPPING_KEY = re.compile(
    r"(?i)(?:(?:^|_)(?:api_key|access_token|refresh_token|authorization|password|"
    r"passwd|secret|private_key|client_secret|cookie|session_id|sovereign_token)"
    r"(?:$|_)|^token$|(?:^|_)(?:id|auth|session|oauth|csrf)_?token$)"
)


@dataclass(frozen=True)
class RuntimeTextRedaction:
    text: str
    replacements: int
    truncated: bool


def redact_runtime_text(value: object, *, max_chars: int = 4096) -> RuntimeTextRedaction:
    """Normalize, bound, and redact secret-shaped text before runtime persistence."""

    raw = unicodedata.normalize("NFKC", str(value or ""))
    normalized = "".join(
        char
        for char in raw
        if char in "\t\r\n" or unicodedata.category(char) not in {"Cc", "Cf"}
    )
    limit = max(int(max_chars), 0)
    processing_limit = max(limit * 16, 64 * 1024)
    processing_truncated = len(normalized) > processing_limit
    text = normalized[:processing_limit]
    replacements = 0

    def replace(pattern: re.Pattern[str], replacement: str | object) -> None:
        nonlocal text, replacements
        text, count = pattern.subn(replacement, text)
        replacements += count

    replace(_PRIVATE_KEY_BLOCK, "[REDACTED_PRIVATE_KEY]")
    replace(_COOKIE_HEADER, lambda match: f"{match.group(1)}: [REDACTED]")
    replace(_AUTH_HEADER, lambda match: f"{match.group(1)} [REDACTED]")
    replace(
        _SENSITIVE_ASSIGNMENT,
        lambda match: f"{match.group(1)}=[REDACTED]",
    )
    replace(_QUERY_SECRET, lambda match: f"{match.group(1)}[REDACTED]")
    replace(_CREDENTIAL_URL, lambda match: f"{match.group(1)}[REDACTED]{match.group(2)}")
    replace(_KNOWN_TOKEN, "[REDACTED_TOKEN]")
    replace(_JWT, "[REDACTED_JWT]")
    if _contains_secret_shape(text):
        text = "[REDACTION_FAILED]"
        replacements += 1
    truncated = processing_truncated or len(text) > limit
    return RuntimeTextRedaction(
        text=text[:limit],
        replacements=replacements,
        truncated=truncated,
    )


def redact_runtime_value(
    value: Any,
    *,
    max_depth: int = 8,
    max_items: int = 128,
    max_text_chars: int = 4096,
) -> Any:
    """Recursively redact nested runtime reports before persistence or feedback."""

    def walk(item: Any, depth: int) -> Any:
        if depth > max_depth:
            return "[REDACTED_DEPTH_LIMIT]"
        if isinstance(item, Mapping):
            return _redact_mapping(item, depth, walk, max_items)
        if isinstance(item, tuple):
            return tuple(walk(entry, depth + 1) for entry in item[:max_items])
        if isinstance(item, list):
            return [walk(entry, depth + 1) for entry in item[:max_items]]
        if isinstance(item, (set, frozenset)):
            return [walk(entry, depth + 1) for entry in list(item)[:max_items]]
        if isinstance(item, str):
            return redact_runtime_text(item, max_chars=max_text_chars).text
        if item is None or isinstance(item, (bool, int, float)):
            return item
        return redact_runtime_text(item, max_chars=max_text_chars).text

    return walk(value, 0)


def _redact_mapping(
    item: Mapping[Any, Any], depth: int, walk: Any, max_items: int
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for index, (raw_key, raw_value) in enumerate(item.items()):
        if index >= max_items:
            result["_truncated"] = True
            break
        key = redact_runtime_text(raw_key, max_chars=128).text
        if _SENSITIVE_MAPPING_KEY.search(key.replace("-", "_")):
            result[key] = "[REDACTED]"
        else:
            result[key] = walk(raw_value, depth + 1)
    return result


def _contains_secret_shape(text: str) -> bool:
    return any(
        pattern.search(text)
        for pattern in (
            _PRIVATE_KEY_BLOCK,
            _COOKIE_HEADER,
            _AUTH_HEADER,
            _SENSITIVE_ASSIGNMENT,
            _QUERY_SECRET,
            _CREDENTIAL_URL,
            _KNOWN_TOKEN,
            _JWT,
        )
    )


__all__ = [
    "RuntimeTextRedaction",
    "redact_runtime_text",
    "redact_runtime_value",
]
