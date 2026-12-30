<p align="center">
  <img src="../custom_components/zapny_weather_warnings/brand/icon.png" width="128" alt="Zapny">
</p>

<h1 align="center">Zapny Weather Warnings</h1>

<p align="center"><a href="../README.md">English</a> · <b>Slovensky</b> · <a href="README.cs.md">Česky</a> · <a href="README.pl.md">Polski</a> · <a href="README.de.md">Deutsch</a> · <a href="https://zapny.eu">zapny.eu</a></p>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Marketplace-Custom-orange.svg" alt="Marketplace: custom repository"></a>
  <img src="https://img.shields.io/github/v/release/zapny-ha/zapny-weather-warnings" alt="Release">
</p>

Integrácia preberá **oficiálne výstrahy národných meteorologických služieb** pre konkrétne územie (okres, ORP, powiat …) a vytvára z nich senzory a kalendár: čo platí **práve teraz**, čo príde ako **najbližšie** a aké výstrahy sú vydané na **dnes, zajtra a pozajtra** – aj s celým textom výstrahy.

Súčasť rodiny [Zapny](https://zapny.eu): malé, spoľahlivé doplnky pre Home Assistant. Ku integrácii patrí karta [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card).

> [!NOTE]
> Integrácia preberá to, čo zverejňujú meteorologické služby. Nenahrádza ich oficiálne výstrahy a zdroj môže meškať alebo byť nedostupný.

Cieľom je postupne pokryť čo najviac európskych krajín. Zatiaľ podporované:

| Krajina | Zdroj | Územie | Formát dát |
|---|---|---|---|
| 🇸🇰 Slovensko | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 okresov | HTML stránka výstrah |
| 🇨🇿 Česko | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (obcí s rozšírenou pôsobnosťou) | CAP 1.2 (štandard) |
| 🇵🇱 Poľsko | [IMGW-PIB](https://meteo.imgw.pl/) | 380 okresov (powiatov) | verejné JSON API |
| 🇩🇪 Nemecko | [DWD](https://www.dwd.de/DE/wetter/warnungen_gemeinden/warnWetter_node.html) | 402 výstražných oblastí (Kreise, spojené Kreis + mesto, pobrežné časti) | JSON výstražnej mapy DWD |
| 🇦🇹 Rakúsko | [GeoSphere Austria](https://warnungen.zamg.at/) | 2114 obcí (Gemeinden, Viedeň po okresoch) | verejné JSON API |
| 🇭🇷 Chorvátsko | [DHMZ](https://meteo.hr/naslovnica-upozorenja.php?tab=upozorenja) | 21 žúp (županije, vrátane mesta Záhreb) | CAP 1.2 cez [MeteoAlarm](https://meteoalarm.org/) |
| 🇸🇮 Slovinsko | [ARSO](https://meteo.arso.gov.si/met/sl/warning/) | 5 výstražných regiónov + povodia riek a more (podľa polohy) | CAP 1.2 cez MeteoAlarm |
| 🇺🇦 Ukrajina | [UHMC](https://www.meteo.gov.ua/) | 27 oblastí (vrátane mesta Kyjev, Krymu a Sevastopoľa) | CAP 1.2 cez MeteoAlarm |
| 🇭🇺 Maďarsko | [HungaroMet](https://www.met.hu/idojaras/veszelyjelzes/) | 175 okresov (járások, Budapešť ako jedno územie); výhľad na 4 dni po župách | otvorené dáta XML ([odp.met.hu](https://odp.met.hu/)) |

## Inštalácia

**Marketplace:** Otvor **Nastavenia → Marketplace**, vyber **Pridať z odkazu** a vlož `https://github.com/zapny-ha/zapny-weather-warnings`. Nainštaluj ju a reštartuj Home Assistant. V Home Assistante 2026.10 a staršom pridaj ten istý odkaz v HACS cez **Vlastné repozitáre**, typ **Integration**.

**Ručne:** priečinok `custom_components/zapny_weather_warnings` skopíruj do `config/custom_components/` a reštartuj HA.

**Karta:** [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card) ukáže jednu lokalitu na jednej karte (nainštaluj ju z Marketplace rovnako).

## Prechod z Weather Warnings 0.9 a starších

Verzia 0.10 premenúva integráciu na `zapny_weather_warnings`. Home Assistant ju berie ako novú integráciu, preto sa existujúce lokality neprenesú:

1. Aktualizuj v Marketplace a reštartuj Home Assistant.
2. Lokality pridaj znova v **Zapny Weather Warnings**. Nové entity majú nové ID; uprav automatizácie a dashboardy (karta potrebuje verziu 0.8 alebo novšiu a `type: custom:zapny-weather-warnings-card`).
3. Odstráň staré záznamy **Weather Warnings** a ak ešte existuje, aj priečinok `config/custom_components/weather_warnings`, potom znova reštartuj.

## Pridanie sledovanej lokality

**Nastavenia → Zariadenia a služby → Pridať integráciu → „Zapny Weather Warnings“** a vyber, ako určiť lokalitu:

| Spôsob | Čo robí |
|---|---|
| **Poloha domova** | Územie sa určí z polohy domova v nastaveniach HA. |
| **Miesto na mape** | Posunieš špendlík, okres / ORP / powiat sa určí automaticky. |
| **Krajina a územie zo zoznamu** | Výber krajiny a potom okresu / ORP / powiatu. |
| **Poloha osoby alebo zariadenia** | Sleduje `person.*` alebo `device_tracker.*` (napr. telefón s aplikáciou HA). Keď sa presunie, výstrahy sa prepnú na nové územie – aj medzi krajinami. Mimo podporovaných krajín sú výstrahy *nedostupné* a senzor Územie ukáže „Mimo podporovaného územia“. |

Lokalít môžeš pridať ľubovoľne veľa (napr. dva okresy) – ďalšiu pridáš cez **Zapny Weather Warnings → Pridať službu**. Každá lokalita je samostatné zariadenie s vlastnými entitami. Dáta jedného zdroja sa sťahujú raz pre všetky lokality v danej krajine.

## Možnosti

V možnostiach lokality (**Zapny Weather Warnings → ⚙️**) sa dá nastaviť:

* **Jazyk výstrah** – *Podľa Home Assistantu* (predvolené), slovenčina, čeština, poľština, nemčina, chorvátčina, slovinčina, ukrajinčina, maďarčina alebo angličtina. Týka sa názvov javov, textov v stavoch senzorov a kalendára. Názvy samotných entít sa riadia jazykom Home Assistantu.
  * Plný text výstrahy pochádza zo zdroja: SHMÚ ho publikuje len po slovensky, ČHMÚ po česky a anglicky (pre slovenčinu sa použije čeština), IMGW len po poľsky, DWD len po nemecky, GeoSphere po nemecky a anglicky (pre iné jazyky než nemčinu sa použije angličtina), DHMZ, ARSO a UHMC vo svojom jazyku a po anglicky (pre ostatné jazyky sa použije angličtina), HungaroMet po maďarsky a po anglicky (pre ostatné jazyky sa použije angličtina). Názvy javov integrácia prekladá sama.
* **Interval aktualizácie** – predvolene 15 min.
* **Sťahovať plný text výstrahy** (SHMÚ, GeoSphere).
* **Prekladať texty výstrah pomocou AI** (predvolene vypnuté; nie pre HungaroMet, ktorého podmienky dovoľujú len nezmenené výstrahy): ak zdroj nepublikuje plný text v jazyku výstrah, integrácia preloží popis, odporúčania a názov hodnoty pomocou AI, ktorú máte nastavenú v Home Assistante ([AI úloha](https://www.home-assistant.io/integrations/ai_task/), Home Assistant 2025.8 alebo novší – OpenAI, Anthropic, Google, lokálna Ollama …). Príklad: slovenčina ako jazyk výstrah pre české mesto dá text ČHMÚ po slovensky.
  * **Entita AI úlohy**: ktorú AI použiť; prázdne = predvolená z *Nastavenia → AI úloha*.
  * Každý text sa preloží iba raz a uloží sa, takže za bežný deň stačí pár požiadaviek. Kým preklad nie je hotový (zvyčajne pár sekúnd), zobrazí sa originál.
  * Preložený text končí poznámkou *(Strojový preklad, originál: čeština)*; pôvodné texty ostanú v atribúte výstrahy `original`. Záväzné je znenie úradnej výstrahy v origináli.
  * Karty ani automatizácie netreba meniť – preklad je v bežných poliach `description` a `instruction`.

## Entity (pre každú lokalitu)

| Entita | Stav | Atribúty |
|---|---|---|
| **Platí teraz** | napr. `Sneženie (2), Vietor na horách (1)` alebo `Žiadne` | `phenomena`, `warnings` |
| **Výstrahy dnes / zajtra / pozajtra** | všetky výstrahy dňa aj s časom, napr. `Sneženie (2) celý deň, Vietor na horách (1) od 13:00` | `date`, `level`, `color`, `phenomena`, `warnings` |
| **Najbližšia výstraha** | výstraha, ktorá ešte nezačala, napr. `Vietor na horách (1) – dnes 13:00` | `phenomenon`, `level`, `start`, `end`, `description` … |
| **Popis situácie** | platné a nadchádzajúce výstrahy, napr. `Sneženie (2), Vietor na horách (1)` | `text` – celý text všetkých výstrah (Markdown), `warnings` |
| **Výstrahy** (kalendár) | každá výstraha je udalosť od–do s textom a odporúčaniami | – |
| Aktuálny stupeň výstrahy | 0–4, najvyšší stupeň práve platných výstrah | `color`, `phenomena`, `warnings` |
| Stupeň výstrahy dnes / zajtra / pozajtra | 0–4 | `date`, `color`, `phenomena`, `warnings` |
| Územie | názov okresu / ORP / powiatu | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Výstraha platí / dnes / zajtra (binárne) | Áno / Nie | `level`, `phenomena` |
| *Diagnostika:* Počet platných výstrah, Všetky výstrahy, Aktualizácia zdroja | | |

Stupne: **0** bez výstrahy, **1** žltá, **2** oranžová, **3** červená, **4** fialová (rovnako pre všetky krajiny).

4. stupeň (extrémne nebezpečné počasie, na mape DWD fialový) zatiaľ používa len Nemecko – jeho výstražný systém má štyri stupne, ostatné služby tri. Horúčava DWD: silná tepelná záťaž = 2, extrémna = 3. Predbežné informácie DWD (Vorabinformation) sa nezobrazujú.

Každá položka v atribúte `warnings`:

```yaml
phenomenon: Sneženie            # názov javu v jazyku výstrah
phenomenon_id: snezenie         # stabilný kľúč javu (nezávislý od jazyka)
level: 2
start: "2026-12-11T06:00:00+01:00"
end: "2026-12-14T06:00:00+01:00"   # null = do odvolania
value_label: Sneh                  # ak zdroj uvádza
value: 50 - 60 cm
probability: 80                    # % – ak zdroj uvádza (IMGW)
description: "V okrese Banská Bystrica sa MIESTAMI … očakáva výskyt silného sneženia …"
instruction: "Jezdit a chodit velmi opatrně …"   # ak zdroj uvádza (ČHMÚ)
```

Stav sa prepne presne v čase začiatku a konca výstrahy, nečaká na ďalšie stiahnutie dát.

## Príklady

Karta s prehľadom:

```yaml
type: entities
title: Výstrahy – Domov
entities:
  - sensor.domov_plati_teraz
  - sensor.domov_najblizsia_vystraha
  - sensor.domov_vystrahy_dnes
  - sensor.domov_vystrahy_zajtra
```

Celý text výstrah – ako detail okresu na webe zdroja:

```yaml
type: markdown
title: Výstrahy – Domov
content: "{{ state_attr('sensor.domov_popis_situacie', 'text') }}"
```

Notifikácia pri začiatku každej výstrahy (cez kalendár):

```yaml
automation:
  - alias: "Výstraha – notifikácia"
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

ID entít závisia od názvu lokality a jazyka Home Assistantu.

## Spoľahlivosť

* Výstrahy sa **každý deň menia – to je v poriadku**, integrácia vždy číta to, čo zdroj práve zverejňuje (každých 15 min).
* Problém nastane len vtedy, keď **zdroj zmení formát** svojich dát. Preto:
  * všade, kde existuje, sa používa štandardný alebo oficiálny strojový formát (CAP pri ČHMÚ a MeteoAlarme, verejné API pri IMGW a GeoSphere, JSON výstražnej mapy DWD),
  * každý deň beží na GitHube [automatická kontrola](../.github/workflows/live-check.yml) proti živým dátam všetkých zdrojov – pri zmene formátu príde správcovi e-mail ešte skôr, než si to všimnú používatelia,
  * ak by sa formát zmenil, entity dotknutej krajiny budú *nedostupné* (nie nesprávne) a v HA sa zobrazí **oprava (Repairs)** s vysvetlením.
* V Slovinsku nemajú povodňové výstrahy (povodia riek) a výstrahy pre more región; platia tam, kde leží sledované miesto (pri území zo zoznamu bod vnútri neho).
* V Maďarsku sa výstrahy na najbližšie 3 hodiny vydávajú pre okresy a platia, kým ich HungaroMet neodvolá; výhľad na 4 dni sa vydáva pre župy a platí pre všetky ich okresy (Budapešť podľa župy Pest). Podmienky HungaroMetu dovoľujú zobrazovať jeho výstrahy len bez zmeny, preto sa nikdy neprekladajú: názvy javov aj texty ostávajú po maďarsky alebo po anglicky.
* Hranice území sú zjednodušené (presnosť na stovky metrov; chorvátske župy, ukrajinské oblasti a maďarské okresy sú hrubšie, asi 1–3 km). Tesne pri hranici sa môže vybrať susedné územie; ak sa územia dvoch krajín prekrývajú, vyhrá to, v ktorom bod leží hlbšie.

## Pridanie ďalšej krajiny

1. `custom_components/zapny_weather_warnings/providers/<služba>.py` – trieda odvodená od `Provider`, ktorá vráti výstrahy pre všetky územia krajiny (`ProviderData`) a uvedie jazyky, v ktorých zdroj publikuje (`languages`).
2. `custom_components/zapny_weather_warnings/data/<krajina>.json` – územia s názvami a hranicami (WGS84), viď `scripts/build_geodata.py`.
3. Záznam v `providers/__init__.py`, názov krajiny v prekladoch (`selector.country`) a preklady javov v `phenomena.py`.
4. Testy s uloženými dátami v `tests/fixtures/` a kontrola v `scripts/live_check.py`.

Ak služba publikuje výstrahy na MeteoAlarme, dá sa použiť `providers/meteoalarm.py`: podtrieda potrebuje len názov kanála a priradenie výstražných území ku kódom území.

## Logo

Ikona a logo sú priamo v integrácii v priečinku [`custom_components/zapny_weather_warnings/brand/`](../custom_components/zapny_weather_warnings/brand). Home Assistant 2026.3 a novší ich zobrazí sám, staršie verzie ukážu namiesto ikony sivý štvorec. Zdrojové SVG súbory sú v priečinku [`brand/`](../brand).

## Vývoj

```bash
pip install -r requirements_test.txt
pytest
python scripts/live_check.py     # kontrola proti živým dátam
```

## Zdroje dát

* © Slovenský hydrometeorologický ústav (SHMÚ) – výstrahy a hranice okresov
* © Český hydrometeorologický ústav (ČHMÚ) – výstrahy (CAP) a mapa ORP
* Číselník ORP (kód CISORP) – Český statistický úřad
* © Instytut Meteorologii i Gospodarki Wodnej – PIB (IMGW-PIB) – výstrahy
* Hranice poľských okresov: Geoportal (GUGiK), cez [waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy](https://github.com/waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy) (public domain)
* © Deutscher Wetterdienst (DWD) – výstrahy a hranice výstražných oblastí (GeoBasis-DE / BKG)
* © GeoSphere Austria – výstrahy
* Hranice rakúskych obcí: Statistik Austria (CC BY 4.0), zjednodušené Flooh Perlot, [ginseng666/GeoJSON-TopoJSON-Austria](https://github.com/ginseng666/GeoJSON-TopoJSON-Austria) (CC BY 4.0)
* Výstrahy pre Chorvátsko, Slovinsko a Ukrajinu: © DHMZ, © ARSO, © UHMC, cez [MeteoAlarm](https://feeds.meteoalarm.org/) (EUMETNET, CC BY 4.0)
* Hranice chorvátskych žúp a ukrajinských oblastí: [Natural Earth](https://www.naturalearthdata.com/) (public domain); výstražné regióny Slovinska: ARSO cez MeteoAlarm
* Database: Meteorological Database, HungaroMet Nonprofit Zrt. – výstrahy ([odp.met.hu](https://odp.met.hu/)) a mapa okresov zo stránky výstrah, prepočítaná na súradnice podľa hraníc žúp z Natural Earth

## Podpora

- Chyby a nápady: [Issues](https://github.com/zapny-ha/zapny-weather-warnings/issues)
- Pri hlásení uveď verziu Home Assistantu, verziu integrácie a log (Nastavenia → Systém → Záznamy).
- Dokumentácia a novinky: [zapny.eu](https://zapny.eu)

## Licencia

Kód je pod [licenciou MIT](../LICENSE). Výstrahy a mapové dáta v `custom_components/zapny_weather_warnings/data` majú podmienky svojich zdrojov, uvedených vyššie.

---
<sub>Zapny is an independent project and is not affiliated with Home Assistant or Nabu Casa. / Zapny je nezávislý projekt, nie je spojený s Home Assistant ani Nabu Casa.</sub>
