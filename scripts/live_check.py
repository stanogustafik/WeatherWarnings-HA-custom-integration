#!/usr/bin/env python3
"""Denná kontrola, že integrácia stále vie čítať živé dáta všetkých zdrojov.

Spúšťa ju GitHub Actions (.github/workflows/live-check.yml). Ak niektorý zdroj
zmení formát, kontrola zlyhá a GitHub o tom pošle e-mail – skôr, než si to
všimnú používatelia.

Nevyžaduje Home Assistant, len aiohttp:  python scripts/live_check.py
"""

from __future__ import annotations

import asyncio
import importlib
import json
import sys
import types
from pathlib import Path

import aiohttp

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "zapny_weather_warnings"

# Načítanie zdrojov bez __init__.py integrácie (ten importuje Home Assistant)
pkg = types.ModuleType("ww")
pkg.__path__ = [str(ROOT)]
sys.modules["ww"] = pkg
providers = importlib.import_module("ww.providers")
chmi = importlib.import_module("ww.providers.chmi")
dwd = importlib.import_module("ww.providers.dwd")
geosphere = importlib.import_module("ww.providers.geosphere")
hungaromet = importlib.import_module("ww.providers.hungaromet")
geo = importlib.import_module("ww.geo")
imgw = importlib.import_module("ww.providers.imgw")
meteoalarm = importlib.import_module("ww.providers.meteoalarm")
shmu = importlib.import_module("ww.providers.shmu")
shmu_parser = importlib.import_module("ww.providers.shmu_parser")


def known_codes(country: str) -> set[str]:
    data = json.loads((ROOT / "data" / f"{country}.json").read_text(encoding="utf-8"))
    return set(data["areas"])


async def check_sk(session: aiohttp.ClientSession) -> list[str]:
    problems = []
    provider = shmu.ShmuProvider(session, "sk")
    data = await provider.async_get_data()
    codes = known_codes("sk")
    if unknown := set(data.areas) - codes:
        problems.append(f"SK: neznáme kódy okresov {sorted(unknown)}")
    if data.updated is None:
        problems.append("SK: chýba čas aktualizácie ('Aktualizované:')")
    for code, area in data.areas.items():
        for w in area.warnings:
            if not w.phenomenon or w.level not in (1, 2, 3) or w.start is None or w.end is None:
                problems.append(f"SK {code}: neúplná výstraha {w}")
        if any(area.day_levels.values()) and not area.warnings:
            problems.append(f"SK {code}: stupeň na mape bez zoznamu výstrah")
    # detail okresu (plný text) – overí sa na prvom okrese s výstrahou
    with_warnings = [c for c, a in data.areas.items() if a.warnings]
    if with_warnings:
        code = with_warnings[0]
        text = await provider._get_text(shmu.POPUP_URL.format(code=code))
        detail = shmu_parser.parse_popup(text)
        if not detail or not all(d.description for d in detail):
            problems.append(f"SK {code}: detail výstrahy bez textu")
    print(f"SK: {len(data.areas)} okresov s výstrahou, aktualizované {data.updated}")
    return problems


async def check_cz(session: aiohttp.ClientSession) -> list[str]:
    problems = []
    provider = chmi.ChmiProvider(session, "cs")
    text = await provider._get_text(chmi.CAP_URL)
    data = chmi.parse_cap(text, "cs")
    # CAP obsahuje aj záznamy "Žádná výstraha" pre všetky ORP – kontrola úplnosti
    all_codes = set()
    import xml.etree.ElementTree as ET

    root = ET.fromstring(text)
    for g in root.iter(f"{{{chmi.NS['cap']}}}geocode"):
        if g.findtext(f"{{{chmi.NS['cap']}}}valueName") == "CISORP":
            all_codes.add(g.findtext(f"{{{chmi.NS['cap']}}}value"))
    codes = known_codes("cz")
    if all_codes != codes:
        problems.append(
            f"CZ: kódy ORP v CAP nesedia so zoznamom (navyše {sorted(all_codes - codes)}, "
            f"chýba {sorted(codes - all_codes)})"
        )
    if data.updated is None:
        problems.append("CZ: chýba <sent>")
    print(f"CZ: {len(data.areas)} ORP s výstrahou, odoslané {data.updated}")
    return problems


