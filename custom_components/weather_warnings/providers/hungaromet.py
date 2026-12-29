"""Výstrahy HungaroMetu (Maďarsko) z otvorených dát odp.met.hu.

HungaroMet publikuje päť produktov, každý po maďarsky (h) a po anglicky (e):

    wa?x – výstrahy na najbližšie 3 hodiny pre okresy (járás, kód 101 … 2006),
    wb?x … we?x – výhľad nebezpečných javov na 1. … 4. deň pre župy (megye, kód 2 … 20).

Každý produkt je priečinok so ZIP súbormi (v každom jeden XML), napr.
https://odp.met.hu/weather/warnings/wahx/wahx20261229_0535.xml.zip. Platí najnovší
súbor: keď výstraha skončí, vyjde nový súbor bez nej (výstrahy pre okresy platia
„visszavonásig“ – do odvolania).

Výhľad pre župu sa priradí všetkým jej okresom (kód okresu = kód župy × 100 + poradie);
Budapešť (101) nemá vlastný výhľad, platí pre ňu výhľad župy Pest (13).

Podmienky HungaroMetu (https://odp.met.hu/ODP_General_Term_of_Use.pdf): výstrahy sa smú
používať a šíriť len bez akejkoľvek zmeny a zdroj sa uvádza textom „Database:
Meteorological Database, HungaroMet Nonprofit Zrt.“ Preto sa názvy javov ani texty
neprekladajú (modifiable = False) a výstrahy sa zobrazujú tak, ako ich HungaroMet vydal.
"""

from __future__ import annotations

import asyncio
import io
import re
import zipfile
from datetime import date, datetime, time, timedelta, timezone
from xml.etree import ElementTree as ET

import aiohttp

from ..models import AreaWarnings, ProviderData, Warning
from .base import _TIMEOUT, USER_AGENT, Provider, ProviderError, ProviderFormatError

BASE_URL = "https://odp.met.hu/weather/warnings/"
NOWCAST = "a"
OUTLOOKS = ("b", "c", "d", "e")  # 1. … 4. deň
BUDAPEST = "101"
PEST = 13

# názov javu v <eventtypes> -> kľúč javu (phenomena.py)
EVENT_IDS = {
    "ts": "thunderstorm",
    "wind": "hu-wind",
    "rainstorm": "hu-rainstorm",
    "fzra": "hu-fzra",
    "snowdrift": "hu-snowdrift",
    "rain": "rain",
    "snow": "hu-snow",
    "fog": "hu-fog",
    "coldx": "hu-coldx",
    "hotx": "hu-hotx",
}

_FILE = re.compile(r'href="(w[a-e][eh]x(\d{8})_(\d{4})(?:\.xml)?\.zip)"')


def folder(product: str, language: str) -> str:
    """Priečinok produktu, napr. „wahx“ (výstrahy pre okresy po maďarsky)."""
    return f"w{product}{'h' if language == 'hu' else 'e'}x"


def latest_file(listing: str) -> str:
    """Najnovší súbor v zozname priečinka (podľa dátumu a času v názve)."""
    files = _FILE.findall(listing)
    if not files:
        raise ProviderFormatError("HungaroMet: v priečinku nie sú súbory výstrah")
    return max(files, key=lambda f: (f[1], f[2]))[0]


