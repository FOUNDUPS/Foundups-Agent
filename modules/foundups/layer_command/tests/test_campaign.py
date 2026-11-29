"""Campaign acceptance: synthetic runtime responses are test fixtures, not AI work."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import campaign
from modules.foundups.layer_command.src import run_native_campaign as cli


class FixtureRuntime:
    """No processes or provider calls. Always explicitly marked synthetic."""
    def __init__(self, policy=None, review=True, fail=False):
        self.policy = copy.deepcopy(policy or campaign.lab.INITIAL)
        self.review, self.fail = review, fail
        self.calls, self.quotes = [], []

    def quote(self, prompt, role):
        self.quotes.append((prompt,role))
        return dict(ok=True,reservation_usd="0.01",max_input_tokens=4096,
                    max_output_tokens=1024,remaining_calls=24-len(self.calls),
                    remaining_usd="1.00",budget_contract_digest="synthetic-test-budget")

    def ask(self, prompt, role):
        self.calls.append((prompt,role))
        if self.fail:
            return dict(ok=False,evidence=dict(synthetic_test=True,made_network_call=False))
        content = dict(policy=self.policy,reflection="Synthetic fixture only.") if role=="proposer" else dict(accept=self.review,reason="Synthetic review fixture.")
        return dict(ok=True,content=json.dumps(content),evidence=dict(synthetic_test=True,
                    made_network_call=False,accounting_complete=True,cost_usd="0.001",
                    usage=dict(prompt_tokens=80,completion_tokens=20,total_tokens=100)))


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="layer-command-campaign-test-")
        self.path = Path(self.folder.name)/"run"
        self.sources = patch.object(campaign,"_sources",return_value={"campaign.py":hashlib.sha256(Path(campaign.__file__).read_bytes()).hexdigest()})
        self.sources.start()

    def tearDown(self):
        self.sources.stop()
        self.folder.cleanup()

    def create(self, **caps):
        values = dict(
            max_batches=2,max_calls=4,train_seeds=1,validation_seeds=1,test_seeds=1,
            max_matches=150,league_archive=0)
        values.update(caps)
        return campaign.create_campaign(self.path,config={"horizon":1},caps=values,
                                        seed_namespace="private-fixture-namespace")

    def test_real_referee_games_and_resumed_cumulative_state(self):
        self.create()
        runtime=FixtureRuntime()
        first=campaign.run_campaign(self.path,runtime,max_batches=1)
        self.assertEqual(first["status"],"ready")
        self.assertEqual(first["matches_completed"],48)
        self.assertEqual(first["calls_used"],2)
        self.assertFalse(first["general_improvement_proved"])
        with self.assertRaises(ValueError):
            campaign.run_campaign(self.path,runtime,max_batches=1)
        final=campaign.run_campaign(self.path,runtime,max_batches=1,resume=True)
        self.assertEqual(final["matches_completed"],96)
        self.assertEqual(final["calls_used"],4)
        self.assertEqual(final["tokens_used"],400)
        self.assertEqual(final["status"],"complete")
        state=campaign.load_campaign(self.path)
        self.assertEqual(len(state["used_seeds"]),6)
        self.assertEqual(len(set(state["used_seeds"])),6)
        self.assertFalse((self.path/"runner.lock").exists())

    def test_no_runtime_does_not_manufacture_proposals_or_games(self):
        self.create()
        report=campaign.run_campaign(self.path,None)
        self.assertEqual(report["stop_reason"],"admitted_runtime_required")
        self.assertEqual(report["calls_used"],0)
        self.assertEqual(report["matches_completed"],0)

    def test_budget_reservation_blocks_before_agent_entry(self):
        self.create(max_tokens=10)
        runtime=FixtureRuntime()
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"aggregate_budget_cap")
        self.assertEqual(runtime.calls,[])
        self.assertEqual(report["calls_used"],0)

    def test_invalid_caps_and_repository_output_are_rejected(self):
        for caps in ([],{"unknown":1},{"max_calls":True},{"max_usd":"NaN"},
                     {"max_usd":"not money"},{"max_usd":False},{"max_usd":"1.01"},
                     {"max_batches":9},{"league_archive":-1}):
            with self.subTest(caps=caps),self.assertRaises(ValueError):
                campaign.validate_caps(caps)
        with self.assertRaises(ValueError):
            campaign.create_campaign(campaign.ROOT/"outputs"/"forbidden-local-run")

    def test_remaining_wall_budget_prevents_native_entry(self):
        self.create(wall_seconds=1)
        runtime=FixtureRuntime()
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"wall_cap_before_call")
        self.assertEqual(runtime.calls,[])

    def test_malformed_quote_never_enters_agent(self):
        self.create()
        runtime=FixtureRuntime()
        original=runtime.quote
        def quote(prompt,role):
            value=original(prompt,role)
            value["max_input_tokens"]=True
            return value
        runtime.quote=quote
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"invalid_budget_evidence")
        self.assertEqual(runtime.calls,[])

    def test_rejected_critic_cannot_open_sealed_test_or_retain_policy(self):
        self.create()
        runtime=FixtureRuntime(review=False)
        report=campaign.run_campaign(self.path,runtime,max_batches=1)
        self.assertEqual(report["incumbent"],campaign.lab.INITIAL)
        state=campaign.load_campaign(self.path)
        self.assertFalse(state["batches"][0]["accepted"])
        self.assertFalse(any(key.startswith("test-") for key in state["batches"][0]["evaluations"]))

    def test_known_no_network_failure_halts_and_retains_evidence(self):
        self.create()
        runtime=FixtureRuntime(fail=True)
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"agent_call_failed")
        self.assertEqual(report["calls_used"],1)
        self.assertFalse(report["pending_effects"])
        self.assertEqual(len(report["provider_evidence"]),1)
        again=campaign.run_campaign(self.path,runtime,resume=True)
        self.assertEqual(len(runtime.calls),1)
        self.assertEqual(again["stop_reason"],"agent_call_failed")

    def test_failed_agent_still_debits_complete_known_runtime_accounting(self):
        self.create()
        runtime=FixtureRuntime()
        original=runtime.ask
        def failure(prompt,role):
            value=original(prompt,role)
            value["ok"]=False
            value["evidence"]["made_network_call"]=True
            return value
        runtime.ask=failure
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"agent_call_failed")
        self.assertEqual(report["tokens_used"],100)
        self.assertEqual(report["usd_used"],"0.001")
        self.assertFalse(report["pending_effects"])

    def test_pending_provider_effect_never_retries_on_resume(self):
        self.create()
        runtime=FixtureRuntime()
        def broken(*args,**kwargs):
            raise RuntimeError("synthetic unknown provider outcome")
        runtime.ask=broken
        report=campaign.run_campaign(self.path,runtime)
        self.assertTrue(report["pending_effects"])
        self.assertEqual(report["calls_used"],1)
        self.assertEqual(report["status"],"halted")
        with patch.object(runtime,"ask") as ask:
            campaign.run_campaign(self.path,runtime,resume=True)
            ask.assert_not_called()

    def test_quote_and_output_accounting_fail_closed(self):
        self.create()
        runtime=FixtureRuntime()
        original=runtime.ask
        def unknown(prompt,role):
            result=original(prompt,role)
            del result["evidence"]["cost_usd"]
            return result
        runtime.ask=unknown
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"accounting_unknown")
        self.assertTrue(report["pending_effects"])
        self.assertEqual(len(report["provider_evidence"]),1)

    def test_nonfinite_provider_evidence_keeps_recoverable_unknown_reservation(self):
        self.create()
        runtime=FixtureRuntime()
        original=runtime.ask
        def malformed(prompt,role):
            result=original(prompt,role)
            result["evidence"]["usage"]["total_tokens"]=float("nan")
            return result
        runtime.ask=malformed
        report=campaign.run_campaign(self.path,runtime)
        self.assertEqual(report["stop_reason"],"provider_evidence_invalid")
        self.assertTrue(report["pending_effects"])
        self.assertIsNone(report["provider_evidence"][0]["made_network_call"])
        self.assertTrue(campaign.load_campaign(self.path)["pending_call"])
        self.assertEqual(json.loads((self.path/"report.json").read_text())["stop_reason"],"provider_evidence_invalid")

    def test_source_or_checkpoint_tampering_rejects_before_resume(self):
        self.create()
        with patch.object(campaign,"_sources",return_value={"fixture":"changed"}):
            with self.assertRaises(ValueError):
                campaign.load_campaign(self.path)
        checkpoint=self.path/"checkpoint.json"
        raw=json.loads(checkpoint.read_text())
        raw["calls_used"]=0
        raw["incumbent"]["parameters"]["aggression"]=.123
        checkpoint.write_text(json.dumps(raw))
        with self.assertRaises(ValueError):
            campaign.load_campaign(self.path)

    def test_prompt_contains_actual_policy_source_but_no_private_splits(self):
        self.create()
        runtime=FixtureRuntime()
        campaign.run_campaign(self.path,runtime,max_batches=1)
        state=campaign.load_campaign(self.path)
        for prompt,_ in runtime.calls:
            self.assertNotIn(state["seed_namespace"],prompt)
            for seed in state["used_seeds"]:
                self.assertNotIn(str(seed),prompt)
        self.assertIn("def baseline_policy",runtime.calls[0][0])
        self.assertIn("Public toy unit stats",runtime.calls[0][0])

    def test_retained_policy_is_loaded_and_used_as_next_batch_parent(self):
        self.create()
        candidate=copy.deepcopy(campaign.lab.INITIAL)
        candidate["parameters"]["scout_bias"]=1.
        runtime=FixtureRuntime(policy=candidate)
        evaluated=[]
        def evaluation(path,state,policy,seeds,league,label,start):
            evaluated.append((label,copy.deepcopy(policy)))
            fitness=1. if label.endswith("candidate") else 0.
            return dict(matches=1,fitness=fitness,average_turns=1,draw_rate=0,
                        rows=[dict(seed=seeds[0],opponent=league[0]["id"],side="A",fitness=fitness,
                                   trajectory_digest="synthetic-"+label)])
        with patch.object(campaign,"_evaluate",side_effect=evaluation):
            report=campaign.run_campaign(self.path,runtime,max_batches=1)
            self.assertEqual(report["incumbent"],candidate)
            self.assertEqual(report["accepted_batches"],1)
            checkpoint=campaign.load_campaign(self.path)
            self.assertTrue((self.path/"policies"/(campaign.lab.digest(candidate)+".json")).exists())
            campaign.run_campaign(self.path,runtime,max_batches=1,resume=True)
        self.assertEqual(evaluated[6][1],candidate)
        self.assertEqual(checkpoint["batches"][0]["parent_digest"],campaign.lab.digest(campaign.lab.INITIAL))


class FeedbackHistoryTests(unittest.TestCase):
    """Synthetic import/CLI fixtures: no native process, provider or paid call."""
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix="layer-command-feedback-test-")
        self.root=Path(self.folder.name)
        self.config=campaign.arena.validate_config({"horizon":1})

    def tearDown(self):
        self.folder.cleanup()

    def history(self):
        parent=self.root/"parent"
        state=campaign.create_campaign(parent,config=self.config)
        ledger_contract={"max_calls":22,"max_usd":"0.94939360"}
        identity="sha256:"+campaign.lab.digest(ledger_contract)
        state.update(status="complete",runtime_contract_digest=identity,
                     used_seeds=[123456789012,987654321012],calls_used=16)
        candidate=copy.deepcopy(campaign.lab.INITIAL)
        candidate["parameters"]["scout_bias"]=1.
        state["incumbent"]=candidate
        state["batches"]=[dict(proposal=dict(policy=candidate,reflection="Previous rejected development idea."),
                              training_gain=.04,validation_gain=.01,review=dict(accept=False,reason="Validation shortfall."),
                              accepted=False,test_gain=.987654321,
                              splits={"test":[123456789012]},evaluations={"test-private":"SEALED_TEST_SENTINEL"})]
        campaign._save(parent,state)
        snapshot=parent/"source-snapshot"
        snapshot.mkdir(exist_ok=True)
        for name in state["contract"]["source_hashes"]:
            (snapshot/name).write_bytes((Path(campaign.__file__).parent/name).read_bytes())
        campaign._atomic(snapshot/"contract.json",state["contract"])
        campaign._atomic(parent/"native-budget.json",dict(contract=ledger_contract,contract_digest=identity,
            calls_used=16,cumulative_usd="0.40485120",reserved_usd="0",pending=None,halted=False))
        value=dict(version=campaign.HISTORY_VERSION,source_contract=state["contract"],
            source_contract_digest=state["contract_digest"],source_checkpoint_digest=state["checkpoint_digest"],
            source_checkpoint_sha256=hashlib.sha256((parent/"checkpoint.json").read_bytes()).hexdigest(),
            runtime_budget_contract_digest=identity,incumbent=candidate,private_retired_seeds=state["used_seeds"],
            development_records=campaign._development_records(state["batches"]))
        value["history_digest"]=campaign.lab.digest(value)
        export=parent/"history-export.json"
        campaign._atomic(export,value)
        return parent,export,value

    def warmup(self):
        root=self.root/"warmup"
        root.mkdir()
        sources={"arena":campaign._sources()["arena.py"],"evaluator":campaign._sources()["experiment.py"]}
        contract=dict(config=self.config,seeds=list(range(90001,90009)),source_hashes=sources,expected_matches=1088)
        rows=[]
        for index in range(16):
            params=copy.deepcopy(campaign.lab.INITIAL["parameters"])
            params.update(repair_threshold=.25 if index%4<2 else .95,scout_bias=.05 if index%2==0 else 1.)
            rows.append(dict(behavior="behavior-"+str(index%4),parameters=params,fitness=.5+index%4/100,
                             paired_gain_vs_initial=index%4/100))
        table=dict(kind="PUBLIC_WARMUP_NOT_HELD_OUT",model_calls=0,policy_selection=False,
                   source_hashes=sources,matches=1088,baseline=dict(fitness=.5),corners=rows)
        campaign._atomic(root/"contract.json",contract)
        campaign._atomic(root/"training_table.json",table)
        return root/"training_table.json"

    def imported(self):
        parent,export,value=self.history()
        path=self.root/"new-lane"
        state=campaign.create_campaign(path,config=self.config,history=export,warmup=self.warmup(),
            runtime_root=parent,caps={"max_batches":3,"max_calls":6,"max_usd":"0.54454240"})
        return parent,path,state,value

    def test_import_retains_incumbent_binding_and_all_exposed_seed_ids(self):
        parent,path,state,value=self.imported()
        self.assertEqual(state["incumbent"],value["incumbent"])
        self.assertEqual(state["calls_used"],0)  # Native ledger, not this new local receipt, owns cumulative calls.
        self.assertEqual(state["runtime_contract_digest"],value["runtime_budget_contract_digest"])
        self.assertEqual(state["contract"]["parent_history"]["history_digest"],value["history_digest"])
        exposed=set(value["private_retired_seeds"]+list(range(90001,90009)))
        self.assertEqual(set(state["used_seeds"]),exposed)
        for phase in ("train","validation","test"):
            self.assertFalse(set(campaign._seeds(state,0,phase,8)) & exposed)
        self.assertEqual(campaign.load_campaign(path)["contract"]["caps"]["max_calls"],6)
        ledger=campaign._read_json(parent/"native-budget.json")
        self.assertEqual(ledger["calls_used"],16)

    def test_both_roles_receive_whitelisted_feedback_source_and_four_scripted_groups(self):
        _,_,state,_=self.imported()
        training=dict(matches=64,fitness=.5,average_turns=20,draw_rate=.3)
        prompts=[campaign._prompt(state,training),campaign._review_prompt(state,state["incumbent"],.04,.01)]
        for prompt in prompts:
            self.assertIn("Previous rejected development idea.",prompt)
            self.assertIn("Validation shortfall.",prompt)
            self.assertIn("def baseline_policy",prompt)
            self.assertIn("higher repairs earlier",prompt)
            self.assertIn("coordinator-scripted PUBLIC training",prompt)
            self.assertNotIn("SEALED_TEST_SENTINEL",prompt)
            self.assertNotIn("test_gain",prompt)
            self.assertNotIn("0.987654321",prompt)
            self.assertNotIn(state["seed_namespace"],prompt)
            for seed in state["used_seeds"]:
                self.assertNotIn(str(seed),prompt)
            self.assertLess(len(prompt.encode()),10000)
        self.assertEqual(len(state["contract"]["warmup"]["groups"]),4)

    def test_current_rejected_candidate_feedback_reaches_next_proposer_bounded_to_three(self):
        _,_,state,_=self.imported()
        for n in range(5):
            state["batches"].append(dict(proposal=dict(policy=state["incumbent"],reflection=f"New development{n}: "+"x"*1000),
                training_gain=0.,validation_gain=0.,review=dict(accept=False,reason="Rejected "+"y"*1000),
                accepted=False,test_gain=.987654321))
        records=campaign._public_feedback(state)
        self.assertEqual(len(records),3)
        self.assertTrue(records[-1]["reflection"].startswith("New development4"))
        self.assertLessEqual(len(records[-1]["reflection"]),160)
        self.assertLessEqual(len(records[-1]["critic_reason"]),160)
        self.assertNotIn("test_gain",json.dumps(records))

    def test_proposer_objective_targets_measured_improvement_without_changing_bounds(self):
        _,_,state,_=self.imported()
        prompt=campaign._prompt(state,dict(matches=64,fitness=.5,average_turns=20,draw_rate=.3))
        self.assertTrue(prompt.startswith("Objective: maximize measured win/draw fitness over the incumbent."))
        self.assertIn("Avoid behaviorally equivalent previously failed parameter tuples",prompt)
        self.assertIn("measured feedback and code-boundary hypotheses",prompt)
        self.assertIn("Prefer empirical evidence over imagined combat intuition",prompt)
        self.assertIn("each0..1",prompt)
        self.assertLess(len(prompt.encode("utf-8")),10000)
        self.assertEqual(state["contract"]["minimum_gain"],campaign.lab.MIN_GAIN)

    def test_import_rejects_tampered_feedback_even_if_export_digest_recomputed(self):
        parent,export,value=self.history()
        value["development_records"][0]["training_gain"]=1.
        value["history_digest"]=campaign.lab.digest({k:v for k,v in value.items() if k!="history_digest"})
        campaign._atomic(export,value)
        with self.assertRaisesRegex(ValueError,"projection"):
            campaign.create_campaign(self.root/"bad",config=self.config,history=export,runtime_root=parent)

    def test_missing_ledger_wrong_root_or_config_cannot_create_import_lane(self):
        parent,export,_=self.history()
        for kwargs in (dict(runtime_root=None),dict(runtime_root=self.root/"fresh-ledger"),
                       dict(runtime_root=parent,config={"horizon":2})):
            options=dict(config=self.config,history=export)
            options.update(kwargs)
            with self.assertRaises(ValueError):
                campaign.create_campaign(self.root/"bad",**options)
        (parent/"native-budget.json").unlink()
        with self.assertRaises(FileNotFoundError):
            campaign.create_campaign(self.root/"bad",config=self.config,history=export,runtime_root=parent)
        self.assertFalse((self.root/"bad").exists())

    def test_cli_reuses_existing_native_contract_without_reset_or_new_budget(self):
        parent,export,_=self.history()
        output=self.root/"cli-lane"
        before=(parent/"native-budget.json").read_bytes()
        fake_report=dict(status="ready",stop_reason="test-only")
        with patch("modules.foundups.layer_command.src.native_runtime.NativeRuntime") as native, \
             patch.object(campaign,"run_campaign",return_value=fake_report):
            # CLI default config is the actual default; use the direct-import path
            # only as a synthetic prevalidated fixture for constructor plumbing.
            with patch.object(campaign,"create_campaign") as create:
                self.assertEqual(cli.main(["--output",str(output),"--history",str(export),
                    "--runtime-root",str(parent),"--batches","3","--calls","6"]),0)
            native.assert_called_once_with(campaign_root=parent,max_calls=22,max_usd="0.94939360")
            self.assertEqual(create.call_args.kwargs["caps"]["max_usd"],"0.54454240")
        self.assertEqual((parent/"native-budget.json").read_bytes(),before)


if __name__=="__main__":
    unittest.main()
