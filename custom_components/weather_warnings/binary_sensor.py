"""Binárne senzory výstrah."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import WarningsConfigEntry, WarningsCoordinator
from .entity import WarningsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WarningsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            WarningBinarySensor(coordinator, "warning_active"),
            WarningBinarySensor(coordinator, "warning_today", day=0),
            WarningBinarySensor(coordinator, "warning_tomorrow", day=1),
        ]
    )


class WarningBinarySensor(WarningsEntity, BinarySensorEntity):
    """Zapnutý (Áno), ak v lokalite platí výstraha – teraz / v daný deň."""

    _attr_icon = "mdi:alert-circle-outline"

    def __init__(
        self, coordinator: WarningsCoordinator, key: str, day: int | None = None
    ) -> None:
        super().__init__(coordinator, key)
        self._day = day

    @property
    def is_on(self) -> bool:
        data, now = self.coordinator.data, dt_util.utcnow()
        if self._day is None:
            return bool(data.active_warnings(now))
        return data.day_level(self._day, now) > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data, now = self.coordinator.data, dt_util.utcnow()
        if self._day is None:
            warnings = data.active_warnings(now)
            level = data.current_level(now)
        else:
            warnings = data.day_warnings(self._day, now)
            level = data.day_level(self._day, now)
        return {"level": level, "phenomena": [w.phenomenon for w in warnings]}
