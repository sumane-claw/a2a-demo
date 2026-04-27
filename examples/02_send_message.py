"""
Example 02: Send Message (Synchronous)

CONCEPT COVERED:
  - message/send: The primary A2A operation
  - Message structure: role + parts (TextPart, DataPart, FilePart)
  - Task response: the fundamental unit of work
  - Part types: text, data, file

Start the weather agent first:
  python agents/weather_agent/agent.py

Then: python examples/02_send_message.py
"""

import asyncio
import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.tree import Tree

from agents.orchestrator.client import A2AClient, KNOWN_AGENTS
from shared.models import TaskState

console = Console()


async def main():
    console.print(Panel(
        "[bold]📨 Example 02: Send Message (Synchronous)[/]\n\n"
        "The [bold cyan]message/send[/] operation is the primary way to\n"
        "interact with an A2A agent. You send a Message (role + parts)\n"
        "and get back a Task with the result.\n\n"
        "Messages contain [bold]Parts[/] — the smallest content unit.\n"
        "Parts can be: text, file references, or structured JSON data.",
        border_style="green",
    ))

    client = A2AClient(KNOWN_AGENTS["weather"])

    # ── Step 1: Discover ──────────────────────────────────────────────────
    console.print("\n[bold]Step 1: Discover the agent[/]")
    card = await client.discover()
    console.print(f"  Found: {card.name} — {card.description}")

    # ── Step 2: Send a text message ───────────────────────────────────────
    console.print("\n[bold]Step 2: Send a message[/]")
    console.print("  [dim]Sending: 'weather in Colombo'[/]")

    # CONCEPT: The Message structure
    # A Message has:
    #   - role: "user" or "agent"
    #   - parts: list of Part objects (TextPart, DataPart, FilePart)
    #   - optional: messageId, contextId, referenceTaskIds
    task = await client.send_message("weather in Colombo")

    # ── Step 3: Inspect the Task ──────────────────────────────────────────
    console.print("\n[bold]Step 3: Inspect the response Task[/]")

    tree = Tree("📋 [bold cyan]Task Response[/]")
    tree.add(f"[bold]id:[/] {task.id}")
    tree.add(f"[bold]status.state:[/] [green]{task.status.state.value}[/]")
    tree.add(f"[bold]status.timestamp:[/] {task.status.timestamp}")

    if task.artifacts:
        artifacts_branch = tree.add(f"[bold]artifacts[/] ({len(task.artifacts)})")
        for artifact in task.artifacts:
            art = artifacts_branch.add(f"[bold]{artifact.name}[/]")
            art.add(f"description: {artifact.description}")
            for part in artifact.parts:
                if hasattr(part, "text") and part.type == "text":
                    art.add(f"[bold]TextPart:[/]\n{part.text}")
                elif hasattr(part, "data") and part.type == "data":
                    art.add(f"[bold]DataPart:[/] {json.dumps(part.data, indent=2)}")

    console.print(tree)

    # ── Step 4: Show the Part types ───────────────────────────────────────
    console.print("\n[bold]Step 4: Understanding Part types[/]")
    console.print(Panel(
        "[bold]TextPart[/]     → Plain text content\n"
        "  {\"type\": \"text\", \"text\": \"Hello world\"}\n\n"
        "[bold]DataPart[/]     → Structured JSON data\n"
        "  {\"type\": \"data\", \"data\": {\"key\": \"value\"}}\n\n"
        "[bold]FilePart[/]     → File reference (URL or base64 bytes)\n"
        "  {\"type\": \"file\", \"file\": {\"uri\": \"https://...\"}}\n\n"
        "[dim]A single Message can contain multiple Parts of different types.[/]",
        title="Part Types in A2A",
        border_style="yellow",
    ))

    # ── Step 5: Send another message ──────────────────────────────────────
    console.print("\n[bold]Step 5: Send a different query[/]")
    task2 = await client.send_message("weather in Tokyo")
    if task2.artifacts:
        for part in task2.artifacts[0].parts:
            if hasattr(part, "text") and part.type == "text":
                console.print(f"\n  {part.text}")

    console.print("\n[dim]💡 Key takeaway: message/send is synchronous — you send a Message,\n"
                  "   get back a Task. The task contains Artifacts with Parts.\n"
                  "   Parts are the universal content container in A2A.[/]")


if __name__ == "__main__":
    asyncio.run(main())
