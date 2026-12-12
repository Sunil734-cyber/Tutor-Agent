"""Study Planner domain agent. This is the AGENT box in the A2A server diagram.

The executor calls this. This module does not speak HTTP or JSON-RPC.
Deadlines and progress come from shared.lms_client.

Skill this agent owns:
  build_schedule — build a schedule from LMS deadlines
"""


class StudyPlannerAgent:
    """Builds study schedules. Implementation comes later."""

    async def build_schedule(self, request: str) -> str:
        raise NotImplementedError
