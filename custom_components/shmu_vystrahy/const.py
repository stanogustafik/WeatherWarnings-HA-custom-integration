"""Konštanty pre integráciu SHMÚ výstrahy."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "shmu_vystrahy"

BASE_URL: Final = "https://www.shmu.sk"
# Stránka s mapou výstrah; parameter d = deň (0 = dnes, 1 = zajtra, 2 = pozajtra)
PAGE_URL: Final = BASE_URL + "/sk/?page=987&id=&d={day}"
# Detail výstrah pre jeden okres (popup po kliknutí na okres v mape)
POPUP_URL: Final = BASE_URL + "/popups/meteo/vystrahy.php?region={code}&page=987"

CONF_DISTRICT: Final = "district"
CONF_DESCRIPTIONS: Final = "descriptions"
CONF_SCAN_INTERVAL: Final = "scan_interval"

DEFAULT_SCAN_INTERVAL: Final = 15  # minúty
MIN_SCAN_INTERVAL: Final = 5
DEFAULT_DESCRIPTIONS: Final = True

# Odpoveď hlavnej stránky sa zdieľa medzi všetkými okresmi, aby
# viac nakonfigurovaných okresov nerobilo viac rovnakých requestov.
PAGE_CACHE_TTL: Final = timedelta(seconds=90)

DAYS: Final = 3
TIMEZONE: Final = "Europe/Bratislava"

LEVEL_COLORS: Final = {0: "green", 1: "yellow", 2: "orange", 3: "red"}
LEVEL_NAMES: Final = {
    0: "Bez výstrahy",
    1: "1. stupeň",
    2: "2. stupeň",
    3: "3. stupeň",
}

# Okresy podľa SHMÚ (kód -> názov). Zdroj: https://www.shmu.sk/assets/maps/meteo_map.json
# Bratislava I–V a Košice I–IV SHMÚ vedie ako jeden okres.
DISTRICTS: Final[dict[str, str]] = {
    "BA": "Bratislava",
    "BB": "Banská Bystrica",
    "BJ": "Bardejov",
    "BN": "Bánovce nad Bebravou",
    "BR": "Brezno",
    "BS": "Banská Štiavnica",
    "BY": "Bytča",
    "CA": "Čadca",
    "DK": "Dolný Kubín",
    "DS": "Dunajská Streda",
    "DT": "Detva",
    "GA": "Galanta",
    "GL": "Gelnica",
    "HC": "Hlohovec",
    "HE": "Humenné",
    "IL": "Ilava",
    "KA": "Krupina",
    "KE": "Košice mesto",
    "KK": "Kežmarok",
    "KM": "Kysucké Nové Mesto",
    "KN": "Komárno",
    "KS": "Košice okolie",
    "LC": "Lučenec",
    "LE": "Levoča",
    "LM": "Liptovský Mikuláš",
    "LV": "Levice",
    "MA": "Malacky",
    "MI": "Michalovce",
    "ML": "Medzilaborce",
    "MT": "Martin",
    "MY": "Myjava",
    "NM": "Nové Mesto nad Váhom",
    "NO": "Námestovo",
    "NR": "Nitra",
    "NZ": "Nové Zámky",
    "PB": "Považská Bystrica",
    "PD": "Prievidza",
    "PE": "Partizánske",
    "PK": "Pezinok",
    "PN": "Piešťany",
    "PO": "Prešov",
    "PP": "Poprad",
    "PT": "Poltár",
    "PU": "Púchov",
    "RA": "Revúca",
    "RK": "Ružomberok",
    "RS": "Rimavská Sobota",
    "RV": "Rožňava",
    "SA": "Šaľa",
    "SB": "Sabinov",
    "SC": "Senec",
    "SE": "Senica",
    "SI": "Skalica",
    "SK": "Svidník",
    "SL": "Stará Ľubovňa",
    "SN": "Spišská Nová Ves",
    "SO": "Sobrance",
    "SP": "Stropkov",
    "SV": "Snina",
    "TN": "Trenčín",
    "TO": "Topoľčany",
    "TR": "Turčianske Teplice",
    "TS": "Tvrdošín",
    "TT": "Trnava",
    "TV": "Trebišov",
    "VK": "Veľký Krtíš",
    "VT": "Vranov nad Topľou",
    "ZA": "Žilina",
    "ZC": "Žarnovica",
    "ZH": "Žiar nad Hronom",
    "ZM": "Zlaté Moravce",
    "ZV": "Zvolen",
}
