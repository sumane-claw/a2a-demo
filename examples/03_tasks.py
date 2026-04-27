"""
Example 03: Task Lifecycle & States

CONCEPT COVERED:
  - Task lifecycle: submitted → working → completed/failed/canceled/rejected
  - Task states: all 6 states defined in the A2A spec
  - Task polling: using tasks/get to check task status
  - Task history: using historyLength to control returned messages
  - Task cancellation: tasks/cancel
  - INPUT_REQUIRED state: human-in-the-loop

Start the research agent first:
  python agents/research_agent/agent.py

Then: python examples/03_tasks.py
"""

import asyncio
import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from agents.orchestrator.client import A2AClient, KNOWN_AGENTS
from shared.models import TaskState

console = Console()


async def main():
    console.print(Panel(
        "[bold]🔄 Example 03: Task Lifecycle & States[/]\n\n"
        "Tasks are the [bold cyan]fundamental unit of work[/] in A2A.\n"
        "They're stateful, have unique IDs, and progress through\n"
        "a defined lifecycle.\n\n"
        "[bold]States:[/]\n"
        "  submitted → working → completed\n"
        "                      → failed\n"
        "                      → canceled\n"
        "                      → rejected\n"
        "                      → input-required (human-in-the-loop)",
        border_style="magenta",
    ))

    client = A2AClient(KNOWN_AGENTS["research"])
    await client.discover()

    # ── Task State Diagram ────────────────────────────────────────────────

    console.print("\n[bold]1. Task State Machine[/]")
    console.print(
        "  ┌────────────┐     ┌────────────┐     ┌──────────────┐\n"
        "  │  submitted  │────▶│  working    │────▶│  completed   │\n"
        "  └────────────┘     └─────┬──────┘     └──────────────┘\n"
        "                           │\n"
        "                    ┌──────┼──────┐\n"
        "                    ▼      ▼      ▼\n"
        "              ┌──────┐ ┌──────┐ ┌──────────────┐\n"
        "              │failed│ │cancld│ │input-required│\n"
        "              └──────┘ └──────┘ └──────────────┘"
    )

    # ── Create a task ─────────────────────────────────────────────────────

    console.print("\n[bold]2. Creating a task (send message)[/]")
    console.print("  [dim]Sending: 'research quantum computing'[/]")

    task = await client.send_message("research quantum computing")

    console.print(f"\n  Task ID: {task.id}")
    console.print(f"  State:   [green]{task.status.state.value}[/]")

    # ── Poll the task ─────────────────────────────────────────────────────

    console.print("\n[bold]3. Polling task status (tasks/get)[/]")
    console.print("  [dim]CONCEPT: Clients poll tasks to check progress.[/]")

    for i in range(3):
        await asyncio.sleep(0.3)
        updated = await client.get_task(task.id)
        console.print(
            f"  Poll {i+1}: state=[green]{updated.status.state.value}[/]"
        )

    # ── Task history ──────────────────────────────────────────────────────

    console.print("\n[bold]4. Task History (historyLength)[/]")
    console.print("  [dim]CONCEPT: historyLength controls how many past messages to return.[/]")

    # Get with full history
    full = await client.get_task(task.id, history_length=100)
    hist_count = len(full.history) if full.history else 0
    console.print(f"  historyLength=100 → {hist_count} messages returned")

    # Get with limited history
    limited = await client.get_task(task.id, history_length=1)
    hist_count2 = len(limited.history) if limited.history else 0
    console.print(f"  historyLength=1   → {hist_count2} messages returned")

    # Get with no history
    no_hist = await client.get_task(task.id, history_length=0)
    console.print(f"  historyLength=0   → {len(no_hist.history) if no_hist.history else 0} messages returned")

    # ── List all tasks ────────────────────────────────────────────────────

    console.print("\n[bold]5. List all tasks (tasks/list)[/]")
    all_tasks = await client.list_tasks()
    console.print(f"  Total tasks on agent: {len(all_tasks)}")
    for t in all_tasks:
        console.print(f"    {t.id[:8]}... → {t.status.state.value}")

    # ── Inspect final task state ──────────────────────────────────────────

    console.print("\n[bold]6. Final task state[/]")
    final = await client.get_task(task.id)

    tree = Tree(f"📋 Task [dim]{task.id[:12]}...[/]")
    tree.add(f"[bold]state:[/] [green]{final.status.state.value}[/]")
    tree.add(f"[bold]timestamp:[/] {final.status.timestamp}")

    if final.artifacts:
        art_branch = tree.add(f"[bold]artifacts[/] ({len(final.artifacts)})")
        for art in final.artifacts:
            art_branch.add(f"[bold]{art.name}[/]: {art.description}")

    console.print(tree)

    # ── State reference ───────────────────────────────────────────────────

    console.print("\n[bold]State Reference:[/]")
    table = Table()
    table.add_column("State", style="bold")
    table.add_column("Description")
    table.add_column("Terminal?")

    for state in TaskState:
        desc = {
            TaskState.SUBMITTED: "Task received, not yet processing",
            TaskState.WORKING: "Agent is actively processing",
            TaskState.COMPLETED: "Task finished successfully",
            TaskState.FAILED: "Task encountered an error",
            TaskState.CANCELED: "Task was canceled by client",
            TaskState.REJECTED: "Agent refused the task",
            TaskState.INPUT_REQUIRED: "Agent needs more input (human-in-the-loop)",
        }[state]
        terminal = "Yes" if state in (
            TaskState.COMPLETED, TaskState.FAILED,
            TaskState.CANCELED, TaskState.REJECTED
        ) else "No"
        table.add_row(state.value, desc, terminal)

    console.print(table)

    console.print("\n[dim]💡 Key takeaway: Tasks are stateful and trackable. Use tasks/get\n"
                  "   for polling and historyLength to control response size. Terminal\n"
                  "   states (completed, failed, canceled, rejected) are final.[/]")


if __name__ == "__main__":
    asyncio.run(main())
