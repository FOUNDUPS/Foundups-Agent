"""Upgrade real root workers over loopback. Supply the exact pre-release Git ref."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import check_output
from threading import Thread
from urllib.parse import urlsplit
import argparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[4]
ASSETS = ("/f/card-face.js", "/f/card-face.css", "/f/card-details.json")
VERSION = "?v=member-gate-2"


def exercise(engine, base):
    before = {path: check_output(["git", "show", base + ":public" + path], cwd=ROOT)
              for path in (*ASSETS, "/sw.js")}
    after = {path: (ROOT / ("public" + path)).read_bytes() for path in before}
    assert b"wsp15_mps" in before[ASSETS[0]] and b"wsp15_mps" in before[ASSETS[2]]
    assert all(b"wsp15_mps" not in after[path] for path in ASSETS)
    html = (ROOT / "public/f/index.html").read_text(encoding="utf8")
    assert all(path + VERSION in html for path in ASSETS[:2])
    assert (ASSETS[2] + VERSION).encode() in after[ASSETS[0]]
    requests = []

    class Server(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = urlsplit(self.path).path
            requests.append(self.path)
            body = payloads.get(path, b"fixture")
            if path == "/sw.js":
                body = worker
            elif path == "/test":
                body = b"<!doctype html><title>SW test</title>"
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript" if path.endswith(".js")
                             else "text/html" if path == "/test" else "text/plain")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        host, port = server.server_address
        assert host == "127.0.0.1"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = engine.launch()
            for warm in (True, False):
                payloads = before if warm else after
                worker = payloads["/sw.js"]
                context = browser.new_context(service_workers="allow")
                page = context.new_page()
                page.set_default_timeout(10000)
                page.goto(f"http://{host}:{port}/test")
                page.evaluate("async()=>{await navigator.serviceWorker.register('/sw.js');await navigator.serviceWorker.ready}")
                page.wait_for_function("!!navigator.serviceWorker.controller")
                read = """paths=>Promise.all(paths.map(async p=>(await fetch(p)).text()))"""
                if warm:
                    page.evaluate(read, list(ASSETS) + [ASSETS[2] + "?old=1", "/other.js"])
                    page.wait_for_function("""async()=> (await (await caches.open('foundups-root-v2')).keys())
                      .filter(r=>r.url.includes('/f/card-')).length===4""")
                    payloads = after
                    page.reload()
                    legacy = page.evaluate(read, list(ASSETS))
                    assert all("wsp15_mps" in legacy[i] for i in (0, 2))
                    fresh = page.evaluate(read, [p + VERSION for p in ASSETS])
                    assert fresh == [after[p].decode() for p in ASSETS]
                    page.evaluate("""async()=>{window.old=navigator.serviceWorker.controller;
                      const c=await caches.open('unrelated');
                      await c.put('/keep',new Response('keep'))}""")
                    worker = after["/sw.js"]
                    page.evaluate("async()=>await (await navigator.serviceWorker.ready).update().then(()=>true)")
                    page.wait_for_function("navigator.serviceWorker.controller!==window.old && navigator.serviceWorker.controller?.state==='activated'")
                    assert page.evaluate("""async()=>!!await caches.match('/other.js') &&
                      (await (await caches.open('unrelated')).match('/keep')).status===200""")
                for suffix in ("", VERSION, "?old=1"):
                    paths = [p + suffix for p in ASSETS]
                    requests.clear()
                    assert page.evaluate(read, paths) == [after[p].decode() for p in ASSETS]
                    assert all(path in requests for path in paths)
                remaining = page.evaluate("""async()=>(await (await caches.open('foundups-root-v2')).keys())
                    .map(r=>r.url).filter(url=>url.includes('/f/card-'))""")
                assert not remaining, remaining
                print(engine.name, "upgrade" if warm else "cold", "PASS", flush=True)
                context.close()
            browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    with sync_playwright() as pw:
        for browser_type in (pw.chromium, pw.webkit):
            exercise(browser_type, args.base)
