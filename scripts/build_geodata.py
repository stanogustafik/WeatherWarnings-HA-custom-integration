#!/usr/bin/env python3
"""Vygeneruje súbory s územiami (názvy + hranice) pre integráciu.

Výstup: custom_components/weather_warnings/data/<krajina>.json

    {"areas": {"<kód>": {"name": ..., "region": ..., "polygons": [[[lon, lat], ...], ...]}}}

Zdroje:
  SK – okresy SHMÚ:  https://www.shmu.sk/assets/maps/meteo_map.json (GeoJSON, WGS84)
  CZ – ORP ČHMÚ:     https://vystrahy-cr.chmi.cz/data/map.svg (SVG bez súradníc;
                     prevod pixelov na WGS84 je kvadratický polynóm nafitovaný na presné
                     hranice SR a PL a krajné body ČR – viď scripts/fit_cz_georef.py)
       názvy ORP:    číselník ORP (kód CISORP, názov, kraj), napr.
                     https://raw.githubusercontent.com/msusicky/ockovani-covid/HEAD/data/obce_orp.csv
                     (overené proti názvom v https://vystrahy-cr.chmi.cz/data2/alerts.json)
  PL – powiaty (kód TERYT) a województwa, GeoJSON WGS84 z Geoportalu (public domain):
       https://github.com/waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy
       (powiaty.json, wojewodztwa.json)
  DE – výstražné oblasti DWD (WARNCELLID), WFS geoserver DWD, GeoJSON v EPSG:4326:
       https://maps.dwd.de/geoserver/dwd/ows?service=WFS&version=2.0.0&request=GetFeature
       &typeName=dwd:Warngebiete_Kreise&outputFormat=application/json&srsName=EPSG:4326
  AT – obce (Gemeindekennziffer), CC BY 4.0 Statistik Austria, zjednodušené
       https://github.com/ginseng666/GeoJSON-TopoJSON-Austria (Flooh Perlot, CC BY 4.0):
       2021/simplified-99.5/gemeinden_995_geo.json, 2021/simplified-99.5/bezirke_995_geo.json
       a 2017/special/gemeinden_wien_bezirke_geo.json (viedenské okresy majú v GeoSphere
       vlastné kódy 9xx01); zlúčenia obcí po roku 2021 sú v AT_MERGES

Použitie (každá krajina je voliteľná):
    python scripts/build_geodata.py --sk meteo_map.json --cz-svg map.svg --cz-names obce_orp.csv \
        --pl-powiaty powiaty.json --pl-wojewodztwa wojewodztwa.json \
        --de kreise.json --at-gemeinden gemeinden_995_geo.json --at-bezirke bezirke_995_geo.json \
        --at-wien gemeinden_wien_bezirke_geo.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "custom_components/weather_warnings/data"

# Prevod pixelov SVG mapy ČHMÚ na (lon, lat): [x, y, 1, x²/1e3, xy/1e3, y²/1e3] · koef.
# Výstup scripts/fit_cz_georef.py (odchýlka na hraniciach so SR a PL ~0,15 km).
CZ_GEOREF = (
    (0.00510411560107464, 0.00025259031038886003, 11.672872505351043,
     -1.3870737167519184e-05, -0.0002800236100255716, -4.571828977673906e-05),
    (0.00016231296289944577, -0.0032032037070689467, 51.118751049897654,
     -0.000106551827077794, -1.106078439203708e-06, 2.865231712875669e-06),
)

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


def _all_rings(geom: dict, tol: float, ndigits: int) -> list[list[list[float]]]:
    """Všetky kružnice (aj diery – geo.py používa pravidlo párnosti)."""
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    rings = [_ring(ring, tol, ndigits) for poly in polys for ring in poly]
    rings = [r for r in rings if len(r) >= 4]
    if not rings:  # malé územie (napr. Rattenberg) – bez zjednodušenia
        rings = [_ring(ring, 0, 5) for poly in polys for ring in poly]
    return rings


def build_sk(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    areas = {}
    for feature in data["features"]:
        props = feature["properties"]
        areas[props["SKRATKA"]] = {
            "name": props["NAZOV_OKRE"],
            "region": SK_REGIONS[props["SKRATKA"]] + " kraj",
            "polygons": _all_rings(feature["geometry"], 0.002, 4),  # Košice-okolie má dieru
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
    def to_lonlat(x: float, y: float) -> tuple[float, float]:
        terms = (x, y, 1.0, x * x / 1e3, x * y / 1e3, y * y / 1e3)
        lon, lat = (sum(c * t for c, t in zip(row, terms)) for row in CZ_GEOREF)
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


def build_pl(powiaty_path: Path, wojewodztwa_path: Path) -> dict:
    regions = {
        f["properties"]["JPT_KOD_JE"]: "województwo " + f["properties"]["JPT_NAZWA_"]
        for f in json.loads(wojewodztwa_path.read_text(encoding="utf-8"))["features"]
    }
    areas = {}
    for feature in json.loads(powiaty_path.read_text(encoding="utf-8"))["features"]:
        props, geom = feature["properties"], feature["geometry"]
        code, name = props["JPT_KOD_JE"], props["JPT_NAZWA_"]
        # mestské okresy („powiat Kraków“) -> „Kraków“, ostatné ostanú „powiat krakowski“
        if name.startswith("powiat ") and name[7:8].isupper():
            name = name[7:]
        areas[code] = {
            "name": name,
            "region": regions[code[:2]],
            # aj diery – okolitý okres (powiat toruński) nesmie pokryť mesto (Toruń)
            "polygons": _all_rings(geom, 0.005, 3),
        }
    return {"areas": dict(sorted(areas.items()))}


DE_STATES = {
    "BW": "Baden-Württemberg", "BY": "Bayern", "BE": "Berlin", "BB": "Brandenburg",
    "HB": "Bremen", "HH": "Hamburg", "HE": "Hessen", "MV": "Mecklenburg-Vorpommern",
    "NI": "Niedersachsen", "NW": "Nordrhein-Westfalen", "RP": "Rheinland-Pfalz",
    "SL": "Saarland", "SN": "Sachsen", "ST": "Sachsen-Anhalt", "SH": "Schleswig-Holstein",
    "TH": "Thüringen",
}

AT_STATES = {
    "1": "Burgenland", "2": "Kärnten", "3": "Niederösterreich", "4": "Oberösterreich",
    "5": "Salzburg", "6": "Steiermark", "7": "Tirol", "8": "Vorarlberg", "9": "Wien",
}


def build_de(path: Path) -> dict:
    areas = {}
    for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
        props = feature["properties"]
        areas[str(props["WARNCELLID"])] = {
            "name": props["NAME"],
            "region": DE_STATES[props["BL"]],
            "polygons": _all_rings(feature["geometry"], 0.003, 3),
        }
    return {"areas": dict(sorted(areas.items()))}


# Zlúčenia obcí po roku 2021 (Statistik Austria, gemliste_knz.csv): nový kód -> staré kódy
AT_MERGES = {
    "70370": ("Matrei am Brenner", ("70327", "70330", "70341")),  # 2022: + Mühlbachl, Pfons
    "62280": ("Fürstenfeld", ("62267", "62252")),  # 2025: + Söchau
}


def build_at(gemeinden: Path, bezirke: Path, wien: Path) -> dict:
    districts = {
        # „Graz(Stadt)“ -> „Graz (Stadt)“
        str(f["properties"]["iso"]): re.sub(r"(?<=\S)\(", " (", f["properties"]["name"])
        for f in json.loads(bezirke.read_text(encoding="utf-8"))["features"]
    }
    features = [
        f for f in json.loads(gemeinden.read_text(encoding="utf-8"))["features"]
        if str(f["properties"]["iso"]) != "90001"  # Viedeň po okresoch zvlášť
    ] + [
        f for f in json.loads(wien.read_text(encoding="utf-8"))["features"]
        if str(f["properties"]["iso"]).startswith("9")
    ]
    areas = {}
    for feature in features:
        code, name = str(feature["properties"]["iso"]), feature["properties"]["name"]
        state = AT_STATES[code[0]]
        if code[0] == "9":
            name = name.replace("Wien ", "Wien-", 1)
            region = state
        else:
            region = f"Bezirk {districts[code[:3]]}, {state}"
        areas[code] = {
            "name": name,
            "region": region,
            "polygons": _all_rings(feature["geometry"], 0.002, 4),
        }
    for code, (name, old_codes) in AT_MERGES.items():
        old = [areas.pop(c) for c in old_codes]
        areas[code] = {
            "name": name,
            "region": old[0]["region"],
            "polygons": [ring for area in old for ring in area["polygons"]],
        }
    # staré kódy ostanú platné pre už nastavené lokality
    aliases = {old: code for code, (_name, olds) in AT_MERGES.items() for old in olds}
    return {"areas": dict(sorted(areas.items())), "aliases": dict(sorted(aliases.items()))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sk", type=Path)
    ap.add_argument("--cz-svg", type=Path)
    ap.add_argument("--cz-names", type=Path)
    ap.add_argument("--pl-powiaty", type=Path)
    ap.add_argument("--pl-wojewodztwa", type=Path)
    ap.add_argument("--de", type=Path)
    ap.add_argument("--at-gemeinden", type=Path)
    ap.add_argument("--at-bezirke", type=Path)
    ap.add_argument("--at-wien", type=Path)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    builds = []
    if args.sk:
        builds.append(("sk", build_sk(args.sk)))
    if args.cz_svg and args.cz_names:
        builds.append(("cz", build_cz(args.cz_svg, args.cz_names)))
    if args.pl_powiaty and args.pl_wojewodztwa:
        builds.append(("pl", build_pl(args.pl_powiaty, args.pl_wojewodztwa)))
    if args.de:
        builds.append(("de", build_de(args.de)))
    if args.at_gemeinden and args.at_bezirke and args.at_wien:
        builds.append(("at", build_at(args.at_gemeinden, args.at_bezirke, args.at_wien)))
    if not builds:
        ap.error("zadaj aspoň jednu krajinu")
    for country, data in builds:
        target = OUT / f"{country}.json"
        target.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
        print(f"{target}: {len(data['areas'])} území, {target.stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
