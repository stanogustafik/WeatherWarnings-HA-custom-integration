"""Slovensko – Slovenský hydrometeorologický ústav (SHMÚ).

SHMÚ nemá verejné API pre okresné výstrahy. Dáta sa čítajú zo stránky výstrah
(inline JavaScript s mapou a tooltipmi) a z detailu okresu – viď shmu_parser.
"""

from __future__ import annotations

import asyncio
import logging

from ..models import AreaWarnings, ProviderData
from .base import Provider, ProviderError, ProviderFormatError
from .shmu_parser import ShmuParseError, parse_page, parse_popup

_LOGGER = logging.getLogger(__name__)

PAGE_URL = "https://www.shmu.sk/sk/?page=987&id=&d={day}"
POPUP_URL = "https://www.shmu.sk/popups/meteo/vystrahy.php?region={code}&page=987"
DAYS = 3


class ShmuProvider(Provider):
    country = "sk"
    name = "SHMÚ"
    attribution = "Dáta: Slovenský hydrometeorologický ústav (SHMÚ)"
    url = "https://www.shmu.sk/sk/?page=987"
    timezone = "Europe/Bratislava"
    languages = ("sk",)  # anglická verzia webu SHMÚ je preložená len čiastočne

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._details: dict[str, list] = {}

    async def _async_fetch(self) -> ProviderData:
        texts = await asyncio.gather(
            *(self._get_text(PAGE_URL.format(day=day)) for day in range(DAYS))
        )
        try:
            pages = [parse_page(text, day) for day, text in enumerate(texts)]
        except ShmuParseError as err:
            raise ProviderFormatError(str(err)) from err

        areas: dict[str, AreaWarnings] = {}
        for page in pages:
            for code, warnings in page.warnings.items():
                area = areas.setdefault(code, AreaWarnings(day_levels={}))
                for warning in warnings:
                    area.add(warning)
        for day in range(DAYS):
            levels = pages[day].levels.get(day) or pages[0].levels.get(day) or {}
            for code, level in levels.items():
                area = areas.setdefault(code, AreaWarnings(day_levels={}))
                area.day_levels[day] = level
        for area in areas.values():
            for day in range(DAYS):
                area.day_levels.setdefault(day, 0)

        self._details = {}
        return ProviderData(
            areas=areas,
            tz=self.tz,
            updated=pages[0].updated,
            next_update=pages[0].next_update,
        )

    async def async_enrich(self, area_code: str, area: AreaWarnings) -> None:
        """Doplní plný text výstrah z detailu okresu (raz za stiahnutie dát)."""
        if not area.warnings:
            return
        if area_code not in self._details:
            try:
                text = await self._get_text(POPUP_URL.format(code=area_code))
                self._details[area_code] = parse_popup(text)
            except (ProviderError, ShmuParseError) as err:
                _LOGGER.debug("Detail výstrah pre %s sa nepodarilo načítať: %s", area_code, err)
                self._details[area_code] = []
        by_key = {w.key: w for w in self._details[area_code]}
        for warning in area.warnings:
            if (detail := by_key.get(warning.key)) is not None:
                warning.description = detail.description
                if warning.value is None:
                    warning.value_label = detail.value_label
                    warning.value = detail.value
