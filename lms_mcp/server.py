"""LMS MCP server. Course data only. Not an A2A agent and has no Agent Card.

Specialist agents call these tools through shared.lms_client.
The Tutor does not call this server; it only delegates over A2A.

Tools exposed:
  list_courses()
  get_course_outline(course_id)
  get_concept(course_id, concept_id)
  get_student_progress(student_id, course_id)
  list_deadlines(student_id, course_id)

Bind target: http://127.0.0.1:8100/mcp
"""

from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

from shared.logging_config import configure_logging

HOST = "127.0.0.1"
PORT = 8100
logger = logging.getLogger(__name__)

mcp = FastMCP("lms-mcp", host=HOST, port=PORT, streamable_http_path="/mcp")

COURSES: dict[str, dict] = {
    "bio101": {
        "id": "bio101",
        "title": "Introduction to Biology",
        "concepts": {
            "photosynthesis": {
                "id": "photosynthesis",
                "title": "Photosynthesis",
                "summary": "Process by which plants convert light energy, water, and CO2 into glucose and oxygen.",
                "key_points": [
                    "Light-dependent reactions occur in the thylakoid membranes.",
                    "The Calvin cycle occurs in the stroma and fixes carbon into glucose.",
                    "Chlorophyll absorbs red and blue light most strongly.",
                ],
                "quiz_bank": [
                    {
                        "question": "Where do light-dependent reactions of photosynthesis take place?",
                        "options": ["Stroma", "Thylakoid membranes", "Mitochondria", "Nucleus"],
                        "answer": "Thylakoid membranes",
                    },
                    {
                        "question": "What gas is released as a byproduct of photosynthesis?",
                        "options": ["Carbon dioxide", "Nitrogen", "Oxygen", "Methane"],
                        "answer": "Oxygen",
                    },
                    {
                        "question": "Which pigment primarily absorbs light energy in plants?",
                        "options": ["Hemoglobin", "Chlorophyll", "Melanin", "Keratin"],
                        "answer": "Chlorophyll",
                    },
                ],
            },
            "mitosis": {
                "id": "mitosis",
                "title": "Mitosis & Cell Division",
                "summary": "Cell division producing two genetically identical daughter cells.",
                "key_points": [
                    "Phases: Prophase, Metaphase, Anaphase, Telophase (PMAT).",
                    "Sister chromatids separate during Anaphase.",
                    "Cytokinesis divides the cytoplasm after nuclear division.",
                ],
                "quiz_bank": [
                    {
                        "question": "During which phase of mitosis do sister chromatids separate?",
                        "options": ["Prophase", "Metaphase", "Anaphase", "Telophase"],
                        "answer": "Anaphase",
                    },
                    {
                        "question": "How many daughter cells are produced by one round of mitosis?",
                        "options": ["1", "2", "4", "8"],
                        "answer": "2",
                    },
                ],
            },
        },
    },
    "cs101": {
        "id": "cs101",
        "title": "Introduction to Computer Science",
        "concepts": {
            "closures": {
                "id": "closures",
                "title": "Closures",
                "summary": "A function that captures and remembers bindings from its enclosing lexical scope.",
                "key_points": [
                    "Inner functions can access variables from outer functions even after the outer function returns.",
                    "Useful for data encapsulation, factories, and callbacks.",
                ],
                "quiz_bank": [
                    {
                        "question": "What does a closure capture?",
                        "options": [
                            "Only global variables",
                            "Variables from its enclosing lexical scope",
                            "Only class attributes",
                            "CPU registers",
                        ],
                        "answer": "Variables from its enclosing lexical scope",
                    }
                ],
            },
        },
    },
}

STUDENT_PROGRESS: dict[tuple[str, str], dict] = {
    ("student_1", "bio101"): {
        "student_id": "student_1",
        "course_id": "bio101",
        "level": "beginner",
        "completed_concepts": ["photosynthesis"],
        "scores": {"photosynthesis": 0.85},
    },
    ("student_1", "cs101"): {
        "student_id": "student_1",
        "course_id": "cs101",
        "level": "intermediate",
        "completed_concepts": [],
        "scores": {},
    },
}

DEADLINES: dict[tuple[str, str], list[dict]] = {
    ("student_1", "bio101"): [
        {
            "id": "dl_1",
            "title": "Photosynthesis Lab Report",
            "due_date": "2026-12-18",
            "estimated_hours": 3,
            "priority": "high",
        },
        {
            "id": "dl_2",
            "title": "Mitosis Quiz",
            "due_date": "2026-12-21",
            "estimated_hours": 2,
            "priority": "medium",
        },
    ],
    ("student_1", "cs101"): [
        {
            "id": "dl_3",
            "title": "Closures & Functional Programming Essay",
            "due_date": "2026-12-19",
            "estimated_hours": 4,
            "priority": "high",
        },
    ],
}


@mcp.tool()
def list_courses() -> list[dict]:
    """List all available courses."""
    logger.info("LMS MCP tool called: list_courses")
    return [
        {"id": c["id"], "title": c["title"], "concepts": list(c["concepts"].keys())}
        for c in COURSES.values()
    ]


@mcp.tool()
def get_course_outline(course_id: str) -> dict:
    """Return the outline for a given course_id."""
    logger.info("LMS MCP tool called: get_course_outline")
    course = COURSES.get(course_id)
    if not course:
        return {"error": f"Course '{course_id}' not found"}
    return {
        "id": course["id"],
        "title": course["title"],
        "concepts": [
            {"id": cid, "title": c["title"]} for cid, c in course["concepts"].items()
        ],
    }


@mcp.tool()
def get_concept(course_id: str, concept_id: str) -> dict:
    """Return detailed concept data for a course_id and concept_id."""
    logger.info("LMS MCP tool called: get_concept")
    course = COURSES.get(course_id)
    if not course:
        return {"error": f"Course '{course_id}' not found"}
    concept = course["concepts"].get(concept_id)
    if not concept:
        return {"error": f"Concept '{concept_id}' not found in '{course_id}'"}
    return concept


@mcp.tool()
def get_student_progress(student_id: str, course_id: str) -> dict:
    """Return student progress and level for a course."""
    logger.info("LMS MCP tool called: get_student_progress")
    return STUDENT_PROGRESS.get(
        (student_id, course_id),
        {
            "student_id": student_id,
            "course_id": course_id,
            "level": "beginner",
            "completed_concepts": [],
            "scores": {},
        },
    )


@mcp.tool()
def list_deadlines(student_id: str, course_id: str) -> list[dict]:
    """Return upcoming deadlines for a student and course."""
    logger.info("LMS MCP tool called: list_deadlines")
    return DEADLINES.get((student_id, course_id), [])


def main() -> None:
    log_file = configure_logging()
    logger.info("Starting LMS MCP server on %s:%s; log_file=%s", HOST, PORT, log_file)
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
