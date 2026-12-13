"""Nemecko – Deutscher Wetterdienst (DWD).

DWD publikuje všetky platné výstrahy pre výstražné oblasti (Warnzellen, okresy)
v jednom súbore JSONP, ktorý používa aj ich webová mapa:
https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json

Stupne DWD: 1 = predbežná informácia (ignoruje sa), 2 = výstraha (žltá),
3 = výrazné počasie (oranžová), 4 = nebezpečné počasie (červená),
5 = extrémne nebezpečné počasie (fialová); horúčava 10 (silná tepelná záťaž)
a 11 (extrémna tepelná záťaž).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from ..models import AreaWarnings, ProviderData, Warning
from .base import Provider, ProviderFormatError

API_URL = "https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json"
TZ = ZoneInfo("Europe/Berlin")

# stupeň DWD -> stupeň integrácie (1–4)
_LEVELS = {2: 1, 3: 2, 4: 3, 5: 4, 10: 2, 11: 3}

# typ javu DWD -> kľúč javu (ak názov udalosti nepoznáme, preloží sa podľa neho)
_TYPES = {
    0: "thunderstorm",
    1: "wind",
    2: "rain",
    3: "snow",
    4: "fog",
    5: "cold",
    6: "black-ice",
    7: "thaw",
    8: "high-temperature",
    9: "uv",
}

# Spojené oblasti „Kreis und Stadt X“ (1xxxxx000) sú na mape DWD ako 9xxxxx999;
# niekoľko oblastí má v JSON starší kód.
_ALIASES = {
    "105354000": "105334000",  # StädteRegion Aachen
    "103152000": "103159000",  # Kreis Göttingen (pred zlúčením)
    "103156000": "103159000",  # Kreis Göttingen (bývalý Osterode am Harz)
}

_SMALL = {"mit", "und", "oder", "durch", "von", "in", "im", "am", "über", "bis", "auf"}


def area_codes(cell: str) -> tuple[str, ...]:
    """Kódy v data/de.json, pod ktorými sa výstrahy oblasti uložia.

    Oblasť 1xxxxx000 sa uloží aj ako 9xxxxx999 – ak taká spojená oblasť na mape
    nie je, druhý kód sa jednoducho nepoužije.
    """
    if cell in _ALIASES:
        return (_ALIASES[cell],)
    if cell.startswith("1") and cell.endswith("000"):
        return (cell, "9" + cell[1:6] + "999")
    return (cell,)


def event_name(event: str) -> str:
    """„SCHWERES GEWITTER mit HEFTIGEM STARKREGEN“ -> „Schweres Gewitter mit heftigem Starkregen“.

    DWD píše názvy veľkými písmenami. Podstatné mená ostanú s veľkým písmenom,
    spojky a predložky malým, prídavné mená (slovo pred ďalším slovom) malým okrem
    prvého slova.
    """
    words = event.split()
    result = []
    for i, word in enumerate(words):
        lower = word.lower()
        nxt = words[i + 1].lower() if i + 1 < len(words) else None
        if i > 0 and (lower in _SMALL or (nxt is not None and nxt not in _SMALL)):
            result.append(lower)
        elif "-" in word:
            result.append(
                "-".join(
                    part if len(part) <= 2 else part[:1] + part[1:].lower()
                    for part in word.split("-")
                )
            )
        else:
            result.append(word[:1] + word[1:].lower())
    return " ".join(result)


def _dt(value: object) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        return datetime.fromtimestamp(int(value) / 1000, timezone.utc)
    except (TypeError, ValueError, OverflowError) as err:
        raise ProviderFormatError(f"Neznámy čas výstrahy DWD: {value}") from err


def _altitude(item: dict) -> str | None:
    low, high = item.get("altitudeStart"), item.get("altitudeEnd")
    if low not in (None, 0) and high not in (None, 0, 3000):
        return f"{low}–{high} m"
    if low not in (None, 0):
        return f"> {low} m"
    if high not in (None, 0, 3000):
        return f"< {high} m"
    return None


def _clean(text: object) -> str | None:
    if not isinstance(text, str):
        return None
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text).strip()
    return text or None


def parse_warnings(text: str, now: datetime | None = None) -> ProviderData:
    """Rozparsuje JSONP DWD na výstrahy podľa výstražných oblastí."""
    start, end = text.find("("), text.rfind(")")
    payload = text[start + 1 : end] if start != -1 and end > start else text
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as err:
        raise ProviderFormatError(f"DWD nevrátil JSON: {err}") from err
    if not isinstance(data, dict) or not isinstance(data.get("warnings"), dict):
        raise ProviderFormatError("DWD JSON nemá kľúč „warnings“")

    now = now or datetime.now(timezone.utc)
    areas: dict[str, AreaWarnings] = {}
    for cell, items in data["warnings"].items():
        if not isinstance(items, list):
            raise ProviderFormatError("DWD JSON: výstrahy oblasti nie sú zoznam")
        for item in items:
            if not isinstance(item, dict) or "level" not in item or "event" not in item:
                raise ProviderFormatError("Výstraha DWD nemá očakávané polia")
            level = _LEVELS.get(item["level"])
            if level is None:
                continue  # predbežná informácia alebo neznámy stupeň
            stop = _dt(item.get("end"))
            if stop is not None and stop <= now:
                continue
            altitude = _altitude(item)
            warning = Warning(
                phenomenon=event_name(str(item["event"])),
                phenomenon_id=_TYPES.get(item.get("type"), f"dwd-{item.get('type')}"),
                level=level,
                start=_dt(item.get("start")),
                end=stop,
                value_label="Höhe" if altitude else None,
                value=altitude,
                description=_clean(item.get("description")),
                instruction=_clean(item.get("instruction")),
            )
            for code in area_codes(str(cell)):
                areas.setdefault(code, AreaWarnings()).add(warning)
    return ProviderData(areas=areas, tz=TZ, updated=_dt(data.get("time")))


class DwdProvider(Provider):
    country = "de"
    name = "DWD"
    attribution = "Daten: Deutscher Wetterdienst (DWD)"
    url = "https://www.dwd.de/DE/wetter/warnungen_gemeinden/warnWetter_node.html"
    timezone = "Europe/Berlin"
    languages = ("de",)

    async def _async_fetch(self) -> ProviderData:
        return parse_warnings(await self._get_text(API_URL))
