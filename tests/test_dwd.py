"""Parser JSON DWD (Nemecko)."""

from datetime import datetime, timezone

import pytest

from custom_components.zapny_weather_warnings.geo import load_areas
from custom_components.zapny_weather_warnings.phenomena import phenomenon_name
from custom_components.zapny_weather_warnings.providers.base import ProviderFormatError
from custom_components.zapny_weather_warnings.providers.dwd import (
    area_codes,
    event_name,
    parse_warnings,
)

from .conftest import load_fixture

NOW = datetime(2026, 12, 13, 7, 0, tzinfo=timezone.utc)


def test_parse_warnings():
    data = parse_warnings(load_fixture("dwd_warnings.jsonp"), NOW)
    assert data.updated == datetime.fromtimestamp(1797145573, timezone.utc)
    # „Kreis und Stadt München“ (1xxxxx000) je na mape ako 909184999
    munich = data.areas["909184999"].warnings
    assert [(w.phenomenon, w.phenomenon_id, w.level) for w in munich] == [
        ("Windböen", "wind", 1)
    ]
    assert munich[0].start == datetime.fromtimestamp(1797148800, timezone.utc)
    assert munich[0].description
    assert munich[0].instruction
    # Göttingen má v JSON starší kód
    assert "103159000" in data.areas
    # výška nad morom ako hodnota
    assert any(w.value and w.value.endswith(" m") for w in data.areas["106535000"].warnings)


def test_levels():
    data = parse_warnings(load_fixture("dwd_warnings.jsonp"), NOW)
    stuttgart = {w.phenomenon: w.level for w in data.areas["108111000"].warnings}
    # 5 = extrémne nebezpečné počasie (fialová), 11 = extrémna horúčava, 1 = predbežná info
    assert stuttgart == {"Extremes Gewitter": 4, "Extreme Hitze": 3}


def test_known_area_codes():
    data = parse_warnings(load_fixture("dwd_warnings.jsonp"), NOW)
    areas = load_areas("de")
    # okrem morských oblastí (5xxxxxxxx) sú všetky oblasti na mape
    # oblasť 1xxxxx000 sa uloží aj ako 9xxxxx999 (jeden z kódov je na mape);
    # morské oblasti (5xxxxxxxx) na mape nie sú
    for key in data.areas:
        if key.startswith("1"):
            assert key in areas or "9" + key[1:6] + "999" in areas
    assert "909184999" in areas and "501000001" not in areas


def test_area_codes():
    assert area_codes("109184000") == ("109184000", "909184999")
    assert area_codes("909184999") == ("909184999",)
    assert area_codes("105354000") == ("105334000",)


@pytest.mark.parametrize(
    ("event", "name"),
    [
        ("WINDBÖEN", "Windböen"),
        ("LEICHTER SCHNEEFALL", "Leichter Schneefall"),
        ("SCHWERES GEWITTER mit ORKANBÖEN und HEFTIGEM STARKREGEN",
         "Schweres Gewitter mit Orkanböen und heftigem Starkregen"),
        ("EXTREM HEFTIGER STARKREGEN", "Extrem heftiger Starkregen"),
        ("UV-INDEX", "UV-Index"),
    ],
)
def test_event_name(event, name):
    assert event_name(event) == name


def test_translation():
    data = parse_warnings(load_fixture("dwd_warnings.jsonp"), NOW)
    warning = data.areas["909184999"].warnings[0]
    assert phenomenon_name(warning, "sk") == "Nárazy vetra"
    assert phenomenon_name(warning, "en") == "Wind gusts"
    assert phenomenon_name(warning, "de") == "Windböen"


def test_expired_dropped():
    later = datetime(2027, 1, 1, tzinfo=timezone.utc)
    data = parse_warnings(load_fixture("dwd_warnings.jsonp"), later)
    # ostane iba výstraha bez konca (na mori)
    assert [w.end for area in data.areas.values() for w in area.warnings] == [None]


def test_bad_format():
    with pytest.raises(ProviderFormatError):
        parse_warnings("<html></html>", NOW)
    with pytest.raises(ProviderFormatError):
        parse_warnings('warnWetter.loadWarnings({"time": 1});', NOW)
