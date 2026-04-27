"""
Math Agent — SDK version with streaming.

Run: python -m with-sdk.agents.math_server
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from with_sdk.agents.server import build_agent_card, create_a2a_server, run_server
from with_sdk.agents.skill_handlers.math_executor import MathExecutor


def main():
    card = build_agent_card(
        name="Math Agent (SDK)",
        description="Evaluates math expressions with streaming step-by-step results",
        url="http://127.0.0.1:8002",
        streaming=True,
        skills=[
            {
                "id": "evaluate",
                "name": "Evaluate Expression",
                "description": "Evaluate a mathematical expression",
                "tags": ["math", "calculate"],
                "examples": ["Calculate 2 + 3 * 4"],
            },
        ],
    )

    executor = MathExecutor()

    app = create_a2a_server(
        agent_card=card,
        executor=executor,
        port=8002,
    )

    print("🧮 Math Agent (SDK) starting on http://127.0.0.1:8002")
    run_server(app, port=8002)


if __name__ == "__main__":
    main()
