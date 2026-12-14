"""Routing tests. Assert a student message maps to one skill id on a card."""

from __future__ import annotations

import json
from pathlib import Path

from tutor.discovery import DiscoveredAgent
from tutor.skill_router import route_request

AGENTS_DIR = Path(__file__).resolve().parent.parent / "agents"


def _load_agents() -> list[DiscoveredAgent]:
    return [
        DiscoveredAgent(
            id="quiz",
            url="http://127.0.0.1:8001",
            card=json.loads((AGENTS_DIR / "quiz" / "agent_card.json").read_text(encoding="utf-8")),
        ),
        DiscoveredAgent(
            id="explainer",
            url="http://127.0.0.1:8002",
            card=json.loads((AGENTS_DIR / "explainer" / "agent_card.json").read_text(encoding="utf-8")),
        ),
        DiscoveredAgent(
            id="study_planner",
            url="http://127.0.0.1:8003",
            card=json.loads((AGENTS_DIR / "study_planner" / "agent_card.json").read_text(encoding="utf-8")),
        ),
    ]


def test_route_quiz_generation() -> None:
    match = route_request("Quiz me on photosynthesis", _load_agents())
    assert match.agent.id == "quiz"
    assert match.skill_id == "generate_quiz"


def test_route_quiz_grading() -> None:
    match = route_request("Grade my answers for the cell-division quiz", _load_agents())
    assert match.agent.id == "quiz"
    assert match.skill_id == "grade_quiz"


def test_route_explanation() -> None:
    match = route_request("Explain mitosis like I am new to biology", _load_agents())
    assert match.agent.id == "explainer"
    assert match.skill_id == "explain_concept"


def test_route_schedule() -> None:
    match = route_request("Build a study schedule around my deadlines", _load_agents())
    assert match.agent.id == "study_planner"
    assert match.skill_id == "build_schedule"
