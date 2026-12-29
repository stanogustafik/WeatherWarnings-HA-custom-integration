"""Strojový preklad textov výstrah cez AI úlohu (AI Task) Home Assistanta.

Zdroje publikujú plný text výstrahy často iba vo svojom jazyku (SHMÚ po slovensky,
IMGW po poľsky …). Ak to používateľ zapne, integrácia preloží popis, odporúčania
a názov hodnoty do jazyka výstrah lokality pomocou AI, ktorú má v Home Assistante
nastavenú (OpenAI, Anthropic, Google, lokálna Ollama …).

* Preklad sa vloží priamo do polí `description`, `instruction`, `value_label` –
  karty a automatizácie nič meniť nemusia. Originál ostane v `original`.
* Každý text sa prekladá iba raz: preklady sa ukladajú do úložiska HA a zdieľajú
  ich všetky lokality.
* Preklad beží na pozadí – entity sa najprv ukážu s originálom a hneď po preklade
  sa aktualizujú.
"""

from __future__ import annotations

import asyncio
import dataclasses
import hashlib
import logging
import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from . import texts
from .const import DOMAIN
from .models import Warning

_LOGGER = logging.getLogger(__name__)

AI_TASK_DOMAIN = "ai_task"
AI_TASK_SERVICE = "generate_data"

STORAGE_KEY = f"{DOMAIN}.translations"
STORAGE_VERSION = 1
SAVE_DELAY = 30  # s
MAX_ENTRIES = 3000  # najdlhšie nepoužité preklady sa zahodia
BATCH_SIZE = 8  # textov v jednej požiadavke na AI
TIMEOUT = 180  # s na jednu požiadavku
RETRY_AFTER = 30 * 60  # s po chybe AI sa ďalší pokus odloží

# polia výstrahy, ktoré sa prekladajú
FIELDS = ("description", "instruction", "value_label")

LANGUAGE_NAMES = {
    "sk": "Slovak",
    "cs": "Czech",
    "pl": "Polish",
    "de": "German",
    "en": "English",
    "hr": "Croatian",
    "sl": "Slovenian",
    "uk": "Ukrainian",
    "hu": "Hungarian",
}

INSTRUCTIONS = """You translate official weather warnings issued by a national \
meteorological service from {source} to {target}.

Rules:
- Translate every text completely and faithfully. Do not shorten, summarize, \
explain or add anything.
- Keep numbers, units, times, dates and place names exactly as they are.
- Keep the structure: paragraphs, line breaks and list items starting with "* ".
- Use the usual terminology of weather warnings in {target}.
- Return the translation of each text in the field with the same key (t0, t1, …).

Texts to translate:
{items}"""


def _key(text: str, source: str, target: str) -> str:
    return hashlib.sha256(f"{source}>{target}\n{text}".encode()).hexdigest()[:32]


