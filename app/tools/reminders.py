"""
Reminder tool.

In-memory reminder store for the prototype. In production this would push
to a notification service (push/SMS) the same way the original Family Hub
flow surfaced reminders on the fridge display / companion app.
"""
from typing import Optional

_REMINDERS: list[dict] = []


def create_reminder(message: str, trigger_time: Optional[str] = None) -> dict:
    reminder = {"id": len(_REMINDERS) + 1, "message": message, "trigger_time": trigger_time}
    _REMINDERS.append(reminder)
    return reminder


def list_reminders() -> list[dict]:
    return list(_REMINDERS)
