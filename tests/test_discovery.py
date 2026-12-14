"""Discovery tests. Assert the Tutor reads registry URLs and card skill ids."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from tutor.discovery import discover_agents, load_registry

AGENTS_DIR = Path(__file__).resolve().parent.parent / "agents"


def test_load_registry_reads_all_three_specialists() -> None:
    entries = load_registry()
    ids = {e["id"] for e in entries}
    assert ids == {"quiz", "explainer", "study_planner"}


@pytest.mark.asyncio
async def test_discover_agents_fetches_live_cards() -> None:
    cards_by_port = {
        8001: json.loads((AGENTS_DIR / "quiz" / "agent_card.json").read_text(encoding="utf-8")),
        8002: json.loads((AGENTS_DIR / "explainer" / "agent_card.json").read_text(encoding="utf-8")),
        8003: json.loads((AGENTS_DIR / "study_planner" / "agent_card.json").read_text(encoding="utf-8")),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/.well-known/agent-card.json"
        port = request.url.port
        return httpx.Response(200, json=cards_by_port[port])

    transport = httpx.MockTransport(handler)
    agents = await discover_agents(transport=transport)
    assert len(agents) == 3

    skills_by_id = {a.id: [s["id"] for s in a.skills] for a in agents}
    assert skills_by_id["quiz"] == ["generate_quiz", "grade_quiz"]
    assert skills_by_id["explainer"] == ["explain_concept"]
    assert skills_by_id["study_planner"] == ["build_schedule"]
