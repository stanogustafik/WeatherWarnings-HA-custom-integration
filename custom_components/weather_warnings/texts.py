"""Texty v stavoch senzorov a v kalendári.

Home Assistant prekladá iba názvy entít a pevné stavy. Voľný text v stave
senzora (napr. „Sneženie (2) od 13:00“) treba poskladať v jazyku výstrah.
"""

from __future__ import annotations

from datetime import date, datetime, tzinfo

from .const import FALLBACK_LANGUAGE
from .models import Warning

_TEXTS: dict[str, dict[str, str]] = {
    "none": {"sk": "Žiadne", "cs": "Žádné", "en": "None"},
    "outside": {
        "sk": "Mimo podporovaného územia",
        "cs": "Mimo podporované území",
        "en": "Outside supported area",
    },
    "all_day": {"sk": "celý deň", "cs": "celý den", "en": "all day"},
    "from": {"sk": "od {t}", "cs": "od {t}", "en": "from {t}"},
    "until": {"sk": "do {t}", "cs": "do {t}", "en": "until {t}"},
    "today": {"sk": "dnes", "cs": "dnes", "en": "today"},
    "tomorrow": {"sk": "zajtra", "cs": "zítra", "en": "tomorrow"},
    "level": {"sk": "{n}. stupeň", "cs": "{n}. stupeň", "en": "level {n}"},
}

_EN_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

MAX_STATE = 255


def text(key: str, lang: str, **kwargs: str) -> str:
    variants = _TEXTS[key]
    return variants.get(lang, variants[FALLBACK_LANGUAGE]).format(**kwargs)


def _time(value: datetime, tz: tzinfo | None) -> str:
    return (value.astimezone(tz) if tz else value).strftime("%H:%M")


def _date(value: date, lang: str) -> str:
    if lang == "en":
        return f"{value.day} {_EN_MONTHS[value.month - 1]}"
    return f"{value.day}.{value.month}."


def label(warning: Warning) -> str:
    """„Sneženie (2)“."""
    return f"{warning.phenomenon} ({warning.level})"


def day_span(
    warning: Warning, day_start: datetime, day_end: datetime, tz: tzinfo | None, lang: str
) -> str:
    """Kedy počas dňa výstraha platí: „celý deň“, „od 13:00“, „do 10:00“, „13:00–18:00“."""
    starts_inside = warning.start is not None and warning.start > day_start
    ends_inside = warning.end is not None and warning.end < day_end
    if starts_inside and ends_inside:
        return f"{_time(warning.start, tz)}–{_time(warning.end, tz)}"
    if starts_inside:
        return text("from", lang, t=_time(warning.start, tz))
    if ends_inside:
        return text("until", lang, t=_time(warning.end, tz))
    return text("all_day", lang)


def when(value: datetime, now: datetime, tz: tzinfo | None, lang: str) -> str:
    """„dnes 13:00“, „zajtra 06:00“, „14.12. 06:00“."""
    local, local_now = (value.astimezone(tz), now.astimezone(tz)) if tz else (value, now)
    days = (local.date() - local_now.date()).days
    if days == 0:
        day = text("today", lang)
    elif days == 1:
        day = text("tomorrow", lang)
    else:
        day = _date(local.date(), lang)
    return f"{day} {local.strftime('%H:%M')}"


def join(parts: list[str]) -> str:
    result = ", ".join(parts)
    return result if len(result) <= MAX_STATE else result[: MAX_STATE - 1] + "…"
