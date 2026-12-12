"""Parsovanie HTML stránok SHMÚ s meteorologickými výstrahami.

Modul nemá závislosť na Home Assistant, dá sa testovať samostatne.

Zdroje dát:

* ``/sk/?page=987&id=&d=N`` – mapa výstrah pre deň N (0–2). Stránka obsahuje
  inline JavaScript:

  - ``v_small_map_meteo_vystrahy_data[N] = [{'o':1040,'k':'PB','s':2}, ...]``
    – najvyšší stupeň výstrahy pre každý okres a každý z troch dní,
  - ``HINTS_ITEMS = {'BB':'<h3>Okres: ...', ...}`` – zoznam výstrah okresu
    (jav, stupeň, hodnota, trvanie) pre deň N,
  - ``Aktualizované: dd.mm.rrrr hh:mm`` / ``Najbližšia aktualizácia najneskôr``.

* ``/popups/meteo/vystrahy.php?region=KOD`` – detail okresu s plným textom
  výstrahy.
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, tzinfo
from zoneinfo import ZoneInfo

from .const import BASE_URL, TIMEZONE

TZ = ZoneInfo(TIMEZONE)

_DATETIME_FMT = "%d.%m.%Y %H:%M"

_RE_SMALL_MAP = re.compile(
    r"v_small_map_meteo_vystrahy_data\[(\d)\]\s*=\s*\[(.*?)\];", re.S
)
_RE_LEVEL_ITEM = re.compile(r"\{'o':(\d+),'k':'([A-Z]{2})','s':(\d+)\}")
_RE_MAIN_D = re.compile(r"var d\s*=\s*\[(.*?)\];", re.S)
_RE_HINTS_BLOCK = re.compile(r"HINTS_ITEMS\s*=\s*\{(.*?)\}\s*(?:;|\n)", re.S)
_RE_HINT_ITEM = re.compile(r"'([A-Z]{2})'\s*:\s*'((?:\\.|[^'\\])*)'", re.S)
_RE_UPDATED = re.compile(r"Aktualizované:\s*(\d{1,2}\.\d{1,2}\.\d{4}\s+\d{1,2}:\d{2})")
_RE_NEXT_UPDATE = re.compile(
    r"Najbližšia aktualizácia najneskôr:\s*(\d{1,2}\.\d{1,2}\.\d{4}\s+\d{1,2}:\d{2})"
)
_RE_MAP_TITLE = re.compile(
    r'class="v-map-title">\s*Meteorologické výstrahy\s*-\s*[^-<]*-\s*(\d{1,2}\.\d{1,2}\.\d{4})'
)

_RE_ICON = re.compile(r"/img/vystrahy/znacky/([a-z_]+?)(\d)\.png")
_RE_JAV = re.compile(r"Jav:\s*(?:</span>)?\s*<strong>(.*?)</strong>", re.S)
_RE_STUPEN = re.compile(r"Stupeň:\s*(?:</span>)?\s*<strong>\s*(\d)", re.S)
_RE_TRVANIE = re.compile(
    r"Trvanie javu:\s*(?:</span>)?\s*<strong>\s*od\s+(.+?)\s+do\s+(.+?)\s*</strong>",
    re.S,
)
# Doplnková hodnota v tooltipe, napr. "<br>Sneh: <strong>50 - 60 cm</strong>"
_RE_HINT_VALUE = re.compile(r"<br\s*/?>\s*([^<:]{2,40}):\s*<strong>(.*?)</strong>", re.S)

_RE_POPUP_ROW = re.compile(
    r'<td\s+class="warn_(\d)"\s+id="(\d{8})">(.*?)(?=<td\s+class="warn_\d"\s+id="\d{8}">|</tbody>)',
    re.S,
)
_RE_POPUP_TEXT = re.compile(
    r'Výstraha:\s*</span>\s*(?:<br\s*/?>)?(.*?)(?:<br\s*/?>\s*<br\s*/?>|<div id="uvz-texty"|<div id="mv-texty"|</td>)',
    re.S,
)
_RE_POPUP_VALUE = re.compile(
    r'<br\s*/?>\s*<br\s*/?>\s*<span class="head5">([^<:]+):\s*</span>\s*([^<]+)', re.S
)
_RE_TAGS = re.compile(r"<[^>]+>")
_RE_WS = re.compile(r"[ \t\r\f\v]+")


class ShmuParseError(Exception):
    """Stránku sa nepodarilo rozparsovať (zmenil sa formát?)."""


@dataclass(slots=True)
class Warning:
    """Jedna výstraha pre okres."""

    phenomenon: str  # napr. "Sneženie"
    phenomenon_id: str  # stabilný kľúč z názvu ikony, napr. "snezenie"
    level: int
    start: datetime | None
    end: datetime | None
    value_label: str | None = None  # napr. "Sneh"
    value: str | None = None  # napr. "50 - 60 cm"
    description: str | None = None
    icon_url: str | None = None

    @property
    def key(self) -> tuple:
        """Kľúč na odstránenie duplicít naprieč dňami."""
        return (self.phenomenon_id, self.level, self.start, self.end)

    def is_active(self, now: datetime) -> bool:
        """Platí výstraha v danom čase?"""
        if self.start is None or self.end is None:
            return False
        return self.start <= now < self.end

    def overlaps_day(self, day_start: datetime, day_end: datetime) -> bool:
        """Zasahuje výstraha do daného dňa?"""
        if self.start is None or self.end is None:
            return True
        return self.start < day_end and self.end > day_start

    def as_dict(self) -> dict:
        """Reprezentácia pre atribúty entít."""
        data = {
            "phenomenon": self.phenomenon,
            "phenomenon_id": self.phenomenon_id,
            "level": self.level,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
        }
        if self.value is not None:
            data["value_label"] = self.value_label
            data["value"] = self.value
        if self.description:
            data["description"] = self.description
        if self.icon_url:
            data["icon_url"] = self.icon_url
        return data


@dataclass(slots=True)
class PageData:
    """Dáta z hlavnej stránky pre jeden deň."""

    day: int
    date: str | None
    # stupne pre všetky tri dni: levels[deň][kód okresu] = stupeň
    levels: dict[int, dict[str, int]] = field(default_factory=dict)
    # výstrahy pre deň `day`: warnings[kód okresu] = [Warning, ...]
    warnings: dict[str, list[Warning]] = field(default_factory=dict)
    updated: datetime | None = None
    next_update: datetime | None = None


def parse_datetime(value: str, tz: tzinfo = TZ) -> datetime | None:
    """Prevedie 'dd.mm.rrrr hh:mm' na datetime s časovou zónou."""
    value = _RE_WS.sub(" ", html.unescape(value)).strip()
    try:
        return datetime.strptime(value, _DATETIME_FMT).replace(tzinfo=tz)
    except ValueError:
        return None


def _clean_text(fragment: str) -> str:
    """HTML fragment -> čistý text so zachovanými zlomami riadkov."""
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    text = html.unescape(_RE_TAGS.sub("", fragment)).replace("\xa0", " ")
    lines = [_RE_WS.sub(" ", line).strip() for line in text.splitlines()]
    return " ".join(line for line in lines if line)


def _js_unescape(value: str) -> str:
    """Odstráni JS escapovanie v reťazci v apostrofoch."""
    return re.sub(r"\\(.)", r"\1", value)


def _parse_levels(fragment: str) -> dict[str, int]:
    return {code: int(level) for _o, code, level in _RE_LEVEL_ITEM.findall(fragment)}


def _parse_warning_block(block: str) -> Warning | None:
    jav = _RE_JAV.search(block)
    if not jav:
        return None
    phenomenon = _clean_text(jav.group(1))
    icon = _RE_ICON.search(block)
    stupen = _RE_STUPEN.search(block)
    if stupen:
        level = int(stupen.group(1))
    elif icon:
        level = int(icon.group(2))
    else:
        level = 0
    phenomenon_id = icon.group(1) if icon else _slugify(phenomenon)
    start = end = None
    trvanie = _RE_TRVANIE.search(block)
    if trvanie:
        start = parse_datetime(trvanie.group(1))
        end = parse_datetime(trvanie.group(2))
    warning = Warning(
        phenomenon=phenomenon,
        phenomenon_id=phenomenon_id,
        level=level,
        start=start,
        end=end,
        icon_url=(BASE_URL + icon.group(0)) if icon else None,
    )
    # doplnková hodnota je medzi stupňom a trvaním
    if stupen and trvanie:
        middle = block[stupen.end() : trvanie.start()]
        val = _RE_HINT_VALUE.search(middle)
        if val:
            warning.value_label = _clean_text(val.group(1))
            warning.value = _clean_text(val.group(2))
    return warning



def _slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in norm if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", ascii_text.lower())


def parse_hint(content: str) -> list[Warning]:
    """Rozparsuje obsah tooltipu okresu (HINTS_ITEMS) na zoznam výstrah."""
    content = _js_unescape(content)
    blocks = re.split(r"<hr[^>]*>", content)
    warnings: list[Warning] = []
    for block in blocks:
        warning = _parse_warning_block(block)
        if warning is not None:
            warnings.append(warning)
    return warnings


def parse_page(page_html: str, day: int) -> PageData:
    """Rozparsuje hlavnú stránku výstrah pre daný deň."""
    small_maps = _RE_SMALL_MAP.findall(page_html)
    main_d = _RE_MAIN_D.search(page_html)
    if not small_maps and not main_d:
        raise ShmuParseError(
            "Na stránke SHMÚ sa nenašli dáta výstrah (v_small_map_meteo_vystrahy_data / var d)"
        )

    title = _RE_MAP_TITLE.search(page_html)
    data = PageData(day=day, date=title.group(1) if title else None)

    for idx, fragment in small_maps:
        data.levels[int(idx)] = _parse_levels(fragment)
    # 'var d' obsahuje stupne pre zobrazovaný deň – má prednosť
    if main_d:
        data.levels[day] = _parse_levels(main_d.group(1))

    hints = _RE_HINTS_BLOCK.search(page_html)
    if hints:
        for code, content in _RE_HINT_ITEM.findall(hints.group(1)):
            data.warnings[code] = parse_hint(content)

    if m := _RE_UPDATED.search(page_html):
        data.updated = parse_datetime(m.group(1))
    if m := _RE_NEXT_UPDATE.search(page_html):
        data.next_update = parse_datetime(m.group(1))
    return data


def parse_popup(popup_html: str) -> list[Warning]:
    """Rozparsuje detail okresu (popup) vrátane plného textu výstrahy."""
    tbody_start = popup_html.find("<tbody>")
    if tbody_start == -1:
        if "Meteorologické výstrahy" in popup_html:
            return []
        raise ShmuParseError("Detail výstrahy okresu má neočakávaný formát")
    body = popup_html[tbody_start:]
    warnings: list[Warning] = []
    for level, _date, row in _RE_POPUP_ROW.findall(body):
        warning = _parse_warning_block(row)
        if warning is None:
            continue
        if not warning.level:
            warning.level = int(level)
        if text := _RE_POPUP_TEXT.search(row):
            warning.description = _clean_text(text.group(1)) or None
        if value := _RE_POPUP_VALUE.search(row):
            warning.value_label = _clean_text(value.group(1))
            warning.value = _clean_text(value.group(2))
        warnings.append(warning)
    return warnings
