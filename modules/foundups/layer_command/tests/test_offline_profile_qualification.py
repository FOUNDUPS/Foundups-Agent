"""Synthetic data-only qualification tests; no Hermes/provider/native invocation."""
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from modules.foundups.layer_command.src import offline_profile_qualification as q
from modules.foundups.layer_command.src import offline_hermes_fixture as worker


def fixture(model="qwen/qwen3-coder"):
    profile=q.default_profile(model)
    pins=q.native_pins()
    sonnet=model.startswith("anthropic/")
    body=dict(model=model,messages=[dict(role="user",content="Return a synthetic JSON fixture.")],
              max_tokens=1800,stream=False,provider=copy.deepcopy(profile["provider"]),response_format={"type":"json_object"},
              temperature=0.,tool_choice="none",session_id="offline-fixture")
    packet=dict(version=q.FIXTURE_VERSION,profile_id="sonnet-candidate" if sonnet else "qwen-control",model=model,
        provider=profile["provider"]["only"][0],network_mode="none",transport="httpx.MockTransport",credential_mode="placeholder",
        hermes_commit=pins["hermes_commit"],hermes_version=pins["hermes_version"],image=pins["image"],source_hashes=pins["source_hashes"],
        configuration={k:profile[k] for k in ("context_length","sdk_max_retries","api_max_retries","auto_recovery_cycles","max_iterations")},
        requests=[dict(method="POST",url=profile["base_url"]+"/chat/completions",body=body,wire_body_utf8=json.dumps(body),
                       status_code=200,response_model=model,ordinal=1,usage=dict(prompt_tokens=100,completion_tokens=10,total_tokens=110))],
        native_counters=dict(api_calls=1,prompt_tokens=100,completion_tokens=10,total_tokens=110),synthetic=True,cost_kind="MOCK_NOT_PROVIDER_BILLED",
        reasoning_evidence=dict(classification="OFFLINE_FIXTURE_NATIVE_CLASSIFICATION",supports_reasoning=sonnet,mandatory=sonnet,
            wire_reasoning_present=False,wire_verbosity_present=False,nonreasoning_qualified=not sonnet,
            status="REQUIRES_REASONING_ACCOUNTING" if sonnet else "OFFLINE_NONREASONING"))
    return profile,packet


def structured_fixture():
    """Synthetic counterpart of the captured two-system/one-user Sonnet shape."""
    _,packet=fixture("anthropic/claude-sonnet-4.6")
    profile=q.default_profile(packet["model"],content_variant="structured_text")
    def block(text):
        return dict(type="text",text=text,cache_control=dict(type="ephemeral"))
    packet.update(version=q.STRUCTURED_FIXTURE_VERSION,content_variant="structured_text")
    packet["requests"][0]["body"]["messages"]=[
        dict(role="system",content=[block("s"*1139),block("Native framing — "+"s"*1250)]),
        dict(role="user",content=[block("u"*8691)])]
    packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"],ensure_ascii=False)
    return profile,packet


