# Study Tutor (A2A + MCP)

The student talks only to the **Tutor**. The Tutor is an A2A **client** that dynamically discovers three specialist A2A **servers** (`Quiz`, `Explainer`, `Study Planner`), routes student requests by skill ID on their Agent Cards, and consumes their SSE task streams.

Specialists never call each other. Course outlines, concept details, student progress, and deadlines come exclusively from the **LMS MCP Server** via `shared/lms_client.py`.

---

## Architecture & System Design

```
Student (CLI / Web UI)
  │
  ▼
Tutor (backend/tutor/)              A2A Client: discovery, skill routing, SSE consumer
  │  1. GET /.well-known/agent-card.json (via config/registry.json)
  │  2. POST /  (JSON-RPC: message/stream)
  ▼
┌─ Specialist A2A Servers (a2a-sdk + Starlette + Uvicorn) ──────────┐
│  Quiz (:8001) | Explainer (:8002) | Study Planner (:8003)         │
│                                                                   │
│  HTTP -> JSON-RPC Dispatcher -> DefaultRequestHandler             │
│     -> InMemoryTaskStore & EventQueue <- AgentExecutor -> Agent   │
│                                              │                    │
│                                       shared/lms_client.py (MCP)  │
└──────────────────────────────────────────────┼────────────────────┘
                                               ▼
                                 LMS MCP Server (:8100/mcp)
                                 (Courses, Progress, Deadlines)
```

### Components Implemented

| Component | Path | Port | Role |
| --- | --- | --- | --- |
| **LMS MCP Server** | `lms_mcp/server.py` | `8100` | `FastMCP` streamable-HTTP server exposing `list_courses`, `get_course_outline`, `get_concept`, `get_student_progress`, `list_deadlines`. |
| **LMS MCP Client** | `shared/lms_client.py` | — | `LmsClient` using `streamable_http_client` + `ClientSession` to call `lms_mcp` tools. |
| **Quiz Agent** | `agents/quiz/` | `8001` | Implements `generate_quiz` and `grade_quiz` skills (`agent.py`, `agent_executor.py`, `__main__.py`). |
| **Explainer Agent** | `agents/explainer/` | `8002` | Implements `explain_concept` tailored to the student's LMS level (`agent.py`, `agent_executor.py`, `__main__.py`). |
| **Study Planner Agent** | `agents/study_planner/` | `8003` | Implements `build_schedule` prioritized by LMS deadlines (`agent.py`, `agent_executor.py`, `__main__.py`). |
| **Tutor Client** | `tutor/` | — | `discovery.py` (live card fetch), `skill_router.py` (token/tag matching), `host.py` (JSON-RPC `message/stream` SSE consumer), `__main__.py` (CLI). |
| **Tests** | `tests/` | — | `test_discovery.py`, `test_routing.py`, `test_streaming.py` (7/7 passing). |

---

## Request Flow

1. **Discovery**: `tutor/discovery.py` reads `config/registry.json` and fetches `GET /.well-known/agent-card.json` from `:8001`, `:8002`, and `:8003`.
2. **Skill Routing**: `tutor/skill_router.py` matches the student's message against the discovered Agent Card skills (`generate_quiz`, `grade_quiz`, `explain_concept`, `build_schedule`).
3. **Streaming Execution**: `tutor/host.py` sends a JSON-RPC `message/stream` request to the selected specialist.
4. **MCP Grounding & Events**: The specialist's `AgentExecutor` enqueues the initial `Task` (`submitted`), emits a `working` status update, queries `lms_mcp` via `LmsClient`, emits an `artifact-update` with the result, and finishes with a `completed` status update.

---

## Steps to Execute

Run all commands from the `backend/` directory using the virtual environment (`backend\.venv`).

### 1. Run the Test Suite
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### 2. Run the Full System Locally
Open separate PowerShell terminals (all in `backend/`) and start the servers in order:

```powershell
# Terminal 1: LMS MCP Server (port 8100)
.\.venv\Scripts\python.exe -m lms_mcp.server

# Terminal 2: Quiz Agent (port 8001)
.\.venv\Scripts\python.exe -m agents.quiz

# Terminal 3: Explainer Agent (port 8002)
.\.venv\Scripts\python.exe -m agents.explainer

# Terminal 4: Study Planner Agent (port 8003)
.\.venv\Scripts\python.exe -m agents.study_planner

# Terminal 5: Tutor HTTP gateway for the frontend (port 8000)
.\.venv\Scripts\python.exe -m tutor.server

# Terminal 6 (optional): Tutor CLI
.\.venv\Scripts\python.exe -m tutor
```

All backend services append runtime logs to `logs\study-tutor.log` under `backend\`.
The log file is created automatically and is excluded from version control.

### Example Prompts in Tutor CLI
- `Quiz me on photosynthesis` → routes to `Quiz Agent` (`generate_quiz`)
- `Explain mitosis like I am new to biology` → routes to `Explainer Agent` (`explain_concept`)
- `Build a study schedule around my deadlines` → routes to `Study Planner Agent` (`build_schedule`)
