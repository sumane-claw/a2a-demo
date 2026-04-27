"""
Math Agent — A2A Server with streaming support.

Demonstrates:
  - Streaming via SSE (Server-Sent Events)
  - TaskStatusUpdateEvent — streaming status changes
  - TaskArtifactUpdateEvent — streaming artifact chunks
  - Step-by-step computation with intermediate results
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any, AsyncGenerator

from agents.base_agent import A2ABaseServer, StreamEvent
from shared.models import (
    AgentCard,
    Message,
    Task,
    TaskArtifact,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
    TextPart,
    DataPart,
)


def _safe_eval(expr: str) -> float | int:
    """
    Safely evaluate a math expression.
    Only allows numbers, operators, parentheses, and common math functions.
    """
    # Clean up the expression
    expr = expr.strip()
    for prefix in ["calculate ", "evaluate ", "what is ", "compute ", "solve "]:
        if expr.lower().startswith(prefix):
            expr = expr[len(prefix):]
    expr = expr.strip().rstrip("?").rstrip("=").strip()

    # Replace common math notation
    expr = expr.replace("^", "**")
    expr = re.sub(r"sqrt\(([^)]+)\)", r"(\1)**0.5", expr, flags=re.IGNORECASE)

    # Whitelist characters for safety
    allowed = set("0123456789+-*/().% ")
    if not all(c in allowed for c in expr):
        raise ValueError(f"Invalid characters in expression: {expr}")

    result = eval(expr, {"__builtins__": {}}, {})
    return result


def _generate_steps(expr: str) -> list[str]:
    """Generate fake but illustrative computation steps."""
    expr = expr.strip()
    for prefix in ["calculate ", "evaluate ", "what is ", "compute ", "solve ",
                    "show me how to solve ", "walk through "]:
        if expr.lower().startswith(prefix):
            expr = expr[len(prefix):]
    expr = expr.strip().rstrip("?").rstrip("=").strip()
    expr = expr.replace("^", "**")

    steps = [
        f"📌 Received expression: {expr}",
        f"🔍 Parsing tokens...",
        f"📊 Building evaluation tree...",
        f"⚡ Computing...",
    ]
    try:
        result = _safe_eval(expr)
        steps.append(f"✅ Result: {result}")
    except Exception as e:
        steps.append(f"❌ Error: {e}")
    return steps


async def handle_math_message(
    message: Message, config: dict[str, Any] | None
) -> Task:
    """Process a math query — synchronous (non-streaming) path."""
    user_text = ""
    for part in message.parts:
        if hasattr(part, "text") and (part.type == "text" or getattr(part, "text", None)):
            user_text += part.text

    steps = _generate_steps(user_text)
    result_text = "\n".join(steps)

    try:
        result = _safe_eval(user_text)
    except Exception:
        result = "Error"

    task = Task(
        status=TaskStatus(state=TaskState.COMPLETED),
        history=[message],
        artifacts=[
            TaskArtifact(
                name="math-result",
                description="Step-by-step computation result",
                parts=[
                    TextPart(text=result_text),
                    DataPart(data={"expression": user_text, "result": result}),
                ],
            )
        ],
    )
    return task


async def handle_math_streaming(
    message: Message, task: Task, config: dict | None
) -> AsyncGenerator[StreamEvent, None]:
    """
    CONCEPT: Streaming
    
    Process a math query with real-time streaming updates.
    Each computation step is emitted as a separate event.
    
    This yields:
      1. TaskStatusUpdateEvent(s) as status changes
      2. TaskArtifactUpdateEvent(s) as artifact chunks arrive
    """
    user_text = ""
    for part in message.parts:
        if hasattr(part, "text") and (part.type == "text" or getattr(part, "text", None)):
            user_text += part.text

    steps = _generate_steps(user_text)

    # Emit status: working
    yield TaskStatusUpdateEvent(
        task_id=task.id,
        status=TaskStatus(state=TaskState.WORKING, message=Message(
            role="agent",
            parts=[TextPart(text="Processing math expression...")],
        )),
    )

    # Stream each step as a separate artifact chunk
    for i, step in enumerate(steps):
        await asyncio.sleep(0.3)  # Simulate computation time

        is_last = i == len(steps) - 1
        yield TaskArtifactUpdateEvent(
            task_id=task.id,
            artifact=TaskArtifact(
                name="math-steps" if i == 0 else None,
                description="Step-by-step computation" if i == 0 else None,
                parts=[TextPart(text=step)],
                last_chunk=is_last,
            ),
            append=i > 0,  # CONCEPT: artifact chunking — append to previous
            last_chunk=is_last,
        )

    # Final status update
    try:
        result = _safe_eval(user_text)
    except Exception:
        result = "Error"

    yield TaskStatusUpdateEvent(
        task_id=task.id,
        status=TaskStatus(
            state=TaskState.COMPLETED,
            message=Message(
                role="agent",
                parts=[TextPart(text=f"Computation complete. Result: {result}")],
            ),
        ),
        final=True,
    )


def create_server() -> A2ABaseServer:
    """Build and return the Math Agent's A2A server."""
    with open("agents/math_agent/agent_card.json") as f:
        card_data = json.load(f)

    card = AgentCard(**card_data)
    server = A2ABaseServer(
        agent_card=card,
        handle_message=handle_math_message,
        host="127.0.0.1",
        port=8002,
    )

    # Override the streaming handler
    server._handle_streaming = handle_math_streaming

    return server


if __name__ == "__main__":
    server = create_server()
    print("🧮 Math Agent starting on http://127.0.0.1:8002")
    server.run()
