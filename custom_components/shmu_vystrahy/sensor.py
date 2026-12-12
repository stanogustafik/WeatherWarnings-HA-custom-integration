"""Senzory výstrah SHMÚ."""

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

from .const import LEVEL_COLORS, LEVEL_NAMES
from .coordinator import DistrictData, ShmuConfigEntry
from .entity import ShmuEntity
from .parser import Warning

LEVEL_ICONS = {
    0: "mdi:shield-check-outline",
    1: "mdi:alert-outline",
    2: "mdi:alert",
    3: "mdi:alert-octagon",
}


def _level_attrs(level: int) -> dict[str, Any]:
    return {"level_name": LEVEL_NAMES.get(level), "color": LEVEL_COLORS.get(level)}


def _warnings_attr(warnings: list[Warning]) -> dict[str, Any]:
    return {
        "phenomena": [w.phenomenon for w in warnings],
        "warnings": [w.as_dict() for w in warnings],
    }


def _phenomena_text(warnings: list[Warning]) -> str:
    if not warnings:
        return "Žiadne"
    text = ", ".join(f"{w.phenomenon} ({w.level}. st.)" for w in warnings)
    return text[:255]


@dataclass(frozen=True, kw_only=True)
class ShmuSensorDescription(SensorEntityDescription):
    """Popis senzora s funkciami na výpočet stavu a atribútov."""

    value_fn: Callable[[DistrictData, datetime], Any]
    attrs_fn: Callable[[DistrictData, datetime], dict[str, Any]] | None = None
    is_level: bool = False


def _day_level(day: int) -> ShmuSensorDescription:
    keys = {0: "level_today", 1: "level_tomorrow", 2: "level_day_after"}

    def attrs(data: DistrictData, _now: datetime) -> dict[str, Any]:
        level = data.day_levels.get(day, 0)
        day_date = data.day_dates.get(day)
        return {
            "date": day_date.isoformat() if day_date else None,
            **_level_attrs(level),
            **_warnings_attr(data.day_warnings(day)),
        }

    return ShmuSensorDescription(
        key=keys[day],
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, _now: data.day_levels.get(day, 0),
        attrs_fn=attrs,
        is_level=True,
    )


SENSORS: tuple[ShmuSensorDescription, ...] = (
    ShmuSensorDescription(
        key="level_current",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now: data.current_level(now),
        attrs_fn=lambda data, now: {
            **_level_attrs(data.current_level(now)),
            **_warnings_attr(data.active_warnings(now)),
        },
        is_level=True,
    ),
    _day_level(0),
    _day_level(1),
    _day_level(2),
    ShmuSensorDescription(
        key="active_warnings",
        icon="mdi:weather-cloudy-alert",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now: len(data.active_warnings(now)),
        attrs_fn=lambda data, now: _warnings_attr(data.active_warnings(now)),
    ),
    ShmuSensorDescription(
        key="active_phenomena",
        icon="mdi:weather-cloudy-alert",
        value_fn=lambda data, now: _phenomena_text(data.active_warnings(now)),
    ),
    ShmuSensorDescription(
        key="all_warnings",
        icon="mdi:calendar-alert",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, _now: len(data.warnings),
        attrs_fn=lambda data, _now: _warnings_attr(data.warnings),
    ),
    ShmuSensorDescription(
        key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data, _now: data.updated,
    ),
    ShmuSensorDescription(
        key="next_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data, _now: data.next_update,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ShmuConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(ShmuSensor(coordinator, desc) for desc in SENSORS)


class ShmuSensor(ShmuEntity, SensorEntity):
    """Senzor výstrah pre okres."""

    entity_description: ShmuSensorDescription

    def __init__(self, coordinator, description: ShmuSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data, dt_util.now())

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data, dt_util.now())

    @property
    def icon(self) -> str | None:
        if self.entity_description.is_level:
            return LEVEL_ICONS.get(self.native_value, "mdi:alert")
        return super().icon
