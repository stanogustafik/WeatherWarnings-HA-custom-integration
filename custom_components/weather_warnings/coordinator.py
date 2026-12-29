"""Koordinátor: určí územie sledovanej lokality a načíta preň výstrahy."""

from __future__ import annotations

import asyncio
import dataclasses
import logging
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_track_point_in_time,
    async_track_state_change_event,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AREA,
    CONF_COUNTRY,
    CONF_DESCRIPTIONS,
    CONF_ENTITY_ID,
    CONF_LANGUAGE,
    CONF_LOCATION,
    CONF_MODE,
    CONF_AI_TASK_ENTITY,
    CONF_SCAN_INTERVAL,
    CONF_TRANSLATE,
    DEFAULT_DESCRIPTIONS,
    DEFAULT_TRANSLATE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    FALLBACK_LANGUAGE,
    LANGUAGE_AUTO,
    LANGUAGES,
    MODE_AREA,
    MODE_COORDINATES,
    MODE_ENTITY,
    MODE_HOME,
)
from .geo import Area, get_area, in_polygons, locate, point_inside
from .models import AreaWarnings, LocationData, Warning
from .phenomena import phenomenon_name
from .providers import PROVIDERS, Provider, ProviderError, ProviderFormatError
from .translator import Translator, async_get_translator

_LOGGER = logging.getLogger(__name__)

type WarningsConfigEntry = ConfigEntry[WarningsCoordinator]


def system_language(hass: HomeAssistant) -> str:
    language = (hass.config.language or FALLBACK_LANGUAGE).split("-")[0].lower()
    return language if language in LANGUAGES else FALLBACK_LANGUAGE


def get_provider(hass: HomeAssistant, country: str, language: str) -> Provider:
    """Zdieľaná inštancia zdroja (a jeho cache) pre všetky lokality v danom jazyku."""
    providers: dict[tuple[str, str], Provider] = hass.data.setdefault(
        DOMAIN, {}
    ).setdefault("providers", {})
    source_language = PROVIDERS[country].source_language(language)
    key = (country, source_language)
    if key not in providers:
        providers[key] = PROVIDERS[country](async_get_clientsession(hass), source_language)
    return providers[key]


def localize(warning: Warning, language: str, source_language: str) -> Warning:
    """Názov javu v jazyku výstrah (ak ho zdroj v tom jazyku nepublikuje)."""
    if language == source_language:
        return warning
    name = phenomenon_name(warning, language)
    if name is None or name == warning.phenomenon:
        return warning
    return dataclasses.replace(warning, phenomenon=name)


async def async_locate(hass: HomeAssistant, lat: float, lon: float) -> Area | None:
    return await hass.async_add_executor_job(locate, list(PROVIDERS), lat, lon)


async def async_get_area(hass: HomeAssistant, country: str, code: str) -> Area | None:
    return await hass.async_add_executor_job(get_area, country, code)


