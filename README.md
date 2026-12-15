# Study Tutor Backend: A2A + MCP

This directory contains a local multi-agent study tutor prototype. A student
talks to the Tutor through a CLI or HTTP gateway. The Tutor discovers specialist
agents from a registry and selects a skill advertised by a live Agent Card.
Specialists obtain course material, progress, and deadlines from an LMS MCP
server.

> **Project status:** This is a local development prototype, not a production
> deployment. The LMS data and A2A task store are in memory, services bind to
> localhost, authentication is not configured, and the Tutor currently sends
> and parses its streaming A2A request with `httpx` rather than an A2A SDK
> client abstraction. See [Current limitations](#current-limitations).

## Contents

- [Architecture](#architecture)
- [Request lifecycle](#request-lifecycle)
- [Backend file guide](#backend-file-guide)
- [Configuration](#configuration)
- [Setup and run](#setup-and-run)
- [Tutor HTTP API](#tutor-http-api)
- [Tests and logging](#tests-and-logging)
- [Current limitations](#current-limitations)

## Architecture

```text
Student
  ├── Tutor CLI: python -m tutor
  └── Tutor HTTP gateway: http://127.0.0.1:8000
         ├── GET /agents
         └── POST /chat
                │
                ├── reads specialist URLs from config/registry.json
                ├── fetches live /.well-known/agent-card.json cards
                ├── routes to one advertised skill
                └── streams A2A events from that specialist
                      ├── Quiz Agent          :8001
                      ├── Explainer Agent     :8002
                      └── Study Planner Agent :8003
                                │
                                └── shared/lms_client.py (MCP client)
                                            │
                                            ▼
                                  LMS MCP Server :8100/mcp
```

### A2A and MCP roles

- **A2A** is the boundary between the Tutor and each specialist. A specialist
  runs an A2A server, publishes an Agent Card, accepts a task, and streams
  status and artifact events.
- **MCP** is the boundary between specialists and LMS data. The LMS server
  exposes tools, and specialists call those tools through `LmsClient`.
- **Tutor-only orchestration:** specialists do not invoke one another. The
  Tutor discovers and delegates to a specialist; it does not fetch LMS course,
  progress, or deadline data itself.

The specialist A2A servers use `a2a-sdk` server types, Starlette routes, and
Uvicorn. The LMS server uses `mcp`'s `FastMCP` and streamable-HTTP transport.
The Tutor uses Agent Cards for dynamic skill discovery and `httpx` to make its
current JSON-RPC streaming request.

### Services and default ports

| Service | Python module | Default address | Responsibility |
| --- | --- | --- | --- |
| Tutor HTTP gateway | `tutor.server` | `http://127.0.0.1:8000` | Frontend-facing `/agents` and `/chat` endpoints |
| Quiz specialist | `agents.quiz` | `http://127.0.0.1:8001` | Quiz generation and grading |
| Explainer specialist | `agents.explainer` | `http://127.0.0.1:8002` | Concept explanations tailored to LMS progress |
| Study Planner specialist | `agents.study_planner` | `http://127.0.0.1:8003` | Study schedules using LMS deadlines |
| LMS MCP server | `lms_mcp.server` | `http://127.0.0.1:8100/mcp` | Course, concept, progress, and deadline tools |
| Tutor CLI | `tutor` | — | Interactive terminal client |

## Request lifecycle

1. **Discovery:** `tutor.discovery` reads the `agents` array in
   `config/registry.json` and requests
   `/.well-known/agent-card.json` from each configured base URL.
2. **Routing:** `tutor.skill_router` scores each card skill using token
   overlap with its ID, name, description, tags, and examples, then selects the
   highest-scoring skill.
3. **Delegation:** `tutor.host.stream_task` sends the student text and selected
   `skill_id` to the specialist's JSON-RPC endpoint and yields parsed SSE data
   events.
4. **Task execution:** the specialist's `AgentExecutor` uses the A2A
   `RequestContext` and `TaskUpdater` to emit a working status, invoke its
   domain agent, add an artifact, and complete the task.
5. **LMS lookup:** when needed, domain logic calls `shared.lms_client.LmsClient`,
   which connects to the configured MCP server and invokes a registered tool.
6. **Presentation:** the CLI prints status and artifact events. The HTTP
   gateway collects the events, formats the artifact into its response shape,
   and returns JSON.

## Backend file guide

The tree below lists the backend's source, configuration, tests, and
documentation. `.venv`, `__pycache__`, `.pytest_cache`, `*.egg-info`, and
`logs/study-tutor.log` are generated or local runtime data and are not source
modules.

```text
backend/
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
├── Study_Tutor_Backend_Guide.pdf
├── agents/
│   ├── __init__.py
│   ├── quiz/
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── agent.py
│   │   ├── agent_card.json
│   │   └── agent_executor.py
│   ├── explainer/
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── agent.py
│   │   ├── agent_card.json
│   │   └── agent_executor.py
│   └── study_planner/
│       ├── __init__.py
│       ├── __main__.py
│       ├── agent.py
│       ├── agent_card.json
│       └── agent_executor.py
├── config/
│   └── registry.json
├── lms_mcp/
│   ├── __init__.py
│   └── server.py
├── shared/
│   ├── __init__.py
│   ├── logging_config.py
│   └── lms_client.py
├── tests/
│   ├── __init__.py
│   ├── test_discovery.py
│   ├── test_logging_config.py
│   ├── test_quiz_answers.py
│   ├── test_routing.py
│   ├── test_streaming.py
│   └── test_study_planner.py
└── tutor/
    ├── __init__.py
    ├── __main__.py
    ├── discovery.py
    ├── host.py
    ├── server.py
    └── skill_router.py
```

### Project configuration and documentation

| File | Purpose |
| --- | --- |
| `pyproject.toml` | Package metadata, Python requirement (3.10+), runtime dependencies (`a2a-sdk`, `httpx`, `uvicorn`, `mcp`), optional test dependencies, package discovery, and pytest configuration. |
| `.env.example` | Example local endpoint variables for the three specialists and LMS MCP server. The application does not load this file automatically. Current Tutor discovery reads agent URLs from `config/registry.json`; the LMS client reads `LMS_MCP_URL` from the process environment. |
| `.gitignore` | Excludes the virtual environment, runtime logs, Python caches, pytest/tool caches, `.env`, build outputs, and generated egg-info. |
| `README.md` | This backend architecture, setup, API, file, and limitation guide. |
| `Study_Tutor_Backend_Guide.pdf` | Accompanying project guide document; it is not read by the running services. |

### `agents/`: specialist A2A servers

`agents/__init__.py` and each specialist's `__init__.py` mark Python packages.
Each specialist has the same separation of responsibilities:

- `agent.py` contains domain behavior and calls the LMS client where needed.
- `agent_executor.py` adapts A2A task execution to the domain agent and emits
  task status and artifact events.
- `agent_card.json` advertises the agent name, interface URL, streaming
  capability, input/output modes, and skill IDs, descriptions, tags, and
  examples.
- `__main__.py` loads the card, creates the A2A request handler and in-memory
  task store, registers Agent Card and JSON-RPC routes, and starts Uvicorn.
- `__init__.py` marks the directory as an importable Python package.

#### Quiz

| File | Current behavior |
| --- | --- |
| `agents/quiz/agent.py` | Implements `generate_quiz` and `grade_quiz`. It searches LMS courses for a concept matching the prompt, generates questions from the LMS `quiz_bank`, validates model-generated question choices/answer indexes, and grades submitted answers. If no concept matches, it may attempt the configured local OpenAI-compatible endpoint and then use the first available LMS concept as a fallback. |
| `agents/quiz/agent_executor.py` | Selects `grade_quiz` when the request metadata says so or the text contains “grade”; otherwise selects `generate_quiz`. Emits submitted/working/completed task events and a JSON quiz or grading artifact. |
| `agents/quiz/agent_card.json` | Advertises `generate_quiz` and `grade_quiz` and their sample prompts to discovery and routing. |
| `agents/quiz/__main__.py` | Creates the Quiz A2A application and runs it on `127.0.0.1:8001`. |
| `agents/quiz/__init__.py` | Package marker. |

#### Explainer

| File | Current behavior |
| --- | --- |
| `agents/explainer/agent.py` | Implements `explain_concept`. Finds matching LMS concept data, retrieves the student's progress level, and assembles an explanation from the concept summary and key points. If no concept matches, it may attempt the configured local model and then fall back to the first LMS concept. |
| `agents/explainer/agent_executor.py` | Invokes the explainer, emits a working status, adds an explanation artifact, and completes the A2A task. |
| `agents/explainer/agent_card.json` | Advertises the `explain_concept` skill, supported modes, tags, and examples. |
| `agents/explainer/__main__.py` | Creates the Explainer A2A application and runs it on `127.0.0.1:8002`. |
| `agents/explainer/__init__.py` | Package marker. |

#### Study Planner

| File | Current behavior |
| --- | --- |
| `agents/study_planner/agent.py` | Implements `build_schedule`. It fetches courses and deadlines through the LMS client, extracts day/hour hints from the prompt, attempts to have the configured local model produce a schedule, and otherwise creates a deterministic schedule from deadlines or generic study tasks. |
| `agents/study_planner/agent_executor.py` | Invokes the planner, emits a working status, adds a JSON schedule artifact, and completes the A2A task. |
| `agents/study_planner/agent_card.json` | Advertises the `build_schedule` skill, supported modes, tags, and examples. |
| `agents/study_planner/__main__.py` | Creates the Study Planner A2A application and runs it on `127.0.0.1:8003`. |
| `agents/study_planner/__init__.py` | Package marker. |

### `config/`: service registry

| File | Purpose |
| --- | --- |
| `config/registry.json` | Supplies `lms_mcp_url` and specialist `id`/`url` entries. The Tutor reads the agent entries and fetches each card live; the skill list is not duplicated in Tutor configuration. |

### `lms_mcp/`: LMS MCP server

| File | Purpose |
| --- | --- |
| `lms_mcp/server.py` | Defines the sample in-memory `COURSES`, `STUDENT_PROGRESS`, and `DEADLINES` data. Registers `list_courses`, `get_course_outline`, `get_concept`, `get_student_progress`, and `list_deadlines` as `FastMCP` tools. `main()` configures logging and starts streamable HTTP on port 8100 at `/mcp`. |
| `lms_mcp/__init__.py` | Package marker. |

This is the only service that owns course, progress, and deadline data. The
data is currently sample data in Python dictionaries; it is not backed by a
production LMS or database.

### `shared/`: shared infrastructure

| File | Purpose |
| --- | --- |
| `shared/lms_client.py` | Implements `LmsClient`, an async MCP client using `streamable_http_client` and `ClientSession`. It resolves the endpoint from `LMS_MCP_URL`, then `config/registry.json`, then the local default, and exposes async methods corresponding to the LMS tools. |
| `shared/logging_config.py` | Configures console and append-only file logging at `logs/study-tutor.log`. It marks and replaces its own handlers so repeated setup does not add duplicate handlers. |
| `shared/__init__.py` | Package marker. |

### `tutor/`: discovery, routing, and student interfaces

| File | Purpose |
| --- | --- |
| `tutor/discovery.py` | Loads registry entries and fetches live `/.well-known/agent-card.json` documents with `httpx`. Returns `DiscoveredAgent` objects exposing each agent's ID, URL, card name, and skills. |
| `tutor/skill_router.py` | Tokenizes a request and each skill's ID/name/description/tags/examples, scores token overlap, and returns the highest-scoring agent and skill ID. It raises `ValueError` if no discovered skills exist. |
| `tutor/host.py` | Implements `stream_task` and `ask_tutor`. `stream_task` builds a JSON-RPC `message/stream` payload, posts it to the agent root URL, parses SSE `data:` lines, and yields decoded JSON events. `ask_tutor` discovers, routes, and delegates. This client-side protocol handling is currently implemented with `httpx`; see [Current limitations](#current-limitations). |
| `tutor/server.py` | Defines the Starlette HTTP gateway. `GET /agents` returns discovered cards' identifying details and skills. `POST /chat` accepts a student message, routes it, consumes the specialist stream, and formats the artifact for the frontend. The reply includes `answer`, `quiz`, `studyPlan`, `agent`, `skillId`, and `stages`. |
| `tutor/__main__.py` | Interactive CLI. Discovers agents once at startup, prompts the student, routes each prompt, and prints task status and artifact events. |
| `tutor/__init__.py` | Package marker. |

### `tests/`: automated checks

| File | What it exercises |
| --- | --- |
| `tests/test_discovery.py` | Registry entries and fetching live-card-shaped responses through an HTTP mock transport. |
| `tests/test_routing.py` | Routing sample prompts to quiz generation, quiz grading, explanations, and study planning skills. |
| `tests/test_streaming.py` | An Explainer A2A request through an in-process ASGI app, including working status, artifact, and expected log entries. |
| `tests/test_quiz_answers.py` | Deriving the correct answer index from LMS quiz data, preserving it in the Tutor reply, and validating model-generated multiple-choice questions. |
| `tests/test_study_planner.py` | Intended behavior for matching or excluding deadlines and formatting a no-deadline response. Confirm these expectations against the current planner implementation when running the suite. |
| `tests/test_logging_config.py` | Appending log entries across repeated logging configuration. |
| `tests/__init__.py` | Package marker. |

Tests use fake LMS clients and/or HTTP transports in several cases, so those
tests do not require a live LMS service. **This README does not claim the full
test suite currently passes.** Run it in the configured backend environment
and address any reported failures.

## Configuration

### Registry

`config/registry.json` currently contains:

- `lms_mcp_url`: MCP streamable-HTTP URL.
- `agents`: IDs and base URLs for the Quiz, Explainer, and Study Planner A2A
  services.

Discovery fetches the Agent Cards from the configured URLs. Changing a
specialist's URL requires updating this registry.

### Environment variables

- `LMS_MCP_URL`: overrides the MCP URL used by `LmsClient`.
- `AI_BASE_URL`: local OpenAI-compatible chat-completions base URL used by
  specialist code when it tries model-assisted output.
- `AI_MODEL`: model name sent to that endpoint.

`AI_BASE_URL` defaults to `http://localhost:1235/v1` and `AI_MODEL` defaults to
`google/gemma-4-e2b`. The `.env.example` file is a template only; the
application does not load `.env` files itself. In PowerShell, set variables
for the current terminal with `$env:NAME = "value"` before starting a service.

## Setup and run

Run these commands from the `backend/` directory. Python 3.10 or later is
required.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Start each service in its own PowerShell terminal. Start the LMS MCP server
first; specialists depend on it for LMS tool calls.

```powershell
# Terminal 1: LMS MCP server
.\.venv\Scripts\python.exe -m lms_mcp.server

# Terminal 2: Quiz A2A server
.\.venv\Scripts\python.exe -m agents.quiz

# Terminal 3: Explainer A2A server
.\.venv\Scripts\python.exe -m agents.explainer

# Terminal 4: Study Planner A2A server
.\.venv\Scripts\python.exe -m agents.study_planner

# Terminal 5: Tutor HTTP gateway
.\.venv\Scripts\python.exe -m tutor.server

# Optional terminal: interactive Tutor CLI
.\.venv\Scripts\python.exe -m tutor
```

Example CLI prompts:

- `Quiz me on photosynthesis`
- `Grade my answers for the cell-division quiz`
- `Explain mitosis like I am new to biology`
- `Build a study schedule around my deadlines`

The local model endpoint is optional to start, but the current specialist
implementations may try to reach it for prompts that do not match an LMS
concept. If unavailable, their fallback behavior is described in the
specialist file guide above.

## Tutor HTTP API

The HTTP gateway is intended for a frontend or another local client.

### `GET /agents`

Discovers agents from the registry and returns an array containing each
agent's `id`, `name`, `url`, and live Agent Card `skills`.

### `POST /chat`

Example request:

```json
{
  "message": "Explain mitosis like I am new to biology",
  "course": "bio101",
  "intent": "explain"
}
```

`message` is required. `course` defaults to `bio101`; `intent` defaults to
`explain`. The gateway uses the intent and course text as a routing hint and
passes the student message to the selected specialist. A successful response
includes:

- `answer`: formatted text or summary.
- `quiz`: quiz data when the selected skill generates a quiz.
- `studyPlan`: plan entries when the selected skill builds a schedule.
- `agent` and `skillId`: selected specialist and skill.
- `stages`: status messages observed while consuming the task stream.

An empty message returns HTTP 400. The exact artifact formatting depends on the
specialist skill and the artifact it returns.

## Tests and logging

Install the optional development dependencies with the editable install above,
then run tests from `backend/`:

```powershell
.\.venv\Scripts\pytest.exe -v
```

The project configures pytest's test directory and automatic asyncio mode in
`pyproject.toml`. Application services append logs to `logs/study-tutor.log`;
that file is created when a service configures logging and is excluded from
version control.

## Current limitations

- **Sample data:** `lms_mcp/server.py` uses in-memory Python dictionaries.
  Connect its tools to an actual LMS or database before using real student
  records.
- **Volatile tasks:** specialist servers use `InMemoryTaskStore`. Task state is
  lost when a server restarts.
- **Tutor client implementation:** `tutor/host.py` manually constructs the
  JSON-RPC request and parses SSE data lines with `httpx`. The repository's
  root `AGENTS.md` requires using A2A SDK primitives rather than hand-rolling
  protocol framing; migrate this client to the SDK client APIs and verify
  compatibility with the installed `a2a-sdk`.
- **Model calls:** specialist code may attempt a local OpenAI-compatible model
  endpoint. This endpoint is not bundled, and those requests can delay a
  response before fallback behavior is used.
- **Fallback behavior:** when a requested concept is not found, Quiz and
  Explainer can fall back to the first LMS concept. This is demo behavior and
  may not match the student's requested topic.
- **Planner test alignment:** `tests/test_study_planner.py` expresses
  topic-specific deadline expectations. Verify that the current
  `StudyPlannerAgent` implementation satisfies them; do not treat their
  presence as proof of a passing suite.
- **Local-only networking:** services bind to `127.0.0.1`; this is not a
  deployment configuration.
- **Security:** authentication and authorization are not implemented. The
  Tutor gateway currently allows all CORS origins, methods, and headers.
- **Registry security:** the Tutor fetches cards from configured URLs without
  an authentication layer. Only use trusted registry entries.
- **Student identity:** specialist agent methods currently default to the
  sample student ID `student_1`; real identity and access control are not
  wired through the HTTP request.
