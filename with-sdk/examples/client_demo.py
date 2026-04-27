"""
Example: SDK Client — Discovery & Messaging.

Demonstrates the official a2a-sdk client API:
  - create_client(): auto-discovers agent card and creates a client
  - client.send_message(): sends a message and gets a response
  - client.get_task(): polls task status
  - client.list_tasks(): lists all tasks
  - client.subscribe(): streaming via SSE

Compare with examples/01_agent_card.py and 02_send_message.py on master.

Start an SDK agent first:
  python -m with-sdk.agents.weather_server

Then: python -m with-sdk.examples.client_demo
"""

from __future__ import annotations

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from rich.console import Console
from rich.panel import Panel
from rich.tree import Tree

from a2a.client import create_client
from a2a import types as t

console = Console()


async def main():
    console.print(Panel(
        "[bold]📡 A2A SDK Client Demo[/]\n\n"
        "Uses the official [bold cyan]a2a-sdk[/] client API.\n"
        "Compare with examples/01-02 on master branch to see\n"
        "how much the SDK abstracts away.",
        border_style="bright_green",
    ))

    # ── CONCEPT: Client Creation & Discovery ──────────────────────────────

    console.print("\n[bold]1. Client Creation (auto-discovers Agent Card)[/]")
    console.print("  [dim]create_client() fetches the Agent Card automatically[/]\n")

    # CONCEPT: create_client() does everything for you
    # On master branch, we manually fetch /.well-known/agent.json, parse it,
    # and build a client. Here, one function call does it all.
    client = await create_client("http://127.0.0.1:8001")

    console.print("  ✅ Client created — Agent Card fetched automatically")

    # ── CONCEPT: Send Message ─────────────────────────────────────────────

    console.print("\n[bold]2. Send a Message[/]")
    console.print("  [dim]Building a protobuf Message and sending it...[/]\n")

    # CONCEPT: Messages are protobuf objects in the SDK
    # On master, we use Pydantic models. Here, it's protobuf.
    msg = t.Message(role=t.Role.ROLE_USER)
    part = msg.parts.add()
    part.text = "weather in Colombo"

    req = t.SendMessageRequest(message=msg)

    # CONCEPT: send_message returns an AsyncIterator of StreamResponse
    # This is because the SDK unifies sync and streaming behind one API
    responses = []
    async for response in client.send_message(req):
        responses.append(response)
        if response.HasField("task"):
            task = response.task
            console.print(f"  📋 Task: id={task.id}, state={task.status.state}")
            # Check for artifacts
            for artifact in task.artifacts:
                for p in artifact.parts:
                    if p.text:
                        console.print(f"  🌤️  {p.text}")
        elif response.HasField("message"):
            console.print(f"  💬 Direct message response")
            for p in response.message.parts:
                if p.text:
                    console.print(f"  🌤️  {p.text}")

    # ── CONCEPT: List Tasks ───────────────────────────────────────────────

    console.print("\n[bold]3. List Tasks[/]")
    list_req = t.ListTasksRequest()
    list_resp = await client.list_tasks(list_req)
    console.print(f"  Total tasks: {len(list_resp.tasks)}")
    for task in list_resp.tasks:
        console.print(f"    {task.id[:12]}... → state={task.status.state}")

    # ── Comparison ────────────────────────────────────────────────────────

    console.print(Panel(
        "[bold]SDK vs Manual — Key Differences[/]\n\n"
        "[bold cyan]Manual (master branch):[/]\n"
        "  • Pydantic models for data structures\n"
        "  • Manual JSON-RPC dispatch\n"
        "  • Manual task store (dict)\n"
        "  • Manual SSE handling\n"
        "  • ~300 lines of protocol code\n\n"
        "[bold green]SDK (this branch):[/]\n"
        "  • Protobuf objects for data structures\n"
        "  • SDK handles JSON-RPC automatically\n"
        "  • SDK provides InMemoryTaskStore\n"
        "  • SDK handles SSE streaming\n"
        "  • ~50 lines of setup code\n\n"
        "[dim]Use the manual version to learn, SDK for production.[/]",
        border_style="yellow",
    ))

    await client.close()


if __name__ == "__main__":
    asyncio.run(main())
