"""Study Planner specialist agent. Builds a smart day-by-day schedule combining LMS deadlines and user input."""

from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

from shared.lms_client import LmsClient


def _extract_days_and_hours(prompt: str) -> tuple[int, int]:
    """Extract days_available and hours_per_day hints from the user prompt."""
    days_match = re.search(r"(\d+)\s*days?", prompt, re.IGNORECASE)
    hours_match = re.search(r"(\d+)\s*(?:hours?|hrs?)(?:\s*per\s*day)?", prompt, re.IGNORECASE)
    days = int(days_match.group(1)) if days_match else 3
    hours = int(hours_match.group(1)) if hours_match else 2
    return max(1, min(days, 14)), max(1, min(hours, 12))


class StudyPlannerAgent:
    """Domain logic for build_schedule skill."""

    def __init__(self, lms_client: LmsClient | None = None) -> None:
        self.lms = lms_client or LmsClient()

    async def build_schedule(self, prompt: str, student_id: str = "student_1") -> dict[str, Any]:
        """Build a prioritized day-by-day study schedule from LMS deadlines + user prompt."""
        all_deadlines: list[dict[str, Any]] = []
        try:
            courses = await self.lms.list_courses()
            for course in courses:
                cid = course["id"]
                deadlines = await self.lms.list_deadlines(student_id, cid)
                for dl in deadlines:
                    all_deadlines.append({**dl, "course_id": cid})
            all_deadlines.sort(key=lambda d: d.get("due_date", "9999-12-31"))
        except Exception:
            all_deadlines = []

        days_available, hours_per_day = _extract_days_and_hours(prompt)

        # Try local LLM to combine user goal/constraints + LMS deadlines into a day-by-day plan
        ai_url = os.getenv("AI_BASE_URL", "http://localhost:1235/v1").rstrip("/")
        ai_model = os.getenv("AI_MODEL", "google/gemma-4-e2b")
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{ai_url}/chat/completions",
                    json={
                        "model": ai_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are an expert Study Planner. Combine the student's request with any LMS deadlines "
                                    "to create a realistic, prioritized day-by-day study schedule.\n"
                                    "Return ONLY valid JSON matching:\n"
                                    '{"summary": "short overview", "schedule": [{"day": 1, "title": "Day 1: ...", "tasks": ["task 1 (1 hr)", "task 2 (1 hr)"]}]}'
                                ),
                            },
                            {
                                "role": "user",
                                "content": (
                                    f"Student request: {prompt}\n"
                                    f"Days available: {days_available}\n"
                                    f"Hours per day: {hours_per_day}\n"
                                    f"LMS Deadlines: {json.dumps(all_deadlines)}"
                                ),
                            },
                        ],
                        "temperature": 0.3,
                    },
                )
                if resp.status_code == 200:
                    content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                    if content.startswith("```"):
                        content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                    if content:
                        parsed = json.loads(content)
                        if isinstance(parsed, dict) and parsed.get("schedule"):
                            return {
                                "skill": "build_schedule",
                                "student_id": student_id,
                                "summary": parsed.get("summary", "Here is your personalized study schedule."),
                                "schedule": parsed["schedule"],
                                "lms_deadlines": all_deadlines,
                            }
        except Exception:
            pass

        # Deterministic fallback combining LMS deadlines + user prompt
        schedule: list[dict[str, Any]] = []
        if all_deadlines:
            for idx, dl in enumerate(all_deadlines[:days_available], start=1):
                schedule.append(
                    {
                        "day": idx,
                        "title": f"Day {idx}: {dl['title']} ({dl.get('priority', 'medium')} priority)",
                        "tasks": [
                            f"Review {dl['title']} ({dl['course_id']}) — due {dl['due_date']} ({dl.get('estimated_hours', hours_per_day)}h)",
                            f"Practice key concepts & self-check",
                        ],
                    }
                )
        else:
            for d in range(1, days_available + 1):
                tasks = (
                    [f"Core concepts & notes ({hours_per_day}h)", "Active recall & summary"]
                    if d < days_available
                    else [f"Practice quiz & weak-area revision ({hours_per_day}h)"]
                )
                schedule.append({"day": d, "title": f"Day {d}", "tasks": tasks})

        return {
            "skill": "build_schedule",
            "student_id": student_id,
            "summary": f"Study plan for {days_available} day(s) ({hours_per_day} hr/day).",
            "schedule": schedule,
            "lms_deadlines": all_deadlines,
        }
