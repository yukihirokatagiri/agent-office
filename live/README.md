# Live view (prototype)

The relay that reads agent-cluster, and two screens that draw its records. The product design is not settled yet (as of 2026-11-29).

| Address | Screen |
| --- | --- |
| `http://127.0.0.1:8780/` | The office: the [scrum company prototype](../prototype/README.md) in live mode (`office-live.js`). Its on-screen text is in Japanese |
| `http://127.0.0.1:8780/simple` | A small table-like view |

Opening `prototype/index.html` as a file still runs the simulation with fictional data.

## Running it

Start the relay with Python 3.12 or later. It uses only the standard library. To try the screens without a cluster, use synthetic records:

```sh
python3 live/relay.py --sample
```

For a real cluster, prepare an agent-cluster reader configuration file (`reader.json` with `url`, `token`, and `ca_file`; keep it outside the repository):

```sh
python3 live/relay.py --config /path/to/reader.json
```

- The relay reads `GET /v1/nodes`, `/v1/activity`, and `/v1/events` every 2 seconds ([Viewer API v1](https://github.com/yukihirokatagiri/agent-cluster/blob/main/docs/viewer-api-v1.md)).
- Only the relay holds the token. The browser receives only `/api/state`.
- Node names are replaced with aliases such as `node-1` by default. Pass `--show-hostnames` to show the real names.
- While it listens on loopback, requests naming another host are refused.
- The relay listens on `127.0.0.1` by default. It has no authentication, so serving other machines needs a separate decision.

## What the office shows

| Display | Source |
| --- | --- |
| One developer and desk per node | `/v1/nodes`. A disconnected node has no developer and its label says so |
| A developer working at the desk, with the job kind and seconds | The node's `running` job |
| Sticky notes in Waiting / Working / Done / Stopped | Jobs from `/v1/activity` and `/v1/events` |
| Node list and event list | `/v1/nodes`, `/v1/events` |
| Confetti and "完了" | A state change seen while the page is open |
| Sprint review | Opens once all work has ended (nothing running or pending, no request with steps left; deferred jobs are not waited for). The developers of the jobs that succeeded since the last review present their kind, ID and node; the banner also counts failures. The gathering, the reply and thanks to each report, and the applause are decoration, and nothing is accepted or judged |
| Names, and the card shown when a person is clicked | Names and departments are fictional. A developer's card shows the node it stands for and that node's running job from the records; other activity is marked as decoration |
| Notice cards "！知らせ" | A job that became `failed` or `expired`, or a node that went offline, while the page is open. Kept 10 minutes or until dismissed |
| "切断中のノード", "延期中" | Offline nodes, and `deferred` jobs with their retry time |
| "依頼ごとの進み" | `issue_runs`: provider, number and the state of each step |
| "今日のまとめ" | Finished jobs in the events this browser has received today. Only the latest 100 events are read at a time, so busy periods can be undercounted |
| "音と通知" button | Off by default. A beep and a desktop notification for failures, lost nodes and permission waits |
| Warning ！許可待ち and a developer who comes to the front of the project room and calls until it is answered | A Claude Code session on this PC waiting for a permission (see below). Not from agent-cluster |
| Walking, speech bubbles and conversations, breaks (also while a job runs), the cat, cars | **Decoration.** They do not represent real assignments or progress |

The simulation's sprints, decisions and value figures are switched off in live mode, because they would look like records. Developers mutter the lines in `prototype/dev-mutters.js`, which are about programming in general and never about the real job; product owners make small talk. Records are drawn as dark tags above the desks, speech as white bubbles.

## Limitations

- A sticky note can show only the kind, a short ID, the node, the state, and times. agent-cluster has no job names or titles yet.
- New events are read from the latest 100, so some are missed when many jobs run at once.
- There is one developer per node. The office always shows daytime; real time is in the header.
- The screens have no automated browser tests; the relay and the hook have unit and integration tests.

## Warning when Claude Code waits for a permission

agent-cluster does not record this, so it comes from [Claude Code hooks](https://code.claude.com/docs/en/hooks) on the PC that runs the relay. `claude_hook.py` only observes: it prints nothing, exits 0 and cannot allow or deny anything.

**Purpose:** show on the office screen that a session on this PC is waiting for you. Nothing else uses the records.

**Stored per waiting session**, in a file named by a hash of the session ID:

| Field | Content | Shown on screen |
| --- | --- | --- |
| `project` | The name of the working folder, not its path | Yes |
| `tool` | The tool asking for permission | Yes |
| `since` | When it asked | Yes |
| `transcript` | Local path of the session transcript (it contains your user name) | No. The relay reads only its modification time |

Commands, file contents and prompts are not stored.

**Where it goes:** nowhere outside this PC. The relay serves `project`, `tool` and `since` only while it listens on loopback, and never the transcript path. Give the hook a directory of its own: it limits that directory to your user (mode 0700, or an access list on Windows), writes a `.gitignore` so it cannot be committed, replaces files atomically, and writes nothing if the directory holds other files. On Windows the access list is set with `icacls`; if that fails, the records are still written with the folder's inherited permissions. Administrators of the PC can read them either way.

**What the detection can and cannot do** (observed with Claude Code 2.1.332):

- Approving a prompt is reported by `PostToolUse` when the tool finishes, so the warning stays while an approved long command runs, until the transcript changes.
- Rejecting a prompt calls no hook at all. The relay treats a wait as answered when the transcript changes afterwards; if something else writes to the transcript during a wait, the warning disappears early.
- Without any of these signals a record is ignored after one hour.
- Only sessions on this PC with the hook registered are seen. Other tools, the cluster nodes and other kinds of waiting, such as an open question, are not detected or have not been checked.

Start the relay with `--attention-dir <state-dir>` and register the hook in your Claude Code `settings.json` (adjust both paths):

```json
{
  "hooks": {
    "PermissionRequest": [{ "hooks": [{ "type": "command", "command": "python", "args": ["/path/to/agent-office/live/claude_hook.py", "/path/to/attention-state"], "async": true }] }],
    "Notification": [{ "matcher": "permission_prompt", "hooks": [{ "type": "command", "command": "python", "args": ["/path/to/agent-office/live/claude_hook.py", "/path/to/attention-state"], "async": true }] }]
  }
}
```

Add the same command for `PostToolUse`, `PostToolUseFailure`, `PermissionDenied`, `UserPromptSubmit`, `Stop` and `SessionEnd` so the warning is cleared. A record older than one hour is ignored. The hook runs your copy of the script with your rights, so keep it unchanged and reviewed.

