"""Výstrahy z MeteoAlarmu – Chorvátsko (DHMZ), Slovinsko (ARSO), Ukrajina (UHMC).

MeteoAlarm (EUMETNET) zbiera výstrahy národných meteorologických služieb vo formáte
CAP 1.2. JSON API vracia všetky výstrahy krajiny naraz, každú v jazyku krajiny
aj v angličtine:

    https://feeds.meteoalarm.org/api/v1/warnings/feeds-<krajina>

V zozname môžu byť aj už neplatné výstrahy a staršie verzie výstrah (msgType
Update s odkazom v `references`) – tie sa vynechajú.

Územie výstrahy sa určí podľa krajiny:
  * HR – kód EMMA_ID županije,
  * UA – anglické názvy oblastí v areaDesc („Kyiv oblast and city, Lviv oblast“),
  * SI – meteorologické výstrahy podľa regiónu („Slovenija / osrednja“); povodňové
    výstrahy (povodia riek) a výstrahy pre more majú iba polygón, preto sa priradia
    podľa polohy sledovaného miesta.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from ..models import AreaWarnings, PolygonWarning, ProviderData, Warning
from ..phenomena import phenomenon_name
from .base import Provider, ProviderFormatError

API_URL = "https://feeds.meteoalarm.org/api/v1/warnings/feeds-{feed}"

# MeteoAlarm awareness_type -> kľúč javu (tabuľka phenomena.py)
AWARENESS_TYPES = {
    "1": "wind",
    "2": "snow-ice",
    "3": "thunderstorm",
    "4": "fog",
    "5": "high-temperature",
    "6": "low-temperature",
    "7": "coastalevent",
    "8": "forest-fire",
    "9": "avalanches",
    "10": "rain",
    "12": "flooding",
    "13": "rain-flood",
}


def _dt(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.strip())
    except ValueError:
        return None


def _params(info: dict) -> dict[str, str]:
    return {
        str(p.get("valueName", "")): str(p.get("value", ""))
        for p in info.get("parameter") or []
        if isinstance(p, dict)
    }


def _level(params: dict[str, str]) -> int:
    """awareness_level „2; yellow; Moderate“ (1 zelená … 4 červená) -> 0 … 3."""
    match = re.match(r"\s*(\d)", params.get("awareness_level", ""))
    return max(0, int(match.group(1)) - 1) if match else 0


def _phenomenon_id(params: dict[str, str], event: str) -> str:
    """awareness_type „1; Wind“ -> „wind“."""
    number, _sep, name = params.get("awareness_type", "").partition(";")
    if (key := AWARENESS_TYPES.get(number.strip())) is not None:
        return key
    return re.sub(r"[^a-z0-9]+", "-", (name or event).lower()).strip("-")


def _rings(area: dict) -> tuple[tuple[tuple[float, float], ...], ...]:
    """CAP polygón „lat,lon lat,lon …“ -> kružnice (lon, lat)."""
    rings = []
    for polygon in area.get("polygon") or []:
        points = []
        for pair in str(polygon).split():
            lat, _sep, lon = pair.partition(",")
            try:
                points.append((float(lon), float(lat)))
            except ValueError:
                continue
        if len(points) >= 3:
            rings.append(tuple(points))
    return tuple(rings)


def _superseded(alerts: list[dict]) -> set[str]:
    """Identifikátory výstrah nahradených novšou verziou (references = „sender,id,sent …“)."""
    result: set[str] = set()
    for alert in alerts:
        for reference in str(alert.get("references") or "").split():
            parts = reference.split(",")
            if len(parts) >= 2:
                result.add(parts[1])
    return result


class MeteoAlarmProvider(Provider):
    """Spoločný základ krajín, ktorých výstrahy čítame z MeteoAlarmu."""

    feed: str  # názov kanála MeteoAlarmu, napr. "croatia"

    def area_codes(self, area: dict) -> list[str] | None:
        """Kódy území (data/<krajina>.json) pre jedno územie výstrahy.

        None = územie nemá kód – výstraha sa priradí podľa polygónu."""
        raise NotImplementedError

    def _info(self, alert: dict) -> tuple[dict | None, dict | None]:
        """(info v jazyku zdroja, anglické info) jednej výstrahy."""
        infos = [i for i in alert.get("info") or [] if isinstance(i, dict)]
        by_lang = {str(i.get("language", "")).lower(): i for i in infos}
        english = next((i for lang, i in by_lang.items() if lang.startswith("en")), None)
        chosen = next(
            (i for lang, i in by_lang.items() if lang.startswith(self.language)), None
        ) or next(
            (i for lang, i in by_lang.items() if lang.startswith(self.languages[0])), None
        )
        return chosen or english or (infos[0] if infos else None), english

    def parse(self, text: str, now: datetime | None = None) -> ProviderData:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as err:
            raise ProviderFormatError(f"MeteoAlarm nevrátil JSON: {err}") from err
        if not isinstance(data, dict) or not isinstance(data.get("warnings"), list):
            raise ProviderFormatError("MeteoAlarm nevrátil zoznam výstrah")

        now = now or datetime.now(timezone.utc)
        alerts = [w.get("alert") for w in data["warnings"] if isinstance(w, dict)]
        if any(not isinstance(a, dict) or "info" not in a for a in alerts):
            raise ProviderFormatError("Výstraha MeteoAlarmu nemá očakávané polia")
        superseded = _superseded(alerts)

        areas: dict[str, AreaWarnings] = {}
        polygons: list[PolygonWarning] = []
        published: list[datetime] = []
        for alert in alerts:
            if alert.get("identifier") in superseded or alert.get("msgType") == "Cancel":
                continue
            if alert.get("status", "Actual") != "Actual":
                continue
            info, english = self._info(alert)
            if info is None:
                continue
            params = _params(info)
            level = _level(params)
            start = _dt(info.get("onset")) or _dt(info.get("effective"))
            end = _dt(info.get("expires"))
            if level <= 0 or (end is not None and end <= now):
                continue
            if sent := _dt(alert.get("sent")):
                published.append(sent)
            event = str(info.get("event") or "").strip()
            phenomenon_id = _phenomenon_id(params, event)
            warning = Warning(
                phenomenon=event,
                phenomenon_id=phenomenon_id,
                level=level,
                start=start,
                end=end,
                description=str(info.get("description") or "").strip() or None,
                instruction=str(info.get("instruction") or "").strip() or None,
            )
            # čistý názov javu („Vjetar“ namiesto „Žuto upozorenje za vjetar“) v jazyku
            # zdroja – aj keď výstraha je len po anglicky (povodne ARSO)
            if name := phenomenon_name(warning, self.language):
                warning.phenomenon = name

            # územia: kódy z anglickej verzie (názvy oblastí UA), polygóny z ktorejkoľvek
            for area in (english or info).get("area") or []:
                codes = self.area_codes(area)
                if codes:
                    for code in codes:
                        areas.setdefault(code, AreaWarnings()).add(warning)
                elif codes is None and (rings := _rings(area)):
                    polygons.append(PolygonWarning(rings, warning))
        return ProviderData(
            areas=areas,
            tz=self.tz,
            updated=max(published, default=None),
            polygon_warnings=polygons,
        )

    async def _async_fetch(self) -> ProviderData:
        return self.parse(await self._get_text(API_URL.format(feed=self.feed)))


class DhmzProvider(MeteoAlarmProvider):
    country = "hr"
    name = "DHMZ"
    attribution = "Data: Državni hidrometeorološki zavod (DHMZ) via MeteoAlarm"
    url = "https://meteo.hr/naslovnica-upozorenja.php?tab=upozorenja"
    timezone = "Europe/Zagreb"
    languages = ("hr", "en")
    feed = "croatia"

    @classmethod
    def source_language(cls, language: str) -> str:
        return "hr" if language == "hr" else "en"

    def area_codes(self, area: dict) -> list[str] | None:
        # EMMA_ID HR011 … HR031 = županije; HR801 … HR806 = morské oblasti (nesledujeme)
        codes = [
            str(g.get("value"))
            for g in area.get("geocode") or []
            if isinstance(g, dict) and g.get("valueName") == "EMMA_ID"
        ]
        return [c for c in codes if c.startswith("HR0")]


# ARSO areaDesc (sl aj en) -> kód regiónu (data/si.json)
SI_REGIONS = {
    "slovenija / severozahod": "severozahod",
    "slovenija / jugozahod": "jugozahod",
    "slovenija / osrednja": "osrednja",
    "slovenija / severovzhod": "severovzhod",
    "slovenija / jugovzhod": "jugovzhod",
    "slovenia / north-west": "severozahod",
    "slovenia / south-west": "jugozahod",
    "slovenia / central": "osrednja",
    "slovenia / north-east": "severovzhod",
    "slovenia / south-east": "jugovzhod",
}


class ArsoProvider(MeteoAlarmProvider):
    country = "si"
    name = "ARSO"
    attribution = "Data: Agencija Republike Slovenije za okolje (ARSO) via MeteoAlarm"
    url = "https://meteo.arso.gov.si/met/sl/warning/"
    timezone = "Europe/Ljubljana"
    languages = ("sl", "en")
    feed = "slovenia"

    @classmethod
    def source_language(cls, language: str) -> str:
        return "sl" if language == "sl" else "en"

    def area_codes(self, area: dict) -> list[str] | None:
        code = SI_REGIONS.get(str(area.get("areaDesc", "")).strip().lower())
        # región -> kód; povodie rieky alebo more -> podľa polygónu
        return [code] if code else None


# anglické názvy v areaDesc UHMC -> kód oblasti (ISO 3166-2 bez „UA-“, data/ua.json)
UA_OBLASTS: dict[str, tuple[str, ...]] = {
    "autonomous republic of crimea": ("43",),
    "sevastopol": ("40",),
    "sevastopol city": ("40",),
    "cherkasy oblast": ("71",),
    "chernihiv oblast": ("74",),
    "chernivtsi oblast": ("77",),
    "dnipropetrovsk oblast": ("12",),
    "donetsk oblast": ("14",),
    "ivano-frankivsk oblast": ("26",),
    "kharkiv oblast": ("63",),
    "kherson oblast": ("65",),
    "khmelnytskyi oblast": ("68",),
    "kirovohrad oblast": ("35",),
    "kyiv oblast and city": ("32", "30"),
    "kyiv oblast": ("32",),
    "kyiv city": ("30",),
    "luhansk oblast": ("09",),
    "lviv oblast": ("46",),
    "mykolaiv oblast": ("48",),
    "odessa oblast": ("51",),
    "odesa oblast": ("51",),
    "poltava oblast": ("53",),
    "rivne oblast": ("56",),
    "sumy oblast": ("59",),
    "ternopil oblast": ("61",),
    "vinnytsia oblast": ("05",),
    "volyn oblast": ("07",),
    "zakarpattia oblast": ("21",),
    "zaporizhia oblast": ("23",),
    "zaporizhzhia oblast": ("23",),
    "zhytomyr oblast": ("18",),
}


def ua_names(area: dict) -> list[str]:
    return [n.strip().lower() for n in str(area.get("areaDesc", "")).split(",") if n.strip()]


class UhmcProvider(MeteoAlarmProvider):
    country = "ua"
    name = "UHMC"
    attribution = "Data: Ukrainian Hydrometeorological Center (UHMC) via MeteoAlarm"
    url = "https://www.meteo.gov.ua/"
    timezone = "Europe/Kyiv"
    languages = ("uk", "en")
    feed = "ukraine"

    @classmethod
    def source_language(cls, language: str) -> str:
        return "uk" if language == "uk" else "en"

    def area_codes(self, area: dict) -> list[str] | None:
        # morské oblasti (Danube Delta, Port of Odessa …) nemajú kód – vynechajú sa
        codes: list[str] = []
        for name in ua_names(area):
            for code in UA_OBLASTS.get(name, ()):
                if code not in codes:
                    codes.append(code)
        return codes
