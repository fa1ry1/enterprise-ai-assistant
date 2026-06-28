"""Time Tool: Get current date and time.

Returns the current time in the specified timezone (defaults to local).
"""

from datetime import datetime, timezone, timedelta
from typing import Any

# Tool definition for LLM function calling
TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "get_current_time",
        "description": (
            "Get the current date and time. "
            "Use this when the user asks about the current time, date, "
            "day of the week, or how late it is."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "timezone_offset": {
                    "type": "integer",
                    "description": (
                        "Optional timezone offset from UTC in hours (e.g., 8 for UTC+8). "
                        "Defaults to the system local timezone."
                    ),
                }
            },
            "required": [],
        },
    },
}


def execute(timezone_offset: int | None = None) -> dict[str, Any]:
    """Get current date and time.

    Args:
        timezone_offset: UTC offset in hours. None for system local time.

    Returns:
        Dict with iso_time, date, time, weekday, timezone.
    """
    if timezone_offset is not None:
        tz = timezone(timedelta(hours=timezone_offset))
        now = datetime.now(tz)
        tz_label = f"UTC{'+' if timezone_offset >= 0 else ''}{timezone_offset}"
    else:
        now = datetime.now()
        # Determine local UTC offset
        local_offset = now.utcoffset()
        if local_offset is not None:
            offset_hours = int(local_offset.total_seconds() / 3600)
            tz_label = f"UTC{'+' if offset_hours >= 0 else ''}{offset_hours}"
        else:
            tz_label = "local"

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    return {
        "iso_time": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "weekday": weekdays[now.weekday()],
        "timezone": tz_label,
    }


def format_result(result: dict[str, Any]) -> str:
    """Format time result as a human-readable string."""
    return (
        f"Current date and time: {result['weekday']}, {result['date']} "
        f"at {result['time']} ({result['timezone']})"
    )
