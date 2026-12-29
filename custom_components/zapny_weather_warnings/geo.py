"""Územia (okresy, ORP …) a určenie územia podľa GPS polohy."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Bod mimo všetkých polygónov (napr. tesne za zjednodušenou hranicou) sa
# priradí najbližšiemu územiu, ak je bližšie ako táto vzdialenosť.
MAX_SNAP_KM = 5.0


@dataclass(frozen=True, slots=True)
class Area:
    country: str
    code: str
    name: str
    region: str
    polygons: tuple[tuple[tuple[float, float], ...], ...]  # (lon, lat)
    bbox: tuple[float, float, float, float]  # min_lon, min_lat, max_lon, max_lat


@cache
def load_areas(country: str) -> dict[str, Area]:
    """Načíta územia krajiny (blokujúce – volať v executore)."""
    raw = json.loads((DATA_DIR / f"{country}.json").read_text(encoding="utf-8"))
    areas: dict[str, Area] = {}
    for code, item in raw["areas"].items():
        polys = tuple(tuple((p[0], p[1]) for p in ring) for ring in item["polygons"])
        lons = [p[0] for ring in polys for p in ring]
        lats = [p[1] for ring in polys for p in ring]
        areas[code] = Area(
            country=country,
            code=code,
            name=item["name"],
            region=item["region"],
            polygons=polys,
            bbox=(min(lons), min(lats), max(lons), max(lats)),
        )
    return areas


@cache
def load_aliases(country: str) -> dict[str, str]:
    """Staré kódy území (napr. zlúčené obce) -> súčasný kód (blokujúce)."""
    raw = json.loads((DATA_DIR / f"{country}.json").read_text(encoding="utf-8"))
    return raw.get("aliases", {})


def get_area(country: str, code: str) -> Area | None:
    """Územie podľa kódu, aj podľa starého kódu (blokujúce – volať v executore)."""
    areas = load_areas(country)
    return areas.get(code) or areas.get(load_aliases(country).get(code, ""))


def _in_ring(lon: float, lat: float, ring: tuple[tuple[float, float], ...]) -> bool:
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def in_polygons(polygons: tuple[tuple[tuple[float, float], ...], ...], lon: float, lat: float) -> bool:
    """Leží bod v polygóne (pravidlo párnosti – diery sa odčítajú)?"""
    return sum(_in_ring(lon, lat, ring) for ring in polygons) % 2 == 1


def _contains(area: Area, lon: float, lat: float) -> bool:
    min_lon, min_lat, max_lon, max_lat = area.bbox
    if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
        return False
    return sum(_in_ring(lon, lat, ring) for ring in area.polygons) % 2 == 1


def _distance_km(area: Area, lon: float, lat: float) -> float:
    """Približná vzdialenosť bodu od hranice územia."""
    kx = 111.32 * math.cos(math.radians(lat))
    ky = 110.57
    best = math.inf
    for ring in area.polygons:
        for i in range(len(ring)):
            x1, y1 = ring[i]
            x2, y2 = ring[(i + 1) % len(ring)]
            ax, ay = (x1 - lon) * kx, (y1 - lat) * ky
            bx, by = (x2 - lon) * kx, (y2 - lat) * ky
            dx, dy = bx - ax, by - ay
            seg = dx * dx + dy * dy
            t = 0.0 if seg == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg))
            best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


def locate(countries: list[str], lat: float, lon: float) -> Area | None:
    """Nájde územie, v ktorom leží bod (blokujúce – volať v executore)."""
    candidates: list[Area] = []
    containing: list[Area] = []
    for country in countries:
        for area in load_areas(country).values():
            if _contains(area, lon, lat):
                containing.append(area)
                break  # v rámci krajiny sa územia neprekrývajú
            min_lon, min_lat, max_lon, max_lat = area.bbox
            margin = 0.1
            if (
                min_lon - margin <= lon <= max_lon + margin
                and min_lat - margin <= lat <= max_lat + margin
            ):
                candidates.append(area)
    if len(containing) == 1:
        return containing[0]
    if containing:
        # Pri štátnej hranici sa (zjednodušené) územia susedných krajín môžu mierne
        # prekrývať – vyhrá to, v ktorom leží bod hlbšie (ďalej od jeho hranice).
        return max(containing, key=lambda area: _distance_km(area, lon, lat))
    best: tuple[float, Area | None] = (math.inf, None)
    for area in candidates:
        dist = _distance_km(area, lon, lat)
        if dist < best[0]:
            best = (dist, area)
    return best[1] if best[0] <= MAX_SNAP_KM else None


def point_inside(area: Area) -> tuple[float, float]:
    """Bod (lon, lat) určite vnútri územia – napr. na dopyt zdroja podľa súradníc."""
    ring = max(area.polygons, key=len)
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    lon, lat = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
    if _contains(area, lon, lat):
        return lon, lat
    # vodorovná čiara cez stred: najširší úsek vnútri územia
    best: tuple[float, tuple[float, float]] = (-1.0, (lon, lat))
    for frac in (0.5, 0.35, 0.65, 0.2, 0.8):
        y = min(lats) + (max(lats) - min(lats)) * frac
        xs = sorted(
            x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            for poly in area.polygons
            for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1])
            if (y1 > y) != (y2 > y)
        )
        for a, b in zip(xs[::2], xs[1::2]):
            if b - a > best[0]:
                best = (b - a, ((a + b) / 2, y))
    return best[1]
