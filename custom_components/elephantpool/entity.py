"""Shared text generation for Assist and AI Task."""

import base64
import json
from typing import Any

import probatio

from homeassistant.components import conversation
from homeassistant.const import CONF_MODEL
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.json import json_dumps

from . import ElephantPoolEntry
from .api import ApiError

MAX_TOOL_ROUNDS = 10


def _message(content: conversation.Content) -> dict[str, Any]:
    """Convert a Home Assistant message to chat completion format."""
    if isinstance(content, conversation.ToolResultContent):
        return {
            "role": "tool",
            "tool_call_id": content.tool_call_id,
            "content": json_dumps(
                {"data": content.result.data, "error": content.result.error}
            ),
        }
    message = {"role": content.role, "content": content.content}
    if isinstance(content, conversation.AssistantContent) and content.tool_calls:
        message["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.tool_name,
                    "arguments": json_dumps(call.tool_args),
                },
            }
            for call in content.tool_calls
        ]
    if isinstance(content, conversation.UserContent) and content.attachments:
        parts = [{"type": "text", "text": content.content}]
        for attachment in content.attachments:
            if not attachment.mime_type.startswith("image/"):
                raise HomeAssistantError("ElephantPool only accepts image attachments")
            encoded = base64.b64encode(attachment.path.read_bytes()).decode("ascii")
            parts.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{attachment.mime_type};base64,{encoded}"
                    },
                }
            )
        message["content"] = parts
    return message


class ElephantPoolEntity(Entity):
    """Provide model-backed text generation."""

    _attr_has_entity_name = False

    def __init__(self, entry: ElephantPoolEntry, platform: str) -> None:
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{platform}"
        self._attr_name = f"ElephantPool · {entry.data[CONF_MODEL]}"

    async def async_complete(
        self, chat_log: conversation.ChatLog, structure: probatio.Schema | None = None
    ) -> str:
        """Generate an answer and let Home Assistant execute configured tools."""
        payload: dict[str, Any] = {"model": self.entry.data[CONF_MODEL]}
        if chat_log.llm_api:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": probatio.to_openapi(
                            tool.parameters,
                            custom_serializer=chat_log.llm_api.custom_serializer,
                            openapi_version="3.1.0",
                        ),
                    },
                }
                for tool in chat_log.llm_api.tools
            ]
        if structure is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "home_assistant_result",
                    "schema": probatio.to_openapi(
                        structure,
                        custom_serializer=llm.selector_serializer,
                        openapi_version="3.1.0",
                    ),
                },
            }

        messages = [
            await self.hass.async_add_executor_job(_message, item)
            if isinstance(item, conversation.UserContent) and item.attachments
            else _message(item)
            for item in chat_log.content
        ]
        for _ in range(MAX_TOOL_ROUNDS):
            payload["messages"] = messages
            try:
                reply = await self.entry.runtime_data.complete(payload)
                text = reply.get("content")
                if text is not None and not isinstance(text, str):
                    raise ValueError("Invalid assistant text")
                calls = []
                for call in reply.get("tool_calls") or ():
                    function = call["function"]
                    arguments = json.loads(function["arguments"])
                    if not isinstance(arguments, dict):
                        raise ValueError("Invalid tool arguments")
                    calls.append(
                        llm.ToolInput(
                            id=call["id"],
                            tool_name=function["name"],
                            tool_args=arguments,
                        )
                    )
                if calls and not payload.get("tools"):
                    raise ValueError("Unexpected tool call")
                if not calls and not text:
                    raise ValueError("Empty assistant message")
            except (ApiError, KeyError, TypeError, ValueError) as err:
                raise HomeAssistantError(
                    "ElephantPool could not generate a response"
                ) from err

            assistant = conversation.AssistantContent(
                agent_id=self.entity_id, content=text, tool_calls=calls or None
            )
            if not calls:
                chat_log.async_add_assistant_content_without_tools(assistant)
                return text or ""
            messages.append(_message(assistant))
            async for result in chat_log.async_add_assistant_content(assistant):
                messages.append(_message(result))
        raise HomeAssistantError("ElephantPool exceeded the tool call limit")
