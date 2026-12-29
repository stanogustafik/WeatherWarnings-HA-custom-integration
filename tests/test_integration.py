"""Nastavenie integrácie a entity v Home Assistant."""

import io
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zapny_weather_warnings.const import DOMAIN
from custom_components.zapny_weather_warnings.geo import load_areas, point_inside
from custom_components.zapny_weather_warnings.providers.chmi import CAP_URL
from custom_components.zapny_weather_warnings.providers.dwd import API_URL as DWD_URL
from custom_components.zapny_weather_warnings.providers.geosphere import COORDS_URL, STATUS_URL
from custom_components.zapny_weather_warnings.providers.hungaromet import BASE_URL as HU_URL
from custom_components.zapny_weather_warnings.providers.imgw import API_URL as IMGW_URL
from custom_components.zapny_weather_warnings.providers.meteoalarm import API_URL as METEOALARM_URL
from custom_components.zapny_weather_warnings.providers.shmu import PAGE_URL, POPUP_URL

from .conftest import load_fixture

NOW = datetime(2026, 12, 12, 14, 0, tzinfo=ZoneInfo("Europe/Bratislava"))
BANSKA_BYSTRICA = (48.7363, 19.1462)
LIBEREC = (50.7671, 15.0562)
BELGRADE = (44.7866, 20.4489)  # mimo podporovaných krajín
MUNICH = (48.1374, 11.5755)
ALBERSCHWENDE = (47.4579, 9.8372)
SPLIT = (43.5081, 16.4402)
KRANJ = (46.239, 14.355)
KYIV = (50.4501, 30.5234)
MISKOLC = (48.1035, 20.7784)
HU_FIXTURES = Path(__file__).parent / "fixtures" / "hu"


def _zip(name: str, text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, text)
    return buffer.getvalue()


@pytest.fixture
def site(aioclient_mock):
    for day in range(3):
        aioclient_mock.get(PAGE_URL.format(day=day), text=load_fixture(f"page_d{day}.html"))
    aioclient_mock.get(POPUP_URL.format(code="BB"), text=load_fixture("popup_bb.html"))
    aioclient_mock.get(CAP_URL, text=load_fixture("chmi_cap.xml"))
    aioclient_mock.get(IMGW_URL, text=load_fixture("imgw_warnings.json"))
    aioclient_mock.get(DWD_URL, text=load_fixture("dwd_warnings.jsonp"))
    aioclient_mock.get(STATUS_URL, text=load_fixture("geosphere_status.json"))
    for feed, country in (("croatia", "hr"), ("slovenia", "si"), ("ukraine", "ua")):
        aioclient_mock.get(
            METEOALARM_URL.format(feed=feed), text=load_fixture(f"meteoalarm_{country}.json")
        )
    # HungaroMet: zoznam súborov v priečinku a ZIP s XML
    for product in "abcde":
        for letter in "eh":
            folder = f"w{product}{letter}x"
            name = f"{folder}20261229_0535.xml"
            aioclient_mock.get(f"{HU_URL}{folder}/", text=f'<a href="{name}.zip">{name}.zip</a>')
            aioclient_mock.get(
                f"{HU_URL}{folder}/{name}.zip",
                content=_zip(name, (HU_FIXTURES / f"{folder}.xml").read_text(encoding="utf-8")),
            )
    lon, lat = point_inside(load_areas("at")["80201"])
    for lang in ("de", "en"):
        aioclient_mock.get(
            COORDS_URL.format(lon=round(lon, 5), lat=round(lat, 5), lang=lang),
            text=load_fixture(f"geosphere_coords_{lang}.json"),
        )
    return aioclient_mock


@pytest.fixture(autouse=True)
def frozen(freezer):
    freezer.move_to(NOW)


async def _setup(
    hass: HomeAssistant, data: dict, title: str, unique_id: str, options: dict | None = None
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data=data, title=title, unique_id=unique_id, options=options or {}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


def _state(hass, entity_id):
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


async def test_flow_home(hass: HomeAssistant, site) -> None:
    hass.config.latitude, hass.config.longitude = BANSKA_BYSTRICA
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "home"})
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"]["area"] == "Banská Bystrica"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Home"
    assert result["data"] == {"mode": "home"}


async def test_flow_home_outside(hass: HomeAssistant, site) -> None:
    hass.config.latitude, hass.config.longitude = BELGRADE
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "home"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "home_outside"


