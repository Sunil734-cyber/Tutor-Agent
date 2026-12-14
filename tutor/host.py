"""Tutor A2A host. Sends JSON-RPC message/stream requests and yields SSE events."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx

from tutor.discovery import DiscoveredAgent, discover_agents
from tutor.skill_router import route_request

logger = logging.getLogger(__name__)


async def stream_task(
    agent: DiscoveredAgent,
    message: str,
    skill_id: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Send a JSON-RPC message/stream request to a specialist and yield parsed events."""
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "message/stream",
        "params": {
            "message": {
                "messageId": str(uuid.uuid4()),
                "role": "user",
                "parts": [{"text": message}],
            },
            "metadata": {"skill_id": skill_id} if skill_id else {},
        },
    }

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=30.0)
    events_received = 0
    logger.info(
        "Opening A2A stream: agent=%s skill=%s",
        agent.id,
        skill_id or "unspecified",
    )
    try:
        async with http.stream(
            "POST",
            f"{agent.url.rstrip('/')}/",
            json=payload,
            headers={"Accept": "text/event-stream"},
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                raw = line[len("data:") :].strip()
                if not raw:
                    continue
                event = json.loads(raw)
                events_received += 1
                result = event.get("result", {})
                logger.info(
                    "A2A event received: agent=%s kind=%s",
                    agent.id,
                    result.get("kind", "unknown"),
                )
                yield event
    except (httpx.HTTPError, json.JSONDecodeError):
        logger.exception("A2A stream failed: agent=%s skill=%s", agent.id, skill_id)
        raise
    finally:
        logger.info(
            "A2A stream closed: agent=%s events=%d",
            agent.id,
            events_received,
        )
        if owns_client:
            await http.aclose()


async def ask_tutor(
    message: str,
    client: httpx.AsyncClient | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Discover specialists, route the student message, and stream the specialist's response."""
    agents = await discover_agents()
    match = route_request(message, agents)
    async for event in stream_task(
        match.agent, message, skill_id=match.skill_id, client=client
    ):
        yield event
