"""Study Planner A2A server entrypoint (port 8003)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import uvicorn
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard
from google.protobuf.json_format import ParseDict
from starlette.applications import Starlette

from agents.study_planner.agent_executor import StudyPlannerAgentExecutor
from shared.logging_config import configure_logging

HOST = "127.0.0.1"
PORT = 8003
logger = logging.getLogger(__name__)


def create_app(executor: StudyPlannerAgentExecutor | None = None) -> Starlette:
    card_path = Path(__file__).resolve().parent / "agent_card.json"
    card_dict = json.loads(card_path.read_text(encoding="utf-8"))
    card = ParseDict(card_dict, AgentCard())

    handler = DefaultRequestHandler(
        agent_executor=executor or StudyPlannerAgentExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )
    routes = [
        *create_agent_card_routes(card),
        *create_jsonrpc_routes(handler, rpc_url="/", enable_v0_3_compat=True),
    ]
    return Starlette(routes=routes)


def main() -> None:
    log_file = configure_logging()
    logger.info("Starting Study Planner A2A server on %s:%s; log_file=%s", HOST, PORT, log_file)
    uvicorn.run(create_app(), host=HOST, port=PORT, log_config=None)


if __name__ == "__main__":
    main()
