"""Česko – Český hydrometeorologický ústav (ČHMÚ).

ČHMÚ publikuje výstrahy (SIVS) v štandardnom formáte CAP 1.2 pre všetky
obce s rozšírenou pôsobnosťou (ORP, kód CISORP):
https://vystrahy-cr.chmi.cz/data2/XOCZ50_OKPR.xml
"""

from __future__ import annotations

import asyncio
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from ..models import AreaWarnings, ProviderData, Warning
from .base import Provider, ProviderFormatError

CAP_URL = "https://vystrahy-cr.chmi.cz/data2/XOCZ50_OKPR.xml"
NS = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}

# CAP severity -> stupeň (1 žltá, 2 oranžová, 3 červená); "Minor" = bez výstrahy
_SEVERITY_LEVEL = {"Moderate": 1, "Severe": 2, "Extreme": 3}


def _text(elem: ET.Element, tag: str) -> str:
    return (elem.findtext(f"cap:{tag}", "", NS) or "").strip()


def _dt(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _level(info: ET.Element, params: dict[str, str]) -> int:
    # awareness_level = "2; yellow; Moderate" (MeteoAlarm: 1 zelená … 4 červená)
    if match := re.match(r"\s*(\d)", params.get("awareness_level", "")):
        return max(0, int(match.group(1)) - 1)
    return _SEVERITY_LEVEL.get(_text(info, "severity"), 0)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_cap(xml_text: str, language: str, now: datetime | None = None) -> ProviderData:
    """Rozparsuje CAP dokument ČHMÚ na výstrahy podľa ORP."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as err:
        raise ProviderFormatError(f"CAP XML sa nedá rozparsovať: {err}") from err
    if root.tag != f"{{{NS['cap']}}}alert":
        raise ProviderFormatError("Dokument ČHMÚ nie je CAP alert")

    now = now or datetime.now(timezone.utc)
    infos = root.findall("cap:info", NS)
    if not infos:
        raise ProviderFormatError("CAP dokument ČHMÚ neobsahuje žiadne <info>")
    langs = {_text(i, "language").lower() for i in infos}
    lang = next((l for l in langs if l.startswith(language)), None) or next(
        (l for l in langs if l.startswith("cs")), sorted(langs)[0]
    )

    areas: dict[str, AreaWarnings] = {}
    for info in infos:
        if _text(info, "language").lower() != lang:
            continue
        if _text(info, "certainty") == "Unlikely":
            continue  # "Žádná výstraha …"
        params = {
            _text(p, "valueName"): _text(p, "value") for p in info.findall("cap:parameter", NS)
        }
        level = _level(info, params)
        if level <= 0:
            continue
        start = _dt(_text(info, "onset")) or _dt(_text(info, "effective"))
        end = _dt(_text(info, "expires")) or _dt(params.get("eventEndingTime", ""))
        if end is not None and end <= now:
            continue
        awareness_type = params.get("awareness_type", "")
        phenomenon_id = (
            awareness_type.split(";", 1)[1].strip()
            if ";" in awareness_type
            else _slug(_text(info, "event"))
        )
        codes = [
            _text(g, "value")
            for area in info.findall("cap:area", NS)
            for g in area.findall("cap:geocode", NS)
            if _text(g, "valueName") == "CISORP"
        ]
        for code in codes:
            areas.setdefault(code, AreaWarnings()).add(
                Warning(
                    phenomenon=_text(info, "event"),
                    phenomenon_id=phenomenon_id,
                    level=level,
                    start=start,
                    end=end,
                    description=_text(info, "description") or None,
                    instruction=_text(info, "instruction") or None,
                )
            )
    return ProviderData(areas=areas, tz=None, updated=_dt(_text(root, "sent")))


class ChmiProvider(Provider):
    country = "cz"
    name = "ČHMÚ"
    attribution = "Data: Český hydrometeorologický ústav (ČHMÚ)"
    url = "https://vystrahy-cr.chmi.cz/"
    timezone = "Europe/Prague"
    languages = ("cs", "en")

    @classmethod
    def source_language(cls, language: str) -> str:
        # slovenčine je bližšia čeština, ostatným jazykom angličtina
        if language in cls.languages:
            return language
        return "cs" if language == "sk" else "en"

    async def _async_fetch(self) -> ProviderData:
        text = await self._get_text(CAP_URL)
        data = await asyncio.get_running_loop().run_in_executor(
            None, parse_cap, text, self.language
        )
        data.tz = self.tz
        return data