async def test_flow_coordinates(hass: HomeAssistant, site) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "coordinates"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": BELGRADE[0], "longitude": BELGRADE[1]}}
    )
    assert result["errors"] == {"base": "outside_supported"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"location": {"latitude": LIBEREC[0], "longitude": LIBEREC[1]}},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Liberec"


async def test_flow_area(hass: HomeAssistant, site) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "area"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"country": "cz"})
    assert result["step_id"] == "area_select"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"area": "1100", "name": "Praha"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Praha"
    assert result["data"] == {"mode": "area", "country": "cz", "area": "1100"}


async def test_flow_entity(hass: HomeAssistant, site) -> None:
    hass.states.async_set("person.jana", "home", {"friendly_name": "Jana"})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "entity"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"entity_id": "person.jana"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Jana"


async def test_slovak_district(hass: HomeAssistant, site) -> None:
    await _setup(hass, {"mode": "area", "country": "sk", "area": "BB"}, "Banská Bystrica", "sk_BB")
    p = "sensor.banska_bystrica"
    assert _state(hass, f"{p}_district").state == "Banská Bystrica"
    current = _state(hass, f"{p}_current_warning_level")
    assert current.state == "2"
    assert current.attributes["color"] == "orange"
    # jazyk systému je angličtina -> názvy javov SHMÚ sa preložia, text ostane slovenský
    assert current.attributes["phenomena"] == ["Snowfall", "Wind in the mountains"]
    assert current.attributes["warnings"][0]["description"].startswith("V okrese")
    assert _state(hass, f"{p}_warning_level_today").state == "2"
    assert _state(hass, f"{p}_warning_level_day_after_tomorrow").state == "2"
    assert _state(hass, f"{p}_active_now").state == "Snowfall (2), Wind in the mountains (1)"
    assert _state(hass, f"{p}_warnings_today").state == (
        "Snowfall (2) all day, Wind in the mountains (1) from 13:00"
    )
    assert _state(hass, "binary_sensor.banska_bystrica_warning_active").state == "on"


async def test_day_texts_in_slovak(hass: HomeAssistant, site) -> None:
    await _setup(
        hass,
        {"mode": "area", "country": "sk", "area": "BB"},
        "Banská Bystrica",
        "sk_BB",
        options={"language": "sk"},
    )
    p = "sensor.banska_bystrica"
    assert _state(hass, f"{p}_active_now").state == "Sneženie (2), Vietor na horách (1)"
    assert _state(hass, f"{p}_warnings_today").state == (
        "Sneženie (2) celý deň, Vietor na horách (1) od 13:00"
    )
    assert _state(hass, f"{p}_warnings_tomorrow").state == (
        "Sneženie (2) celý deň, Vietor na horách (1) do 10:00"
    )
    assert _state(hass, f"{p}_warnings_day_after_tomorrow").state == "Sneženie (2) do 06:00"
    assert _state(hass, f"{p}_next_warning").state == "Žiadne"


async def test_next_warning_and_calendar(hass: HomeAssistant, site, freezer) -> None:
    freezer.move_to(NOW.replace(hour=11, minute=30))
    await _setup(
        hass,
        {"mode": "area", "country": "sk", "area": "BB"},
        "Banská Bystrica",
        "sk_BB",
        options={"language": "sk"},
    )
    p = "sensor.banska_bystrica"
    assert _state(hass, f"{p}_active_now").state == "Sneženie (2)"
    nxt = _state(hass, f"{p}_next_warning")
    assert nxt.state == "Vietor na horách (1) – dnes 13:00"
    assert nxt.attributes["level"] == 1

    calendar = _state(hass, "calendar.banska_bystrica_warnings")
    assert calendar.state == "on"
    assert calendar.attributes["message"] == "Sneženie (2. stupeň)"
    events = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": calendar.entity_id, "duration": {"days": 3}},
        blocking=True,
        return_response=True,
    )
    summaries = [e["summary"] for e in events[calendar.entity_id]["events"]]
    assert summaries == ["Sneženie (2. stupeň)", "Vietor na horách (1. stupeň)"]


