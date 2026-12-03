"""Tests for OpenClaw memory queries (P0: openclaw_memory_queries)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from modules.communication.moltbot_bridge.src.openclaw_execution_routes import (
    _try_memory_query,
)
from modules.communication.moltbot_bridge.src.openclaw_memory_queries import (
    query_decisions,
    query_past_work,
    query_recent_sessions,
    query_unresolved_work,
    search_breadcrumbs,
)


@pytest.fixture
def mock_dae(tmp_path):
    """Create a mock DAE with workspace directory."""
    dae = MagicMock()
    dae.repo_root = tmp_path

    # Create workspace structure
    workspace = tmp_path / "modules/communication/moltbot_bridge/workspace"
    memory_dir = workspace / "memory"
    reports_dir = workspace / "reports"
    memory_dir.mkdir(parents=True)
    reports_dir.mkdir(parents=True)

    return dae


class TestDecisionQuery:
    """Tests for 'what did we decide about X' queries."""

    def test_decision_query_finds_matching_memory(self, mock_dae, tmp_path):
        """Decision query returns matches with provenance."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        # Create a memory note about hermes
        (memory_dir / "2026-03-23-hermes-decision.md").write_text(
            "# Hermes Native Roadmap\n\n"
            "Decision:\n"
            "- do not adopt Hermes runtime ownership\n"
            "- do adopt Hermes patterns natively\n",
            encoding="utf-8",
        )

        result = _try_memory_query(mock_dae, "what did we decide about hermes?")

        assert result is not None
        assert "hermes" in result.lower()
        assert "Decision" in result or "decision" in result.lower()
        # Handle both Unix and Windows path separators
        assert "2026-03-23-hermes-decision.md" in result

    def test_decision_query_insufficient_evidence(self, mock_dae, tmp_path):
        """Decision query returns explicit insufficient-evidence response."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        # Create unrelated memory note
        (memory_dir / "2026-03-23-unrelated.md").write_text(
            "# Unrelated Topic\n\nSome other content.\n",
            encoding="utf-8",
        )

        result = _try_memory_query(mock_dae, "what did we decide about blockchain layer?")

        assert result is not None
        assert "No decisions found" in result
        assert "blockchain layer" in result
        assert "insufficient" in result.lower() or "no matching" in result.lower()


class TestUnresolvedWorkQuery:
    """Tests for 'show unresolved work' queries."""

    def test_unresolved_work_from_queue(self, mock_dae, tmp_path):
        """Unresolved work query reads from native queue."""
        reports_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        queue_status = {
            "next_ready": [
                {"title": "Expose memory queries", "priority": "P0"}
            ],
            "next_audit": [
                {"title": "Session recall search", "priority": "P0"}
            ],
        }
        (reports_dir / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps(queue_status), encoding="utf-8"
        )

        result = _try_memory_query(mock_dae, "show unresolved work")

        assert result is not None
        assert "Unresolved Work" in result
        assert "Expose memory queries" in result
        assert "P0" in result
        assert "native_queue" in result

    def test_unresolved_work_from_self_research(self, mock_dae, tmp_path):
        """Unresolved work includes self-research update candidates."""
        reports_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        # Empty queue
        (reports_dir / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps({"next_ready": [], "next_audit": []}), encoding="utf-8"
        )

        # Self-research with candidates
        research_status = {
            "update_candidates": [
                {"title": "Review grant changes", "mps": {"priority": "P1"}}
            ]
        }
        (reports_dir / "openclaw_self_research_status.json").write_text(
            json.dumps(research_status), encoding="utf-8"
        )

        result = _try_memory_query(mock_dae, "show pending work")

        assert result is not None
        assert "Review grant changes" in result
        assert "self_research" in result

    def test_unresolved_work_empty(self, mock_dae, tmp_path):
        """Unresolved work returns explicit empty response when nothing pending."""
        reports_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        # Empty queue and research
        (reports_dir / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps({"next_ready": [], "next_audit": []}), encoding="utf-8"
        )
        (reports_dir / "openclaw_self_research_status.json").write_text(
            json.dumps({"update_candidates": []}), encoding="utf-8"
        )

        result = _try_memory_query(mock_dae, "what unresolved work is left?")

        assert result is not None
        assert "No unresolved records in the available snapshot previews" in result
        assert "native_queue: available-empty" in result
        assert "self_research: available-empty" in result
        assert "not a complete backlog" in result

    def test_missing_sources_are_unknown(self, mock_dae):
        result = query_unresolved_work(mock_dae)
        assert "coverage is unknown" in result
        assert "native_queue: missing; projected records: unknown" in result
        assert "self_research: missing; projected records: unknown" in result
        assert "No unresolved work found" not in result
        assert "Either all work is complete" not in result

    @pytest.mark.parametrize("source", ["native_queue", "self_research"])
    @pytest.mark.parametrize("failure", ["missing", "unreadable", "invalid"])
    def test_peer_failure_preserves_valid_results(self, mock_dae, tmp_path, monkeypatch,
                                                caplog, source, failure):
        reports = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        queue = reports / "openclaw_native_execution_queue_status.json"
        research = reports / "openclaw_self_research_status.json"
        queue.write_text(json.dumps({"next_ready": [{"title": "Queue work", "priority": "P0"}],
                                     "next_audit": []}), encoding="utf-8")
        research.write_text(json.dumps({"update_candidates": [
            {"title": "Research work", "mps": {"priority": "P1"}}]}), encoding="utf-8")
        failed = queue if source == "native_queue" else research
        private = "PRIVATE_SENTINEL_C:/private/operator.json"
        if failure == "missing":
            failed.unlink()
        elif failure == "invalid":
            failed.write_text('{"private": "' + private, encoding="utf-8")
        else:
            import builtins
            original_open = builtins.open

            def fail_selected(path, *args, **kwargs):
                if Path(path) == failed:
                    raise PermissionError(private)
                return original_open(path, *args, **kwargs)

            monkeypatch.setattr(builtins, "open", fail_selected)
        with caplog.at_level("DEBUG"):
            result = query_unresolved_work(mock_dae)
        assert f"{source}: {failure}; projected records: unknown" in result
        assert ("Research work" if source == "native_queue" else "Queue work") in result
        assert "freshness: unknown" in result
        assert private not in result + caplog.text
        assert str(tmp_path) not in result + caplog.text

    @pytest.mark.parametrize("payload", [None, [], {}, {"next_ready": []},
        {"next_ready": {}, "next_audit": []}, {"next_ready": [None], "next_audit": []},
        {"next_ready": [{"title": {"private": "PRIVATE_SENTINEL"}}], "next_audit": []},
        {"next_ready": [{"priority": ["PRIVATE_SENTINEL"]}], "next_audit": []}])
    def test_invalid_queue_schema_is_not_empty(self, mock_dae, tmp_path, payload, caplog):
        path = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        (path / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps(payload), encoding="utf-8")
        result = query_unresolved_work(mock_dae)
        assert "native_queue: invalid; projected records: unknown" in result
        assert "coverage is unknown" in result
        assert "PRIVATE_SENTINEL" not in result + caplog.text

    @pytest.mark.parametrize("rows", [None, {}, [None], [{"mps": None}],
        [{"mps": {"priority": {"private": "PRIVATE_SENTINEL"}}}],
        [{"title": ["PRIVATE_SENTINEL"]}]])
    def test_invalid_research_schema_is_not_empty(self, mock_dae, tmp_path, rows, caplog):
        path = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        (path / "openclaw_self_research_status.json").write_text(
            json.dumps({"update_candidates": rows}), encoding="utf-8")
        result = query_unresolved_work(mock_dae)
        assert "self_research: invalid; projected records: unknown" in result
        assert "PRIVATE_SENTINEL" not in result + caplog.text

    def test_invalid_utf8_is_not_empty(self, mock_dae, tmp_path):
        path = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        (path / "openclaw_native_execution_queue_status.json").write_bytes(b"\xff")
        assert "native_queue: invalid" in query_unresolved_work(mock_dae)

    @pytest.mark.parametrize("timestamp,expected", [
        (None, "unknown"), ("PRIVATE_SENTINEL_C:/private", "unknown"),
        ({"private": "PRIVATE_SENTINEL"}, "unknown"), ("2026-11-15T12:00:00", "unknown"),
        ("2026-11-15T12:00:00+09:00", "2026-11-15T03:00:00Z")])
    def test_generation_time_is_bounded_metadata(self, mock_dae, tmp_path, timestamp, expected):
        path = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        payload = {"next_ready": [], "next_audit": [], "generated_on": timestamp,
                   "repo_root": "PRIVATE_SENTINEL", "diagnostics": "PRIVATE_SENTINEL"}
        (path / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps(payload), encoding="utf-8")
        result = query_unresolved_work(mock_dae)
        assert f"generated_on: {expected}; freshness: unknown" in result
        assert "PRIVATE_SENTINEL" not in result

    def test_snapshot_counts_and_display_limits(self, mock_dae, tmp_path):
        path = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        rows = [{"title": f"Audit {i}", "priority": "P2"} for i in range(5)]
        (path / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps({"next_ready": [], "next_audit": rows}), encoding="utf-8")
        (path / "openclaw_self_research_status.json").write_text(json.dumps({
            "update_candidates": [{"title": f"Research {i}"} for i in range(5)]}), encoding="utf-8")
        result = query_unresolved_work(mock_dae)
        assert result.count("projected records: 5, 3 shown") == 2
        assert "Audit 2" in result and "Audit 3" not in result
        assert "Research 2" in result and "Research 3" not in result


class TestRecentSessionsQuery:
    """Tests for 'show recent sessions' queries."""

    def test_recent_sessions_lists_memory_notes(self, mock_dae, tmp_path):
        """Recent sessions query lists workspace memory notes."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        (memory_dir / "2026-03-23-hermes.md").write_text(
            "# Hermes Evaluation\n\nContent.\n", encoding="utf-8"
        )
        (memory_dir / "2026-03-22-supervisor.md").write_text(
            "# Supervisor Unification\n\nContent.\n", encoding="utf-8"
        )

        result = _try_memory_query(mock_dae, "show recent sessions")

        assert result is not None
        assert "Recent Sessions" in result
        assert "2026-03-23" in result
        assert "2026-03-22" in result
        assert "hermes" in result.lower()

    def test_recent_sessions_empty_memory(self, mock_dae, tmp_path):
        """Recent sessions returns explicit message when memory empty."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)
        # Empty directory

        result = _try_memory_query(mock_dae, "show high-value sessions")

        assert result is not None
        assert "No recent sessions found" in result


class TestMemoryQueryIntentDetection:
    """Tests for memory query intent detection patterns."""

    def test_detects_decision_query_variants(self, mock_dae, tmp_path):
        """Various decision query phrasings are detected."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        variants = [
            "what did we decide about hermes",
            "what did we decide on blockchain",
            "what did we decide for the architecture",
            "what did we decide regarding memory",
        ]

        for query in variants:
            result = _try_memory_query(mock_dae, query)
            assert result is not None, f"Failed to detect: {query}"
            assert "No decisions found" in result or "Decisions related to" in result

    def test_detects_unresolved_work_variants(self, mock_dae, tmp_path):
        """Various unresolved work phrasings are detected."""
        reports_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        (reports_dir / "openclaw_native_execution_queue_status.json").write_text(
            json.dumps({"next_ready": [], "next_audit": []}), encoding="utf-8"
        )

        # Note: "show open items" is intentionally NOT matched because "open"
        # causes false positives (e.g., "openclaw" contains "open")
        variants = [
            "show unresolved work",
            "list pending tasks",
            "what remaining work is there",
            "show pending items",
        ]

        for query in variants:
            result = _try_memory_query(mock_dae, query)
            assert result is not None, f"Failed to detect: {query}"

    def test_non_memory_query_returns_none(self, mock_dae):
        """Non-memory queries return None for fallthrough."""
        queries = [
            "search for test files",
            "what is the weather",
            "explain WSP 97",
        ]

        for query in queries:
            result = _try_memory_query(mock_dae, query)
            assert result is None, f"Should not match: {query}"

    def test_false_positive_openclaw_model_query(self, mock_dae):
        """'what openclaw model' must NOT match unresolved work (contains 'open')."""
        # This was a real false positive: "openclaw" contains "open"
        queries = [
            "what openclaw model are you running",
            "what openai model is configured",
            "show openviking status",
        ]

        for query in queries:
            result = _try_memory_query(mock_dae, query)
            assert result is None, f"Should not match (false positive): {query}"

    def test_false_positive_latest_docs_query(self, mock_dae):
        """'show latest WSP docs' must NOT match recent sessions."""
        # This was a real false positive: "latest" without "sessions"
        queries = [
            "show latest WSP docs",
            "list recent changes",
            "show latest commits",
            "what are the recent PRs",
        ]

        for query in queries:
            result = _try_memory_query(mock_dae, query)
            assert result is None, f"Should not match (false positive): {query}"

    def test_detects_past_work_variants(self, mock_dae, tmp_path):
        """Various past work phrasings are detected."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        variants = [
            "show past work on hermes",
            "list prior work on autonomy",
            "find previous work on supervisor",
        ]

        for query in variants:
            result = _try_memory_query(mock_dae, query)
            assert result is not None, f"Failed to detect: {query}"
            # Should return a response (even if no matches found)
            assert "past work" in result.lower() or "no past work found" in result.lower()

    def test_detects_working_on_variants(self, mock_dae, tmp_path):
        """'what was I working on' phrasings are detected."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        variants = [
            "what was I working on",
            "what was I working on yesterday",
            "what were we working on hermes",
        ]

        for query in variants:
            result = _try_memory_query(mock_dae, query)
            assert result is not None, f"Failed to detect: {query}"

    def test_time_qualifier_normalized_to_no_topic(self, mock_dae, tmp_path):
        """Time qualifiers like 'yesterday' are NOT treated as literal topics."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        # Create a memory note (not named "yesterday")
        (memory_dir / "2026-03-23-recent-work.md").write_text(
            "# Recent Work Session\n\nWorking on autonomy.\n",
            encoding="utf-8",
        )

        result = _try_memory_query(mock_dae, "what was I working on yesterday")

        assert result is not None
        # Must NOT return "No past work found for yesterday"
        assert "No past work found for `yesterday`" not in result
        # Should return recent activity instead
        assert "Recent work" in result or "work activity" in result.lower()


class TestPastWorkQuery:
    """Tests for 'show past work on X' queries."""

    def test_past_work_with_memory_match(self, mock_dae, tmp_path):
        """Past work query includes workspace memory matches."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        (memory_dir / "2026-03-23-autonomy-work.md").write_text(
            "# Autonomy Sprint Notes\n\n"
            "Working on OpenClaw autonomy wiring.\n"
            "Progress made on supervisor integration.\n",
            encoding="utf-8",
        )

        result = query_past_work(mock_dae, "autonomy")

        assert result is not None
        assert "autonomy" in result.lower()
        assert "workspace_memory" in result.lower() or "Workspace Memory" in result

    def test_past_work_without_topic_includes_workspace_memory(self, mock_dae, tmp_path):
        """Past work query without topic includes workspace memory notes."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        # Create a recent memory note
        (memory_dir / "2026-03-23-session-work.md").write_text(
            "# Session Work Notes\n\nWorking on supervisor.\n",
            encoding="utf-8",
        )

        # No topic provided
        result = query_past_work(mock_dae, None)

        assert result is not None
        # Must include workspace memory (not breadcrumbs only)
        assert "workspace_memory" in result.lower() or "Workspace Memory" in result
        # Must include the note title or date
        assert "Session Work Notes" in result or "2026-03-23" in result

    def test_past_work_explicit_provenance(self, mock_dae, tmp_path):
        """Past work response includes explicit provenance tags."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        (memory_dir / "2026-03-23-test-topic.md").write_text(
            "# Test Topic\n\nSome content.\n",
            encoding="utf-8",
        )

        result = query_past_work(mock_dae, "test topic")

        assert result is not None
        # Must include source provenance
        assert "Sources:" in result or "workspace_memory" in result


class TestBreadcrumbIntegration:
    """Tests for breadcrumb integration in memory queries."""

    def testsearch_breadcrumbs_handles_import_error(self):
        """search_breadcrumbs returns empty list if AgentDB unavailable."""
        # This tests graceful degradation
        result = search_breadcrumbs("test topic", limit=5)
        # Should return list (possibly empty) not raise
        assert isinstance(result, list)

    def test_decisions_include_breadcrumb_provenance(self, mock_dae, tmp_path):
        """Decision query response includes provenance tags."""
        memory_dir = tmp_path / "modules/communication/moltbot_bridge/workspace/memory"
        memory_dir.mkdir(parents=True, exist_ok=True)

        (memory_dir / "2026-03-23-decision-test.md").write_text(
            "# Decision Test\n\nWe decided to use X.\n",
            encoding="utf-8",
        )

        result = query_decisions(mock_dae, "decision test")

        assert result is not None
        assert "Sources:" in result or "workspace_memory" in result
