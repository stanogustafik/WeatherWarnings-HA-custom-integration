"""HTTP klient pre www.shmu.sk."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

import aiohttp

from .const import DAYS, PAGE_CACHE_TTL, PAGE_URL, POPUP_URL
from .parser import PageData, ShmuParseError, Warning, parse_page, parse_popup

_LOGGER = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": "HomeAssistant-shmu_vystrahy (+https://www.home-assistant.io)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "sk",
}
_TIMEOUT = aiohttp.ClientTimeout(total=30)


class ShmuConnectionError(Exception):
    """Chyba pri komunikácii so SHMÚ."""


class ShmuClient:
    """Sťahuje a parsuje stránky SHMÚ.

    Hlavné stránky (pre dni 0–2) sú spoločné pre všetky okresy, preto sa
    krátko kešujú – pri viacerých nakonfigurovaných okresoch sa sťahujú raz.
    """

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._lock = asyncio.Lock()
        self._pages: dict[int, PageData] | None = None
        self._pages_ts: datetime | None = None

    async def _get(self, url: str) -> str:
        try:
            async with self._session.get(
                url, headers=_HEADERS, timeout=_TIMEOUT
            ) as resp:
                resp.raise_for_status()
                return await resp.text(encoding="utf-8", errors="replace")
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ShmuConnectionError(f"{url}: {err}") from err

    async def async_get_pages(self, force: bool = False) -> dict[int, PageData]:
        """Vráti dáta hlavnej stránky pre všetky dni (s krátkou cache)."""
        async with self._lock:
            now = datetime.now(timezone.utc)
            if (
                not force
                and self._pages is not None
                and self._pages_ts is not None
                and now - self._pages_ts < PAGE_CACHE_TTL
            ):
                return self._pages

            texts = await asyncio.gather(
                *(self._get(PAGE_URL.format(day=day)) for day in range(DAYS))
            )
            pages = {day: parse_page(text, day) for day, text in enumerate(texts)}
            self._pages = pages
            self._pages_ts = now
            return pages

    async def async_get_popup(self, code: str) -> list[Warning]:
        """Detailné výstrahy (s textom) pre jeden okres."""
        text = await self._get(POPUP_URL.format(code=code))
        return parse_popup(text)


__all__ = ["ShmuClient", "ShmuConnectionError", "ShmuParseError"]
