"""Kalendár výstrah – každá výstraha je udalosť s časom od–do."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import texts
from .coordinator import WarningsConfigEntry, WarningsCoordinator
from .entity import WarningsEntity
from .models import Warning

# výstraha „do odvolania“ sa v kalendári zobrazí na tento čas
OPEN_END = timedelta(days=1)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WarningsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([WarningsCalendar(entry.runtime_data)])


class WarningsCalendar(WarningsEntity, CalendarEntity):
    _attr_icon = "mdi:calendar-alert"

    def __init__(self, coordinator: WarningsCoordinator) -> None:
        super().__init__(coordinator, "calendar")

    def _event(self, warning: Warning, now: datetime) -> CalendarEvent:
        data, lang = self.coordinator.data, self.coordinator.language
        start = warning.start or data.updated or now
        end = warning.end or max(start, now) + OPEN_END
        level = texts.text("level", lang, n=str(warning.level))
        details = [
            f"{warning.value_label}: {warning.value}" if warning.value else None,
            texts.text("probability", lang, p=str(warning.probability))
            if warning.probability is not None
            else None,
            warning.description,
            warning.instruction,
        ]
        return CalendarEvent(
            start=start,
            end=end,
            summary=f"{warning.phenomenon} ({level})",
            description="\n\n".join(d for d in details if d) or None,
            location=data.area_name,
            uid=f"{self.coordinator.config_entry.entry_id}-{warning.phenomenon_id}"
            f"-{warning.level}-{start.isoformat()}",
        )

    @property
    def event(self) -> CalendarEvent | None:
        """Práve platná výstraha (najvyšší stupeň), inak najbližšia budúca."""
        now = dt_util.utcnow()
        data = self.coordinator.data
        warning = next(iter(data.active_warnings(now)), None) or next(
            iter(data.upcoming_warnings(now)), None
        )
        return self._event(warning, now) if warning else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        now = dt_util.utcnow()
        events = [self._event(w, now) for w in self.coordinator.data.upcoming_warnings(now)]
        return [e for e in events if e.start < end_date and e.end > start_date]
