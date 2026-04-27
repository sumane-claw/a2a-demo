# 🤖 A2A Demo — Learn the Agent2Agent Protocol

A complete, runnable project that teaches every concept in the **Agent2Agent (A2A) protocol** through working code.

> **A2A** is an open protocol (originally from Google, now Linux Foundation) that lets AI agents built with different frameworks, by different companies, on separate servers **discover each other and collaborate**.

## 📋 Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) or pip

```bash
# Install dependencies
pip install -e .

# Or with uv
uv pip install -e .
```

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Orchestrator (Client)                   │
│  Discovers agents → Routes queries → Combines results     │
└──────────┬───────────────┬────────────────┬──────────────┘
           │               │                │
     ┌─────▼─────┐  ┌──────▼──────┐  ┌──────▼──────┐
     │  Weather  │  │    Math     │  │  Research   │
     │  :8001    │  │   :8002     │  │   :8003     │
     └───────────┘  └─────────────┘  └─────────────┘
```

Every agent exposes:
- `GET /.well-known/agent.json` → **Agent Card** (discovery)
- `POST /` → **JSON-RPC 2.0** endpoint (all operations)

## 🚀 Quick Start

### Option A: Run everything at once

```bash
python run_all.py
```

This starts all 3 agents, runs all 8 examples, then cleans up.

### Option B: Run manually (recommended for learning)

Terminal 1 — Start agents:
```bash
# Each in its own terminal, or:
python agents/weather_agent/agent.py &
python agents/math_agent/agent.py &
python agents/research_agent/agent.py &
```

Terminal 2 — Run examples in order:
```bash
python examples/01_agent_card.py
python examples/02_send_message.py
python examples/03_tasks.py
python examples/04_streaming.py
python examples/05_artifacts.py
python examples/06_multi_agent.py
python examples/07_push_notifications.py
python examples/08_extensions.py
```

### Option C: Start agents only (for experimenting)

```bash
python run_all.py --agents
```

## 📚 Examples — Concept Guide

### 01: Agent Discovery & Agent Cards

**What you learn:** How agents discover each other.

Every A2A agent publishes an **Agent Card** at `/.well-known/agent.json`. This JSON document describes:
- **name, description** — who the agent is
- **url** — where to reach it
- **capabilities** — streaming? push notifications?
- **skills** — what it can do (with tags and examples)
- **authentication** — what auth schemes it accepts
- **extensions** — custom protocol extensions

```bash
python examples/01_agent_card.py
```

### 02: Send Message (Synchronous)

**What you learn:** The primary A2A operation — `message/send`.

You send a **Message** (role + parts) and get back a **Task**. Messages contain **Parts** — the smallest content unit:

| Part Type | Purpose | Example |
|-----------|---------|---------|
| `TextPart` | Plain text | `{"type": "text", "text": "hello"}` |
| `DataPart` | Structured JSON | `{"type": "data", "data": {"x": 1}}` |
| `FilePart` | File reference | `{"type": "file", "file": {"uri": "https://..."}}` |

```bash
python agents/weather_agent/agent.py  # terminal 1
python examples/02_send_message.py    # terminal 2
```

### 03: Task Lifecycle & States

**What you learn:** Tasks are stateful — they progress through a lifecycle.

```
submitted → working → completed
                    → failed
                    → canceled
                    → rejected
                    → input-required (human-in-the-loop)
