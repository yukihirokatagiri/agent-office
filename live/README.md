# Live view (prototype)

A page that draws real agent-cluster records, and the relay that serves it. It is a small prototype separate from the [scrum company prototype](../prototype/README.md). The product design is not settled yet (as of 2026-11-29).

## Running it

Prepare an agent-cluster reader configuration file (`reader.json` with `url`, `token`, and `ca_file`) and start the relay with Python 3.12 or later. It uses only the standard library.

```sh
python3 live/relay.py --config /path/to/reader.json
```

Open `http://127.0.0.1:8780/` in a browser.

- The relay reads `GET /v1/nodes`, `/v1/activity`, and `/v1/events` every 2 seconds ([Viewer API v1](https://github.com/yukihirokatagiri/agent-cluster/blob/main/docs/viewer-api-v1.md)).
- Only the relay holds the token. The browser receives only `/api/state`.
- Node names are replaced with aliases such as `node-1` by default. Pass `--show-hostnames` to show the real names.
- The relay listens on `127.0.0.1` by default. It has no authentication, so serving other machines needs a separate decision.

## What the page shows

| Display | Source |
| --- | --- |
| Desk and monitor light | The node's `online`. A disconnected node's desk is dark |
| Seconds above a desk | Time since the running job became `running` |
| Sticky notes | Jobs from `/v1/activity` and `/v1/events`, in Waiting / Working / Done / Stopped |
| Events | `/v1/events` |
| "Done!" and confetti | A state change seen while the page is open |
| People walking around | **Decoration.** They do not represent real assignments |

When agent-cluster cannot be reached, the page shows the time of the last successful read and dims the display.

## Limitations

- A sticky note can show only the kind, a short ID, the node, the state, and times. agent-cluster has no job names or titles yet.
- New events are read from the latest 100, so some are missed when many jobs run at once.
- There is one person per node. The company life of the prototype (teams, time of day, conversations) is not included.
- There are no automated tests.
