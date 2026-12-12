"""A2A AgentExecutor for the Quiz server. This is the EXECUTOR box.

execute(context, event_queue) reads the incoming task and pushes
TaskStatusUpdateEvent / TaskArtifactUpdateEvent onto the event queue
so message/stream can reach the Tutor.

cancel(context, event_queue) stops an in-flight generate or grade task.

The protocol handler, task store, and HTTP server stay in __main__.py.
"""

from agents.quiz.agent import QuizAgent


class QuizAgentExecutor:
    """Bridges the A2A request handler to QuizAgent. Implementation comes later."""

    def __init__(self) -> None:
        self.agent = QuizAgent()

    async def execute(self, context, event_queue) -> None:
        raise NotImplementedError

    async def cancel(self, context, event_queue) -> None:
        raise NotImplementedError
