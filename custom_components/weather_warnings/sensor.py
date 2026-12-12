"""Senzory výstrah."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import LEVEL_COLORS, NO_WARNINGS_TEXT, OUTSIDE_TEXT
from .coordinator import WarningsConfigEntry, WarningsCoordinator
from .entity import WarningsEntity
from .models import LocationData, Warning

LEVEL_ICONS = {
    0: "mdi:shield-check-outline",
    1: "mdi:alert-outline",
    2: "mdi:alert",
    3: "mdi:alert-octagon",
}


def _warnings_attr(warnings: list[Warning]) -> dict[str, Any]:
    return {
        "phenomena": [w.phenomenon for w in warnings],
        "warnings": [w.as_dict() for w in warnings],
    }


@dataclass(frozen=True, kw_only=True)
class WarningsSensorDescription(SensorEntityDescription):
    value_fn: Callable[[LocationData, datetime, str], Any]
    attrs_fn: Callable[[LocationData, datetime], dict[str, Any]] | None = None
    is_level: bool = False
    requires_area: bool = True


def _phenomena_text(data: LocationData, now: datetime, lang: str) -> str:
    warnings = data.active_warnings(now)
    if not warnings:
        return NO_WARNINGS_TEXT.get(lang, NO_WARNINGS_TEXT["en"])
    return ", ".join(f"{w.phenomenon} ({w.level})" for w in warnings)[:255]


def _area_text(data: LocationData, _now: datetime, lang: str) -> str:
    if not data.supported:
        return OUTSIDE_TEXT.get(lang, OUTSIDE_TEXT["en"])
    return data.area_name or ""


def _area_attrs(data: LocationData, _now: datetime) -> dict[str, Any]:
    return {
        "country": data.country,
        "area_code": data.area_code,
        "region": data.region,
        "source": data.provider,
        "latitude": data.latitude,
        "longitude": data.longitude,
    }


def _day_level(day: int, key: str) -> WarningsSensorDescription:
    def attrs(data: LocationData, now: datetime) -> dict[str, Any]:
        day_date, _start, _end = data.day_bounds(day, now)
        level = data.day_level(day, now)
        return {
            "date": day_date.isoformat(),
            "color": LEVEL_COLORS.get(level),
            **_warnings_attr(data.day_warnings(day, now)),
        }

    return WarningsSensorDescription(
        key=key,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now, _lang: data.day_level(day, now),
        attrs_fn=attrs,
        is_level=True,
    )


SENSORS: tuple[WarningsSensorDescription, ...] = (
    WarningsSensorDescription(
        key="area",
        icon="mdi:map-marker-radius",
        value_fn=_area_text,
        attrs_fn=_area_attrs,
        requires_area=False,
    ),
    WarningsSensorDescription(
        key="level_current",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now, _lang: data.current_level(now),
        attrs_fn=lambda data, now: {
            "color": LEVEL_COLORS.get(data.current_level(now)),
            **_warnings_attr(data.active_warnings(now)),
        },
        is_level=True,
    ),
    _day_level(0, "level_today"),
    _day_level(1, "level_tomorrow"),
    _day_level(2, "level_day_after"),
    WarningsSensorDescription(
        key="active_warnings",
        icon="mdi:weather-cloudy-alert",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now, _lang: len(data.active_warnings(now)),
        attrs_fn=lambda data, now: _warnings_attr(data.active_warnings(now)),
    ),
    WarningsSensorDescription(
        key="active_phenomena",
        icon="mdi:weather-cloudy-alert",
        value_fn=_phenomena_text,
    ),
    WarningsSensorDescription(
        key="all_warnings",
        icon="mdi:calendar-alert",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now, _lang: len(data.upcoming_warnings(now)),
        attrs_fn=lambda data, now: _warnings_attr(data.upcoming_warnings(now)),
    ),
    WarningsSensorDescription(
        key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data, _now, _lang: data.updated,
    ),
    WarningsSensorDescription(
        key="next_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data, _now, _lang: data.next_update,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WarningsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(WarningsSensor(coordinator, desc) for desc in SENSORS)


class WarningsSensor(WarningsEntity, SensorEntity):
    entity_description: WarningsSensorDescription

    def __init__(
        self, coordinator: WarningsCoordinator, description: WarningsSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self.requires_area = description.requires_area

    @property
    def _lang(self) -> str:
        return (self.hass.config.language or "en").split("-")[0]

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(
            self.coordinator.data, dt_util.utcnow(), self._lang
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data, dt_util.utcnow())

    @property
    def icon(self) -> str | None:
        if self.entity_description.is_level:
            return LEVEL_ICONS.get(self.native_value, "mdi:alert")
        return super().icon
