"""Explainer specialist agent. Explains a concept at the student's level."""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx

from shared.lms_client import LmsClient

logger = logging.getLogger(__name__)


class ExplainerAgent:
    """Domain logic for explain_concept skill."""

    def __init__(self, lms_client: LmsClient | None = None) -> None:
        self.lms = lms_client or LmsClient()

    async def _find_concept(self, query: str) -> tuple[str, dict[str, Any]]:
        q = query.lower()
        courses = await self.lms.list_courses()
        for course in courses:
            cid = course["id"]
            for concept_id in course.get("concepts", []):
                if concept_id.replace("-", " ") in q or concept_id in q:
                    logger.info(
                        "Explainer matched LMS concept=%s course=%s",
                        concept_id,
                        cid,
                    )
                    return cid, await self.lms.get_concept(cid, concept_id)
        # If no LMS concept matched, use local LLM at localhost:1235/v1 if available
        ai_url = os.getenv("AI_BASE_URL", "http://localhost:1235/v1").rstrip("/")
        ai_model = os.getenv("AI_MODEL", "google/gemma-4-e2b")
        logger.info("Explainer found no LMS match; trying local model=%s", ai_model)
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"{ai_url}/chat/completions",
                    json={
                        "model": ai_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are a clear, concise study tutor. Explain the requested topic at an introductory college level using markdown headings and bullet points.",
                            },
                            {"role": "user", "content": query},
                        ],
                        "temperature": 0.3,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    if content:
                        return "llm", {"id": "custom", "title": query, "llm_text": content}
                    logger.warning("Explainer local model returned no usable content")
                else:
                    logger.warning("Explainer local model returned HTTP %d", resp.status_code)
        except (
            httpx.HTTPError,
            ValueError,
            AttributeError,
            TypeError,
            IndexError,
        ) as exc:
            logger.warning(
                "Explainer local model request failed (%s); using LMS fallback",
                type(exc).__name__,
            )

        if courses and courses[0].get("concepts"):
            cid = courses[0]["id"]
            concept_id = courses[0]["concepts"][0]
            return cid, await self.lms.get_concept(cid, concept_id)
        return "bio101", {"id": "general", "title": "General", "summary": "", "key_points": []}

    async def explain_concept(self, prompt: str, student_id: str = "student_1") -> str:
        """Explain a concept tailored to the student's LMS progress level."""
        logger.info("Explainer started concept lookup")
        course_id, concept = await self._find_concept(prompt)
        if "llm_text" in concept:
            logger.info("Explainer completed using local model")
            return concept["llm_text"]
        progress = await self.lms.get_student_progress(student_id, course_id)
        level = progress.get("level", "beginner")

        title = concept.get("title", "Concept")
        summary = concept.get("summary", "No summary available.")
        points = concept.get("key_points", [])

        lines = [
            f"### {title} (Level: {level})",
            "",
            summary,
            "",
            "**Key Points:**",
        ]
        for pt in points:
            lines.append(f"- {pt}")

        if level == "beginner":
            lines.append("")
            lines.append("*Tip: Start by reviewing each key point one at a time, then try a quick quiz!*")

        logger.info("Explainer completed using LMS course=%s level=%s", course_id, level)
        return "\n".join(lines)
