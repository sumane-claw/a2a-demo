"""
Research Agent — SDK version with long-running tasks.

Run: python -m with-sdk.agents.research_server
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from with_sdk.agents.server import build_agent_card, create_a2a_server, run_server
from with_sdk.agents.skill_handlers.research_executor import ResearchExecutor


def main():
    card = build_agent_card(
        name="Research Agent (SDK)",
        description="Performs research with long-running tasks and streaming",
        url="http://127.0.0.1:8003",
        streaming=True,
        push_notifications=True,
        skills=[
            {
                "id": "research",
                "name": "Topic Research",
                "description": "Research a topic and generate a report",
                "tags": ["research", "report"],
                "examples": ["Research quantum computing"],
            },
        ],
    )

    executor = ResearchExecutor()

    app = create_a2a_server(
        agent_card=card,
        executor=executor,
        port=8003,
    )

    print("🔬 Research Agent (SDK) starting on http://127.0.0.1:8003")
    run_server(app, port=8003)


if __name__ == "__main__":
    main()
