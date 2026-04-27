"""
Weather Agent — A2A Server implementation.

Demonstrates:
  - Agent Card with multiple skills
  - Synchronous message handling (no streaming)
  - Producing both TextPart and DataPart in responses
  - Artifact generation (structured weather data)
"""

from __future__ import annotations

import json
import random
from typing import Any

from agents.base_agent import A2ABaseServer
from shared.models import (
    AgentCard,
    DataPart,
    Message,
    Part,
    Task,
    TaskArtifact,
    TaskState,
    TaskStatus,
    TextPart,
)

# Mock weather data (a real agent would call a weather API)
_MOCK_WEATHER: dict[str, dict] = {
    "colombo": {"temp_c": 31, "humidity": 78, "condition": "Partly Cloudy", "wind_kph": 15},
    "tokyo": {"temp_c": 22, "humidity": 55, "condition": "Clear Sky", "wind_kph": 8},
    "london": {"temp_c": 14, "humidity": 82, "condition": "Light Rain", "wind_kph": 20},
    "new york": {"temp_c": 18, "humidity": 60, "condition": "Sunny", "wind_kph": 12},
    "sydney": {"temp_c": 25, "humidity": 45, "condition": "Sunny", "wind_kph": 10},
    "paris": {"temp_c": 16, "humidity": 70, "condition": "Overcast", "wind_kph": 14},
}


def _get_weather(city: str) -> dict:
    """Get mock weather data, or generate random data for unknown cities."""
    city_lower = city.lower().strip()
    if city_lower in _MOCK_WEATHER:
        return _MOCK_WEATHER[city_lower]
    return {
        "temp_c": random.randint(5, 40),
        "humidity": random.randint(30, 95),
        "condition": random.choice(["Sunny", "Cloudy", "Rainy", "Clear", "Windy"]),
        "wind_kph": random.randint(0, 30),
    }


async def handle_weather_message(
    message: Message, config: dict[str, Any] | None
) -> Task:
    """
    Process a weather query message.
    
    CONCEPT: Message handling
    
    1. Extract the user's text from the message Parts
    2. Process the request (get weather data)
    3. Return a Task with the result as both text and structured data
    """
    # Extract text from message parts
    user_text = ""
    for part in message.parts:
        if isinstance(part, TextPart):
            user_text += part.text
        elif hasattr(part, "text") and part.type == "text":
            user_text += part.text

    # Simple city extraction (a real agent would use NLP)
    city = user_text.strip().rstrip("?").rstrip("!").strip()
    # Remove common prefixes
    for prefix in ["weather in ", "what's the weather in ", "how is the weather in ",
                    "weather for ", "get weather for "]:
        if city.lower().startswith(prefix):
            city = city[len(prefix):]
            break

    weather = _get_weather(city)

    # CONCEPT: Artifacts
    # The agent produces structured output as an Artifact.
    # Artifacts can contain multiple Parts (text + data + files).
    text_summary = (
        f"Weather in {city.title()}:\n"
        f"  🌡️  Temperature: {weather['temp_c']}°C\n"
        f"  💧 Humidity: {weather['humidity']}%\n"
        f"  ☁️  Conditions: {weather['condition']}\n"
        f"  💨 Wind: {weather['wind_kph']} km/h"
    )

    task = Task(
        status=TaskStatus(state=TaskState.COMPLETED),
        history=[message],
        artifacts=[
            TaskArtifact(
                name="weather-summary",
                description=f"Weather data for {city.title()}",
                parts=[
                    # CONCEPT: Multiple Part types in one artifact
                    TextPart(text=text_summary),
                    DataPart(data={"city": city.title(), **weather}),
                ],
            )
        ],
    )

    return task


def create_server() -> A2ABaseServer:
    """Build and return the Weather Agent's A2A server."""
    # Load Agent Card from JSON file
    with open("agents/weather_agent/agent_card.json") as f:
        card_data = json.load(f)

    card = AgentCard(**card_data)

    return A2ABaseServer(
        agent_card=card,
        handle_message=handle_weather_message,
        host="127.0.0.1",
        port=8001,
    )


if __name__ == "__main__":
    server = create_server()
    print("🌤️  Weather Agent starting on http://127.0.0.1:8001")
    server.run()
