<p align="center">
  <img src="../custom_components/zapny_weather_warnings/brand/icon.png" width="128" alt="Zapny">
</p>

<h1 align="center">Zapny Weather Warnings</h1>

<p align="center"><a href="../README.md">English</a> · <a href="README.sk.md">Slovensky</a> · <b>Česky</b> · <a href="README.pl.md">Polski</a> · <a href="README.de.md">Deutsch</a> · <a href="https://zapny.eu">zapny.eu</a></p>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Marketplace-Custom-orange.svg" alt="Marketplace: custom repository"></a>
  <img src="https://img.shields.io/github/v/release/zapny-ha/zapny-weather-warnings" alt="Release">
</p>

Integrace přebírá **oficiální výstrahy národních meteorologických služeb** pro konkrétní území (okres, ORP, powiat …) a vytváří z nich senzory a kalendář: co platí **právě teď**, co přijde jako **nejbližší** a jaké výstrahy jsou vydány na **dnes, zítra a pozítří** – včetně celého textu výstrahy.

Součást rodiny [Zapny](https://zapny.eu): malé, spolehlivé doplňky pro Home Assistant. K integraci patří karta [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card).

> [!NOTE]
> Integrace přebírá to, co zveřejňují meteorologické služby. Nenahrazuje jejich oficiální výstrahy a zdroj může mít zpoždění nebo být nedostupný.

Cílem je postupně pokrýt co nejvíce evropských zemí. Zatím podporované:

| Země | Zdroj | Území | Formát dat |
|---|---|---|---|
| 🇸🇰 Slovensko | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 okresů | HTML stránka výstrah |
| 🇨🇿 Česko | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (obcí s rozšířenou působností) | CAP 1.2 (standard) |
| 🇵🇱 Polsko | [IMGW-PIB](https://meteo.imgw.pl/) | 380 okresů (powiatů) | veřejné JSON API |
| 🇩🇪 Německo | [DWD](https://www.dwd.de/DE/wetter/warnungen_gemeinden/warnWetter_node.html) | 402 výstražných oblastí (Kreise, spojené Kreis + město, pobřežní části) | JSON výstražné mapy DWD |
| 🇦🇹 Rakousko | [GeoSphere Austria](https://warnungen.zamg.at/) | 2114 obcí (Gemeinden, Vídeň po okresech) | veřejné JSON API |
| 🇭🇷 Chorvatsko | [DHMZ](https://meteo.hr/naslovnica-upozorenja.php?tab=upozorenja) | 21 žup (županije, včetně města Záhřeb) | CAP 1.2 přes [MeteoAlarm](https://meteoalarm.org/) |
| 🇸🇮 Slovinsko | [ARSO](https://meteo.arso.gov.si/met/sl/warning/) | 5 výstražných regionů + povodí řek a moře (podle polohy) | CAP 1.2 přes MeteoAlarm |
| 🇺🇦 Ukrajina | [UHMC](https://www.meteo.gov.ua/) | 27 oblastí (včetně města Kyjev, Krymu a Sevastopolu) | CAP 1.2 přes MeteoAlarm |
| 🇭🇺 Maďarsko | [HungaroMet](https://www.met.hu/idojaras/veszelyjelzes/) | 175 okresů (járások, Budapešť jako jedno území); výhled na 4 dny po župách | otevřená data XML ([odp.met.hu](https://odp.met.hu/)) |

## Instalace

**Marketplace:** Otevřete **Nastavení → Marketplace**, zvolte **Přidat z odkazu** a vložte `https://github.com/zapny-ha/zapny-weather-warnings`. Nainstalujte ji a restartujte Home Assistant. V Home Assistantu 2026.10 a starším přidejte stejný odkaz v HACS přes **Custom repositories**, typ **Integration**.

**Ručně:** složku `custom_components/zapny_weather_warnings` zkopírujte do `config/custom_components/` a restartujte HA.

**Karta:** [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card) ukáže jednu lokalitu na jedné kartě (nainstalujte ji z Marketplace stejně).

## Přechod z Weather Warnings 0.9 a starších

Verze 0.10 přejmenovává integraci na `zapny_weather_warnings`. Home Assistant ji bere jako novou integraci, proto se stávající lokality nepřenesou:

1. Aktualizujte v Marketplace a restartujte Home Assistant.
2. Lokality přidejte znovu v **Zapny Weather Warnings**. Nové entity mají nová ID; upravte automatizace a dashboardy (karta potřebuje verzi 0.8 nebo novější a `type: custom:zapny-weather-warnings-card`).
3. Odstraňte staré záznamy **Weather Warnings** a pokud ještě existuje, i složku `config/custom_components/weather_warnings`, pak znovu restartujte.

## Přidání sledované lokality

**Nastavení → Zařízení a služby → Přidat integraci → „Zapny Weather Warnings“** a vyberte, jak určit lokalitu:

| Způsob | Co dělá |
|---|---|
| **Poloha domova** | Území se určí z polohy domova v nastavení HA. |
| **Místo na mapě** | Posunete špendlík, okres / ORP / powiat se určí automaticky. |
| **Země a území ze seznamu** | Výběr země a poté okresu / ORP / powiatu. |
| **Poloha osoby nebo zařízení** | Sleduje `person.*` nebo `device_tracker.*` (např. telefon s aplikací HA). Když se přesune, výstrahy se přepnou na nové území – i mezi zeměmi. Mimo podporované země jsou výstrahy *nedostupné* a senzor Území ukáže „Mimo podporované území“. |

Lokalit můžete přidat libovolně mnoho (např. dva okresy) – další přidáte přes **Zapny Weather Warnings → Přidat službu**. Každá lokalita je samostatné zařízení s vlastními entitami. Data jednoho zdroje se stahují jednou pro všechny lokality v dané zemi.

## Možnosti

V možnostech lokality (**Zapny Weather Warnings → ⚙️**) lze nastavit:

* **Jazyk výstrah** – *Podle Home Assistantu* (výchozí), slovenština, čeština, polština, němčina, chorvatština, slovinština, ukrajinština, maďarština nebo angličtina. Týká se názvů jevů, textů ve stavech senzorů a kalendáře. Názvy samotných entit se řídí jazykem Home Assistantu.
  * Plný text výstrahy pochází ze zdroje: SHMÚ jej publikuje jen slovensky, ČHMÚ česky a anglicky, IMGW jen polsky, DWD jen německy, GeoSphere německy a anglicky (pro jiné jazyky než němčinu se použije angličtina), DHMZ, ARSO a UHMC ve svém jazyce a anglicky (pro ostatní jazyky se použije angličtina), HungaroMet maďarsky a anglicky (pro ostatní jazyky se použije angličtina). Názvy jevů integrace překládá sama.
* **Interval aktualizace** – výchozí 15 min.
* **Stahovat plný text výstrahy** (SHMÚ, GeoSphere).
* **Překládat texty výstrah pomocí AI** (ve výchozím stavu vypnuto; ne pro HungaroMet, jehož podmínky dovolují jen nezměněné výstrahy): pokud zdroj nepublikuje plný text v jazyce výstrah, integrace přeloží popis, doporučení a název hodnoty pomocí AI nastavené v Home Assistantu ([AI úloha](https://www.home-assistant.io/integrations/ai_task/), Home Assistant 2025.8 nebo novější – OpenAI, Anthropic, Google, lokální Ollama …). Příklad: čeština jako jazyk výstrah pro slovenské město dá text SHMÚ česky.
  * **Entita AI úlohy**: kterou AI použít; prázdné = výchozí z *Nastavení → AI úloha*.
  * Každý text se přeloží jen jednou a uloží se, takže za běžný den stačí pár požadavků. Než je překlad hotový (obvykle pár sekund), zobrazí se originál.
  * Přeložený text končí poznámkou *(Strojový překlad, originál: slovenština)*; původní texty zůstanou v atributu výstrahy `original`. Závazné je znění úřední výstrahy v originále.
  * Karty ani automatizace není třeba měnit – překlad je v běžných polích `description` a `instruction`.

## Entity (pro každou lokalitu)

| Entita | Stav | Atributy |
|---|---|---|
| **Platí nyní** | např. `Sněžení (2), Vítr na horách (1)` nebo `Žádné` | `phenomena`, `warnings` |
| **Výstrahy dnes / zítra / pozítří** | všechny výstrahy dne i s časem, např. `Sněžení (2) celý den, Vítr na horách (1) od 13:00` | `date`, `level`, `color`, `phenomena`, `warnings` |
| **Nejbližší výstraha** | výstraha, která ještě nezačala, např. `Vítr na horách (1) – dnes 13:00` | `phenomenon`, `level`, `start`, `end`, `description` … |
| **Popis situace** | platné a nadcházející výstrahy, např. `Sněžení (2), Vítr na horách (1)` | `text` – celý text všech výstrah (Markdown), `warnings` |
| **Výstrahy** (kalendář) | každá výstraha je událost od–do s textem a doporučeními | – |
| Aktuální stupeň výstrahy | 0–4, nejvyšší stupeň právě platných výstrah | `color`, `phenomena`, `warnings` |
| Stupeň výstrahy dnes / zítra / pozítří | 0–4 | `date`, `color`, `phenomena`, `warnings` |
| Území | název okresu / ORP / powiatu | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Výstraha platí / dnes / zítra (binární) | Ano / Ne | `level`, `phenomena` |
| *Diagnostika:* Počet platných výstrah, Všechny výstrahy, Aktualizace zdroje | | |

Stupně: **0** bez výstrahy, **1** žlutá, **2** oranžová, **3** červená, **4** fialová (stejně pro všechny země).

4. stupeň (extrémně nebezpečné počasí, na mapě DWD fialový) zatím používá jen Německo – jeho výstražný systém má čtyři stupně, ostatní služby tři. Vedro DWD: silná tepelná zátěž = 2, extrémní = 3. Předběžné informace DWD (Vorabinformation) se nezobrazují.

Každá položka v atributu `warnings`:

```yaml
phenomenon: Rizikové sněhové jevy   # název jevu v jazyce výstrah
phenomenon_id: snow-ice             # stabilní klíč jevu (nezávislý na jazyce)
level: 1
start: "2026-12-11T18:00:00+01:00"
end: "2026-12-14T00:00:00+01:00"    # null = do odvolání
probability: 80                      # % – pokud zdroj uvádí (IMGW)
description: "Sněžení s tvorbou sněhové pokrývky …"
instruction: "Jezdit a chodit velmi opatrně …"   # pokud zdroj uvádí (ČHMÚ)
```

Stav se přepne přesně v čase začátku a konce výstrahy, nečeká na další stažení dat.

## Příklady

Karta s přehledem:

```yaml
type: entities
title: Výstrahy – Domov
entities:
  - sensor.domov_plati_nyni
  - sensor.domov_nejblizsi_vystraha
  - sensor.domov_vystrahy_dnes
  - sensor.domov_vystrahy_zitra
```

Celý text výstrah – jako detail území na webu zdroje:

```yaml
type: markdown
title: Výstrahy – Domov
content: "{{ state_attr('sensor.domov_popis_situace', 'text') }}"
```

Notifikace při začátku každé výstrahy (přes kalendář):

```yaml
automation:
  - alias: "Výstraha – notifikace"
    triggers:
      - trigger: calendar
        event: start
        entity_id: calendar.domov_vystrahy
    actions:
      - action: notify.mobile_app_telefon
        data:
          title: "⚠️ {{ trigger.calendar_event.summary }}"
          message: "{{ trigger.calendar_event.description }}"
```

ID entit závisí na názvu lokality a jazyce Home Assistantu.

## Spolehlivost

* Výstrahy se **každý den mění – to je v pořádku**, integrace vždy čte to, co zdroj právě zveřejňuje (každých 15 min).
* Problém nastane jen tehdy, když **zdroj změní formát** svých dat. Proto:
  * všude, kde existuje, se používá standardní nebo oficiální strojový formát (CAP u ČHMÚ a MeteoAlarmu, veřejné API u IMGW a GeoSphere, JSON výstražné mapy DWD),
  * každý den běží na GitHubu [automatická kontrola](../.github/workflows/live-check.yml) proti živým datům všech zdrojů – při změně formátu přijde správci e-mail dříve, než si toho všimnou uživatelé,
  * pokud by se formát změnil, entity dotčené země budou *nedostupné* (ne chybné) a v HA se zobrazí **oprava (Repairs)** s vysvětlením.
* Ve Slovinsku nemají povodňové výstrahy (povodí řek) a výstrahy pro moře region; platí tam, kde leží sledované místo (u území ze seznamu bod uvnitř něj).
* V Maďarsku se výstrahy na nejbližší 3 hodiny vydávají pro okresy a platí, dokud je HungaroMet neodvolá; výhled na 4 dny se vydává pro župy a platí pro všechny jejich okresy (Budapešť podle župy Pest). Podmínky HungaroMetu dovolují zobrazovat jeho výstrahy jen beze změny, proto se nikdy nepřekládají: názvy jevů i texty zůstávají maďarsky nebo anglicky.
* Hranice území jsou zjednodušené (přesnost na stovky metrů; chorvatské župy, ukrajinské oblasti a maďarské okresy jsou hrubší, asi 1–3 km). Těsně u hranice se může vybrat sousední území; pokud se území dvou zemí překrývají, vyhraje to, ve kterém bod leží hlouběji.

## Přidání další země

1. `custom_components/zapny_weather_warnings/providers/<služba>.py` – třída odvozená od `Provider`, která vrátí výstrahy pro všechna území země (`ProviderData`) a uvede jazyky, ve kterých zdroj publikuje (`languages`).
2. `custom_components/zapny_weather_warnings/data/<země>.json` – území s názvy a hranicemi (WGS84), viz `scripts/build_geodata.py`.
3. Záznam v `providers/__init__.py`, název země v překladech (`selector.country`) a překlady jevů v `phenomena.py`.
4. Testy s uloženými daty v `tests/fixtures/` a kontrola v `scripts/live_check.py`.

Pokud služba publikuje výstrahy na MeteoAlarmu, lze použít `providers/meteoalarm.py`: podtřída potřebuje jen název kanálu a přiřazení výstražných území ke kódům území.

## Logo

Ikona a logo jsou přímo v integraci ve složce [`custom_components/zapny_weather_warnings/brand/`](../custom_components/zapny_weather_warnings/brand). Home Assistant 2026.3 a novější je zobrazí sám, starší verze ukážou místo ikony šedý čtverec. Zdrojové SVG soubory jsou ve složce [`brand/`](../brand).

## Vývoj

```bash
pip install -r requirements_test.txt
pytest
python scripts/live_check.py     # kontrola proti živým datům
```

## Zdroje dat

* © Slovenský hydrometeorologický ústav (SHMÚ) – výstrahy a hranice okresů
* © Český hydrometeorologický ústav (ČHMÚ) – výstrahy (CAP) a mapa ORP
* Číselník ORP (kód CISORP) – Český statistický úřad
* © Instytut Meteorologii i Gospodarki Wodnej – PIB (IMGW-PIB) – výstrahy
* Hranice polských okresů: Geoportal (GUGiK), přes [waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy](https://github.com/waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy) (public domain)
* © Deutscher Wetterdienst (DWD) – výstrahy a hranice výstražných oblastí (GeoBasis-DE / BKG)
* © GeoSphere Austria – výstrahy
* Hranice rakouských obcí: Statistik Austria (CC BY 4.0), zjednodušené Flooh Perlot, [ginseng666/GeoJSON-TopoJSON-Austria](https://github.com/ginseng666/GeoJSON-TopoJSON-Austria) (CC BY 4.0)
* Výstrahy pro Chorvatsko, Slovinsko a Ukrajinu: © DHMZ, © ARSO, © UHMC, přes [MeteoAlarm](https://feeds.meteoalarm.org/) (EUMETNET, CC BY 4.0)
* Hranice chorvatských žup a ukrajinských oblastí: [Natural Earth](https://www.naturalearthdata.com/) (public domain); výstražné regiony Slovinska: ARSO přes MeteoAlarm
* Database: Meteorological Database, HungaroMet Nonprofit Zrt. – výstrahy ([odp.met.hu](https://odp.met.hu/)) a mapa okresů ze stránky výstrah, přepočítaná na souřadnice podle hranic žup z Natural Earth

## Podpora

- Chyby a nápady: [Issues](https://github.com/zapny-ha/zapny-weather-warnings/issues)
- Při hlášení uveďte verzi Home Assistantu, verzi integrace a log (Nastavení → Systém → Protokoly).
- Dokumentace a novinky: [zapny.eu](https://zapny.eu)

---
<sub>Zapny is an independent project and is not affiliated with Home Assistant or Nabu Casa. / Zapny je nezávislý projekt, nie je spojený s Home Assistant ani Nabu Casa.</sub>