async def test_czech_orp(hass: HomeAssistant, site) -> None:
    await _setup(hass, {"mode": "area", "country": "cz", "area": "5105"}, "Liberec", "cz_5105")
    p = "sensor.liberec"
    current = _state(hass, f"{p}_current_warning_level")
    assert current.state == "1"
    # ČHMÚ publikuje aj anglický text – použije sa priamo
    assert current.attributes["warnings"][0]["phenomenon"] == "Moderate Snow Related Impact"
    assert current.attributes["warnings"][0]["instruction"]
    assert _state(hass, f"{p}_warning_level_tomorrow").state == "1"
    assert _state(hass, f"{p}_warning_level_day_after_tomorrow").state == "0"
    assert _state(hass, f"{p}_district").attributes["region"] == "Liberecký kraj"


@pytest.mark.parametrize(
    ("language", "phenomenon"),
    [("cs", "Rizikové sněhové jevy"), ("sk", "Rizikové snehové javy")],
)
async def test_czech_orp_language(hass: HomeAssistant, site, language, phenomenon) -> None:
    await _setup(
        hass,
        {"mode": "area", "country": "cz", "area": "5105"},
        "Liberec",
        "cz_5105",
        options={"language": language},
    )
    warning = _state(hass, "sensor.liberec_current_warning_level").attributes["warnings"][0]
    assert warning["phenomenon"] == phenomenon
    # slovenčina dostane český text výstrahy (ČHMÚ slovenský nepublikuje)
    assert "sněh" in warning["description"].lower() or "sníh" in warning["description"].lower()


async def test_quiet_area(hass: HomeAssistant, site) -> None:
    await _setup(hass, {"mode": "area", "country": "cz", "area": "1100"}, "Praha", "cz_1100")
    assert _state(hass, "sensor.praha_current_warning_level").state == "0"
    assert _state(hass, "sensor.praha_active_now").state == "None"
    assert _state(hass, "sensor.praha_warnings_today").state == "None"
    assert _state(hass, "sensor.praha_next_warning").state == "None"
    assert _state(hass, "binary_sensor.praha_warning_active").state == "off"


async def test_person_moves_between_countries(hass: HomeAssistant, site) -> None:
    hass.states.async_set(
        "person.jana", "not_home",
        {"friendly_name": "Jana", "latitude": BANSKA_BYSTRICA[0], "longitude": BANSKA_BYSTRICA[1]},
    )
    await _setup(hass, {"mode": "entity", "entity_id": "person.jana"}, "Jana", "entity_person.jana")
    assert _state(hass, "sensor.jana_district").state == "Banská Bystrica"
    assert _state(hass, "sensor.jana_current_warning_level").state == "2"

    hass.states.async_set(
        "person.jana", "not_home",
        {"friendly_name": "Jana", "latitude": LIBEREC[0], "longitude": LIBEREC[1]},
    )
    await hass.async_block_till_done()
    district = _state(hass, "sensor.jana_district")
    assert district.state == "Liberec"
    assert district.attributes["country"] == "cz"
    assert _state(hass, "sensor.jana_current_warning_level").state == "1"

    hass.states.async_set(
        "person.jana", "not_home",
        {"friendly_name": "Jana", "latitude": BELGRADE[0], "longitude": BELGRADE[1]},
    )
    await hass.async_block_till_done()
    assert _state(hass, "sensor.jana_district").state == "Outside supported area"
    assert _state(hass, "sensor.jana_current_warning_level").state == "unavailable"


