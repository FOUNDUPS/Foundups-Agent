"""Real run-local SQLite tests; campaign/provider records are synthetic fixtures."""
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import campaign as c
from modules.foundups.layer_command.src import campaign_memory as cm


class CampaignMemoryTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix="layer-command-memory-test-")
        self.path=Path(self.folder.name)/"run"

    def tearDown(self):
        self.folder.cleanup()

    def historical(self, ready=False):
        state=c.create_campaign(self.path,config={"horizon":1})
        # A deliberately six-file historical contract proves the newly introduced
        # helper is not retroactively represented as part of old execution.
        old_names={"arena.py","experiment.py","campaign.py","runtime_adapter.py","native_runtime.py","run_native_campaign.py"}
        state["contract"]["source_hashes"]={name:digest for name,digest in state["contract"]["source_hashes"].items() if name in old_names}
        state["contract_digest"]=c.lab.digest(state["contract"])
        state.update(status="ready" if ready else "complete",stop_reason="fixture-only",
                     calls_used=2,tokens_used=20,usd_used="0.0506064",matches_started=192,matches_completed=192)
        state["provider_evidence"]=[dict(generation_ids=["gen-fixture_0"],measured_provider_cost_usd="0.0001",
            cost_usd="0.0253032",content="DO_NOT_PERSIST_RAW_CONTENT",ledger_path="DO_NOT_PERSIST_RAW_PATH") for _ in range(2)]
        c._save(self.path,state)
        c._atomic(self.path/"report.json",c._report(state))
        snapshot=self.path/"source-snapshot"
        snapshot.mkdir(exist_ok=True)
        for name in state["contract"]["source_hashes"]:
            (snapshot/name).write_bytes((Path(c.__file__).parent/name).read_bytes())
        c._atomic(snapshot/"contract.json",state["contract"])
        if ready:
            c._atomic(self.path/"coordinator-disposition.json",dict(status="superseded_settled_prefix",
                pending_effects=False,batches_completed=0,calls_used=2,matches_completed=192))
        return state

    def rows(self):
        connection=sqlite3.connect(self.path/"pattern_memory.db")
        connection.row_factory=sqlite3.Row
        try:
            rows=[dict(r) for r in connection.execute("SELECT * FROM learning_events")]
            for table in ("skill_outcomes","skill_variations"):
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM "+table).fetchone()[0],0)
            return rows
        finally:
            connection.close()

    def test_real_sqlite_backfill_close_reopen_idempotence_and_no_promotions(self):
        self.historical()
        before={name:(self.path/name).read_bytes() for name in ("checkpoint.json","report.json")}
        original=cm.PatternMemory.close
        with patch.object(cm.PatternMemory,"close",autospec=True,side_effect=original) as close:
            first=cm.persist_campaign_observation(self.path)
            second=cm.persist_campaign_observation(self.path)
        self.assertEqual(close.call_count,2)
        self.assertFalse(first["already_recorded"])
        self.assertTrue(second["already_recorded"])
        self.assertEqual(first["event_id"],second["event_id"])
        rows=self.rows()
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["skill_name"],"layer_command_native_campaign")
        self.assertEqual(rows[0]["event_type"],"research_observation")
        self.assertTrue(rows[0]["timestamp"])
        payload=json.loads(rows[0]["description"])
        self.assertEqual(payload["provenance"]["mode"],"BACKFILL")
        self.assertFalse(payload["provenance"]["logged_during_trial"])
        self.assertEqual(len(payload["source_hashes"]),6)
        self.assertNotIn("campaign_memory.py",payload["source_hashes"])
        self.assertEqual(payload["measured_provider_cost_usd"],"0.0002")
        self.assertEqual(payload["ledger_debit_usd"],"0.0506064")
        self.assertNotIn("DO_NOT_PERSIST",rows[0]["description"])
        self.assertIsNone(rows[0]["before_fidelity"])
        self.assertIsNone(rows[0]["after_fidelity"])
        self.assertIsNone(rows[0]["variation_id"])
        for name,raw in before.items():
            self.assertEqual((self.path/name).read_bytes(),raw)

    def test_superseded_ready_prefix_stays_ready_and_is_explicitly_marked(self):
        self.historical(ready=True)
        cm.persist_campaign_observation(self.path)
        payload=json.loads(self.rows()[0]["description"])
        self.assertEqual(payload["status"],"ready")
        self.assertEqual(payload["provenance"]["disposition"],"superseded_settled_prefix")
        self.assertIn("disposition_sha256",payload["provenance"])

    def test_invalid_archived_source_rejects_before_any_database_write(self):
        self.historical()
        (self.path/"source-snapshot"/"campaign.py").write_text("corrupted fixture archive")
        with self.assertRaisesRegex(ValueError,"source mismatch"):
            cm.persist_campaign_observation(self.path)
        self.assertFalse((self.path/"pattern_memory.db").exists())

    def test_report_join_and_checkpoint_hash_are_required_before_db_open(self):
        self.historical()
        report=c._read_json(self.path/"report.json")
        report["calls_used"]=3
        c._atomic(self.path/"report.json",report)
        with self.assertRaisesRegex(ValueError,"report/checkpoint"):
            cm.persist_campaign_observation(self.path)
        self.assertFalse((self.path/"pattern_memory.db").exists())
        state=c._read_json(self.path/"checkpoint.json")
        state["calls_used"]=3
        c._atomic(self.path/"checkpoint.json",state)
        with self.assertRaisesRegex(ValueError,"binding"):
            cm.persist_campaign_observation(self.path)
        self.assertFalse((self.path/"pattern_memory.db").exists())

    def test_connection_closes_when_learning_event_write_raises(self):
        self.historical()
        original=cm.PatternMemory.close
        with patch.object(cm.PatternMemory,"record_learning_event",side_effect=RuntimeError("fixture failure")), \
             patch.object(cm.PatternMemory,"close",autospec=True,side_effect=original) as close:
            with self.assertRaises(RuntimeError):
                cm.persist_campaign_observation(self.path)
        close.assert_called_once()
        self.assertEqual(self.rows(),[])

    def test_future_finally_connection_logs_saved_state_without_model_entry(self):
        c.create_campaign(self.path,config={"horizon":1},caps={"max_batches":1})
        report=c.run_campaign(self.path,None)
        self.assertEqual(report["stop_reason"],"admitted_runtime_required")
        self.assertEqual(report["calls_used"],0)
        self.assertEqual(report["matches_completed"],0)
        receipt=c._read_json(self.path/"campaign-memory-receipt.json")
        self.assertTrue(receipt["ok"])
        payload=json.loads(self.rows()[0]["description"])
        self.assertEqual(payload["provenance"]["mode"],"LIVE_CHECKPOINT")
        self.assertTrue(payload["provenance"]["logged_during_trial"])

    def test_logging_failure_does_not_change_referee_results_or_gates(self):
        c.create_campaign(self.path,config={"horizon":1},caps={"max_batches":1})
        with patch.object(cm,"persist_campaign_observation",side_effect=RuntimeError("fixture failure")):
            report=c.run_campaign(self.path,None)
        self.assertEqual(report["stop_reason"],"admitted_runtime_required")
        self.assertEqual(report["calls_used"],0)
        self.assertFalse(c._read_json(self.path/"campaign-memory-receipt.json")["ok"])
        self.assertFalse((self.path/"runner.lock").exists())


if __name__ == "__main__":
    unittest.main()
