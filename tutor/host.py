"""Tutor host. A2A client session for one student conversation.

Flow for each student turn:
  1. discovery.AgentDirectory.discover()
  2. skill_router.SkillRouter.route()
  3. message/stream on the chosen card's JSON-RPC URL
  4. yield task status and artifact events until the task is terminal

message/send is the non-streaming fallback when a card's
capabilities.streaming is false. Every specialist card in this project
sets streaming to true, so the practice path is the stream.
"""

from tutor.discovery import AgentDirectory
from tutor.skill_router import SkillRouter


class TutorHost:
    """Student-facing A2A client. Implementation comes later."""

    def __init__(self) -> None:
        self.directory = AgentDirectory()
        self.router = SkillRouter()

    async def handle(self, message: str):
        raise NotImplementedError
