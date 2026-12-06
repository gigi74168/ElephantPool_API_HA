"""ElephantPool AI Task entity for scripts and automations."""

import json

from homeassistant.components import ai_task
from homeassistant.exceptions import HomeAssistantError

from .entity import ElephantPoolEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Register the text generation entity."""
    async_add_entities([ElephantPoolTask(entry, "ai_task")])


class ElephantPoolTask(ai_task.AITaskEntity, ElephantPoolEntity):
    """Generate text or structured data."""

    _attr_supported_features = (
        ai_task.AITaskEntityFeature.GENERATE_DATA
        | ai_task.AITaskEntityFeature.SUPPORT_ATTACHMENTS
    )

    async def _async_generate_data(self, task, chat_log):
        text = await self.async_complete(chat_log, task.structure)
        try:
            data = json.loads(text) if task.structure is not None else text
        except ValueError as err:
            raise HomeAssistantError("ElephantPool returned invalid JSON") from err
        return ai_task.GenDataTaskResult(
            conversation_id=chat_log.conversation_id, data=data
        )
