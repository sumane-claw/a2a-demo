"""
Example 01: Agent Discovery & Agent Cards

CONCEPT COVERED:
  - Agent Card: The JSON metadata document that describes an agent
  - Discovery: How clients find and understand agent capabilities
  - Agent Card schema: name, description, url, capabilities, skills, auth

Run this AFTER starting at least one agent server:
  python agents/weather_agent/agent.py     (port 8001)
  python agents/math_agent/agent.py        (port 8002)
  python agents/research_agent/agent.py    (port 8003)

Then: python examples/01_agent_card.py
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from agents.orchestrator.client import A2AClient, KNOWN_AGENTS

console = Console()


async def main():
    console.print(Panel(
        "[bold]📡 Example 01: Agent Discovery & Agent Cards[/]\n\n"
        "The first step in A2A is [bold]discovery[/]. Each agent publishes\n"
        "an [bold cyan]Agent Card[/] — a JSON document at [bold]/.well-known/agent.json[/]\n"
        "that describes what the agent can do.\n\n"
        "Think of it as a business card for AI agents.",
        border_style="blue",
    ))

    # ── Fetch Agent Cards ─────────────────────────────────────────────────

    console.print("\n[bold]1. Fetching Agent Cards from all known agents...[/]\n")

    for name, url in KNOWN_AGENTS.items():
        client = A2AClient(url)
        try:
            card = await client.discover()
            _display_agent_card(card)
        except Exception as e:
            console.print(f"  ❌ {name}: {e} (is the server running?)")

    # ── Deep dive into one card ───────────────────────────────────────────

    console.print("\n[bold]2. Deep dive: Weather Agent Card structure[/]\n")

    client = A2AClient(KNOWN_AGENTS["weather"])
    try:
        card = await client.discover()

        tree = Tree("📋 [bold cyan]Agent Card[/]")
        tree.add(f"[bold]name:[/] {card.name}")
        tree.add(f"[bold]description:[/] {card.description}")
        tree.add(f"[bold]url:[/] {card.url}")
        tree.add(f"[bold]version:[/] {card.version}")

        caps = tree.add("[bold]capabilities[/]")
        caps.add(f"streaming: {card.capabilities.streaming}")
        caps.add(f"pushNotifications: {card.capabilities.push_notifications}")
        caps.add(f"stateTransitionHistory: {card.capabilities.state_transition_history}")

        skills_branch = tree.add("[bold]skills[/]")
        for skill in card.skills:
            s = skills_branch.add(f"[green]{skill.name}[/] (id: {skill.id})")
            s.add(f"description: {skill.description}")
            s.add(f"tags: {', '.join(skill.tags)}")
            s.add(f"examples: {skill.examples[0] if skill.examples else 'none'}")

        tree.add(f"[bold]authentication:[/] {card.authentication}")
        tree.add(f"[bold]inputModes:[/] {card.default_input_modes}")
        tree.add(f"[bold]outputModes:[/] {card.default_output_modes}")

        console.print(tree)

    except Exception:
        console.print("[yellow]Weather agent not running. Start it first![/]")

    console.print("\n[dim]💡 Key takeaway: Agent Cards are the foundation of A2A discovery.\n"
                  "   Clients MUST fetch and parse the card before sending messages.\n"
                  "   The card tells you: what the agent does, how to reach it,\n"
                  "   what auth it needs, and what content types it supports.[/]")


def _display_agent_card(card):
    """Display an Agent Card summary in a table."""
    table = Table(title=f"🤖 {card.name}")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Description", card.description)
    table.add_row("URL", card.url)
    table.add_row("Version", card.version)
    table.add_row("Skills", ", ".join(s.name for s in card.skills))
    table.add_row("Streaming", "✅" if card.capabilities.streaming else "❌")
    table.add_row("Push Notifs", "✅" if card.capabilities.push_notifications else "❌")

    console.print(table)
    console.print()


if __name__ == "__main__":
    asyncio.run(main())
