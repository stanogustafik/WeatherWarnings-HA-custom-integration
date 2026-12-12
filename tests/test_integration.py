"""Nastavenie integrácie a entity v Home Assistant."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.weather_warnings.const import DOMAIN
from custom_components.weather_warnings.providers.chmi import CAP_URL
from custom_components.weather_warnings.providers.shmu import PAGE_URL, POPUP_URL

from .conftest import load_fixture

NOW = datetime(2026, 12, 12, 14, 0, tzinfo=ZoneInfo("Europe/Bratislava"))
BANSKA_BYSTRICA = (48.7363, 19.1462)
LIBEREC = (50.7671, 15.0562)


@pytest.fixture
def site(aioclient_mock):
    for day in range(3):
        aioclient_mock.get(PAGE_URL.format(day=day), text=load_fixture(f"page_d{day}.html"))
    aioclient_mock.get(POPUP_URL.format(code="BB"), text=load_fixture("popup_bb.html"))
    aioclient_mock.get(CAP_URL, text=load_fixture("chmi_cap.xml"))
    return aioclient_mock


@pytest.fixture(autouse=True)
def frozen(freezer):
    freezer.move_to(NOW)


async def _setup(hass: HomeAssistant, data: dict, title: str, unique_id: str) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data=data, title=title, unique_id=unique_id)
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
    hass.config.latitude, hass.config.longitude = 48.2082, 16.3738  # Viedeň
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "home"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "home_outside"


async def test_flow_coordinates(hass: HomeAssistant, site) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "coordinates"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 52.52, "longitude": 13.405}}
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
    assert current.attributes["phenomena"] == ["Sneženie", "Vietor na horách"]
    assert current.attributes["warnings"][0]["description"].startswith("V okrese")
    assert _state(hass, f"{p}_warning_level_today").state == "2"
    assert _state(hass, f"{p}_warning_level_day_after_tomorrow").state == "2"
    assert _state(hass, f"{p}_active_phenomena").state == "Sneženie (2), Vietor na horách (1)"
    assert _state(hass, "binary_sensor.banska_bystrica_warning_active").state == "on"


async def test_czech_orp(hass: HomeAssistant, site) -> None:
    await _setup(hass, {"mode": "area", "country": "cz", "area": "5105"}, "Liberec", "cz_5105")
    p = "sensor.liberec"
    current = _state(hass, f"{p}_current_warning_level")
    assert current.state == "1"
    assert current.attributes["warnings"][0]["phenomenon"] == "Moderate Snow Related Impact"
    assert current.attributes["warnings"][0]["instruction"]
    assert _state(hass, f"{p}_warning_level_tomorrow").state == "1"
    assert _state(hass, f"{p}_warning_level_day_after_tomorrow").state == "0"
    assert _state(hass, f"{p}_district").attributes["region"] == "Liberecký kraj"


async def test_quiet_area(hass: HomeAssistant, site) -> None:
    await _setup(hass, {"mode": "area", "country": "cz", "area": "1100"}, "Praha", "cz_1100")
    assert _state(hass, "sensor.praha_current_warning_level").state == "0"
    assert _state(hass, "sensor.praha_active_phenomena").state == "None"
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
        {"friendly_name": "Jana", "latitude": 48.2082, "longitude": 16.3738},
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