```

You'll see:
- **Task polling** with `tasks/get`
- **History control** with `historyLength`
- **Listing tasks** with `tasks/list`
- All **6 task states** explained

```bash
python agents/research_agent/agent.py  # terminal 1
python examples/03_tasks.py            # terminal 2
```

### 04: Streaming via SSE

**What you learn:** Real-time updates with `message/stream`.

Uses **Server-Sent Events (SSE)** to push:
- **TaskStatusUpdateEvent** — "task is now working..."
- **TaskArtifactUpdateEvent** — artifact chunks arriving

Artifact chunking: use `append=True` to build large artifacts incrementally.

```bash
python agents/math_agent/agent.py  # terminal 1
python examples/04_streaming.py    # terminal 2
```

### 05: Artifacts & Structured Data

**What you learn:** How agents deliver results.

**Artifacts** are outputs (documents, data, files) composed of Parts. One task can produce multiple artifacts. Each artifact can mix text + data + file parts.

```bash
python agents/weather_agent/agent.py  # terminal 1
python examples/05_artifacts.py       # terminal 2
```

### 06: Multi-Agent Orchestration

**What you learn:** The real power of A2A — agents working together.

An **orchestrator** discovers multiple agents, matches queries to capabilities, and delegates:
- **Sequential** — one query at a time
- **Parallel** — `asyncio.gather` for concurrent execution

```bash
# Start ALL three agents
python agents/weather_agent/agent.py &
python agents/math_agent/agent.py &
python agents/research_agent/agent.py &
python examples/06_multi_agent.py
```

### 07: Push Notifications via Webhooks

**What you learn:** Async updates without polling.

For long-running tasks, the client provides a **webhook URL**. The agent POSTs task updates there.

```bash
python agents/research_agent/agent.py  # terminal 1
python examples/07_push_notifications.py  # terminal 2
```

### 08: Extensions

**What you learn:** Custom protocol extensions.

Extensions let agents offer functionality beyond the standard spec. The pattern:
1. Agent declares extensions in its Agent Card
2. Client reads and decides what to use
3. Client includes extension config in the request
4. Agent adjusts behavior accordingly

```bash
python agents/research_agent/agent.py  # terminal 1
python examples/08_extensions.py       # terminal 2
```

## 🗂️ Project Structure

```
a2a-demo/
├── README.md                          ← You are here
├── pyproject.toml                     ← Dependencies
├── run_all.py                         ← Run everything
│
├── shared/
│   └── models.py                      ← Core A2A data models
│
├── agents/
│   ├── base_agent.py                  ← Reusable A2A server (JSON-RPC, routes)
│   ├── weather_agent/                 ← Agent: weather queries (sync, artifacts)
│   ├── math_agent/                    ← Agent: math with streaming
│   ├── research_agent/                ← Agent: research with push notifs + extensions
│   └── orchestrator/                  ← Client: discovers & delegates to agents
│
├── examples/
│   ├── 01_agent_card.py               ← Agent Discovery
│   ├── 02_send_message.py             ← Synchronous messaging
│   ├── 03_tasks.py                    ← Task lifecycle
│   ├── 04_streaming.py                ← SSE streaming
│   ├── 05_artifacts.py                ← Artifacts & data
│   ├── 06_multi_agent.py              ← Multi-agent orchestration
│   ├── 07_push_notifications.py       ← Webhook push notifications
│   └── 08_extensions.py               ← Protocol extensions
│
└── tests/
    └── test_protocol.py               ← Unit tests for models
```

## 🧪 Running Tests

```bash
python -m pytest tests/ -v
```

## 🔑 Key Terms Glossary

| Term | Definition |
|------|-----------|
| **A2A** | Agent2Agent — open protocol for agent-to-agent communication |
| **Agent Card** | JSON metadata describing an agent's identity, capabilities, and endpoint |
| **Task** | The fundamental unit of work — stateful, lifecycle-managed |
| **Message** | A communication turn (user or agent role) containing Parts |
| **Part** | Smallest content unit: text, file reference, or structured data |
| **Artifact** | An agent output (report, data, file) composed of Parts |
| **Skill** | A declared capability of an agent (listed in Agent Card) |
| **Extension** | Custom protocol functionality beyond the core spec |
| **SSE** | Server-Sent Events — how A2A streams real-time updates |
| **Push Notification** | Async webhook POST for long-running task updates |
| **Context** | Optional ID to group related tasks |
| **JSON-RPC 2.0** | The primary protocol binding (over HTTP) |

## 📖 A2A vs MCP

| | A2A | MCP (Model Context Protocol) |
|--|-----|-----|
| **Connects** | Agent ↔ Agent | Agent ↔ Tools/Data |
| **Purpose** | Collaboration & delegation | Tool access & context |
| **They're** | Complementary | Complementary |

## 🔀 Branches

| Branch | Description |
|--------|-------------|
| **master** | Hand-rolled protocol implementation (educational — every byte visible) |
| **with-sdk** | Same agents/examples using the official `a2a-sdk` (production approach) |

The `master` branch builds everything from scratch so you understand *how* A2A works.
The `with-sdk` branch shows the production way using the official SDK.

**Recommended:** Start with `master` to learn, then switch to `with-sdk` to see the SDK equivalent.

## 🔗 Resources

- **Official Spec**: https://a2a-protocol.org/latest/specification/
- **GitHub**: https://github.com/a2aproject/A2A
- **Python SDK**: `pip install a2a-sdk`
- **Go SDK**: `go get github.com/a2aproject/a2a-go`
- **JS SDK**: `npm install @a2a-js/sdk`
- **Java SDK**: via Maven
- **.NET SDK**: `dotnet add package A2A`
