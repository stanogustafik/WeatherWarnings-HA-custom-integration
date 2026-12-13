"""Rakúsko – GeoSphere Austria (bývalý ZAMG).

Prehľad všetkých výstrah s obcami (Gemeindekennziffer), ktorých sa týkajú:
https://warnungen.zamg.at/wsapp/api/getWarnstatus

Texty výstrahy (dopady, odporúčania, meteorologická situácia) sa doťahujú
pre sledovanú obec cez:
https://warnungen.zamg.at/wsapp/api/getWarningsForCoords?lon=..&lat=..&lang=de|en

Stupne: 1 = žltá, 2 = oranžová, 3 = červená.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from ..geo import load_areas, point_inside
from ..models import AreaWarnings, ProviderData, Warning
from .base import Provider, ProviderError, ProviderFormatError

STATUS_URL = "https://warnungen.zamg.at/wsapp/api/getWarnstatus"
COORDS_URL = "https://warnungen.zamg.at/wsapp/api/getWarningsForCoords?lon={lon}&lat={lat}&lang={lang}"
TZ = ZoneInfo("Europe/Vienna")

# typ javu GeoSphere -> (kľúč javu, názov de, názov en)
_TYPES = {
    1: ("wind", "Wind", "Wind"),
    2: ("rain", "Regen", "Rain"),
    3: ("snow", "Schnee", "Snow"),
    4: ("black-ice", "Glatteis", "Black ice"),
    5: ("thunderstorm", "Gewitter", "Thunderstorms"),
    6: ("high-temperature", "Hitze", "Heat"),
    7: ("cold", "Kälte", "Cold"),
}


def _dt(value: object) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        return datetime.fromtimestamp(int(value), timezone.utc)
    except (TypeError, ValueError, OverflowError) as err:
        raise ProviderFormatError(f"Neznámy čas výstrahy GeoSphere: {value}") from err


def _phenomenon(wtype: object, language: str) -> tuple[str, str]:
    key, de, en = _TYPES.get(wtype, (f"geosphere-{wtype}", f"Warnung {wtype}", f"Warning {wtype}"))
    return (de if language == "de" else en), key


def parse_status(text: str, language: str = "de", now: datetime | None = None) -> ProviderData:
    """Rozparsuje getWarnstatus na výstrahy podľa obcí."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise ProviderFormatError(f"GeoSphere nevrátil JSON: {err}") from err
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        raise ProviderFormatError("GeoSphere: odpoveď nie je FeatureCollection")

    now = now or datetime.now(timezone.utc)
    areas: dict[str, AreaWarnings] = {}
    for feature in data["features"]:
        props = feature.get("properties") if isinstance(feature, dict) else None
        if not isinstance(props, dict) or any(
            key not in props for key in ("wtype", "wlevel", "start", "end", "gemeinden")
        ):
            raise ProviderFormatError("Výstraha GeoSphere nemá očakávané polia")
        try:
            level = int(props["wlevel"])
        except (TypeError, ValueError) as err:
            raise ProviderFormatError(f"Neznámy stupeň GeoSphere: {props['wlevel']}") from err
        if level <= 0:
            continue
        end = _dt(props["end"])
        if end is not None and end <= now:
            continue
        name, key = _phenomenon(props["wtype"], language)
        warning = Warning(
            phenomenon=name,
            phenomenon_id=key,
            level=min(level, 3),
            start=_dt(props["start"]),
            end=end,
        )
        for code in props["gemeinden"] or []:
            areas.setdefault(str(code), AreaWarnings()).add(warning)
    return ProviderData(areas=areas, tz=TZ)


def _text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.replace("\r\n", "\n").strip()
    return value or None


def apply_details(text: str, area: AreaWarnings) -> None:
    """Doplní texty z getWarningsForCoords k výstrahám obce (párovanie podľa typu a času)."""
    try:
        data = json.loads(text)
        items = data["properties"]["warnings"]
    except (json.JSONDecodeError, KeyError, TypeError) as err:
        raise ProviderFormatError(f"GeoSphere: neočakávaný detail výstrahy: {err}") from err
    for item in items or []:
        props = item.get("properties") or {}
        raw = props.get("rawinfo") or {}
        start, end = _dt(raw.get("start")), _dt(raw.get("end"))
        key = _phenomenon(raw.get("wtype"), "de")[1]
        for warning in area.warnings:
            if (warning.phenomenon_id, warning.start, warning.end) != (key, start, end):
                continue
            parts = [_text(props.get("meteotext")), _text(props.get("auswirkungen"))]
            warning.description = "\n\n".join(p for p in parts if p) or None
            warning.instruction = _text(props.get("empfehlungen"))


class GeoSphereProvider(Provider):
    country = "at"
    name = "GeoSphere Austria"
    attribution = "Daten: GeoSphere Austria"
    url = "https://warnungen.zamg.at/"
    timezone = "Europe/Vienna"
    languages = ("de", "en")

    @classmethod
    def source_language(cls, language: str) -> str:
        return "de" if language == "de" else "en"

    async def _async_fetch(self) -> ProviderData:
        return parse_status(await self._get_text(STATUS_URL), self.language)

    async def async_enrich(self, area_code: str, area: AreaWarnings) -> None:
        if all(w.description for w in area.warnings):
            return
        areas = load_areas(self.country)  # už načítané (v executore) pri určení územia
        if area_code not in areas:
            return
        lon, lat = point_inside(areas[area_code])
        try:
            text = await self._get_text(
                COORDS_URL.format(lon=round(lon, 5), lat=round(lat, 5), lang=self.language)
            )
        except ProviderError:
            return  # bez textov – samotné výstrahy platia
        apply_details(text, area)
