"""Explainer A2A AgentExecutor. Bridges A2A protocol to ExplainerAgent and EventQueue."""

from __future__ import annotations

import logging

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import Message, Part, Role, Task, TaskState, TaskStatus

from agents.explainer.agent import ExplainerAgent

logger = logging.getLogger(__name__)


def _text_message(text: str) -> Message:
    return Message(role=Role.ROLE_AGENT, parts=[Part(text=text)])


class ExplainerAgentExecutor(AgentExecutor):
    """Executes explain_concept tasks with streaming status & artifacts."""

    def __init__(self, agent: ExplainerAgent | None = None) -> None:
        self.agent = agent or ExplainerAgent()

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        if not context.current_task:
            await event_queue.enqueue_event(
                Task(
                    id=context.task_id,
                    context_id=context.context_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
                )
            )
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        user_text = context.get_user_input()
        logger.info("Explainer task started: task_id=%s", context.task_id)

        await updater.update_status(
            TaskState.TASK_STATE_WORKING,
            message=_text_message("Looking up concept and student level in LMS..."),
        )

        explanation = await self.agent.explain_concept(user_text)

        await updater.add_artifact(
            [Part(text=explanation)],
            name="explanation",
        )
        await updater.complete(message=_text_message("Explanation completed."))
        logger.info("Explainer task completed: task_id=%s", context.task_id)

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        if not context.current_task:
            await event_queue.enqueue_event(
                Task(
                    id=context.task_id,
                    context_id=context.context_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
                )
            )
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.cancel(message=_text_message("Explanation task canceled."))
