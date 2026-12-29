"""Texty v stavoch senzorov a v kalendári.

Home Assistant prekladá iba názvy entít a pevné stavy. Voľný text v stave
senzora (napr. „Sneženie (2) od 13:00“) treba poskladať v jazyku výstrah.
"""

from __future__ import annotations

from datetime import date, datetime, tzinfo

from .const import FALLBACK_LANGUAGE
from .models import Warning

_TEXTS: dict[str, dict[str, str]] = {
    "none": {"sk": "Žiadne", "cs": "Žádné", "pl": "Brak", "en": "None", "de": "Keine", "hr": "Nema", "sl": "Brez", "uk": "Немає", "hu": "Nincs"},
    "outside": {
        "sk": "Mimo podporovaného územia",
        "cs": "Mimo podporované území",
        "pl": "Poza obsługiwanym obszarem",
        "en": "Outside supported area",
        "de": "Außerhalb des unterstützten Gebiets",
        "hr": "Izvan podržanog područja",
        "sl": "Zunaj podprtega območja",
        "uk": "Поза підтримуваною територією",
        "hu": "Nem támogatott területen",
    },
    "all_day": {"sk": "celý deň", "cs": "celý den", "pl": "cały dzień", "en": "all day", "de": "ganztägig", "hr": "cijeli dan", "sl": "ves dan", "uk": "весь день", "hu": "egész nap"},
    "from": {"sk": "od {t}", "cs": "od {t}", "pl": "od {t}", "en": "from {t}", "de": "ab {t}", "hr": "od {t}", "sl": "od {t}", "uk": "з {t}", "hu": "{t}-tól"},
    "until": {"sk": "do {t}", "cs": "do {t}", "pl": "do {t}", "en": "until {t}", "de": "bis {t}", "hr": "do {t}", "sl": "do {t}", "uk": "до {t}", "hu": "{t}-ig"},
    "until_notice": {
        "sk": "do odvolania",
        "cs": "do odvolání",
        "pl": "do odwołania",
        "en": "until further notice",
        "de": "bis auf Weiteres",
        "hr": "do opoziva",
        "sl": "do preklica",
        "uk": "до скасування",
        "hu": "visszavonásig",
    },
    "today": {"sk": "dnes", "cs": "dnes", "pl": "dziś", "en": "today", "de": "heute", "hr": "danas", "sl": "danes", "uk": "сьогодні", "hu": "ma"},
    "tomorrow": {"sk": "zajtra", "cs": "zítra", "pl": "jutro", "en": "tomorrow", "de": "morgen", "hr": "sutra", "sl": "jutri", "uk": "завтра", "hu": "holnap"},
    "level": {
        "sk": "{n}. stupeň",
        "cs": "{n}. stupeň",
        "pl": "stopień {n}",
        "en": "level {n}",
        "de": "Stufe {n}",
        "hr": "{n}. stupanj",
        "sl": "{n}. stopnja",
        "uk": "рівень {n}",
        "hu": "{n}. fokozat",
    },
    "probability": {
        "sk": "Pravdepodobnosť: {p} %",
        "cs": "Pravděpodobnost: {p} %",
        "pl": "Prawdopodobieństwo: {p}%",
        "en": "Probability: {p}%",
        "de": "Wahrscheinlichkeit: {p} %",
        "hr": "Vjerojatnost: {p} %",
        "sl": "Verjetnost: {p} %",
        "uk": "Імовірність: {p} %",
        "hu": "Valószínűség: {p}%",
    },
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
    if lang == "hu":  # maďarsky mesiac pred dňom: „12. 14.“
        return f"{value.month}. {value.day}."
    return f"{value.day}.{value.month}."


_LANGUAGE_NAMES: dict[str, dict[str, str]] = {
    "sk": {
        "sk": "slovenčina",
        "cs": "čeština",
        "pl": "poľština",
        "de": "nemčina",
        "en": "angličtina",
        "hr": "chorvátčina",
        "sl": "slovinčina",
        "uk": "ukrajinčina",
        "hu": "maďarčina",
    },
    "cs": {
        "sk": "slovenština",
        "cs": "čeština",
        "pl": "polština",
        "de": "němčina",
        "en": "angličtina",
        "hr": "chorvatština",
        "sl": "slovinština",
        "uk": "ukrajinština",
        "hu": "maďarština",
    },
    "pl": {
        "sk": "słowacki",
        "cs": "czeski",
        "pl": "polski",
        "de": "niemiecki",
        "en": "angielski",
        "hr": "chorwacki",
        "sl": "słoweński",
        "uk": "ukraiński",
        "hu": "węgierski",
    },
    "de": {
        "sk": "Slowakisch",
        "cs": "Tschechisch",
        "pl": "Polnisch",
        "de": "Deutsch",
        "en": "Englisch",
        "hr": "Kroatisch",
        "sl": "Slowenisch",
        "uk": "Ukrainisch",
        "hu": "Ungarisch",
    },
    "en": {
        "sk": "Slovak",
        "cs": "Czech",
        "pl": "Polish",
        "de": "German",
        "en": "English",
        "hr": "Croatian",
        "sl": "Slovenian",
        "uk": "Ukrainian",
        "hu": "Hungarian",
    },
    "hr": {
        "sk": "slovački",
        "cs": "češki",
        "pl": "poljski",
        "de": "njemački",
        "en": "engleski",
        "hr": "hrvatski",
        "sl": "slovenski",
        "uk": "ukrajinski",
        "hu": "mađarski",
    },
    "sl": {
        "sk": "slovaščina",
        "cs": "češčina",
        "pl": "poljščina",
        "de": "nemščina",
        "en": "angleščina",
        "hr": "hrvaščina",
        "sl": "slovenščina",
        "uk": "ukrajinščina",
        "hu": "madžarščina",
    },
    "uk": {
        "sk": "словацька",
        "cs": "чеська",
        "pl": "польська",
        "de": "німецька",
        "en": "англійська",
        "hr": "хорватська",
        "sl": "словенська",
        "uk": "українська",
        "hu": "угорська",
    },
    "hu": {
        "sk": "szlovák",
        "cs": "cseh",
        "pl": "lengyel",
        "de": "német",
        "en": "angol",
        "hr": "horvát",
        "sl": "szlovén",
        "uk": "ukrán",
        "hu": "magyar",
    },
}

_MACHINE_TRANSLATION = {
    "sk": "(Strojový preklad, originál: {lang})",
    "cs": "(Strojový překlad, originál: {lang})",
    "pl": "(Tłumaczenie maszynowe, oryginał: {lang})",
    "de": "(Maschinelle Übersetzung, Original: {lang})",
    "en": "(Machine translation, original: {lang})",
    "hr": "(Strojni prijevod, izvornik: {lang})",
    "sl": "(Strojni prevod, izvirnik: {lang})",
    "uk": "(Машинний переклад, оригінал: {lang})",
    "hu": "(Gépi fordítás, eredeti nyelv: {lang})",
}


def machine_translation(source: str, target: str) -> str:
    """Poznámka pod strojovo preloženým textom: „(Strojový preklad, originál: čeština)“."""
    target = target if target in _MACHINE_TRANSLATION else FALLBACK_LANGUAGE
    name = _LANGUAGE_NAMES[target].get(source, source)
    return _MACHINE_TRANSLATION[target].format(lang=name)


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


def moment(value: datetime, tz: tzinfo | None, lang: str) -> str:
    """„14.12. 06:00“."""
    local = value.astimezone(tz) if tz else value
    return f"{_date(local.date(), lang)} {local.strftime('%H:%M')}"


def period(warning: Warning, tz: tzinfo | None, lang: str) -> str:
    """„11.12. 06:00 – 14.12. 06:00“, „od 11.12. 06:00 do odvolania“."""
    end = moment(warning.end, tz, lang) if warning.end else text("until_notice", lang)
    if warning.start is None:
        return text("until", lang, t=end) if warning.end else end
    return f"{moment(warning.start, tz, lang)} – {end}"


def details(warning: Warning, tz: tzinfo | None, lang: str) -> str:
    """Celý popis jednej výstrahy v Markdowne (ako detail okresu na webe zdroja)."""
    lines = [
        f"**{warning.phenomenon} – {text('level', lang, n=str(warning.level))}**",
        period(warning, tz, lang),
    ]
    if warning.value:
        lines.append(f"{warning.value_label}: {warning.value}" if warning.value_label else warning.value)
    if warning.probability is not None:
        lines.append(text("probability", lang, p=str(warning.probability)))
    body = "  \n".join(lines)
    for extra in (warning.description, warning.instruction):
        if extra:
            body += "\n\n" + extra
    return body


def join(parts: list[str]) -> str:
    result = ", ".join(parts)
    return result if len(result) <= MAX_STATE else result[: MAX_STATE - 1] + "…"
