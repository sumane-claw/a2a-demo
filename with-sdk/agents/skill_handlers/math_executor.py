"""
SDK-based Math Skill Handler with streaming.

Demonstrates streaming step-by-step computation using the SDK's
event queue for publishing TaskStatusUpdateEvent and TaskArtifactUpdateEvent.
"""

from __future__ import annotations

import asyncio
import re

from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.request_context import RequestContext
from a2a.server.events.event_queue import EventQueue
from a2a import types as t


def _safe_eval(expr: str) -> float | int:
    expr = expr.strip()
    for prefix in ["calculate ", "evaluate ", "what is ", "compute ", "solve "]:
        if expr.lower().startswith(prefix):
            expr = expr[len(prefix):]
    expr = expr.strip().rstrip("?").rstrip("=").strip()
    expr = expr.replace("^", "**")
    expr = re.sub(r"sqrt\(([^)]+)\)", r"(\1)**0.5", expr, flags=re.IGNORECASE)
    allowed = set("0123456789+-*/().% ")
    if not all(c in allowed for c in expr):
        raise ValueError(f"Invalid characters: {expr}")
    return eval(expr, {"__builtins__": {}}, {})


class MathExecutor(AgentExecutor):
    """
    CONCEPT: Streaming with the SDK.
    
    Publish multiple events to the queue over time.
    The framework handles SSE streaming for you.
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        # Read user message
        user_text = ""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if part.text:
                    user_text += part.text

        expr = user_text.strip()
        for prefix in ["calculate ", "evaluate ", "what is ", "compute ",
                        "solve ", "show me how to solve ", "walk through "]:
            if expr.lower().startswith(prefix):
                expr = expr[len(prefix):]
        expr_clean = expr.strip().rstrip("?").rstrip("=").strip()

        steps = [
            f"📌 Received expression: {expr_clean}",
            "🔍 Parsing tokens...",
            "📊 Building evaluation tree...",
            "⚡ Computing...",
        ]
        try:
            result = _safe_eval(expr_clean)
            steps.append(f"✅ Result: {result}")
        except Exception as e:
            result = "Error"
            steps.append(f"❌ Error: {e}")

        # 1. Publish initial Task with WORKING state
        task = t.Task()
        task.id = context.task_id or "math-task"
        task.status.state = t.TaskState.TASK_STATE_WORKING
        status_msg = task.status.message.CopyFrom(
            t.Message(role=t.Role.ROLE_AGENT)
        )
        status_msg_part = task.status.message.parts.add()
        status_msg_part.text = "Processing math expression..."
        await event_queue.enqueue(task)

        # 2. Stream each step as a TaskArtifactUpdateEvent
        for i, step in enumerate(steps):
            await asyncio.sleep(0.3)  # Simulate computation time

            is_last = i == len(steps) - 1

            artifact_event = t.TaskArtifactUpdateEvent()
            artifact_event.task_id = task.id
            artifact = artifact_event.artifact
            if i == 0:
                artifact.name = "math-steps"
                artifact.description = "Step-by-step computation"
            artifact_part = artifact.parts.add()
            artifact_part.text = step
            artifact.last_chunk = is_last
            artifact_event.last_chunk = is_last
            artifact_event.append = i > 0

            await event_queue.enqueue(artifact_event)

        # 3. Publish final completion status
        status_event = t.TaskStatusUpdateEvent()
        status_event.task_id = task.id
        status_event.status.state = t.TaskState.TASK_STATE_COMPLETED
        final_msg = status_event.status.message.CopyFrom(
            t.Message(role=t.Role.ROLE_AGENT)
        )
        final_msg_part = status_event.status.message.parts.add()
        final_msg_part.text = f"Computation complete. Result: {result}"
        status_event.final = True

        await event_queue.enqueue(status_event)

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        pass
