"""Tutor CLI entrypoint. Interactive student chat over A2A."""

from __future__ import annotations

import asyncio
import json
import logging

from shared.logging_config import configure_logging
from tutor.discovery import discover_agents
from tutor.host import stream_task
from tutor.skill_router import route_request

logger = logging.getLogger(__name__)


async def run_cli() -> None:
    print("Discovering specialist agents...")
    agents = await discover_agents()
    print(f"Discovered {len(agents)} agents: {[a.name for a in agents]}")
    logger.info("Tutor CLI discovered %d specialist agents", len(agents))

    while True:
        try:
            user_input = input("\nStudent> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user_input or user_input.lower() in {"exit", "quit"}:
            break

        match = route_request(user_input, agents)
        print(f"[Tutor] Routing to {match.agent.name} ({match.skill_id})")
        logger.info("CLI routing to agent=%s skill=%s", match.agent.name, match.skill_id)

        async for event in stream_task(match.agent, user_input, skill_id=match.skill_id):
            result = event.get("result", {})
            kind = result.get("kind", "")
            if kind == "status-update":
                state = result.get("status", {}).get("state", "")
                parts = result.get("status", {}).get("message", {}).get("parts", [])
                text = parts[0].get("text", "") if parts else ""
                print(f"  [{state}] {text}")
                logger.info("CLI task status: agent=%s state=%s", match.agent.name, state)
            elif kind == "artifact-update":
                parts = result.get("artifact", {}).get("parts", [])
                text = parts[0].get("text", "") if parts else ""
                print(f"\n--- Artifact ---\n{text}\n----------------")
                logger.info(
                    "CLI received artifact: agent=%s characters=%d",
                    match.agent.name,
                    len(text),
                )
            else:
                print(f"  [event] {json.dumps(result)}")
                logger.info("CLI received A2A event: agent=%s kind=%s", match.agent.name, kind)


def main() -> None:
    log_file = configure_logging()
    logger.info("Tutor CLI started; log_file=%s", log_file)
    asyncio.run(run_cli())


if __name__ == "__main__":
    main()
