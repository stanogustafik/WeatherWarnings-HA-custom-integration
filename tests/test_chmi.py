"""Parser CAP ČHMÚ (Česko)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.zapny_weather_warnings.providers.base import ProviderFormatError
from custom_components.zapny_weather_warnings.providers.chmi import parse_cap

from .conftest import load_fixture

PRAGUE = ZoneInfo("Europe/Prague")
NOW = datetime(2026, 12, 12, 14, 0, tzinfo=PRAGUE)


def test_parse_cap_czech():
    data = parse_cap(load_fixture("chmi_cap.xml"), "cs", NOW)
    assert data.updated == datetime(2026, 12, 11, 11, 4, 38, tzinfo=PRAGUE)
    # výstraha platí len pre 9 ORP v Libereckom a Královéhradeckom kraji
    assert len(data.areas) == 9
    liberec = data.areas["5105"].warnings
    assert len(liberec) == 1
    warning = liberec[0]
    assert warning.phenomenon == "Rizikové sněhové jevy"
    assert warning.phenomenon_id == "snow-ice"
    assert warning.level == 1  # awareness_level 2 = žltá
    assert warning.start == datetime(2026, 12, 11, 18, 0, tzinfo=PRAGUE)
    assert warning.end == datetime(2026, 12, 14, 0, 0, tzinfo=PRAGUE)
    assert warning.description.startswith("Sněžení s tvorbou sněhové pokrývky")
    assert warning.instruction
    # "Žádná výstraha …" (certainty Unlikely) sa ignoruje
    assert "1100" not in data.areas


def test_parse_cap_english():
    data = parse_cap(load_fixture("chmi_cap.xml"), "en", NOW)
    assert data.areas["5105"].warnings[0].phenomenon == "Moderate Snow Related Impact"


def test_parse_cap_expired_warning_dropped():
    later = datetime(2026, 12, 15, tzinfo=PRAGUE)
    assert parse_cap(load_fixture("chmi_cap.xml"), "cs", later).areas == {}


def test_parse_cap_invalid():
    with pytest.raises(ProviderFormatError):
        parse_cap("<html>nie je CAP</html>", "cs", NOW)


def test_parse_cap_other_warning_types():
    """Povodňové, požiarne či smogové výstrahy ČHMÚ sú pre ORP rovnako ako meteorologické."""
    xml = load_fixture("chmi_cap.xml").replace(
        "Rizikové sněhové jevy", "Povodňová pohotovost"
    ).replace("2; snow-ice", "12; flooding")
    warning = parse_cap(xml, "cs", NOW).areas["5105"].warnings[0]
    assert warning.phenomenon == "Povodňová pohotovost"
    assert warning.phenomenon_id == "flooding"


@pytest.mark.parametrize(
    ("name", "language", "expected"),
    [
        ("Povodňová pohotovost", "sk", "Povodňová pohotovosť"),
        ("Smogová situace - suspendované částice PM10", "pl", "Sytuacja smogowa – pył zawieszony PM10"),
        ("Rizikové sněhové jevy", "sk", "Rizikové snehové javy"),
        ("Vysoké nebezpečí požárů", "en", "High danger of fires"),
    ],
)
def test_phenomenon_translation(name, language, expected):
    from custom_components.zapny_weather_warnings.models import Warning
    from custom_components.zapny_weather_warnings.phenomena import phenomenon_name

    assert phenomenon_name(Warning(name, "x", 1, None, None), language) == expected
