#!/usr/bin/env python3
"""Vygeneruje súbory s územiami (názvy + hranice) pre integráciu.

Výstup: custom_components/weather_warnings/data/<krajina>.json

    {"areas": {"<kód>": {"name": ..., "region": ..., "polygons": [[[lon, lat], ...], ...]}}}

Zdroje:
  SK – okresy SHMÚ:  https://www.shmu.sk/assets/maps/meteo_map.json (GeoJSON, WGS84)
  CZ – ORP ČHMÚ:     https://vystrahy-cr.chmi.cz/data/map.svg (SVG v rovnobežkovom
                     zobrazení, georeferencované podľa krajných bodov ČR)
       názvy ORP:    číselník ORP (kód CISORP, názov, kraj), napr.
                     https://raw.githubusercontent.com/msusicky/ockovani-covid/HEAD/data/obce_orp.csv
                     (overené proti názvom v https://vystrahy-cr.chmi.cz/data2/alerts.json)

Použitie:
    python scripts/build_geodata.py --sk meteo_map.json --cz-svg map.svg --cz-names obce_orp.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "custom_components/weather_warnings/data"

# Krajné body ČR (WGS84) – používajú sa na georeferencovanie SVG mapy ČHMÚ
CZ_LON_W, CZ_LON_E = 12.0905, 18.8592
CZ_LAT_S, CZ_LAT_N = 48.5518, 51.0557

SK_REGIONS = {
    "BA": "Bratislavský", "MA": "Bratislavský", "PK": "Bratislavský", "SC": "Bratislavský",
    "DS": "Trnavský", "GA": "Trnavský", "HC": "Trnavský", "PN": "Trnavský", "SE": "Trnavský",
    "SI": "Trnavský", "TT": "Trnavský",
    "BN": "Trenčiansky", "IL": "Trenčiansky", "MY": "Trenčiansky", "NM": "Trenčiansky",
    "PB": "Trenčiansky", "PD": "Trenčiansky", "PE": "Trenčiansky", "PU": "Trenčiansky",
    "TN": "Trenčiansky",
    "KN": "Nitriansky", "LV": "Nitriansky", "NR": "Nitriansky", "NZ": "Nitriansky",
    "SA": "Nitriansky", "TO": "Nitriansky", "ZM": "Nitriansky",
    "BY": "Žilinský", "CA": "Žilinský", "DK": "Žilinský", "KM": "Žilinský", "LM": "Žilinský",
    "MT": "Žilinský", "NO": "Žilinský", "RK": "Žilinský", "TR": "Žilinský", "TS": "Žilinský",
    "ZA": "Žilinský",
    "BB": "Banskobystrický", "BR": "Banskobystrický", "BS": "Banskobystrický",
    "DT": "Banskobystrický", "KA": "Banskobystrický", "LC": "Banskobystrický",
    "PT": "Banskobystrický", "RA": "Banskobystrický", "RS": "Banskobystrický",
    "VK": "Banskobystrický", "ZC": "Banskobystrický", "ZH": "Banskobystrický",
    "ZV": "Banskobystrický",
    "BJ": "Prešovský", "HE": "Prešovský", "KK": "Prešovský", "LE": "Prešovský",
    "ML": "Prešovský", "PO": "Prešovský", "PP": "Prešovský", "SB": "Prešovský",
    "SK": "Prešovský", "SL": "Prešovský", "SP": "Prešovský", "SV": "Prešovský",
    "VT": "Prešovský",
    "GL": "Košický", "KE": "Košický", "KS": "Košický", "MI": "Košický", "RV": "Košický",
    "SN": "Košický", "SO": "Košický", "TV": "Košický",
}


def _simplify(points: list[list[float]], tol: float) -> list[list[float]]:
    """Douglas–Peucker zjednodušenie lomenej čiary."""
    if len(points) < 4:
        return points

    def perp(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == dy == 0:
            return ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
        return abs(dy * x - dx * y + x2 * y1 - y2 * x1) / (dx * dx + dy * dy) ** 0.5

    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        i, j = stack.pop()
        best, idx = 0.0, None
        for k in range(i + 1, j):
            d = perp(points[k], points[i], points[j])
            if d > best:
                best, idx = d, k
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(i, idx), (idx, j)]
    return [p for p, k in zip(points, keep) if k]


def _ring(points, tol: float, ndigits: int) -> list[list[float]]:
    pts = _simplify([[float(x), float(y)] for x, y in points], tol)
    return [[round(x, ndigits), round(y, ndigits)] for x, y in pts]


def build_sk(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    areas = {}
    for feature in data["features"]:
        props = feature["properties"]
        geom = feature["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        rings = [_ring(poly[0], 0.002, 4) for poly in polys]
        areas[props["SKRATKA"]] = {
            "name": props["NAZOV_OKRE"],
            "region": SK_REGIONS[props["SKRATKA"]] + " kraj",
            "polygons": rings,
        }
    return {"areas": dict(sorted(areas.items()))}


def build_cz(svg_path: Path, names_path: Path) -> dict:
    svg = svg_path.read_text(encoding="utf-8")
    groups = re.findall(r'<g id="cz\.chmi\.orp:(\d+)"[^>]*>(.*?)</g>', svg, re.S)
    raw: dict[str, list[list[tuple[float, float]]]] = {}
    for code, body in groups:
        rings = []
        for d in re.findall(r' d="([^"]+)"', body):
            for part in re.split(r"[Mm]", d):
                pts = re.findall(r"(-?\d+(?:\.\d+)?)[ ,]+(-?\d+(?:\.\d+)?)", part)
                if len(pts) >= 3:
                    rings.append([(float(x), float(y)) for x, y in pts])
        raw[code] = rings
    xs = [x for rs in raw.values() for r in rs for x, _ in r]
    ys = [y for rs in raw.values() for r in rs for _, y in r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    def to_lonlat(x: float, y: float) -> tuple[float, float]:
        lon = CZ_LON_W + (x - x0) / (x1 - x0) * (CZ_LON_E - CZ_LON_W)
        lat = CZ_LAT_N - (y - y0) / (y1 - y0) * (CZ_LAT_N - CZ_LAT_S)
        return lon, lat

    with names_path.open(encoding="utf-8") as fh:
        names = {
            row["kod_obce_orp"]: (row["nazev_obce"], row["nazev_kraj"])
            for row in csv.DictReader(fh, delimiter=";")
        }
    areas = {}
    for code, rings in raw.items():
        name, region = names[code]
        if region not in ("Hlavní město Praha", "Vysočina"):
            region += " kraj"
        areas[code] = {
            "name": name,
            "region": region,
            # zjednodušenie v pixeloch mapy (1 px ≈ 350 m), potom prevod na WGS84
            "polygons": [
                [[round(c, 4) for c in to_lonlat(x, y)] for x, y in _simplify(r, 0.9)]
                for r in rings
            ],
        }
    return {"areas": dict(sorted(areas.items()))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sk", type=Path, required=True)
    ap.add_argument("--cz-svg", type=Path, required=True)
    ap.add_argument("--cz-names", type=Path, required=True)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for country, data in (
        ("sk", build_sk(args.sk)),
        ("cz", build_cz(args.cz_svg, args.cz_names)),
    ):
        target = OUT / f"{country}.json"
        target.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
        print(f"{target}: {len(data['areas'])} území, {target.stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
