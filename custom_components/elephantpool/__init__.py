"""ElephantPool integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ElephantPoolClient

DOMAIN = "elephantpool"
PLATFORMS = (Platform.CONVERSATION, Platform.AI_TASK)
type ElephantPoolEntry = ConfigEntry[ElephantPoolClient]


async def async_setup_entry(hass: HomeAssistant, entry: ElephantPoolEntry) -> bool:
    """Load both text generation platforms."""
    entry.runtime_data = ElephantPoolClient(
        async_get_clientsession(hass), entry.data[CONF_API_KEY]
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ElephantPoolEntry) -> bool:
    """Unload both platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
