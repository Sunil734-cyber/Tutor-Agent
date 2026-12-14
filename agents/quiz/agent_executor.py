"""Quiz A2A AgentExecutor. Bridges A2A protocol to QuizAgent and EventQueue."""

from __future__ import annotations

import json
import logging

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import Message, Part, Role, Task, TaskState, TaskStatus

from agents.quiz.agent import QuizAgent

logger = logging.getLogger(__name__)


def _text_message(text: str) -> Message:
    return Message(role=Role.ROLE_AGENT, parts=[Part(text=text)])


class QuizAgentExecutor(AgentExecutor):
    """Executes generate_quiz and grade_quiz tasks with streaming status & artifacts."""

    def __init__(self, agent: QuizAgent | None = None) -> None:
        self.agent = agent or QuizAgent()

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
        logger.info("Quiz task started: task_id=%s", context.task_id)

        await updater.update_status(
            TaskState.TASK_STATE_WORKING,
            message=_text_message("Fetching course material from LMS..."),
        )

        # Determine skill from metadata or prompt
        skill_id = (context.metadata or {}).get("skill_id", "")
        if skill_id == "grade_quiz" or "grade" in user_text.lower():
            logger.info("Quiz task selected skill=grade_quiz task_id=%s", context.task_id)
            await updater.update_status(
                TaskState.TASK_STATE_WORKING,
                message=_text_message("Grading quiz answers..."),
            )
            result = await self.agent.grade_quiz(user_text)
        else:
            logger.info("Quiz task selected skill=generate_quiz task_id=%s", context.task_id)
            await updater.update_status(
                TaskState.TASK_STATE_WORKING,
                message=_text_message("Generating quiz questions..."),
            )
            result = await self.agent.generate_quiz(user_text)

        await updater.add_artifact(
            [Part(text=json.dumps(result, indent=2))],
            name="quiz_result",
        )
        await updater.complete(message=_text_message("Quiz task completed."))
        logger.info("Quiz task completed: task_id=%s", context.task_id)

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
        await updater.cancel(message=_text_message("Quiz task canceled."))
