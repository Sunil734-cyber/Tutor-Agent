"""Study Planner A2A server entry. Wires the server diagram; does not start it yet.

  HTTP
    GET  /.well-known/agent-card.json   create_agent_card_routes(card)
    POST /                              create_jsonrpc_routes(handler)
  Protocol
    DefaultRequestHandler(
        agent_executor=StudyPlannerAgentExecutor(),
        task_store=InMemoryTaskStore(),
    )
  Card
    agents/study_planner/agent_card.json
    interface url http://127.0.0.1:8003
    skill build_schedule
    capabilities.streaming = true

Run target, once implemented: python -m agents.study_planner
"""

HOST = "127.0.0.1"
PORT = 8003
CARD_PATH = "/.well-known/agent-card.json"


def main() -> None:
    raise NotImplementedError("Server wiring is the next step, not part of the scaffold.")


if __name__ == "__main__":
    main()
