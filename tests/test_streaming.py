"""Streaming tests. Assert a specialist task yields status events before completion."""

from __future__ import annotations

import logging

import httpx
import pytest

from agents.explainer.agent import ExplainerAgent
from agents.explainer.agent_executor import ExplainerAgentExecutor
from agents.explainer.__main__ import create_app as create_explainer_app
from tutor.discovery import DiscoveredAgent
from tutor.host import stream_task


class _FakeLmsClient:
    async def list_courses(self) -> list:
        return [{"id": "bio101", "title": "Intro Biology", "concepts": ["mitosis"]}]

    async def get_concept(self, course_id: str, concept_id: str) -> dict:
        return {
            "id": "mitosis",
            "title": "Mitosis",
            "summary": "Cell division producing two identical daughter cells.",
            "key_points": ["Prophase, Metaphase, Anaphase, Telophase."],
        }

    async def get_student_progress(self, student_id: str, course_id: str) -> dict:
        return {"student_id": student_id, "course_id": course_id, "level": "beginner"}


@pytest.mark.asyncio
async def test_explainer_streams_status_and_artifact_before_completion(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    executor = ExplainerAgentExecutor(agent=ExplainerAgent(lms_client=_FakeLmsClient()))  # type: ignore[arg-type]
    app = create_explainer_app(executor=executor)

    agent = DiscoveredAgent(id="explainer", url="http://127.0.0.1:8002", card={})
    transport = httpx.ASGITransport(app=app)
    events: list[dict] = []

    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8002") as client:
        async for ev in stream_task(agent, "Explain mitosis", skill_id="explain_concept", client=client):
            events.append(ev)

    assert len(events) >= 2
    results = [e.get("result", {}) for e in events]
    has_working = any(
        r.get("kind") == "status-update" and r.get("status", {}).get("state") == "working"
        for r in results
    )
    has_artifact = any(r.get("kind") == "artifact-update" for r in results)
    assert has_working, f"Expected a WORKING statusUpdate in {results}"
    assert has_artifact, f"Expected an artifactUpdate in {results}"
    assert "Explainer task started" in caplog.text
    assert "Explainer task completed" in caplog.text
    assert "A2A event received" in caplog.text
    assert "Explainer matched LMS concept=mitosis" in caplog.text
