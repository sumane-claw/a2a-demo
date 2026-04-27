"""
Example: SDK Multi-Agent Orchestrator.

Demonstrates using the SDK client to interact with multiple agents:
  - create_client() for each agent (auto-discovery)
  - Parallel delegation with asyncio.gather
  - Capability-based routing

Compare with examples/06_multi_agent.py on master branch.

Start all SDK agents first:
  python -m with-sdk.agents.weather_server &
  python -m with-sdk.agents.math_server &
  python -m with-sdk.agents.research_server &

Then: python -m with-sdk.examples.orchestrator_demo
"""

from __future__ import annotations

import asyncio
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from a2a.client import create_client, Client
from a2a import types as t

console = Console()

AGENT_URLS = {
    "weather": "http://127.0.0.1:8001",
    "math": "http://127.0.0.1:8002",
    "research": "http://127.0.0.1:8003",
}


def route_query(query: str) -> str | None:
    """Simple keyword-based routing."""
    q = query.lower()
    scores = {
        "weather": sum(1 for kw in ["weather", "temperature", "forecast", "rain"] if kw in q),
        "math": sum(1 for kw in ["calculate", "evaluate", "math", "compute", "solve"] if kw in q)
                + (1 if re.search(r"\d\s*[\+\-\*/]", q) else 0),
        "research": sum(1 for kw in ["research", "report", "analyze", "tell me about"] if kw in q),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else None


async def query_agent(client: Client, text: str) -> str:
    """Send a message to an agent and collect the response."""
    msg = t.Message(role=t.Role.ROLE_USER)
    part = msg.parts.add()
    part.text = text
    req = t.SendMessageRequest(message=msg)

    result_parts = []
    async for response in client.send_message(req):
        if response.HasField("task"):
            for artifact in response.task.artifacts:
                for p in artifact.parts:
                    if p.text:
                        result_parts.append(p.text)
        elif response.HasField("message"):
            for p in response.message.parts:
                if p.text:
                    result_parts.append(p.text)

    return "\n".join(result_parts) if result_parts else "(no response)"


async def main():
    console.print(Panel(
        "[bold]🎭 SDK Multi-Agent Orchestrator[/]\n\n"
        "Same orchestration pattern as examples/06 on master,\n"
        "but using the official a2a-sdk client.",
        border_style="bright_red",
    ))

    # ── Discover all agents ───────────────────────────────────────────────

    console.print("\n[bold]1. Discovering agents via SDK...[/]\n")
    clients: dict[str, Client] = {}

    for name, url in AGENT_URLS.items():
        try:
            client = await create_client(url)
            clients[name] = client
            console.print(f"  ✅ {name}: connected")
        except Exception as e:
            console.print(f"  ❌ {name}: {e}")

    if not clients:
        console.print("[red]No agents found! Start them first.[/]")
        return

    # ── Sequential queries ────────────────────────────────────────────────

    console.print("\n[bold]2. Sequential queries[/]")

    queries = [
        "weather in Tokyo",
        "Calculate 42 * 17",
        "research quantum computing",
    ]

    for query in queries:
        agent_name = route_query(query)
        if agent_name and agent_name in clients:
            console.print(f"\n  [bold]Query:[/] {query} → [cyan]{agent_name}[/]")
            try:
                result = await query_agent(clients[agent_name], query)
                for line in result.split("\n")[:5]:
                    console.print(f"    {line}")
            except Exception as e:
                console.print(f"    [red]Error: {e}[/]")
        else:
            console.print(f"\n  [yellow]No agent found for: {query}[/]")

    # ── Parallel queries ──────────────────────────────────────────────────

    console.print("\n\n[bold]3. Parallel queries (asyncio.gather)[/]")

    parallel_queries = [
        "weather in Sydney",
        "Calculate sqrt(144)",
        "research renewable energy",
    ]

    async def _dispatch(q: str) -> tuple[str, str, str]:
        agent_name = route_query(q)
        if agent_name and agent_name in clients:
            result = await query_agent(clients[agent_name], q)
            return (q, agent_name, result[:100])
        return (q, "none", "(no agent)")

    results = await asyncio.gather(*[_dispatch(q) for q in parallel_queries])

    table = Table(title="Parallel Results")
    table.add_column("Query", style="green")
    table.add_column("Agent", style="cyan")
    table.add_column="Response (truncated)"
    for query, agent, result in results:
        table.add_row(query[:30], agent, result[:60])

    console.print(table)

    # Cleanup
    for client in clients.values():
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