async def check_pl(session: aiohttp.ClientSession) -> list[str]:
    problems = []
    provider = imgw.ImgwProvider(session, "pl")
    text = await provider._get_text(imgw.API_URL)
    data = imgw.parse_warnings(text)
    items = json.loads(text)
    if not isinstance(items, list):  # {"message": "Brak ostrzeżeń …"} = žiadne výstrahy
        items = []
    codes = known_codes("pl")
    api_codes = {str(c) for item in items for c in item.get("teryt") or []}
    if unknown := api_codes - codes:
        problems.append(f"PL: neznáme kódy TERYT {sorted(unknown)}")
    for item in items:
        if imgw._dt(item.get("obowiazuje_od")) is None:
            problems.append(f"PL: nečitateľný čas {item.get('obowiazuje_od')!r}")
    print(f"PL: {len(items)} výstrah, {len(data.areas)} okresov s výstrahou, publikované {data.updated}")
    return problems


async def check_de(session: aiohttp.ClientSession) -> list[str]:
    problems = []
    provider = dwd.DwdProvider(session, "de")
    text = await provider._get_text(dwd.API_URL)
    data = dwd.parse_warnings(text)
    raw = json.loads(text[text.find("(") + 1 : text.rfind(")")])
    codes = known_codes("de")
    unknown = {
        cell
        for cell in raw["warnings"]
        if not any(code in codes for code in dwd.area_codes(cell))
        and not cell.startswith(("2", "5"))  # jazerá a more – na mape okresov nie sú
    }
    if unknown:
        problems.append(f"DE: neznáme výstražné oblasti {sorted(unknown)}")
    items = [w for ws in raw["warnings"].values() for w in ws]
    if bad := {w["level"] for w in items} - set(dwd._LEVELS) - {1}:
        problems.append(f"DE: neznáme stupne {sorted(bad)}")
    if bad := {w["type"] for w in items} - set(dwd._TYPES):
        problems.append(f"DE: neznáme typy javov {sorted(bad)}")
    print(f"DE: {len(items)} výstrah, {len(raw['warnings'])} oblastí, publikované {data.updated}")
    return problems


async def check_at(session: aiohttp.ClientSession) -> list[str]:
    problems = []
    provider = geosphere.GeoSphereProvider(session, "de")
    text = await provider._get_text(geosphere.STATUS_URL)
    data = geosphere.parse_status(text)
    raw = json.loads(text)["features"]
    codes = known_codes("at")
    if unknown := {str(c) for f in raw for c in f["properties"]["gemeinden"]} - codes:
        problems.append(f"AT: neznáme kódy obcí {sorted(unknown)}")
    if bad := {f["properties"]["wtype"] for f in raw} - set(geosphere._TYPES):
        problems.append(f"AT: neznáme typy javov {sorted(bad)}")
    if data.areas:
        code, area = next(iter(data.areas.items()))
        await provider.async_enrich(code, area)
        if not any(w.description for w in area.warnings):
            problems.append(f"AT: k výstrahe obce {code} sa nenašiel text")
    print(f"AT: {len(raw)} výstrah, {len(data.areas)} obcí s výstrahou")
    return problems


