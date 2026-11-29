"""Serve the agent-office live view and relay read-only agent-cluster state.

The relay holds the reader token. The browser only sees /api/state.
Standard library only; Python 3.12 or later.
"""

import argparse
import json
import re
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
HERE = Path(__file__).resolve().parent
SIMPLE_PAGE = HERE / "index.html"
LIVE_SCRIPT = HERE / "office-live.js"
OFFICE_PAGE = HERE.parent / "prototype" / "index.html"
MUTTERS_SCRIPT = HERE.parent / "prototype" / "dev-mutters.js"


def office_page() -> bytes:
    """The office screen with the live mode appended to the prototype."""
    script = b'<script src="/office-live.js"></script>\n'
    return OFFICE_PAGE.read_bytes() + script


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


def answered(record: dict, asked_at: float, margin: float = 1.5) -> bool:
    """Whether the session transcript changed after the permission was asked.

    Only its modification time is read. The margin covers the request itself
    being written just before the hook ran.
    """
    try:
        transcript = str(record.get("transcript") or "")
        return bool(transcript) and Path(transcript).stat().st_mtime > asked_at + margin
    except OSError:
        return False


def attention(state_dir: Path | None, max_age: float = 3600) -> list[dict]:
    """Sessions waiting for a permission, as recorded by claude_hook.py."""
    found = []
    if state_dir and state_dir.is_dir():
        for path in sorted(state_dir.glob("*.json")):
            try:
                if time.time() - path.stat().st_mtime > max_age:
                    continue
                record = json.loads(path.read_text(encoding="utf-8"))
                if answered(record, path.stat().st_mtime):
                    continue
                found.append(
                    {key: str(record[key])[:80] for key in ("project", "tool", "since")}
                )
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return found


class Sample:
    """Synthetic records shaped like Viewer API v1, for trying the screen."""

    def snapshot(self) -> bytes:
        return json.dumps(sample_state(time.time())).encode()


