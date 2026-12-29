"""Parser výstrah HungaroMetu (Maďarsko)."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from custom_components.zapny_weather_warnings.geo import load_areas
from custom_components.zapny_weather_warnings.providers.base import ProviderFormatError
from custom_components.zapny_weather_warnings.providers.hungaromet import (
    HungaroMetProvider,
    folder,
    latest_file,
    unzip,
)

FIXTURES = Path(__file__).parent / "fixtures" / "hu"
NOW = datetime(2026, 12, 29, 5, 40, tzinfo=timezone.utc)  # 6:40 v Budapešti
BUDAPEST_TZ = ZoneInfo("Europe/Budapest")
# okresy s výstrahou na najbližšie hodiny (mrznúci dážď) – v Borsode a Szabolcsi
NOWCAST = {"501", "511", "512", "1506", "1512", "1513"}


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _parse(language: str, now: datetime = NOW, extra: tuple[str, ...] = ()):
    letter = "h" if language == "hu" else "e"
    outlooks = [_read(f"w{p}{letter}x.xml") for p in "bcde"] + [_read(n) for n in extra]
    return HungaroMetProvider(None, language).parse(_read(f"wa{letter}x.xml"), outlooks, now)


def test_districts_match_area_codes():
    data = _parse("hu")
    areas = load_areas("hu")
    assert len(areas) == 175
    assert data.areas and set(data.areas) <= set(areas)
    assert areas["101"].name == "Budapest"
    assert areas["501"].name == "Cigándi járás"
    assert areas["501"].region == "Borsod-Abaúj-Zemplén vármegye"


def test_outlook_applies_to_all_districts_of_county():
    data = _parse("hu")
    # výhľad na 29. 12. – mrznúci dážď pre župy Borsod-Abaúj-Zemplén (5) a Szabolcs-Szatmár-Bereg (15)
    counties = {int(code) // 100 for code in data.areas}
    assert counties == {5, 15}
    assert len(data.areas) == 29  # 16 + 13 okresov
    warning = data.areas["508"].warnings[0]  # Miskolci járás
    assert (warning.phenomenon_id, warning.phenomenon, warning.level) == ("hu-fzra", "Ónos eső", 1)
    assert warning.start == datetime(2026, 12, 29, tzinfo=BUDAPEST_TZ)
    assert warning.end == datetime(2026, 12, 30, tzinfo=BUDAPEST_TZ)
    assert warning.description.startswith("Gyenge ónos eső.")


def test_nowcast_and_outlook_both_kept():
    """Výstrahy sa nemenia ani nevynechávajú – platí výhľad aj výstraha na najbližšie hodiny."""
    data = _parse("hu")
    for code in NOWCAST:
        assert sorted((w.end is None) for w in data.areas[code].warnings) == [False, True]


def test_nowcast_without_outlook():
    """Bez výhľadu platí výstraha pre okres od vydania do odvolania."""
    letter = "e"
    data = HungaroMetProvider(None, "en").parse(_read(f"wa{letter}x.xml"), [], NOW)
    assert set(data.areas) == NOWCAST
    warning = data.areas["501"].warnings[0]
    assert (warning.phenomenon, warning.level) == ("Freezing rain", 1)
    assert warning.start == datetime(2026, 12, 29, 5, 35, 8, tzinfo=timezone.utc)
    assert warning.end is None
    assert warning.description.startswith("There might be light freezing rain.")
    assert data.updated == warning.start


@pytest.mark.parametrize(
    ("language", "name", "text"),
    [
        ("hu", "Ónos eső", "Gyenge ónos eső."),
        ("en", "Freezing rain", "There might be light freezing rain."),
        # podmienky HungaroMetu: bez zmeny, teda ani preklad názvu javu
        ("sk", "Freezing rain", "There might be light freezing rain."),
    ],
)
def test_languages(language, name, text):
    warning = _parse(language).areas["1510"].warnings[0]  # Nyíregyházi járás
    assert warning.phenomenon == name
    assert warning.description.startswith(text)


def test_expired_outlook_day_is_skipped():
    data = _parse("hu", now=datetime(2026, 12, 30, 0, 30, tzinfo=BUDAPEST_TZ))
    # výhľad na 29. 12. už neplatí; výstraha pre okresy (do odvolania) ostane
    assert set(data.areas) == NOWCAST
    assert all(len(a.warnings) == 1 for a in data.areas.values())
    assert all(w.end is None for a in data.areas.values() for w in a.warnings)


def test_newest_outlook_for_a_day_wins():
    """Výhľad „na zajtra“ zo 28. 12. a „na dnes“ z 29. 12. platia pre ten istý deň."""
    data = _parse("hu", extra=("wchx_20261228.xml",))
    outlooks = [w for w in data.areas["508"].warnings if w.end is not None]
    assert len(outlooks) == 1


def test_budapest_uses_pest_outlook():
    text = _read("wbhx.xml").replace('<areadesc code="5">', '<areadesc code="13">')
    data = HungaroMetProvider(None, "hu").parse(_read("wahx.xml"), [text], NOW)
    assert "101" in data.areas and "1305" in data.areas  # Budapest, Dunakeszi járás


def test_latest_file():
    listing = (
        '<a href="wahx20261228_2007.xml.zip">x</a> <a href="wahx20261229_0535.xml.zip">x</a>'
        ' <a href="wahx20261229_0249.xml.zip">x</a> <a href="?C=N;O=D">x</a>'
    )
    assert latest_file(listing) == "wahx20261229_0535.xml.zip"
    with pytest.raises(ProviderFormatError):
        latest_file("<html>Not found</html>")
    assert folder("a", "hu") == "wahx"
    assert folder("c", "sk") == "wcex"


def test_unzip():
    assert unzip((FIXTURES / "wahx.xml.zip").read_bytes()) == _read("wahx.xml")
    with pytest.raises(ProviderFormatError):
        unzip(b"not a zip")


@pytest.mark.parametrize(
    "text", ["<html>", "<msg></msg>", "<rss><channel/></rss>", "not xml"]
)
def test_format_errors(text):
    with pytest.raises(ProviderFormatError):
        HungaroMetProvider(None, "hu").parse(text, [], NOW)


def test_outlook_without_day_is_format_error():
    text = _read("wbhx.xml").replace("<expires>20261229</expires>", "<expires></expires>")
    with pytest.raises(ProviderFormatError):
        HungaroMetProvider(None, "hu").parse(_read("wahx.xml"), [text], NOW)


def test_no_warnings():
    data = HungaroMetProvider(None, "hu").parse(
        _read("wahx.xml").split("</msgAreas>")[0] + "</msgAreas></msg>",
        [_read("wchx.xml")],
        NOW + timedelta(days=1),
    )
    assert data.areas == {}
