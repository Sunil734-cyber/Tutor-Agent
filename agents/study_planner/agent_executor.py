"""A2A AgentExecutor for the Study Planner server. This is the EXECUTOR box.

execute(context, event_queue) streams schedule-building progress.
cancel(context, event_queue) stops an in-flight plan.
"""

from agents.study_planner.agent import StudyPlannerAgent


class StudyPlannerAgentExecutor:
    """Bridges the A2A request handler to StudyPlannerAgent. Implementation comes later."""

    def __init__(self) -> None:
        self.agent = StudyPlannerAgent()

    async def execute(self, context, event_queue) -> None:
        raise NotImplementedError

    async def cancel(self, context, event_queue) -> None:
        raise NotImplementedError
