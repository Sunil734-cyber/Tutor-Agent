"""Study plans should only include LMS deadlines relevant to a specific topic."""

from __future__ import annotations

import json

import pytest

from agents.study_planner.agent import StudyPlannerAgent
from tutor.server import _format_reply


class _FakeLmsClient:
    async def list_courses(self) -> list[dict]:
        return [
            {
                "id": "bio101",
                "title": "Introduction to Biology",
                "concepts": ["photosynthesis", "mitosis"],
            }
        ]

    async def list_deadlines(self, student_id: str, course_id: str) -> list[dict]:
        return [
            {
                "id": "dl_1",
                "title": "Photosynthesis Lab Report",
                "due_date": "2026-12-18",
                "estimated_hours": 3,
                "priority": "high",
            },
            {
                "id": "dl_2",
                "title": "Mitosis Quiz",
                "due_date": "2026-12-21",
                "estimated_hours": 2,
                "priority": "medium",
            },
        ]


@pytest.mark.asyncio
async def test_study_plan_excludes_unrelated_lms_deadlines() -> None:
    agent = StudyPlannerAgent(lms_client=_FakeLmsClient())  # type: ignore[arg-type]

    result = await agent.build_schedule("I have a test on human body in 2 days")

    assert result["schedule"] == []


@pytest.mark.asyncio
async def test_study_plan_keeps_deadlines_matching_requested_topic() -> None:
    agent = StudyPlannerAgent(lms_client=_FakeLmsClient())  # type: ignore[arg-type]

    result = await agent.build_schedule("Help me study photosynthesis")

    assert [item["task"] for item in result["schedule"]] == ["Photosynthesis Lab Report"]


@pytest.mark.asyncio
async def test_generic_study_plan_includes_all_lms_deadlines() -> None:
    agent = StudyPlannerAgent(lms_client=_FakeLmsClient())  # type: ignore[arg-type]

    result = await agent.build_schedule("Build a study schedule around my deadlines")

    assert len(result["schedule"]) == 2


def test_tutor_explains_when_no_lms_deadline_matches() -> None:
    artifact = json.dumps({"skill": "build_schedule", "schedule": []})

    reply = _format_reply("plan", "build_schedule", artifact)

    assert "couldn't find an LMS deadline matching that topic" in reply["answer"]
    assert reply["studyPlan"] == []
