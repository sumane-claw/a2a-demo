"""
Weather Agent — SDK version.

Run: python -m with-sdk.agents.weather_server

Compare with agents/weather_agent/agent.py on master branch.
The business logic is the same, but the SDK handles:
  - JSON-RPC parsing and dispatch
  - Agent Card serving
  - Task state management
  - Protocol error handling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from with_sdk.agents.server import build_agent_card, create_a2a_server, run_server
from with_sdk.agents.skill_handlers.weather_executor import WeatherExecutor


def main():
    # CONCEPT: Building an Agent Card with the SDK (protobuf)
    card = build_agent_card(
        name="Weather Agent (SDK)",
        description="Provides current weather data using the official a2a-sdk",
        url="http://127.0.0.1:8001",
        skills=[
            {
                "id": "current-weather",
                "name": "Current Weather",
                "description": "Get current weather for a city",
                "tags": ["weather", "temperature"],
                "examples": ["What's the weather in Colombo?"],
            },
        ],
    )

    # Create the executor (our business logic)
    executor = WeatherExecutor()

    # SDK builds the full server for us
    app = create_a2a_server(
        agent_card=card,
        executor=executor,
        port=8001,
    )

    print("🌤️  Weather Agent (SDK) starting on http://127.0.0.1:8001")
    run_server(app, port=8001)


if __name__ == "__main__":
    main()
