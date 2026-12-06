"""Set up ElephantPool from the Home Assistant UI."""

import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_MODEL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import DOMAIN
from .api import ApiError, ElephantPoolClient, InvalidKey

CONF_CONTROL = "control_home_assistant"


class ElephantPoolConfigFlow(ConfigFlow, domain=DOMAIN):
    """Validate a key and offer the models visible to it."""

    VERSION = 1

    def __init__(self) -> None:
        self._key = ""
        self._models: list[str] = []

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Collect the key."""
        return await self._async_key_step("user", user_input)

    async def async_step_reconfigure(self, user_input=None) -> ConfigFlowResult:
        """Keep or replace the key before choosing a new model."""
        return await self._async_key_step("reconfigure", user_input)

    async def _async_key_step(self, step_id, user_input) -> ConfigFlowResult:
        errors = {}
        existing = self._get_reconfigure_entry() if step_id == "reconfigure" else None
        if user_input is not None:
            self._key = user_input.get(CONF_API_KEY, "").strip()
            if existing and not self._key:
                self._key = existing.data[CONF_API_KEY]
            if not self._key:
                errors[CONF_API_KEY] = "invalid_auth"
            else:
                client = ElephantPoolClient(
                    async_get_clientsession(self.hass), self._key
                )
                try:
                    self._models = await client.models()
                except InvalidKey:
                    errors["base"] = "invalid_auth"
                except ApiError:
                    errors["base"] = "cannot_connect"
                else:
                    if self._models:
                        return await self.async_step_model()
                    errors["base"] = "no_models"

        field_type = probatio.Optional if existing else probatio.Required
        return self.async_show_form(
            step_id=step_id,
            data_schema=probatio.Schema(
                {
                    field_type(probatio.Secret(CONF_API_KEY)): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_model(self, user_input=None) -> ConfigFlowResult:
        """Choose the model and optionally enable control in Assist."""
        existing = (
            self._get_reconfigure_entry() if self.source == "reconfigure" else None
        )
        saved = existing.data if existing else {}
        errors = {}
        if user_input is not None:
            if user_input[CONF_MODEL] in self._models:
                data = {CONF_API_KEY: self._key, **user_input}
                if existing:
                    return self.async_update_reload_and_abort(existing, data=data)
                return self.async_create_entry(
                    title=f"ElephantPool · {data[CONF_MODEL]}", data=data
                )
            errors[CONF_MODEL] = "invalid_model"
        suggested = saved.get(CONF_MODEL)
        model_field = probatio.Required(CONF_MODEL)
        if suggested in self._models:
            model_field = probatio.Required(CONF_MODEL, default=suggested)
        return self.async_show_form(
            step_id="model",
            data_schema=probatio.Schema(
                {
                    model_field: SelectSelector(
                        SelectSelectorConfig(
                            options=self._models, mode=SelectSelectorMode.DROPDOWN
                        )
                    ),
                    probatio.Required(
                        CONF_CONTROL, default=saved.get(CONF_CONTROL, False)
                    ): BooleanSelector(),
                }
            ),
            errors=errors,
        )
