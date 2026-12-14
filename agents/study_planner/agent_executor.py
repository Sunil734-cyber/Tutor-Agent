"""Study Planner A2A AgentExecutor. Bridges A2A protocol to StudyPlannerAgent and EventQueue."""

from __future__ import annotations

import json
import logging

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import Message, Part, Role, Task, TaskState, TaskStatus

from agents.study_planner.agent import StudyPlannerAgent

logger = logging.getLogger(__name__)


def _text_message(text: str) -> Message:
    return Message(role=Role.ROLE_AGENT, parts=[Part(text=text)])


class StudyPlannerAgentExecutor(AgentExecutor):
    """Executes build_schedule tasks with streaming status & artifacts."""

    def __init__(self, agent: StudyPlannerAgent | None = None) -> None:
        self.agent = agent or StudyPlannerAgent()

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
        logger.info("Study planner task started: task_id=%s", context.task_id)

        await updater.update_status(
            TaskState.TASK_STATE_WORKING,
            message=_text_message("Fetching deadlines from LMS..."),
        )

        schedule = await self.agent.build_schedule(user_text)

        await updater.add_artifact(
            [Part(text=json.dumps(schedule, indent=2))],
            name="study_schedule",
        )
        await updater.complete(message=_text_message("Study schedule completed."))
        logger.info("Study planner task completed: task_id=%s", context.task_id)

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
        await updater.cancel(message=_text_message("Study schedule task canceled."))