class WarningsCoordinator(DataUpdateCoordinator[LocationData]):
    """Výstrahy pre jednu sledovanú lokalitu."""

    config_entry: WarningsConfigEntry

    def __init__(self, hass: HomeAssistant, entry: WarningsConfigEntry) -> None:
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.title}",
            update_interval=timedelta(minutes=interval),
        )
        self.mode: str = entry.data[CONF_MODE]
        self._unsub_boundary: CALLBACK_TYPE | None = None
        self._unsub_entity: CALLBACK_TYPE | None = None
        self._last_area: tuple[str, str] | None = None
        self._translator: Translator | None = None
        self._translating: asyncio.Task | None = None

    @property
    def language(self) -> str:
        """Jazyk textov výstrah: z nastavení lokality, inak jazyk systému."""
        language = self.config_entry.options.get(CONF_LANGUAGE, LANGUAGE_AUTO)
        return language if language in LANGUAGES else system_language(self.hass)

    @property
    def tracked_entity(self) -> str | None:
        return self.config_entry.data.get(CONF_ENTITY_ID) if self.mode == MODE_ENTITY else None

    @property
    def translate(self) -> bool:
        return self.config_entry.options.get(CONF_TRANSLATE, DEFAULT_TRANSLATE)

    async def async_setup(self) -> None:
        """Pri sledovaní osoby/zariadenia reaguje na zmenu jeho polohy."""
        if self.translate:
            self._translator = await async_get_translator(self.hass)
        if entity_id := self.tracked_entity:
            self._unsub_entity = async_track_state_change_event(
                self.hass, [entity_id], self._async_entity_moved
            )

    @callback
    def _async_entity_moved(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None:
            return
        old_pos = old and (old.attributes.get("latitude"), old.attributes.get("longitude"))
        new_pos = (new.attributes.get("latitude"), new.attributes.get("longitude"))
        if old_pos != new_pos:
            # dáta zdroja sú v cache – prepočet územia je lacný, netreba debounce
            self.hass.async_create_task(self.async_refresh())

    def _coordinates(self) -> tuple[float, float] | None:
        data = self.config_entry.data
        if self.mode == MODE_HOME:
            return self.hass.config.latitude, self.hass.config.longitude
        if self.mode == MODE_COORDINATES:
            loc = data[CONF_LOCATION]
            return loc["latitude"], loc["longitude"]
        if self.mode == MODE_ENTITY:
            state = self.hass.states.get(data[CONF_ENTITY_ID])
            if state is None:
                return None
            lat, lon = state.attributes.get("latitude"), state.attributes.get("longitude")
            if lat is None or lon is None:
                return None
            return float(lat), float(lon)
        return None

    async def _async_resolve(self) -> tuple[Area | None, tuple[float, float] | None]:
        if self.mode == MODE_AREA:
            data = self.config_entry.data
            return await async_get_area(self.hass, data[CONF_COUNTRY], data[CONF_AREA]), None
        coords = self._coordinates()
        if coords is None:
            return None, None
        return await async_locate(self.hass, *coords), coords

    async def _async_update_data(self) -> LocationData:
        area, coords = await self._async_resolve()
        result = LocationData()
        if coords is not None:
            result.latitude, result.longitude = coords
        if area is None:
            if self.mode == MODE_AREA:
                raise UpdateFailed("Neznáme územie v konfigurácii")
            return result  # lokalita mimo podporovaných krajín

        if self._last_area not in (None, (area.country, area.code)):
            _LOGGER.info("%s: lokalita sa presunula do %s", self.config_entry.title, area.name)
        self._last_area = (area.country, area.code)

        language = self.language
        provider = get_provider(self.hass, area.country, language)
        issue_id = f"source_format_{area.country}"
        try:
            data = await provider.async_get_data()
        except ProviderFormatError as err:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="source_format",
                translation_placeholders={"provider": provider.name, "error": str(err)},
                learn_more_url=provider.url,
            )
            raise UpdateFailed(f"{provider.name}: neočakávaný formát dát: {err}") from err
        except ProviderError as err:
            raise UpdateFailed(f"{provider.name} je nedostupný: {err}") from err
        ir.async_delete_issue(self.hass, DOMAIN, issue_id)

        area_warnings = data.areas.get(area.code)
        if data.polygon_warnings:
            # výstrahy bez kódu územia (povodia riek ARSO …) podľa polohy miesta;
            # pri územiach zo zoznamu podľa bodu vnútri územia
            lon, lat = (coords[1], coords[0]) if coords is not None else point_inside(area)
            matching = [p.warning for p in data.polygon_warnings if in_polygons(p.polygons, lon, lat)]
            if matching:
                merged = AreaWarnings(
                    warnings=list(area_warnings.warnings) if area_warnings else [],
                    day_levels=area_warnings.day_levels if area_warnings else None,
                )
                for warning in matching:
                    merged.add(warning)
                area_warnings = merged
        if area_warnings is not None and self.config_entry.options.get(
            CONF_DESCRIPTIONS, DEFAULT_DESCRIPTIONS
        ):
            await provider.async_enrich(area.code, area_warnings)

        result.country = area.country
        result.area_code = area.code
        result.area_name = area.name
        result.region = area.region
        result.provider = provider.name
        result.tz = provider.tz
        result.updated = data.updated
        result.next_update = data.next_update
        if area_warnings is not None:
            now = dt_util.utcnow()
            result.warnings = sorted(
                (
                    localize(w, language, provider.language) if provider.modifiable else w
                    for w in area_warnings.warnings
                    if not w.is_expired(now)
                ),
                key=lambda w: (w.start or now, -w.level),
            )
            result.explicit_day_levels = area_warnings.day_levels
        if self._translator is not None and provider.modifiable:
            self._translate(result, provider.language, language)
        self._schedule_boundary(result)
        return result

    @callback
    def _translate(self, data: LocationData, source: str, target: str) -> None:
        """Použije hotové preklady a chýbajúce dá preložiť na pozadí."""
        translator = self._translator
        assert translator is not None
        data.warnings = [translator.apply(w, source, target) for w in data.warnings]
        missing = translator.missing(data.warnings, source, target)
        if not missing or (self._translating is not None and not self._translating.done()):
            return
        entity_id = self.config_entry.options.get(CONF_AI_TASK_ENTITY) or None

        async def _run() -> None:
            if not await translator.async_translate(missing, source, target, entity_id):
                return
            # tie isté dáta (objekt), ktoré koordinátor práve zobrazuje – aj pri prvom
            # načítaní, keď self.data ešte nie je nastavené
            data.warnings = [translator.apply(w, source, target) for w in data.warnings]
            if self.data is data:
                self.async_update_listeners()

        self._translating = self.config_entry.async_create_background_task(
            self.hass, _run(), f"{DOMAIN} translation {self.config_entry.title}"
        )

    @callback
    def _schedule_boundary(self, data: LocationData) -> None:
        """Prepočet entít presne v čase začiatku/konca najbližšej výstrahy."""
        if self._unsub_boundary is not None:
            self._unsub_boundary()
            self._unsub_boundary = None
        upcoming = data.boundaries_after(dt_util.utcnow())
        if not upcoming:
            return

        @callback
        def _boundary_reached(_now: datetime) -> None:
            self._unsub_boundary = None
            self.async_update_listeners()
            if self.data is not None:
                self._schedule_boundary(self.data)

        self._unsub_boundary = async_track_point_in_time(
            self.hass, _boundary_reached, upcoming[0] + timedelta(seconds=1)
        )

    async def async_shutdown(self) -> None:
        for unsub in (self._unsub_boundary, self._unsub_entity):
            if unsub is not None:
                unsub()
        self._unsub_boundary = self._unsub_entity = None
        await super().async_shutdown()
