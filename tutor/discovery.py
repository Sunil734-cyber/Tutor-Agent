"""Dynamic A2A Agent Card discovery from config/registry.json."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)


@dataclass
class DiscoveredAgent:
    """Represents a discovered specialist A2A agent and its live Agent Card."""

    id: str
    url: str
    card: dict[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.card.get("name", self.id)

    @property
    def skills(self) -> list[dict[str, Any]]:
        return self.card.get("skills", [])


def load_registry(registry_path: Path | None = None) -> list[dict[str, str]]:
    """Read specialist agent entries from config/registry.json."""
    path = registry_path or (
        Path(__file__).resolve().parent.parent / "config" / "registry.json"
    )
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("agents", [])


async def discover_agents(
    registry_path: Path | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[DiscoveredAgent]:
    """Fetch /.well-known/agent-card.json from every agent in registry.json."""
    entries = load_registry(registry_path)
    discovered: list[DiscoveredAgent] = []

    async with httpx.AsyncClient(timeout=10.0, transport=transport) as client:
        for entry in entries:
            base_url = entry["url"].rstrip("/")
            card_url = f"{base_url}/.well-known/agent-card.json"
            resp = await client.get(card_url)
            resp.raise_for_status()
            card = resp.json()
            discovered.append(
                DiscoveredAgent(id=entry["id"], url=base_url, card=card)
            )
            logger.info("Discovered agent: %s -> %s", entry["id"], card.get("name"))

    return discovered
