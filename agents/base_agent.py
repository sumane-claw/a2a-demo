"""
Base A2A Server — shared by all agents in the demo.

Implements the JSON-RPC 2.0 over HTTP binding of the A2A protocol.
Every agent (weather, math, research) inherits from this and just
provides:
  - an Agent Card (discovery metadata)
  - a handler function that processes messages
"""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, Callable, Awaitable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from shared.models import (
    AgentCard,
    JSONRPCRequest,
    Message,
    Part,
    PushNotificationConfig,
    Task,
    TaskArtifact,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
    TaskArtifactUpdateEvent,
)


# Type for the handler function each agent provides
MessageHandler = Callable[[Message, dict[str, Any] | None], Awaitable[Task]]


class A2ABaseServer:
    """
    A reusable A2A server that handles the protocol mechanics.
    
    Subclasses register an Agent Card and a message handler.
    The server automatically handles:
      - GET  /.well-known/agent.json  → Agent Card (discovery)
      - POST /                        → JSON-RPC methods:
          - message/send
          - message/stream
          - tasks/get
          - tasks/list
          - tasks/cancel
    """

    def __init__(
        self,
        agent_card: AgentCard,
        handle_message: MessageHandler,
        host: str = "127.0.0.1",
        port: int = 8000,
    ):
        self.agent_card = agent_card
        self.handle_message = handle_message
        self.host = host
        self.port = port

        # In-memory task store (real implementations would use a DB)
        self._tasks: dict[str, Task] = {}

        # Push notification configs keyed by task ID
        self._push_configs: dict[str, PushNotificationConfig] = {}

        # Build the FastAPI app
        self.app = FastAPI(title=f"A2A Agent: {agent_card.name}")
        self._register_routes()

    # ── Route registration ────────────────────────────────────────────────

    def _register_routes(self):
        """Register all A2A protocol endpoints."""

        # CONCEPT: Agent Discovery
        # Clients fetch the Agent Card to learn what this agent can do.
        @self.app.get("/.well-known/agent.json")
        async def get_agent_card() -> dict:
            """Return the Agent Card — how clients discover this agent."""
            return self.agent_card.model_dump(by_alias=True)

        # CONCEPT: JSON-RPC 2.0 endpoint
        # All A2A operations go through a single POST endpoint.
        @self.app.post("/")
        async def jsonrpc_endpoint(request: Request) -> Response:
            body = await request.json()
            rpc = JSONRPCRequest(**body)
            return await self._dispatch(rpc)

    # ── JSON-RPC dispatch ─────────────────────────────────────────────────

    async def _dispatch(self, rpc: JSONRPCRequest) -> Response:
        """Route JSON-RPC methods to their handlers."""
        method = rpc.method
        params = rpc.params or {}
        rpc_id = rpc.id

        handlers = {
            "message/send": self._handle_send_message,
            "message/stream": self._handle_send_streaming,
            "tasks/get": self._handle_get_task,
            "tasks/list": self._handle_list_tasks,
            "tasks/cancel": self._handle_cancel_task,
        }

        handler = handlers.get(method)
        if handler is None:
            return self._error_response(
                rpc_id, -32601, f"Method not found: {method}"
            )

        try:
            result = await handler(params)
            return JSONResponse(
                {"jsonrpc": "2.0", "result": result, "id": rpc_id}
            )
        except Exception as exc:
            return self._error_response(rpc_id, -32603, str(exc))

    # ── message/send ──────────────────────────────────────────────────────

    async def _handle_send_message(self, params: dict) -> dict:
        """
        CONCEPT: Send Message (Synchronous)
        
        The primary operation for initiating agent interactions.
        Client sends a message → agent processes it → returns a Task.
        
        The task MAY continue processing asynchronously after the response.
        """
        message = Message(**params["message"])
        config = params.get("configuration")

        # Store push notification config if provided
        if config and "pushNotificationConfig" in (config or {}):
            push_cfg = config["pushNotificationConfig"]
            # We'll associate it after task creation

        # Delegate to the agent-specific handler
        task = await self.handle_message(message, config)
        self._tasks[task.id] = task

        # If push notifications configured, fire and forget
        if config and "pushNotificationConfig" in (config or {}):
            push_cfg = PushNotificationConfig(**config["pushNotificationConfig"])
            self._push_configs[task.id] = push_cfg
            asyncio.create_task(self._send_push_notification(task, push_cfg))

        return task.model_dump(by_alias=True, exclude_none=True)

    # ── message/stream (SSE) ──────────────────────────────────────────────

    async def _handle_send_streaming(self, params: dict):
        """
        CONCEPT: Streaming via Server-Sent Events (SSE)
        
        Same as message/send but with real-time updates.
        The stream emits TaskStatusUpdateEvent and TaskArtifactUpdateEvent.
        """
        message = Message(**params["message"])
        config = params.get("configuration")

        async def event_generator():
            # Create initial task
            task = Task(
                status=TaskStatus(state=TaskState.WORKING),
                history=[message],
            )
            self._tasks[task.id] = task

            # Emit initial task state
            yield {
                "data": json.dumps(
                    TaskStatusUpdateEvent(
                        task_id=task.id,
                        status=task.status,
                    ).model_dump(by_alias=True, exclude_none=True)
                )
            }

            # Process and emit streaming updates
            # The handler yields (event_type, payload) tuples
            async for event in self._handle_streaming(message, task, config):
                if isinstance(event, TaskStatusUpdateEvent):
                    task.status = event.status
                yield {
                    "data": json.dumps(
                        event.model_dump(by_alias=True, exclude_none=True)
                    )
                }

        return EventSourceResponse(event_generator())

    async def _handle_streaming(self, message: Message, task: Task, config: dict | None):
        """
        Override this in subclasses for streaming behavior.
        Default: just run the normal handler and emit a completion event.
        """
        result_task = await self.handle_message(message, config)

        # Emit artifact events for any artifacts
        if result_task.artifacts:
            for artifact in result_task.artifacts:
                yield TaskArtifactUpdateEvent(
                    task_id=task.id,
                    artifact=artifact,
                    last_chunk=True,
                )

        # Final status update
        yield TaskStatusUpdateEvent(
            task_id=task.id,
            status=TaskStatus(state=TaskState.COMPLETED),
            final=True,
        )

    # ── tasks/get ─────────────────────────────────────────────────────────

    async def _handle_get_task(self, params: dict) -> dict:
        """
        CONCEPT: Task Polling
        
        Retrieve current state of a task (status, artifacts, history).
        Used for polling long-running tasks.
        
        'historyLength' controls how many past messages to return.
        """
        task_id = params["id"]
        history_length = params.get("historyLength")

        task = self._tasks.get(task_id)
        if task is None:
            return {"error": {"code": -32001, "message": f"Task {task_id} not found"}}

        result = task.model_dump(by_alias=True, exclude_none=True)

        # Trim history if requested
        if history_length is not None and task.history:
            result["history"] = task.history[-history_length:]

        return result

    # ── tasks/list ────────────────────────────────────────────────────────

    async def _handle_list_tasks(self, params: dict) -> dict:
        """List all tasks, optionally filtered by context."""
        context_id = params.get("contextId")
        tasks = list(self._tasks.values())

        if context_id:
            tasks = [t for t in tasks if t.context_id == context_id]

        return {
            "tasks": [
                t.model_dump(by_alias=True, exclude_none=True) for t in tasks
            ]
        }

    # ── tasks/cancel ──────────────────────────────────────────────────────

    async def _handle_cancel_task(self, params: dict) -> dict:
        """
        CONCEPT: Task Cancellation
        
        Cancel an in-progress task. Only tasks in SUBMITTED or WORKING
        state can be canceled.
        """
        task_id = params["id"]
        task = self._tasks.get(task_id)

        if task is None:
            return {"error": {"code": -32001, "message": f"Task {task_id} not found"}}

        if task.status.state in (TaskState.SUBMITTED, TaskState.WORKING):
            task.status = TaskStatus(state=TaskState.CANCELED)
            return task.model_dump(by_alias=True, exclude_none=True)

        return {
            "error": {
                "code": -32002,
                "message": f"Cannot cancel task in state {task.status.state.value}",
            }
        }

    # ── Push notifications ────────────────────────────────────────────────

    async def _send_push_notification(
        self, task: Task, config: PushNotificationConfig
    ):
        """
        CONCEPT: Push Notifications
        
        For long-running tasks, the server POSTs updates to a
        client-provided webhook URL. This is how clients get notified
        without polling.
        """
        import httpx

        async with httpx.AsyncClient() as client:
            await client.post(
                config.url,
                json={
                    "task_id": task.id,
                    "status": task.status.model_dump(by_alias=True),
                },
            )

    # ── Helpers ───────────────────────────────────────────────────────────

    @staticmethod
    def _error_response(rpc_id: str | int | None, code: int, message: str) -> Response:
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "error": {"code": code, "message": message},
                "id": rpc_id,
            }
        )

    def run(self):
        """Start the server with uvicorn."""
        import uvicorn

        uvicorn.run(self.app, host=self.host, port=self.port)
