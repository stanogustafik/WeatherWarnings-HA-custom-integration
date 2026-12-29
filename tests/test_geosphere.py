"""Parser API GeoSphere Austria (Rakúsko)."""

from datetime import datetime, timezone

import pytest

from custom_components.zapny_weather_warnings.geo import load_areas
from custom_components.zapny_weather_warnings.phenomena import phenomenon_name
from custom_components.zapny_weather_warnings.providers.base import ProviderFormatError
from custom_components.zapny_weather_warnings.providers.geosphere import apply_details, parse_status

from .conftest import load_fixture

NOW = datetime(2026, 12, 13, 7, 0, tzinfo=timezone.utc)


def test_parse_status():
    data = parse_status(load_fixture("geosphere_status.json"), "de", NOW)
    areas = load_areas("at")
    assert data.areas and all(code in areas for code in data.areas)
    warning = data.areas["80201"].warnings[0]  # Alberschwende
    assert (warning.phenomenon, warning.phenomenon_id, warning.level) == ("Glatteis", "black-ice", 1)
    assert warning.start == datetime(2026, 12, 13, 8, 0, tzinfo=timezone.utc)
    assert warning.end == datetime(2026, 12, 13, 11, 0, tzinfo=timezone.utc)
    assert phenomenon_name(warning, "sk") == "Poľadovica"


@pytest.mark.parametrize(("lang", "name", "text"), [
    ("de", "Glatteis", "Warmfront"),
    ("en", "Black ice", "Caution"),
])
def test_details(lang, name, text):
    data = parse_status(load_fixture("geosphere_status.json"), lang, NOW)
    area = data.areas["80201"]
    apply_details(load_fixture(f"geosphere_coords_{lang}.json"), area)
    warning = area.warnings[0]
    assert warning.phenomenon == name
    assert text in warning.description


def test_expired_dropped():
    later = datetime(2027, 1, 1, tzinfo=timezone.utc)
    assert parse_status(load_fixture("geosphere_status.json"), "de", later).areas == {}


def test_bad_format():
    with pytest.raises(ProviderFormatError):
        parse_status("[]", "de", NOW)
