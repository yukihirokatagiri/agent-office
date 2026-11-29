"""Claude Code hook that tells the office screen when a permission is awaited.

Usage as a hook command: python claude_hook.py STATE_DIR

It only observes: it prints nothing and always exits 0, so it cannot change a
permission decision. For each waiting session it writes one small file holding
the project folder name, the tool name, the time and where Claude Code keeps
the session transcript. Rejecting a prompt calls no hook, so the relay treats a
wait as answered once that transcript changes; it never reads the transcript.
Commands, file contents and prompts are not stored.

STATE_DIR must be a directory of its own. The hook limits it to the current
user, keeps it out of Git with its own .gitignore, and replaces files
atomically. If the directory already holds anything else, nothing is written.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

CLEARING = {
    "PostToolUse",
    "PostToolUseFailure",
    "PermissionDenied",
    "UserPromptSubmit",
    "Stop",
    "SessionEnd",
}
OWN_FILES = re.compile(r"[0-9a-f]{16}\.(json|\d+\.tmp)|\.gitignore|\.restricted")


def restrict(state_dir: Path) -> None:
    """Allow only the current user to read the directory and what is in it."""
    if os.name != "nt":
        os.chmod(state_dir, 0o700)
        return
    marker = state_dir / ".restricted"
    user = os.environ.get("USERNAME")
    if marker.exists() or not user:
        return
    result = subprocess.run(
        ["icacls", str(state_dir), "/inheritance:r", "/grant:r", f"{user}:(OI)(CI)F"],
        capture_output=True,
        check=False,
        timeout=10,
    )
    if result.returncode == 0:
        marker.write_text("", encoding="utf-8")


def prepare(state_dir: Path) -> bool:
    """Create and protect the state directory; refuse one that is not ours."""
    state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    if any(not OWN_FILES.fullmatch(entry.name) for entry in state_dir.iterdir()):
        return False
    restrict(state_dir)
    ignore = state_dir / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    return True


def write_atomically(path: Path, text: str) -> None:
    """Readers see the old record or the new one, never part of one."""
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def handle(event: dict, state_dir: Path) -> None:
    session = str(event.get("session_id") or "")
    if not session:
        return
    name = hashlib.sha256(session.encode()).hexdigest()[:16] + ".json"
    path = state_dir / name
    kind = event.get("hook_event_name")
    waiting = kind == "PermissionRequest" or (
        kind == "Notification"
        and event.get("notification_type") == "permission_prompt"
    )
    if waiting:
        if path.exists() and not event.get("tool_name"):
            return  # keep the record that already names the tool
        record = {
            "project": Path(str(event.get("cwd") or "")).name,
            "tool": str(event.get("tool_name") or ""),
            "since": datetime.now(UTC).isoformat(),
            "transcript": str(event.get("transcript_path") or ""),
        }
        if prepare(state_dir):
            write_atomically(path, json.dumps(record))
    elif kind in CLEARING:
        path.unlink(missing_ok=True)


def main() -> None:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", "replace")
        handle(json.loads(raw), Path(sys.argv[1]))
    except Exception:  # noqa: BLE001 - an observer must never disturb Claude Code
        pass


if __name__ == "__main__":
    main()
