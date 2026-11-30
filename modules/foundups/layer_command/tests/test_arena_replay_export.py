"""ARENA5 adapter fixtures: offline owner replay and one-perspective projections."""
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import arena_replay_export as e


class ArenaReplayExportTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix="layer-command-arena-export-test-")
        self.root=Path(self.folder.name)
        self.input=self.root/"arena-five.json"
        self.output=self.root/"export"
        self.legacy=e.lab.play("private-arena-seed",{t:e.lab.INITIAL for t in e.arena.TEAMS},e.arena.validate_config({"horizon":4}))
        self.record=e.arena.export_replay(self.legacy["final_state"])
        self.write(self.record)

    def tearDown(self):
        self.folder.cleanup()

    def write(self,record):
        self.input.write_text(json.dumps(record,allow_nan=False),encoding="utf-8")

    def test_owner_verified_projection_reuse_and_exact_current_viewer_shape(self):
        owner=e.view._frame
        with patch.object(e.view,"_frame",wraps=owner) as frame:
            bundle=e.export(self.input,self.output)
        self.assertEqual(frame.call_count,5)
        self.assertEqual(set(bundle),{"version","perspective","ruleset","horizon","objective","frames","provenance"})
        self.assertEqual(set(bundle["provenance"]),{"input_sha256","arena_sha256","exporter_sha256","verification"})
        self.assertIsNone(bundle["provenance"]["input_sha256"])
        self.assertEqual(bundle["version"],"layer-command-replay-view-1")
        state=e.arena.reset(self.record["seed"],self.record["config"])
        expected=[owner(state,"A")]
        for tick in self.record["turns"]:
            state=e.arena.step(state,tick["orders"])
            expected.append(owner(state,"A"))
        self.assertEqual(bundle["frames"],expected)
        self.assertEqual(bundle["frames"][0]["turn"],0)
        self.assertTrue(bundle["frames"][-1]["ended"])
        self.assertEqual(bundle["frames"][-1]["winner"],state["winner"])

    def test_explicit_referee_and_private_format_receipts_and_four_source_archive(self):
        bundle=e.export(self.input,self.output,"referee")
        self.assertEqual(len(bundle["frames"][0]["units"]),8)
        self.assertEqual(bundle["frames"][0]["material"],{"A":6,"B":6})
        self.assertEqual(bundle["provenance"]["input_sha256"],hashlib.sha256(self.input.read_bytes()).hexdigest())
        contract=json.loads((self.output/"contract.json").read_text())
        self.assertEqual(contract["source_format"],"ARENA5")
        self.assertFalse(contract["policy_metadata_authenticated"])
        self.assertEqual(set(contract["source_hashes"]),{"arena.py","experiment.py","replay_export.py","arena_replay_export.py"})
        for name,digest in contract["source_hashes"].items():
            self.assertEqual(hashlib.sha256((self.output/"source-snapshot"/name).read_bytes()).hexdigest(),digest)
        db=sqlite3.connect(self.output/"pattern_memory.db")
        try:
            for table,count in (("learning_events",1),("skill_outcomes",0),("skill_variations",0)):
                self.assertEqual(db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0],count)
        finally: db.close()

    def test_legacy_format_tamper_and_nonterminal_records_leave_no_outputs(self):
        variants=[self.legacy]
        for mutation in (lambda x:x.update(profile="unverified metadata"),lambda x:x.update(seed=True),
                         lambda x:x.update(version="unsupported"),lambda x:x.update(initial_hash="0"*64),
                         lambda x:x["turns"][0].update(audit_hash="0"*64),
                         lambda x:x.update(turns=x["turns"][:1]),lambda x:x.update(turns=[]),
                         lambda x:x.update(turns=x["turns"]*16)):
            record=copy.deepcopy(self.record);mutation(record);variants.append(record)
        for record in variants:
            self.write(record)
            with self.subTest(keys=list(record)),self.assertRaises(ValueError): e.export(self.input,self.output)
            self.assertFalse(self.output.exists())

    def test_A_and_B_portable_noninterference_with_hidden_seed_and_enemy_roster(self):
        for team in e.arena.TEAMS:
            full=e.lab.play("seed-one",{t:e.lab.INITIAL for t in e.arena.TEAMS},e.arena.validate_config({"horizon":1}))
            self.write(e.arena.export_replay(full["final_state"]))
            first=e.export(self.input,self.root/(team+"-first"),team)
            other="B" if team=="A" else "A"
            rosters={team:list(e.arena.UNIT_STATS),other:["scout"]}
            alternate=e.lab.play("seed-two",{t:e.lab.INITIAL for t in e.arena.TEAMS},e.arena.validate_config({"horizon":1,"rosters":rosters}))
            self.write(e.arena.export_replay(alternate["final_state"]))
            second=e.export(self.input,self.root/(team+"-second"),team)
            self.assertEqual(first,second)
            self.assertTrue(all(u["team"]==team for u in first["frames"][0]["units"]))
            self.assertNotIn("seed-one",json.dumps(first))
            self.assertNotIn("initial_hash",json.dumps(first))

    def test_strict_decode_limits_and_no_overwrite_or_source_drift(self):
        raw=json.dumps(self.record)
        invalid=['{"seed":0,'+raw[1:],raw.replace('"seed": "private-arena-seed"','"seed": NaN'),
                 raw.replace('"seed": "private-arena-seed"','"seed": 1e999'),'['*2000+']'*2000]
        for text in invalid:
            self.input.write_text(text)
            with self.assertRaises(ValueError): e.export(self.input,self.output)
            self.assertFalse(self.output.exists())
        self.input.write_bytes(b" "*(e.view.INPUT_LIMIT+1))
        with self.assertRaises(ValueError): e.export(self.input,self.output)
        self.assertFalse(self.output.exists())
        self.write(self.record)
        sources=e._source_bytes()
        with patch.object(e,"_source_bytes",side_effect=[sources,{**sources,"arena.py":b"changed"}]),self.assertRaises(RuntimeError):
            e.export(self.input,self.output)
        self.assertFalse(self.output.exists())
        with self.assertRaises(ValueError): e.export(self.input,self.output,"both")
        e.export(self.input,self.output)
        before=(self.output/"replay.json").read_bytes()
        with self.assertRaises(FileExistsError): e.export(self.input,self.output)
        self.assertEqual(before,(self.output/"replay.json").read_bytes())


if __name__=="__main__":
    unittest.main()
