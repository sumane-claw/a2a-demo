"""
Example 06: Multi-Agent Orchestration

CONCEPT COVERED:
  - Agent discovery: finding multiple agents via Agent Cards
  - Capability-based routing: matching queries to the right agent
  - Sequential delegation: sending queries one at a time
  - Parallel delegation: sending queries concurrently with asyncio.gather
  - Combining results from multiple agents

Start ALL agents first:
  python agents/weather_agent/agent.py     (port 8001)
  python agents/math_agent/agent.py        (port 8002)
  python agents/research_agent/agent.py    (port 8003)

Then: python examples/06_multi_agent.py
"""

import asyncio
import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from agents.orchestrator.client import Orchestrator

console = Console()


async def main():
    console.print(Panel(
        "[bold]🎭 Example 06: Multi-Agent Orchestration[/]\n\n"
        "This is where A2A shines — an [bold cyan]orchestrator[/] discovers\n"
        "multiple agents, understands their capabilities, and routes\n"
        "queries to the right one.\n\n"
        "[bold]Flow:[/]\n"
        "  1. Discover all agents (fetch Agent Cards)\n"
        "  2. Route query based on capability matching\n"
        "  3. Delegate to the best agent\n"
        "  4. Optionally combine results from multiple agents",
        border_style="red",
    ))

    orchestrator = Orchestrator()

    # ── Step 1: Discover all agents ───────────────────────────────────────

    console.print("\n[bold]Step 1: Discover all agents[/]\n")
    cards = await orchestrator.discover_all()
    orchestrator.print_discovery_table()

    # ── Step 2: Sequential delegation ─────────────────────────────────────

    console.print("\n[bold]Step 2: Sequential delegation (one query at a time)[/]")

    queries = [
        "weather in Colombo",
        "Calculate 42 * 17 + 5",
        "research quantum computing",
    ]

    for query in queries:
        console.print(f"\n  [bold]Query:[/] {query}")
        try:
            task = await orchestrator.delegate(query)
            console.print(f"  [green]✅ Task completed:[/] state={task.status.state.value}")
            if task.artifacts:
                for art in task.artifacts:
                    for part in art.parts:
                        if hasattr(part, "text") and part.type == "text":
                            for line in part.text.split("\n")[:4]:
                                console.print(f"     {line}")
                            if part.text.count("\n") > 4:
                                console.print(f"     ... ({part.text.count(chr(10)) - 4} more lines)")
        except Exception as e:
            console.print(f"  [red]❌ Error: {e}[/]")

    # ── Step 3: Parallel delegation ───────────────────────────────────────

    console.print("\n\n[bold]Step 3: Parallel delegation (all at once with asyncio.gather)[/]")
    console.print("  [dim]Sending 3 queries concurrently to different agents...[/]\n")

    parallel_queries = [
        "weather in Sydney",
        "Calculate sqrt(144)",
        "research renewable energy",
    ]

    results = await orchestrator.multi_agent_query(parallel_queries)

    table = Table(title="Parallel Results")
    table.add_column("Agent", style="bold cyan")
    table.add_column("Query", style="green")
    table.add_column("State")
    table.add_column("Artifacts")

    for query, (agent_name, task) in zip(parallel_queries, results):
        art_count = len(task.artifacts) if task.artifacts else 0
        table.add_row(agent_name, query[:30], task.status.state.value, str(art_count))

    console.print(table)

    # ── Architecture diagram ──────────────────────────────────────────────

    console.print("\n[bold]Architecture:[/]")
    console.print(
        "\n"
        "  ┌──────────────────────────────────────────────┐\n"
        "  │              Orchestrator (Client)             │\n"
        "  │  ┌─────────┐  ┌──────────┐  ┌──────────────┐ │\n"
        "  │  │ Discover │  │  Route   │  │   Delegate   │ │\n"
        "  │  │  Cards   │  │ Queries  │  │  & Aggregate │ │\n"
        "  │  └─────────┘  └──────────┘  └──────┬───────┘ │\n"
        "  └─────────────────────────────────────┼─────────┘\n"
        "                    ┌───────────────────┼───────────────┐\n"
        "                    │                   │               │\n"
        "              ┌─────▼─────┐     ┌───────▼─────┐  ┌─────▼─────┐\n"
        "              │  Weather  │     │    Math     │  │ Research  │\n"
        "              │  :8001    │     │   :8002     │  │  :8003    │\n"
        "              └───────────┘     └─────────────┘  └───────────┘\n"
    )

    console.print("\n[dim]💡 Key takeaway: A2A enables true multi-agent systems.\n"
                  "   An orchestrator discovers agents via Agent Cards, matches\n"
                  "   queries to capabilities, and delegates. Multiple agents\n"
                  "   can work in parallel on different parts of a problem.[/]")


if __name__ == "__main__":
    asyncio.run(main())
