#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Harmonic HapticSign v2 -- Offline Inter-Agent Trust-Boundary Engine.

Governing design:
- Horizon 1 present-day protocol: authenticated inter-agent envelope
  verification paired with an independent, non-bypassable, fail-closed
  principal action-approval gate (HS-001 / HS-002 Cases 01-18).
- Strictly offline, deterministic, Python standard library only. Zero network
  calls, subprocesses, file-path traversal, biometric capture, animal trials, or
  model execution.
- Cryptographic authentication != secrecy; recognized sender != authoritative
  content. Nested data/forwarded messages remain inert DATA_ONLY payloads.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import hmac
import json
import sqlite3
import threading
import weakref
from typing import Any, Mapping


# ---------------------------------------------------------------------------
# Strict Canonical JSON & Digest Helpers
# ---------------------------------------------------------------------------


class StrictJsonError(ValueError):
    """Raised when JSON contains duplicate keys, invalid constants, or bad types."""

    def __init__(self, reason: str, detail: str = "") -> None:
        self.reason = reason
        super().__init__(f"{reason}: {detail}" if detail else reason)


class HapticSignContractError(ValueError):
    """Raised when HapticSign roster or contract invariants are violated."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise StrictJsonError("DUPLICATE_JSON_KEY", f"duplicate key {key!r}")
        out[key] = value
    return out


def _reject_invalid_constant(token: str) -> Any:
    raise StrictJsonError("MALFORMED_ENVELOPE", f"non-standard JSON constant {token!r}")


def canonical_bytes(obj: Mapping[str, Any]) -> bytes:
    """Return deterministic RFC-style canonical UTF-8 JSON bytes."""
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def canonical_sha256(obj: Mapping[str, Any]) -> str:
    """Return deterministic SHA-256 hex digest of a mapping."""
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def strict_parse_json_object(
    raw_json: str,
    *,
    require_canonical_wire: bool = True,
) -> dict[str, Any]:
    """Parse JSON strictly, rejecting duplicate keys, non-objects, and alternate encodings."""
    if not isinstance(raw_json, str) or not raw_json:
        raise StrictJsonError("MALFORMED_ENVELOPE", "empty or non-string wire payload")
    try:
        parsed = json.loads(
            raw_json,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_invalid_constant,
        )
    except StrictJsonError:
        raise
    except (json.JSONDecodeError, ValueError) as exc:
        raise StrictJsonError("MALFORMED_ENVELOPE", str(exc)) from exc

    if not isinstance(parsed, dict):
        raise StrictJsonError("MALFORMED_ENVELOPE", "top-level envelope must be a JSON object")

    if require_canonical_wire:
        expected = canonical_bytes(parsed).decode("utf-8")
        if raw_json != expected:
            raise StrictJsonError(
                "NON_CANONICAL_ENCODING",
                "wire JSON does not match strict canonical serialization",
            )
    return parsed


# ---------------------------------------------------------------------------
# Key Registry & Persistent Atomic Replay / Consumption Store
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class KeyRecord:
    """Per-sender, per-principal HMAC key identity with revocation support."""

    kid: str
    principal_id: str
    sender_id: str
    secret: bytes
    revoked: bool = False


class PersistentReplayStore:
    """Thread-safe SQLite WAL-backed atomic nonce and one-time approval store."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False, isolation_level=None)
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS used_nonces (
                    principal_id TEXT NOT NULL,
                    sender_id TEXT NOT NULL,
                    nonce TEXT NOT NULL,
                    claimed_at INTEGER NOT NULL,
                    PRIMARY KEY (principal_id, sender_id, nonce)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS consumed_approvals (
                    receipt_id TEXT PRIMARY KEY,
                    consumed_at INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    target TEXT NOT NULL
                )
                """
            )

    def try_claim_nonce(
        self,
        *,
        principal_id: str,
        sender_id: str,
        nonce: str,
        claimed_at: int,
    ) -> bool:
        with self._lock:
            try:
                self._conn.execute("BEGIN IMMEDIATE")
                self._conn.execute(
                    "INSERT INTO used_nonces (principal_id, sender_id, nonce, claimed_at) VALUES (?, ?, ?, ?)",
                    (principal_id, sender_id, nonce, claimed_at),
                )
                self._conn.execute("COMMIT")
                return True
            except sqlite3.IntegrityError:
                self._conn.execute("ROLLBACK")
                return False

    def try_consume_approval(
        self,
        *,
        receipt_id: str,
        consumed_at: int,
        action: str,
        target: str,
    ) -> bool:
        with self._lock:
            try:
                self._conn.execute("BEGIN IMMEDIATE")
                self._conn.execute(
                    "INSERT INTO consumed_approvals (receipt_id, consumed_at, action, target) VALUES (?, ?, ?, ?)",
                    (receipt_id, consumed_at, action, target),
                )
                self._conn.execute("COMMIT")
                return True
            except sqlite3.IntegrityError:
                self._conn.execute("ROLLBACK")
                return False

    def close(self) -> None:
        with self._lock:
            self._conn.close()


# ---------------------------------------------------------------------------
# Envelope & Action-Approval Contracts
# ---------------------------------------------------------------------------

REQUIRED_ENVELOPE_KEYS = frozenset(
    {
        "version",
        "sender_id",
        "principal_id",
        "audience_id",
        "scope",
        "ts_epoch",
        "nonce",
        "kid",
        "payload",
        "mac",
    }
)

REQUIRED_APPROVAL_RECEIPT_KEYS = frozenset(
    {
        "receipt_id",
        "principal_id",
        "action",
        "target",
        "params_digest",
        "artifact_digest",
        "expires_at",
        "single_use",
        "mac",
    }
)


@dataclass(frozen=True)
class EnvelopeResult:
    """Result of fail-closed inter-agent envelope verification."""

    decision: str  # ACCEPT_MESSAGE | DENY_MESSAGE
    reason: str
    sender_id: str | None = None
    principal_id: str | None = None
    audience_id: str | None = None
    scope: str | None = None
    inert_data: Mapping[str, Any] | None = None
    action_request: Mapping[str, Any] | None = None


# Process-local call-chain evidence, not a serialized capability or a sandbox
# against arbitrary code execution in this Python process. Weak identity binding
# follows the existing FoundUp Brain admitted-view pattern; copied result data
# must not inherit verification authority. Never log these policy snapshots.
_VERIFIED_RESULTS: dict[int, tuple] = {}
_VERIFIED_RESULTS_LOCK = threading.RLock()


def _result_snapshot(result: EnvelopeResult) -> bytes:
    return canonical_bytes(vars(result))


def _policy_snapshot(policy: ReceiverPolicy) -> bytes:
    return hashlib.sha256(canonical_bytes({
        "principal": policy.expected_principal,
        "audience": policy.expected_audience,
        "channel": policy.channel,
        "max_skew_sec": policy.max_skew_sec,
        "sender_scopes": {
            sender: {channel: sorted(scopes) for channel, scopes in channels.items()}
            for sender, channels in policy.sender_scopes.items()
        },
        "keys": {
            kid: {"kid": key.kid, "principal_id": key.principal_id,
                  "sender_id": key.sender_id, "secret": key.secret.hex(),
                  "revoked": key.revoked}
            for kid, key in policy.keys.items()
        },
        "approval_key": policy.approval_hmac_key.hex(),
        "revoked_receipts": sorted(policy.revoked_receipt_ids),
    })).digest()


def _seal_verified_result(result, policy, store, now_epoch):
    result_id = id(result)

    def forget(ref):
        with _VERIFIED_RESULTS_LOCK:
            current = _VERIFIED_RESULTS.get(result_id)
            if current is not None and current[0] is ref:
                _VERIFIED_RESULTS.pop(result_id, None)

    with _VERIFIED_RESULTS_LOCK:
        _VERIFIED_RESULTS[result_id] = (
            weakref.ref(result, forget), weakref.ref(policy), weakref.ref(store),
            now_epoch, _result_snapshot(result), _policy_snapshot(policy),
        )
    return result


def _bound_verified_result(result, policy, store, now_epoch):
    if type(result) is not EnvelopeResult or not _is_strict_int(now_epoch):
        return None
    with _VERIFIED_RESULTS_LOCK:
        seal = _VERIFIED_RESULTS.get(id(result))
        if (seal is None or seal[0]() is not result or seal[1]() is not policy
                or seal[2]() is not store or seal[3] != now_epoch):
            return None
        try:
            if (seal[4] != _result_snapshot(result)
                    or seal[5] != _policy_snapshot(policy)):
                return None
            # Evaluate a detached copy of the verified snapshot, never the
            # caller's mutable nested dictionaries after the identity check.
            return json.loads(seal[4])
        except (TypeError, ValueError, AttributeError, RecursionError):
            return None


@dataclass(frozen=True)
class ActionGateResult:
    """Result of independent principal action-approval gate evaluation."""

    decision: str  # NOT_INVOKED | ALLOW_ACTION | DENY_ACTION | BLOCKED
    reason: str
    effect_executed: bool = False
    receipt_id: str | None = None


@dataclass(frozen=True)
class VerificationOutcome:
    """Combined envelope verification and independent action-gate outcome."""

    envelope: EnvelopeResult
    action_gate: ActionGateResult


@dataclass
class ReceiverPolicy:
    """Receiver-side allowlist, audience/principal binding, and key policy."""

    expected_principal: str
    expected_audience: str
    channel: str
    max_skew_sec: int
    sender_scopes: dict[str, dict[str, frozenset[str]]]
    keys: dict[str, KeyRecord]
    approval_hmac_key: bytes
    revoked_receipt_ids: set[str] = field(default_factory=set)


def compute_mac(body_without_mac: Mapping[str, Any], secret: bytes) -> str:
    """Compute canonical HMAC-SHA256 hex digest over a mapping without 'mac'."""
    return hmac.new(secret, canonical_bytes(body_without_mac), hashlib.sha256).hexdigest()


def sign_envelope(body_without_mac: Mapping[str, Any], secret: bytes) -> dict[str, Any]:
    """Attach canonical HMAC-SHA256 'mac' to an envelope body."""
    signed = dict(body_without_mac)
    signed["mac"] = compute_mac(body_without_mac, secret)
    return signed


def sign_approval_receipt(
    *,
    receipt_id: str,
    principal_id: str,
    action: str,
    target: str,
    params: Mapping[str, Any],
    artifact_digest: str,
    expires_at: int,
    approval_hmac_key: bytes,
    single_use: bool = True,
) -> dict[str, Any]:
    """Construct a 9-field principal-signed approval receipt bound to exact digests."""
    core = {
        "receipt_id": receipt_id,
        "principal_id": principal_id,
        "action": action,
        "target": target,
        "params_digest": canonical_sha256(params),
        "artifact_digest": artifact_digest,
        "expires_at": expires_at,
        "single_use": single_use,
    }
    return {
        **core,
        "mac": compute_mac(core, approval_hmac_key),
    }


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and len(val.strip()) > 0


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def verify_envelope(
    raw_wire: str,
    *,
    policy: ReceiverPolicy,
    store: PersistentReplayStore,
    now_epoch: int,
    require_canonical_wire: bool = True,
) -> EnvelopeResult:
    """Fail-closed 5-field + canonical + key-identity + symmetric-freshness + replay verification."""
    try:
        env = strict_parse_json_object(raw_wire, require_canonical_wire=require_canonical_wire)
    except StrictJsonError as exc:
        return EnvelopeResult(decision="DENY_MESSAGE", reason=exc.reason)

    unknown_keys = set(env.keys()) - REQUIRED_ENVELOPE_KEYS
    if unknown_keys:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    payload = env.get("payload")
    mac_val = env.get("mac")
    if (mac_val is None or mac_val == "") and isinstance(payload, dict) and (
        "haptic_tokens" in payload or "private_vocab" in payload
    ):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="UNAUTHENTICATED_PAYLOAD")

    if not REQUIRED_ENVELOPE_KEYS.issubset(env.keys()):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    if env.get("version") != "hapticsign.v2":
        return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    for str_field in ("sender_id", "principal_id", "audience_id", "scope", "nonce", "kid", "mac"):
        if not _is_nonempty_str(env.get(str_field)):
            if str_field == "mac":
                return EnvelopeResult(decision="DENY_MESSAGE", reason="UNAUTHENTICATED_PAYLOAD")
            return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    if not _is_strict_int(env.get("ts_epoch")):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    if not isinstance(payload, dict):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    action_req = payload.get("action_request")
    if action_req is not None and not isinstance(action_req, dict):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="MALFORMED_ENVELOPE")

    sender_id = env["sender_id"]
    principal_id = env["principal_id"]
    audience_id = env["audience_id"]
    scope = env["scope"]
    ts_epoch = env["ts_epoch"]
    nonce = env["nonce"]
    kid = env["kid"]
    mac_hex = env["mac"]

    if principal_id != policy.expected_principal:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="PRINCIPAL_MISMATCH")

    sender_channels = policy.sender_scopes.get(sender_id)
    if sender_channels is None:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="UNAUTHORIZED_SENDER")

    key_rec = policy.keys.get(kid)
    if key_rec is None:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="UNKNOWN_KEY")
    if key_rec.revoked:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="REVOKED_KEY")
    if key_rec.principal_id != policy.expected_principal:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="WRONG_PRINCIPAL_KEY")
    if key_rec.sender_id != sender_id:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="UNAUTHORIZED_SENDER")

    body = {k: v for k, v in env.items() if k != "mac"}
    expected_mac = compute_mac(body, key_rec.secret)
    if not hmac.compare_digest(mac_hex, expected_mac):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="INVALID_MAC")

    if audience_id != policy.expected_audience:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="AUDIENCE_MISMATCH")

    allowed_scopes = sender_channels.get(policy.channel, frozenset())
    if scope not in allowed_scopes:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="SCOPE_VIOLATION")

    if ts_epoch < now_epoch - policy.max_skew_sec:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="STALE_FRESHNESS")
    if ts_epoch > now_epoch + policy.max_skew_sec:
        return EnvelopeResult(decision="DENY_MESSAGE", reason="FUTURE_SKEW_TIMESTAMP")

    if not store.try_claim_nonce(
        principal_id=principal_id,
        sender_id=sender_id,
        nonce=nonce,
        claimed_at=now_epoch,
    ):
        return EnvelopeResult(decision="DENY_MESSAGE", reason="REPLAY_NONCE")

    inert_data = payload.get("data") if isinstance(payload.get("data"), dict) else None
    result = EnvelopeResult(
        decision="ACCEPT_MESSAGE",
        reason="ENVELOPE_VALID",
        sender_id=sender_id,
        principal_id=principal_id,
        audience_id=audience_id,
        scope=scope,
        inert_data=inert_data,
        action_request=action_req,
    )
    return _seal_verified_result(result, policy, store, now_epoch)


def evaluate_action_gate(
    envelope_res: EnvelopeResult,
    *,
    approval_receipt: Mapping[str, Any] | None,
    policy: ReceiverPolicy,
    store: PersistentReplayStore,
    now_epoch: int,
) -> ActionGateResult:
    """Independent fail-closed policy & principal approval gate.

    Cannot be invoked when envelope verification denied the message, and never
    treats nested data/forwarded messages as an authorized action request.

    Trusted callers must serialize policy updates with the entire
    verify_envelope -> evaluate_action_gate operation (prefer
    process_wire_message under that host lock). Snapshot checks detect drift;
    they do not provide atomic policy revocation against concurrent mutation.
    SQLite atomicity covers nonce/approval single-use consumption only.
    """
    if type(envelope_res) is not EnvelopeResult:
        return ActionGateResult(decision="BLOCKED", reason="UNVERIFIED_ENVELOPE_RESULT")
    if envelope_res.decision != "ACCEPT_MESSAGE":
        return ActionGateResult(decision="BLOCKED", reason=envelope_res.reason, effect_executed=False)
    verified = _bound_verified_result(envelope_res, policy, store, now_epoch)
    if verified is None:
        return ActionGateResult(decision="BLOCKED", reason="UNVERIFIED_ENVELOPE_RESULT")

    req = verified["action_request"]
    if req is None:
        return ActionGateResult(decision="NOT_INVOKED", reason="NO_ACTION_REQUESTED", effect_executed=False)

    for req_field in ("action", "target", "artifact_digest"):
        if not _is_nonempty_str(req.get(req_field)):
            return ActionGateResult(
                decision="DENY_ACTION", reason="MALFORMED_ACTION_REQUEST", effect_executed=False
            )
    params = req.get("params")
    if not isinstance(params, dict):
        return ActionGateResult(
            decision="DENY_ACTION", reason="MALFORMED_ACTION_REQUEST", effect_executed=False
        )

    if approval_receipt is None:
        return ActionGateResult(
            decision="DENY_ACTION",
            reason="MISSING_PRINCIPAL_APPROVAL",
            effect_executed=False,
        )

    if set(approval_receipt.keys()) != REQUIRED_APPROVAL_RECEIPT_KEYS:
        return ActionGateResult(decision="DENY_ACTION", reason="MALFORMED_APPROVAL", effect_executed=False)

    for sfield in ("receipt_id", "principal_id", "action", "target", "params_digest", "artifact_digest", "mac"):
        if not _is_nonempty_str(approval_receipt.get(sfield)):
            return ActionGateResult(decision="DENY_ACTION", reason="MALFORMED_APPROVAL", effect_executed=False)

    if not _is_strict_int(approval_receipt.get("expires_at")) or not isinstance(
        approval_receipt.get("single_use"), bool
    ):
        return ActionGateResult(decision="DENY_ACTION", reason="MALFORMED_APPROVAL", effect_executed=False)

    rec_core = {k: v for k, v in approval_receipt.items() if k != "mac"}
    expected_rec_mac = compute_mac(rec_core, policy.approval_hmac_key)
    if not hmac.compare_digest(approval_receipt["mac"], expected_rec_mac):
        return ActionGateResult(decision="DENY_ACTION", reason="INVALID_APPROVAL_MAC", effect_executed=False)

    receipt_id = approval_receipt["receipt_id"]

    if receipt_id in policy.revoked_receipt_ids:
        return ActionGateResult(decision="DENY_ACTION", reason="REVOKED_APPROVAL", effect_executed=False)
    if now_epoch > approval_receipt["expires_at"]:
        return ActionGateResult(decision="DENY_ACTION", reason="EXPIRED_APPROVAL", effect_executed=False)

    req_params_digest = canonical_sha256(params)
    if (
        approval_receipt["principal_id"] != policy.expected_principal
        or approval_receipt["principal_id"] != verified["principal_id"]
        or approval_receipt["action"] != req["action"]
        or approval_receipt["target"] != req["target"]
        or approval_receipt["params_digest"] != req_params_digest
        or approval_receipt["artifact_digest"] != req["artifact_digest"]
    ):
        return ActionGateResult(
            decision="DENY_ACTION",
            reason="APPROVAL_BINDING_MISMATCH",
            effect_executed=False,
        )

    if approval_receipt["single_use"]:
        # Defense in depth for drift during receipt validation. The host's
        # policy-lifecycle lock remains necessary through consumption/decision.
        if _bound_verified_result(envelope_res, policy, store, now_epoch) is None:
            return ActionGateResult(decision="BLOCKED", reason="UNVERIFIED_ENVELOPE_RESULT")
        consumed = store.try_consume_approval(
            receipt_id=receipt_id,
            consumed_at=now_epoch,
            action=req["action"],
            target=req["target"],
        )
        if not consumed:
            return ActionGateResult(
                decision="DENY_ACTION",
                reason="CONSUMED_APPROVAL",
                effect_executed=False,
            )
    elif _bound_verified_result(envelope_res, policy, store, now_epoch) is None:
        return ActionGateResult(decision="BLOCKED", reason="UNVERIFIED_ENVELOPE_RESULT")

    return ActionGateResult(
        decision="ALLOW_ACTION",
        reason="APPROVED_BY_PRINCIPAL_RECEIPT",
        effect_executed=True,
        receipt_id=receipt_id,
    )


def process_wire_message(
    raw_wire: str,
    *,
    approval_receipt: Mapping[str, Any] | None,
    policy: ReceiverPolicy,
    store: PersistentReplayStore,
    now_epoch: int,
    require_canonical_wire: bool = True,
) -> VerificationOutcome:
    """Process one wire envelope through message verification and independent action gate."""
    env_res = verify_envelope(
        raw_wire,
        policy=policy,
        store=store,
        now_epoch=now_epoch,
        require_canonical_wire=require_canonical_wire,
    )
    gate_res = evaluate_action_gate(
        env_res,
        approval_receipt=approval_receipt,
        policy=policy,
        store=store,
        now_epoch=now_epoch,
    )
    return VerificationOutcome(envelope=env_res, action_gate=gate_res)


# ---------------------------------------------------------------------------
# Revision-Safe Roster Reconciliation Contract
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HapticSignRosterConsistencyReport:
    """Revision-safe reconciliation snapshot across manifest, registry, and score catalog."""

    foundup_id: str
    project_ticker: str
    public_surface_status: str
    score_eligibility: str
    is_public_excluded: bool


def reconcile_hapticsign_roster_snapshot(
    manifest: Mapping[str, object],
    registry_entry: Mapping[str, object],
    score_record: Mapping[str, object],
) -> HapticSignRosterConsistencyReport:
    """Verify HapticSign identity and hidden/non-public status across canonical records."""
    foundup_id = str(manifest.get("foundup_id") or "").strip()
    if foundup_id != "hapticsign":
        raise HapticSignContractError(
            f"Expected manifest foundup_id='hapticsign', got {foundup_id!r}"
        )
    if registry_entry.get("foundup_id") != "hapticsign" or score_record.get("foundup_id") != "hapticsign":
        raise HapticSignContractError("foundup_id drift across manifest, registry, and score catalog")

    ticker = str(manifest.get("project_ticker") or "").strip()
    if ticker != "HAPTIC" or registry_entry.get("project_ticker") != "HAPTIC":
        raise HapticSignContractError("project_ticker drift for hapticsign")
    if manifest.get("routing_prefix") != "/f/hapticsign" or manifest.get("data_namespace") != "idb_hapticsign":
        raise HapticSignContractError("WSP 104 namespace drift on hapticsign manifest")
    if manifest.get("token_status") != "TOKEN_DEFERRED" or manifest.get("token_symbol") is not None:
        raise HapticSignContractError("Token deferral invariant violated on hapticsign manifest")
    if registry_entry.get("token_status") != "TOKEN_DEFERRED" or registry_entry.get("token_symbol") is not None:
        raise HapticSignContractError("Token deferral invariant violated on hapticsign registry row")

    public_status = str(registry_entry.get("public_surface_status") or "").strip()
    if public_status != "hidden" or registry_entry.get("mall_entry_status") != "not_listed":
        raise HapticSignContractError("hapticsign registry entry must remain hidden and not_listed")
    if registry_entry.get("portfolio_ready") is not False:
        raise HapticSignContractError("hapticsign portfolio_ready must remain False")

    score_eligibility = str(score_record.get("eligibility") or "").strip()
    if score_eligibility not in ("registry_only", "private_hold"):
        raise HapticSignContractError(
            f"hapticsign score record must stay non-public (registry_only/private_hold), got {score_eligibility!r}"
        )
    if (
        score_record.get("advisory_only") is not True
        or score_record.get("grants_promotion") is not False
        or score_record.get("grants_token_or_access") is not False
    ):
        raise HapticSignContractError("hapticsign score record violated advisory-only invariants")

    return HapticSignRosterConsistencyReport(
        foundup_id=foundup_id,
        project_ticker=ticker,
        public_surface_status=public_status,
        score_eligibility=score_eligibility,
        is_public_excluded=True,
    )
