"""Testy parsera HTML stránok SHMÚ."""

from datetime import datetime

from custom_components.shmu_vystrahy.parser import TZ, parse_page, parse_popup

from .conftest import load_fixture


def test_parse_page_today():
    page = parse_page(load_fixture("page_d0.html"), 0)
    assert page.date == "12.12.2026"
    assert page.updated == datetime(2026, 12, 11, 23, 30, tzinfo=TZ)
    assert page.next_update == datetime(2026, 12, 12, 6, 0, tzinfo=TZ)
    assert set(page.levels) == {0, 1, 2}
    assert page.levels[0]["BB"] == 2
    assert page.levels[0]["BA"] == 1
    assert "KE" not in page.levels[0]

    bb = page.warnings["BB"]
    assert [w.phenomenon for w in bb] == ["Sneženie", "Vietor na horách"]
    snow = bb[0]
    assert snow.phenomenon_id == "snezenie"
    assert snow.level == 2
    assert snow.value_label == "Sneh"
    assert snow.value == "50 - 60 cm"
    assert snow.start == datetime(2026, 12, 11, 6, 0, tzinfo=TZ)
    assert snow.end == datetime(2026, 12, 14, 6, 0, tzinfo=TZ)

    ba = page.warnings["BA"]
    assert len(ba) == 1
    assert ba[0].phenomenon == "Poľadovica"
    assert ba[0].value is None


def test_parse_page_day_after():
    page = parse_page(load_fixture("page_d2.html"), 2)
    assert page.date == "14.12.2026"
    assert "BA" not in page.levels[2]
    assert "BA" not in page.warnings
    assert [w.phenomenon for w in page.warnings["BB"]] == ["Sneženie"]


def test_parse_popup():
    warnings = parse_popup(load_fixture("popup_bb.html"))
    assert len(warnings) == 2
    assert warnings[0].phenomenon == "Sneženie"
    assert warnings[0].level == 2
    assert warnings[0].description.startswith("V okrese Banská Bystrica")
    assert "50 - 60 cm" in warnings[0].description
    assert warnings[1].phenomenon == "Vietor na horách"


def test_parse_popup_empty():
    assert parse_popup(load_fixture("popup_ke.html")) == []
