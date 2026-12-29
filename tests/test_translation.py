"""Strojový preklad textov výstrah cez AI úlohu (simulovaná služba ai_task.generate_data)."""

import re

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError

from custom_components.zapny_weather_warnings import texts

from .test_integration import _setup, _state, frozen, site  # noqa: F401

LIBEREC = {"mode": "area", "country": "cz", "area": "5105"}
WARNING = "sensor.liberec_current_warning_level"


@pytest.fixture
def ai(hass: HomeAssistant):
    """Simulovaná AI: „preloží“ text pridaním značky [sk]; dá sa prepnúť na chybu."""
    calls: list[dict] = []
    state = {"fail": False}

    async def generate_data(call: ServiceCall) -> dict:
        calls.append(dict(call.data))
        if state["fail"]:
            raise HomeAssistantError("model unavailable")
        sources = re.findall(r"<<<\n(.*?)\n>>>", call.data["instructions"], re.S)
        assert len(sources) == len(call.data["structure"])
        return {
            "conversation_id": "x",
            "data": {f"t{i}": f"[sk] {text}" for i, text in enumerate(sources)},
        }

    hass.services.async_register(
        "ai_task", "generate_data", generate_data, supports_response=SupportsResponse.ONLY
    )
    return calls, state


async def _liberec(hass, options):
    entry = await _setup(hass, LIBEREC, "Liberec", "cz_5105", options=options)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


async def test_translates_into_warning_language(hass: HomeAssistant, site, ai) -> None:
    calls, _ = ai
    await _liberec(hass, {"language": "sk", "translate": True, "ai_task_entity": "ai_task.test"})
    warning = _state(hass, WARNING).attributes["warnings"][0]
    # názov javu je z tabuľky integrácie, text výstrahy preložila AI
    assert warning["phenomenon"] == "Rizikové snehové javy"
    assert warning["description"].startswith("[sk] ")
    note = texts.machine_translation("cs", "sk")
    assert note == "(Strojový preklad, originál: čeština)"
    last = "instruction" if "instruction" in warning else "description"
    assert warning[last].endswith(note)
    original = warning["original"]
    assert original["language"] == "cs"
    assert warning["description"].startswith(f"[sk] {original['description']}")
    # celý text situácie (pre kartu Markdown) je tiež preložený
    situation = _state(hass, "sensor.liberec_situation_details").attributes["text"]
    assert "[sk] " in situation
    assert calls and calls[0]["entity_id"] == "ai_task.test"
    assert "from Czech to Slovak" in calls[0]["instructions"]


async def test_each_text_translated_once(hass: HomeAssistant, site, ai) -> None:
    calls, _ = ai
    entry = await _liberec(hass, {"language": "sk", "translate": True})
    count = len(calls)
    assert count > 0
    assert "entity_id" not in calls[0]  # predvolená entita AI úlohy
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(calls) == count
    assert _state(hass, WARNING).attributes["warnings"][0]["description"].startswith("[sk] ")


async def test_ai_error_keeps_original(hass: HomeAssistant, site, ai, caplog) -> None:
    calls, state = ai
    state["fail"] = True
    await _liberec(hass, {"language": "sk", "translate": True})
    warning = _state(hass, WARNING).attributes["warnings"][0]
    assert not warning["description"].startswith("[sk]")
    assert "original" not in warning
    assert "Translation of warnings failed" in caplog.text
    assert len(calls) == 1  # po chybe sa ďalšie dávky neskúšajú


async def test_without_ai_task(hass: HomeAssistant, site, caplog) -> None:
    await _liberec(hass, {"language": "sk", "translate": True})
    warning = _state(hass, WARNING).attributes["warnings"][0]
    assert "original" not in warning
    assert "AI Task integration is not set up" in caplog.text


async def test_off_by_default(hass: HomeAssistant, site, ai) -> None:
    calls, _ = ai
    await _liberec(hass, {"language": "sk"})
    assert calls == []
    assert "original" not in _state(hass, WARNING).attributes["warnings"][0]


