"""Offline verified export fixtures; no provider or native runtime calls."""
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import replay_export as r


class ReplayExportTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix="layer-command-export-test-")
        self.root=Path(self.folder.name)
        self.input=self.root/"source.json"
        self.output=self.root/"view"
        self.record=r.lab.play("private-replay-seed",{t:r.lab.INITIAL for t in r.arena.TEAMS},r.arena.validate_config({"horizon":4}))
        self.write(self.record)

    def tearDown(self):
        self.folder.cleanup()

    def write(self,value):
        self.input.write_text(json.dumps(value,allow_nan=False),encoding="utf-8")

    def states(self):
        state=r.arena.reset(self.record["seed"],self.record["config"])
        yield state
        for orders in self.record["orders"]:
            state=r.arena.step(state,orders)
            yield state

    def test_default_A_projection_exact_initial_terminal_and_privacy(self):
        bundle=r.export(self.input,self.output)
        self.assertEqual(bundle["perspective"],"A")
        self.assertEqual(bundle["frames"][0]["turn"],0)
        self.assertTrue(bundle["frames"][-1]["ended"])
        self.assertEqual(bundle["frames"][-1]["winner"],self.record["final_state"]["winner"])
        self.assertEqual(len(bundle["frames"]),self.record["final_state"]["turn"]+1)
        self.assertLessEqual(len(bundle["frames"]),61)
        for frame,state in zip(bundle["frames"],self.states()):
            observation=r.arena.observe(state,"A")
            self.assertEqual(frame["units"],observation["own_units"]+observation["enemies"])
            self.assertEqual(frame["material"],observation["material"])
            self.assertTrue(all(type(event) is str for event in frame["events"]))
        self.assertTrue(all(unit["team"]=="A" for unit in bundle["frames"][0]["units"]))
        forbidden={"seed","config","policies","orders","audit","observation_version","config_hash","state_hashes","materials","rosters"}
        def inspect(value):
            if type(value) is dict:
                self.assertFalse(forbidden.intersection(value))
                for child in value.values(): inspect(child)
            elif type(value) is list:
                for child in value: inspect(child)
        inspect(bundle)
        self.assertNotIn("private-replay-seed",json.dumps(bundle))
        self.assertIsNone(bundle["provenance"]["input_sha256"])
        receipt=json.loads((self.output/"receipt.json").read_text())
        self.assertEqual(receipt["input_sha256"],hashlib.sha256(self.input.read_bytes()).hexdigest())

    def test_identical_A_frames_have_identical_portable_bundles_despite_hidden_inputs(self):
        first=r.lab.play("private-seed-one",{t:r.lab.INITIAL for t in r.arena.TEAMS},r.arena.validate_config({"horizon":1}))
        self.write(first)
        a=r.export(self.input,self.output,"A")
        second=r.lab.play("different-private-seed",{t:r.lab.INITIAL for t in r.arena.TEAMS},r.arena.validate_config(
            {"horizon":1,"rosters":{"A":["armor","rover","scout","support"],"B":["scout"]}}))
        self.write(second)
        b=r.export(self.input,self.root/"same-projection","A")
        self.assertEqual(a["frames"],b["frames"])
        self.assertEqual(a,b)
        self.assertNotEqual(json.loads((self.output/"receipt.json").read_text())["input_sha256"],
                            json.loads((self.root/"same-projection"/"receipt.json").read_text())["input_sha256"])

    def test_B_and_explicit_referee_export_are_distinct(self):
        b=r.export(self.input,self.output,"B")
        referee=r.export(self.input,self.root/"referee","referee")
        self.assertTrue(all(u["team"]=="B" for u in b["frames"][0]["units"]))
        self.assertEqual(len(referee["frames"][0]["units"]),8)
        self.assertEqual(referee["frames"][0]["material"],{"A":6,"B":6})
        self.assertIs(type(b["frames"][0]["material"]),int)
        self.assertEqual(referee["perspective"],"referee")

    def test_referee_retains_dead_units_and_projection_never_adds_them(self):
        changes={kind:dict(hp=1,vision=1.,reach=1.,accuracy=1.,evasion=0.,damage=25) for kind in ("armor","rover")}
        cfg=r.arena.validate_config({"horizon":3,"unit_stats":changes})
        self.record=r.lab.play(91001,{t:r.lab.INITIAL for t in r.arena.TEAMS},cfg)
        self.write(self.record)
        referee=r.export(self.input,self.output,"referee")
        a=r.export(self.input,self.root/"a","A")
        self.assertTrue(any(u["hp"]==0 for frame in referee["frames"] for u in frame["units"]))
        self.assertTrue(all(len(f["units"])==8 for f in referee["frames"]))
        self.assertTrue(all(u["hp"]>0 for f in a["frames"] for u in f["units"]))

    def test_invalid_fields_policies_hashes_and_replay_reject_before_writes(self):
        variants=[]
        for change in (lambda x:x.update(extra=True),lambda x:x.update(seed=True),
                       lambda x:x["policies"]["A"]["parameters"].update(aggression=True),
                       lambda x:x["state_hashes"].__setitem__(1,"0"*64),
                       lambda x:x["final_state"].update(winner="A"),
                       lambda x:x.update(orders=x["orders"]*16)):
            record=copy.deepcopy(self.record)
            change(record)
            variants.append(record)
        for record in variants:
            with self.subTest(record_keys=list(record)):
                self.write(record)
                with self.assertRaises(ValueError): r.export(self.input,self.output)
                self.assertFalse(self.output.exists())
        self.write(self.record)
        with patch.object(r.lab,"verify_replay",return_value=False),self.assertRaises(ValueError):
            r.export(self.input,self.output)
        self.assertFalse(self.output.exists())

    def test_duplicate_nonfinite_oversize_inputs_and_invalid_perspective(self):
        raw=json.dumps(self.record)
        for invalid in ('{"seed":0,'+raw[1:],raw.replace('"seed": "private-replay-seed"','"seed": NaN'),
                        raw.replace('"seed": "private-replay-seed"','"seed": 1e999')):
            self.input.write_text(invalid)
            with self.assertRaises(ValueError): r.export(self.input,self.output)
            self.assertFalse(self.output.exists())
        self.input.write_bytes(b" "*(r.INPUT_LIMIT+1))
        with self.assertRaises(ValueError): r.export(self.input,self.output)
        self.assertFalse(self.output.exists())
        self.write(self.record)
        for perspective in ("both","a",True,None):
            with self.assertRaises(ValueError): r.export(self.input,self.output,perspective)
        self.assertFalse(self.output.exists())

    def test_source_snapshots_receipt_wre_and_no_overwrite(self):
        bundle=r.export(self.input,self.output)
        contract=json.loads((self.output/"contract.json").read_text())
        receipt=json.loads((self.output/"receipt.json").read_text())
        for name,digest in contract["source_hashes"].items():
            self.assertEqual(hashlib.sha256((self.output/"source-snapshot"/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(receipt["view_digest"],r.lab.digest(bundle))
        self.assertEqual(receipt["contract_digest"],r.lab.digest(contract))
        db=sqlite3.connect(self.output/"pattern_memory.db")
        try:
            for table,count in (("learning_events",1),("skill_outcomes",0),("skill_variations",0)):
                self.assertEqual(db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0],count)
        finally: db.close()
        before=(self.output/"replay.json").read_bytes()
        with self.assertRaises(FileExistsError): r.export(self.input,self.output)
        self.assertEqual(before,(self.output/"replay.json").read_bytes())

    def test_source_drift_and_invalid_output_leave_no_artifacts(self):
        source=r._source_bytes()
        with patch.object(r,"_source_bytes",side_effect=[source,{**source,"arena.py":b"drift"}]),self.assertRaises(RuntimeError):
            r.export(self.input,self.output)
        self.assertFalse(self.output.exists())
        with self.assertRaises(ValueError):
            r.export(self.input,r.ROOT/"replay-output-forbidden")


if __name__=="__main__":
    unittest.main()