async def _meteoalarm(session: aiohttp.ClientSession, cls, label: str):
    """Stiahne kanál MeteoAlarmu, overí ho parserom a vráti (provider, dáta, výstrahy)."""
    provider = cls(session, cls.languages[0])
    text = await provider._get_text(meteoalarm.API_URL.format(feed=cls.feed))
    data = provider.parse(text)
    alerts = [w["alert"] for w in json.loads(text)["warnings"]]
    problems = []
    if bad := {
        p["value"].split(";")[0].strip()
        for a in alerts
        for i in a["info"]
        for p in i.get("parameter") or []
        if p.get("valueName") == "awareness_type"
    } - set(meteoalarm.AWARENESS_TYPES):
        problems.append(f"{label}: neznáme typy javov {sorted(bad)}")
    print(
        f"{label}: {len(alerts)} záznamov, {len(data.areas)} území s výstrahou, "
        f"{len(data.polygon_warnings)} výstrah podľa polygónu, publikované {data.updated}"
    )
    return provider, alerts, problems


def _areas(alerts: list[dict]):
    for alert in alerts:
        for info in alert["info"]:
            if str(info.get("language", "")).lower().startswith("en"):
                yield from info.get("area") or []


async def check_hr(session: aiohttp.ClientSession) -> list[str]:
    provider, alerts, problems = await _meteoalarm(session, meteoalarm.DhmzProvider, "HR")
    codes = known_codes("hr")
    if unknown := {
        g["value"]
        for area in _areas(alerts)
        for g in area.get("geocode") or []
        if g.get("valueName") == "EMMA_ID" and g["value"].startswith("HR0")
    } - codes:
        problems.append(f"HR: neznáme kódy županijí {sorted(unknown)}")
    return problems


async def check_si(session: aiohttp.ClientSession) -> list[str]:
    provider, alerts, problems = await _meteoalarm(session, meteoalarm.ArsoProvider, "SI")
    names = {str(a.get("areaDesc", "")).strip().lower() for a in _areas(alerts)}
    # „Slovenia / sea“ (more) nemá región – priradí sa podľa polygónu
    regional = {
        n
        for n in names
        if n.startswith(("slovenia /", "slovenija /")) and not n.endswith(("/ sea", "/ morje"))
    }
    if unknown := regional - set(meteoalarm.SI_REGIONS):
        problems.append(f"SI: neznáme regióny {sorted(unknown)}")
    return problems


async def check_ua(session: aiohttp.ClientSession) -> list[str]:
    provider, alerts, problems = await _meteoalarm(session, meteoalarm.UhmcProvider, "UA")
    names = {n for area in _areas(alerts) for n in meteoalarm.ua_names(area)}
    if unknown := {
        n for n in names if n.endswith(("oblast", "city", "crimea")) and n not in meteoalarm.UA_OBLASTS
    }:
        problems.append(f"UA: neznáme oblasti {sorted(unknown)}")
    return problems


async def check_hu(session: aiohttp.ClientSession) -> list[str]:
    problems = []
    codes = known_codes("hu")
    for language in ("hu", "en"):
        provider = hungaromet.HungaroMetProvider(session, language)
        texts = [await provider._fetch_product(p) for p in "abcde"]
        data = provider.parse(texts[0], texts[1:])
        districts = set()
        for text in texts:
            root, events = hungaromet.parse_message(text)
            if bad := set(events.values()) - set(hungaromet.EVENT_IDS):
                problems.append(f"HU: neznáme javy {sorted(bad)}")
            if root.find("msgType").get("code") == "wa":
                districts = {m.get("code") for m in root.iter("msgArea")}
        if districts != codes:
            problems.append(
                f"HU: okresy sa líšia od mapy (navyše {sorted(districts - codes)},"
                f" chýba {sorted(codes - districts)})"
            )
        if language == "hu":
            print(f"HU: {len(data.areas)} okresov s výstrahou, vydané {data.updated}")
    return sorted(set(problems))


async def main() -> int:
    async with aiohttp.ClientSession(trust_env=True) as session:
        problems: list[str] = []
        for check in (check_sk, check_cz, check_pl, check_de, check_at, check_hr, check_si, check_ua, check_hu):
            try:
                problems += await check(session)
            except Exception as err:  # noqa: BLE001 – každá chyba je nález
                problems.append(f"{check.__name__}: {type(err).__name__}: {err}")
    for p in problems:
        print("PROBLÉM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
