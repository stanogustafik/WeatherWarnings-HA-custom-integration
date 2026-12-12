"""Spoločný základ entít."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import WarningsCoordinator
from .providers import PROVIDERS


class WarningsEntity(CoordinatorEntity[WarningsCoordinator]):
    """Entita sledovanej lokality."""

    _attr_has_entity_name = True
    # Entita zostane dostupná aj mimo podporovaného územia (napr. Územie)
    requires_area = True

    def __init__(self, coordinator: WarningsCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Weather Warnings",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        return not self.requires_area or self.coordinator.data.supported

    @property
    def attribution(self) -> str | None:
        data = self.coordinator.data
        if data is None or data.country not in PROVIDERS:
            return None
        return PROVIDERS[data.country].attribution
