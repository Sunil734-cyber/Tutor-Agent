"""Skill routing. Choose one discovered skill for a student message.

Match against Agent Card skills (id, name, description, tags, examples).
Return the card plus the skill id. Do not call the specialist from here.

Skill ids published by this project:
  generate_quiz, grade_quiz, explain_concept, build_schedule
"""


class SkillRouter:
    """Picks a specialist skill from cards already discovered."""

    def route(self, message: str, cards: dict[str, dict]) -> tuple[dict, str]:
        """Return (agent_card, skill_id). Implementation comes later."""
        raise NotImplementedError