def sample_state(seconds: float) -> dict:
    def at(offset: float) -> str:
        return datetime.fromtimestamp(seconds - offset, UTC).isoformat()

    names = ["node-1", "node-2", "node-3", "node-4", "node-5"]
    kinds = ["review", "compose", "inference", "workspace", "review"]
    # A round of six steps: jobs end one by one and then all work is done.
    step = int(seconds // 12)
    round_, phase = step // 6, step % 6
    elapsed = seconds % 12
    nodes, node_jobs, events = [], [], []
    for i, name in enumerate(names):
        online = not (i == 4 and round_ % 3 == 2)
        nodes.append(
            {
                "identity": {"node_id": name, "hostname": name},
                "snapshot": {"cpu_utilization_percent": 10 + (step * 7 + i * 13) % 60},
                "online": online,
            }
        )
        if not online:
            continue
        busy = phase < 2 + i % 3
        status = "running" if busy else "succeeded"
        # now and then a test run fails, to show the failure notice
        if kinds[i] == "compose" and not busy and round_ % 2 == 1:
            status = "failed"
        job = {
            "id": f"{i}a{round_ % 100000:05d}0-sample",
            "node_id": name,
            "kind": kinds[i],
            "status": status,
            "created_at": at(elapsed + 30),
            "ended_at": None if busy else at(elapsed),
        }
        node_jobs.append(job)
        events.append(
            {
                "id": step * 10 + i,
                "occurred_at": at(elapsed),
                "kind": job["kind"],
                "status": status,
                "job_id": job["id"],
                "node_id": name,
                "reason": "sample failure" if status == "failed" else None,
            }
        )
    # now and then, a synthetic permission request to show the warning
    asking = [{"project": "sample-project", "tool": "Bash", "since": at(elapsed)}]
    working = phase < 4
    waiting = {
        "id": f"9f{round_ % 100000:05d}0-sample",
        "hostname": None,
        "status": "pending" if working else "cancelled",
        "created_at": at(5),
    }
    postponed = {
        "id": "7e000000-sample",
        "hostname": "node-1",
        "status": "deferred",
        "created_at": at(600),
        "retry_at": at(-1800),
    }
    review_state = "running" if working else "succeeded"
    run = {
        "id": "run-sample",
        "created_at": at(900),
        "finished_at": None if working else at(elapsed),
        "provider": "github",
        "number": "12",
        "states": {
            "plan": "succeeded",
            "review": review_state,
            "test": "waiting" if working else "succeeded",
        },
    }
    # an earlier run of another ticket, with step names carrying job UUIDs
    earlier = {
        "id": "run-earlier",
        "created_at": at(3600),
        "finished_at": at(3000),
        "provider": "ado",
        "number": "34",
        "states": {
            "review": "succeeded",
            **{
                f"workspace-00000000-0000-4000-8000-00000000000{i}": "succeeded"
                for i in range(4)
            },
        },
    }
    return {
        "ok": True,
        "error": None,
        "fetched_at": at(0),
        "last_ok_at": at(0),
        "nodes": nodes,
        "activity": {
            "node_jobs": node_jobs,
            "reviews": [waiting, postponed],
            "issue_runs": [run, earlier, {**earlier, "id": "run-oldest"}],
        },
        "events": events[::-1],
        "attention": asking if step % 5 == 2 else [],
    }


LOOPBACK_NAMES = {"127.0.0.1", "localhost", "[::1]"}


def handler(
    cluster: Cluster | Sample,
    attention_dir: Path | None = None,
    loopback_only: bool = True,
) -> type[BaseHTTPRequestHandler]:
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
            # A web page elsewhere could point its own name at 127.0.0.1 and
            # read the records through the browser (DNS rebinding).
            name = re.sub(r":\d+$", "", self.headers.get("Host", ""))
            if loopback_only and name.lower() not in LOOPBACK_NAMES:
                self.send(403, b"unexpected host", "text/plain")
                return
            if self.path == "/api/state":
                body = cluster.snapshot()
                if not loopback_only and b'"attention"' in body:
                    state = json.loads(body)
                    state.pop("attention", None)
                    body = json.dumps(state).encode()
                # folder and tool names stay on this PC: not served to a network
                waiting = attention(attention_dir) if loopback_only else []
                if waiting:
                    state = json.loads(body)
                    state["attention"] = waiting
                    body = json.dumps(state).encode()
                self.send(200, body, "application/json")
            elif self.path in ("/", "/index.html"):
                self.send(200, office_page(), "text/html; charset=utf-8")
            elif self.path == "/simple":
                self.send(200, SIMPLE_PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/dev-mutters.js":
                self.send(200, MUTTERS_SCRIPT.read_bytes(), "text/javascript; charset=utf-8")
            elif self.path == "/office-live.js":
                self.send(200, LIVE_SCRIPT.read_bytes(), "text/javascript; charset=utf-8")
            else:
                self.send(404, b"not found", "text/plain")

        def log_message(self, format: str, *args: object) -> None:
            pass

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--config", type=Path, help="agent-cluster reader.json")
    source.add_argument("--sample", action="store_true", help="use synthetic records")
    parser.add_argument(
        "--attention-dir", type=Path, help="state directory of claude_hook.py"
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--show-hostnames", action="store_true")
    args = parser.parse_args()
    if args.interval < 2:
        parser.error("--interval must be at least 2 seconds")
    cluster: Cluster | Sample = Sample()
    if args.config:
        cluster = Cluster(args.config, hide_hostnames=not args.show_hostnames)
        threading.Thread(
            target=cluster.poll, args=(args.interval,), daemon=True
        ).start()
    server = ThreadingHTTPServer(
        (args.host, args.port),
        handler(cluster, args.attention_dir, args.host in ("127.0.0.1", "localhost", "::1")),
    )
    print(f"agent-office live view on http://{args.host}:{args.port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
