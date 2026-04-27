"""
Example 04: Streaming via SSE

CONCEPT COVERED:
  - message/stream: Streaming variant of message/send
  - Server-Sent Events (SSE): transport mechanism
  - TaskStatusUpdateEvent: streaming status changes
  - TaskArtifactUpdateEvent: streaming artifact chunks
  - Artifact chunking: append=True for multi-chunk artifacts

Start the math agent first:
  python agents/math_agent/agent.py

Then: python examples/04_streaming.py
"""

import asyncio
import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.live import Live
from rich.text import Text

from agents.orchestrator.client import A2AClient, KNOWN_AGENTS

console = Console()


async def main():
    console.print(Panel(
        "[bold]🌊 Example 04: Streaming via SSE[/]\n\n"
        "For real-time updates, A2A supports [bold cyan]message/stream[/].\n"
        "This uses Server-Sent Events (SSE) to push updates as they happen.\n\n"
        "[bold]Stream events:[/]\n"
        "  • TaskStatusUpdateEvent — status changed\n"
        "  • TaskArtifactUpdateEvent — new artifact chunk available",
        border_style="cyan",
    ))

    client = A2AClient(KNOWN_AGENTS["math"])
    await client.discover()

    # ── Streaming with Math Agent ─────────────────────────────────────────

    console.print("\n[bold]1. Sending streaming request: 'Calculate 15 * 7 + 23'[/]\n")
    console.print("[dim]Watch the events arrive in real-time:[/]")

    events = await client.send_streaming_message("Calculate 15 * 7 + 23")

    for i, event in enumerate(events):
        event_type = "status" if "status" in event else "artifact"

        if event_type == "status":
            state = event.get("status", {}).get("state", "unknown")
            state_color = {"working": "yellow", "completed": "green"}.get(state, "white")
            msg_text = ""
            status = event.get("status", {})
            if status.get("message"):
                parts = status["message"].get("parts", [])
                for p in parts:
                    if p.get("type") == "text":
                        msg_text = p["text"]

            final_flag = " [bold](FINAL)[/]" if event.get("final") else ""
            console.print(
                f"  📡 Event {i+1}: [bold]TaskStatusUpdateEvent[/] → "
                f"[{state_color}]{state}[/{state_color}]{final_flag}"
            )
            if msg_text:
                console.print(f"     Message: {msg_text}")

        elif event_type == "artifact":
            artifact = event.get("artifact", {})
            parts = artifact.get("parts", [])
            append = event.get("append", False)
            last_chunk = event.get("lastChunk", True)

            text_content = ""
            for p in parts:
                if p.get("type") == "text":
                    text_content = p["text"]

            append_str = " [dim](appended)[/]" if append else ""
            chunk_str = " [dim](final chunk)[/]" if last_chunk else ""
            console.print(
                f"  📦 Event {i+1}: [bold]TaskArtifactUpdateEvent[/]{append_str}{chunk_str}"
            )
            console.print(f"     Content: {text_content}")

    # ── Streaming with Research Agent ─────────────────────────────────────

    console.print("\n[bold]2. Streaming a research task (longer, multi-phase)[/]\n")
    console.print("[dim]This shows phase updates and multi-chunk artifacts:[/]\n")

    research_client = A2AClient(KNOWN_AGENTS["research"])
    try:
        await research_client.discover()
        events2 = await research_client.send_streaming_message(
            "research renewable energy"
        )

        for i, event in enumerate(events2):
            if "status" in event:
                state = event["status"].get("state", "unknown")
                state_color = {"working": "yellow", "completed": "green"}.get(state, "white")
                msg = ""
                if event["status"].get("message"):
                    for p in event["status"]["message"].get("parts", []):
                        if p.get("type") == "text":
                            msg = p["text"]
                final_flag = " [bold](FINAL)[/]" if event.get("final") else ""
                console.print(
                    f"  📡 [{state_color}]{state}[/{state_color}] — {msg}{final_flag}"
                )

            elif "artifact" in event:
                artifact = event.get("artifact", {})
                parts = artifact.get("parts", [])
                append = " [dim](append)[/]" if event.get("append") else ""
                for p in parts:
                    if p.get("type") == "text":
                        console.print(f"  📦 Chunk{append}: {p['text'][:80]}...")
    except Exception:
        console.print("[yellow]Research agent not running. Start it to see multi-phase streaming.[/]")

    console.print("\n[dim]💡 Key takeaway: Streaming uses SSE to push events in real-time.\n"
                  "   Events are either status updates or artifact chunks.\n"
                  "   Use append=True to build large artifacts incrementally.\n"
                  "   The final event has final=True.[/]")


if __name__ == "__main__":
    asyncio.run(main())
