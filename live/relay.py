"""Serve the agent-office live view and relay read-only agent-cluster state.

The relay holds the reader token. The browser only sees /api/state.
Standard library only; Python 3.12 or later.
"""

import argparse
import json
import ssl
import threading
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PATHS = {
    "nodes": "/v1/nodes",
    "activity": "/v1/activity",
    "events": "/v1/events?limit=100",
}
PAGE = Path(__file__).with_name("index.html")


def now() -> str:
    return datetime.now(UTC).isoformat()


class Cluster:
    def __init__(self, config: Path, hide_hostnames: bool) -> None:
        settings = json.loads(config.read_text())
        self.url = settings["url"].rstrip("/")
        self.token = settings["token"]
        self.context = ssl.create_default_context(cafile=settings["ca_file"])
        self.hide = hide_hostnames
        self.lock = threading.Lock()
        self.state: dict = {"ok": False, "error": "not fetched yet", "fetched_at": None, "last_ok_at": None}

    def get(self, path: str) -> object:
        request = urllib.request.Request(
            self.url + path,
            headers={"Authorization": "Bearer " + self.token, "Accept": "application/json"},
        )
        with urllib.request.urlopen(request, context=self.context, timeout=5) as response:
            return json.load(response)

    def mask(self, data: dict) -> None:
        nodes = sorted(data["nodes"], key=lambda node: node["identity"]["node_id"])
        by_host: dict[str, str] = {}
        for number, node in enumerate(nodes, 1):
            alias = f"node-{number}"
            by_host.setdefault(node["identity"]["hostname"], alias)
            node["identity"]["hostname"] = alias
        for section in ("recent", "reviews", "compose", "inference"):
            for item in data["activity"].get(section, []):
                if item.get("hostname") is not None:
                    item["hostname"] = by_host.get(item["hostname"], "node-?")

    def poll(self, interval: float) -> None:
        while True:
            fetched = now()
            try:
                data = {key: self.get(path) for key, path in PATHS.items()}
                if self.hide:
                    self.mask(data)
                state = {"ok": True, "error": None, "fetched_at": fetched, "last_ok_at": fetched, **data}
            except urllib.error.HTTPError as exc:
                state = {**self.state, "ok": False, "error": f"HTTP {exc.code}", "fetched_at": fetched}
            except (OSError, ValueError, KeyError) as exc:
                state = {**self.state, "ok": False, "error": type(exc).__name__, "fetched_at": fetched}
            with self.lock:
                self.state = state
            time.sleep(interval)

    def snapshot(self) -> bytes:
        with self.lock:
            return json.dumps(self.state).encode()


def handler(cluster: Cluster) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/api/state":
                self.send(200, cluster.snapshot(), "application/json")
            elif self.path in ("/", "/index.html"):
                self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            else:
                self.send(404, b"not found", "text/plain")

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="agent-cluster reader.json")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--show-hostnames", action="store_true")
    args = parser.parse_args()
    if args.interval < 2:
        parser.error("--interval must be at least 2 seconds")
    cluster = Cluster(args.config, hide_hostnames=not args.show_hostnames)
    threading.Thread(target=cluster.poll, args=(args.interval,), daemon=True).start()
    server = ThreadingHTTPServer((args.host, args.port), handler(cluster))
    print(f"agent-office live view on http://{args.host}:{args.port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
