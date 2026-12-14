"""Study Planner specialist agent. Builds a schedule from LMS deadlines."""

from __future__ import annotations

import logging
from typing import Any

from shared.lms_client import LmsClient

logger = logging.getLogger(__name__)


class StudyPlannerAgent:
    """Domain logic for build_schedule skill."""

    def __init__(self, lms_client: LmsClient | None = None) -> None:
        self.lms = lms_client or LmsClient()

    async def build_schedule(self, prompt: str, student_id: str = "student_1") -> dict[str, Any]:
        """Build a prioritized study schedule from LMS deadlines and progress."""
        logger.info("Study planner schedule generation started")
        courses = await self.lms.list_courses()
        all_deadlines: list[dict[str, Any]] = []
        for course in courses:
            cid = course["id"]
            deadlines = await self.lms.list_deadlines(student_id, cid)
            for dl in deadlines:
                all_deadlines.append({**dl, "course_id": cid})

        all_deadlines.sort(key=lambda d: d.get("due_date", "9999-12-31"))

        schedule = []
        for idx, dl in enumerate(all_deadlines, start=1):
            schedule.append(
                {
                    "session": idx,
                    "course_id": dl["course_id"],
                    "task": dl["title"],
                    "due_date": dl["due_date"],
                    "allocated_hours": dl.get("estimated_hours", 2),
                    "priority": dl.get("priority", "medium"),
                }
            )

        logger.info(
            "Study planner schedule completed: courses=%d deadlines=%d sessions=%d",
            len(courses),
            len(all_deadlines),
            len(schedule),
        )
        return {
            "skill": "build_schedule",
            "student_id": student_id,
            "prompt": prompt,
            "total_sessions": len(schedule),
            "schedule": schedule,
        }
