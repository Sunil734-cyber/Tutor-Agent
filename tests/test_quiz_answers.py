"""Quiz answer indexes must survive generation and tutor response formatting."""

from __future__ import annotations

import json

import pytest

from agents.quiz.agent import QuizAgent, _is_valid_ai_quiz_question
from tutor.server import _format_reply


class _FakeLmsClient:
    async def list_courses(self) -> list[dict]:
        return [{"id": "bio101", "title": "Biology", "concepts": ["photosynthesis"]}]

    async def get_concept(self, course_id: str, concept_id: str) -> dict:
        return {
            "id": concept_id,
            "title": "Photosynthesis",
            "quiz_bank": [
                {
                    "question": "What is chlorophyll's primary function?",
                    "options": [
                        "Store water",
                        "Facilitate photosynthesis",
                        "Regulate temperature",
                        "Absorb carbon dioxide",
                    ],
                    "answer": "Facilitate photosynthesis",
                }
            ],
        }


@pytest.mark.asyncio
async def test_quiz_generation_derives_index_from_lms_answer() -> None:
    agent = QuizAgent(lms_client=_FakeLmsClient())  # type: ignore[arg-type]

    quiz = await agent.generate_quiz("Quiz me on photosynthesis")

    assert quiz["questions"][0]["correct_index"] == 1


def test_tutor_preserves_correct_answer_index() -> None:
    artifact = json.dumps(
        {
            "skill": "generate_quiz",
            "title": "Quiz: Photosynthesis",
            "questions": [
                {
                    "question": "What is chlorophyll's primary function?",
                    "options": [
                        "Store water",
                        "Facilitate photosynthesis",
                        "Regulate temperature",
                        "Absorb carbon dioxide",
                    ],
                    "correct_index": 1,
                }
            ],
        }
    )

    reply = _format_reply("quiz", "generate_quiz", artifact)

    assert reply["quiz"][0]["correctIndex"] == 1


def test_tutor_rejects_quizzes_without_a_valid_correct_index() -> None:
    artifact = json.dumps(
        {
            "skill": "generate_quiz",
            "questions": [
                {"question": "Pick one", "options": ["A", "B"], "correct_index": 2}
            ],
        }
    )

    with pytest.raises(ValueError, match="valid correct answer index"):
        _format_reply("quiz", "generate_quiz", artifact)


def test_ai_quiz_requires_real_choices_and_matching_answer_index() -> None:
    question = {
        "question": "Which process forms a zygote?",
        "options": ["Mitosis", "Meiosis", "Fertilization", "Gametogenesis"],
        "correct_index": 2,
        "correct_answer": "Fertilization",
    }

    assert _is_valid_ai_quiz_question(question)
    assert not _is_valid_ai_quiz_question(
        {**question, "options": ["A", "B", "C", "D"]}
    )
    assert not _is_valid_ai_quiz_question({**question, "correct_index": 1})
