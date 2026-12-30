<p align="center">
  <img src="custom_components/zapny_weather_warnings/brand/icon.png" width="128" alt="Zapny">
</p>

<h1 align="center">Zapny Weather Warnings</h1>

<p align="center"><b>English</b> · <a href="docs/README.sk.md">Slovensky</a> · <a href="docs/README.cs.md">Česky</a> · <a href="docs/README.pl.md">Polski</a> · <a href="docs/README.de.md">Deutsch</a> · <a href="https://zapny.eu">zapny.eu</a></p>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Marketplace-Custom-orange.svg" alt="Marketplace: custom repository"></a>
  <img src="https://img.shields.io/github/v/release/zapny-ha/zapny-weather-warnings" alt="Release">
</p>

This integration brings **official severe weather warnings from national meteorological services** into Home Assistant for a specific area (district, ORP, county …). It creates sensors and a calendar showing what is in effect **right now**, what is **coming next**, and which warnings are issued for **today, tomorrow and the day after**, including the full warning text.

Part of the [Zapny](https://zapny.eu) family: small, dependable add-ons for Home Assistant. The matching dashboard card is [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card).

> [!NOTE]
> The integration passes on what the meteorological services publish. It does not replace their official warnings, and a source can be late or unavailable.

The goal is to cover as many European countries as possible. Currently supported:

| Country | Source | Areas | Data format |
|---|---|---|---|
| 🇸🇰 Slovakia | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 districts (okresy) | HTML warnings page |
| 🇨🇿 Czechia | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (municipalities with extended powers) | CAP 1.2 (standard) |
| 🇵🇱 Poland | [IMGW-PIB](https://meteo.imgw.pl/) | 380 counties (powiaty) | public JSON API |
| 🇩🇪 Germany | [DWD](https://www.dwd.de/DE/wetter/warnungen_gemeinden/warnWetter_node.html) | 402 warning areas (Kreise, combined Kreis + city areas, coastal parts) | JSON of the DWD warning map |
| 🇦🇹 Austria | [GeoSphere Austria](https://warnungen.zamg.at/) | 2114 municipalities (Gemeinden, Vienna by district) | public JSON API |
| 🇭🇷 Croatia | [DHMZ](https://meteo.hr/naslovnica-upozorenja.php?tab=upozorenja) | 21 counties (županije, incl. City of Zagreb) | CAP 1.2 via [MeteoAlarm](https://meteoalarm.org/) |
| 🇸🇮 Slovenia | [ARSO](https://meteo.arso.gov.si/met/sl/warning/) | 5 warning regions + river catchments and sea (by location) | CAP 1.2 via MeteoAlarm |
| 🇺🇦 Ukraine | [UHMC](https://www.meteo.gov.ua/) | 27 oblasts (incl. Kyiv city, Crimea and Sevastopol) | CAP 1.2 via MeteoAlarm |
| 🇭🇺 Hungary | [HungaroMet](https://www.met.hu/idojaras/veszelyjelzes/) | 175 districts (járások, Budapest as one area); 4-day outlook by county | open data XML ([odp.met.hu](https://odp.met.hu/)) |

## Installation

**Marketplace:** Go to **Settings → Marketplace**, select **Add from link** and enter `https://github.com/zapny-ha/zapny-weather-warnings`. Install it and restart Home Assistant. On Home Assistant 2026.10 or older, add the same link in HACS under **Custom repositories**, type **Integration**.

**Manual:** copy the `custom_components/zapny_weather_warnings` folder to `config/custom_components/` and restart Home Assistant.

**Card:** [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card) shows one location on one card (install it from the Marketplace the same way).

## Upgrading from Weather Warnings 0.9 or older

Version 0.10 renames the integration to `zapny_weather_warnings`. Home Assistant treats it as a new integration, so existing locations do not move over:

1. Update in the Marketplace and restart Home Assistant.
2. Add your locations again under **Zapny Weather Warnings**. The new entities get new IDs; update automations and dashboards (the card needs version 0.8 or newer and `type: custom:zapny-weather-warnings-card`).
3. Delete the old **Weather Warnings** entries and, if it is still there, the folder `config/custom_components/weather_warnings`, then restart again.

## Adding a location

**Settings → Devices & services → Add integration → “Zapny Weather Warnings”**, then choose how the location is determined:

| Method | What it does |
|---|---|
| **Home location** | The area is taken from the home location set in Home Assistant. |
| **Place on the map** | Move the pin; the district / ORP / county is detected automatically. |
| **Country and area from a list** | Pick a country, then a district / ORP / county. |
| **Person or device** | Follows a `person.*` or `device_tracker.*` (e.g. a phone with the Companion app). When it moves, warnings switch to the new area, even across countries. Outside supported countries the warnings are *unavailable* and the District sensor shows “Outside supported area”. |

You can add as many locations as you like (e.g. two districts) via **Zapny Weather Warnings → Add service**. Each location is a separate device with its own entities. Source data is downloaded once per country and shared by all locations.

## Options

In the location options (**Zapny Weather Warnings → ⚙️**) you can set:

* **Warning language**: *Same as Home Assistant* (default), Slovak, Czech, Polish, German, Croatian, Slovenian, Ukrainian, Hungarian or English. This applies to phenomenon names, the text in sensor states and the calendar. Entity names follow the Home Assistant language.
  * The full warning text comes from the source: SHMÚ publishes it in Slovak only, ČHMÚ in Czech and English (Czech is used for Slovak), IMGW in Polish only, DWD in German only, GeoSphere in German and English (English is used for languages other than German), DHMZ, ARSO and UHMC in their own language and English (English is used for other languages), HungaroMet in Hungarian and English (English is used for other languages). Phenomenon names are translated by the integration.
* **Update interval**: 15 minutes by default.
* **Download full warning text** (SHMÚ, GeoSphere).
* **Translate warning texts with AI** (off by default; not for HungaroMet, whose terms allow only unchanged warnings): when the source does not publish the full text in the warning language, the integration translates the description, the recommendations and the value name with the AI you have set up in Home Assistant ([AI Task](https://www.home-assistant.io/integrations/ai_task/), Home Assistant 2025.8 or newer – OpenAI, Anthropic, Google, a local Ollama …). Example: Slovak as the warning language for a Czech town gives the ČHMÚ text in Slovak.
  * **AI Task entity**: which AI to use; leave empty for the default one from *Settings → AI Task*.
  * Each text is translated only once and stored, so a typical day needs only a few requests. Until the translation is ready (usually a few seconds), the original is shown.
  * Translated text ends with *(Machine translation, original: Czech)*; the original texts stay in the warning attribute `original`. Official warnings are binding in their original wording.
  * Cards and automations need no change – the translation is in the usual `description` and `instruction` fields.

## Entities (per location)

| Entity | State | Attributes |
|---|---|---|
| **Active now** | e.g. `Snowfall (2), Wind in the mountains (1)` or `None` | `phenomena`, `warnings` |
| **Warnings today / tomorrow / day after tomorrow** | all warnings of the day with times, e.g. `Snowfall (2) all day, Wind in the mountains (1) from 13:00` | `date`, `level`, `color`, `phenomena`, `warnings` |
| **Next warning** | a warning that has not started yet, e.g. `Wind in the mountains (1) – today 13:00` | `phenomenon`, `level`, `start`, `end`, `description` … |
| **Situation details** | current and upcoming warnings, e.g. `Snowfall (2), Wind in the mountains (1)` | `text` – full text of all warnings (Markdown), `warnings` |
| **Warnings** (calendar) | every warning as an event with start, end, text and instructions | – |
| Current warning level | 0–4, highest level of warnings in effect | `color`, `phenomena`, `warnings` |
| Warning level today / tomorrow / day after tomorrow | 0–4 | `date`, `color`, `phenomena`, `warnings` |
| District | name of the district / ORP / county | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Warning active / today / tomorrow (binary) | Yes / No | `level`, `phenomena` |
| *Diagnostic:* Active warnings, All warnings, Source last update | | |

Levels: **0** no warning, **1** yellow, **2** orange, **3** red, **4** purple (the same for all countries).

Level 4 (extreme severe weather, violet on the DWD map) is currently used only by Germany, whose warning system has four stages; the other services have three. DWD heat warnings: strong heat stress = 2, extreme heat stress = 3. DWD preliminary information (Vorabinformation) is not shown.

Each item of the `warnings` attribute:

```yaml
phenomenon: Snowfall            # phenomenon name in the warning language
phenomenon_id: snezenie         # stable, language-independent key
level: 2
start: "2026-12-11T06:00:00+01:00"
end: "2026-12-14T06:00:00+01:00"   # null = until further notice
value_label: Sneh                  # if provided by the source
value: 50 - 60 cm
probability: 80                    # % – if provided by the source (IMGW)
description: "V okrese Banská Bystrica sa MIESTAMI … očakáva výskyt silného sneženia …"
instruction: "Drive and walk very carefully …"   # if provided by the source (ČHMÚ)
```

States switch exactly when a warning starts or ends; they do not wait for the next download.

## Examples

Overview card:

```yaml
type: entities
title: Warnings – Home
entities:
  - sensor.home_active_now
  - sensor.home_next_warning
  - sensor.home_warnings_today
  - sensor.home_warnings_tomorrow
```

Full warning text, like the district detail on the source website:

```yaml
type: markdown
title: Weather warnings – Home
content: "{{ state_attr('sensor.home_situation_details', 'text') }}"
```

Notification whenever a warning starts (using the calendar):

```yaml
automation:
  - alias: "Weather warning notification"
    triggers:
      - trigger: calendar
        event: start
        entity_id: calendar.home_warnings
    actions:
      - action: notify.mobile_app_phone
        data:
          title: "⚠️ {{ trigger.calendar_event.summary }}"
          message: "{{ trigger.calendar_event.description }}"
```

Entity IDs depend on the location name and the Home Assistant language.

## Reliability

* Warnings **change every day, and that is fine**: the integration always reads what the source currently publishes (every 15 minutes).
* It can only break if **a source changes its data format**. Therefore:
  * standard or official machine-readable formats are used wherever they exist (CAP for ČHMÚ and MeteoAlarm, public APIs for IMGW and GeoSphere, the JSON of the DWD warning map),
  * an [automatic check](.github/workflows/live-check.yml) runs on GitHub every day against the live data of all sources, so the maintainer gets an e-mail about a format change before users notice,
  * if a format does change, the entities of the affected country become *unavailable* (never wrong) and Home Assistant shows a **Repairs** issue explaining why.
* In Slovenia, flood warnings (river catchments) and sea warnings have no region; they apply where the watched location lies (for an area picked from the list, a point inside it).
* In Hungary, warnings for the next 3 hours are issued for districts and apply until HungaroMet revokes them; the outlook for the next 4 days is issued for counties and applies to all their districts (Budapest follows Pest county). HungaroMet's terms of use allow its warnings to be shown only unchanged, so they are never translated: phenomenon names and texts stay in Hungarian or English.
* Area boundaries are simplified (accuracy of a few hundred metres; Croatian counties, Ukrainian oblasts and Hungarian districts are coarser, about 1–3 km). Right at a border the neighbouring area may be chosen; when areas of two countries overlap, the one the point lies deeper in wins.

## Adding another country

1. `custom_components/zapny_weather_warnings/providers/<service>.py`: a `Provider` subclass returning warnings for all areas of the country (`ProviderData`) and listing the languages the source publishes (`languages`).
2. `custom_components/zapny_weather_warnings/data/<country>.json`: areas with names and boundaries (WGS84), see `scripts/build_geodata.py`.
3. An entry in `providers/__init__.py`, the country name in translations (`selector.country`) and phenomenon names in `phenomena.py`.
4. Tests with saved data in `tests/fixtures/` and a check in `scripts/live_check.py`.

If the service publishes its warnings on MeteoAlarm, `providers/meteoalarm.py` can be reused: a subclass needs only the feed name and a mapping of warning areas to area codes.

## Logo

The icon and logo ship inside the integration in [`custom_components/zapny_weather_warnings/brand/`](custom_components/zapny_weather_warnings/brand). Home Assistant 2026.3 and newer show them automatically; older versions show a grey placeholder. SVG sources are in [`brand/`](brand).

## Development

```bash
pip install -r requirements_test.txt
pytest
python scripts/live_check.py     # check against live data
```

## Data sources

* © Slovak Hydrometeorological Institute (SHMÚ): warnings and district boundaries
* © Czech Hydrometeorological Institute (ČHMÚ): warnings (CAP) and ORP map
* ORP code list (CISORP): Czech Statistical Office
* © Institute of Meteorology and Water Management – National Research Institute (IMGW-PIB): warnings
* © Deutscher Wetterdienst (DWD): warnings and warning area boundaries (GeoBasis-DE / BKG)
* © GeoSphere Austria: warnings
* Municipality boundaries of Austria: Statistik Austria (CC BY 4.0), simplified by Flooh Perlot, [ginseng666/GeoJSON-TopoJSON-Austria](https://github.com/ginseng666/GeoJSON-TopoJSON-Austria) (CC BY 4.0)
* County boundaries of Poland: Geoportal (GUGiK), via [waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy](https://github.com/waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy) (public domain)
* Warnings for Croatia, Slovenia and Ukraine: © DHMZ, © ARSO, © UHMC, via [MeteoAlarm](https://feeds.meteoalarm.org/) (EUMETNET, CC BY 4.0)
* County boundaries of Croatia and oblast boundaries of Ukraine: [Natural Earth](https://www.naturalearthdata.com/) (public domain); warning regions of Slovenia: ARSO via MeteoAlarm
* Database: Meteorological Database, HungaroMet Nonprofit Zrt.: warnings ([odp.met.hu](https://odp.met.hu/)) and the district map of the warnings page, georeferenced to county boundaries from Natural Earth

## Support

- Bugs and ideas: [Issues](https://github.com/zapny-ha/zapny-weather-warnings/issues)
- Please include your Home Assistant version, the integration version and a log (Settings → System → Logs).
- Docs and news: [zapny.eu](https://zapny.eu)

## License

The code is under the [MIT license](LICENSE). The warnings and the map data in `custom_components/zapny_weather_warnings/data` keep the terms of their sources, listed under [Data sources](#data-sources).

---
<sub>Zapny is an independent project and is not affiliated with Home Assistant or Nabu Casa. / Zapny je nezávislý projekt, nie je spojený s Home Assistant ani Nabu Casa.</sub>
