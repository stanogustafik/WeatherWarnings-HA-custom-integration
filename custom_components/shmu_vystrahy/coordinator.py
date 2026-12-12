"""Koordinátor aktualizácie dát pre jeden okres."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ShmuClient, ShmuConnectionError
from .const import (
    CONF_DESCRIPTIONS,
    CONF_DISTRICT,
    CONF_SCAN_INTERVAL,
    DAYS,
    DEFAULT_DESCRIPTIONS,
    DEFAULT_SCAN_INTERVAL,
    DISTRICTS,
    DOMAIN,
)
from .parser import TZ, ShmuParseError, Warning

_LOGGER = logging.getLogger(__name__)

type ShmuConfigEntry = ConfigEntry[ShmuCoordinator]


@dataclass(slots=True)
class DistrictData:
    """Výstrahy pre jeden okres."""

    code: str
    name: str
    # najvyšší stupeň podľa SHMÚ pre deň 0 (dnes), 1, 2
    day_levels: dict[int, int] = field(default_factory=dict)
    day_dates: dict[int, date | None] = field(default_factory=dict)
    warnings: list[Warning] = field(default_factory=list)
    updated: datetime | None = None
    next_update: datetime | None = None

    def active_warnings(self, now: datetime) -> list[Warning]:
        """Výstrahy platné v danom čase, zoradené od najvyššieho stupňa."""
        return sorted(
            (w for w in self.warnings if w.is_active(now)),
            key=lambda w: (-w.level, w.start or now),
        )

    def current_level(self, now: datetime) -> int:
        """Najvyšší stupeň práve platných výstrah."""
        return max((w.level for w in self.active_warnings(now)), default=0)

    def day_warnings(self, day: int) -> list[Warning]:
        """Výstrahy, ktoré zasahujú do daného dňa."""
        day_date = self.day_dates.get(day)
        if day_date is None:
            day_date = (dt_util.now(TZ) + timedelta(days=day)).date()
        start = datetime.combine(day_date, datetime.min.time(), TZ)
        end = start + timedelta(days=1)
        return sorted(
            (w for w in self.warnings if w.overlaps_day(start, end)),
            key=lambda w: (-w.level, w.start or start),
        )

    def boundaries_after(self, now: datetime) -> list[datetime]:
        """Najbližšie časy začiatku/konca výstrah (na prepočet stavu)."""
        times = {
            t
            for w in self.warnings
            for t in (w.start, w.end)
            if t is not None and t > now
        }
        return sorted(times)


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d.%m.%Y").date()
    except ValueError:
        return None


class ShmuCoordinator(DataUpdateCoordinator[DistrictData]):
    """Pravidelne načítava výstrahy SHMÚ pre jeden okres."""

    config_entry: ShmuConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ShmuConfigEntry, client: ShmuClient
    ) -> None:
        self.client = client
        self.code: str = entry.data[CONF_DISTRICT]
        self.district_name: str = DISTRICTS.get(self.code, self.code)
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{self.code}",
            update_interval=timedelta(minutes=interval),
        )
        self._unsub_boundary: CALLBACK_TYPE | None = None

    @property
    def fetch_descriptions(self) -> bool:
        return self.config_entry.options.get(CONF_DESCRIPTIONS, DEFAULT_DESCRIPTIONS)

    async def _async_update_data(self) -> DistrictData:
        try:
            pages = await self.client.async_get_pages()
        except ShmuConnectionError as err:
            raise UpdateFailed(f"Nedá sa pripojiť k SHMÚ: {err}") from err
        except ShmuParseError as err:
            raise UpdateFailed(f"Neočakávaný formát stránky SHMÚ: {err}") from err

        data = DistrictData(code=self.code, name=self.district_name)
        today_page = pages.get(0)
        if today_page is not None:
            data.updated = today_page.updated
            data.next_update = today_page.next_update

        seen: dict[tuple, Warning] = {}
        for day in range(DAYS):
            page = pages.get(day)
            if page is None:
                continue
            data.day_dates[day] = _parse_date(page.date)
            # stupeň dňa z vlastnej stránky dňa, inak z malých máp dnešnej stránky
            levels = page.levels.get(day)
            if levels is None and today_page is not None:
                levels = today_page.levels.get(day)
            data.day_levels[day] = (levels or {}).get(self.code, 0)
            for warning in page.warnings.get(self.code, []):
                seen.setdefault(warning.key, warning)

        if self.fetch_descriptions and (seen or any(data.day_levels.values())):
            try:
                detailed = await self.client.async_get_popup(self.code)
            except (ShmuConnectionError, ShmuParseError) as err:
                _LOGGER.debug("Detail výstrah pre %s sa nepodarilo načítať: %s", self.code, err)
            else:
                for warning in detailed:
                    if warning.key in seen:
                        existing = seen[warning.key]
                        existing.description = warning.description
                        if existing.value is None:
                            existing.value_label = warning.value_label
                            existing.value = warning.value
                    else:
                        seen[warning.key] = warning

        data.warnings = sorted(
            seen.values(), key=lambda w: (w.start or datetime.max.replace(tzinfo=TZ), -w.level)
        )
        self._schedule_boundary(data)
        return data

    @callback
    def _schedule_boundary(self, data: DistrictData) -> None:
        """Naplánuje prepočet entít v čase začiatku/konca najbližšej výstrahy."""
        if self._unsub_boundary is not None:
            self._unsub_boundary()
            self._unsub_boundary = None
        upcoming = data.boundaries_after(dt_util.now())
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
        if self._unsub_boundary is not None:
            self._unsub_boundary()
            self._unsub_boundary = None
        await super().async_shutdown()
