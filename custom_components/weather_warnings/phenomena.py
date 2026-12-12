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
    (("zaveje",), ("Snehové jazyky a záveje", "Sněhové jazyky a závěje", "Snow drifts and snowdrifts", "Zawieje i zaspy śnieżne")),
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
    # ČHMÚ – ďalšie javy SIVS (kľúč z českého názvu): teploty, sneh, ľad, búrky,
    # zrážky, povodne, požiare, sucho a smogové situácie
    ((), ("Veľmi vysoké teploty", "Velmi vysoké teploty", "Very high temperatures", "Bardzo wysokie temperatury")),
    ((), ("Extrémne vysoké teploty", "Extrémně vysoké teploty", "Extremely high temperatures", "Ekstremalnie wysokie temperatury")),
    ((), ("Veľmi silný mráz", "Velmi silný mráz", "Very severe frost", "Bardzo silny mróz")),
    ((), ("Extrémny mráz", "Extrémní mráz", "Extreme frost", "Ekstremalny mróz")),
    ((), ("Mráz vo vegetačnom období", "Mráz ve vegetačním období", "Frost in the growing season", "Przymrozki w okresie wegetacji")),
    ((), ("Prudký pokles teploty", "Prudký pokles teploty", "Sharp drop in temperature", "Gwałtowny spadek temperatury")),
    ((), ("Veľmi silný vietor", "Velmi silný vítr", "Very strong wind", "Bardzo silny wiatr")),
    ((), ("Extrémne silný vietor", "Extrémně silný vítr", "Extremely strong wind", "Ekstremalnie silny wiatr")),
    ((), ("Nová snehová pokrývka", "Nová sněhová pokrývka", "New snow cover", "Nowa pokrywa śnieżna")),
    ((), ("Vysoká nová snehová pokrývka", "Vysoká nová sněhová pokrývka", "High new snow cover", "Wysoka nowa pokrywa śnieżna")),
    ((), ("Extrémna snehová pokrývka", "Extrémní sněhová pokrývka", "Extreme snow cover", "Ekstremalna pokrywa śnieżna")),
    ((), ("Vysoká celková snehová pokrývka", "Vysoká celková sněhová pokrývka", "High total snow cover", "Wysoka całkowita pokrywa śnieżna")),
    ((), ("Silné sneženie", "Silné sněžení", "Heavy snowfall", "Silne opady śniegu")),
    ((), ("Extrémne silné sneženie", "Extrémně silné sněžení", "Extremely heavy snowfall", "Ekstremalnie silne opady śniegu")),
    ((), ("Snehové jazyky", "Sněhové jazyky", "Snow finger drifts", "Języki śnieżne")),
    ((), ("Záveje", "Závěje", "Snowdrifts", "Zaspy śnieżne")),
    ((), ("Snehová búrka", "Sněhová bouře", "Snowstorm", "Burza śnieżna")),
    ((), ("Silné zľadovatenie", "Silná ledovka", "Strong glaze", "Silne oblodzenie")),
    ((), ("Veľmi silné zľadovatenie", "Velmi silná ledovka", "Very strong glaze", "Bardzo silne oblodzenie")),
    ((), ("Mrznúce hmly", "Mrznoucí mlhy", "Freezing fog", "Marznące mgły")),
    ((), ("Silná námraza", "Silná námraza", "Strong icing", "Silna sadź")),
    ((), ("Silné búrky", "Silné bouřky", "Strong thunderstorms", "Silne burze")),
    ((), ("Veľmi silné búrky", "Velmi silné bouřky", "Very strong thunderstorms", "Bardzo silne burze")),
    ((), ("Extrémne silné búrky", "Extrémně silné bouřky", "Extremely strong thunderstorms", "Ekstremalnie silne burze")),
    ((), ("Výdatný dážď", "Vydatný déšť", "Heavy rainfall", "Obfite opady deszczu")),
    ((), ("Veľmi výdatný dážď", "Velmi vydatný déšť", "Very heavy rainfall", "Bardzo obfite opady deszczu")),
    ((), ("Extrémne zrážky", "Extrémní srážky", "Extreme precipitation", "Ekstremalne opady")),
    ((), ("Povodňová bdelosť", "Povodňová bdělost", "Flood vigilance", "Czujność powodziowa")),
    ((), ("Povodňová pohotovosť", "Povodňová pohotovost", "Flood alert", "Pogotowie powodziowe")),
    ((), ("Povodňové ohrozenie", "Povodňové ohrožení", "Flood threat", "Zagrożenie powodziowe")),
    ((), ("Extrémne povodňové ohrozenie", "Extrémní povodňové ohrožení", "Extreme flood threat", "Ekstremalne zagrożenie powodziowe")),
    ((), ("Vysoké nebezpečenstvo požiarov", "Vysoké nebezpečí požárů", "High danger of fires", "Wysokie zagrożenie pożarowe")),
    ((), ("Stav sucha", "Stav sucha", "Drought", "Susza")),
    ((), ("Hydrologické sucho", "Hydrologické sucho", "Hydrological drought", "Susza hydrologiczna")),
    ((), ("Smogová situácia – prízemný ozón O3", "Smogová situace - troposférický ozón O3", "Smog situation – ground-level ozone O3", "Sytuacja smogowa – ozon troposferyczny O3")),
    ((), ("Varovanie – prízemný ozón O3", "Varování - troposférický ozón O3", "Warning – ground-level ozone O3", "Ostrzeżenie – ozon troposferyczny O3")),
    ((), ("Smogová situácia – prachové častice PM10", "Smogová situace - suspendované částice PM10", "Smog situation – particulate matter PM10", "Sytuacja smogowa – pył zawieszony PM10")),
    ((), ("Regulácia – prachové častice PM10", "Regulace - suspendované částice PM10", "Regulation – particulate matter PM10", "Regulacja – pył zawieszony PM10")),
    ((), ("Smogová situácia – oxid siričitý SO2", "Smogová situace - oxid siřičitý SO2", "Smog situation – sulphur dioxide SO2", "Sytuacja smogowa – dwutlenek siarki SO2")),
    ((), ("Regulácia – oxid siričitý SO2", "Regulace - oxid siřičitý SO2", "Regulation – sulphur dioxide SO2", "Regulacja – dwutlenek siarki SO2")),
    ((), ("Smogová situácia – oxid dusičitý NO2", "Smogová situace - oxid dusičitý NO2", "Smog situation – nitrogen dioxide NO2", "Sytuacja smogowa – dwutlenek azotu NO2")),
    ((), ("Regulácia – oxid dusičitý NO2", "Regulace - oxid dusičitý NO2", "Regulation – nitrogen dioxide NO2", "Regulacja – dwutlenek azotu NO2")),
    (("rizikovesnehovejevy",), ("Rizikové snehové javy", "Rizikové sněhové jevy", "Snow-related impact", "Ryzykowne zjawiska śnieżne")),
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
