"""
Research Agent — A2A Server with long-running tasks and push notifications.

Demonstrates:
  - Long-running tasks (async processing)
  - Push notifications via webhooks
  - Task state transitions: submitted → working → completed
  - Extensions (custom protocol extensions)
  - Multi-part artifacts with chunking
  - INPUT_REQUIRED state (human-in-the-loop)
"""

from __future__ import annotations

import asyncio
import json
import random
from typing import Any, AsyncGenerator

from agents.base_agent import A2ABaseServer, StreamEvent
from shared.models import (
    AgentCard,
    DataPart,
    Message,
    Task,
    TaskArtifact,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
    TextPart,
)

# Mock research data
_RESEARCH_DB: dict[str, dict] = {
    "quantum computing": {
        "summary": "Quantum computing leverages quantum mechanical phenomena like superposition and entanglement to process information in fundamentally different ways than classical computers.",
        "key_points": [
            "IBM, Google, and startups are racing to achieve quantum advantage",
            "Error correction remains the biggest technical challenge",
            "Applications in cryptography, drug discovery, and optimization",
            "NISQ (Noisy Intermediate-Scale Quantum) era defines current hardware",
        ],
        "sources": ["Nature Physics 2024", "IBM Research Blog", "Google AI Quantum"],
    },
    "renewable energy": {
        "summary": "Renewable energy adoption is accelerating globally, driven by falling costs of solar and wind power, policy support, and corporate sustainability commitments.",
        "key_points": [
            "Solar PV costs have dropped 90% in the last decade",
            "Green hydrogen is emerging as a key storage solution",
            "Grid modernization is critical for high renewable penetration",
            "Offshore wind is the fastest-growing segment",
        ],
        "sources": ["IEA World Energy Outlook", "Bloomberg NEF", "IRENA Reports"],
    },
}


def _get_research(topic: str) -> dict:
    """Get mock research data, or generate plausible data for unknown topics."""
    topic_lower = topic.lower().strip()
    for key in _RESEARCH_DB:
        if key in topic_lower or topic_lower in key:
            return _RESEARCH_DB[key]

    # Generate plausible mock data for any topic
    return {
        "summary": f"Research on '{topic}' reveals a rapidly evolving field with significant developments in recent years. Multiple stakeholders are driving innovation and adoption across various sectors.",
        "key_points": [
            f"Growing academic and industry interest in {topic}",
            "Several breakthroughs reported in the last 2 years",
            "Regulatory frameworks are still evolving",
            "Cross-disciplinary collaboration is accelerating progress",
            "Funding and investment continue to increase year-over-year",
        ],
        "sources": [f"Academic Journal on {topic}", "Industry Reports 2024-2025", "Expert Interviews"],
    }


async def handle_research_message(
    message: Message, config: dict[str, Any] | None
) -> Task:
    """
    Process a research request.
    
    CONCEPT: Long-running tasks
    
    Research tasks take time. We simulate this with asyncio.sleep.
    In production, this would involve actual web scraping, LLM calls, etc.
    
    The task goes through the full lifecycle:
      submitted → working → completed
    """
    user_text = ""
    for part in message.parts:
        if hasattr(part, "text") and (part.type == "text" or getattr(part, "text", None)):
            user_text += part.text

    topic = user_text.strip()
    for prefix in ["research ", "give me a report on ", "analyze ", "tell me about ",
                    "research on "]:
        if topic.lower().startswith(prefix):
            topic = topic[len(prefix):]
            break

    # CONCEPT: Extensions
    # Check if client specified a research depth extension
    depth = "standard"
    if config and "extensions" in config:
        for ext in config.get("extensions", []):
            if "priority" in str(ext).lower():
                depth = ext.get("priority", "standard")

    # Start with WORKING state
    task = Task(
        status=TaskStatus(
            state=TaskState.WORKING,
            message=Message(
                role="agent",
                parts=[TextPart(text=f"Starting {depth} research on '{topic}'...")],
            ),
        ),
        history=[message],
    )

    # Simulate research time
    await asyncio.sleep(1.0)

    # Get research results
    research = _get_research(topic)

    # Build the report artifact
    report_lines = [
        f"📊 Research Report: {topic.title()}\n",
        f"{'=' * 50}\n",
        f"Summary:\n{research['summary']}\n",
        f"\nKey Findings:",
    ]
    for i, point in enumerate(research["key_points"], 1):
        report_lines.append(f"  {i}. {point}")

    report_lines.append(f"\nSources: {', '.join(research['sources'])}")

    task.status = TaskStatus(
        state=TaskState.COMPLETED,
        message=Message(
            role="agent",
            parts=[TextPart(text=f"Research complete on '{topic}'")],
        ),
    )
    task.artifacts = [
        TaskArtifact(
            name="research-report",
            description=f"Comprehensive research report on {topic}",
            parts=[
                TextPart(text="\n".join(report_lines)),
                DataPart(data={
                    "topic": topic,
                    "depth": depth,
                    "findings": research["key_points"],
                    "sources": research["sources"],
                }),
            ],
        )
    ]

    return task


