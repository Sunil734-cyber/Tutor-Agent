"""Quiz specialist agent. Generates quizzes and grades answers using LMS MCP data."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import httpx

from shared.lms_client import LmsClient

logger = logging.getLogger(__name__)


class QuizAgent:
    """Domain logic for generate_quiz and grade_quiz skills."""

    def __init__(self, lms_client: LmsClient | None = None) -> None:
        self.lms = lms_client or LmsClient()

    async def _find_concept(self, query: str) -> tuple[str, dict[str, Any]]:
        """Find the best matching concept from LMS courses."""
        q = query.lower()
        courses = await self.lms.list_courses()
        for course in courses:
            cid = course["id"]
            for concept_id in course.get("concepts", []):
                if concept_id.replace("-", " ") in q or concept_id in q:
                    data = await self.lms.get_concept(cid, concept_id)
                    logger.info("Quiz matched LMS concept=%s course=%s", concept_id, cid)
                    return cid, data
        # If no LMS concept matched, use local LLM at localhost:1235/v1 if available
        ai_url = os.getenv("AI_BASE_URL", "http://localhost:1235/v1").rstrip("/")
        ai_model = os.getenv("AI_MODEL", "google/gemma-4-e2b")
        logger.info("Quiz found no LMS match; trying local model=%s", ai_model)
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"{ai_url}/chat/completions",
                    json={
                        "model": ai_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "Generate a 3-question multiple choice quiz on the requested topic. "
                                    "Return ONLY valid JSON: {\"title\": \"Quiz: <topic>\", \"quiz_bank\": "
                                    "[{\"question\": \"...\", \"options\": [\"A\", \"B\", \"C\", \"D\"], \"answer\": \"A\"}]}"
                                ),
                            },
                            {"role": "user", "content": query},
                        ],
                        "temperature": 0.3,
                    },
                )
                if resp.status_code == 200:
                    content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "")
                    if content:
                        parsed = json.loads(content)
                        if isinstance(parsed, dict) and parsed.get("quiz_bank"):
                            return "llm", {
                                "id": "custom",
                                "title": parsed.get("title", f"Quiz: {query}"),
                                "quiz_bank": parsed["quiz_bank"],
                            }
                    logger.warning("Quiz local model returned no usable quiz content")
                else:
                    logger.warning("Quiz local model returned HTTP %d", resp.status_code)
        except (
            httpx.HTTPError,
            ValueError,
            AttributeError,
            TypeError,
            IndexError,
        ) as exc:
            logger.warning(
                "Quiz local model request failed (%s); using LMS fallback",
                type(exc).__name__,
            )

        # Default fallback to first available concept
        if courses and courses[0].get("concepts"):
            cid = courses[0]["id"]
            concept_id = courses[0]["concepts"][0]
            return cid, await self.lms.get_concept(cid, concept_id)
        return "bio101", {"id": "general", "title": "General", "quiz_bank": []}

    async def generate_quiz(self, prompt: str) -> dict[str, Any]:
        """Generate a quiz from LMS course material."""
        logger.info("Quiz generation started")
        course_id, concept = await self._find_concept(prompt)
        questions = concept.get("quiz_bank", [])
        logger.info(
            "Quiz generation completed: course=%s concept=%s questions=%d",
            course_id,
            concept.get("id", "unknown"),
            len(questions),
        )
        return {
            "skill": "generate_quiz",
            "course_id": course_id,
            "concept_id": concept.get("id", "unknown"),
            "title": f"Quiz: {concept.get('title', 'Course Concept')}",
            "questions": [
                {"index": i + 1, "question": q["question"], "options": q["options"]}
                for i, q in enumerate(questions)
            ],
        }

    async def grade_quiz(self, prompt: str) -> dict[str, Any]:
        """Grade student answers against LMS quiz bank."""
        logger.info("Quiz grading started")
        course_id, concept = await self._find_concept(prompt)
        questions = concept.get("quiz_bank", [])

        # Parse JSON answers if provided, otherwise do simple text matching
        submitted: list[str] = []
        try:
            payload = json.loads(prompt)
            if isinstance(payload, dict) and "answers" in payload:
                submitted = [str(a) for a in payload["answers"]]
            elif isinstance(payload, list):
                submitted = [str(a) for a in payload]
        except json.JSONDecodeError:
            submitted = [s.strip() for s in prompt.split(",") if s.strip()]

        results = []
        correct_count = 0
        for i, q in enumerate(questions):
            expected = q["answer"]
            given = submitted[i] if i < len(submitted) else ""
            is_correct = given.strip().lower() == expected.strip().lower()
            if is_correct:
                correct_count += 1
            results.append(
                {
                    "index": i + 1,
                    "question": q["question"],
                    "given": given,
                    "expected": expected,
                    "correct": is_correct,
                }
            )

        total = len(questions)
        score = round(correct_count / total, 2) if total else 0.0
        logger.info(
            "Quiz grading completed: course=%s concept=%s score=%s",
            course_id,
            concept.get("id", "unknown"),
            score,
        )
        return {
            "skill": "grade_quiz",
            "course_id": course_id,
            "concept_id": concept.get("id", "unknown"),
            "score": score,
            "correct_count": correct_count,
            "total": total,
            "results": results,
        }
