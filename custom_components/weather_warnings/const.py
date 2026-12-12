"""Konštanty integrácie Weather Warnings."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "weather_warnings"

# Spôsob určenia sledovanej lokality
CONF_MODE: Final = "mode"
MODE_HOME: Final = "home"  # poloha domova z nastavení HA
MODE_COORDINATES: Final = "coordinates"  # bod vybraný na mape
MODE_AREA: Final = "area"  # okres / ORP vybraný zo zoznamu
MODE_ENTITY: Final = "entity"  # poloha osoby / zariadenia (mení sa)
MODES: Final = [MODE_HOME, MODE_COORDINATES, MODE_AREA, MODE_ENTITY]

CONF_COUNTRY: Final = "country"
CONF_AREA: Final = "area"
CONF_ENTITY_ID: Final = "entity_id"
CONF_LOCATION: Final = "location"
CONF_NAME: Final = "name"

CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_DESCRIPTIONS: Final = "descriptions"
DEFAULT_SCAN_INTERVAL: Final = 15  # minúty
MIN_SCAN_INTERVAL: Final = 5
DEFAULT_DESCRIPTIONS: Final = True

LEVEL_COLORS: Final = {0: "green", 1: "yellow", 2: "orange", 3: "red"}

# Texty v stave senzorov (HA neprekladá ľubovoľné textové stavy)
NO_WARNINGS_TEXT: Final = {"sk": "Žiadne", "cs": "Žádné", "en": "None"}
OUTSIDE_TEXT: Final = {
    "sk": "Mimo podporovaného územia",
    "cs": "Mimo podporované území",
    "en": "Outside supported area",
}
