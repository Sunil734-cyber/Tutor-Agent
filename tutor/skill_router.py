"""Skill router. Matches a student request to a skill_id on discovered Agent Cards."""

from __future__ import annotations

import re
from dataclasses import dataclass

from tutor.discovery import DiscoveredAgent


@dataclass
class RouteMatch:
    """The selected specialist agent and skill_id for a student message."""

    agent: DiscoveredAgent
    skill_id: str
    score: int


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def route_request(message: str, agents: list[DiscoveredAgent]) -> RouteMatch:
    """Pick the best matching skill_id from the discovered Agent Cards."""
    msg_tokens = _tokenize(message)
    best: RouteMatch | None = None

    for agent in agents:
        for skill in agent.skills:
            skill_id = skill["id"]
            keywords: set[str] = set()
            keywords |= _tokenize(skill_id.replace("_", " "))
            keywords |= _tokenize(skill.get("name", ""))
            keywords |= _tokenize(skill.get("description", ""))
            for tag in skill.get("tags", []):
                keywords |= _tokenize(tag)
            for ex in skill.get("examples", []):
                keywords |= _tokenize(ex)

            overlap = len(msg_tokens & keywords)
            # Boost exact skill_id or tag matches
            for tag in skill.get("tags", []):
                if tag.lower() in msg_tokens:
                    overlap += 3

            if best is None or overlap > best.score:
                best = RouteMatch(agent=agent, skill_id=skill_id, score=overlap)

    if best is None:
        raise ValueError("No skills found on any discovered Agent Card.")
    return best
