"""ElephantPool conversation agent for Assist."""

from homeassistant.components import conversation
from homeassistant.const import MATCH_ALL
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import intent, llm

from . import DOMAIN, ElephantPoolEntry
from .config_flow import CONF_CONTROL
from .entity import ElephantPoolEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Register the Assist agent."""
    async_add_entities([ElephantPoolConversation(entry)])


class ElephantPoolConversation(conversation.ConversationEntity, ElephantPoolEntity):
    """Process Assist requests using the selected model."""

    def __init__(self, entry: ElephantPoolEntry) -> None:
        super().__init__(entry, "conversation")
        self._control = entry.data.get(CONF_CONTROL, False)
        if self._control:
            self._attr_supported_features = conversation.ConversationEntityFeature.CONTROL

    @property
    def supported_languages(self):
        return MATCH_ALL

    async def _async_handle_message(self, user_input, chat_log):
        try:
            await chat_log.async_provide_llm_data(
                user_input.as_llm_context(DOMAIN),
                llm.LLM_API_ASSIST if self._control else None,
                user_extra_system_prompt=user_input.extra_system_prompt,
            )
            await self.async_complete(chat_log)
        except conversation.ConverseError as err:
            return err.as_conversation_result()
        except HomeAssistantError as err:
            response = intent.IntentResponse(language=user_input.language)
            response.async_set_error(intent.IntentResponseErrorCode.UNKNOWN, str(err))
            return conversation.ConversationResult(
                response=response, conversation_id=chat_log.conversation_id
            )
        return conversation.async_get_result_from_chat_log(user_input, chat_log)
