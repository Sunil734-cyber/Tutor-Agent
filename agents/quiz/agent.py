"""Quiz domain agent. This is the AGENT box in the A2A server diagram.

The executor calls this. This module does not speak HTTP or JSON-RPC.
Course facts come from shared.lms_client, not from the student message alone.

Skills this agent owns:
  generate_quiz — build questions for a concept
  grade_quiz    — score submitted answers
"""


class QuizAgent:
    """Generates and grades quizzes. Implementation comes later."""

    async def generate_quiz(self, request: str) -> str:
        raise NotImplementedError

    async def grade_quiz(self, request: str) -> str:
        raise NotImplementedError
