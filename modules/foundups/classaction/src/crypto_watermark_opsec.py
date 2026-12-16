"""Separated crypto integrity, Ed25519 signature, deterrence watermark, and OPSEC guard.

Invariants:
  - SHA-256 hashes content; Ed25519 signs/verifies; NEITHER grants access or proves licensure
  - No private keys in source, browser bundles, logs, or receipts
  - Watermarking records deterrence/traceability metadata only: never alters evidentiary text,
    never embeds claimant identifiers, and carries explicit non-claims on copy/screenshot survival
  - Pattern screening is supplemental (has false positives & false negatives) and establishes
    no classification or safety determination; unexpected sensitive material halts flow
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Dict, List

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

OPSEC_NOTICE = "Do not submit classified, controlled, privileged, or sensitive personal information."
STORAGE_BOUNDARY_LABEL = "logical_segregation"

_SUPPLEMENTAL_PATTERNS: Dict[str, re.Pattern[str]] = {
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "ssn_pattern": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "api_token_prefix": re.compile(r"\b(?:AIza[0-9A-Za-z_-]{10,}|sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,})\b"),
    "privileged_marker": re.compile(r"\b(?:ATTORNEY[- ]CLIENT PRIVILEGED|WORK PRODUCT|TOP SECRET|TS/SCI)\b", re.IGNORECASE),
}


def sha256_digest(payload: bytes | str) -> str:
    data = payload.encode("utf-8") if isinstance(payload, str) else payload
    return hashlib.sha256(data).hexdigest()


def sign_ed25519(private_key: Ed25519PrivateKey, payload: bytes | str) -> bytes:
    """Sign raw content bytes with caller-held Ed25519 key (no key storage here)."""
    data = payload.encode("utf-8") if isinstance(payload, str) else payload
    return private_key.sign(data)


def verify_ed25519(public_key: Ed25519PublicKey, payload: bytes | str, signature: bytes) -> bool:
    """Verify Ed25519 signature; proves key possession only, NOT access or licensure."""
    data = payload.encode("utf-8") if isinstance(payload, str) else payload
    try:
        public_key.verify(signature, data)
        return True
    except InvalidSignature:
        return False


@dataclass(frozen=True)
class WatermarkRecord:
    """Non-destructive deterrence watermark metadata (never alters evidentiary text)."""

    document_id: str
    content_sha256: str
    counsel_session_tag: str
    issued_at_utc: str
    prevents_copying: bool = False
    proves_leaker_identity: bool = False
    survives_screenshots: bool = False
    claimant_identifiers_embedded: bool = False


def create_watermark_record(
    *,
    document_id: str,
    evidentiary_text: str,
    counsel_session_tag: str,
    issued_at_utc: str,
) -> WatermarkRecord:
    if not counsel_session_tag or "claimant" in counsel_session_tag.lower():
        raise ValueError("watermark_must_not_embed_claimant_identifiers")
    return WatermarkRecord(
        document_id=document_id,
        content_sha256=sha256_digest(evidentiary_text),
        counsel_session_tag=counsel_session_tag,
        issued_at_utc=issued_at_utc,
    )


@dataclass(frozen=True)
class OpsecScreeningResult:
    flagged: bool
    matched_categories: List[str]
    halt_flow: bool
    classification_certified: bool
    caveat: str
    storage_model: str = STORAGE_BOUNDARY_LABEL


def screen_sensitive_patterns(text: str) -> OpsecScreeningResult:
    """Supplemental pattern check; passing establishes NO safety or classification certainty."""
    matches = [name for name, pat in _SUPPLEMENTAL_PATTERNS.items() if pat.search(text or "")]
    return OpsecScreeningResult(
        flagged=bool(matches),
        matched_categories=matches,
        halt_flow=bool(matches),
        classification_certified=False,
        caveat=(
            "Pattern checks are supplemental and subject to false positives and false negatives; "
            "passing establishes no classification or safety determination."
        ),
        storage_model=STORAGE_BOUNDARY_LABEL,
    )

