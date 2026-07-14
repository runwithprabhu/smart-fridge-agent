"""
Device control tool.

Original: SmartThings Cloud cross-device orchestration.
Prototype: Home Assistant REST API (open-source home automation hub).
If HOME_ASSISTANT_BASE_URL isn't configured, calls are mocked and logged so
the graph still runs end-to-end without a real hub attached.
"""
import logging

import httpx

from app.config import settings

logger = logging.getLogger("device_control")


async def control_device(entity_id: str, command: str) -> dict:
    if not settings.home_assistant_base_url:
        logger.info("[mock] control_device entity_id=%s command=%s", entity_id, command)
        return {"status": "mock_ack", "entity_id": entity_id, "command": command}

    domain = entity_id.split(".")[0]
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{settings.home_assistant_base_url}/api/services/{domain}/{command}",
            headers={"Authorization": f"Bearer {settings.home_assistant_token}"},
            json={"entity_id": entity_id},
        )
        resp.raise_for_status()
        return {"status": "ok", "entity_id": entity_id, "command": command}
