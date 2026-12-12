"""Quiz A2A server entry. Wires the server diagram; does not start it yet.

  HTTP
    GET  /.well-known/agent-card.json   create_agent_card_routes(card)
    POST /                              create_jsonrpc_routes(handler)
  Protocol
    DefaultRequestHandler(
        agent_executor=QuizAgentExecutor(),
        task_store=InMemoryTaskStore(),
    )
  Card
    agents/quiz/agent_card.json
    interface url http://127.0.0.1:8001
    skills generate_quiz, grade_quiz
    capabilities.streaming = true

Run target, once implemented: python -m agents.quiz
"""

HOST = "127.0.0.1"
PORT = 8001
CARD_PATH = "/.well-known/agent-card.json"


def main() -> None:
    raise NotImplementedError("Server wiring is the next step, not part of the scaffold.")


if __name__ == "__main__":
    main()