async def test_same_language_not_translated(hass: HomeAssistant, site, ai) -> None:
    calls, _ = ai
    # SHMÚ publikuje po slovensky – slovenčinu netreba prekladať
    await _setup(
        hass,
        {"mode": "area", "country": "sk", "area": "BB"},
        "Banská Bystrica",
        "sk_bb",
        options={"language": "sk", "translate": True},
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert calls == []


async def test_options_flow(hass: HomeAssistant, site, ai) -> None:
    entry = await _liberec(hass, {})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert {"translate", "ai_task_entity"} <= {str(k) for k in result["data_schema"].schema}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"language": "sk", "scan_interval": 15, "descriptions": True, "translate": True},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["translate"] is True


def _ai_entities(hass, fail_for=(), require_entity=False):
    """AI úloha s entitami; zlyhá pre zvolené entity alebo bez entity."""
    calls: list[dict] = []

    async def generate_data(call: ServiceCall) -> dict:
        calls.append(dict(call.data))
        entity_id = call.data.get("entity_id")
        if entity_id is None and require_entity:
            raise HomeAssistantError("No entity_id provided and no preferred entity set")
        if entity_id in fail_for:
            raise HomeAssistantError("model unavailable")
        sources = re.findall(r"<<<\n(.*?)\n>>>", call.data["instructions"], re.S)
        return {"conversation_id": "x", "data": {f"t{i}": f"[sk] {t}" for i, t in enumerate(sources)}}

    hass.services.async_register(
        "ai_task", "generate_data", generate_data, supports_response=SupportsResponse.ONLY
    )
    return calls


async def test_single_ai_entity_used_without_preferred(hass: HomeAssistant, site) -> None:
    """Bez zvolenej aj predvolenej entity sa použije jediná AI Task entita."""
    hass.states.async_set("ai_task.google_ai_task", "unknown")
    calls = _ai_entities(hass, require_entity=True)
    await _liberec(hass, {"language": "sk", "translate": True})
    assert calls[0]["entity_id"] == "ai_task.google_ai_task"
    assert _state(hass, WARNING).attributes["warnings"][0]["description"].startswith("[sk] ")


async def test_failing_location_does_not_block_others(hass: HomeAssistant, site, caplog) -> None:
    """Lokalita bez AI entity zlyhá, ostatné lokality sa prekladajú ďalej."""
    hass.states.async_set("ai_task.one", "unknown")
    hass.states.async_set("ai_task.two", "unknown")  # dve entity – žiadna sa nevyberie sama
    _ai_entities(hass, require_entity=True)
    await _liberec(hass, {"language": "sk", "translate": True})
    assert "original" not in _state(hass, WARNING).attributes["warnings"][0]
    assert "choose an AI Task entity" in caplog.text
    await _setup(
        hass, {"mode": "area", "country": "cz", "area": "5108"}, "Druha", "cz_5108",
        options={"language": "sk", "translate": True, "ai_task_entity": "ai_task.two"},
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    other = _state(hass, "sensor.druha_current_warning_level").attributes["warnings"]
    assert other and other[0]["description"].startswith("[sk] ")


async def test_hungaromet_never_translated(hass: HomeAssistant, site, ai, freezer) -> None:
    """Podmienky HungaroMetu nedovoľujú výstrahy meniť – preklad sa nepoužije."""
    from .test_integration import HUNGARY_NOW, MISKOLC

    calls, _ = ai
    freezer.move_to(HUNGARY_NOW)
    hass.config.latitude, hass.config.longitude = MISKOLC
    await _setup(hass, {"mode": "home"}, "Home", "home", options={"language": "sk", "translate": True})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert calls == []
    warning = _state(hass, "sensor.home_active_now").attributes["warnings"][0]
    assert warning["phenomenon"] == "Freezing rain"
    assert "original" not in warning
