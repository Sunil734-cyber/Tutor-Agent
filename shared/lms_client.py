"""MCP client used inside specialist agents.

Agents call this for course data. The Tutor does not import it.
Transport target is config/registry.json -> lms_mcp_url.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

logger = logging.getLogger(__name__)


def _default_lms_url() -> str:
    env_url = os.getenv("LMS_MCP_URL")
    if env_url:
        return env_url
    registry_path = Path(__file__).resolve().parent.parent / "config" / "registry.json"
    if registry_path.exists():
        data = json.loads(registry_path.read_text(encoding="utf-8"))
        if "lms_mcp_url" in data:
            return data["lms_mcp_url"]
    return "http://127.0.0.1:8100/mcp"


class LmsClient:
    """Thin MCP client. Methods match the tools on lms_mcp.server."""

    def __init__(self, url: str | None = None) -> None:
        self.url = url or _default_lms_url()

    async def _call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        logger.info("Calling LMS MCP tool=%s", name)
        async with streamable_http_client(self.url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(name, arguments)
                if not result.content:
                    response: Any = {}
                else:
                    text = getattr(result.content[0], "text", None)
                    if text is None:
                        response = {}
                    else:
                        try:
                            response = json.loads(text)
                        except json.JSONDecodeError:
                            response = text
        logger.info("Completed LMS MCP tool=%s", name)
        return response

    async def list_courses(self) -> list:
        res = await self._call_tool("list_courses", {})
        return res if isinstance(res, list) else [res]

    async def get_course_outline(self, course_id: str) -> dict:
        res = await self._call_tool("get_course_outline", {"course_id": course_id})
        return res if isinstance(res, dict) else {"data": res}

    async def get_concept(self, course_id: str, concept_id: str) -> dict:
        res = await self._call_tool(
            "get_concept", {"course_id": course_id, "concept_id": concept_id}
        )
        return res if isinstance(res, dict) else {"data": res}

    async def get_student_progress(self, student_id: str, course_id: str) -> dict:
        res = await self._call_tool(
            "get_student_progress", {"student_id": student_id, "course_id": course_id}
        )
        return res if isinstance(res, dict) else {"data": res}

    async def list_deadlines(self, student_id: str, course_id: str) -> list:
        res = await self._call_tool(
            "list_deadlines", {"student_id": student_id, "course_id": course_id}
        )
        return res if isinstance(res, list) else [res]
