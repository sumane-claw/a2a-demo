"""
SDK-based Research Skill Handler with long-running tasks and push notifications.
"""

from __future__ import annotations

import asyncio

from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.request_context import RequestContext
from a2a.server.events.event_queue import EventQueue
from a2a import types as t


_RESEARCH_DB: dict[str, dict] = {
    "quantum computing": {
        "summary": "Quantum computing leverages quantum mechanical phenomena like superposition and entanglement.",
        "key_points": [
            "IBM, Google racing for quantum advantage",
            "Error correction is the biggest challenge",
            "Applications in cryptography, drug discovery, optimization",
        ],
        "sources": ["Nature Physics 2024", "IBM Research", "Google AI Quantum"],
    },
    "renewable energy": {
        "summary": "Renewable energy adoption is accelerating globally.",
        "key_points": [
            "Solar PV costs dropped 90% in a decade",
            "Green hydrogen for storage",
            "Grid modernization is critical",
        ],
        "sources": ["IEA Outlook", "Bloomberg NEF", "IRENA Reports"],
    },
}


def _get_research(topic: str) -> dict:
    topic_lower = topic.lower().strip()
    for key in _RESEARCH_DB:
        if key in topic_lower or topic_lower in key:
            return _RESEARCH_DB[key]
    return {
        "summary": f"Research on '{topic}' reveals a rapidly evolving field.",
        "key_points": [
            f"Growing interest in {topic}",
            "Several breakthroughs in recent years",
            "Regulatory frameworks evolving",
        ],
        "sources": [f"Academic Journal on {topic}", "Industry Reports 2024-2025"],
    }


class ResearchExecutor(AgentExecutor):
    """
    CONCEPT: Long-running task with push notifications.
    
    The SDK handles push notification delivery automatically
    if a PushNotificationSender is configured.
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        user_text = ""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if part.text:
                    user_text += part.text

        topic = user_text.strip()
        for prefix in ["research ", "give me a report on ", "analyze ",
                        "tell me about ", "research on "]:
            if topic.lower().startswith(prefix):
                topic = topic[len(prefix):]
                break

        # Publish WORKING status
        task = t.Task()
        task.id = context.task_id or "research-task"
        task.status.state = t.TaskState.TASK_STATE_WORKING
        await event_queue.enqueue(task)

        # Simulate research phases
        phases = [
            ("🔍 Searching knowledge bases...", 0.5),
            ("📚 Analyzing sources...", 0.8),
            ("📝 Compiling findings...", 0.6),
            ("✅ Generating report...", 0.4),
        ]
        for phase_text, delay in phases:
            await asyncio.sleep(delay)
            status_event = t.TaskStatusUpdateEvent()
            status_event.task_id = task.id
            status_event.status.state = t.TaskState.TASK_STATE_WORKING
            msg = status_event.status.message.CopyFrom(t.Message(role=t.Role.ROLE_AGENT))
            p = msg.parts.add()
            p.text = phase_text
            await event_queue.enqueue(status_event)

        # Get research and publish artifact
        research = _get_research(topic)
        report_lines = [
            f"📊 Research Report: {topic.title()}\n",
            f"Summary:\n{research['summary']}\n",
            "\nKey Findings:",
        ]
        for i, point in enumerate(research["key_points"], 1):
            report_lines.append(f"  {i}. {point}")
        report_lines.append(f"\nSources: {', '.join(research['sources'])}")

        # Artifact event
        artifact_event = t.TaskArtifactUpdateEvent()
        artifact_event.task_id = task.id
        art = artifact_event.artifact
        art.name = "research-report"
        art.description = f"Research on {topic}"
        text_p = art.parts.add()
        text_p.text = "\n".join(report_lines)
        art.last_chunk = True
        artifact_event.last_chunk = True
        await event_queue.enqueue(artifact_event)

        # Final completion
        status_event = t.TaskStatusUpdateEvent()
        status_event.task_id = task.id
        status_event.status.state = t.TaskState.TASK_STATE_COMPLETED
        status_event.final = True
        await event_queue.enqueue(status_event)

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        pass
