"""
Example 07: Push Notifications via Webhooks

CONCEPT COVERED:
  - Push notifications: async updates delivered to a client webhook
  - PushNotificationConfig: specifying where notifications go
  - Webhook receiver: a simple HTTP server that receives push notifications
  - Long-running task patterns: fire-and-forget + webhook callback

Start the research agent first:
  python agents/research_agent/agent.py

Then: python examples/07_push_notifications.py
"""

import asyncio
import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from fastapi import FastAPI, Request
from uvicorn import Config, Server

from agents.orchestrator.client import A2AClient, KNOWN_AGENTS

console = Console()

# Store received notifications for display
received_notifications: list[dict] = []


async def main():
    console.print(Panel(
        "[bold]🔔 Example 07: Push Notifications via Webhooks[/]\n\n"
        "For long-running tasks, A2A supports [bold cyan]push notifications[/].\n"
        "The client provides a webhook URL, and the agent POSTs updates\n"
        "there as the task progresses.\n\n"
        "[bold]Flow:[/]\n"
        "  1. Client starts a webhook receiver\n"
        "  2. Client sends message with pushNotificationConfig\n"
        "  3. Agent processes and POSTs updates to the webhook\n"
        "  4. Client receives notifications asynchronously",
        border_style="bright_magenta",
    ))

    # ── Step 1: Start webhook receiver ────────────────────────────────────

    console.print("\n[bold]Step 1: Start webhook receiver on port 9999[/]")

    webhook_app = FastAPI(title="Push Notification Receiver")

    @webhook_app.post("/webhook")
    async def receive_notification(request: Request):
        """
        CONCEPT: Webhook endpoint
        
        The agent POSTs task updates here. The payload includes:
          - task_id: which task the update is for
          - status: the new task status
        """
        body = await request.json()
        received_notifications.append(body)
        console.print(f"\n  🔔 [bold yellow]Push notification received![/]")
        console.print(f"     Task: {body.get('task_id', 'unknown')[:12]}...")
        console.print(f"     State: {body.get('status', {}).get('state', 'unknown')}")
        return {"status": "ok"}

    # Run webhook server in background
    config = Config(webhook_app, host="127.0.0.1", port=9999, log_level="error")
    server = Server(config)

    asyncio.create_task(server.serve())
    await asyncio.sleep(0.5)  # Let server start
    console.print("  ✅ Webhook receiver running on http://127.0.0.1:9999/webhook")

    # ── Step 2: Send message with push notification config ────────────────

    console.print("\n[bold]Step 2: Send message with push notification config[/]")
    console.print("  [dim]Including pushNotificationConfig in the request...[/]\n")

    client = A2AClient(KNOWN_AGENTS["research"])
    await client.discover()

    task = await client.send_message(
        "research quantum computing",
        push_url="http://127.0.0.1:9999/webhook",
    )

    console.print(f"  Task created: {task.id[:12]}...")
    console.print(f"  State: {task.status.state.value}")
    console.print(f"  Push URL: http://127.0.0.1:9999/webhook")

    # ── Step 3: Wait for notifications ────────────────────────────────────

    console.print("\n[bold]Step 3: Waiting for push notifications...[/]")
    console.print("  [dim](Notifications arrive asynchronously)[/]")

    # Wait a bit for any push notifications to arrive
    await asyncio.sleep(2.0)

    # ── Step 4: Show received notifications ───────────────────────────────

    console.print("\n[bold]Step 4: Received notifications[/]")

    if received_notifications:
        table = Table(title="📬 Received Push Notifications")
        table.add_column("#", style="bold")
        table.add_column("Task ID")
        table.add_column("State")
        table.add_column("Timestamp")

        for i, notif in enumerate(received_notifications, 1):
            status = notif.get("status", {})
            table.add_row(
                str(i),
                notif.get("task_id", "?")[:12] + "...",
                status.get("state", "?"),
                status.get("timestamp", "?"),
            )
        console.print(table)
    else:
        console.print("  [dim]No push notifications received (agent may not support them).[/]")

    # ── Diagram ───────────────────────────────────────────────────────────

    console.print("\n[bold]Push Notification Flow:[/]")
    console.print(
        "\n"
        "  Client                                        Agent\n"
        "  ──────                                        ─────\n"
        "    │                                              │\n"
        "    │  message/send                                │\n"
        "    │  + pushNotificationConfig: {url: webhook}    │\n"
        "    │─────────────────────────────────────────────▶│\n"
        "    │                                              │\n"
        "    │  ◀── Task (submitted) ───────────────────────│\n"
        "    │                                              │\n"
        "    │                 ┌──── processing ────┐       │\n"
        "    │                 │  (agent works)     │       │\n"
        "    │                 └────────────────────┘       │\n"
        "    │                                              │\n"
        "    │  ◀── HTTP POST /webhook (status update) ─────│\n"
        "    │                                              │\n"
        "    │  ◀── HTTP POST /webhook (completed) ─────────│\n"
        "    │                                              │\n"
    )

    # Cleanup
    server.should_exit = True

    console.print("\n[dim]💡 Key takeaway: Push notifications decouple the client from\n"
                  "   long-running tasks. The client provides a webhook URL, and the\n"
                  "   agent POSTs updates there. No polling needed.[/]")


if __name__ == "__main__":
    asyncio.run(main())
