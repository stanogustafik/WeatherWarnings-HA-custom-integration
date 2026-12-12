"""Názvy javov v jazykoch integrácie.

Zdroje publikujú názov javu vo svojom jazyku (SHMÚ po slovensky, ČHMÚ po česky
a anglicky, IMGW po poľsky). Ak je zvolený iný jazyk, názov sa preloží podľa
kľúča javu alebo podľa pôvodného názvu; neznámy jav ostane v jazyku zdroja.
"""

from __future__ import annotations

import re
import unicodedata

from .models import Warning

_LANGS = ("sk", "cs", "en", "pl")

# (kľúče javu), (sk, cs, en, pl)
_TABLE: list[tuple[tuple[str, ...], tuple[str, str, str, str]]] = [
    # SHMÚ – kľúč z názvu ikony výstrahy
    (("burka",), ("Búrky", "Bouřky", "Thunderstorms", "Burze")),
    (("vietor",), ("Vietor", "Vítr", "Wind", "Wiatr")),
    (("vietornahorach",), ("Vietor na horách", "Vítr na horách", "Wind in the mountains", "Wiatr w górach")),
    (("dazd",), ("Dážď", "Déšť", "Rain", "Deszcz")),
    (("snezenie",), ("Sneženie", "Sněžení", "Snowfall", "Opady śniegu")),
    (("zaveje",), ("Snehové jazyky a záveje", "Sněhové jazyky a závěje", "Snowdrifts", "Zaspy śnieżne")),
    (("poladovica",), ("Poľadovica", "Náledí", "Glaze ice", "Gołoledź")),
    (("hmla",), ("Hmla", "Mlha", "Fog", "Mgła")),
    (("povoden",), ("Povodeň", "Povodeň", "Flood", "Powódź")),
    (("povodne",), ("Povodne", "Povodně", "Floods", "Powodzie")),
    ((), ("Vysoké teploty", "Vysoké teploty", "High temperatures", "Wysokie temperatury")),
    ((), ("Nízke teploty", "Nízké teploty", "Low temperatures", "Niskie temperatury")),
    # CAP / MeteoAlarm – awareness_type (ČHMÚ a ďalšie služby)
    (("wind",), ("Vietor", "Vítr", "Wind", "Wiatr")),
    (("snow-ice",), ("Sneh a poľadovica", "Sníh a led", "Snow and ice", "Śnieg i lód")),
    (("thunderstorm",), ("Búrky", "Bouřky", "Thunderstorms", "Burze")),
    (("fog",), ("Hmla", "Mlha", "Fog", "Mgła")),
    (("high-temperature",), ("Vysoké teploty", "Vysoké teploty", "High temperatures", "Wysokie temperatury")),
    (("low-temperature",), ("Nízke teploty", "Nízké teploty", "Low temperatures", "Niskie temperatury")),
    (("coastalevent",), ("Pobrežné javy", "Pobřežní jevy", "Coastal event", "Zjawiska przybrzeżne")),
    (("forest-fire",), ("Nebezpečenstvo požiarov", "Nebezpečí požárů", "Forest fire risk", "Zagrożenie pożarowe")),
    (("avalanches",), ("Lavíny", "Laviny", "Avalanches", "Lawiny")),
    (("rain",), ("Dážď", "Déšť", "Rain", "Deszcz")),
    (("flooding",), ("Povodeň", "Povodeň", "Flooding", "Powódź")),
    (("rain-flood",), ("Dážď a povodeň", "Déšť a povodeň", "Rain and flooding", "Deszcz i powódź")),
    # IMGW – kľúč z poľského názvu
    ((), ("Búrky s krupobitím", "Bouřky s kroupami", "Thunderstorms with hail", "Burze z gradem")),
    ((), ("Intenzívny dážď", "Intenzivní déšť", "Heavy rain", "Intensywne opady deszczu")),
    ((), ("Intenzívny dážď s búrkami", "Intenzivní déšť s bouřkami", "Heavy rain with thunderstorms", "Intensywne opady deszczu z burzami")),
    ((), ("Intenzívne sneženie", "Intenzivní sněžení", "Heavy snowfall", "Intensywne opady śniegu")),
    ((), ("Silný vietor", "Silný vítr", "Strong wind", "Silny wiatr")),
    ((), ("Silný vietor s dažďom", "Silný vítr s deštěm", "Strong wind with rain", "Silny wiatr z deszczem")),
    ((), ("Horúčava", "Vedro", "Heat", "Upał")),
    ((), ("Silný mráz", "Silný mráz", "Severe frost", "Silny mróz")),
    ((), ("Mráz", "Mráz", "Frost", "Mróz")),
    ((), ("Prízemné mrazy", "Přízemní mrazíky", "Ground frost", "Przymrozki")),
    ((), ("Hustá hmla", "Hustá mlha", "Dense fog", "Gęsta mgła")),
    ((), ("Hustá hmla s námrazou", "Hustá mlha s námrazou", "Dense fog with rime", "Gęsta mgła powodująca osadzanie szadzi")),
    ((), ("Zľadovatenie", "Ledovka", "Icy surfaces", "Oblodzenie")),
    ((), ("Mrznúce zrážky", "Mrznoucí srážky", "Freezing precipitation", "Opady marznące")),
    ((), ("Snehové fujavice", "Sněhové vánice", "Blowing snow", "Zawieje/zamiecie śnieżne")),
    ((), ("Topenie snehu", "Tání sněhu", "Thaw", "Roztopy")),
]


def _slug(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    ascii_text = "".join(c for c in norm if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", ascii_text.lower())


def _build_index() -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]]:
    by_id: dict[str, tuple[str, ...]] = {}
    by_name: dict[str, tuple[str, ...]] = {}
    for keys, names in _TABLE:
        for key in keys:
            by_id.setdefault(key, names)
        for name in names:
            by_name.setdefault(_slug(name), names)
    return by_id, by_name


_BY_ID, _BY_NAME = _build_index()


def phenomenon_name(warning: Warning, language: str) -> str | None:
    """Názov javu v danom jazyku, alebo None, ak ho nepoznáme."""
    if language not in _LANGS:
        return None
    # podľa názvu má prednosť (napr. SHMÚ „teploty“ = vysoké aj nízke)
    names = _BY_NAME.get(_slug(warning.phenomenon)) or _BY_ID.get(warning.phenomenon_id)
    return names[_LANGS.index(language)] if names else None
