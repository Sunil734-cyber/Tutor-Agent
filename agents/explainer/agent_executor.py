"""A2A AgentExecutor for the Explainer server. This is the EXECUTOR box.

execute(context, event_queue) streams the explanation as it is produced.
cancel(context, event_queue) stops an in-flight explanation.
"""

from agents.explainer.agent import ExplainerAgent


class ExplainerAgentExecutor:
    """Bridges the A2A request handler to ExplainerAgent. Implementation comes later."""

    def __init__(self) -> None:
        self.agent = ExplainerAgent()

    async def execute(self, context, event_queue) -> None:
        raise NotImplementedError

    async def cancel(self, context, event_queue) -> None:
        raise NotImplementedError
