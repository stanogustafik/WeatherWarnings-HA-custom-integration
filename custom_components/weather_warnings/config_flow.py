"""Pridanie sledovanej lokality cez UI.

Lokalitu možno určiť štyrmi spôsobmi:
  * poloha domova z nastavení HA,
  * bod vybraný na mape,
  * krajina + okres/ORP zo zoznamu,
  * poloha osoby alebo zariadenia (územie sa mení podľa toho, kde práve je).
Každá lokalita je samostatná položka integrácie – dá sa ich pridať ľubovoľne veľa.
"""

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
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    LocationSelector,
    LocationSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    CONF_AREA,
    CONF_COUNTRY,
    CONF_DESCRIPTIONS,
    CONF_ENTITY_ID,
    CONF_LANGUAGE,
    CONF_LOCATION,
    CONF_MODE,
    CONF_NAME,
    CONF_AI_TASK_ENTITY,
    CONF_SCAN_INTERVAL,
    CONF_TRANSLATE,
    DEFAULT_DESCRIPTIONS,
    DEFAULT_TRANSLATE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LANGUAGE_AUTO,
    LANGUAGES,
    MIN_SCAN_INTERVAL,
    MODE_AREA,
    MODE_COORDINATES,
    MODE_ENTITY,
    MODE_HOME,
    MODES,
)
from .coordinator import async_get_area, async_locate
from .geo import load_areas
from .providers import PROVIDERS

HOME_NAME = {
    "sk": "Domov", "cs": "Domov", "pl": "Dom", "de": "Zuhause", "en": "Home",
    "hr": "Dom", "sl": "Doma", "uk": "Дім", "hu": "Otthon",
}


def _sort_key(name: str) -> str:
    # „powiat krakowski“ sa radí pod K, nie pod P; „Kreis Peine“ pod P
    for prefix in ("powiat ", "Kreis und Stadt ", "Kreis ", "Stadt "):
        name = name.removeprefix(prefix)
    name = name.replace("ł", "l").replace("Ł", "L")
    norm = unicodedata.normalize("NFKD", name)
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


def _name_schema(default: str) -> dict:
    return {vol.Optional(CONF_NAME, description={"suggested_value": default}): TextSelector()}


class WeatherWarningsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pridanie lokality."""

    VERSION = 1

    def __init__(self) -> None:
        self._country: str | None = None

    @property
    def _lang(self) -> str:
        return (self.hass.config.language or "en").split("-")[0]

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_menu(step_id="user", menu_options=MODES)

    # --- poloha domova ---------------------------------------------------
    async def async_step_home(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(MODE_HOME)
        self._abort_if_unique_id_configured()
        area = await async_locate(
            self.hass, self.hass.config.latitude, self.hass.config.longitude
        )
        if area is None:
            return self.async_abort(reason="home_outside")
        if user_input is not None:
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or HOME_NAME.get(self._lang, "Home"),
                data={CONF_MODE: MODE_HOME},
            )
        return self.async_show_form(
            step_id=MODE_HOME,
            data_schema=vol.Schema(_name_schema(HOME_NAME.get(self._lang, "Home"))),
            description_placeholders={"area": area.name, "region": area.region},
        )

    # --- bod na mape -----------------------------------------------------
    async def async_step_coordinates(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            loc = user_input[CONF_LOCATION]
            area = await async_locate(self.hass, loc["latitude"], loc["longitude"])
            if area is None:
                errors["base"] = "outside_supported"
            else:
                await self.async_set_unique_id(
                    f"{loc['latitude']:.3f}_{loc['longitude']:.3f}"
                )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME) or area.name,
                    data={
                        CONF_MODE: MODE_COORDINATES,
                        CONF_LOCATION: {
                            "latitude": loc["latitude"],
                            "longitude": loc["longitude"],
                        },
                    },
                )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_LOCATION,
                    default={
                        "latitude": self.hass.config.latitude,
                        "longitude": self.hass.config.longitude,
                    },
                ): LocationSelector(LocationSelectorConfig(radius=False)),
                **_name_schema(""),
            }
        )
        return self.async_show_form(
            step_id=MODE_COORDINATES, data_schema=schema, errors=errors
        )

    # --- krajina + okres/ORP zo zoznamu ----------------------------------
    async def async_step_area(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._country = user_input[CONF_COUNTRY]
            return await self.async_step_area_select()
        default = None
        area = await async_locate(
            self.hass, self.hass.config.latitude, self.hass.config.longitude
        )
        if area is not None:
            default = area.country
        schema = vol.Schema(
            {
                vol.Required(CONF_COUNTRY, default=default or next(iter(PROVIDERS))): SelectSelector(
                    SelectSelectorConfig(
                        options=list(PROVIDERS),
                        translation_key="country",
                        mode=SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(step_id=MODE_AREA, data_schema=schema)

    async def async_step_area_select(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._country is not None
        if user_input is not None and CONF_AREA in user_input:
            code = user_input[CONF_AREA]
            area = await async_get_area(self.hass, self._country, code)
            assert area is not None
            await self.async_set_unique_id(f"{self._country}_{code}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or area.name,
                data={CONF_MODE: MODE_AREA, CONF_COUNTRY: self._country, CONF_AREA: code},
            )
        areas = await self.hass.async_add_executor_job(load_areas, self._country)
        options = [
            SelectOptionDict(value=a.code, label=f"{a.name} ({a.region})")
            for a in sorted(areas.values(), key=lambda a: _sort_key(a.name))
        ]
        home = await async_locate(
            self.hass, self.hass.config.latitude, self.hass.config.longitude
        )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_AREA,
                    default=home.code if home and home.country == self._country else vol.UNDEFINED,
                ): SelectSelector(
                    SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
                ),
                **_name_schema(""),
            }
        )
        return self.async_show_form(
            step_id="area_select",
            data_schema=schema,
            description_placeholders={"provider": PROVIDERS[self._country].name},
        )

    # --- osoba / zariadenie ----------------------------------------------
    async def async_step_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            entity_id = user_input[CONF_ENTITY_ID]
            await self.async_set_unique_id(f"entity_{entity_id}")
            self._abort_if_unique_id_configured()
            state = self.hass.states.get(entity_id)
            default_name = state.name if state else entity_id
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or default_name,
                data={CONF_MODE: MODE_ENTITY, CONF_ENTITY_ID: entity_id},
            )
        schema = vol.Schema(
            {
                vol.Required(CONF_ENTITY_ID): EntitySelector(
                    EntitySelectorConfig(domain=["person", "device_tracker"])
                ),
                **_name_schema(""),
            }
        )
        return self.async_show_form(step_id=MODE_ENTITY, data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return WeatherWarningsOptionsFlow()


class WeatherWarningsOptionsFlow(OptionsFlow):
    """Jazyk výstrah, interval aktualizácie a sťahovanie plného textu výstrah."""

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
                    CONF_LANGUAGE,
                    default=options.get(CONF_LANGUAGE, LANGUAGE_AUTO),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[LANGUAGE_AUTO, *LANGUAGES],
                        translation_key=CONF_LANGUAGE,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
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
                ): BooleanSelector(),
                vol.Required(
                    CONF_TRANSLATE,
                    default=options.get(CONF_TRANSLATE, DEFAULT_TRANSLATE),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_AI_TASK_ENTITY,
                    description={"suggested_value": options.get(CONF_AI_TASK_ENTITY)},
                ): EntitySelector(EntitySelectorConfig(domain="ai_task")),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
