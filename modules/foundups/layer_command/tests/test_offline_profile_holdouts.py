"""Independent strict-wire and offline-only qualification checks. No transport."""
import ast
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing

from modules.foundups.layer_command.src import offline_profile_qualification as q


def fixture(model="anthropic/claude-sonnet-4.6"):
    profile = q.default_profile(model)
    pins = q.native_pins()
    body = dict(model=model, messages=[dict(role="user", content="Synthetic offline data fixture.")],
                max_tokens=1800, stream=False, provider=copy.deepcopy(profile["provider"]),
                response_format={"type": "json_object"})
    if model.startswith("anthropic/"):
        body["reasoning"] = {"enabled": False}
    usage = dict(prompt_tokens=8, completion_tokens=2, total_tokens=10)
    evidence = dict(version=q.FIXTURE_VERSION, network_mode="none", transport="httpx.MockTransport",
                    credential_mode="placeholder", **{key: pins[key] for key in
                    ("image", "hermes_commit", "hermes_version", "source_hashes")},
                    profile_id="synthetic-profile", model=model, provider=profile["provider"]["only"][0],
                    synthetic=True, cost_kind="MOCK_NOT_PROVIDER_BILLED",
                    configuration={key: profile[key] for key in
                    ("context_length", "sdk_max_retries", "api_max_retries", "auto_recovery_cycles", "max_iterations")},
                    requests=[dict(ordinal=1, method="POST", url=profile["base_url"] + "/chat/completions", body=body,
                                   wire_body_utf8=json.dumps(body, ensure_ascii=True),
                                   status_code=200, response_model=model, usage=usage)],
                    native_counters=dict(api_calls=1, **usage),
                    reasoning_evidence=dict(classification="OFFLINE_FIXTURE_NATIVE_CLASSIFICATION",
                        supports_reasoning=model.startswith("anthropic/"), mandatory=False,
                        wire_reasoning_present="reasoning" in body, wire_verbosity_present=False,
                        nonreasoning_qualified=not model.startswith("anthropic/"),
                        status="SYNTHETIC_TEST_CLASSIFICATION"))
    return profile, evidence


