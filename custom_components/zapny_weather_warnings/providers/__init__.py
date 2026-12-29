"""Zdroje výstrah podľa krajiny.

Nová krajina = nový modul s triedou odvodenou od Provider, súbor
data/<krajina>.json s územiami a záznam v PROVIDERS.
"""

from __future__ import annotations

from .base import Provider, ProviderError, ProviderFormatError
from .chmi import ChmiProvider
from .dwd import DwdProvider
from .geosphere import GeoSphereProvider
from .hungaromet import HungaroMetProvider
from .imgw import ImgwProvider
from .meteoalarm import ArsoProvider, DhmzProvider, UhmcProvider
from .shmu import ShmuProvider

PROVIDERS: dict[str, type[Provider]] = {
    ShmuProvider.country: ShmuProvider,
    ChmiProvider.country: ChmiProvider,
    ImgwProvider.country: ImgwProvider,
    DwdProvider.country: DwdProvider,
    GeoSphereProvider.country: GeoSphereProvider,
    DhmzProvider.country: DhmzProvider,
    ArsoProvider.country: ArsoProvider,
    UhmcProvider.country: UhmcProvider,
    HungaroMetProvider.country: HungaroMetProvider,
}

__all__ = ["PROVIDERS", "Provider", "ProviderError", "ProviderFormatError"]
