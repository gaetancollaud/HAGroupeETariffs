"""Config flow: pick a tariff, one entry per tariff."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig

from .api import TARIFF_NAMES
from .const import CONF_TARIFF, DOMAIN


class GroupeETariffsConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_TARIFF])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Groupe E {user_input[CONF_TARIFF].upper()}", data=user_input
            )
        schema = vol.Schema(
            {
                vol.Required(CONF_TARIFF, default=TARIFF_NAMES[0]): SelectSelector(
                    SelectSelectorConfig(options=TARIFF_NAMES, translation_key=CONF_TARIFF)
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)
