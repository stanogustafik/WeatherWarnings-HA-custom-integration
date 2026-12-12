"""Spoločný základ entít."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BASE_URL, DOMAIN
from .coordinator import ShmuCoordinator


class ShmuEntity(CoordinatorEntity[ShmuCoordinator]):
    """Entita naviazaná na okres."""

    _attr_has_entity_name = True
    _attr_attribution = "Dáta: Slovenský hydrometeorologický ústav (SHMÚ)"

    def __init__(self, coordinator: ShmuCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.code}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.code)},
            name=f"SHMÚ výstrahy {coordinator.district_name}",
            manufacturer="SHMÚ",
            model="Meteorologické výstrahy – okres",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=f"{BASE_URL}/sk/?page=987",
        )
