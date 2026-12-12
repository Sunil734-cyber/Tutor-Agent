"""MCP client used inside specialist agents.

Agents call this for course data. The Tutor does not import it.
Transport target is config/registry.json -> lms_mcp_url.
"""


class LmsClient:
    """Thin MCP client. Methods match the tools on lms_mcp.server."""

    async def list_courses(self) -> list:
        raise NotImplementedError

    async def get_course_outline(self, course_id: str) -> dict:
        raise NotImplementedError

    async def get_concept(self, course_id: str, concept_id: str) -> dict:
        raise NotImplementedError

    async def get_student_progress(self, student_id: str, course_id: str) -> dict:
        raise NotImplementedError

    async def list_deadlines(self, student_id: str, course_id: str) -> list:
        raise NotImplementedError
