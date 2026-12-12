<p align="center"><img src="custom_components/weather_warnings/brand/logo@2x.png" alt="Weather Warnings" width="380"></p>

**English** | [Slovensky](docs/README.sk.md)

# Weather Warnings for Home Assistant

This integration brings **official severe weather warnings from national meteorological services** into Home Assistant for a specific area (district, ORP …). It creates sensors and a calendar showing what is in effect **right now**, what is **coming next**, and which warnings are issued for **today, tomorrow and the day after**.

The goal is to cover as many European countries as possible. Currently supported:

| Country | Source | Areas | Data format |
|---|---|---|---|
| 🇸🇰 Slovakia | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 districts (okresy) | HTML warnings page |
| 🇨🇿 Czechia | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (municipalities with extended powers) | CAP 1.2 (standard) |

## Installation

**HACS:** HACS → Integrations → ⋮ → *Custom repositories* → `https://github.com/stanogustafik/WeatherWarnings-HA-custom-integration`, category *Integration* → install → restart Home Assistant.

**Manual:** copy the `custom_components/weather_warnings` folder to `config/custom_components/` and restart Home Assistant.

## Adding a location

**Settings → Devices & services → Add integration → “Weather Warnings”**, then choose how the location is determined:

| Method | What it does |
|---|---|
| **Home location** | The area is taken from the home location set in Home Assistant. |
| **Place on the map** | Move the pin; the district / ORP is detected automatically. |
| **Country and district from a list** | Pick a country, then a district / ORP. |
| **Person or device** | Follows a `person.*` or `device_tracker.*` (e.g. a phone with the Companion app). When it moves, warnings switch to the new area, even across countries. Outside supported countries the warnings are *unavailable* and the District sensor shows “Outside supported area”. |

You can add as many locations as you like (e.g. two districts) via **Weather Warnings → Add service**. Each location is a separate device with its own entities. Source data is downloaded once per country and shared by all locations.

## Options

In the location options (**Weather Warnings → ⚙️**) you can set:

* **Warning language**: *Same as Home Assistant* (default), Slovak, Czech or English. This applies to phenomenon names, the text in sensor states and the calendar. Entity names follow the Home Assistant language.
  * SHMÚ publishes the full warning text in Slovak only; ČHMÚ publishes Czech and English (Czech is used for Slovak). Phenomenon names are translated by the integration.
* **Update interval**: 15 minutes by default.
* **Download full warning text**.

## Entities (per location)

| Entity | State | Attributes |
|---|---|---|
| **Active now** | e.g. `Snowfall (2), Wind in the mountains (1)` or `None` | `phenomena`, `warnings` |
| **Warnings today / tomorrow / day after tomorrow** | all warnings of the day with times, e.g. `Snowfall (2) all day, Wind in the mountains (1) from 13:00` | `date`, `level`, `color`, `phenomena`, `warnings` |
| **Next warning** | a warning that has not started yet, e.g. `Wind in the mountains (1) – today 13:00` | `phenomenon`, `level`, `start`, `end`, `description` … |
| **Warnings** (calendar) | every warning as an event with start, end, text and instructions | – |
| Current warning level | 0–3, highest level of warnings in effect | `color`, `phenomena`, `warnings` |
| Warning level today / tomorrow / day after tomorrow | 0–3 | `date`, `color`, `phenomena`, `warnings` |
| District | name of the district / ORP | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Warning active / today / tomorrow (binary) | Yes / No | `level`, `phenomena` |
| *Diagnostic:* Active warnings, All warnings, Source last update | | |

Levels: **0** no warning, **1** yellow, **2** orange, **3** red (the same for all countries).

Each item of the `warnings` attribute:

```yaml
phenomenon: Snowfall            # phenomenon name in the warning language
phenomenon_id: snezenie         # stable, language-independent key
level: 2
start: "2026-12-11T06:00:00+01:00"
end: "2026-12-14T06:00:00+01:00"   # null = until further notice
value_label: Sneh                  # if provided by the source
value: 50 - 60 cm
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
  * for ČHMÚ the international **CAP** standard is used, which practically never changes,
  * an [automatic check](.github/workflows/live-check.yml) runs on GitHub every day against the live data of all sources, so the maintainer gets an e-mail about a format change before users notice,
  * if a format does change, the entities of the affected country become *unavailable* (never wrong) and Home Assistant shows a **Repairs** issue explaining why.

## Adding another country

1. `custom_components/weather_warnings/providers/<service>.py`: a `Provider` subclass returning warnings for all areas of the country (`ProviderData`) and listing the languages the source publishes (`languages`).
2. `custom_components/weather_warnings/data/<country>.json`: areas with names and boundaries (WGS84), see `scripts/build_geodata.py`.
3. An entry in `providers/__init__.py`, the country name in translations (`selector.country`) and phenomenon names in `phenomena.py`.
4. Tests with saved data in `tests/fixtures/` and a check in `scripts/live_check.py`.

If the service publishes CAP (most European services do, because of MeteoAlarm), the ČHMÚ parser can be reused.

## Logo

The icon and logo ship inside the integration in [`custom_components/weather_warnings/brand/`](custom_components/weather_warnings/brand). Home Assistant 2026.3 and newer show them automatically; older versions show a grey placeholder. SVG sources are in [`brand/`](brand).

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
