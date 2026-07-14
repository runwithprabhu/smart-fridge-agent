"""
Inventory tool.

Original: live SmartThings Cloud fridge sensor/camera state.
Prototype: JSON file standing in for that device state, same interface shape,
so this module can be pointed at a real Home Assistant fridge sensor entity
later without changing the caller.
"""
import json
from pathlib import Path
from typing import Optional

_DATA_PATH = Path(__file__).parent.parent / "data" / "mock_inventory.json"


def check_inventory(category: Optional[str] = None) -> list[dict]:
    items = json.loads(_DATA_PATH.read_text())
    if category:
        items = [i for i in items if i["category"] == category]
    return items
