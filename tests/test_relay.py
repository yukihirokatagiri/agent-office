"""Tests for the live view relay, using synthetic agent-cluster data only.

Standard library only: run with ``python3 -m unittest discover -s tests``.
"""

import importlib.util
import json
import os
import ssl
import subprocess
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
        self.addCleanup(self.upstream.server_close)
        self.addCleanup(self.upstream.shutdown)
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
        self.addCleanup(page.server_close)
        self.addCleanup(page.shutdown)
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
        self.addCleanup(page.server_close)
        self.addCleanup(page.shutdown)
        base = "http://{}:{}".format(*page.server_address[:2])
        for path in ("/relay.py", "/../reader.json", "/api/state/extra"):
            with (
                self.subTest(path=path),
                self.assertRaises(urllib.error.HTTPError) as ctx,
            ):
                urllib.request.urlopen(base + path, timeout=5)
            self.assertEqual(ctx.exception.code, 404)


class OfficeScreenTest(unittest.TestCase):
    def setUp(self) -> None:
        page = serve(relay.handler(relay.Sample()))
        self.addCleanup(page.server_close)
        self.addCleanup(page.shutdown)
        self.base = "http://{}:{}".format(*page.server_address[:2])

    def fetch(self, path: str) -> tuple[str, str]:
        with urllib.request.urlopen(self.base + path, timeout=5) as response:
            return response.headers["Content-Type"], response.read().decode()

    def test_office_page_is_the_prototype_plus_the_live_mode(self) -> None:
        kind, body = self.fetch("/")
        self.assertIn("text/html", kind)
        self.assertTrue(body.endswith('<script src="/office-live.js"></script>\n'))
        self.assertIn('id="room"', body)
        prototype = (ROOT / "prototype/index.html").read_text(encoding="utf-8")
        self.assertNotIn("office-live.js", prototype)
        kind, script = self.fetch("/office-live.js")
        self.assertIn("javascript", kind)
        self.assertIn("/api/state", script)
        self.assertIn("Events", self.fetch("/simple")[1])

    def test_developer_muttering_is_served_next_to_the_office(self) -> None:
        kind, body = self.fetch("/dev-mutters.js")
        self.assertIn("javascript", kind)
        self.assertIn("const DEV_MUTTERS = [", body)
        self.assertGreater(body.count('\n  "'), 1000)
        self.assertIn('<script src="dev-mutters.js"></script>', self.fetch("/")[1])

    def test_requests_for_another_host_name_are_refused(self) -> None:
        for host, status in (("attacker.example.test", 403), ("localhost:1234", 200)):
            request = urllib.request.Request(
                self.base + "/api/state", headers={"Host": host}
            )
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    got = response.status
            except urllib.error.HTTPError as exc:
                got = exc.code
            self.assertEqual(got, status, host)

    def test_sample_records_have_the_viewer_api_shapes(self) -> None:
        seen = set()
        for moment in range(0, 120, 6):
            state = relay.sample_state(1_800_000_000 + moment)
            self.assertIsInstance(state["nodes"], list)
            self.assertIsInstance(state["events"], list)
            for node in state["nodes"]:
                self.assertLessEqual({"identity", "snapshot", "online"}, set(node))
                seen.add(node["online"])
            for job in state["activity"]["node_jobs"]:
                seen.add(job["status"])
        self.assertLessEqual({True, False, "running", "succeeded", "failed"}, seen)
        run = state["activity"]["issue_runs"][0]
        self.assertLessEqual({"provider", "number", "states", "finished_at"}, set(run))
        self.assertIn("deferred", [j["status"] for j in state["activity"]["reviews"]])

    def test_a_sample_job_succeeds_under_the_id_it_ran_with(self) -> None:
        running: set[str] = set()
        completed: set[str] = set()
        for step in range(30):
            state = relay.sample_state(1_800_000_000 + step * 12)
            for job in state["activity"]["node_jobs"]:
                (running if job["status"] == "running" else completed).add(job["id"])
        self.assertTrue(running & completed)

    def test_the_sample_reaches_moments_when_all_work_has_ended(self) -> None:
        idle = busy = 0
        for step in range(36):
            state = relay.sample_state(1_800_000_000 + step * 12)
            jobs = state["activity"]["node_jobs"] + state["activity"]["reviews"]
            unfinished = [j for j in jobs if j["status"] in ("running", "pending")]
            if unfinished:
                busy += 1
            else:
                idle += 1
                self.assertIsNotNone(state["activity"]["issue_runs"][0]["finished_at"])
        self.assertGreater(idle, 0)
        self.assertGreater(busy, 0)


_hook_spec = importlib.util.spec_from_file_location(
    "hook", ROOT / "live/claude_hook.py"
)
assert _hook_spec is not None and _hook_spec.loader is not None
hook = importlib.util.module_from_spec(_hook_spec)
_hook_spec.loader.exec_module(hook)


class PermissionWaitTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "attention"

    def event(self, name: str, **extra: object) -> None:
        hook.handle(
            {"session_id": "s1", "hook_event_name": name, "cwd": "/work/demo", **extra},
            self.state,
        )

    def test_waiting_is_recorded_without_the_command_and_then_cleared(self) -> None:
        self.event(
            "PermissionRequest", tool_name="Bash", tool_input={"command": "SECRET"}
        )
        self.event(
            "Notification", notification_type="permission_prompt", message="SECRET"
        )
        (record,) = relay.attention(self.state)
        self.assertEqual((record["project"], record["tool"]), ("demo", "Bash"))
        stored = "".join(p.read_text() for p in self.state.iterdir())
        self.assertNotIn("SECRET", stored)
        self.assertNotIn("/work", stored)
        self.event("PostToolUse")
        self.assertEqual(relay.attention(self.state), [])

    def test_a_wait_ends_when_the_transcript_changes_after_it(self) -> None:
        transcript = self.state.parent / "session.jsonl"
        transcript.write_text("request" + chr(10), encoding="utf-8")
        self.event(
            "PermissionRequest", tool_name="Bash", transcript_path=str(transcript)
        )
        (record_file,) = self.state.glob("*.json")
        asked_at = record_file.stat().st_mtime

        os.utime(transcript, (asked_at + 0.5, asked_at + 0.5))  # the request itself
        (shown,) = relay.attention(self.state)
        self.assertEqual(set(shown), {"project", "tool", "since"})  # no path served

        os.utime(transcript, (asked_at + 5, asked_at + 5))  # rejected or approved
        self.assertEqual(relay.attention(self.state), [])

        transcript.unlink()  # without a transcript the warning stays
        self.assertEqual(len(relay.attention(self.state)), 1)

    def test_the_state_directory_is_private_atomic_and_ignored_by_git(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.state.parent)], check=True)
        self.event("PermissionRequest", tool_name="Bash")
        names = sorted(p.name for p in self.state.iterdir())
        self.assertFalse([n for n in names if n.endswith(".tmp")], names)
        self.assertIn(".gitignore", names)
        status = subprocess.run(
            ["git", "-C", str(self.state.parent), "status", "--porcelain", "-uall"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertNotIn("attention", status.stdout)
        if os.name != "nt":
            self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)
            (record,) = self.state.glob("*.json")
            self.assertEqual(record.stat().st_mode & 0o777, 0o600)

    def test_a_directory_holding_other_files_is_left_alone(self) -> None:
        self.state.mkdir()
        (self.state / "notes.txt").write_text("mine", encoding="utf-8")
        before = self.state.stat().st_mode
        self.event("PermissionRequest", tool_name="Bash")
        self.assertEqual([p.name for p in self.state.iterdir()], ["notes.txt"])
        self.assertEqual(self.state.stat().st_mode, before)

    def test_the_transcript_path_and_waits_are_never_served_to_a_network(self) -> None:
        transcript = self.state.parent / "private-session.jsonl"
        transcript.write_text("x", encoding="utf-8")
        self.event(
            "PermissionRequest", tool_name="Bash", transcript_path=str(transcript)
        )
        for loopback_only, expected in ((True, 1), (False, 0)):
            page = serve(relay.handler(relay.Sample(), self.state, loopback_only))
            self.addCleanup(page.server_close)
            self.addCleanup(page.shutdown)
            url = f"http://127.0.0.1:{page.server_address[1]}/api/state"
            with urllib.request.urlopen(url, timeout=5) as response:
                body = response.read().decode()
            self.assertNotIn("private-session", body)
            waits = json.loads(body).get("attention", [])
            mine = [w for w in waits if w["project"] == "demo"]
            self.assertEqual(len(mine), expected, loopback_only)

    def test_other_notifications_and_stale_records_are_ignored(self) -> None:
        self.event("Notification", notification_type="idle_prompt")
        self.assertEqual(relay.attention(self.state), [])
        self.event("PermissionRequest", tool_name="Write")
        self.assertEqual(relay.attention(self.state, max_age=-1), [])
        self.event("Stop")
        self.assertEqual(relay.attention(self.state), [])

    def test_hook_command_prints_nothing_and_succeeds_on_bad_input(self) -> None:
        for payload in (b"not json", b'{"session_id": "x", "hook_event_name": "Stop"}'):
            result = subprocess.run(
                [sys.executable, str(ROOT / "live/claude_hook.py"), str(self.state)],
                input=payload,
                capture_output=True,
                check=False,
            )
            self.assertEqual((result.returncode, result.stdout), (0, b""))


if __name__ == "__main__":
    unittest.main()
