# Study Tutor (A2A)

The student talks only to the **Tutor**. The Tutor is an A2A **client**. It discovers three specialist A2A **servers**, routes by the skills on their Agent Cards, and consumes their task streams.

Each specialist is one A2A server, matching the server diagram:

```
Student
  │  (chat — not A2A)
  ▼
Tutor                         A2A client: discovery, skill routing, streaming
  │  JSON-RPC  +  SSE stream
  ▼
┌─ A2A server (Quiz | Explainer | Study Planner) ─────────────┐
│  HTTP  →  Protocol handler  →  Task store                   │
│              ▲                      │                        │
│              │                      ▼                        │
│         Event queue  ←  Executor  →  Agent                  │
│                              │                               │
│                         LMS MCP client                       │
└──────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
                            LMS MCP server   (course data)
```

The SDK owns HTTP, the protocol handler, the task store, and the event queue. The code you write next is the **Executor** and the **Agent** inside each specialist, plus the Tutor's discovery, routing, and stream consumer.

## Who does what

| Process | Role | Protocol | Port |
| --- | --- | --- | --- |
| `tutor` | Student-facing client. Discovers cards, picks a skill, streams the task. | A2A client | — |
| `agents/quiz` | Generates and grades quizzes. | A2A server | 8001 |
| `agents/explainer` | Explains a concept at the student's level. | A2A server | 8002 |
| `agents/study_planner` | Builds a schedule from deadlines. | A2A server | 8003 |
| `lms_mcp` | Course outlines, progress, deadlines. | MCP | 8100 |

Specialists do not call each other. Only the Tutor delegates, and only over A2A. Course facts come from the LMS MCP, not from the Tutor inventing them.

## Discovery

Each specialist serves its card at `GET /.well-known/agent-card.json`. Checked-in copies live next to each agent as `agent_card.json`. The live card is what the Tutor fetches.

Addresses to discover are in `config/registry.json`. Adding a specialist means publishing a card and adding its base URL. The Tutor does not hardcode skill lists.

## Skill routing

The Tutor matches the student request to a **skill id** on a discovered card, then sends the A2A message to that card's JSON-RPC interface.

| Agent | Skill id | What it is for |
| --- | --- | --- |
| Quiz | `generate_quiz` | Build a quiz from LMS course material |
| Quiz | `grade_quiz` | Grade the student's answers |
| Explainer | `explain_concept` | Explain one concept at the student's level |
| Study Planner | `build_schedule` | Build a schedule from LMS deadlines |

## Streaming

Every card sets `capabilities.streaming` to true. A specialist executor pushes status and artifact events onto the event queue. The Tutor reads that stream and shows progress before the task reaches a terminal state.

JSON-RPC methods the servers expose (SDK routes, not hand-rolled):

- `message/send` — one response when the task finishes
- `message/stream` — server-sent events while the task runs
- `tasks/get` — read a stored task
- `tasks/cancel` — cancel via the executor

## What is structure, and what you write next

| Path | Status |
| --- | --- |
| `agents/*/agent_card.json` | Contract. Served later by the server entrypoint. |
| `agents/*/agent.py` | Empty agent. Domain logic goes here. |
| `agents/*/agent_executor.py` | Empty executor. Bridges the protocol to the agent and the event queue. |
| `agents/*/__main__.py` | Server wiring point: card routes, JSON-RPC routes, task store, executor. |
| `tutor/discovery.py` | Fetch cards from the registry. |
| `tutor/skill_router.py` | Pick a skill from the cards just fetched. |
| `tutor/host.py` | Send the A2A message and consume the stream. |
| `lms_mcp/server.py` | MCP tool surface for course data. |
| `shared/lms_client.py` | Client the specialist agents call. |

## Layout

```
config/registry.json          base URLs the Tutor discovers
tutor/                        A2A client
agents/quiz/                  A2A server
agents/explainer/             A2A server
agents/study_planner/         A2A server
lms_mcp/                      MCP server
shared/lms_client.py          MCP client used inside each agent
```
