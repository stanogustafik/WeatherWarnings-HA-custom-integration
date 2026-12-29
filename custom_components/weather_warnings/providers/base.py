"""Základ zdroja výstrah (jedna národná meteorologická služba)."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import aiohttp

from ..models import AreaWarnings, ProviderData

USER_AGENT = "HomeAssistant-weather_warnings (+https://github.com/stanogustafik/WeatherWarnings-HA-custom-integration)"
_TIMEOUT = aiohttp.ClientTimeout(total=45)

# Dáta zdroja sú spoločné pre všetky lokality v danej krajine – krátko sa kešujú,
# takže viac sledovaných lokalít nerobí viac rovnakých requestov.
CACHE_TTL = timedelta(seconds=90)


class ProviderError(Exception):
    """Zdroj je nedostupný."""


class ProviderFormatError(ProviderError):
    """Zdroj vrátil dáta v neočakávanom formáte (zmenil sa web/API?)."""


class Provider(ABC):
    """Zdroj výstrah pre jednu krajinu."""

    country: str  # ISO 3166-1 alpha-2, malými písmenami
    name: str  # skratka služby, napr. "SHMÚ"
    attribution: str
    url: str  # stránka s výstrahami pre ľudí
    timezone: str
    # jazyky, v ktorých zdroj publikuje texty výstrah (prvý = hlavný)
    languages: tuple[str, ...]
    # False = podmienky zdroja nedovoľujú výstrahy meniť (preklad názvu javu ani textu)
    modifiable: bool = True

    @classmethod
    def source_language(cls, language: str) -> str:
        """Jazyk zdroja, ktorý je najbližší požadovanému jazyku."""
        return language if language in cls.languages else cls.languages[0]

    def __init__(self, session: aiohttp.ClientSession, language: str) -> None:
        self._session = session
        self.language = language
        self.tz = ZoneInfo(self.timezone)
        self._lock = asyncio.Lock()
        self._data: ProviderData | None = None
        self._ts: datetime | None = None

    async def _get_text(self, url: str) -> str:
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept-Language": self.language},
                timeout=_TIMEOUT,
            ) as resp:
                resp.raise_for_status()
                return await resp.text(encoding="utf-8", errors="replace")
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ProviderError(f"{url}: {err}") from err

    async def async_get_data(self, force: bool = False) -> ProviderData:
        """Dáta pre všetky územia krajiny (s krátkou cache)."""
        async with self._lock:
            now = datetime.now(timezone.utc)
            if (
                not force
                and self._data is not None
                and self._ts is not None
                and now - self._ts < CACHE_TTL
            ):
                return self._data
            self._data = await self._async_fetch()
            self._ts = now
            return self._data

    @abstractmethod
    async def _async_fetch(self) -> ProviderData:
        """Stiahne a rozparsuje výstrahy pre celú krajinu."""

    async def async_enrich(self, area_code: str, area: AreaWarnings) -> None:
        """Voliteľné doplnenie detailov (napr. plného textu) pre jedno územie."""
        return
