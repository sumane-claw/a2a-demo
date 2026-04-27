"""
Example 08: Extensions

CONCEPT COVERED:
  - Extensions: custom protocol extensions beyond the core spec
  - Extension discovery: extensions listed in Agent Card
  - Extension negotiation: client and agent agree on extensions
  - Custom extension data in messages and task metadata

Extensions let agents offer functionality beyond the standard A2A spec.
Think of them like HTTP headers — a standard base with room for custom ones.

Start the research agent first:
  python agents/research_agent/agent.py

Then: python examples/08_extensions.py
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

console = Console()


async def main():
    console.print(Panel(
        "[bold]🔧 Example 08: Extensions[/]\n\n"
        "Extensions let agents provide [bold cyan]custom functionality[/]\n"
        "beyond the core A2A specification.\n\n"
        "[bold]How they work:[/]\n"
        "  1. Agent lists supported extensions in its Agent Card\n"
        "  2. Client reads the card and decides what to use\n"
        "  3. Client includes extension config in the request\n"
        "  4. Agent processes the extension data\n\n"
        "[bold]Example extension:[/]\n"
        "  'research-priority' — controls research depth: 'quick' or 'deep'",
        border_style="bright_blue",
    ))

    client = A2AClient(KNOWN_AGENTS["research"])

    # ── Step 1: Discover extensions ───────────────────────────────────────

    console.print("\n[bold]Step 1: Check Agent Card for extensions[/]")
    card = await client.discover()

    tree = Tree("📋 [bold cyan]Agent Card — Extensions[/]")
    tree.add(f"[bold]name:[/] {card.name}")

    if card.extensions:
        ext_branch = tree.add(f"[bold]extensions[/] ({len(card.extensions)})")
        for ext in card.extensions:
            e = ext_branch.add(f"[green]{ext.get('name', 'unknown')}[/]")
            e.add(f"uri: {ext.get('uri', 'N/A')}")
            e.add(f"description: {ext.get('description', 'N/A')}")
        console.print(tree)
    else:
        console.print("  [yellow]No extensions declared in Agent Card.[/]")
        return

    # ── Step 2: Use extension in a request ────────────────────────────────

    console.print("\n[bold]Step 2: Send a request WITH extension config[/]")
    console.print("  [dim]Using 'research-priority: deep' extension[/]\n")

    # CONCEPT: Extension data goes in the configuration parameter
    # The client reads the Agent Card, finds supported extensions,
    # and includes relevant config in the request.
    task_with_ext = await client._rpc("message/send", {
        "message": {
            "role": "user",
            "parts": [{"type": "text", "text": "research quantum computing"}],
        },
        "configuration": {
            "extensions": [
                {
                    "uri": "https://example.com/a2a/extensions/research-priority",
                    "priority": "deep",
                }
            ],
        },
    })

    task_obj = task_with_ext  # raw dict from RPC
    console.print(f"  Task ID: {task_obj.get('id', '?')[:12]}...")
    console.print(f"  State: {task_obj.get('status', {}).get('state', '?')}")

    if task_obj.get("artifacts"):
        for art in task_obj["artifacts"]:
            for part in art.get("parts", []):
                if part.get("type") == "text":
                    console.print(f"\n  [green]Result:[/]")
                    for line in part["text"].split("\n")[:6]:
                        console.print(f"    {line}")

    # ── Step 3: Compare with no extension ─────────────────────────────────

    console.print("\n[bold]Step 3: Compare — same query WITHOUT extension[/]\n")

    task_no_ext = await client._rpc("message/send", {
        "message": {
            "role": "user",
            "parts": [{"type": "text", "text": "research quantum computing"}],
        },
    })

    if task_no_ext.get("artifacts"):
        for art in task_no_ext["artifacts"]:
            for part in art.get("parts", []):
                if part.get("type") == "data":
                    depth = part.get("data", {}).get("depth", "unknown")
                    console.print(f"  Depth used: [cyan]{depth}[/]")

    # ── Extension negotiation pattern ─────────────────────────────────────

    console.print("\n[bold]Extension Negotiation Pattern:[/]")
    console.print(Panel(
        "[bold]1. Client fetches Agent Card[/]\n"
        "   → Sees supported extensions\n\n"
        "[bold]2. Client checks if it understands the extension URI[/]\n"
        "   → If yes, include extension config in request\n"
        "   → If no, proceed without (graceful degradation)\n\n"
        "[bold]3. Agent processes extension data[/]\n"
        "   → Adjusts behavior based on extension params\n\n"
        "[bold]4. Extension data in Task metadata[/]\n"
        "   → Agent can include extension results in task.metadata\n\n"
        "[dim]Extensions are OPTIONAL. Both sides must handle absence gracefully.[/]",
        title="Extension Flow",
        border_style="bright_blue",
    ))

    console.print("\n[dim]💡 Key takeaway: Extensions let you add custom behavior on top\n"
                  "   of the standard protocol. They're discovered via Agent Cards,\n"
                  "   negotiated per-request, and processed optionally. This is how\n"
                  "   A2A stays simple while remaining extensible.[/]")


if __name__ == "__main__":
    asyncio.run(main())
