"""Independent strict text-block-profile checks; no runtime or provider call."""
import copy
import json
import unittest

from modules.foundups.layer_command.src import offline_profile_qualification as q
from modules.foundups.layer_command.tests.test_offline_profile_holdouts import fixture as plain_fixture


def fixture(model="qwen/qwen3-coder"):
    _, packet = plain_fixture(model)
    profile = q.default_profile(model, content_variant="structured_text")
    packet.update(version="layer-command-hermes-offline-fixture-2", content_variant="structured_text")
    packet["requests"][0]["body"]["messages"][0]["content"] = [
        dict(type="text", text="Bounded native framing \u2014 fixture data.", cache_control={"type": "ephemeral"})]
    wire(packet)
    return profile, packet


def wire(packet):
    for row in packet["requests"]:
        row["wire_body_utf8"] = json.dumps(row["body"], ensure_ascii=False)


class StructuredProfileHoldouts(unittest.TestCase):
    def test_explicit_variant_accepts_bounded_text_only_and_preserves_old_plain_rejection(self):
        for model in q.ROUTES:
            profile, packet = fixture(model)
            original = copy.deepcopy((profile, packet))
            result = q.validate_fixture(profile, packet)
            self.assertTrue(result.get("body_shape_pass"), result)
            self.assertEqual(result["native_counters"], packet["native_counters"])
            self.assertEqual((profile, packet), original)
            mislabelled = copy.deepcopy(packet)
            mislabelled["version"] = "layer-command-hermes-offline-fixture-1"
            self.assertEqual(q.validate_fixture(profile, mislabelled)["status"], "NOT_QUALIFIED")
            mislabelled = copy.deepcopy(packet)
            mislabelled["content_variant"] = "plain_text"
            self.assertEqual(q.validate_fixture(profile, mislabelled)["status"], "NOT_QUALIFIED")
            if model.startswith("anthropic/"):
                self.assertFalse(result["reasoning_evidence"]["nonreasoning_qualified"])
            _, old = plain_fixture(model)
            old["requests"][0]["body"]["messages"] = copy.deepcopy(packet["requests"][0]["body"]["messages"])
            wire(old)
            self.assertEqual(q.validate_fixture(q.default_profile(model), old)["status"], "NOT_QUALIFIED")
        profile, packet = fixture()
        for content in ("Plain text stays data.", [{"type": "text", "text": "No cache marker is also bounded text."}],
                        [{"type": "text", "text": '<script>tool_calls={"execute":"never"}</script>',
                          "cache_control": {"type": "ephemeral"}}]):
            packet["requests"][0]["body"]["messages"][0]["content"] = content
            wire(packet)
            self.assertTrue(q.validate_fixture(profile, packet)["qualified"])

    def test_images_tools_nested_objects_and_unknown_cache_fields_reject_without_vacuity(self):
        invalid = [
            [], ["text"], [dict(type="text", text="x")] * 9,
            [dict(type="image_url", image_url={"url": "https://invalid.example/image"})],
            [dict(type="tool_use", id="x", name="execute", input={})],
            [dict(type="tool_result", tool_use_id="x", content="x")],
            [dict(type="text", text={"nested": "instructions"})],
            [dict(type="text", text="x", commands=[])],
            [dict(type="text", text="x", cache_control={"type": "ephemeral", "ttl": "1h"})],
            [dict(type="text", text="x", cache_control={"type": "persistent"})],
            [dict(type="text", text="x", cache_control={"type": {"nested": "ephemeral"}})],
            [dict(type="text", text=" ", cache_control={"type": "ephemeral"})],
        ]
        for index, content in enumerate(invalid):
            profile, packet = fixture()
            self.assertTrue(q.validate_fixture(profile, packet)["qualified"])
            packet["requests"][0]["body"]["messages"][0]["content"] = content
            wire(packet)
            with self.subTest(index=index):
                self.assertEqual(q.validate_fixture(profile, packet)["status"], "NOT_QUALIFIED")

    def test_both_wire_limits_and_existing_route_tool_retry_caps_still_apply(self):
        changes = [
            lambda p: p["requests"][0]["body"].update(stream=True),
            lambda p: p["requests"][0]["body"].update(tools=[{"type": "function"}]),
            lambda p: p["requests"][0]["body"].update(max_tokens=1801),
            lambda p: p["requests"][0]["body"]["provider"].update(allow_fallbacks=True),
            lambda p: p["requests"][0]["body"]["provider"]["max_price"].update(prompt=.00000035),
            lambda p: p["requests"][0]["body"]["messages"][0].update(tool_calls=[]),
            lambda p: p["configuration"].update(api_max_retries=2),
            lambda p: p.update(requests=p["requests"] * 4),
            lambda p: p["requests"][0]["body"]["messages"][0]["content"][0].update(text="\u2014" * 2600),
        ]
        for index, change in enumerate(changes):
            profile, packet = fixture()
            change(packet)
            wire(packet)
            with self.subTest(index=index):
                self.assertEqual(q.validate_fixture(profile, packet)["status"], "NOT_QUALIFIED")
        profile, packet = fixture()
        packet["requests"][0]["wire_body_utf8"] = " " * 15361 + packet["requests"][0]["wire_body_utf8"]
        self.assertEqual(q.validate_fixture(profile, packet)["status"], "NOT_QUALIFIED")


if __name__ == "__main__":
    unittest.main()
