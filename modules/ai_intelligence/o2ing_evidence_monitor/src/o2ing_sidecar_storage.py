# -*- coding: utf-8 -*-
"""Tamper-Evident Append-Only JSONL + SQLite WAL Evidence Store (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Persists strictly separated 7+1 layer `o2ing_sidecar_event.v1` records under git-ignored
`.data/o2ing_sidecar/<session_id>/` with SHA-256 hash-chaining, credential/PII redaction,
SQLite BEFORE UPDATE/DELETE immutability triggers, and crash/restart tail recovery.

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 71: Automatic secret, token, cookie, email, and MAC redaction before persistence.
  - WSP 97: Never merges layers or mutates recorded evidence.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

SIDECAR_SCHEMA_VERSION = "o2ing_sidecar_event.v1"
SIDECAR_SOFTWARE_VERSION = "0.2.0-yt-blood-s06"
GENESIS_PREV_SHA256 = "0" * 64

VALID_SOURCE_LAYERS = frozenset({
    "spoken_input",
    "stt_output",
    "generated_text",
    "tts_output",
    "history_persistence",
    "network_telemetry",
    "device_telemetry",
    "manual_annotation",
})

_REDACT_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\bsk-[0-9A-Za-z_-]{16,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bya29\.[0-9A-Za-z._-]{16,}\b"), "[REDACTED_OAUTH_TOKEN]"),
    (re.compile(r"\bgh[pousr]_[0-9A-Za-z]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\bBearer\s+[0-9A-Za-z._~+/=-]{12,}"), "Bearer [REDACTED_BEARER]"),
    (re.compile(r"(?i)\b(?:oauth_token|access_token|refresh_token|session_token|api_key)\s*[:=]\s*[^\s,;\"']+"), "[REDACTED_CREDENTIAL]"),
    (re.compile(r"(?i)\bCookie\s*:\s*[^\r\n\"']+"), "Cookie: [REDACTED_COOKIE]"),
    (re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"), "[REDACTED_MAC]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
)

_SENSITIVE_KEY_SUBSTRINGS = (
    "secret",
    "password",
    "passwd",
    "cookie",
    "oauth",
    "access_token",
    "refresh_token",
    "api_key",
    "private_key",
    "authorization",
)


def redact_sensitive_payload(value: Any) -> Any:
    """Recursively redact credentials, tokens, cookies, MACs, and emails without altering safe digits."""
    if isinstance(value, str):
        out = value
        for pat, repl in _REDACT_PATTERNS:
            out = pat.sub(repl, out)
        return out
    if isinstance(value, dict):
        cleaned: Dict[str, Any] = {}
        for k, v in value.items():
            k_str = str(k)
            k_low = k_str.lower()
            if any(sub in k_low for sub in _SENSITIVE_KEY_SUBSTRINGS):
                cleaned[k_str] = "[REDACTED_FIELD]"
            else:
                cleaned[k_str] = redact_sensitive_payload(v)
        return cleaned
    if isinstance(value, (list, tuple)):
        return [redact_sensitive_payload(item) for item in value]
    return value


def compute_event_sha256(record_without_hash: Dict[str, Any]) -> str:
    """Canonical deterministic SHA-256 over an event record (excluding `event_sha256`)."""
    body = {k: v for k, v in record_without_hash.items() if k != "event_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class O2ingSidecarStore:
    """Dual append-only JSONL + SQLite WAL tamper-evident store for one `O2ing` session."""

    def __init__(
        self,
        *,
        session_id: str,
        base_dir: Optional[Path | str] = None,
        software_version: str = SIDECAR_SOFTWARE_VERSION,
    ) -> None:
        clean_sid = re.sub(r"[^A-Za-z0-9_.-]", "_", str(session_id or "").strip())
        if not clean_sid:
            raise ValueError("session_id must be non-empty")
        self.session_id = clean_sid
        self.software_version = software_version
        root = Path(base_dir) if base_dir is not None else Path(".data") / "o2ing_sidecar"
        self.session_dir = root / self.session_id
        self.audio_dir = self.session_dir / "audio"
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)

        self.jsonl_path = self.session_dir / "events.jsonl"
        self.sqlite_path = self.session_dir / "events.sqlite3"
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False, timeout=10.0)
        self._init_sqlite_schema()
        self._event_count, self._tail_sha256, self._last_utc_ms = self._recover_existing_state()

    def _init_sqlite_schema(self) -> None:
        with self._conn:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS o2ing_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    schema TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    exchange_id TEXT NOT NULL,
                    event_id TEXT NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    timestamp_utc_ms INTEGER NOT NULL,
                    monotonic_ns INTEGER NOT NULL,
                    stream_offset_ms INTEGER,
                    source_layer TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    software_version TEXT NOT NULL,
                    prev_event_sha256 TEXT NOT NULL,
                    event_sha256 TEXT NOT NULL UNIQUE
                );
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_o2ing_ts ON o2ing_events(timestamp_utc_ms);"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_o2ing_layer ON o2ing_events(source_layer);"
            )
            self._conn.execute(
                """
                CREATE TRIGGER IF NOT EXISTS trg_o2ing_no_update
                BEFORE UPDATE ON o2ing_events
                BEGIN
                    SELECT RAISE(ABORT, 'O2ING_EVIDENCE_IMMUTABLE: UPDATE forbidden');
                END;
                """
            )
            self._conn.execute(
                """
                CREATE TRIGGER IF NOT EXISTS trg_o2ing_no_delete
                BEFORE DELETE ON o2ing_events
                BEGIN
                    SELECT RAISE(ABORT, 'O2ING_EVIDENCE_IMMUTABLE: DELETE forbidden');
                END;
                """
            )

    def _recover_existing_state(self) -> Tuple[int, str, int]:
        """Recover hash-chain tail from SQLite/JSONL on session resume and repair missing JSONL tail if needed."""
        cur = self._conn.cursor()
        rows = cur.execute(
            """
            SELECT schema, session_id, exchange_id, event_id, event_type,
                   timestamp_utc_ms, monotonic_ns, stream_offset_ms, source_layer,
                   payload_json, confidence, software_version, prev_event_sha256, event_sha256
            FROM o2ing_events ORDER BY seq ASC
            """
        ).fetchall()

        jsonl_lines: List[str] = []
        if self.jsonl_path.is_file():
            jsonl_lines = [
                ln for ln in self.jsonl_path.read_text(encoding="utf-8").splitlines() if ln.strip()
            ]

        # If crash happened after SQLite commit before JSONL flush, append missing lines deterministically
        if len(rows) > len(jsonl_lines):
            with open(self.jsonl_path, "ab") as fh:
                for row in rows[len(jsonl_lines):]:
                    rec = self._row_to_dict(row)
                    fh.write((json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8"))

        if not rows:
            return (0, GENESIS_PREV_SHA256, 0)
        last_row = rows[-1]
        return (len(rows), str(last_row[13]), int(last_row[5]))

    @staticmethod
    def _row_to_dict(row: Tuple[Any, ...]) -> Dict[str, Any]:
        return {
            "schema": str(row[0]),
            "session_id": str(row[1]),
            "exchange_id": str(row[2]),
            "event_id": str(row[3]),
            "event_type": str(row[4]),
            "timestamp_utc_ms": int(row[5]),
            "monotonic_ns": int(row[6]),
            "stream_offset_ms": None if row[7] is None else int(row[7]),
            "source_layer": str(row[8]),
            "payload": json.loads(str(row[9])),
            "confidence": float(row[10]),
            "software_version": str(row[11]),
            "prev_event_sha256": str(row[12]),
            "event_sha256": str(row[13]),
        }

    @property
    def event_count(self) -> int:
        with self._lock:
            return self._event_count

    @property
    def tail_sha256(self) -> str:
        with self._lock:
            return self._tail_sha256

    def append_event(
        self,
        *,
        source_layer: str,
        event_type: str,
        payload: Dict[str, Any],
        exchange_id: str = "ex_0000",
        confidence: float = 1.0,
        timestamp_utc_ms: Optional[int] = None,
        monotonic_ns: Optional[int] = None,
        stream_offset_ms: Optional[int] = None,
        event_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Append one redacted, hash-chained evidence record to both SQLite WAL and UTF-8 JSONL."""
        layer = str(source_layer or "").strip()
        if layer not in VALID_SOURCE_LAYERS:
            raise ValueError(f"Invalid source_layer {layer!r}; expected one of {sorted(VALID_SOURCE_LAYERS)}")
        ev_type = str(event_type or "").strip()
        if not ev_type:
            raise ValueError("event_type must be non-empty")

        safe_payload = redact_sensitive_payload(dict(payload or {}))
        conf = round(max(0.0, min(1.0, float(confidence))), 6)

        with self._lock:
            raw_utc_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            # Preserve monotonic non-decreasing UTC ms ordering only when wall-clock auto-stamped;
            # preserve explicit caller timestamps verbatim so out-of-order segment anomalies remain observable!
            if timestamp_utc_ms is None and raw_utc_ms < self._last_utc_ms:
                raw_utc_ms = self._last_utc_ms
            if raw_utc_ms > self._last_utc_ms:
                self._last_utc_ms = raw_utc_ms

            mono_ns = int(time.monotonic_ns()) if monotonic_ns is None else int(monotonic_ns)
            eid = str(event_id or f"ev_{self._event_count + 1:06d}_{uuid.uuid4().hex[:8]}")
            prev_hash = self._tail_sha256

            record: Dict[str, Any] = {
                "schema": SIDECAR_SCHEMA_VERSION,
                "session_id": self.session_id,
                "exchange_id": str(exchange_id or "ex_0000"),
                "event_id": eid,
                "event_type": ev_type,
                "timestamp_utc_ms": raw_utc_ms,
                "monotonic_ns": mono_ns,
                "stream_offset_ms": None if stream_offset_ms is None else int(stream_offset_ms),
                "source_layer": layer,
                "payload": safe_payload,
                "confidence": conf,
                "software_version": self.software_version,
                "prev_event_sha256": prev_hash,
            }
            ev_hash = compute_event_sha256(record)
            record["event_sha256"] = ev_hash

            payload_json = json.dumps(safe_payload, ensure_ascii=False, sort_keys=True)
            with self._conn:
                self._conn.execute(
                    """
                    INSERT INTO o2ing_events (
                        schema, session_id, exchange_id, event_id, event_type,
                        timestamp_utc_ms, monotonic_ns, stream_offset_ms, source_layer,
                        payload_json, confidence, software_version, prev_event_sha256, event_sha256
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record["schema"],
                        record["session_id"],
                        record["exchange_id"],
                        record["event_id"],
                        record["event_type"],
                        record["timestamp_utc_ms"],
                        record["monotonic_ns"],
                        record["stream_offset_ms"],
                        record["source_layer"],
                        payload_json,
                        record["confidence"],
                        record["software_version"],
                        record["prev_event_sha256"],
                        record["event_sha256"],
                    ),
                )

            line_bytes = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
            with open(self.jsonl_path, "ab") as fh:
                fh.write(line_bytes)

            self._event_count += 1
            self._tail_sha256 = ev_hash
            return record

    def list_events(self, *, source_layer: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.cursor()
            if source_layer:
                rows = cur.execute(
                    """
                    SELECT schema, session_id, exchange_id, event_id, event_type,
                           timestamp_utc_ms, monotonic_ns, stream_offset_ms, source_layer,
                           payload_json, confidence, software_version, prev_event_sha256, event_sha256
                    FROM o2ing_events WHERE source_layer = ? ORDER BY seq ASC
                    """,
                    (source_layer,),
                ).fetchall()
            else:
                rows = cur.execute(
                    """
                    SELECT schema, session_id, exchange_id, event_id, event_type,
                           timestamp_utc_ms, monotonic_ns, stream_offset_ms, source_layer,
                           payload_json, confidence, software_version, prev_event_sha256, event_sha256
                    FROM o2ing_events ORDER BY seq ASC
                    """
                ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def verify_integrity(self) -> Dict[str, Any]:
        """Verify 1-to-1 SQLite<->JSONL parity and unbroken SHA-256 hash chain."""
        with self._lock:
            sql_events = self.list_events()
            jsonl_events: List[Dict[str, Any]] = []
            if self.jsonl_path.is_file():
                for ln in self.jsonl_path.read_text(encoding="utf-8").splitlines():
                    if ln.strip():
                        jsonl_events.append(json.loads(ln))

            parity_ok = len(sql_events) == len(jsonl_events)
            expected_prev = GENESIS_PREV_SHA256
            chain_ok = True
            broken_at: Optional[str] = None
            out_of_order_events: List[str] = []
            prev_ts: Optional[int] = None

            for idx, ev in enumerate(sql_events):
                recomputed = compute_event_sha256(ev)
                if idx < len(jsonl_events):
                    j_ev = jsonl_events[idx]
                    j_recomputed = compute_event_sha256(j_ev)
                    if (
                        j_ev.get("event_sha256") != ev.get("event_sha256")
                        or j_ev.get("prev_event_sha256") != expected_prev
                        or j_recomputed != recomputed
                    ):
                        parity_ok = False
                        chain_ok = False
                        broken_at = str(ev.get("event_id"))
                        break
                if ev.get("prev_event_sha256") != expected_prev or ev.get("event_sha256") != recomputed:
                    chain_ok = False
                    broken_at = str(ev.get("event_id"))
                    break
                expected_prev = recomputed
                ts = int(ev.get("timestamp_utc_ms", 0))
                if prev_ts is not None and ts < prev_ts:
                    out_of_order_events.append(str(ev.get("event_id")))
                prev_ts = ts

            return {
                "ok": bool(parity_ok and chain_ok),
                "sqlite_count": len(sql_events),
                "jsonl_count": len(jsonl_events),
                "sqlite_jsonl_parity": parity_ok,
                "hash_chain_valid": chain_ok,
                "broken_at_event_id": broken_at,
                "head_sha256": expected_prev,
                "out_of_order_event_ids": out_of_order_events,
            }

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass
