"""Offline diagnostics: real referee fixtures, no native model/runtime calls."""
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import policy_diagnostics as d


class PolicyDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix="layer-command-diagnostics-test-")
        self.path=Path(self.folder.name)/"run"
        self.initial=copy.deepcopy(d.lab.INITIAL)

    def tearDown(self):
        self.folder.cleanup()

    def test_validation_rejects_before_output_or_game_entry(self):
        badpolicy=copy.deepcopy(self.initial)
        badpolicy["parameters"]["aggression"]=float("nan")
        bad=[dict(policies=[]),dict(policies=[self.initial]*33),dict(policies=[badpolicy]),
             dict(development_seeds=[True]),dict(development_seeds=[1,1]),
             dict(development_seeds=list(range(17))),dict(development_seeds=[5001]),
             dict(wall_seconds=True),dict(wall_seconds=301),dict(config={"command_points":0})]
        for kwargs in bad:
            with self.subTest(kwargs=kwargs),patch.object(d.lab,"play") as play:
                with self.assertRaises(ValueError):
                    d.run(self.path,**kwargs)
                play.assert_not_called()
                self.assertFalse(self.path.exists())

    def test_style_label_equivalence_and_changed_actions_with_identical_outcomes(self):
        label=copy.deepcopy(self.initial)
        label["style"]="recon"
        changed=copy.deepcopy(self.initial)
        changed["parameters"]["scout_bias"]=1.
        report=d.run(self.path,[self.initial,label,changed],[91001],config={"horizon":1})
        self.assertEqual(report["status"],"complete")
        self.assertEqual(report["matches_completed"],24)
        self.assertNotEqual(report["policies"][0]["policy_digest"],report["policies"][1]["policy_digest"])
        self.assertEqual(report["policies"][0]["group"],report["policies"][1]["group"])
        comparison=report["comparisons"][2]
        self.assertEqual(comparison["matched_outcome_count"],8)
        self.assertEqual(comparison["changed_match_count"],8)
        self.assertTrue(all(c["first_difference_turn"]==0 for c in comparison["contexts"]))
        self.assertEqual(len(list((self.path/"replays").glob("*.json"))),24)
        db=sqlite3.connect(self.path/"pattern_memory.db")
        try:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM learning_events").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM skill_outcomes").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM skill_variations").fetchone()[0],0)
        finally: db.close()

    def test_priority_order_difference_with_all_four_commands_is_canonicalized(self):
        changed=copy.deepcopy(self.initial)
        changed["parameters"]["scout_bias"]=1.
        report=d.run(self.path,[self.initial,changed],[91002],config={"horizon":1,"command_points":4})
        self.assertEqual(report["comparisons"][1]["same_trajectory_count"],8)
        self.assertEqual(len(report["groups"]),1)
        a=json.loads((self.path/"replays"/"policy-00-objective-91002-A.json").read_text())
        b=json.loads((self.path/"replays"/"policy-01-objective-91002-A.json").read_text())
        self.assertNotEqual(a["orders"][0]["A"]["orders"],b["orders"][0]["A"]["orders"])
        self.assertEqual(d.canonical_trajectory(a),d.canonical_trajectory(b))

    def test_both_teams_action_fields_and_turn_order_participate(self):
        record=d.lab.play(91003,{"A":self.initial,"B":self.initial},d.arena.validate_config({"horizon":1}))
        self.assertTrue(d.lab.verify_replay(record))
        canonical=d.canonical_trajectory(record)
        altered=copy.deepcopy(canonical)
        altered[0]["B"][0]["action"]="WAIT"
        self.assertEqual(d.first_difference(canonical,altered),0)
        altered=copy.deepcopy(canonical)
        altered.append(copy.deepcopy(altered[0]))
        self.assertEqual(d.first_difference(canonical,altered),1)
        metadata=copy.deepcopy(record)
        metadata["final_state"]["audit"][0]["orders"]["A"]["observation_version"]="different-inert-metadata"
        self.assertEqual(canonical,d.canonical_trajectory(metadata))
        # Stripping metadata is never a substitute for validating replay admission.
        metadata["orders"][0]["A"]["observation_version"]="tampered"
        with patch.object(d.lab,"play",return_value=metadata):
            report=d.run(self.path,[self.initial],[91003],config={"horizon":1})
        self.assertEqual(report["status"],"incomplete")
        self.assertEqual(report["groups"],[])
        self.assertEqual(report["matches_completed"],0)

    def test_replay_rejection_cannot_bless_a_group(self):
        with patch.object(d.lab,"verify_replay",return_value=False):
            report=d.run(self.path,[self.initial],[91004],config={"horizon":1})
        self.assertEqual(report["status"],"incomplete")
        self.assertIn("replay mismatch",report["reason"])
        self.assertEqual(report["groups"],[])
        self.assertEqual(list((self.path/"replays").iterdir()),[])

    def test_timeout_and_source_drift_yield_partial_receipts_without_groups(self):
        with patch.object(d.lab,"play",side_effect=TimeoutError("fixture timeout")):
            report=d.run(self.path,[self.initial],[91005],config={"horizon":1})
        self.assertEqual(report["status"],"incomplete")
        self.assertEqual(report["groups"],[])
        self.assertFalse(report["policy_selected"])
        sources=d._sources()
        with patch.object(d,"_sources",side_effect=[sources,{**sources,"arena.py":"0"*64}]):
            drift=d.run(self.path.with_name("drift"),[self.initial],[91005],config={"horizon":1})
        self.assertIn("source drift",drift["reason"])
        self.assertEqual(drift["matches_completed"],0)

    def test_new_output_only_and_default_probe_bounds(self):
        probes=d.default_probes()
        self.assertEqual(len(probes),18)
        self.assertEqual(len({d.lab.digest(p["policy"]["parameters"]) for p in probes}),18)
        self.path.mkdir()
        marker=self.path/"preserved.txt"
        marker.write_text("preserved")
        with patch.object(d.lab,"play") as play,self.assertRaises(FileExistsError):
            d.run(self.path,[self.initial],[91006],config={"horizon":1})
        play.assert_not_called()
        self.assertEqual(marker.read_text(),"preserved")


if __name__=="__main__":
    unittest.main()
