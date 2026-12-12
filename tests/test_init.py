"""Test nastavenia integrácie v Home Assistant."""

from datetime import datetime
from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.shmu_vystrahy.const import DOMAIN, PAGE_URL, POPUP_URL
from custom_components.shmu_vystrahy.parser import TZ

from .conftest import load_fixture

NOW = datetime(2026, 12, 12, 14, 0, tzinfo=TZ)


def _mock_site(aioclient_mock):
    for day in range(3):
        aioclient_mock.get(PAGE_URL.format(day=day), text=load_fixture(f"page_d{day}.html"))
    aioclient_mock.get(POPUP_URL.format(code="BB"), text=load_fixture("popup_bb.html"))
    aioclient_mock.get(POPUP_URL.format(code="KE"), text=load_fixture("popup_ke.html"))


async def test_config_flow(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_site(aioclient_mock)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    with patch("custom_components.shmu_vystrahy.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"district": "BB"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Banská Bystrica"
    assert result["data"] == {"district": "BB"}


async def test_sensors(hass: HomeAssistant, aioclient_mock, freezer) -> None:
    freezer.move_to(NOW)
    _mock_site(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, data={"district": "BB"}, unique_id="BB")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    prefix = "shmu_vystrahy_banska_bystrica"
    current = hass.states.get(f"sensor.{prefix}_current_warning_level")
    assert current.state == "2"
    assert current.attributes["color"] == "orange"
    assert current.attributes["phenomena"] == ["Sneženie", "Vietor na horách"]
    assert current.attributes["warnings"][0]["description"].startswith("V okrese")

    assert hass.states.get(f"sensor.{prefix}_warning_level_today").state == "2"
    assert hass.states.get(f"sensor.{prefix}_warning_level_tomorrow").state == "2"
    day_after = hass.states.get(f"sensor.{prefix}_warning_level_day_after_tomorrow")
    assert day_after.state == "2"
    assert day_after.attributes["phenomena"] == ["Sneženie"]
    assert hass.states.get(f"sensor.{prefix}_active_warnings").state == "2"
    assert (
        hass.states.get(f"sensor.{prefix}_active_phenomena").state
        == "Sneženie (2. st.), Vietor na horách (1. st.)"
    )
    assert hass.states.get(f"binary_sensor.{prefix}_warning_active").state == "on"
    assert hass.states.get(f"sensor.{prefix}_shmu_last_update").state == dt_util.as_utc(
        datetime(2026, 12, 11, 23, 30, tzinfo=TZ)
    ).isoformat()


async def test_quiet_district(hass: HomeAssistant, aioclient_mock, freezer) -> None:
    freezer.move_to(NOW)
    _mock_site(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, data={"district": "KE"}, unique_id="KE")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    prefix = "shmu_vystrahy_kosice_mesto"
    assert hass.states.get(f"sensor.{prefix}_current_warning_level").state == "0"
    assert hass.states.get(f"sensor.{prefix}_active_phenomena").state == "Žiadne"
    assert hass.states.get(f"binary_sensor.{prefix}_warning_active").state == "off"
