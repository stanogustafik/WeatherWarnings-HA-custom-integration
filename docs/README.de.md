<p align="center">
  <img src="../custom_components/zapny_weather_warnings/brand/icon.png" width="128" alt="Zapny">
</p>

<h1 align="center">Zapny Weather Warnings</h1>

<p align="center"><a href="../README.md">English</a> · <a href="README.sk.md">Slovensky</a> · <a href="README.cs.md">Česky</a> · <a href="README.pl.md">Polski</a> · <b>Deutsch</b> · <a href="https://zapny.eu">zapny.eu</a></p>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Marketplace-Custom-orange.svg" alt="Marketplace: custom repository"></a>
  <img src="https://img.shields.io/github/v/release/zapny-ha/zapny-weather-warnings" alt="Release">
</p>

Diese Integration bringt **amtliche Unwetterwarnungen nationaler Wetterdienste** für ein bestimmtes Gebiet (Kreis, Gemeinde, Bezirk …) in Home Assistant. Sie erstellt Sensoren und einen Kalender, die zeigen, was **gerade gilt**, was **als Nächstes kommt** und welche Warnungen für **heute, morgen und übermorgen** ausgegeben sind – einschließlich des vollständigen Warntexts.

Teil der [Zapny](https://zapny.eu)-Familie: kleine, zuverlässige Erweiterungen für Home Assistant. Die passende Dashboard-Karte ist die [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card).

> [!NOTE]
> Die Integration gibt weiter, was die Wetterdienste veröffentlichen. Sie ersetzt nicht deren amtliche Warnungen, und eine Quelle kann verspätet oder nicht erreichbar sein.

Ziel ist es, möglichst viele europäische Länder abzudecken. Derzeit unterstützt:

| Land | Quelle | Gebiete | Datenformat |
|---|---|---|---|
| 🇸🇰 Slowakei | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 Bezirke (okresy) | HTML-Warnseite |
| 🇨🇿 Tschechien | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (Gemeinden mit erweitertem Wirkungsbereich) | CAP 1.2 (Standard) |
| 🇵🇱 Polen | [IMGW-PIB](https://meteo.imgw.pl/) | 380 Kreise (powiaty) | öffentliche JSON-API |
| 🇩🇪 Deutschland | [DWD](https://www.dwd.de/DE/wetter/warnungen_gemeinden/warnWetter_node.html) | 402 Warngebiete (Kreise, zusammengefasste Kreis- und Stadtgebiete, Küstenteile) | JSON der DWD-Warnkarte |
| 🇦🇹 Österreich | [GeoSphere Austria](https://warnungen.zamg.at/) | 2114 Gemeinden (Wien nach Bezirken) | öffentliche JSON-API |
| 🇭🇷 Kroatien | [DHMZ](https://meteo.hr/naslovnica-upozorenja.php?tab=upozorenja) | 21 Gespanschaften (županije, inkl. Stadt Zagreb) | CAP 1.2 über [MeteoAlarm](https://meteoalarm.org/) |
| 🇸🇮 Slowenien | [ARSO](https://meteo.arso.gov.si/met/sl/warning/) | 5 Warnregionen + Flusseinzugsgebiete und Meer (nach Standort) | CAP 1.2 über MeteoAlarm |
| 🇺🇦 Ukraine | [UHMC](https://www.meteo.gov.ua/) | 27 Oblaste (inkl. Stadt Kyjiw, Krim und Sewastopol) | CAP 1.2 über MeteoAlarm |
| 🇭🇺 Ungarn | [HungaroMet](https://www.met.hu/idojaras/veszelyjelzes/) | 175 Bezirke (járások, Budapest als ein Gebiet); 4-Tage-Vorhersage nach Komitaten | offene Daten XML ([odp.met.hu](https://odp.met.hu/)) |

## Installation

**Marketplace:** **Einstellungen → Marketplace** öffnen, **Über Link hinzufügen** wählen und `https://github.com/zapny-ha/zapny-weather-warnings` eingeben. Installieren und Home Assistant neu starten. In Home Assistant 2026.10 oder älter denselben Link in HACS unter **Benutzerdefinierte Repositories** hinzufügen, Typ **Integration**.

**Manuell:** den Ordner `custom_components/zapny_weather_warnings` nach `config/custom_components/` kopieren und Home Assistant neu starten.

**Karte:** Die [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card) zeigt einen Ort auf einer Karte (genauso über den Marketplace installieren).

## Umstieg von Weather Warnings 0.9 oder älter

Version 0.10 benennt die Integration in `zapny_weather_warnings` um. Home Assistant behandelt sie als neue Integration, bestehende Orte werden daher nicht übernommen:

1. Im Marketplace aktualisieren und Home Assistant neu starten.
2. Orte unter **Zapny Weather Warnings** neu hinzufügen. Die neuen Entitäten haben neue IDs; Automationen und Dashboards anpassen (die Karte braucht Version 0.8 oder neuer und `type: custom:zapny-weather-warnings-card`).
3. Die alten Einträge **Weather Warnings** löschen und, falls noch vorhanden, den Ordner `config/custom_components/weather_warnings`, dann erneut neu starten.

## Ort hinzufügen

**Einstellungen → Geräte & Dienste → Integration hinzufügen → „Zapny Weather Warnings“**, dann wählen, wie der Ort bestimmt wird:

| Methode | Was sie tut |
|---|---|
| **Zuhause** | Das Gebiet ergibt sich aus dem in Home Assistant eingestellten Standort des Zuhauses. |
| **Ort auf der Karte** | Markierung verschieben; Kreis / Gemeinde wird automatisch erkannt. |
| **Land und Gebiet aus einer Liste** | Land wählen, dann Kreis / Gemeinde / Bezirk. |
| **Person oder Gerät** | Folgt einer `person.*`- oder `device_tracker.*`-Entität (z. B. einem Handy mit der Companion-App). Bewegt sie sich, wechseln die Warnungen in das neue Gebiet, auch über Landesgrenzen. Außerhalb unterstützter Länder sind die Warnungen *nicht verfügbar* und der Sensor „Gebiet“ zeigt „Außerhalb des unterstützten Gebiets“. |

Es lassen sich beliebig viele Orte hinzufügen (z. B. zwei Kreise) über **Zapny Weather Warnings → Dienst hinzufügen**. Jeder Ort ist ein eigenes Gerät mit eigenen Entitäten. Die Quelldaten werden pro Land nur einmal heruntergeladen und von allen Orten gemeinsam genutzt.

## Optionen

In den Optionen des Orts (**Zapny Weather Warnings → ⚙️**) lässt sich einstellen:

* **Sprache der Warnungen**: *Wie Home Assistant* (Standard), Slowakisch, Tschechisch, Polnisch, Deutsch, Kroatisch, Slowenisch, Ukrainisch, Ungarisch oder Englisch. Betrifft die Namen der Ereignisse, Texte in Sensorzuständen und den Kalender. Entitätsnamen folgen der Sprache von Home Assistant.
  * Der vollständige Warntext stammt von der Quelle: SHMÚ veröffentlicht ihn nur auf Slowakisch, ČHMÚ auf Tschechisch und Englisch, IMGW nur auf Polnisch, DWD nur auf Deutsch, GeoSphere auf Deutsch und Englisch, DHMZ, ARSO und UHMC in ihrer Sprache und auf Englisch (für andere Sprachen wird Englisch verwendet), HungaroMet auf Ungarisch und Englisch (für andere Sprachen wird Englisch verwendet). Die Namen der Ereignisse übersetzt die Integration selbst.
* **Aktualisierungsintervall**: standardmäßig 15 Minuten.
* **Vollständigen Warntext herunterladen** (SHMÚ, GeoSphere).
* **Warntexte mit KI übersetzen** (standardmäßig aus; nicht für HungaroMet, dessen Bedingungen nur unveränderte Warnungen erlauben): Veröffentlicht die Quelle den vollständigen Text nicht in der Sprache der Warnungen, übersetzt die Integration Beschreibung, Handlungsempfehlungen und Wertbezeichnung mit der in Home Assistant eingerichteten KI ([KI-Aufgabe](https://www.home-assistant.io/integrations/ai_task/), Home Assistant 2025.8 oder neuer – OpenAI, Anthropic, Google, lokales Ollama …). Beispiel: Deutsch als Warnsprache für eine polnische Stadt liefert den IMGW-Text auf Deutsch.
  * **KI-Aufgaben-Entität**: welche KI verwendet wird; leer = Standard aus *Einstellungen → KI-Aufgabe*.
  * Jeder Text wird nur einmal übersetzt und gespeichert – an einem normalen Tag genügen wenige Anfragen. Bis die Übersetzung fertig ist (meist wenige Sekunden), wird das Original angezeigt.
  * Übersetzter Text endet mit *(Maschinelle Übersetzung, Original: Polnisch)*; die Originaltexte bleiben im Attribut `original` der Warnung. Verbindlich ist der Wortlaut der amtlichen Warnung im Original.
  * Karten und Automationen brauchen keine Änderung – die Übersetzung steht in den üblichen Feldern `description` und `instruction`.

## Entitäten (pro Ort)

| Entität | Zustand | Attribute |
|---|---|---|
| **Aktuell gültig** | z. B. `Windböen (1), Leichter Schneefall (1)` oder `Keine` | `phenomena`, `warnings` |
| **Warnungen heute / morgen / übermorgen** | alle Warnungen des Tages mit Zeiten, z. B. `Sturmböen (2) ganztägig, Frost (1) ab 18:00` | `date`, `level`, `color`, `phenomena`, `warnings` |
| **Nächste Warnung** | eine Warnung, die noch nicht begonnen hat, z. B. `Frost (1) – heute 18:00` | `phenomenon`, `level`, `start`, `end`, `description` … |
| **Lagebeschreibung** | aktuelle und kommende Warnungen, z. B. `Sturmböen (2), Frost (1)` | `text` – vollständiger Text aller Warnungen (Markdown), `warnings` |
| **Warnungen** (Kalender) | jede Warnung als Termin mit Beginn, Ende, Text und Handlungsempfehlungen | – |
| Aktuelle Warnstufe | 0–4, höchste Stufe der gültigen Warnungen | `color`, `phenomena`, `warnings` |
| Warnstufe heute / morgen / übermorgen | 0–4 | `date`, `color`, `phenomena`, `warnings` |
| Gebiet | Name des Kreises / der Gemeinde | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Warnung aktiv / heute / morgen (binär) | Ja / Nein | `level`, `phenomena` |
| *Diagnose:* Aktive Warnungen, Alle Warnungen, Letzte Aktualisierung der Quelle | | |

Stufen: **0** keine Warnung, **1** gelb, **2** orange, **3** rot, **4** violett (für alle Länder gleich).

| DWD-Warnstufe | Stufe in der Integration |
|---|---|
| Vorabinformation | wird nicht angezeigt |
| Wetterwarnung (gelb) | 1 |
| Warnung vor markantem Wetter (orange) | 2 |
| Unwetterwarnung (rot) | 3 |
| Warnung vor extremem Unwetter (violett) | 4 |
| Hitze: starke / extreme Wärmebelastung | 2 / 3 |

Stufe 4 verwendet derzeit nur Deutschland – das Warnsystem des DWD hat vier Stufen, die übrigen Dienste drei.

Jeder Eintrag des Attributs `warnings`:

```yaml
phenomenon: Sturmböen           # Name des Ereignisses in der Sprache der Warnungen
phenomenon_id: wind             # stabiler, sprachunabhängiger Schlüssel
level: 2
start: "2026-12-13T08:00:00+00:00"
end: "2026-12-13T18:00:00+00:00"   # null = bis auf Weiteres
value_label: Höhe                  # falls von der Quelle angegeben
value: "> 800 m"
description: "Es treten oberhalb 800 m Sturmböen mit Geschwindigkeiten um 75 km/h auf …"
instruction: "Hinweis auf: Herabstürzende Gegenstände …"   # falls von der Quelle angegeben
```

Die Zustände wechseln genau dann, wenn eine Warnung beginnt oder endet; sie warten nicht auf den nächsten Download.

## Beispiele

Übersichtskarte:

```yaml
type: entities
title: Warnungen – Zuhause
entities:
  - sensor.zuhause_aktuell_gultig
  - sensor.zuhause_nachste_warnung
  - sensor.zuhause_warnungen_heute
  - sensor.zuhause_warnungen_morgen
```

Vollständiger Warntext:

```yaml
type: markdown
title: Wetterwarnungen – Zuhause
content: "{{ state_attr('sensor.zuhause_lagebeschreibung', 'text') }}"
```

Benachrichtigung, sobald eine Warnung beginnt (über den Kalender):

```yaml
automation:
  - alias: "Benachrichtigung bei Wetterwarnung"
    triggers:
      - trigger: calendar
        event: start
        entity_id: calendar.zuhause_warnungen
    actions:
      - action: notify.mobile_app_handy
        data:
          title: "⚠️ {{ trigger.calendar_event.summary }}"
          message: "{{ trigger.calendar_event.description }}"
```

Entitäts-IDs hängen vom Namen des Orts und der Sprache von Home Assistant ab.

## Zuverlässigkeit

* Warnungen **ändern sich täglich, und das ist in Ordnung**: Die Integration liest immer, was die Quelle gerade veröffentlicht (alle 15 Minuten).
* Sie kann nur ausfallen, wenn **eine Quelle ihr Datenformat ändert**. Deshalb:
  * werden, wo vorhanden, standardisierte oder offizielle maschinenlesbare Formate verwendet (CAP bei ČHMÚ und MeteoAlarm, öffentliche APIs bei IMGW und GeoSphere, das JSON der DWD-Warnkarte),
  * läuft auf GitHub täglich eine [automatische Prüfung](../.github/workflows/live-check.yml) gegen die Live-Daten aller Quellen, sodass der Maintainer eine Formatänderung per E-Mail erfährt, bevor Nutzer sie bemerken,
  * werden bei einer Formatänderung die Entitäten des betroffenen Landes *nicht verfügbar* (nie falsch), und Home Assistant zeigt unter **Reparaturen** den Grund an.
* In Slowenien haben Hochwasserwarnungen (Flusseinzugsgebiete) und Warnungen für das Meer keine Region; sie gelten dort, wo der beobachtete Ort liegt (bei einem Gebiet aus der Liste ein Punkt darin).
* In Ungarn werden Warnungen für die nächsten 3 Stunden für Bezirke ausgegeben und gelten, bis HungaroMet sie aufhebt; die 4-Tage-Vorhersage wird für Komitate ausgegeben und gilt für alle ihre Bezirke (Budapest nach dem Komitat Pest). Die Nutzungsbedingungen von HungaroMet erlauben es, seine Warnungen nur unverändert anzuzeigen; sie werden daher nie übersetzt: Ereignisnamen und Texte bleiben Ungarisch oder Englisch.
* Gebietsgrenzen sind vereinfacht (Genauigkeit einige hundert Meter; kroatische Gespanschaften, ukrainische Oblaste und ungarische Bezirke gröber, etwa 1–3 km). Direkt an einer Grenze kann das Nachbargebiet gewählt werden; überlappen sich Gebiete zweier Länder, gewinnt das, in dem der Punkt tiefer liegt.
* DWD: Seen und Meeresgebiete (Bodensee, Nord- und Ostsee) werden nicht unterstützt; Küstenorte erhalten die Warnungen ihres Kreises bzw. Küstenteils.

## Weiteres Land hinzufügen

1. `custom_components/zapny_weather_warnings/providers/<dienst>.py`: eine Unterklasse von `Provider`, die Warnungen für alle Gebiete des Landes liefert (`ProviderData`) und die Sprachen der Quelle angibt (`languages`).
2. `custom_components/zapny_weather_warnings/data/<land>.json`: Gebiete mit Namen und Grenzen (WGS84), siehe `scripts/build_geodata.py`.
3. Ein Eintrag in `providers/__init__.py`, der Landesname in den Übersetzungen (`selector.country`) und die Ereignisnamen in `phenomena.py`.
4. Tests mit gespeicherten Daten in `tests/fixtures/` und eine Prüfung in `scripts/live_check.py`.

Veröffentlicht der Dienst seine Warnungen bei MeteoAlarm, lässt sich `providers/meteoalarm.py` wiederverwenden: eine Unterklasse braucht nur den Feed-Namen und die Zuordnung der Warngebiete zu den Gebietscodes.

## Logo

Symbol und Logo werden mit der Integration in [`custom_components/zapny_weather_warnings/brand/`](../custom_components/zapny_weather_warnings/brand) ausgeliefert. Home Assistant 2026.3 und neuer zeigt sie automatisch an; ältere Versionen zeigen einen grauen Platzhalter. SVG-Quellen liegen in [`brand/`](../brand).

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
python scripts/live_check.py     # Prüfung gegen Live-Daten
```

## Datenquellen

* © Slovenský hydrometeorologický ústav (SHMÚ): Warnungen und Bezirksgrenzen
* © Český hydrometeorologický ústav (ČHMÚ): Warnungen (CAP) und ORP-Karte
* ORP-Verzeichnis (CISORP): Český statistický úřad
* © Instytut Meteorologii i Gospodarki Wodnej – PIB (IMGW-PIB): Warnungen
* Kreisgrenzen Polens: Geoportal (GUGiK), über [waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy](https://github.com/waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy) (gemeinfrei)
* © Deutscher Wetterdienst (DWD): Warnungen und Grenzen der Warngebiete (GeoBasis-DE / BKG)
* © GeoSphere Austria: Warnungen
* Gemeindegrenzen Österreichs: Statistik Austria (CC BY 4.0), vereinfacht von Flooh Perlot, [ginseng666/GeoJSON-TopoJSON-Austria](https://github.com/ginseng666/GeoJSON-TopoJSON-Austria) (CC BY 4.0)
* Warnungen für Kroatien, Slowenien und die Ukraine: © DHMZ, © ARSO, © UHMC, über [MeteoAlarm](https://feeds.meteoalarm.org/) (EUMETNET, CC BY 4.0)
* Grenzen der kroatischen Gespanschaften und ukrainischen Oblaste: [Natural Earth](https://www.naturalearthdata.com/) (gemeinfrei); Warnregionen Sloweniens: ARSO über MeteoAlarm
* Database: Meteorological Database, HungaroMet Nonprofit Zrt.: Warnungen ([odp.met.hu](https://odp.met.hu/)) und die Bezirkskarte der Warnseite, georeferenziert anhand der Komitatsgrenzen aus Natural Earth

## Unterstützung

- Fehler und Ideen: [Issues](https://github.com/zapny-ha/zapny-weather-warnings/issues)
- Bitte Home-Assistant-Version, Version der Integration und ein Log angeben (Einstellungen → System → Protokolle).
- Dokumentation und Neuigkeiten: [zapny.eu](https://zapny.eu)

---
<sub>Zapny is an independent project and is not affiliated with Home Assistant or Nabu Casa. / Zapny je nezávislý projekt, nie je spojený s Home Assistant ani Nabu Casa.</sub>
