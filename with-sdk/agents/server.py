"""
SDK-based A2A Server builder.

Uses the official a2a-sdk to create a full A2A-compliant server with:
  - Agent Card routes (discovery)
  - JSON-RPC routes (all operations)
  - REST routes (alternative binding)
  - In-memory task store
  - Event queue management
  - Optional push notification sender

Compare this with agents/base_agent.py on the master branch —
same functionality, but the SDK handles all the protocol mechanics.
"""

from __future__ import annotations

from fastapi import FastAPI

from a2a import types as t
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.request_handlers.default_request_handler import LegacyRequestHandler
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
from a2a.server.events.in_memory_queue_manager import InMemoryQueueManager
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes


def build_agent_card(
    name: str,
    description: str,
    url: str,
    skills: list[dict],
    streaming: bool = False,
    push_notifications: bool = False,
) -> t.AgentCard:
    """
    CONCEPT: Building an Agent Card with the SDK.
    
    The SDK uses protobuf objects. Compare with the Pydantic models
    on the master branch — same data, different representation.
    """
    card = t.AgentCard()
    card.name = name
    card.description = description
    card.url = url

    # Capabilities
    card.capabilities.streaming = streaming
    card.capabilities.push_notifications = push_notifications

    # Skills
    for skill_data in skills:
        skill = card.skills.add()
        skill.id = skill_data["id"]
        skill.name = skill_data["name"]
        skill.description = skill_data["description"]
        for tag in skill_data.get("tags", []):
            skill.tags.append(tag)
        for example in skill_data.get("examples", []):
            skill.examples.append(example)

    # Default modes
    card.default_input_modes.append("text")
    card.default_output_modes.append("text")

    return card


def create_a2a_server(
    agent_card: t.AgentCard,
    executor: AgentExecutor,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> FastAPI:
    """
    CONCEPT: Building an A2A server with the SDK.
    
    The SDK provides:
      - LegacyRequestHandler: routes JSON-RPC calls to your executor
      - InMemoryTaskStore: stores task state
      - InMemoryQueueManager: manages streaming event queues
      - Route creators: agent card + JSON-RPC endpoints
    
    Compare with agents/base_agent.py on master — there we manually
    handled JSON-RPC parsing, dispatch, task storage, etc.
    The SDK does all of that for you.
    """
    app = FastAPI(title=f"A2A Agent: {agent_card.name}")

    # Task store — holds task state (in-memory for demo)
    task_store = InMemoryTaskStore()

    # Queue manager — handles streaming event queues
    queue_manager = InMemoryQueueManager()

    # Request handler — the glue between protocol routes and your executor
    request_handler = LegacyRequestHandler(
        agent_executor=executor,
        task_store=task_store,
        agent_card=agent_card,
        queue_manager=queue_manager,
    )

    # CONCEPT: Agent Card route — automatic discovery endpoint
    # SDK creates GET /.well-known/agent-card.json automatically
    card_routes = create_agent_card_routes(agent_card)
    for route in card_routes:
        app.routes.append(route)

    # CONCEPT: JSON-RPC route — handles all protocol operations
    # message/send, message/stream, tasks/get, tasks/list, tasks/cancel
    jsonrpc_routes = create_jsonrpc_routes(
        request_handler=request_handler,
        rpc_url="/",
    )
    for route in jsonrpc_routes:
        app.routes.append(route)

    return app


def run_server(app: FastAPI, host: str = "127.0.0.1", port: int = 8000):
    """Start the server with uvicorn."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)
