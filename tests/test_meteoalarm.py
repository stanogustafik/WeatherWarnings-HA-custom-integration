"""Parser MeteoAlarmu – Chorvátsko (DHMZ), Slovinsko (ARSO), Ukrajina (UHMC)."""

from datetime import datetime, timezone

import pytest

from custom_components.zapny_weather_warnings.geo import in_polygons, load_areas
from custom_components.zapny_weather_warnings.phenomena import phenomenon_name
from custom_components.zapny_weather_warnings.providers.base import ProviderFormatError
from custom_components.zapny_weather_warnings.providers.meteoalarm import (
    ArsoProvider,
    DhmzProvider,
    UhmcProvider,
)

from .conftest import load_fixture

NOW = datetime(2026, 12, 20, 22, 45, tzinfo=timezone.utc)
KOPER = (13.73, 45.548)  # (lon, lat)
KRANJ = (14.355, 46.239)
LJUBLJANA = (14.5058, 46.0569)


def _parse(cls, country: str, language: str):
    return cls(None, language).parse(load_fixture(f"meteoalarm_{country}.json"), NOW)


def test_croatia_counties():
    data = _parse(DhmzProvider, "hr", "hr")
    areas = load_areas("hr")
    assert set(data.areas) == {"HR018", "HR019", "HR023", "HR025", "HR027", "HR028", "HR029"}
    assert all(code in areas for code in data.areas)
    # Dubrovačko-neretvanska: oranžová výstraha na vietor -> stupeň 2
    wind = [w for w in data.areas["HR029"].warnings if w.phenomenon_id == "wind"]
    assert sorted(w.level for w in wind) == [1, 2]
    strong = next(w for w in wind if w.level == 2)
    assert strong.phenomenon == "Vjetar"
    assert strong.description == "Olujno jugo."
    assert strong.end == datetime(2026, 12, 21, 6, 59, 59, tzinfo=strong.end.tzinfo)
    assert data.polygon_warnings == []


def test_croatia_skips_expired_green_and_sea():
    data = _parse(DhmzProvider, "hr", "hr")
    # HR011/HR013 – hmla z 15.12. (neplatná), HR804 – more (nie je župa)
    assert not {"HR011", "HR013", "HR804"} & set(data.areas)
    assert all(w.level >= 1 for a in data.areas.values() for w in a.warnings)


@pytest.mark.parametrize(
    ("language", "name", "text"),
    [("hr", "Kiša", "Mjestimice obilna kiša."), ("en", "Rain", "Occasional heavy rain.")],
)
def test_croatia_languages(language, name, text):
    data = _parse(DhmzProvider, "hr", language)
    rain = next(w for w in data.areas["HR018"].warnings if w.phenomenon_id == "rain")
    assert (rain.phenomenon, rain.description, rain.level) == (name, text, 2)


def test_croatia_names_in_other_languages():
    rain = next(
        w for w in _parse(DhmzProvider, "hr", "en").areas["HR018"].warnings if w.phenomenon_id == "rain"
    )
    assert phenomenon_name(rain, "sk") == "Dážď"
    assert phenomenon_name(rain, "uk") == "Дощ"


def test_slovenia_regions():
    data = _parse(ArsoProvider, "si", "sl")
    assert set(data.areas) == {"jugovzhod", "jugozahod", "osrednja", "severovzhod", "severozahod"}
    ids = {(w.phenomenon_id, w.level) for w in data.areas["severozahod"].warnings}
    assert ids == {("rain", 2), ("avalanches", 1)}
    rain = next(w for w in data.areas["jugozahod"].warnings if w.phenomenon_id == "rain")
    assert rain.phenomenon == "Dež"
    assert rain.description.startswith("Možne so izdatnejše padavine.")


def test_slovenia_polygons():
    """Povodne (povodia riek) a more nemajú región – platia podľa polohy."""
    data = _parse(ArsoProvider, "si", "sl")
    assert data.polygon_warnings

    def at(point):
        return {
            (p.warning.phenomenon_id, p.warning.level)
            for p in data.polygon_warnings
            if in_polygons(p.polygons, *point)
        }

    assert at(KRANJ) == {("flooding", 2)}
    assert at(KOPER) == {("flooding", 1)}
    assert at(LJUBLJANA) == set()
    # povodňové výstrahy ARSO sú len po anglicky – názov javu je aj tak po slovinsky
    flood = next(p.warning for p in data.polygon_warnings if p.warning.phenomenon_id == "flooding")
    assert flood.phenomenon == "Poplavljanje"


def test_ukraine_oblasts():
    data = _parse(UhmcProvider, "ua", "uk")
    areas = load_areas("ua")
    assert all(code in areas for code in data.areas)
    # „Kyiv oblast and city“ -> oblasť aj mesto, Krym -> 43
    assert {"30", "32", "43", "51"} <= set(data.areas)
    fog = data.areas["30"].warnings
    assert len(fog) == 1  # staršia verzia (Update) sa vynechá
    assert (fog[0].phenomenon, fog[0].level) == ("Туман", 1)
    assert fog[0].description == "Туман, видимість 200-500 м."
    # námorné výstrahy (Danube Delta …) ani výstrahy z 15.12. nie sú pri oblastiach
    assert all(w.phenomenon_id == "fog" for a in data.areas.values() for w in a.warnings)


def test_ukraine_english():
    data = _parse(UhmcProvider, "ua", "en")
    fog = data.areas["30"].warnings
    assert fog[0].phenomenon == "Fog"
    assert fog[0].description == "Fog, visibility 200-500 m."


def test_updated_is_latest_sent():
    data = _parse(UhmcProvider, "ua", "uk")
    assert data.updated == datetime.fromisoformat("2026-12-20T21:13:35+02:00")


@pytest.mark.parametrize("text", ["<html>", "[]", '{"warnings": {}}', '{"warnings": [{"alert": 1}]}'])
def test_format_errors(text):
    with pytest.raises(ProviderFormatError):
        DhmzProvider(None, "hr").parse(text, NOW)


def test_empty_feed():
    data = DhmzProvider(None, "hr").parse('{"warnings": []}', NOW)
    assert data.areas == {} and data.polygon_warnings == [] and data.updated is None
