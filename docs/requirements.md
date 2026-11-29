# Needs and requirements: agent-office

Status: as of 2026-11-29. "The screen only shows" in 8.1 is approved. Everything else is unapproved.

The subject is a screen that shows [agent-cluster](https://github.com/yukihirokatagiri/agent-cluster) jobs as the life of a company. The [prototype](../prototype/index.html) runs only on sample data and is not connected to agent-cluster (see its [README](../prototype/README.md) for its limits). A first [live view](../live/README.md) reads real records.

## How to read this

- A **need** is what the user asked for. A **requirement** is what the screen or system must do to meet it.
- The "Prototype" column: **Done** = works on sample data / **Partial** = works with gaps / **No** = absent. Done does not mean it works with a real agent-cluster.
- The "Handling" column: **Real** = shown from real records / **Staged** = only a story inside the screen, with no effect on real work / **Out of scope** = not built in the product.
- "(proposed)" marks a choice made by the builder without the user's explicit approval. All mappings in the "Handling" column are proposed.
- When a later instruction changed an earlier one, only the later one is recorded.

## 1. Goals

| ID | Need | Handling in the product |
| --- | --- | --- |
| G-1 | Agent work appears as the activity of Scrum teams, and people enjoy watching it | The purpose of the product |
| G-2 | The look and fun of a management simulation game (a view from above at an angle, small pixel-art people and numbers) | As is |
| G-3 | Usable in real development | Met by showing the real state of jobs and nodes. The screen does not drive work |
| G-4 | Scrum proceeds autonomously | Staged. agent-cluster drives the real work |
| G-5 | The team and organization maximize value | Staged. There are no records that measure real value |

Constraint: do not use artwork, characters, or names from existing works. Dedicated images come later.

## 2. Process

| ID | Requirement | Prototype | Handling |
| --- | --- | --- | --- |
| P-1 | Repeat sprints, and run sprint start, acceptance, sprint review, and retrospective automatically. Can switch to manual | Done (provisional decision rules) | Staged. Manual control only with demo data |
| P-2 | Hold a daily standup every morning (yesterday, today, blockers, PO priorities) | Done | Staged. Yesterday's and today's work can be built from records |
| P-3 | Developers take realistic tasks with acceptance criteria and a way to verify them | Partial (sample tasks) | Real. But the readable data has no task names or acceptance criteria (8.3) |
| P-4 | After implementation, another developer reviews (proposed) | Done | Staged. An agent-cluster review job is itself one sticky note |
| P-5 | Accept when the definition of done is met: acceptance criteria, tests, review by another person, explainable (proposed) | Partial (the PO does not actually check the criteria) | Staged. A successful job is not treated as accepted |
| P-6 | After acceptance, discuss how to explain it, then explain it to stakeholders and customers | Done | Staged |
| P-7 | In the retrospective, look at facts, choose one improvement, and apply it to the next work (proposed) | Partial (only the look and the share of findings change) | Staged |
| P-8 | Fixed sprint length. Take as much as the previous sprint delivered (proposed) | Partial (work finishes before the deadline matters) | Staged |
| P-9 | People can review the record of decisions later | Done | Real. Show the history of job and node events |
| P-10 | Do not decide consultations immediately. Without an answer, record a provisional decision (proposed) | Done | Staged. Real jobs do not consult anyone |

## 3. Value

All staged. agent-cluster has no records of customer feedback or outcomes. Do not make it look as if such records exist.

| ID | Requirement | Prototype |
| --- | --- | --- |
| V-1 | Show the product goal on screen (proposed) | Done |
| V-2 | Customer feedback (client visits, reviews) becomes sticky notes with the name of the person who heard it (proposed) | Done (up to 5 per team) |
| V-3 | Order the backlog by value (proposed) | Done |
| V-4 | See delivered results as numbers (proposed) | Partial (the numbers are fictional and always improve with each acceptance) |

## 4. Organization and people (staged)

| ID | Requirement | Prototype |
| --- | --- | --- |
| O-1 | Three Scrum teams with 3–7 developers each, different per team | Done |
| O-2 | One PO per team. POs consult each other. The user is team A's PO (proposed) | Done |
| O-3 | Departments of a company that develops its own service. No store operations department. 10 people in business and administration in total | Done |
| O-4 | Department names are not written on the map. They appear when a person is clicked | Done |
| O-5 | Everyone has a distinct English name | Done |
| O-6 | The user has an avatar that works (PC, phone, meetings, chats) | Done |
| O-7 | POs and developers talk often with stakeholders | Done |
| O-8 | Stakeholders do their own work (their duties, deals, meetings with POs, receiving visitors). At most one casual chat per person per day | Done |
| O-9 | Stakeholders spend time on another floor. The other floor is not drawn and is reached from the corridor | Done |
| O-10 | Stakeholders and POs often visit clients | Partial (POs are called back, so they visit less) |

## 5. The day and events (staged)

Time, weather, and events are all inside the screen. The rule against working after 18:00 does not stop real jobs either.

| ID | Requirement | Prototype |
| --- | --- | --- |
| T-1 | People arrive in the morning and leave in the evening. The wall clock shows the in-screen time exactly | Done |
| T-2 | People commute by bus, from houses, and along the sidewalk. Most take the bus | Done |
| T-3 | No work after 18:00 | Done |
| T-4 | On days the work finishes early, a social gathering starts at 18:00, with talk about the day and personal topics. "Early" means development finished by 16:00 (proposed) | Done |
| T-5 | Rain at most once in 7 days | Done |
| T-6 | Events such as external events, community activities, chores, and holidays | Done |
| T-7 | Members discuss, eat, and nap | Done |
| T-8 | Cars move faster during the night fast-forward | Done |

Real jobs also run at night. How to relate screen time to real time is undecided (section 10).

## 6. Places (staged)

| ID | Requirement | Prototype |
| --- | --- | --- |
| S-1 | One company seen from above at an angle, with a nap room, meeting room, and work room partitioned, plus a corridor and the outside of the building | Done |
| S-2 | The project room is free-address. Desks are wide, and developers and POs share them. Nobody uses yesterday's seat | Done |
| S-3 | A courtyard on the right. Nap room at the top right, refresh room at the bottom right (from the user's sketch; reading the bottom right as a refresh room is proposed) | Done |
| S-4 | The nap room is dim, with about three beds, out of earshot of the cafe and table tennis | Done |
| S-5 | The cafe is a separate room with several tables for 3–4 people and a coffee machine | Done |
| S-6 | A refresh room (table tennis and so on), not too large | Done |
| S-7 | Benches and a hammock in the courtyard | Done |
| S-8 | No archive or storeroom | Done |
| S-9 | People walk along the sidewalk out of the company. The road has two lanes with cars, family cars, trucks, buses, taxis, and electric cars | Done |
| S-10 | Daytime traffic at half the original amount, at most 3 cars on screen at night | Partial (briefly exceeded right after switching to night) |

## 7. Conversation, the cat, presentation (staged)

| ID | Requirement | Prototype |
| --- | --- | --- |
| C-1 | Very many kinds of chats and monologues, and conversations that go back and forth many times | Done (about 440,000 combinations, 8–14 lines) |
| C-2 | Conversations in each scene also vary a lot | Partial (101 lines in 502 phrasings; the meeting storyline is fixed) |
| C-3 | Monologues include work topics that fit the department and role | Done |
| C-4 | A cat in the project room behaves like a cat (sleeps a lot, wants attention, aloof, gets in the way, and so on) | Done (24 behaviors) |
| C-5 | Many small pixel numbers appear on screen for a sense of progress | Done |
| C-6 | The number of people and sticky notes can be changed | Done |
| C-7 | Cheerful scenes (walking, gathering, celebrating) | Done |

In the product, the number of sticky notes is set by real jobs. Changing the number of sticky notes (C-6) remains only for demo data.

## 8. Requirements for connecting to agent-cluster

The interface is defined on the agent-cluster side, in [Viewer API v1](https://github.com/yukihirokatagiri/agent-cluster/blob/main/docs/viewer-api-v1.md). Where this section and the contract differ, the contract is correct. The contract is proposed and describes the implementation on agent-cluster's main branch (commit `a382e7a`, 2026-11-29).

### 8.1 Role of the screen

| ID | Requirement | Status |
| --- | --- | --- |
| R-1 | The screen only shows. It does not submit, cancel, or accept jobs, or change settings (approved) | Live view: met |
| R-2 | Sticky notes, states, and results come from real records. What the records lack is shown as unknown, never filled in by guessing | Live view: met |
| R-3 | A successful job means only that the job ended and returned a result. A successful review is not treated as having no findings or as passing tests | Live view: met |
| R-4 | Decoration (chats, the cat, events, staged process) is distinguishable from real records and never counted in results | Live view: a legend labels the walking people as decoration |
| R-5 | A relay calls the agent-cluster read API with read-only (reader) access only. It never holds the operator credential | Live view: met |
| R-6 | Credentials are never passed to the browser or committed to the repository | Live view: met |
| R-7 | The screen runs on demo data without agent-cluster, and shows that it is a demo | No |
| R-8 | When agent-cluster cannot be reached, an old display is not presented as the current state | Live view: met (checked by stopping the Controller) |
| R-9 | Node names (hostnames) can be hidden. Published images and samples never use real names | Live view: hidden by default |

The earlier requirements for "a way for the user and Claude to converse" and "a path to receive answers to decisions" are out of scope because of R-1.

### 8.2 What the reader role can read

| API | What it tells |
| --- | --- |
| `GET /v1/nodes` | Node name, OS, capacity, available tools, latest load, online and ready |
| `GET /v1/activity` | Recent jobs and their states, running counts and recent jobs per node, ticket-driven runs (GitHub or Azure DevOps number, state of each step) |
| `GET /v1/events` | History of job state changes and node online/offline (up to 200 per request, paging back to older ones) |

- There is no push mechanism, so the relay polls.
- `/v1/activity` returns only recent work (about 10 finished jobs per kind). When many jobs run at once some are missed, so also read `/v1/events`.
- The contract covers these three endpoints and `/health` only. agent-office calls nothing else.

### 8.3 What cannot be read

| Item | Current state | Handling on screen (proposed) |
| --- | --- | --- |
| Job name or request content | Not in the lists | Show the kind and ID |
| Ticket title and URL | Only the number and provider | Show as "GitHub #12" |
| Review finding content and counts | Needs the operator role or a temporary settings login | Not shown |
| Progress within a job, questions, waiting for a person | Not recorded at all | Not shown. Not to be confused with decorative speech bubbles |
| Test results | Only success or failure of Compose jobs; no breakdown | Show success or failure only |
| Token usage | Needs the operator role | Not shown |
| Dependencies of workflows not started from a ticket | Needs the operator role | Show the jobs individually |

To show names or finding counts, add general-purpose read features to agent-cluster. Such additions are documented in agent-cluster's Viewer API once they are agreed.

agent-cluster has no job yet that implements a change from a person's instruction (a coding agent). The current job kinds are workspace (workspace check), review, compose (running tests), and inference (local LLM inference).

### 8.4 Mapping (proposed)

| agent-cluster | Screen |
| --- | --- |
| Job | One sticky note |
| Ticket-driven run | A group of sticky notes (one per step) |
| Node | A desk with a PC. Dark when not online |
| Running job | A developer works at that node's desk |

| Job state | Sticky note |
| --- | --- |
| `pending` | Not started |
| `running` | In progress |
| `succeeded` | Done (separate from acceptance) |
| `failed` | Failed, with the reason when there is one |
| `expired` | Timed out |
| `deferred` | Postponed, with the retry time |
| `cancelled` | Cancelled |
| `blocked` | Stopped because an earlier step failed (ticket-driven run steps only) |

The 36 people and the nodes do not correspond one to one. Who works on which job is a presentation choice of the screen, not a real assignment.

## 9. Non-functional

| ID | Requirement | Prototype |
| --- | --- | --- |
| N-1 | Users need only a browser. The relay talks only to agent-cluster, and the browser does not talk to external services | Prototype: no network access. Live view: met |
| N-2 | The main information is readable at about 1366×768 | Partial (names and speech bubbles overlap when people gather) |
| N-3 | Usable at phone width | Not checked |
| N-4 | Does not stop after running for a long time | Partial (only simulated runs of a few days checked) |
| N-5 | Maintainable code quality. Rebuild rather than reuse the prototype | No (the prototype grew by accretion) |
| N-6 | Configuration files change how the screen looks (proposed) | No |
| N-7 | Poll agent-cluster no more often than it can serve without hindering its work (proposed) | Live view: every 2 seconds, the contract's minimum |

## 10. Undecided

1. Whether the mapping (8.4) is right, especially how nodes relate to people and what to assign to the three teams.
2. Whether screen time follows real time. If not, how to show jobs at night or during fast-forward.
3. How far the staged sprints run when there are no real jobs.
4. Which read features to add to agent-cluster (job names, finding counts, and so on).
5. Who views the screen from where (only this PC, or others on the LAN). The relay's authentication depends on it.
6. Before publishing the screen or its images, confirm originality and the rights to assets, code and trademarks.
