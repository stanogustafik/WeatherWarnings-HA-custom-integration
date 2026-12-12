"""Konfigurácia integrácie cez UI."""

from __future__ import annotations

import unicodedata
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import ShmuClient, ShmuConnectionError, ShmuParseError
from .const import (
    CONF_DESCRIPTIONS,
    CONF_DISTRICT,
    CONF_SCAN_INTERVAL,
    DEFAULT_DESCRIPTIONS,
    DEFAULT_SCAN_INTERVAL,
    DISTRICTS,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)


def _sort_key(name: str) -> str:
    """Abecedné zoradenie bez ohľadu na diakritiku."""
    norm = unicodedata.normalize("NFKD", name)
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


def _district_selector() -> SelectSelector:
    options = [
        SelectOptionDict(value=code, label=name)
        for code, name in sorted(DISTRICTS.items(), key=lambda item: _sort_key(item[1]))
    ]
    return SelectSelector(
        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
    )


class ShmuConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pridanie okresu."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            code = user_input[CONF_DISTRICT]
            await self.async_set_unique_id(code)
            self._abort_if_unique_id_configured()
            client = ShmuClient(async_get_clientsession(self.hass))
            try:
                await client.async_get_pages(force=True)
            except ShmuConnectionError:
                errors["base"] = "cannot_connect"
            except ShmuParseError:
                errors["base"] = "invalid_response"
            else:
                return self.async_create_entry(
                    title=DISTRICTS[code], data={CONF_DISTRICT: code}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_DISTRICT): _district_selector()}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ShmuOptionsFlow()


class ShmuOptionsFlow(OptionsFlow):
    """Možnosti: interval aktualizácie a sťahovanie textu výstrah."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            user_input[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=180,
                        step=1,
                        unit_of_measurement="min",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_DESCRIPTIONS,
                    default=options.get(CONF_DESCRIPTIONS, DEFAULT_DESCRIPTIONS),
                ): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
