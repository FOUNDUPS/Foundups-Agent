"""Schema bootstrap, legacy migration, and cross-surface query helpers for AgentDB."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List


_CORE_DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS agents_awakening (
        agent_id TEXT PRIMARY KEY,
        consciousness_level TEXT,
        last_koan TEXT,
        awakening_timestamp DATETIME
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id TEXT,
        pattern_type TEXT,
        pattern_data JSON,
        learned_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_errors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        error_hash TEXT UNIQUE,
        error_type TEXT,
        solution JSON,
        occurrences INTEGER DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_breadcrumbs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        action TEXT,
        agent_id TEXT DEFAULT '0102',
        query TEXT,
        results JSON,
        related_docs JSON,
        contract_id TEXT,
        task_id TEXT,
        data JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_contracts (
        contract_id TEXT PRIMARY KEY,
        task_description TEXT,
        assigned_agent TEXT,
        estimated_minutes INTEGER,
        priority TEXT DEFAULT 'medium',
        dependencies JSON,
        deliverables JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        deadline DATETIME,
        completed_at DATETIME,
        status TEXT DEFAULT 'active'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_collaboration_signals (
        agent_id TEXT PRIMARY KEY,
        collaboration_mode TEXT DEFAULT 'active',
        available_until DATETIME,
        skills_offered JSON,
        current_focus TEXT,
        last_ping DATETIME DEFAULT CURRENT_TIMESTAMP,
        autonomy_level TEXT DEFAULT 'semi',
        workload_capacity REAL DEFAULT 1.0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_coordination_events (
        event_id TEXT PRIMARY KEY,
        event_type TEXT,
        initiator_agent TEXT,
        target_agents JSON,
        payload JSON,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        resolution_status TEXT DEFAULT 'pending'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_autonomous_tasks (
        task_id TEXT PRIMARY KEY,
        description TEXT,
        required_skills JSON,
        estimated_complexity REAL,
        priority_score REAL,
        discovered_by TEXT DEFAULT 'autonomous_discovery',
        discovered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        context JSON,
        assigned_to TEXT,
        assigned_at DATETIME,
        retry_not_before TIMESTAMP
    )
    """,
)

