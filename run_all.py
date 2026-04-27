#!/usr/bin/env python3
"""
Run All — starts all agent servers and runs every example.

Usage:
  python run_all.py             # Run everything
  python run_all.py --agents    # Start agents only
  python run_all.py --examples  # Run examples only (agents must be running)
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time
import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


AGENT_COMMANDS = [
    [sys.executable, "agents/weather_agent/agent.py"],
    [sys.executable, "agents/math_agent/agent.py"],
    [sys.executable, "agents/research_agent/agent.py"],
]

EXAMPLES = [
    "examples/01_agent_card.py",
    "examples/02_send_message.py",
    "examples/03_tasks.py",
    "examples/04_streaming.py",
    "examples/05_artifacts.py",
    "examples/06_multi_agent.py",
    "examples/07_push_notifications.py",
    "examples/08_extensions.py",
]


def start_agents() -> list[subprocess.Popen]:
    """Start all agent servers in background processes."""
    processes = []
    for cmd in AGENT_COMMANDS:
        print(f"  Starting: {' '.join(cmd)}")
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        processes.append(proc)

    print(f"\n  ⏳ Waiting for agents to start...")
    time.sleep(3)

    # Check if processes are still running
    alive = sum(1 for p in processes if p.poll() is None)
    print(f"  ✅ {alive}/{len(processes)} agents running\n")

    return processes


def run_examples():
    """Run all example scripts sequentially."""
    from rich.console import Console
    console = Console()

    for example in EXAMPLES:
        console.print(f"\n{'='*60}")
        console.print(f"[bold cyan]Running: {example}[/]")
        console.print(f"{'='*60}\n")

        result = subprocess.run(
            [sys.executable, example],
            capture_output=False,
        )

        if result.returncode != 0:
            console.print(f"[red]❌ {example} failed with code {result.returncode}[/]")
        else:
            console.print(f"[green]✅ {example} completed[/]")


def stop_agents(processes: list[subprocess.Popen]):
    """Stop all agent servers."""
    print("\n  Stopping agents...")
    for proc in processes:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    print("  All agents stopped.")


def main():
    args = sys.argv[1:]

    if "--agents" in args:
        processes = start_agents()
        print("\n  Agents running. Press Ctrl+C to stop.")
        try:
            for proc in processes:
                proc.wait()
        except KeyboardInterrupt:
            stop_agents(processes)
        return

    if "--examples" in args:
        run_examples()
        return

    # Default: start agents, run examples, stop agents
    print("🚀 A2A Demo — Full Run\n")
    print("Phase 1: Starting agents...")
    processes = start_agents()

    try:
        print("Phase 2: Running examples...")
        run_examples()
    finally:
        print("\nPhase 3: Cleanup...")
        stop_agents(processes)

    print("\n🎉 Done! All examples completed.")


if __name__ == "__main__":
    main()
