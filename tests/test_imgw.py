"""Parser API IMGW (Poľsko)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.zapny_weather_warnings.providers.base import ProviderFormatError
from custom_components.zapny_weather_warnings.providers.imgw import parse_warnings

from .conftest import load_fixture

WARSAW = ZoneInfo("Europe/Warsaw")
NOW = datetime(2026, 12, 12, 14, 0, tzinfo=WARSAW)


def test_parse_warnings():
    data = parse_warnings(load_fixture("imgw_warnings.json"), NOW)
    assert data.updated is not None
    # powiat wejherowski – intenzívne sneženie a poľadovica
    warnings = data.areas["2215"].warnings
    assert sorted(w.phenomenon for w in warnings) == ["Intensywne opady śniegu", "Oblodzenie"]
    warning = next(w for w in warnings if w.phenomenon_id == "intensywneopadysniegu")
    assert warning.phenomenon_id == "intensywneopadysniegu"
    assert warning.level == 1
    assert warning.probability == 75
    assert warning.start == datetime(2026, 12, 11, 22, 0, tzinfo=WARSAW)
    assert warning.end == datetime(2026, 12, 12, 22, 0, tzinfo=WARSAW)
    assert warning.description.startswith("Wystąpią przelotne opady śniegu")
    # Toruń – poľadovica
    assert data.areas["0463"].warnings[0].phenomenon == "Oblodzenie"


def test_parse_warnings_expired_dropped():
    later = datetime(2026, 12, 14, tzinfo=WARSAW)
    assert parse_warnings(load_fixture("imgw_warnings.json"), later).areas == {}


@pytest.mark.parametrize(
    "text", ["[]", '{"message":"Brak ostrze\\u017ce\\u0144 meteorologicznych"}']
)
def test_parse_warnings_empty(text):
    # bez výstrah API vracia správu namiesto prázdneho zoznamu
    assert parse_warnings(text, NOW).areas == {}


@pytest.mark.parametrize(
    "text", ["<html>", "{}", '[{"id": "x"}]', '{"message": "x", "data": []}', '{"message": 1}']
)
def test_parse_warnings_invalid(text):
    with pytest.raises(ProviderFormatError):
        parse_warnings(text, NOW)
