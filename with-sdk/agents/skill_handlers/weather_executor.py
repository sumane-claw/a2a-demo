"""
SDK-based Weather Skill Handler.

Uses the official a2a-sdk (protobuf-based).
The AgentExecutor interface is the core abstraction — implement execute()
to handle messages and publish events to the event queue.
"""

from __future__ import annotations

import random

from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.request_context import RequestContext
from a2a.server.events.event_queue import EventQueue
from a2a import types as t


# Mock weather data
_MOCK_WEATHER: dict[str, dict] = {
    "colombo": {"temp_c": 31, "humidity": 78, "condition": "Partly Cloudy", "wind_kph": 15},
    "tokyo": {"temp_c": 22, "humidity": 55, "condition": "Clear Sky", "wind_kph": 8},
    "london": {"temp_c": 14, "humidity": 82, "condition": "Light Rain", "wind_kph": 20},
    "new york": {"temp_c": 18, "humidity": 60, "condition": "Sunny", "wind_kph": 12},
    "sydney": {"temp_c": 25, "humidity": 45, "condition": "Sunny", "wind_kph": 10},
    "paris": {"temp_c": 16, "humidity": 70, "condition": "Overcast", "wind_kph": 14},
}


def _get_weather(city: str) -> dict:
    city_lower = city.lower().strip()
    if city_lower in _MOCK_WEATHER:
        return _MOCK_WEATHER[city_lower]
    return {
        "temp_c": random.randint(5, 40),
        "humidity": random.randint(30, 95),
        "condition": random.choice(["Sunny", "Cloudy", "Rainy", "Clear", "Windy"]),
        "wind_kph": random.randint(0, 30),
    }


class WeatherExecutor(AgentExecutor):
    """
    CONCEPT: AgentExecutor — the SDK's core abstraction.
    
    You implement execute() to handle incoming messages.
    Publish events (Task, Message, status/artifact updates) to the event_queue.
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        # 1. Read the user's message from the context
        user_text = ""
        if context.message and context.message.parts:
            for part in context.message.parts:
                if part.text:
                    user_text += part.text

        # 2. Extract city (simple keyword matching)
        city = user_text.strip().rstrip("?").rstrip("!").strip()
        for prefix in ["weather in ", "what's the weather in ",
                        "how is the weather in ", "weather for "]:
            if city.lower().startswith(prefix):
                city = city[len(prefix):]
                break

        weather = _get_weather(city)

        # 3. Build the response as a Message (direct response, no task tracking)
        #    The SDK will wrap this in the appropriate protocol response.
        response = t.Message(role=t.Role.ROLE_AGENT)

        # Text part
        text_part = response.parts.add()
        text_part.text = (
            f"Weather in {city.title()}:\n"
            f"  🌡️  Temperature: {weather['temp_c']}°C\n"
            f"  💧 Humidity: {weather['humidity']}%\n"
            f"  ☁️  Conditions: {weather['condition']}\n"
            f"  💨 Wind: {weather['wind_kph']} km/h"
        )

        # 4. Publish the response to the event queue
        await event_queue.enqueue(response)

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        """Handle task cancellation."""
        pass
