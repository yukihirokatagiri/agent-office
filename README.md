# agent-office

A screen that shows jobs running on [agent-cluster](https://github.com/yukihirokatagiri/agent-cluster) (work started from a person's instruction or from GitHub and Azure DevOps tickets) as the everyday life of a small company. It is a separate repository from agent-cluster.

Status: **early preparation** (2026-11-29). There is a prototype that runs on sample data, and a relay that shows a real agent-cluster on the prototype's office screen (`python3 live/relay.py --config reader.json`, or `--sample` without a cluster).

The interface with agent-cluster is defined on the agent-cluster side, in [Viewer API v1](https://github.com/yukihirokatagiri/agent-cluster/blob/main/docs/viewer-api-v1.md) (proposed).

## Contents

| Path | Content |
| --- | --- |
| [`prototype/`](prototype/README.md) | The prototype: one HTML file with fictional data. Open `index.html` in a browser |
| [`live/`](live/README.md) | A live view prototype: a page that draws real agent-cluster records, and the relay that serves it |
| [`docs/requirements.md`](docs/requirements.md) | Needs and requirements |

## Direction

The screen only shows. It does not submit, cancel, or otherwise operate jobs (decided).

The following are proposals, to be settled in a design document.

- The screen draws the state it reads. Configuration files change how it looks.
- A small relay serves the screen and reads the agent-cluster API on its behalf. The read credential is never passed to the browser.
- The screen runs on demo data when no agent-cluster is available.
- Only general-purpose read features are added to agent-cluster, not features specific to this screen.
- Displays based on real records are kept distinguishable from decoration.

## Publication and license

This is an experimental prototype with no quality assurance for commercial or production use. Displays based on real records are kept distinguishable from decoration.

agent-office is licensed under the [Apache License 2.0](LICENSE). See the [third-party notices](THIRD_PARTY_NOTICES.md) and the [security policy](SECURITY.md).

The prototype was originally made in an earlier personal project of the author. Its origin and rights are confirmed before publication, and required attribution is kept.
