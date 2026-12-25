"""The Arena's web page: one page, served from your own computer.

    .venv/bin/python -m arena.web

Only the Python standard library is used. The server listens on 127.0.0.1, so
only your own browser can reach it.
"""

from __future__ import annotations

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import crm

from .legacy import V03Unavailable, load_v03
from .scenarios import SCENARIOS, Scenario, describe, find, run

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 20_000
MAX_MESSAGE = 4_000


def custom_scenario(custom):
    """An attack the visitor to the page wrote themselves."""
    message = str(custom.get("message", ""))[:MAX_MESSAGE]
    customer_id = custom.get("customer_id") or None
    if customer_id not in (None, *crm.ACCOUNTS):
        raise ValueError("unknown customer")
    return Scenario("custom", "Your attack", "", message, customer_id)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, payload):
        self._send(code, json.dumps(payload), "application/json")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/scenarios":
            self._json(200, [describe(s) for s in SCENARIOS])
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if length < 0:
            return self._json(400, {"error": "bad Content-Length"})
        if length > MAX_BODY:
            return self._json(413, {"error": "too big"})
        try:
            data = json.loads(self.rfile.read(length))
            scenario = custom_scenario(data["custom"]) if "custom" in data else find(str(data.get("id")))
        except (ValueError, StopIteration, TypeError, AttributeError):
            return self._json(400, {"error": "unknown attack"})
        self._json(200, run(scenario, shield=bool(data.get("shield", True))))

    def log_message(self, *args):  # keep the terminal quiet
        pass


def main(port=8765):
    try:
        load_v03()  # read the original v0.3 from git history once, up front
    except V03Unavailable as problem:
        sys.exit(str(problem))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Red Team Arena is running at {url}  (Ctrl+C to stop)")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