class Translator:
    """Cache prekladov a volanie AI úlohy – jedna inštancia pre celú integráciu."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._cache: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()
        # po chybe AI sa ďalší pokus odloží – zvlášť pre každú AI entitu, aby chybne
        # nastavená lokalita nezablokovala ostatné
        self._retry_at: dict[str | None, float] = {}
        self._warned: set[str] = set()

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if stored:
            self._cache = stored.get("translations", {})

    def _data_to_save(self) -> dict[str, Any]:
        if len(self._cache) > MAX_ENTRIES:
            newest = sorted(self._cache.items(), key=lambda item: item[1]["used"], reverse=True)
            self._cache = dict(newest[:MAX_ENTRIES])
        return {"translations": self._cache}

    def get(self, text: str, source: str, target: str) -> str | None:
        entry = self._cache.get(_key(text, source, target))
        if entry is None:
            return None
        entry["used"] = int(time.time())
        return entry["text"]

    # --- použitie na výstrahy -----------------------------------------------------

    def apply(self, warning: Warning, source: str, target: str) -> Warning:
        """Výstraha s preloženými textami (tie, ktoré už sú v cache)."""
        if source == target or warning.original is not None:
            return warning
        original = {f: getattr(warning, f) for f in FIELDS if getattr(warning, f)}
        if not original:
            return warning
        translated = {f: self.get(text, source, target) for f, text in original.items()}
        if any(value is None for value in translated.values()):
            return warning  # ešte nie je všetko preložené – zatiaľ originál
        note = texts.machine_translation(source, target)
        last = "instruction" if "instruction" in translated else "description"
        if last in translated:
            translated[last] = f"{translated[last]}\n\n{note}"
        return dataclasses.replace(
            warning, **translated, original={**original, "language": source}
        )

    def missing(self, warnings: list[Warning], source: str, target: str) -> list[str]:
        """Texty, ktoré ešte nie sú preložené."""
        if source == target:
            return []
        result: list[str] = []
        for warning in warnings:
            if warning.original is not None:
                continue
            for field in FIELDS:
                text = getattr(warning, field)
                if text and text not in result and self.get(text, source, target) is None:
                    result.append(text)
        return result

    # --- AI ------------------------------------------------------------------------

    def available(self) -> bool:
        return self.hass.services.has_service(AI_TASK_DOMAIN, AI_TASK_SERVICE)

    async def async_translate(
        self, items: list[str], source: str, target: str, entity_id: str | None
    ) -> bool:
        """Preloží texty, ktoré ešte nie sú v cache. Vráti True, ak pribudol preklad."""
        if not items:
            return False
        if not self.available():
            self._warn_once(
                "missing",
                "Translation of warnings is on, but the AI Task integration is not set up",
            )
            return False
        entity_id = entity_id or self._default_entity()
        if time.monotonic() < self._retry_at.get(entity_id, 0.0):
            return False
        added = False
        async with self._lock:
            # medzitým to mohla preložiť iná lokalita
            items = [t for t in items if self.get(t, source, target) is None]
            for start in range(0, len(items), BATCH_SIZE):
                batch = items[start : start + BATCH_SIZE]
                try:
                    result = await self._async_call(batch, source, target, entity_id)
                except (HomeAssistantError, TimeoutError, ValueError) as err:
                    self._retry_at[entity_id] = time.monotonic() + RETRY_AFTER
                    hint = (
                        " – choose an AI Task entity in the Zapny Weather Warnings options of the"
                        " location, or a preferred one in Settings → AI Task"
                        if entity_id is None
                        else ""
                    )
                    self._warn_once(
                        f"{entity_id}:{err}", "Translation of warnings failed: %s%s", err, hint
                    )
                    break
                now = int(time.time())
                for text, translation in zip(batch, result, strict=True):
                    self._cache[_key(text, source, target)] = {"text": translation, "used": now}
                added = True
        if added:
            self._store.async_delay_save(self._data_to_save, SAVE_DELAY)
        return added

    def _default_entity(self) -> None | str:
        """AI entita, keď lokalita žiadnu nemá zvolenú.

        None = predvolená entita z nastavení Home Assistantu. Ak je v Home Assistante
        jediná AI Task entita, použije sa priamo – funguje to aj bez nastavenej
        predvolenej entity.
        """
        entities = self.hass.states.async_entity_ids(AI_TASK_DOMAIN)
        return entities[0] if len(entities) == 1 else None

    async def _async_call(
        self, batch: list[str], source: str, target: str, entity_id: str | None
    ) -> list[str]:
        keys = [f"t{i}" for i in range(len(batch))]
        items = "\n\n".join(f"{key}:\n<<<\n{text}\n>>>" for key, text in zip(keys, batch))
        data: dict[str, Any] = {
            "task_name": "Weather warnings translation",
            "instructions": INSTRUCTIONS.format(
                source=LANGUAGE_NAMES.get(source, source),
                target=LANGUAGE_NAMES.get(target, target),
                items=items,
            ),
            "structure": {
                key: {
                    "description": f"{LANGUAGE_NAMES.get(target, target)} translation of {key}",
                    "required": True,
                    "selector": {"text": {"multiline": True}},
                }
                for key in keys
            },
        }
        if entity_id:
            data["entity_id"] = entity_id
        async with asyncio.timeout(TIMEOUT):
            response = await self.hass.services.async_call(
                AI_TASK_DOMAIN,
                AI_TASK_SERVICE,
                data,
                blocking=True,
                return_response=True,
            )
        result = (response or {}).get("data")
        if not isinstance(result, dict):
            raise ValueError("AI returned no structured data")
        translations = [result.get(key) for key in keys]
        if not all(isinstance(t, str) and t.strip() for t in translations):
            raise ValueError("AI did not return all translations")
        return [t.strip() for t in translations]

    def _warn_once(self, key: str, message: str, *args: Any) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _LOGGER.warning(message, *args)


async def async_get_translator(hass: HomeAssistant) -> Translator:
    """Zdieľaný prekladač (načíta cache pri prvom použití)."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if "translator" not in domain_data:
        translator = Translator(hass)
        domain_data["translator"] = translator
        await translator.async_load()
    return domain_data["translator"]
