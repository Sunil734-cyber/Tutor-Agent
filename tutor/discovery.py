"""Discovery. Fetch each specialist's Agent Card over HTTP.

For every base URL in config/registry.json, GET
`{url}/.well-known/agent-card.json`. The card — not the registry id —
is what later routing is allowed to trust (name, skills, streaming,
JSON-RPC interface URL).

No message/send calls belong in this module.
"""

from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "config" / "registry.json"
CARD_PATH = "/.well-known/agent-card.json"


class AgentDirectory:
    """In-memory set of Agent Cards fetched for one Tutor session."""

    def __init__(self) -> None:
        self.cards: dict[str, dict] = {}

    async def discover(self) -> dict[str, dict]:
        raise NotImplementedError