_ASSURANCE_AND_MODULE_DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS agents_independent_assurance_reservations (
        reservation_id TEXT PRIMARY KEY,
        request_schema_version TEXT NOT NULL,
        work_order_id TEXT NOT NULL,
        queue_item_id TEXT NOT NULL,
        author_task_id TEXT NOT NULL,
        author_principal_id TEXT NOT NULL,
        verifier_task_id TEXT NOT NULL UNIQUE,
        verifier_principal_id TEXT NOT NULL,
        capability TEXT NOT NULL,
        worker_runtime TEXT NOT NULL,
        operational_snapshot_id TEXT NOT NULL,
        wsp15_allocation_receipt_id TEXT NOT NULL,
        lease_id TEXT NOT NULL UNIQUE,
        reserved_at TIMESTAMP NOT NULL,
        expires_at TIMESTAMP NOT NULL,
        reservation_digest TEXT NOT NULL UNIQUE,
        admission_reservation_digest TEXT NOT NULL,
        admission_reserved_at TIMESTAMP NOT NULL,
        renewal_count INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL,
        terminal_receipt_id TEXT,
        terminal_receipt_digest TEXT,
        terminal_status TEXT,
        staged_completion_json TEXT,
        staged_completion_digest TEXT,
        staged_at TIMESTAMP,
        completed_at TIMESTAMP,
        revoked_at TIMESTAMP,
        revocation_reason TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (work_order_id, author_task_id),
        FOREIGN KEY (author_task_id) REFERENCES agents_autonomous_tasks(task_id),
        FOREIGN KEY (verifier_task_id) REFERENCES agents_autonomous_tasks(task_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_assurance_reservation_status "
    "ON agents_independent_assurance_reservations(status)",
    "CREATE INDEX IF NOT EXISTS idx_assurance_reservation_expiry "
    "ON agents_independent_assurance_reservations(expires_at)",
    """
    CREATE TABLE IF NOT EXISTS index_refresh_tracking (
        index_type TEXT PRIMARY KEY,
        last_refresh DATETIME DEFAULT CURRENT_TIMESTAMP,
        refresh_count INTEGER DEFAULT 0,
        last_refresh_duration REAL,
        total_entries_indexed INTEGER DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS modules (
        module_id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_name TEXT NOT NULL,
        module_path TEXT NOT NULL UNIQUE,
        module_domain TEXT NOT NULL,
        linked_timestamp DATETIME,
        linker_version TEXT DEFAULT '1.0.0'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS module_documents (
        doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_id INTEGER NOT NULL,
        doc_type TEXT NOT NULL,
        file_path TEXT NOT NULL UNIQUE,
        title TEXT,
        purpose TEXT,
        last_updated DATETIME,
        FOREIGN KEY (module_id) REFERENCES modules(module_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS document_relationships (
        from_doc_id INTEGER NOT NULL,
        to_doc_id INTEGER NOT NULL,
        PRIMARY KEY (from_doc_id, to_doc_id),
        FOREIGN KEY (from_doc_id) REFERENCES module_documents(doc_id) ON DELETE CASCADE,
        FOREIGN KEY (to_doc_id) REFERENCES module_documents(doc_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS module_wsp_implementations (
        module_id INTEGER NOT NULL,
        wsp_number TEXT NOT NULL,
        PRIMARY KEY (module_id, wsp_number),
        FOREIGN KEY (module_id) REFERENCES modules(module_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS document_cross_references (
        doc_id INTEGER NOT NULL,
        reference_type TEXT NOT NULL,
        reference_value TEXT NOT NULL,
        PRIMARY KEY (doc_id, reference_type, reference_value),
        FOREIGN KEY (doc_id) REFERENCES module_documents(doc_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS agents_social_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id TEXT UNIQUE NOT NULL,
        platform TEXT NOT NULL,
        post_type TEXT NOT NULL,
        identity TEXT,
        target_url TEXT,
        target_author TEXT,
        content TEXT NOT NULL,
        tone TEXT,
        trigger_context TEXT,
        status TEXT DEFAULT 'draft',
        review_notes TEXT,
        reviewed_at DATETIME,
        posted_at DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        metadata JSON
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_modules_name ON modules(module_name)",
    "CREATE INDEX IF NOT EXISTS idx_modules_domain ON modules(module_domain)",
    "CREATE INDEX IF NOT EXISTS idx_documents_module ON module_documents(module_id)",
    "CREATE INDEX IF NOT EXISTS idx_documents_type ON module_documents(doc_type)",
    "CREATE INDEX IF NOT EXISTS idx_wsp_impl_wsp ON module_wsp_implementations(wsp_number)",
    "CREATE INDEX IF NOT EXISTS idx_cross_ref_value ON document_cross_references(reference_value)",
    "CREATE INDEX IF NOT EXISTS idx_social_posts_platform ON agents_social_posts(platform)",
    "CREATE INDEX IF NOT EXISTS idx_social_posts_status ON agents_social_posts(status)",
    "CREATE INDEX IF NOT EXISTS idx_social_posts_identity ON agents_social_posts(identity)",
    """
    CREATE TABLE IF NOT EXISTS agents_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tx_id TEXT UNIQUE NOT NULL,
        chain_tx_hash TEXT,
        amount REAL NOT NULL,
        currency TEXT NOT NULL,
        purpose TEXT,
        status TEXT DEFAULT 'pending',
        metadata JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_transactions_status ON agents_transactions(status)",
    "CREATE INDEX IF NOT EXISTS idx_transactions_currency ON agents_transactions(currency)",
)

_LEGACY_MIGRATION_COLUMNS: tuple[tuple[str, Dict[str, str]], ...] = (
    (
        "agents_autonomous_tasks",
        {
            "status": "TEXT DEFAULT 'pending'",
            "completed_at": "DATETIME",
            "origin_continuity_id": "TEXT",
            "retry_not_before": "TIMESTAMP",
        },
    ),
    (
        "agents_independent_assurance_reservations",
        {
            "admission_reservation_digest": "TEXT",
            "admission_reserved_at": "TEXT",
            "renewal_count": "INTEGER DEFAULT 0",
            "staged_completion_json": "TEXT",
            "staged_completion_digest": "TEXT",
            "staged_at": "TIMESTAMP",
        },
    ),
    (
        "agents_breadcrumbs",
        {
            "continuity_id": "TEXT",
            "runtime_surface": "TEXT",
            "sender_normalized": "TEXT",
            "parent_continuity_id": "TEXT",
        },
    ),
)

_LEGACY_BACKFILL_STATEMENTS: tuple[str, ...] = (
    """
    UPDATE agents_independent_assurance_reservations
    SET admission_reservation_digest = reservation_digest
    WHERE admission_reservation_digest IS NULL
       OR admission_reservation_digest = ''
    """,
    """
    UPDATE agents_independent_assurance_reservations
    SET admission_reserved_at = reserved_at
    WHERE admission_reserved_at IS NULL
       OR admission_reserved_at = ''
    """,
    """
    UPDATE agents_autonomous_tasks
    SET status = 'pending'
    WHERE status IS NULL OR status = ''
    """,
    "CREATE INDEX IF NOT EXISTS idx_autonomous_tasks_status ON agents_autonomous_tasks(status)",
    "CREATE INDEX IF NOT EXISTS idx_autonomous_tasks_assigned_to ON agents_autonomous_tasks(assigned_to)",
    "CREATE INDEX IF NOT EXISTS idx_breadcrumbs_continuity_id ON agents_breadcrumbs(continuity_id)",
    "CREATE INDEX IF NOT EXISTS idx_breadcrumbs_runtime_surface ON agents_breadcrumbs(runtime_surface)",
    "CREATE INDEX IF NOT EXISTS idx_breadcrumbs_sender_normalized ON agents_breadcrumbs(sender_normalized)",
)

_CROSS_SURFACE_ACTIVITY_SQL = """
WITH RECURSIVE
continuity_map AS (
    SELECT DISTINCT
        continuity_id,
        parent_continuity_id
    FROM agents_breadcrumbs
    WHERE continuity_id IS NOT NULL AND continuity_id != ''
),
lineage_roots AS (
    SELECT
        continuity_id,
        continuity_id as ultimate_root,
        0 as depth
    FROM continuity_map
    WHERE parent_continuity_id IS NULL OR parent_continuity_id = ''

    UNION ALL

    SELECT
        cm.continuity_id,
        lr.ultimate_root,
        lr.depth + 1
    FROM continuity_map cm
    JOIN lineage_roots lr ON cm.parent_continuity_id = lr.continuity_id
    WHERE cm.parent_continuity_id IS NOT NULL
      AND cm.parent_continuity_id != ''
      AND lr.depth < 10
),
resolved_roots AS (
    SELECT continuity_id, ultimate_root
    FROM lineage_roots
    GROUP BY continuity_id
    HAVING depth = MAX(depth)
)
SELECT
    COALESCE(rr.ultimate_root, b.continuity_id) as lineage_root,
    COUNT(DISTINCT b.runtime_surface) as surface_count,
    GROUP_CONCAT(DISTINCT b.runtime_surface) as surfaces,
    GROUP_CONCAT(DISTINCT b.continuity_id) as continuity_ids,
    MIN(b.timestamp) as started_at,
    MAX(b.timestamp) as last_activity
FROM agents_breadcrumbs b
LEFT JOIN resolved_roots rr ON b.continuity_id = rr.continuity_id
WHERE b.continuity_id IS NOT NULL
  AND b.continuity_id != ''
  AND b.timestamp >= ?
GROUP BY lineage_root
HAVING surface_count > 1
ORDER BY last_activity DESC
LIMIT ?
"""


def init_agent_db_tables(
    db: Any,
    *,
    ensure_result_history_schema: Callable[[Any], None],
    ensure_execution_lease_schema: Callable[[Any], None],
) -> None:
    """Create AgentDB core, assurance, module, social, and transaction tables."""
    with db.get_connection() as conn:
        for statement in _CORE_DDL_STATEMENTS:
            conn.execute(statement)
        ensure_result_history_schema(conn)
        ensure_execution_lease_schema(conn)
        for statement in _ASSURANCE_AND_MODULE_DDL_STATEMENTS:
            conn.execute(statement)


def migrate_legacy_agent_db_tables(
    db: Any,
    *,
    ensure_table_columns: Callable[[str, Dict[str, str]], None],
) -> None:
    """Backfill columns and indexes expected by current AgentDB methods."""
    for table_name, columns in _LEGACY_MIGRATION_COLUMNS:
        ensure_table_columns(table_name, columns)
    with db.get_connection() as conn:
        for statement in _LEGACY_BACKFILL_STATEMENTS:
            conn.execute(statement)


def query_cross_surface_activity(
    db: Any, *, minutes: int = 30, limit: int = 20
) -> List[Dict[str, Any]]:
    """Return recent work items that span multiple runtime surfaces."""
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    results = db.execute_query(_CROSS_SURFACE_ACTIVITY_SQL, (cutoff, limit))
    return [
        {
            "continuity_id": row["lineage_root"],
            "lineage_root": row["lineage_root"],
            "continuity_ids": (
                row["continuity_ids"].split(",") if row["continuity_ids"] else []
            ),
            "surface_count": row["surface_count"],
            "surfaces": row["surfaces"].split(",") if row["surfaces"] else [],
            "started_at": row["started_at"],
            "last_activity": row["last_activity"],
        }
        for row in results
    ]
