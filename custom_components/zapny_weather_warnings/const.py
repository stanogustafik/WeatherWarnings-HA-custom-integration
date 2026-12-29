"""Konštanty integrácie Weather Warnings."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "zapny_weather_warnings"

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

# Jazyk textov výstrah: "auto" = jazyk systému Home Assistant
CONF_LANGUAGE: Final = "language"
LANGUAGE_AUTO: Final = "auto"
LANGUAGES: Final = ["sk", "cs", "pl", "de", "hr", "sl", "uk", "hu", "en"]
FALLBACK_LANGUAGE: Final = "en"

# Strojový preklad textov výstrah cez AI úlohu Home Assistanta
CONF_TRANSLATE: Final = "translate"
CONF_AI_TASK_ENTITY: Final = "ai_task_entity"
DEFAULT_TRANSLATE: Final = False

# 4 = fialová (extrémna výstraha) – zatiaľ iba DWD
LEVEL_COLORS: Final = {0: "green", 1: "yellow", 2: "orange", 3: "red", 4: "purple"}
