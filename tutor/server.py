"""Tutor HTTP gateway (port 8000) for the frontend.

Exposes:
  GET  /agents -> live discovered Agent Cards
  POST /chat   -> routes student request to a specialist over A2A and returns structured reply
"""

from __future__ import annotations

import json
import logging
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from tutor.discovery import discover_agents
from tutor.host import stream_task
from tutor.skill_router import route_request
from shared.logging_config import configure_logging

HOST = "127.0.0.1"
PORT = 8000
logger = logging.getLogger(__name__)


async def get_agents(_request: Request) -> JSONResponse:
    agents = await discover_agents()
    return JSONResponse(
        [
            {"id": a.id, "name": a.name, "url": a.url, "skills": a.skills}
            for a in agents
        ]
    )


def _format_reply(
    intent: str,
    skill_id: str,
    artifact_text: str,
) -> dict[str, Any]:
    """Map specialist artifact text into the frontend studyReplySchema shape."""
    answer = artifact_text
    quiz: list[dict[str, Any]] = []
    study_plan: list[dict[str, Any]] = []

    try:
        parsed = json.loads(artifact_text)
    except json.JSONDecodeError:
        parsed = None

    if isinstance(parsed, dict):
        if parsed.get("skill") == "generate_quiz" or skill_id == "generate_quiz":
            answer = f"Here is your {parsed.get('title', 'quiz')}."
            for q in parsed.get("questions", []):
                options = q.get("options", [])
                correct_index = q.get("correct_index")
                if (
                    not isinstance(options, list)
                    or type(correct_index) is not int
                    or not 0 <= correct_index < min(len(options), 4)
                ):
                    raise ValueError("Quiz question is missing a valid correct answer index")
                choices = options[:4]
                while len(choices) < 4:
                    choices.append("")
                quiz.append(
                    {
                        "question": q.get("question", ""),
                        "choices": choices,
                        "correctIndex": correct_index,
                        "explanation": "Check your course material in LMS for details.",
                    }
                )
        elif parsed.get("skill") == "build_schedule" or skill_id == "build_schedule":
            schedule = parsed.get("schedule", [])
            answer = parsed.get("summary", "Here is your prioritized study plan.")
            for item in schedule:
                if "tasks" in item:
                    title = item.get("title") or f"Day {item.get('day', '')}"
                    study_plan.append({"title": title, "steps": item["tasks"]})
                else:
                    study_plan.append(
                        {
                            "title": f"Session {item.get('session', '')}: {item.get('task', '')}",
                            "steps": [
                                f"{item.get('course_id', '')} — due {item.get('due_date', '')} "
                                f"[{item.get('allocated_hours', 2)}h, {item.get('priority', 'medium')}]"
                            ],
                        }
                    )
        elif parsed.get("skill") == "grade_quiz" or skill_id == "grade_quiz":
            answer = (
                f"Quiz graded: {parsed.get('correct_count', 0)}/{parsed.get('total', 0)} "
                f"correct (score: {parsed.get('score', 0.0)})."
            )

    return {"answer": answer, "quiz": quiz, "studyPlan": study_plan}


async def post_chat(request: Request) -> JSONResponse:
    body = await request.json()
    course = str(body.get("course", "bio101"))
    intent = str(body.get("intent", "explain"))
    message = str(body.get("message", "")).strip()

    if not message:
        return JSONResponse({"error": "Message is required"}, status_code=400)

    logger.info("Chat request received: course=%s intent=%s", course, intent)

    # Prefix intent hint so skill_router matches reliably
    routed_prompt = f"{intent} ({course}): {message}"
    agents = await discover_agents()
    match = route_request(routed_prompt, agents)
    logger.info(
        "Routing chat to agent=%s skill=%s",
        match.agent.name,
        match.skill_id,
    )

    stages: list[dict[str, str]] = []
    artifact_text = ""

    async for event in stream_task(match.agent, message, skill_id=match.skill_id):
        result = event.get("result", {})
        kind = result.get("kind", "")
        if kind == "status-update":
            state = result.get("status", {}).get("state", "")
            parts = result.get("status", {}).get("message", {}).get("parts", [])
            text = parts[0].get("text", "") if parts else ""
            stages.append({"state": state, "message": text})
        elif kind == "artifact-update":
            parts = result.get("artifact", {}).get("parts", [])
            if parts:
                artifact_text = parts[0].get("text", "")

    reply = _format_reply(intent, match.skill_id, artifact_text)
    logger.info(
        "Chat request completed: agent=%s skill=%s",
        match.agent.name,
        match.skill_id,
    )
    return JSONResponse(
        {
            **reply,
            "agent": match.agent.name,
            "skillId": match.skill_id,
            "stages": stages,
        }
    )


def create_app() -> Starlette:
    app = Starlette(
        routes=[
            Route("/agents", get_agents, methods=["GET"]),
            Route("/chat", post_chat, methods=["POST"]),
        ]
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app


def main() -> None:
    log_file = configure_logging()
    logger.info("Starting Tutor HTTP server on %s:%s; log_file=%s", HOST, PORT, log_file)
    uvicorn.run(create_app(), host=HOST, port=PORT, log_config=None)


if __name__ == "__main__":
    main()