async def handle_research_streaming(
    message: Message, task: Task, config: dict | None
) -> AsyncGenerator[StreamEvent, None]:
    """
    CONCEPT: Streaming a long-running research task
    
    Emits status updates as research progresses through phases,
    then streams the report in chunks.
    """
    user_text = ""
    for part in message.parts:
        if hasattr(part, "text") and (part.type == "text" or getattr(part, "text", None)):
            user_text += part.text

    topic = user_text.strip()
    for prefix in ["research ", "give me a report on ", "analyze ", "tell me about ",
                    "research on "]:
        if topic.lower().startswith(prefix):
            topic = topic[len(prefix):]
            break

    phases = [
        ("🔍 Searching knowledge bases...", 0.5),
        ("📚 Analyzing sources...", 0.8),
        ("📝 Compiling findings...", 0.6),
        ("✅ Generating report...", 0.4),
    ]

    # Stream status updates for each research phase
    for phase_text, delay in phases:
        await asyncio.sleep(delay)
        yield TaskStatusUpdateEvent(
            task_id=task.id,
            status=TaskStatus(
                state=TaskState.WORKING,
                message=Message(
                    role="agent",
                    parts=[TextPart(text=phase_text)],
                ),
            ),
        )

    # Get research data and stream as artifact chunks
    research = _get_research(topic)

    # Chunk 1: Summary
    yield TaskArtifactUpdateEvent(
        task_id=task.id,
        artifact=TaskArtifact(
            name="research-report",
            description=f"Research on {topic}",
            parts=[TextPart(text=f"📊 Report: {topic.title()}\n\n{research['summary']}\n")],
            last_chunk=False,
        ),
        last_chunk=False,
    )

    await asyncio.sleep(0.3)

    # Chunk 2: Key findings (appended to previous chunk)
    findings_text = "\nKey Findings:\n"
    for i, point in enumerate(research["key_points"], 1):
        findings_text += f"  {i}. {point}\n"

    yield TaskArtifactUpdateEvent(
        task_id=task.id,
        artifact=TaskArtifact(
            parts=[TextPart(text=findings_text)],
            last_chunk=False,
        ),
        append=True,  # CONCEPT: append to previous artifact chunk
        last_chunk=False,
    )

    await asyncio.sleep(0.3)

    # Chunk 3: Sources (final chunk)
    yield TaskArtifactUpdateEvent(
        task_id=task.id,
        artifact=TaskArtifact(
            parts=[
                TextPart(text=f"\nSources: {', '.join(research['sources'])}\n"),
                DataPart(data={
                    "topic": topic,
                    "findings": research["key_points"],
                    "sources": research["sources"],
                }),
            ],
            last_chunk=True,
        ),
        append=True,
        last_chunk=True,
    )

    # Final completion event
    yield TaskStatusUpdateEvent(
        task_id=task.id,
        status=TaskStatus(state=TaskState.COMPLETED),
        final=True,
    )


def create_server() -> A2ABaseServer:
    """Build and return the Research Agent's A2A server."""
    with open("agents/research_agent/agent_card.json") as f:
        card_data = json.load(f)

    card = AgentCard(**card_data)
    server = A2ABaseServer(
        agent_card=card,
        handle_message=handle_research_message,
        host="127.0.0.1",
        port=8003,
    )

    server._handle_streaming = handle_research_streaming
    return server


if __name__ == "__main__":
    server = create_server()
    print("🔬 Research Agent starting on http://127.0.0.1:8003")
    server.run()
