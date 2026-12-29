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

from . import texts
from .const import LEVEL_COLORS
from .coordinator import WarningsConfigEntry, WarningsCoordinator
from .entity import WarningsEntity
from .models import LocationData, Warning

LEVEL_ICONS = {
    0: "mdi:shield-check-outline",
    1: "mdi:alert-outline",
    2: "mdi:alert",
    3: "mdi:alert-octagon",
    4: "mdi:alert-octagram",
}


def _warnings_attr(warnings: list[Warning]) -> dict[str, Any]:
    return {
        "phenomena": [w.phenomenon for w in warnings],
        "warnings": [w.as_dict() for w in warnings],
    }


@dataclass(frozen=True, kw_only=True)
class WarningsSensorDescription(SensorEntityDescription):
    value_fn: Callable[[LocationData, datetime, str], Any]
    attrs_fn: Callable[..., dict[str, Any]] | None = None
    is_level: bool = False
    attrs_need_lang: bool = False  # attrs_fn dostane aj jazyk výstrah
    requires_area: bool = True


def _phenomena_text(data: LocationData, now: datetime, lang: str) -> str:
    warnings = data.active_warnings(now)
    if not warnings:
        return texts.text("none", lang)
    return texts.join([texts.label(w) for w in warnings])


def _area_text(data: LocationData, _now: datetime, lang: str) -> str:
    if not data.supported:
        return texts.text("outside", lang)
    return data.area_name or ""


def _next_warning(data: LocationData, now: datetime) -> Warning | None:
    return next(
        (w for w in data.upcoming_warnings(now) if w.start is not None and w.start > now),
        None,
    )


def _next_text(data: LocationData, now: datetime, lang: str) -> str:
    if (warning := _next_warning(data, now)) is None:
        return texts.text("none", lang)
    when = texts.when(warning.start, now, data.tz, lang)
    return texts.join([f"{texts.label(warning)} – {when}"])


def _next_attrs(data: LocationData, now: datetime) -> dict[str, Any]:
    if (warning := _next_warning(data, now)) is None:
        return {}
    return {"color": LEVEL_COLORS.get(warning.level), **warning.as_dict()}


def _situation_text(data: LocationData, now: datetime, lang: str) -> str:
    warnings = data.upcoming_warnings(now)
    if not warnings:
        return texts.text("none", lang)
    return texts.join([texts.label(w) for w in warnings])


def _situation_attrs(data: LocationData, now: datetime, lang: str) -> dict[str, Any]:
    """Celý text všetkých platných a budúcich výstrah (Markdown) – pre kartu Markdown."""
    warnings = data.upcoming_warnings(now)
    return {
        "text": "\n\n---\n\n".join(texts.details(w, data.tz, lang) for w in warnings)
        or texts.text("none", lang),
        **_warnings_attr(warnings),
    }


def _day_text(day: int, key: str) -> WarningsSensorDescription:
    """Všetky výstrahy dňa aj s časom: „Sneženie (2) celý deň, Vietor na horách (1) od 13:00“."""

    def value(data: LocationData, now: datetime, lang: str) -> str:
        warnings = data.day_warnings(day, now)
        if not warnings:
            return texts.text("none", lang)
        _date, start, end = data.day_bounds(day, now)
        return texts.join(
            [
                f"{texts.label(w)} {texts.day_span(w, start, end, data.tz, lang)}"
                for w in warnings
            ]
        )

    def attrs(data: LocationData, now: datetime) -> dict[str, Any]:
        day_date, _start, _end = data.day_bounds(day, now)
        level = data.day_level(day, now)
        return {
            "date": day_date.isoformat(),
            "level": level,
            "color": LEVEL_COLORS.get(level),
            **_warnings_attr(data.day_warnings(day, now)),
        }

    return WarningsSensorDescription(
        key=key, icon="mdi:calendar-alert", value_fn=value, attrs_fn=attrs
    )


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
        key="active_phenomena",
        icon="mdi:weather-cloudy-alert",
        value_fn=_phenomena_text,
        attrs_fn=lambda data, now: _warnings_attr(data.active_warnings(now)),
    ),
    _day_text(0, "warnings_today"),
    _day_text(1, "warnings_tomorrow"),
    _day_text(2, "warnings_day_after"),
    WarningsSensorDescription(
        key="situation",
        icon="mdi:text-box-outline",
        value_fn=_situation_text,
        attrs_fn=_situation_attrs,
        attrs_need_lang=True,
    ),
    WarningsSensorDescription(
        key="next_warning",
        icon="mdi:clock-alert-outline",
        value_fn=_next_text,
        attrs_fn=_next_attrs,
    ),
    WarningsSensorDescription(
        key="active_warnings",
        icon="mdi:weather-cloudy-alert",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, now, _lang: len(data.active_warnings(now)),
        attrs_fn=lambda data, now: _warnings_attr(data.active_warnings(now)),
    ),
    WarningsSensorDescription(
        key="all_warnings",
        icon="mdi:calendar-alert",
        entity_category=EntityCategory.DIAGNOSTIC,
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
        return self.coordinator.language

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(
            self.coordinator.data, dt_util.utcnow(), self._lang
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        desc = self.entity_description
        if desc.attrs_fn is None:
            return None
        if desc.attrs_need_lang:
            return desc.attrs_fn(self.coordinator.data, dt_util.utcnow(), self._lang)
        return desc.attrs_fn(self.coordinator.data, dt_util.utcnow())

    @property
    def icon(self) -> str | None:
        if self.entity_description.is_level:
            if self.native_value is None:  # no data: do not suggest a warning
                return "mdi:shield-off-outline"
            return LEVEL_ICONS.get(self.native_value, "mdi:alert")
        return super().icon
