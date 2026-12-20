"""Poľsko – Instytut Meteorologii i Gospodarki Wodnej (IMGW-PIB).

IMGW publikuje meteorologické výstrahy cez verejné API (JSON) pre okresy
(powiaty) podľa kódu TERYT:
https://danepubliczne.imgw.pl/api/data/warningsmeteo
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from ..models import AreaWarnings, ProviderData, Warning
from .base import Provider, ProviderFormatError

API_URL = "https://danepubliczne.imgw.pl/api/data/warningsmeteo"
TZ = ZoneInfo("Europe/Warsaw")
_REQUIRED = ("nazwa_zdarzenia", "stopien", "obowiazuje_od", "obowiazuje_do", "teryt")


def _dt(value: str | None) -> datetime | None:
    """„2026-12-12 22:00:00“ v poľskom čase (výstrahy končia napr. o 00:00 = polnoc
    miestneho času); rok 9999 = do odvolania."""
    if not value:
        return None
    try:
        parsed = datetime.strptime(value.strip()[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if parsed.year >= 9999:
        return None
    return parsed.replace(tzinfo=TZ)


def _slug(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    ascii_text = "".join(c for c in norm if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", ascii_text.lower())


def parse_warnings(text: str, now: datetime | None = None) -> ProviderData:
    """Rozparsuje odpoveď API IMGW na výstrahy podľa okresov."""
    try:
        items = json.loads(text)
    except json.JSONDecodeError as err:
        raise ProviderFormatError(f"API IMGW nevrátilo JSON: {err}") from err
    # Keď nič neplatí, API nevráti prázdny zoznam, ale správu
    # {"message": "Brak ostrzeżeń meteorologicznych"}.
    if isinstance(items, dict) and set(items) == {"message"} and isinstance(items["message"], str):
        items = []
    if not isinstance(items, list):
        raise ProviderFormatError("API IMGW nevrátilo zoznam výstrah")

    now = now or datetime.now(timezone.utc)
    areas: dict[str, AreaWarnings] = {}
    published: list[datetime] = []
    for item in items:
        if not isinstance(item, dict) or any(key not in item for key in _REQUIRED):
            raise ProviderFormatError("Výstraha IMGW nemá očakávané polia")
        try:
            level = int(str(item["stopien"]).strip())
        except ValueError as err:
            raise ProviderFormatError(f"Neznámy stupeň výstrahy IMGW: {item['stopien']}") from err
        if level <= 0:
            continue
        end = _dt(item["obowiazuje_do"])
        if end is not None and end <= now:
            continue
        if sent := _dt(item.get("opublikowano")):
            published.append(sent)
        phenomenon = str(item["nazwa_zdarzenia"]).strip()
        try:
            probability = int(str(item.get("prawdopodobienstwo", "")).strip())
        except ValueError:
            probability = None
        description = (item.get("tresc") or "").strip() or None
        for code in item["teryt"] or []:
            areas.setdefault(str(code), AreaWarnings()).add(
                Warning(
                    phenomenon=phenomenon,
                    phenomenon_id=_slug(phenomenon),
                    level=min(level, 3),
                    start=_dt(item["obowiazuje_od"]),
                    end=end,
                    description=description,
                    probability=probability,
                )
            )
    return ProviderData(areas=areas, tz=TZ, updated=max(published, default=None))


class ImgwProvider(Provider):
    country = "pl"
    name = "IMGW-PIB"
    attribution = "Dane: Instytut Meteorologii i Gospodarki Wodnej – PIB (IMGW-PIB)"
    url = "https://meteo.imgw.pl/"
    timezone = "Europe/Warsaw"
    languages = ("pl",)

    async def _async_fetch(self) -> ProviderData:
        return parse_warnings(await self._get_text(API_URL))
