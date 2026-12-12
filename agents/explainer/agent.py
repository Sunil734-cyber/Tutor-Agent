"""Explainer domain agent. This is the AGENT box in the A2A server diagram.

The executor calls this. This module does not speak HTTP or JSON-RPC.
Level and concept content come from shared.lms_client.

Skill this agent owns:
  explain_concept — explain one concept at the student's level
"""


class ExplainerAgent:
    """Explains course concepts. Implementation comes later."""

    async def explain_concept(self, request: str) -> str:
        raise NotImplementedError
