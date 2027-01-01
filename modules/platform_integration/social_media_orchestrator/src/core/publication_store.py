"""Durable claims and provider receipts owned by the social orchestrator.

This table shares the stream registry's database, without changing stream rows.
A claimed write never expires into permission to send again. An unresolved write
must be reconciled. A known provider ID never permits another upload.
"""

from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import time
import uuid


DEFAULT_DB_PATH = (
    Path(__file__).resolve().parents[2] / "memory" / "orchestrator_posted_streams.db"
)
_DAY_SECONDS = 24 * 60 * 60
_KEY = "account = ? AND campaign_id = ? AND job_id = ?"
_CAMPAIGN_KEY = """platform=? AND account_id=? AND asset_sha256=?
                   AND payload_hash=? AND claim_token=?"""


class PublicationStore:
    """A strict SQLite receipt owner; errors propagate to the publishing gate."""

    def __init__(self, db_path=None):
        self.path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        if str(self.path) == ":memory:" or str(self.path).startswith("file:"):
            raise ValueError("A durable publication database is required")

    @contextmanager
    def _transaction(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=5, isolation_level=None)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA synchronous = FULL")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS x_publications (
                    account TEXT NOT NULL, provider_user_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL, job_id TEXT NOT NULL,
                    content_hash TEXT NOT NULL, claim_token TEXT NOT NULL,
                    status TEXT NOT NULL, created_at REAL NOT NULL,
                    updated_at REAL NOT NULL, post_id TEXT,
                    verified_at REAL, error TEXT,
                    PRIMARY KEY (account, campaign_id, job_id)
                )
            """)
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.commit()
            except BaseException:
                conn.rollback()
                raise

    def claim(self, account, provider_user_id, campaign_id, job_id, content_hash):
        """Reserve one write atomically, or return the existing immutable binding."""
        key = (account, campaign_id, job_id)
        with self._transaction() as conn:
            row = conn.execute(
                f"SELECT * FROM x_publications WHERE {_KEY}", key
            ).fetchone()
            if row is not None:
                return self._existing(dict(row), provider_user_id, content_hash)
            now = time.time()
            blocked = conn.execute("""
                SELECT 1 FROM x_publications
                WHERE provider_user_id = ? AND campaign_id = ?
                  AND (created_at > ? OR status != 'verified') LIMIT 1
            """, (provider_user_id, campaign_id, now - _DAY_SECONDS)).fetchone()
            if blocked:
                return {"decision": "rate_limited"}
            row = dict(account=account, provider_user_id=provider_user_id,
                       campaign_id=campaign_id, job_id=job_id,
                       content_hash=content_hash, claim_token=uuid.uuid4().hex,
                       status="publishing", created_at=now, updated_at=now,
                       post_id=None, verified_at=None, error=None)
            conn.execute("""
                INSERT INTO x_publications
                (account, provider_user_id, campaign_id, job_id, content_hash,
                 claim_token, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(row[k] for k in (
                "account", "provider_user_id", "campaign_id", "job_id",
                "content_hash", "claim_token", "status", "created_at", "updated_at"
            )))
            return {**row, "decision": "claimed"}

    @staticmethod
    def _existing(row, provider_user_id, content_hash):
        if row["provider_user_id"] != provider_user_id:
            decision = "account_conflict"
        elif row["content_hash"] != content_hash:
            decision = "content_conflict"
        elif row["status"] == "verified" and row["post_id"]:
            decision = "already_verified"
        elif row["post_id"]:
            decision = "readback"
        else:
            decision = "outcome_unknown"
        return {**row, "decision": decision}

    @staticmethod
    def _binding(claim):
        return tuple(claim[k] for k in (
            "account", "campaign_id", "job_id", "provider_user_id",
            "content_hash", "claim_token"
        ))

    def record_post_id(self, claim, post_id):
        """Persist the returned ID before any readback or success report."""
        with self._transaction() as conn:
            cursor = conn.execute(f"""
                UPDATE x_publications
                SET post_id = ?, status = 'readback_pending', updated_at = ?
                WHERE {_KEY} AND provider_user_id = ? AND content_hash = ?
                  AND claim_token = ? AND status = 'publishing' AND post_id IS NULL
            """, (post_id, time.time(), *self._binding(claim)))
            if cursor.rowcount != 1:
                raise RuntimeError("Publication claim no longer matches")

    def record_unknown(self, claim):
        """Block retries when create may have reached the provider."""
        with self._transaction() as conn:
            cursor = conn.execute(f"""
                UPDATE x_publications
                SET status = 'outcome_unknown', error = 'create_outcome_unknown',
                    updated_at = ?
                WHERE {_KEY} AND provider_user_id = ? AND content_hash = ?
                  AND claim_token = ? AND post_id IS NULL
            """, (time.time(), *self._binding(claim)))
            if cursor.rowcount != 1:
                raise RuntimeError("Publication claim no longer matches")

    def record_readback(self, claim, post_id, *, verified, error=None):
        """Retain evidence without downgrading a concurrently verified receipt."""
        now = time.time()
        with self._transaction() as conn:
            cursor = conn.execute(f"""
                UPDATE x_publications SET
                    status = CASE WHEN status = 'verified' THEN status ELSE ? END,
                    verified_at = CASE WHEN ? THEN ? ELSE verified_at END,
                    error = CASE WHEN status = 'verified' THEN NULL ELSE ? END,
                    updated_at = ?
                WHERE {_KEY} AND provider_user_id = ? AND content_hash = ?
                  AND claim_token = ? AND post_id = ?
            """, ("verified" if verified else "readback_pending", verified, now,
                  error, now, *self._binding(claim), post_id))
            if cursor.rowcount != 1:
                raise RuntimeError("Publication receipt no longer matches")

    @staticmethod
    def _campaign_table(conn):
        conn.execute("""CREATE TABLE IF NOT EXISTS video_campaign_publications (
            platform TEXT NOT NULL, account_id TEXT NOT NULL,
            asset_sha256 TEXT NOT NULL, payload_hash TEXT NOT NULL,
            claim_token TEXT NOT NULL, status TEXT NOT NULL,
            provider_id TEXT, receipt_json TEXT,
            disclosure_echo INTEGER, disclosure_attempt TEXT, disclosure_ack_at REAL,
            disclosure_status_digest TEXT,
            created_at REAL NOT NULL, updated_at REAL NOT NULL,
            PRIMARY KEY (platform, account_id, asset_sha256))""")
        # Migrate under BEGIN IMMEDIATE. Old uploads have no inferred acknowledgement.
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(video_campaign_publications)")}
        if "disclosure_echo" not in columns:
            conn.execute("ALTER TABLE video_campaign_publications ADD COLUMN disclosure_echo INTEGER")
        if "disclosure_attempt" not in columns:
            conn.execute("ALTER TABLE video_campaign_publications ADD COLUMN disclosure_attempt TEXT")
        if "disclosure_ack_at" not in columns:
            conn.execute("ALTER TABLE video_campaign_publications ADD COLUMN disclosure_ack_at REAL")
        if "disclosure_status_digest" not in columns:
            conn.execute("ALTER TABLE video_campaign_publications ADD COLUMN disclosure_status_digest TEXT")

    @staticmethod
    def _campaign_existing(row, payload_hash):
        if row is None:
            return None
        result = dict(row)
        echo = result.get("disclosure_echo")
        if echo is not None and (type(echo) is not int or echo not in (0, 1)
                                 or not result.get("disclosure_ack_at") or not result["provider_id"]
                                 or (result.get("disclosure_attempt") and not result.get("disclosure_status_digest"))):
            raise RuntimeError("Invalid disclosure acknowledgement")
        result["disclosure_echo"] = None if echo is None else bool(echo)
        result.setdefault("disclosure_attempt", None)
        result["decision"] = ("content_conflict" if row["payload_hash"] != payload_hash
                              else "readback" if row["provider_id"] else "outcome_unknown")
        return result

    def campaign_lookup(self, platform, account_id, asset_sha256, payload_hash):
        """Read an existing claim without creating a database, table, or write lease."""
        if not self.path.exists():
            return None
        with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='video_campaign_publications'").fetchone():
                return None
            row = conn.execute("""SELECT * FROM video_campaign_publications
                WHERE platform=? AND account_id=? AND asset_sha256=?""",
                (platform, account_id, asset_sha256)).fetchone()
            return self._campaign_existing(row, payload_hash)

    def campaign_claim(self, platform, account_id, asset_sha256, payload_hash):
        """Reserve an asset/account once across campaign names; unknown never expires."""
        with self._transaction() as conn:
            self._campaign_table(conn)
            key = (platform, account_id, asset_sha256)
            old = conn.execute("""SELECT * FROM video_campaign_publications
                WHERE platform=? AND account_id=? AND asset_sha256=?""", key).fetchone()
            if old:
                return self._campaign_existing(old, payload_hash)
            token = uuid.uuid4().hex
            conn.execute("""INSERT INTO video_campaign_publications
                (platform,account_id,asset_sha256,payload_hash,claim_token,status,created_at,updated_at)
                VALUES (?,?,?,?,?,'publishing',?,?)""", (*key, payload_hash, token, time.time(), time.time()))
            return dict(platform=platform, account_id=account_id, asset_sha256=asset_sha256,
                        payload_hash=payload_hash, claim_token=token, decision="claimed")

    @staticmethod
    def _campaign_binding(claim):
        return tuple(claim[k] for k in ("platform", "account_id", "asset_sha256",
                                        "payload_hash", "claim_token"))

    def campaign_begin(self, claim):
        """Consume this grant once immediately before the provider write."""
        with self._transaction() as conn:
            cursor = conn.execute(f"""UPDATE video_campaign_publications
                SET status='in_flight',updated_at=?
                WHERE {_CAMPAIGN_KEY} AND status='publishing' AND provider_id IS NULL""",
                (time.time(), *self._campaign_binding(claim)))
            if cursor.rowcount != 1:
                raise RuntimeError("Campaign grant already consumed or changed")

    def campaign_record_upload(self, claim, provider_id, disclosure_echo):
        """Atomically bind a returned ID and its actual write echo before readback."""
        if not provider_id or (disclosure_echo is not None and type(disclosure_echo) is not bool):
            raise ValueError("Invalid campaign upload result")
        now = time.time()
        with self._transaction() as conn:
            cursor = conn.execute(f"""UPDATE video_campaign_publications
                SET provider_id=?, disclosure_echo=?, disclosure_ack_at=?, status='outcome_unknown', updated_at=?
                WHERE {_CAMPAIGN_KEY} AND status='in_flight' AND provider_id IS NULL""",
                (provider_id, disclosure_echo, None if disclosure_echo is None else now,
                 now, *self._campaign_binding(claim)))
            if cursor.rowcount != 1:
                raise RuntimeError("Campaign upload binding changed")

    def campaign_begin_disclosure(self, claim, status_digest):
        """Consume a separate one-shot operation without changing the upload claim."""
        attempt = uuid.uuid4().hex
        with self._transaction() as conn:
            self._campaign_table(conn)
            cursor = conn.execute(f"""UPDATE video_campaign_publications
                SET disclosure_attempt=?, disclosure_status_digest=?, updated_at=?
                WHERE {_CAMPAIGN_KEY} AND provider_id=? AND status='outcome_unknown'
                    AND disclosure_echo IS NULL AND disclosure_attempt IS NULL AND receipt_json IS NULL
                    AND (SELECT COUNT(*) FROM video_campaign_publications
                         WHERE platform=? AND provider_id=?)=1""",
                (attempt, status_digest, time.time(), *self._campaign_binding(claim), claim["provider_id"],
                 claim["platform"], claim["provider_id"]))
            if cursor.rowcount != 1:
                raise RuntimeError("Campaign disclosure already attempted or binding changed")
        return attempt

    def campaign_record_disclosure(self, claim, attempt, provider_id, echo):
        """A failed, missing or wrong-ID response leaves the attempt consumed."""
        if provider_id != claim["provider_id"] or type(echo) is not bool:
            raise ValueError("Disclosure acknowledgement unavailable")
        now = time.time()
        with self._transaction() as conn:
            cursor = conn.execute(f"""UPDATE video_campaign_publications
                SET disclosure_echo=?, disclosure_ack_at=?, updated_at=?
                WHERE {_CAMPAIGN_KEY} AND provider_id=? AND disclosure_attempt=?
                    AND disclosure_echo IS NULL""",
                (echo, now, now, *self._campaign_binding(claim), provider_id, attempt))
            if cursor.rowcount != 1:
                raise RuntimeError("Campaign disclosure binding changed")

    def campaign_observe(self, claim, *, provider_id=None, receipt=None, verified=False):
        """Readback can neither supply a provider ID nor change a write echo."""
        with self._transaction() as conn:
            if verified:
                current = conn.execute(f"""SELECT * FROM video_campaign_publications
                    WHERE {_CAMPAIGN_KEY} AND provider_id=?""",
                    (*self._campaign_binding(claim), provider_id)).fetchone()
                row = self._campaign_existing(current, claim["payload_hash"])
                if (not row or row["disclosure_echo"] is None or not receipt
                        or receipt.get("provider_id") != provider_id
                        or receipt.get("account_id") != claim["account_id"]
                        or receipt.get("contains_synthetic_media_echo") is not row["disclosure_echo"]):
                    raise RuntimeError("Campaign verification evidence missing")
            cursor = conn.execute(f"""UPDATE video_campaign_publications SET
                receipt_json=COALESCE(?,receipt_json),
                status=CASE WHEN status='verified' THEN status ELSE ? END,
                updated_at=?
                WHERE {_CAMPAIGN_KEY} AND provider_id IS ?""",
                (json.dumps(receipt) if receipt is not None else None,
                 "verified" if verified else "outcome_unknown", time.time(),
                 *self._campaign_binding(claim), provider_id))
            if cursor.rowcount != 1:
                raise RuntimeError("Campaign receipt binding changed")

    @classmethod
    def _asset_parent(cls, conn, claim):
        row = conn.execute(f"""SELECT * FROM video_campaign_publications
            WHERE {_CAMPAIGN_KEY} AND provider_id=? AND status='verified'
            AND disclosure_echo IS NOT NULL AND receipt_json IS NOT NULL
            AND (SELECT COUNT(*) FROM video_campaign_publications WHERE platform=? AND provider_id=?)=1""",
            (*cls._campaign_binding(claim), claim["provider_id"], claim["platform"], claim["provider_id"])).fetchone()
        current = cls._campaign_existing(row, claim["payload_hash"])
        if not current or any(current[key] != claim[key] for key in (
                "disclosure_echo", "disclosure_ack_at", "disclosure_attempt", "disclosure_status_digest", "receipt_json")):
            raise RuntimeError("Campaign asset parent changed")
        receipt = json.loads(current["receipt_json"])
        if (receipt.get("visibility") != "private" or receipt.get("publish_at") is not None
                or receipt.get("provider_id") != claim["provider_id"] or receipt.get("account_id") != claim["account_id"]
                or receipt.get("contains_synthetic_media_echo") is not current["disclosure_echo"]):
            raise RuntimeError("Verified private receipt required")

    def campaign_asset_lookup(self, claim, revision, action):
        """Find a retained attempt without reserving a write or creating a database."""
        with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            self._asset_parent(conn, claim)
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='video_campaign_assets'").fetchone():
                return None
            row = conn.execute("""SELECT * FROM video_campaign_assets
                WHERE platform=? AND account_id=? AND provider_id=? AND action=?""",
                (claim["platform"], claim["account_id"], claim["provider_id"], action)).fetchone()
            if row and (self._campaign_binding(row) != self._campaign_binding(claim) or row["revision"] != revision):
                raise RuntimeError("Campaign asset binding changed")
            return dict(row) if row else None

    def campaign_begin_asset(self, claim, revision, action, asset):
        """Reserve once per receiving video and operation, even across file changes."""
        if action not in {"attach_captions", "attach_thumbnail"} or claim["platform"] != "youtube":
            raise ValueError("Unsupported asset action")
        attempt = uuid.uuid4().hex
        with self._transaction() as conn:
            self._asset_parent(conn, claim)
            conn.execute("""CREATE TABLE IF NOT EXISTS video_campaign_assets (
                platform TEXT NOT NULL, account_id TEXT NOT NULL, asset_sha256 TEXT NOT NULL,
                payload_hash TEXT NOT NULL, claim_token TEXT NOT NULL, provider_id TEXT NOT NULL,
                revision TEXT NOT NULL, action TEXT NOT NULL, asset_json TEXT NOT NULL,
                attempt TEXT NOT NULL, created_at REAL NOT NULL, ack_json TEXT, ack_at REAL,
                receipt_json TEXT, verified_at REAL,
                PRIMARY KEY (platform, account_id, provider_id, action))""")
            conn.execute("""INSERT INTO video_campaign_assets
                (platform, account_id, asset_sha256, payload_hash, claim_token, provider_id,
                 revision, action, asset_json, attempt, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (*self._campaign_binding(claim), claim["provider_id"], revision, action,
                 json.dumps(asset, sort_keys=True), attempt, time.time()))
        return attempt

    def campaign_asset_observe(self, claim, row, *, ack=None, receipt=None):
        """Persist the first write response before allowing a separate readback receipt."""
        if (ack is None) == (receipt is None):
            raise ValueError("Separate asset acknowledgement and readback required")
        with self._transaction() as conn:
            self._asset_parent(conn, claim)
            cursor = conn.execute(f"""UPDATE video_campaign_assets SET
                ack_json=COALESCE(ack_json,?), ack_at=COALESCE(ack_at,?),
                receipt_json=COALESCE(?,receipt_json), verified_at=COALESCE(?,verified_at)
                WHERE {_CAMPAIGN_KEY} AND provider_id=? AND revision=? AND action=?
                    AND asset_json=? AND attempt=? AND ack_json IS ?""",
                (json.dumps(ack) if ack is not None else None, time.time(),
                 json.dumps(receipt) if receipt is not None else None, time.time() if receipt else None,
                 *self._campaign_binding(claim), claim["provider_id"], row["revision"], row["action"],
                 row["asset_json"], row["attempt"], None if ack is not None else row["ack_json"]))
            if cursor.rowcount != 1 or (receipt is not None and not row["ack_json"]):
                raise RuntimeError("Campaign asset receipt binding changed")
