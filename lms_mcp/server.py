"""LMS MCP server. Course data only. Not an A2A agent and has no Agent Card.

Specialist agents call these tools through shared.lms_client.
The Tutor does not call this server; it only delegates over A2A.

Tools to expose, implementation later:
  list_courses()
  get_course_outline(course_id)
  get_concept(course_id, concept_id)
  get_student_progress(student_id, course_id)
  list_deadlines(student_id, course_id)

Bind target: http://127.0.0.1:8100/mcp
"""

HOST = "127.0.0.1"
PORT = 8100


def main() -> None:
    raise NotImplementedError("MCP server is the next step, not part of the scaffold.")


if __name__ == "__main__":
    main()
