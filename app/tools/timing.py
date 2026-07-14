"""
Timing reasoning tool.

Deterministic scheduling helper: given a recipe's total_time_minutes and an
optional target ready time, produce a start-by plan. The LLM reasoning node
(app/graph.py) wraps this with natural-language explanation; keeping the
arithmetic deterministic avoids hallucinated timings.
"""
from datetime import datetime, timedelta
from typing import Optional


def reason_about_timing(recipe: dict, target_ready_time: Optional[str] = None) -> dict:
    total_minutes = recipe.get("total_time_minutes", 30)

    if target_ready_time:
        try:
            ready_dt = datetime.strptime(target_ready_time, "%I:%M %p")
            now = datetime.now()
            ready_dt = ready_dt.replace(year=now.year, month=now.month, day=now.day)
        except ValueError:
            ready_dt = datetime.now() + timedelta(minutes=total_minutes)
    else:
        ready_dt = datetime.now() + timedelta(minutes=total_minutes)

    start_by = ready_dt - timedelta(minutes=total_minutes)

    return {
        "recipe_name": recipe.get("name"),
        "total_time_minutes": total_minutes,
        "start_by": start_by.strftime("%I:%M %p"),
        "ready_by": ready_dt.strftime("%I:%M %p"),
    }