class OfflineProfileHoldouts(unittest.TestCase):
    def test_both_exact_profiles_are_detached_offline_shape_only(self):
        for model in q.ROUTES:
            profile, evidence = fixture(model)
            original = copy.deepcopy((profile, evidence))
            result = q.validate_fixture(profile, evidence)
            self.assertEqual(result["qualified"], not model.startswith("anthropic/"), result)
            self.assertEqual(result["status"], "NOT_QUALIFIED_NONREASONING" if model.startswith("anthropic/") else "OFFLINE_FIXTURE_PASS")
            self.assertTrue(result["body_shape_pass"])
            self.assertEqual(result["observed_requests"], 1)
            self.assertEqual((profile, evidence), original)
            if model.startswith("anthropic/"):
                falsified = copy.deepcopy(evidence)
                falsified["reasoning_evidence"].update(supports_reasoning=False, mandatory=False,
                                                       nonreasoning_qualified=True)
                self.assertEqual(q.validate_fixture(profile, falsified)["reason"], "native_classification_mismatch")
        self.assertFalse(hasattr(q, "run"))
        self.assertFalse(hasattr(q, "ask"))
        tree = ast.parse(Path(q.__file__).read_text())
        imports = [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertFalse(any("runtime" in name or "httpx" in name for name in imports))

    def test_wire_deviations_and_boolean_numeric_substitutions_are_not_qualified(self):
        changes = [
            lambda f: f["requests"][0].update(method="GET"),
            lambda f: f["requests"][0].update(url="https://elsewhere.invalid/chat/completions"),
            lambda f: f["requests"][0]["body"].update(model="qwen/qwen3-coder"),
            lambda f: f["requests"][0]["body"].update(stream=True),
            lambda f: f["requests"][0]["body"].update(tools=[{"type": "function"}]),
            lambda f: f["requests"][0]["body"].update(tool_choice="auto"),
            lambda f: f["requests"][0]["body"].update(max_tokens=True),
            lambda f: f["requests"][0]["body"].update(response_format={"type": "text"}),
            lambda f: f["requests"][0]["body"]["provider"].update(allow_fallbacks=0),
            lambda f: f["requests"][0]["body"]["provider"].update(require_parameters=1),
            lambda f: f["requests"][0]["body"]["provider"].update(max_price={"prompt": .000003, "completion": .000015}),
            lambda f: f["requests"][0]["body"].update(reasoning={"enabled": 0}),
            lambda f: f["requests"][0]["body"].update(reasoning={"enabled": True}),
            lambda f: f["requests"][0]["body"].update(reasoning_effort="none"),
            lambda f: f["requests"][0]["body"]["messages"][0].update(role="tool"),
            lambda f: f["requests"][0]["body"]["messages"][0].update(tool_calls=[]),
            lambda f: f["requests"][0]["body"]["messages"][0].update(content=[{"type": "image_url"}]),
            lambda f: f["requests"][0]["body"]["messages"][0].update(content="x" * 15361),
            lambda f: f["configuration"].update(sdk_max_retries=False),
            lambda f: f["configuration"].update(api_max_retries=True),
            lambda f: f.update(requests=f["requests"] * 4),
            lambda f: f.update(network_mode="bridge"),
            lambda f: f["source_hashes"].update({"run_agent.py": "0" * 64}),
            lambda f: f["requests"][0]["body"].update(temperature=True),
            lambda f: f["requests"][0]["body"].update(session_id={}),
            lambda f: f.update(synthetic=False),
            lambda f: f["native_counters"].update(prompt_tokens=None, completion_tokens=None, total_tokens=None),
        ]
        for index, change in enumerate(changes):
            profile, evidence = fixture()
            change(evidence)
            for request in evidence["requests"]:
                request["wire_body_utf8"] = json.dumps(request["body"], ensure_ascii=True)
            with self.subTest(index=index):
                result = q.validate_fixture(profile, evidence)
                self.assertFalse(result["qualified"])
                self.assertEqual(result["status"], "NOT_QUALIFIED", result)

    def test_actual_wire_size_and_strict_json_bind_the_observed_body(self):
        for mutation in (
            lambda r: r.update(wire_body_utf8=" " * 15361 + r["wire_body_utf8"]),
            lambda r: r.update(wire_body_utf8=r["wire_body_utf8"].replace('"model":', '"model":"other","model":', 1)),
            lambda r: r.update(wire_body_utf8='{"different":"body"}'),
        ):
            profile, evidence = fixture("qwen/qwen3-coder")
            mutation(evidence["requests"][0])
            self.assertEqual(q.validate_fixture(profile, evidence)["status"], "NOT_QUALIFIED")

    def test_utf8_native_framing_keeps_both_actual_and_canonical_byte_bounds(self):
        profile, evidence = fixture("qwen/qwen3-coder")
        request = evidence["requests"][0]
        request["body"]["messages"][0]["content"] = "Native framing \u2014 still bounded."
        request["wire_body_utf8"] = json.dumps(request["body"], ensure_ascii=False)
        self.assertFalse(request["wire_body_utf8"].isascii())
        self.assertEqual(q.validate_fixture(profile, evidence)["status"], "OFFLINE_FIXTURE_PASS")
        request["body"]["messages"][0]["content"] = "\u2014" * 2600
        request["wire_body_utf8"] = json.dumps(request["body"], ensure_ascii=False)
        self.assertLess(len(request["wire_body_utf8"].encode("utf-8")), 15360)
        self.assertEqual(q.validate_fixture(profile, evidence)["status"], "NOT_QUALIFIED")

    def test_profile_caps_prices_or_authority_fields_refuse_before_directory_creation(self):
        with tempfile.TemporaryDirectory(prefix="lc-offline-profile-holdout-") as folder:
            for index, mutation in enumerate((
                lambda p: p["provider"]["max_price"].update(prompt=.000003),
                lambda p: p.update(max_requests=4),
                lambda p: p.update(sdk_max_retries=False),
                lambda p: p.update(max_iterations=2),
                lambda p: p.update(authorized=True),
            )):
                profile, evidence = fixture()
                mutation(profile)
                target = Path(folder) / str(index)
                with self.subTest(index=index), self.assertRaises(ValueError):
                    q.qualify(target, profile, evidence)
                self.assertFalse(target.exists())

    def test_persisted_receipt_and_sqlite_never_claim_live_calls_or_skill_success(self):
        profile, evidence = fixture("qwen/qwen3-coder")
        with tempfile.TemporaryDirectory(prefix="lc-offline-receipt-holdout-") as folder:
            target = Path(folder) / "qualified"
            receipt = q.qualify(target, profile, evidence)
            self.assertEqual(receipt["live_admission"], "NOT_ADMITTED")
            self.assertEqual(receipt["qualification_scope"], "OFFLINE_REQUEST_SHAPE_ONLY")
            self.assertEqual(receipt["usage_kind"], "SYNTHETIC_OFFLINE_FIXTURE")
            self.assertEqual(receipt["provider_calls"], 0)
            self.assertEqual(receipt["native_invocations"], 0)
            self.assertEqual(receipt["actual_spend_usd"], "0")
            self.assertFalse(receipt["production_promotion"])
            self.assertFalse((target / "native-budget.json").exists())
            with closing(sqlite3.connect("file:" + (target / "pattern_memory.db").as_posix() + "?mode=ro", uri=True)) as db:
                counts = [db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0] for table in
                          ("learning_events", "skill_outcomes", "skill_variations")]
                self.assertEqual(counts, [1, 0, 0])
                kind, raw = db.execute("SELECT event_type,description FROM learning_events").fetchone()
                self.assertEqual(kind, "research_observation")
                self.assertEqual(json.loads(raw)["status"], "OFFLINE_FIXTURE_PASS")


if __name__ == "__main__":
    unittest.main()
