"""Názvy javov v jazykoch integrácie.

Zdroje publikujú názov javu vo svojom jazyku (SHMÚ po slovensky, ČHMÚ po česky
a anglicky, IMGW po poľsky, DWD po nemecky, GeoSphere po nemecky a anglicky). Ak je zvolený iný jazyk, názov sa preloží podľa
kľúča javu alebo podľa pôvodného názvu; neznámy jav ostane v jazyku zdroja.
"""

from __future__ import annotations

import re
import unicodedata

from .models import Warning

_LANGS = ("sk", "cs", "en", "pl", "de")

# (kľúče javu), (sk, cs, en, pl, de)
_TABLE: list[tuple[tuple[str, ...], tuple[str, str, str, str, str]]] = [
    # SHMÚ – kľúč z názvu ikony výstrahy
    (("burka",), ("Búrky", "Bouřky", "Thunderstorms", "Burze", "Gewitter")),
    (("vietor",), ("Vietor", "Vítr", "Wind", "Wiatr", "Wind")),
    (("vietornahorach",), ("Vietor na horách", "Vítr na horách", "Wind in the mountains", "Wiatr w górach", "Wind im Bergland")),
    (("dazd",), ("Dážď", "Déšť", "Rain", "Deszcz", "Regen")),
    (("snezenie",), ("Sneženie", "Sněžení", "Snowfall", "Opady śniegu", "Schneefall")),
    (("zaveje",), ("Snehové jazyky a záveje", "Sněhové jazyky a závěje", "Snow drifts and snowdrifts", "Zawieje i zaspy śnieżne", "Schneeverwehungen und Schneewechten")),
    (("poladovica", "black-ice"), ("Poľadovica", "Náledí", "Glaze ice", "Gołoledź", "Glatteis")),
    (("hmla",), ("Hmla", "Mlha", "Fog", "Mgła", "Nebel")),
    (("povoden",), ("Povodeň", "Povodeň", "Flood", "Powódź", "Hochwasser")),
    (("povodne",), ("Povodne", "Povodně", "Floods", "Powodzie", "Hochwasserlagen")),
    ((), ("Vysoké teploty", "Vysoké teploty", "High temperatures", "Wysokie temperatury", "Hohe Temperaturen")),
    ((), ("Nízke teploty", "Nízké teploty", "Low temperatures", "Niskie temperatury", "Tiefe Temperaturen")),
    # CAP / MeteoAlarm – awareness_type (ČHMÚ a ďalšie služby)
    (("wind",), ("Vietor", "Vítr", "Wind", "Wiatr", "Wind")),
    (("snow-ice",), ("Sneh a poľadovica", "Sníh a led", "Snow and ice", "Śnieg i lód", "Schnee und Eis")),
    (("thunderstorm",), ("Búrky", "Bouřky", "Thunderstorms", "Burze", "Gewitter")),
    (("fog",), ("Hmla", "Mlha", "Fog", "Mgła", "Nebel")),
    (("high-temperature",), ("Vysoké teploty", "Vysoké teploty", "High temperatures", "Wysokie temperatury", "Hohe Temperaturen")),
    (("low-temperature",), ("Nízke teploty", "Nízké teploty", "Low temperatures", "Niskie temperatury", "Tiefe Temperaturen")),
    (("coastalevent",), ("Pobrežné javy", "Pobřežní jevy", "Coastal event", "Zjawiska przybrzeżne", "Küstenereignis")),
    (("forest-fire",), ("Nebezpečenstvo požiarov", "Nebezpečí požárů", "Forest fire risk", "Zagrożenie pożarowe", "Waldbrandgefahr")),
    (("avalanches",), ("Lavíny", "Laviny", "Avalanches", "Lawiny", "Lawinen")),
    (("rain",), ("Dážď", "Déšť", "Rain", "Deszcz", "Regen")),
    (("flooding",), ("Povodeň", "Povodeň", "Flooding", "Powódź", "Überflutung")),
    (("rain-flood",), ("Dážď a povodeň", "Déšť a povodeň", "Rain and flooding", "Deszcz i powódź", "Regen und Hochwasser")),
    # IMGW – kľúč z poľského názvu
    ((), ("Búrky s krupobitím", "Bouřky s kroupami", "Thunderstorms with hail", "Burze z gradem", "Gewitter mit Hagel")),
    ((), ("Intenzívny dážď", "Intenzivní déšť", "Heavy rain", "Intensywne opady deszczu", "Intensiver Regen")),
    ((), ("Intenzívny dážď s búrkami", "Intenzivní déšť s bouřkami", "Heavy rain with thunderstorms", "Intensywne opady deszczu z burzami", "Intensiver Regen mit Gewittern")),
    ((), ("Intenzívne sneženie", "Intenzivní sněžení", "Heavy snowfall", "Intensywne opady śniegu", "Intensiver Schneefall")),
    ((), ("Silný vietor", "Silný vítr", "Strong wind", "Silny wiatr", "Starker Wind")),
    ((), ("Silný vietor s dažďom", "Silný vítr s deštěm", "Strong wind with rain", "Silny wiatr z deszczem", "Starker Wind mit Regen")),
    ((), ("Horúčava", "Vedro", "Heat", "Upał", "Hitze")),
    ((), ("Silný mráz", "Silný mráz", "Severe frost", "Silny mróz", "Strenger Frost")),
    ((), ("Mráz", "Mráz", "Frost", "Mróz", "Frost")),
    ((), ("Prízemné mrazy", "Přízemní mrazíky", "Ground frost", "Przymrozki", "Bodenfrost")),
    ((), ("Hustá hmla", "Hustá mlha", "Dense fog", "Gęsta mgła", "Dichter Nebel")),
    ((), ("Hustá hmla s námrazou", "Hustá mlha s námrazou", "Dense fog with rime", "Gęsta mgła powodująca osadzanie szadzi", "Dichter Nebel mit Raureif")),
    ((), ("Zľadovatenie", "Ledovka", "Icy surfaces", "Oblodzenie", "Glätte")),
    ((), ("Mrznúce zrážky", "Mrznoucí srážky", "Freezing precipitation", "Opady marznące", "Gefrierender Niederschlag")),
    ((), ("Snehové fujavice", "Sněhové vánice", "Blowing snow", "Zawieje/zamiecie śnieżne", "Schneetreiben")),
    ((), ("Topenie snehu", "Tání sněhu", "Thaw", "Roztopy", "Tauwetter")),
    # ČHMÚ – ďalšie javy SIVS (kľúč z českého názvu): teploty, sneh, ľad, búrky,
    # zrážky, povodne, požiare, sucho a smogové situácie
    ((), ("Veľmi vysoké teploty", "Velmi vysoké teploty", "Very high temperatures", "Bardzo wysokie temperatury", "Sehr hohe Temperaturen")),
    ((), ("Extrémne vysoké teploty", "Extrémně vysoké teploty", "Extremely high temperatures", "Ekstremalnie wysokie temperatury", "Extrem hohe Temperaturen")),
    ((), ("Veľmi silný mráz", "Velmi silný mráz", "Very severe frost", "Bardzo silny mróz", "Sehr strenger Frost")),
    ((), ("Extrémny mráz", "Extrémní mráz", "Extreme frost", "Ekstremalny mróz", "Extremer Frost")),
    ((), ("Mráz vo vegetačnom období", "Mráz ve vegetačním období", "Frost in the growing season", "Przymrozki w okresie wegetacji", "Frost in der Vegetationsperiode")),
    ((), ("Prudký pokles teploty", "Prudký pokles teploty", "Sharp drop in temperature", "Gwałtowny spadek temperatury", "Starker Temperaturrückgang")),
    ((), ("Veľmi silný vietor", "Velmi silný vítr", "Very strong wind", "Bardzo silny wiatr", "Sehr starker Wind")),
    ((), ("Extrémne silný vietor", "Extrémně silný vítr", "Extremely strong wind", "Ekstremalnie silny wiatr", "Extrem starker Wind")),
    ((), ("Nová snehová pokrývka", "Nová sněhová pokrývka", "New snow cover", "Nowa pokrywa śnieżna", "Neuschnee")),
    ((), ("Vysoká nová snehová pokrývka", "Vysoká nová sněhová pokrývka", "High new snow cover", "Wysoka nowa pokrywa śnieżna", "Hohe Neuschneedecke")),
    ((), ("Extrémna snehová pokrývka", "Extrémní sněhová pokrývka", "Extreme snow cover", "Ekstremalna pokrywa śnieżna", "Extreme Schneedecke")),
    ((), ("Vysoká celková snehová pokrývka", "Vysoká celková sněhová pokrývka", "High total snow cover", "Wysoka całkowita pokrywa śnieżna", "Hohe Gesamtschneedecke")),
    ((), ("Silné sneženie", "Silné sněžení", "Heavy snowfall", "Silne opady śniegu", "Starker Schneefall")),
    ((), ("Extrémne silné sneženie", "Extrémně silné sněžení", "Extremely heavy snowfall", "Ekstremalnie silne opady śniegu", "Extrem starker Schneefall")),
    ((), ("Snehové jazyky", "Sněhové jazyky", "Snow finger drifts", "Języki śnieżne", "Schneezungen")),
    ((), ("Záveje", "Závěje", "Snowdrifts", "Zaspy śnieżne", "Schneeverwehungen")),
    ((), ("Snehová búrka", "Sněhová bouře", "Snowstorm", "Burza śnieżna", "Schneesturm")),
    ((), ("Silné zľadovatenie", "Silná ledovka", "Strong glaze", "Silne oblodzenie", "Starkes Glatteis")),
    ((), ("Veľmi silné zľadovatenie", "Velmi silná ledovka", "Very strong glaze", "Bardzo silne oblodzenie", "Sehr starkes Glatteis")),
    ((), ("Mrznúce hmly", "Mrznoucí mlhy", "Freezing fog", "Marznące mgły", "Gefrierender Nebel")),
    ((), ("Silná námraza", "Silná námraza", "Strong icing", "Silna sadź", "Starker Raueisansatz")),
    ((), ("Silné búrky", "Silné bouřky", "Strong thunderstorms", "Silne burze", "Starke Gewitter")),
    ((), ("Veľmi silné búrky", "Velmi silné bouřky", "Very strong thunderstorms", "Bardzo silne burze", "Sehr starke Gewitter")),
    ((), ("Extrémne silné búrky", "Extrémně silné bouřky", "Extremely strong thunderstorms", "Ekstremalnie silne burze", "Extrem starke Gewitter")),
    ((), ("Výdatný dážď", "Vydatný déšť", "Heavy rainfall", "Obfite opady deszczu", "Ergiebiger Regen")),
    ((), ("Veľmi výdatný dážď", "Velmi vydatný déšť", "Very heavy rainfall", "Bardzo obfite opady deszczu", "Sehr ergiebiger Regen")),
    ((), ("Extrémne zrážky", "Extrémní srážky", "Extreme precipitation", "Ekstremalne opady", "Extremer Niederschlag")),
    ((), ("Povodňová bdelosť", "Povodňová bdělost", "Flood vigilance", "Czujność powodziowa", "Hochwasser-Vorwarnung")),
    ((), ("Povodňová pohotovosť", "Povodňová pohotovost", "Flood alert", "Pogotowie powodziowe", "Hochwasser-Bereitschaft")),
    ((), ("Povodňové ohrozenie", "Povodňové ohrožení", "Flood threat", "Zagrożenie powodziowe", "Hochwassergefahr")),
    ((), ("Extrémne povodňové ohrozenie", "Extrémní povodňové ohrožení", "Extreme flood threat", "Ekstremalne zagrożenie powodziowe", "Extreme Hochwassergefahr")),
    ((), ("Vysoké nebezpečenstvo požiarov", "Vysoké nebezpečí požárů", "High danger of fires", "Wysokie zagrożenie pożarowe", "Hohe Brandgefahr")),
    ((), ("Stav sucha", "Stav sucha", "Drought", "Susza", "Trockenheit")),
    ((), ("Hydrologické sucho", "Hydrologické sucho", "Hydrological drought", "Susza hydrologiczna", "Hydrologische Dürre")),
    ((), ("Smogová situácia – prízemný ozón O3", "Smogová situace - troposférický ozón O3", "Smog situation – ground-level ozone O3", "Sytuacja smogowa – ozon troposferyczny O3", "Smoglage – bodennahes Ozon O3")),
    ((), ("Varovanie – prízemný ozón O3", "Varování - troposférický ozón O3", "Warning – ground-level ozone O3", "Ostrzeżenie – ozon troposferyczny O3", "Warnung – bodennahes Ozon O3")),
    ((), ("Smogová situácia – prachové častice PM10", "Smogová situace - suspendované částice PM10", "Smog situation – particulate matter PM10", "Sytuacja smogowa – pył zawieszony PM10", "Smoglage – Feinstaub PM10")),
    ((), ("Regulácia – prachové častice PM10", "Regulace - suspendované částice PM10", "Regulation – particulate matter PM10", "Regulacja – pył zawieszony PM10", "Regulierung – Feinstaub PM10")),
    ((), ("Smogová situácia – oxid siričitý SO2", "Smogová situace - oxid siřičitý SO2", "Smog situation – sulphur dioxide SO2", "Sytuacja smogowa – dwutlenek siarki SO2", "Smoglage – Schwefeldioxid SO2")),
    ((), ("Regulácia – oxid siričitý SO2", "Regulace - oxid siřičitý SO2", "Regulation – sulphur dioxide SO2", "Regulacja – dwutlenek siarki SO2", "Regulierung – Schwefeldioxid SO2")),
    ((), ("Smogová situácia – oxid dusičitý NO2", "Smogová situace - oxid dusičitý NO2", "Smog situation – nitrogen dioxide NO2", "Sytuacja smogowa – dwutlenek azotu NO2", "Smoglage – Stickstoffdioxid NO2")),
    ((), ("Regulácia – oxid dusičitý NO2", "Regulace - oxid dusičitý NO2", "Regulation – nitrogen dioxide NO2", "Regulacja – dwutlenek azotu NO2", "Regulierung – Stickstoffdioxid NO2")),
    # DWD – kľúč z nemeckého názvu udalosti (event), inak podľa typu javu
    (("snow",), ("Sneh", "Sníh", "Snow", "Śnieg", "Schnee")),
    (("cold",), ("Mráz", "Mráz", "Cold", "Mróz", "Kälte")),
    (("uv",), ("UV žiarenie", "UV záření", "UV radiation", "Promieniowanie UV", "UV-Strahlung")),
    ((), ("Silné búrky", "Silné bouřky", "Strong thunderstorms", "Silne burze", "Starkes Gewitter")),
    ((), ("Búrky s víchricou", "Bouřky s orkánem", "Thunderstorms with hurricane-force gusts", "Burze z huraganowymi porywami", "Schweres Gewitter mit Orkanböen")),
    ((), ("Búrky s extrémnou víchricou", "Bouřky s extrémním orkánem", "Thunderstorms with extreme hurricane-force gusts", "Burze z ekstremalnymi porywami", "Schweres Gewitter mit extremen Orkanböen")),
    ((), ("Búrky s prívalovým dažďom", "Bouřky s přívalovými srážkami", "Thunderstorms with heavy rain", "Burze z ulewnym deszczem", "Schweres Gewitter mit heftigem Starkregen")),
    ((), ("Búrky s prívalovým dažďom a krupobitím", "Bouřky s přívalovými srážkami a kroupami", "Thunderstorms with heavy rain and hail", "Burze z ulewnym deszczem i gradem", "Schweres Gewitter mit heftigem Starkregen und Hagel")),
    ((), ("Extrémne búrky", "Extrémní bouřky", "Extreme thunderstorms", "Ekstremalne burze", "Extremes Gewitter")),
    ((), ("Nárazy vetra", "Nárazy větru", "Wind gusts", "Porywy wiatru", "Windböen")),
    ((), ("Nárazy vetra", "Nárazy větru", "Gusts", "Porywy", "Böen")),
    ((), ("Búrlivé nárazy vetra", "Bouřlivé nárazy větru", "Gale-force gusts", "Porywy sztormowe", "Sturmböen")),
    ((), ("Silné búrlivé nárazy vetra", "Silné bouřlivé nárazy větru", "Severe gale-force gusts", "Silne porywy sztormowe", "Schwere Sturmböen")),
    ((), ("Nárazy vetra s rýchlosťou víchrice", "Nárazy větru o síle orkánu", "Violent storm gusts", "Porywy o sile huraganu", "Orkanartige Böen")),
    ((), ("Víchrica", "Orkán", "Hurricane-force gusts", "Porywy huraganowe", "Orkanböen")),
    ((), ("Extrémna víchrica", "Extrémní orkán", "Extreme hurricane-force gusts", "Ekstremalne porywy huraganowe", "Extreme Orkanböen")),
    ((), ("Silný vietor", "Silný vítr", "Strong wind", "Silny wiatr", "Starkwind")),
    ((), ("Búrka", "Bouře", "Storm", "Sztorm", "Sturm")),
    ((), ("Silná búrka", "Silná bouře", "Severe storm", "Silny sztorm", "Schwerer Sturm")),
    ((), ("Trvalý dážď", "Trvalý déšť", "Persistent rain", "Ciągły deszcz", "Dauerregen")),
    ((), ("Výdatný trvalý dážď", "Vydatný trvalý déšť", "Heavy persistent rain", "Obfity ciągły deszcz", "Ergiebiger Dauerregen")),
    ((), ("Extrémne výdatný trvalý dážď", "Extrémně vydatný trvalý déšť", "Extremely heavy persistent rain", "Ekstremalnie obfity ciągły deszcz", "Extrem ergiebiger Dauerregen")),
    ((), ("Prívalový dážď", "Přívalový déšť", "Heavy rain showers", "Ulewny deszcz", "Starkregen")),
    ((), ("Silný prívalový dážď", "Silný přívalový déšť", "Very heavy rain showers", "Silny ulewny deszcz", "Heftiger Starkregen")),
    ((), ("Extrémny prívalový dážď", "Extrémní přívalový déšť", "Extremely heavy rain showers", "Ekstremalny ulewny deszcz", "Extrem heftiger Starkregen")),
    ((), ("Slabé sneženie", "Slabé sněžení", "Light snowfall", "Słabe opady śniegu", "Leichter Schneefall")),
    ((), ("Snehové záveje", "Sněhové závěje", "Snowdrifts", "Zawieje śnieżne", "Schneeverwehung")),
    ((), ("Silné snehové záveje", "Silné sněhové závěje", "Heavy snowdrifts", "Silne zawieje śnieżne", "Starke Schneeverwehung")),
    ((), ("Extrémne snehové záveje", "Extrémní sněhové závěje", "Extreme snowdrifts", "Ekstremalne zawieje śnieżne", "Extrem starke Schneeverwehung")),
    ((), ("Výrazná poľadovica", "Výrazné náledí", "Significant icy surfaces", "Znaczne oblodzenie", "Markante Glätte")),
    ((), ("Extrémna poľadovica", "Extrémní ledovka", "Extreme black ice", "Ekstremalna gołoledź", "Extremes Glatteis")),
    ((), ("Mrznúci dážď", "Mrznoucí déšť", "Freezing rain", "Marznący deszcz", "Gefrierender Regen")),
    ((), ("Silné topenie snehu", "Silné tání sněhu", "Strong thaw", "Silne roztopy", "Starkes Tauwetter")),
    ((), ("Silná tepelná záťaž", "Silná tepelná zátěž", "Strong heat stress", "Silne obciążenie cieplne", "Starke Wärmebelastung")),
    ((), ("Extrémna tepelná záťaž", "Extrémní tepelná zátěž", "Extreme heat stress", "Ekstremalne obciążenie cieplne", "Extreme Wärmebelastung")),
    ((), ("Vysoký UV index", "Vysoký UV index", "High UV index", "Wysoki indeks UV", "UV-Index")),
    (("rizikovesnehovejevy",), ("Rizikové snehové javy", "Rizikové sněhové jevy", "Snow-related impact", "Ryzykowne zjawiska śnieżne", "Schneebedingte Gefahren")),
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