async def test_format_change_raises_repair_issue(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(CAP_URL, text="<html>Údržba webu</html>")
    entry = MockConfigEntry(
        domain=DOMAIN, data={"mode": "area", "country": "cz", "area": "1100"}, title="Praha"
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "source_format_cz")
    assert issue is not None
    assert issue.translation_placeholders["provider"] == "ČHMÚ"


@pytest.mark.parametrize(
    ("language", "upcoming", "situation_start"),
    [
        ("pl", "Oblodzenie (1) – dziś 17:00", "**Oblodzenie – stopień 1**"),
        ("sk", "Zľadovatenie (1) – dnes 17:00", "**Zľadovatenie – 1. stupeň**"),
    ],
)
async def test_polish_county(hass: HomeAssistant, site, language, upcoming, situation_start) -> None:
    await _setup(
        hass,
        {"mode": "area", "country": "pl", "area": "0463"},
        "Torun",
        "pl_0463",
        options={"language": language},
    )
    assert _state(hass, "sensor.torun_district").state == "Toruń"
    assert _state(hass, "sensor.torun_current_warning_level").state == "0"
    assert _state(hass, "sensor.torun_warning_level_today").state == "1"
    assert _state(hass, "sensor.torun_next_warning").state == upcoming
    situation = _state(hass, "sensor.torun_situation_details")
    text = situation.attributes["text"]
    assert text.startswith(situation_start)
    assert "80" in text and "%" in text  # pravdepodobnosť z IMGW
    assert "Prognozuje się zamarzanie mokrej nawierzchni" in text  # text IMGW (len po poľsky)


async def test_situation_details_slovak(hass: HomeAssistant, site) -> None:
    await _setup(
        hass,
        {"mode": "area", "country": "sk", "area": "BB"},
        "Banská Bystrica",
        "sk_BB",
        options={"language": "sk"},
    )
    situation = _state(hass, "sensor.banska_bystrica_situation_details")
    assert situation.state == "Sneženie (2), Vietor na horách (1)"
    text = situation.attributes["text"]
    assert text.startswith("**Sneženie – 2. stupeň**  \n11.12. 06:00 – 14.12. 06:00")
    assert "V okrese Banská Bystrica" in text
    assert "**Vietor na horách – 1. stupeň**" in text


async def test_germany_four_levels(hass: HomeAssistant, site, freezer) -> None:
    freezer.move_to(datetime(2026, 12, 13, 12, 0, tzinfo=ZoneInfo("Europe/Berlin")))
    await _setup(
        hass, {"mode": "area", "country": "de", "area": "108111000"}, "Stuttgart", "de_108111000",
        {"language": "de"},
    )
    level = _state(hass, "sensor.stuttgart_current_warning_level")
    assert level.state == "4"
    assert level.attributes["color"] == "purple"
    active = _state(hass, "sensor.stuttgart_active_now")
    assert active.state == "Extremes Gewitter (4), Extreme Hitze (3)"
    assert "Daten: Deutscher Wetterdienst" in active.attributes["attribution"]


@pytest.mark.parametrize(
    ("language", "phenomenon"),
    [("de", "Windböen"), ("sk", "Nárazy vetra"), ("en", "Wind gusts")],
)
async def test_germany_munich(hass: HomeAssistant, site, freezer, language, phenomenon) -> None:
    freezer.move_to(datetime(2026, 12, 13, 12, 0, tzinfo=ZoneInfo("Europe/Berlin")))
    hass.config.latitude, hass.config.longitude = MUNICH
    await _setup(hass, {"mode": "home"}, "Home", "home", {"language": language})
    assert _state(hass, "sensor.home_district").state == "Kreis und Stadt München"
    assert _state(hass, "sensor.home_current_warning_level").state == "1"
    assert _state(hass, "sensor.home_active_now").state == f"{phenomenon} (1)"


@pytest.mark.parametrize(
    ("language", "phenomenon", "text"),
    [("de", "Glatteis", "Warmfront"), ("en", "Black ice", "Caution"), ("sk", "Poľadovica", "Caution")],
)
async def test_austria(hass: HomeAssistant, site, freezer, language, phenomenon, text) -> None:
    freezer.move_to(datetime(2026, 12, 13, 10, 0, tzinfo=ZoneInfo("Europe/Vienna")))
    hass.config.latitude, hass.config.longitude = ALBERSCHWENDE
    await _setup(hass, {"mode": "home"}, "Home", "home", {"language": language})
    assert _state(hass, "sensor.home_district").state == "Alberschwende"
    active = _state(hass, "sensor.home_active_now")
    assert active.state == f"{phenomenon} (1)"
    assert text in active.attributes["warnings"][0]["description"]


METEOALARM_NOW = datetime(2026, 12, 20, 23, 0, tzinfo=ZoneInfo("Europe/Ljubljana"))


@pytest.mark.parametrize(
    ("language", "active", "text"),
    [("hr", "Vjetar (1)", "Jako do olujno jugo."), ("en", "Wind (1)", "gale force gusts"), ("sk", "Vietor (1)", "gale force gusts")],
)
async def test_croatia(hass: HomeAssistant, site, freezer, language, active, text) -> None:
    freezer.move_to(METEOALARM_NOW)
    hass.config.latitude, hass.config.longitude = SPLIT
    await _setup(hass, {"mode": "home"}, "Home", "home", {"language": language})
    assert _state(hass, "sensor.home_district").state == "Splitsko-dalmatinska županija"
    state = _state(hass, "sensor.home_active_now")
    assert state.state == active
    assert text in state.attributes["warnings"][0]["description"]
    assert "DHMZ" in state.attributes["attribution"]


async def test_croatia_area_tomorrow(hass: HomeAssistant, site, freezer) -> None:
    freezer.move_to(METEOALARM_NOW)
    await _setup(
        hass, {"mode": "area", "country": "hr", "area": "HR027"}, "Split", "hr_HR027", {"language": "hr"}
    )
    assert _state(hass, "sensor.split_warnings_tomorrow").state == (
        "Vjetar (1) do 11:59, Kiša (1) 03:00–23:59, Grmljavinsko nevrijeme (1) 04:00–20:59"
    )


async def test_slovenia_region_and_catchments(hass: HomeAssistant, site, freezer) -> None:
    """Kranj: výstrahy regiónu Severozahod + povodňové výstrahy povodí podľa polohy."""
    freezer.move_to(METEOALARM_NOW)
    hass.config.latitude, hass.config.longitude = KRANJ
    await _setup(hass, {"mode": "home"}, "Home", "home", {"language": "sl"})
    assert _state(hass, "sensor.home_district").state == "Severozahodna Slovenija"
    assert _state(hass, "sensor.home_current_warning_level").state == "2"
    assert _state(hass, "sensor.home_active_now").state == (
        "Dež (2), Poplavljanje (2), Poplavljanje (2), Snežni plazovi (1)"
    )


async def test_slovenia_area_from_list(hass: HomeAssistant, site, freezer) -> None:
    freezer.move_to(METEOALARM_NOW)
    await _setup(
        hass, {"mode": "area", "country": "si", "area": "osrednja"}, "Ljubljana", "si_osrednja",
        {"language": "en"},
    )
    # povodia sa priradia podľa bodu vnútri zvoleného regiónu
    assert _state(hass, "sensor.ljubljana_active_now").state == "Rain (1), Flooding (1), Flooding (1)"


@pytest.mark.parametrize(
    ("language", "district", "active"),
    [("uk", "Київ", "Туман (1)"), ("en", "Київ", "Fog (1)"), ("sk", "Київ", "Hmla (1)")],
)
async def test_ukraine(hass: HomeAssistant, site, freezer, language, district, active) -> None:
    freezer.move_to(METEOALARM_NOW)
    hass.config.latitude, hass.config.longitude = KYIV
    await _setup(hass, {"mode": "home"}, "Home", "home", {"language": language})
    assert _state(hass, "sensor.home_district").state == district
    assert _state(hass, "sensor.home_active_now").state == active
    assert _state(hass, "sensor.home_warnings_tomorrow").state == {
        "uk": "Немає", "en": "None", "sk": "Žiadne"
    }[language]


HUNGARY_NOW = datetime(2026, 12, 29, 6, 40, tzinfo=ZoneInfo("Europe/Budapest"))


@pytest.mark.parametrize(
    ("language", "active", "today", "text"),
    [
        ("hu", "Ónos eső (1)", "Ónos eső (1) egész nap", "Gyenge ónos eső."),
        ("en", "Freezing rain (1)", "Freezing rain (1) all day", "There might be light freezing rain."),
        # podmienky HungaroMetu: výstrahy bez zmeny – názov javu sa neprekladá
        ("sk", "Freezing rain (1)", "Freezing rain (1) celý deň", "There might be light freezing rain."),
    ],
)
async def test_hungary(hass: HomeAssistant, site, freezer, language, active, today, text) -> None:
    freezer.move_to(HUNGARY_NOW)
    hass.config.latitude, hass.config.longitude = MISKOLC
    await _setup(hass, {"mode": "home"}, "Home", "home", {"language": language})
    assert _state(hass, "sensor.home_district").state == "Miskolci járás"
    assert _state(hass, "sensor.home_current_warning_level").state == "1"
    state = _state(hass, "sensor.home_active_now")
    assert state.state == active
    assert state.attributes["warnings"][0]["description"].startswith(text)
    assert "HungaroMet" in state.attributes["attribution"]
    assert _state(hass, "sensor.home_warnings_today").state == today
    assert _state(hass, "sensor.home_warning_level_tomorrow").state == "0"


async def test_hungary_budapest_quiet(hass: HomeAssistant, site, freezer) -> None:
    freezer.move_to(HUNGARY_NOW)
    await _setup(
        hass, {"mode": "area", "country": "hu", "area": "101"}, "Budapest", "hu_101",
        {"language": "hu"},
    )
    assert _state(hass, "sensor.budapest_current_warning_level").state == "0"
    assert _state(hass, "sensor.budapest_active_now").state == "Nincs"
