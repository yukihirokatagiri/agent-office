"""Tests for the live view relay, using synthetic agent-cluster data only.

Standard library only: run with ``python3 -m unittest discover -s tests``.
"""

import importlib.util
import json
import ssl
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("relay", ROOT / "live/relay.py")
assert _spec is not None and _spec.loader is not None
relay = importlib.util.module_from_spec(_spec)
sys.modules["relay"] = relay
_spec.loader.exec_module(relay)

TOKEN = "synthetic-reader-token"


def sample() -> dict:
    return {
        # Shapes follow agent-cluster's Viewer API v1: arrays for nodes and events.
        "nodes": [
            {"identity": {"node_id": "b", "hostname": "host-beta"}},
            {"identity": {"node_id": "a", "hostname": "host-alpha"}},
        ],
        "activity": {
            "recent": [{"hostname": "host-alpha"}, {"hostname": "unknown-host"}],
            "reviews": [{"hostname": None}],
            "compose": [],
        },
        "events": [],
    }


def ca_file() -> str | None:
    paths = ssl.get_default_verify_paths()
    for candidate in (paths.cafile, paths.openssl_cafile):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


class FakeCluster(BaseHTTPRequestHandler):
    """Serves the three viewer API paths and records the Authorization header."""

    seen: list[str] = []

    def do_GET(self) -> None:
        FakeCluster.seen.append(self.headers.get("Authorization", ""))
        data = sample()
        bodies = {
            "/v1/nodes": data["nodes"],
            "/v1/activity": data["activity"],
            "/v1/events?limit=100": data["events"],
        }
        if self.path not in bodies:
            self.send_response(404)
            self.end_headers()
            return
        body = json.dumps(bodies[self.path]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


def serve(handler: type[BaseHTTPRequestHandler]) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class MaskTest(unittest.TestCase):
    def test_hostnames_become_stable_aliases(self) -> None:
        data = sample()
        cluster = object.__new__(relay.Cluster)
        relay.Cluster.mask(cluster, data)
        # Aliases follow node ID order, whatever order the array arrives in.
        aliases = {
            n["identity"]["node_id"]: n["identity"]["hostname"] for n in data["nodes"]
        }
        self.assertEqual(aliases, {"a": "node-1", "b": "node-2"})
        recent = [item["hostname"] for item in data["activity"]["recent"]]
        self.assertEqual(recent, ["node-1", "node-?"])
        self.assertIsNone(data["activity"]["reviews"][0]["hostname"])
        self.assertNotIn("host-", json.dumps(data))


@unittest.skipIf(ca_file() is None, "no system CA bundle for the relay context")
class RelayIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        FakeCluster.seen = []
        self.upstream = serve(FakeCluster)
        self.addCleanup(self.upstream.shutdown)
        self.addCleanup(self.upstream.server_close)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name) / "reader.json"
        host, port = self.upstream.server_address[:2]
        self.config.write_text(
            json.dumps(
                {"url": f"http://{host}:{port}/", "token": TOKEN, "ca_file": ca_file()}
            ),
            encoding="utf-8",
        )

    def test_relay_serves_masked_state_without_the_token(self) -> None:
        cluster = relay.Cluster(self.config, hide_hostnames=True)
        data = {key: cluster.get(path) for key, path in relay.PATHS.items()}
        cluster.mask(data)
        cluster.state = {"ok": True, **data}
        page = serve(relay.handler(cluster))
        self.addCleanup(page.shutdown)
        self.addCleanup(page.server_close)
        base = "http://{}:{}".format(*page.server_address[:2])

        with urllib.request.urlopen(base + "/api/state", timeout=5) as response:
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            body = response.read().decode()
        with urllib.request.urlopen(base + "/", timeout=5) as response:
            self.assertIn("text/html", response.headers["Content-Type"])

        self.assertEqual(FakeCluster.seen, ["Bearer " + TOKEN] * 3)
        self.assertNotIn(TOKEN, body)
        self.assertNotIn("host-alpha", body)
        self.assertEqual(json.loads(body)["nodes"][1]["identity"]["hostname"], "node-1")

    def test_unknown_paths_are_not_served(self) -> None:
        cluster = relay.Cluster(self.config, hide_hostnames=True)
        page = serve(relay.handler(cluster))
        self.addCleanup(page.shutdown)
        self.addCleanup(page.server_close)
        base = "http://{}:{}".format(*page.server_address[:2])
        for path in ("/relay.py", "/../reader.json", "/api/state/extra"):
            with (
                self.subTest(path=path),
                self.assertRaises(urllib.error.HTTPError) as ctx,
            ):
                urllib.request.urlopen(base + path, timeout=5)
            self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