class OfflineProfileQualificationTests(unittest.TestCase):
    def test_explicit_structured_variant_accepts_actual_sonnet_shape_without_admission(self):
        profile,packet=structured_fixture()
        result=q.validate_fixture(profile,packet)
        self.assertTrue(result["body_shape_pass"])
        self.assertFalse(result["qualified"])
        self.assertEqual(result["status"],"NOT_QUALIFIED_NONREASONING")
        self.assertEqual(result["reason"],"REQUIRES_REASONING_ACCOUNTING")
        self.assertEqual(result["native_counters"]["total_tokens"],110)
        # Old plain profile/fixture semantics remain string-only.
        old=q.default_profile(profile["model"])
        prior=copy.deepcopy(packet);prior["version"]=q.FIXTURE_VERSION;prior.pop("content_variant")
        self.assertEqual(q.validate_fixture(old,prior)["reason"],"text_messages_only")

    def test_structured_text_guards_reject_nontext_cache_expansion_and_nested_data(self):
        invalid=[[],[dict(type="text",text="")],[dict(type="text",text="x")]*9,
            [dict(type="image_url",image_url="untrusted")],
            [dict(type="tool_use",text="x")],[dict(type="tool_result",text="x")],
            [dict(type="code",text="x")],[dict(type="text",text={"code":"x"})],
            [dict(type="text",text=["x"])],[dict(type="text",text="x",unknown=True)],
            [dict(type="text",text="x",cache_control=dict(type="ephemeral",ttl="1h"))],
            [dict(type="text",text="x",cache_control=dict(type="persistent"))],
            [dict(type="text",text="x",cache_control="ephemeral")],
            [dict(type="text",text="x"*12001)]]
        for content in invalid:
            with self.subTest(content=str(content)[:80]):
                self.assertFalse(q.valid_text_content(content,"structured_text"))
                self.assertFalse(worker.valid_text_content(content,"structured_text"))
                profile,packet=structured_fixture()
                packet["requests"][0]["body"]["messages"][1]["content"]=content
                packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"])
                self.assertEqual(q.validate_fixture(profile,packet)["status"],"NOT_QUALIFIED")
        for content in ("plain text",[dict(type="text",text="plain text")],
                [dict(type="text",text="cached text",cache_control=dict(type="ephemeral"))]):
            self.assertTrue(q.valid_text_content(content,"structured_text"))
            self.assertTrue(worker.valid_text_content(content,"structured_text"))

    def test_structured_variant_keeps_message_wire_tool_and_counter_guards(self):
        profile,packet=structured_fixture()
        packet["requests"][0]["wire_body_utf8"]=" "*15361+packet["requests"][0]["wire_body_utf8"]
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"actual_wire_byte_bound")
        for change in (lambda body:body["messages"][0].update(role="tool"),
                lambda body:body["messages"][0].update(tool_calls=[]),
                lambda body:body.update(tools=[{"type":"function"}])):
            profile,packet=structured_fixture();change(packet["requests"][0]["body"])
            packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"])
            self.assertEqual(q.validate_fixture(profile,packet)["status"],"NOT_QUALIFIED")
        profile,packet=structured_fixture();packet["native_counters"]["total_tokens"]=None
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"NATIVE_COUNTERS_INCOMPLETE")

    def test_qwen_control_pass_and_sonnet_absent_field_is_not_nonreasoning_proof(self):
        profile,packet=fixture()
        result=q.validate_fixture(profile,packet)
        self.assertTrue(result["qualified"])
        self.assertTrue(result["body_shape_pass"])
        self.assertEqual(result["native_counters"],packet["native_counters"])
        profile,packet=fixture("anthropic/claude-sonnet-4.6")
        result=q.validate_fixture(profile,packet)
        self.assertTrue(result["body_shape_pass"])
        self.assertFalse(result["qualified"])
        self.assertEqual(result["status"],"NOT_QUALIFIED_NONREASONING")
        self.assertEqual(result["reason"],"REQUIRES_REASONING_ACCOUNTING")
        packet["reasoning_evidence"].update(supports_reasoning=False,mandatory=False,nonreasoning_qualified=True)
        self.assertFalse(q.validate_fixture(profile,packet)["qualified"])

    def test_profiles_reject_route_prices_caps_types_and_unknown_authority(self):
        for change in (lambda p:p.update(extra_authorization=True),lambda p:p.update(sdk_max_retries=False),
                       lambda p:p.update(context_length=63999),lambda p:p.update(max_tokens=1801),
                       lambda p:p["provider"].update(allow_fallbacks=True),
                       lambda p:p["provider"]["max_price"].update(prompt=.000003),
                       lambda p:p.update(base_url="https://unapproved.example")):
            profile=q.default_profile("anthropic/claude-sonnet-4.6");change(profile)
            with self.assertRaises(ValueError): q.validate_profile(profile)

    def test_request_route_tools_stream_reasoning_retry_and_unknown_fields_fail(self):
        changes=(lambda p:p["configuration"].update(sdk_max_retries=False),
                 lambda p:p["requests"][0].update(url="https://unapproved.example"),
                 lambda p:p["requests"][0]["body"].update(stream=True),
                 lambda p:p["requests"][0]["body"].update(tools=[{"type":"function"}]),
                 lambda p:p["requests"][0]["body"].update(reasoning_effort="high"),
                 lambda p:p["requests"][0]["body"]["provider"].update(allow_fallbacks=0),
                 lambda p:p["requests"][0]["body"].update(unknown_sdk_field=True))
        for change in changes:
            profile,packet=fixture();change(packet)
            packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"])
            with self.subTest(change=change):
                self.assertEqual(q.validate_fixture(profile,packet)["status"],"NOT_QUALIFIED")

    def test_actual_wire_byte_bound_and_body_mismatch_are_checked(self):
        profile,packet=fixture()
        packet["requests"][0]["wire_body_utf8"]=" "*15361+packet["requests"][0]["wire_body_utf8"]
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"actual_wire_byte_bound")
        profile,packet=fixture()
        packet["requests"][0]["wire_body_utf8"]="{}"
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"actual_wire_body_mismatch")

    def test_native_utf8_framing_preserves_both_actual_and_canonical_limits(self):
        profile,packet=fixture()
        packet["requests"][0]["body"]["messages"][0]["content"]="Native framing — public offline task."
        packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"],ensure_ascii=False)
        self.assertTrue(q.validate_fixture(profile,packet)["qualified"])
        packet["requests"][0]["body"]["messages"][0]["content"]="—"*2600
        packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"],ensure_ascii=False)
        self.assertLess(len(packet["requests"][0]["wire_body_utf8"].encode()),15360)
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"request_byte_bound")
        profile,packet=fixture("anthropic/claude-sonnet-4.6")
        packet["native_counters"].update(prompt_tokens=None,completion_tokens=None,total_tokens=None)
        result=q.validate_fixture(profile,packet)
        self.assertFalse(result["qualified"])
        self.assertTrue(result["body_shape_pass"])
        self.assertEqual(result["reason"],"NATIVE_COUNTERS_INCOMPLETE")
        self.assertIsNone(result["native_counters"]["total_tokens"])

    def test_counts_source_pins_and_native_counters_cannot_be_fabricated(self):
        profile,packet=fixture()
        packet["requests"]*=4
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"request_count_bound")
        profile,packet=fixture();packet["source_hashes"]["run_agent.py"]="0"*64
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"native_source_pins")
        profile,packet=fixture();packet["native_counters"]["api_calls"]=2
        self.assertEqual(q.validate_fixture(profile,packet)["reason"],"native_counter_bound")

    def test_sonnet_disabled_boolean_must_be_exact_but_still_requires_accounting(self):
        profile,packet=fixture("anthropic/claude-sonnet-4.6")
        packet["requests"][0]["body"]["reasoning"]={"enabled":False}
        packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"])
        packet["reasoning_evidence"]["wire_reasoning_present"]=True
        self.assertEqual(q.validate_fixture(profile,packet)["status"],"NOT_QUALIFIED_NONREASONING")
        packet["requests"][0]["body"]["reasoning"]={"enabled":0}
        packet["requests"][0]["wire_body_utf8"]=json.dumps(packet["requests"][0]["body"])
        self.assertEqual(q.validate_fixture(profile,packet)["status"],"NOT_QUALIFIED")

    def test_receipt_only_source_wre_no_ledger_live_admission_or_native_calls(self):
        profile,packet=fixture()
        with tempfile.TemporaryDirectory(prefix="layer-command-offline-profile-test-") as folder:
            output=Path(folder)/"receipt"
            receipt=q.qualify(output,profile,packet)
            self.assertEqual(receipt["mode"],"OFFLINE_FIXTURE")
            self.assertEqual(receipt["live_admission"],"NOT_ADMITTED")
            self.assertEqual(receipt["provider_calls"],0)
            self.assertEqual(receipt["native_invocations"],0)
            self.assertFalse((output/"native-budget.json").exists())
            db=sqlite3.connect(output/"pattern_memory.db")
            try:
                for table,count in (("learning_events",1),("skill_outcomes",0),("skill_variations",0)):
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0],count)
            finally: db.close()
            with self.assertRaises(FileExistsError): q.qualify(output,profile,packet)


if __name__=="__main__":
    unittest.main()
