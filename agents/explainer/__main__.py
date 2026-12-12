"""Explainer A2A server entry. Wires the server diagram; does not start it yet.

  HTTP
    GET  /.well-known/agent-card.json   create_agent_card_routes(card)
    POST /                              create_jsonrpc_routes(handler)
  Protocol
    DefaultRequestHandler(
        agent_executor=ExplainerAgentExecutor(),
        task_store=InMemoryTaskStore(),
    )
  Card
    agents/explainer/agent_card.json
    interface url http://127.0.0.1:8002
    skill explain_concept
    capabilities.streaming = true

Run target, once implemented: python -m agents.explainer
"""

HOST = "127.0.0.1"
PORT = 8002
CARD_PATH = "/.well-known/agent-card.json"


def main() -> None:
    raise NotImplementedError("Server wiring is the next step, not part of the scaffold.")


if __name__ == "__main__":
    main()
