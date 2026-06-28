"""Weather Tool: Get current weather for a city.

Returns mock weather data (no external API required).
In production, this would call a real weather API like OpenWeatherMap.
"""

import random
from typing import Any

# Tool definition for LLM function calling
TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": (
            "Get the current weather for a specified city. "
            "Use this when the user asks about weather, temperature, "
            "or climate conditions for a specific location."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "The name of the city to get weather for (e.g., 'London', 'Tokyo')."
                }
            },
            "required": ["city"],
        },
    },
}

# Mock weather conditions
_CONDITIONS = ["sunny", "cloudy", "rainy", "snowy", "windy", "foggy", "partly cloudy"]
_CITY_SEEDS: dict[str, int] = {}


def _seed_for_city(city: str) -> int:
    """Get a stable seed for a city so weather doesn't change between calls."""
    if city.lower() not in _CITY_SEEDS:
        _CITY_SEEDS[city.lower()] = hash(city.lower()) % (2**32)
    return _CITY_SEEDS[city.lower()]


def execute(city: str) -> dict[str, Any]:
    """Get weather for a city.

    Args:
        city: The city name.

    Returns:
        Dict with city, temperature (Celsius), condition, humidity, wind_speed.
    """
    seed = _seed_for_city(city)
    rng = random.Random(seed)

    temperature = rng.randint(-10, 40)
    condition = rng.choice(_CONDITIONS)
    humidity = rng.randint(20, 95)
    wind_speed = round(rng.uniform(0, 30), 1)

    return {
        "city": city,
        "temperature_celsius": temperature,
        "temperature_fahrenheit": round(temperature * 9 / 5 + 32, 1),
        "condition": condition,
        "humidity_percent": humidity,
        "wind_speed_kmh": wind_speed,
        "source": "mock-weather-service",
    }


def format_result(result: dict[str, Any]) -> str:
    """Format weather result as a human-readable string."""
    return (
        f"Weather in {result['city']}: "
        f"{result['temperature_celsius']}°C ({result['temperature_fahrenheit']}°F), "
        f"{result['condition']}, "
        f"humidity {result['humidity_percent']}%, "
        f"wind {result['wind_speed_kmh']} km/h"
    )
