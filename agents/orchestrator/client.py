"""
A2A Client / Orchestrator — discovers and delegates to remote agents.

Demonstrates:
  - Agent Discovery (fetching Agent Cards)
  - Sending messages to remote agents
  - Task polling (GetTask)
  - Streaming consumption (SSE)
  - Multi-agent orchestration (sequential + parallel)
  - Capability-based routing
  - Push notification webhook receiver
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import httpx
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

from shared.models import (
    AgentCard,
    AgentSkill,
    Message,
    Part,
    Task,
    TextPart,
    DataPart,
    TaskState,
)

console = Console()

# Known agent endpoints (in production, these would come from a registry)
KNOWN_AGENTS = {
    "weather": "http://127.0.0.1:8001",
    "math": "http://127.0.0.1:8002",
    "research": "http://127.0.0.1:8003",
}


class A2AClient:
    """
    A client for interacting with A2A-compliant agents.
    
    This implements the client side of the A2A protocol:
      - Fetching Agent Cards (discovery)
      - Sending messages (message/send)
      - Consuming streams (message/stream)
      - Polling tasks (tasks/get)
    """

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self._agent_card: AgentCard | None = None
        self._rpc_id = 0

    # ── Agent Discovery ───────────────────────────────────────────────────

    async def discover(self) -> AgentCard:
        """
        CONCEPT: Agent Discovery
        
        Fetch the agent's Agent Card from its well-known endpoint.
        This tells us what the agent can do, how to talk to it,
        and what authentication it needs.
        """
        url = f"{self.base_url}/.well-known/agent.json"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url)
            resp.raise_for_status()
            self._agent_card = AgentCard(**resp.json())
            return self._agent_card

    @property
    def card(self) -> AgentCard:
        """Get the cached Agent Card (must call discover() first)."""
        if self._agent_card is None:
            raise RuntimeError("Call discover() first")
        return self._agent_card

    # ── JSON-RPC helper ───────────────────────────────────────────────────

    async def _rpc(self, method: str, params: dict[str, Any]) -> dict:
        """Send a JSON-RPC 2.0 request to the agent."""
        self._rpc_id += 1
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": self._rpc_id,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.base_url}/", json=payload)
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                raise Exception(f"RPC error: {data['error']}")
            return data.get("result", {})

    # ── message/send ──────────────────────────────────────────────────────

    async def send_message(
        self,
        text: str,
        context_id: str | None = None,
        push_url: str | None = None,
    ) -> Task:
        """
        CONCEPT: Send Message (Synchronous)
        
        Send a message to the agent and get back a Task.
        The task tracks the processing of the request.
        """
        message = {
            "role": "user",
            "parts": [{"type": "text", "text": text}],
        }
        if context_id:
            message["contextId"] = context_id

        params: dict[str, Any] = {"message": message}
        if push_url:
            params["configuration"] = {
                "pushNotificationConfig": {"url": push_url}
            }

        result = await self._rpc("message/send", params)
        return Task(**result)

    # ── message/stream ────────────────────────────────────────────────────

    async def send_streaming_message(
        self, text: str, context_id: str | None = None
    ) -> list[dict]:
        """
        CONCEPT: Streaming via SSE
        
        Send a message and consume the streaming response.
        Yields TaskStatusUpdateEvent and TaskArtifactUpdateEvent objects.
        """
        message = {
            "role": "user",
            "parts": [{"type": "text", "text": text}],
        }
        if context_id:
            message["contextId"] = context_id

        payload = {
            "jsonrpc": "2.0",
            "method": "message/stream",
            "params": {"message": message},
            "id": self._rpc_id + 1,
        }
        self._rpc_id += 1

        events = []
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST", f"{self.base_url}/", json=payload
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data:"):
                        data_str = line[len("data:"):].strip()
                        if data_str:
                            event = json.loads(data_str)
                            events.append(event)

        return events

    # ── tasks/get ─────────────────────────────────────────────────────────

    async def get_task(
        self, task_id: str, history_length: int | None = None
    ) -> Task:
        """
        CONCEPT: Task Polling
        
        Get the current state of a task. Use history_length to control
        how many past messages are returned.
        """
        params: dict[str, Any] = {"id": task_id}
        if history_length is not None:
            params["historyLength"] = history_length

        result = await self._rpc("tasks/get", params)
        if "error" in result:
            raise Exception(result["error"])
        return Task(**result)

    # ── tasks/list ────────────────────────────────────────────────────────

    async def list_tasks(self, context_id: str | None = None) -> list[Task]:
        """List all tasks on this agent."""
        params: dict[str, Any] = {}
        if context_id:
            params["contextId"] = context_id

        result = await self._rpc("tasks/list", params)
        return [Task(**t) for t in result.get("tasks", [])]

    # ── tasks/cancel ──────────────────────────────────────────────────────

    async def cancel_task(self, task_id: str) -> Task:
        """
        CONCEPT: Task Cancellation
        
        Cancel an in-progress task.
        """
        result = await self._rpc("tasks/cancel", {"id": task_id})
        if "error" in result:
            raise Exception(result["error"])
        return Task(**result)


# ── Orchestrator ──────────────────────────────────────────────────────────────


class Orchestrator:
    """
    CONCEPT: Multi-Agent Orchestration
    
    Discovers multiple agents, then routes queries to the right agent
    based on capability matching. Can combine results from multiple agents.
    """

    def __init__(self, agent_urls: dict[str, str] | None = None):
        self.agent_urls = agent_urls or KNOWN_AGENTS
        self._clients: dict[str, A2AClient] = {}
        self._cards: dict[str, AgentCard] = {}

    async def discover_all(self) -> dict[str, AgentCard]:
        """
        Discover all known agents by fetching their Agent Cards.
        Returns a mapping of name → AgentCard.
        """
        for name, url in self.agent_urls.items():
            client = A2AClient(url)
            try:
                card = await client.discover()
                self._clients[name] = client
                self._cards[name] = card
                console.print(f"  ✅ Discovered: {card.name} ({len(card.skills)} skills)")
            except Exception as e:
                console.print(f"  ❌ Failed to discover {name}: {e}")

        return self._cards

    def _route(self, query: str) -> str | None:
        """
        Simple keyword-based routing.
        Maps a user query to the best agent based on skill tags.
        """
        query_lower = query.lower()

        # Keyword matching
        routing_rules = {
            "weather": ["weather", "temperature", "forecast", "rain", "sunny", "climate"],
            "math": ["calculate", "evaluate", "math", "compute", "solve", "equation", "+",
                      "-", "*", "/", "^", "sqrt"],
            "research": ["research", "report", "analyze", "tell me about", "explain",
                         "investigate", "summary of"],
        }

        best_match = None
        best_score = 0

        for agent_name, keywords in routing_rules.items():
            score = sum(1 for kw in keywords if kw in query_lower)
            if score > best_score:
                best_score = score
                best_match = agent_name

        # Check for math expressions (numbers and operators)
        if re.search(r"\d\s*[\+\-\*/\^]", query):
            best_match = "math"

        return best_match

    async def delegate(self, query: str) -> Task:
        """
        Route a query to the best agent and execute it.
        """
        agent_name = self._route(query)
        if agent_name is None or agent_name not in self._clients:
            raise ValueError(
                f"No suitable agent found for query: '{query}'. "
                f"Available agents: {list(self._clients.keys())}"
            )

        client = self._clients[agent_name]
        card = self._cards[agent_name]

        console.print(f"\n  🎯 Routing to: [bold cyan]{card.name}[/]")
        console.print(f"     Skill match: {agent_name}")

        task = await client.send_message(query)
        return task

    async def delegate_streaming(self, query: str) -> list[dict]:
        """Route a query to the best agent with streaming."""
        agent_name = self._route(query)
        if agent_name is None or agent_name not in self._clients:
            raise ValueError(f"No suitable agent found for query: '{query}'")

        client = self._clients[agent_name]
        console.print(f"\n  🎯 Streaming to: [bold cyan]{self._cards[agent_name].name}[/]")

        events = await client.send_streaming_message(query)
        return events

    async def multi_agent_query(self, queries: list[str]) -> list[tuple[str, Task]]:
        """
        CONCEPT: Parallel Multi-Agent Delegation
        
        Send multiple queries to different agents concurrently.
        Uses asyncio.gather for parallel execution.
        """
        results = []

        async def _dispatch(q: str) -> tuple[str, Task] | None:
            agent_name = self._route(q)
            if agent_name and agent_name in self._clients:
                task = await self._clients[agent_name].send_message(q)
                return (agent_name, task)
            return None

        # Execute all queries in parallel
        tasks = await asyncio.gather(*[_dispatch(q) for q in queries])
        for result in tasks:
            if result:
                results.append(result)

        return results

    def print_discovery_table(self):
        """Print a nice table of discovered agents and their skills."""
        table = Table(title="🤖 Discovered A2A Agents")
        table.add_column("Agent", style="bold cyan")
        table.add_column("Skills", style="green")
        table.add_column("Streaming", style="yellow")
        table.add_column("Push Notifs", style="magenta")

        for name, card in self._cards.items():
            skills = ", ".join(s.name for s in card.skills)
            streaming = "✅" if card.capabilities.streaming else "❌"
            push = "✅" if card.capabilities.push_notifications else "❌"
            table.add_row(card.name, skills, streaming, push)

        console.print(table)