def unzip(content: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = [n for n in archive.namelist() if n.endswith(".xml")]
            if not names:
                raise ProviderFormatError("HungaroMet: ZIP neobsahuje XML")
            return archive.read(names[0]).decode("utf-8")
    except (zipfile.BadZipFile, UnicodeDecodeError) as err:
        raise ProviderFormatError(f"HungaroMet: chybný ZIP ({err})") from err


def _text(element: ET.Element | None) -> str:
    return (element.text or "").strip() if element is not None else ""


def _issued(root: ET.Element) -> datetime | None:
    """<issued code="2026-12-29 05:35:08"> – čas v UTC."""
    issued = root.find("issued")
    try:
        value = datetime.strptime(issued.get("code", ""), "%Y-%m-%d %H:%M:%S")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        return None
    return value.replace(tzinfo=timezone.utc)


def parse_message(text: str) -> tuple[ET.Element, dict[str, str]]:
    """Koreň správy a slovník kód javu -> názov („d“ -> „fzra“)."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as err:
        raise ProviderFormatError(f"HungaroMet: chybné XML ({err})") from err
    if root.tag != "msg" or root.find("msgType") is None or root.find("msgAreas") is None:
        raise ProviderFormatError("HungaroMet: XML nemá očakávanú štruktúru")
    events = {e.get("code", ""): e.get("name", "") for e in root.iter("eventtype")}
    return root, events


class HungaroMetProvider(Provider):
    country = "hu"
    name = "HungaroMet"
    attribution = "Database: Meteorological Database, HungaroMet Nonprofit Zrt."
    url = "https://www.met.hu/idojaras/veszelyjelzes/"
    timezone = "Europe/Budapest"
    languages = ("hu", "en")
    modifiable = False

    @classmethod
    def source_language(cls, language: str) -> str:
        return "hu" if language == "hu" else "en"

    def __init__(self, session: aiohttp.ClientSession, language: str) -> None:
        super().__init__(session, language)
        # posledný stiahnutý súbor každého produktu (názov, XML) – rovnaký sa nesťahuje znova
        self._files: dict[str, tuple[str, str]] = {}

    async def _get_bytes(self, url: str) -> bytes:
        try:
            async with self._session.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=_TIMEOUT
            ) as resp:
                resp.raise_for_status()
                return await resp.read()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ProviderError(f"{url}: {err}") from err

    async def _fetch_product(self, product: str) -> str:
        name = folder(product, self.language)
        listing = await self._get_text(f"{BASE_URL}{name}/")
        filename = latest_file(listing)
        cached = self._files.get(product)
        if cached is not None and cached[0] == filename:
            return cached[1]
        text = unzip(await self._get_bytes(f"{BASE_URL}{name}/{filename}"))
        self._files[product] = (filename, text)
        return text

    async def _async_fetch(self) -> ProviderData:
        texts = await asyncio.gather(
            *(self._fetch_product(p) for p in (NOWCAST, *OUTLOOKS))
        )
        return self.parse(texts[0], list(texts[1:]))

    # --- parsovanie ---------------------------------------------------------------

    def _warning(
        self, info: ET.Element, events: dict[str, str], start: datetime | None, end: datetime | None
    ) -> Warning | None:
        event = info.find("event")
        level_el = info.find("level")
        try:
            level = int((level_el.get("code") or _text(level_el)) if level_el is not None else 0)
        except ValueError:
            level = 0
        if event is None or level <= 0:
            return None
        key = events.get(event.get("code", ""), "")
        name = _text(event)
        description = _text(info.find("description"))
        if remark := _text(info.find("remark")):
            description = f"{description}\n\n{remark}" if description else remark
        warning = Warning(
            phenomenon=name,
            phenomenon_id=EVENT_IDS.get(key, f"hu-{key or name.lower()}"),
            level=min(level, 3),
            start=start,
            end=end,
            description=description or None,
        )
        return warning

    def _areas(self, root: ET.Element):
        for area in root.iter("area"):
            code = (area.find("areadesc").get("code", "") if area.find("areadesc") is not None else "")
            for info in area.iter("info"):
                yield code.strip(), info

    def parse(self, nowcast: str, outlooks: list[str], now: datetime | None = None) -> ProviderData:
        now = now or datetime.now(timezone.utc)
        areas: dict[str, AreaWarnings] = {}
        published: list[datetime] = []

        # výstrahy pre okresy – platia od vydania do odvolania
        root, events = parse_message(nowcast)
        issued = _issued(root)
        if issued:
            published.append(issued)
        districts = {m.get("code", "") for m in root.iter("msgArea")}
        for code, info in self._areas(root):
            if code in districts and (warning := self._warning(info, events, issued, None)):
                areas.setdefault(code, AreaWarnings()).add(warning)

        # výhľady pre župy – pre každý deň platí naposledy vydaný
        by_day: dict[date, tuple[datetime, ET.Element, dict[str, str]]] = {}
        for text in outlooks:
            root, events = parse_message(text)
            issued = _issued(root) or now
            try:
                day = datetime.strptime(_text(root.find("expires")), "%Y%m%d").date()
            except ValueError as err:
                raise ProviderFormatError("HungaroMet: výhľad nemá platný deň") from err
            published.append(issued)
            if day not in by_day or by_day[day][0] < issued:
                by_day[day] = (issued, root, events)
        county_districts: dict[int, list[str]] = {}
        for code in districts:
            if code.isdigit():
                county = PEST if code == BUDAPEST else int(code) // 100
                county_districts.setdefault(county, []).append(code)
        for day, (_issued_at, root, events) in sorted(by_day.items()):
            start = datetime.combine(day, time(), self.tz)
            end = datetime.combine(day + timedelta(days=1), time(), self.tz)
            if end <= now:
                continue
            for code, info in self._areas(root):
                if not code.isdigit() or not (warning := self._warning(info, events, start, end)):
                    continue
                for district in county_districts.get(int(code), ()):
                    areas.setdefault(district, AreaWarnings()).add(warning)

        return ProviderData(areas=areas, tz=self.tz, updated=max(published, default=None))

