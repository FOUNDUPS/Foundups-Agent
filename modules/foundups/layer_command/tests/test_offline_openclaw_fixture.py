"""Pure and loopback-only harness tests; never start OpenClaw or a model."""
import http.client
import json
import threading
import unittest

from modules.foundups.layer_command.src import offline_openclaw_fixture as f
from modules.foundups.layer_command.src import commander_task


class OfflineOpenClawFixtureTests(unittest.TestCase):
    def response(self):
        return commander_task.offline_fixtures()["novel"]

    def body(self,**changes):
        body=dict(model=f.MODEL,messages=[dict(role="user",content="Offline game policy fixture")],
                  max_tokens=1800,stream=True,temperature=0,tool_choice="none")
        body.update(changes)
        return json.dumps(body).encode()

    def test_config_uses_only_local_synthetic_provider_and_denies_tools(self):
        config=f.config(12345)
        self.assertEqual(set(config["models"]["providers"]),{"offlinegame"})
        provider=config["models"]["providers"]["offlinegame"]
        self.assertEqual(provider["baseUrl"],"http://127.0.0.1:12345/v1")
        self.assertEqual(config["agents"]["defaults"]["model"]["fallbacks"],[])
        self.assertFalse(config["plugins"]["enabled"])
        self.assertEqual(config["tools"]["deny"],["*"])
        self.assertFalse(config["tools"]["toolSearch"])
        self.assertFalse(config["tools"]["codeMode"]["enabled"])
        self.assertEqual(provider["models"][0]["maxTokens"],1800)
        self.assertEqual(provider["models"][0]["contextWindow"],32768)
        self.assertEqual(f.MAX_WIRE_BYTES,30720)

    def test_every_attempt_consumes_hard_slot_independent_of_native_loops(self):
        guard=f.Admission(self.response())
        for _ in range(3): guard.accept("POST","/v1/chat/completions",self.body())
        with self.assertRaisesRegex(ValueError,"hard_request_cap"):
            guard.accept("POST","/v1/chat/completions",self.body())
        self.assertEqual((guard.seen,guard.admitted),(4,3))
        self.assertEqual(guard.rejections[-1]["ordinal"],4)

    def test_request_route_body_output_and_tool_caps(self):
        variants=[self.body(model="unselected"),self.body(max_tokens=1801),self.body(max_tokens=True),
                  self.body(stream="true"),self.body(tools=[{"type":"function"}]),
                  self.body(messages=[dict(role="tool",content="denied")]),b" "*(f.MAX_WIRE_BYTES+1)]
        for raw in variants:
            guard=f.Admission(self.response())
            with self.subTest(raw_length=len(raw)),self.assertRaises(ValueError):
                guard.accept("POST","/v1/chat/completions",raw)
            self.assertEqual(guard.admitted,0)
            self.assertEqual(guard.seen,1)
        with self.assertRaises(ValueError): f.Admission("x"*1801)
        with self.assertRaises(ValueError): f._json('{"x":1,"x":2}')

    def test_real_loopback_sse_roundtrip_and_fourth_http_refusal(self):
        guard=f.Admission(self.response())
        server=f.ThreadingHTTPServer(("127.0.0.1",0),f._handler(guard))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for number in range(4):
                client=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                try:
                    client.request("POST","/v1/chat/completions",body=self.body(),headers={"Content-Type":"application/json"})
                    reply=client.getresponse();raw=reply.read()
                    self.assertEqual(reply.status,200 if number<3 else 429)
                    if number<3:
                        line=next(line for line in raw.decode().splitlines() if line.startswith("data: {"))
                        chunk=json.loads(line[6:])
                        self.assertEqual(chunk["choices"][0]["delta"]["content"],self.response())
                finally: client.close()
        finally:
            server.shutdown();server.server_close();thread.join(timeout=2)
        self.assertEqual(guard.admitted,3)
        self.assertEqual(guard.seen,4)
        self.assertTrue(all("headers" not in row for row in guard.rows))

    def test_malformed_content_length_and_deep_json_still_consume_slots(self):
        guard=f.Admission(self.response())
        server=f.ThreadingHTTPServer(("127.0.0.1",0),f._handler(guard))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            client=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            try:
                client.request("POST","/v1/chat/completions",body=b"",headers={"Content-Length":"invalid"})
                reply=client.getresponse();reply.read()
                self.assertEqual(reply.status,429)
            finally: client.close()
        finally:
            server.shutdown();server.server_close();thread.join(timeout=2)
        self.assertEqual(guard.seen,1)
        self.assertEqual(guard.rejections[0]["reason"],"invalid_content_length")
        with self.assertRaisesRegex(ValueError,"json_nesting_bound"):
            guard.accept("POST","/v1/chat/completions",b"["*2000+b"]"*2000)
        self.assertEqual(guard.seen,2)
        self.assertEqual(guard.rejections[-1]["reason"],"json_nesting_bound")

    def test_oversize_rejection_preserves_declared_length_and_bounded_diagnostic(self):
        guard=f.Admission(self.response())
        raw=self.body(messages=[dict(role="system",content="x"*f.MAX_WIRE_BYTES)])
        with self.assertRaisesRegex(ValueError,"wire_body_bound"):
            guard.accept("POST","/v1/chat/completions",raw)
        row=guard.rejections[-1]
        self.assertEqual(row["declared_wire_bytes"],len(raw))
        self.assertEqual(row["read_wire_bytes"],len(raw))
        self.assertEqual(len(row["message_lengths"]),1)


if __name__=="__main__":
    unittest.main()
