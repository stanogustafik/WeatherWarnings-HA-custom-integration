"""Binárne senzory výstrah SHMÚ."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import ShmuConfigEntry, ShmuCoordinator
from .entity import ShmuEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ShmuConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ShmuWarningBinarySensor(coordinator, "warning_active"),
            ShmuWarningBinarySensor(coordinator, "warning_today", day=0),
            ShmuWarningBinarySensor(coordinator, "warning_tomorrow", day=1),
        ]
    )


class ShmuWarningBinarySensor(ShmuEntity, BinarySensorEntity):
    """Zapnutý, ak je v okrese výstraha (teraz / v daný deň)."""

    _attr_device_class = BinarySensorDeviceClass.SAFETY

    def __init__(
        self, coordinator: ShmuCoordinator, key: str, day: int | None = None
    ) -> None:
        super().__init__(coordinator, key)
        self._day = day

    @property
    def is_on(self) -> bool:
        data = self.coordinator.data
        if self._day is None:
            return bool(data.active_warnings(dt_util.now()))
        return data.day_levels.get(self._day, 0) > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if self._day is None:
            warnings = data.active_warnings(dt_util.now())
            level = max((w.level for w in warnings), default=0)
        else:
            warnings = data.day_warnings(self._day)
            level = data.day_levels.get(self._day, 0)
        return {
            "level": level,
            "phenomena": [w.phenomenon for w in warnings],
        }
