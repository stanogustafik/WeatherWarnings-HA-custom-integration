<p align="center"><img src="custom_components/weather_warnings/brand/logo@2x.png" alt="Weather Warnings" width="380"></p>

# Weather Warnings – výstrahy pred počasím pre Home Assistant

Integrácia preberá **oficiálne výstrahy národných meteorologických služieb** pre konkrétne územie (okres, ORP …) a vytvára z nich senzory: čo platí **práve teraz** aj predpoveď výstrah na **dnes, zajtra a pozajtra**.

Cieľom je postupne pokryť čo najviac európskych krajín. Zatiaľ podporované:

| Krajina | Zdroj | Územie | Formát dát |
|---|---|---|---|
| 🇸🇰 Slovensko | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 okresov | HTML stránka výstrah |
| 🇨🇿 Česko | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (obcí s rozšírenou pôsobnosťou) | CAP 1.2 (štandard) |

## Inštalácia

**HACS:** HACS → Integrácie → ⋮ → *Custom repositories* → `https://github.com/stanogustafik/WeatherWarnings-HA-custom-integration`, kategória *Integration* → nainštalovať → reštartovať HA.

**Ručne:** priečinok `custom_components/weather_warnings` skopíruj do `config/custom_components/` a reštartuj HA.

## Pridanie sledovanej lokality

**Nastavenia → Zariadenia a služby → Pridať integráciu → „Weather Warnings“** a vyber, ako určiť lokalitu:

| Spôsob | Čo robí |
|---|---|
| **Poloha domova** | Územie sa určí z polohy domova v nastaveniach HA. |
| **Miesto na mape** | Posunieš špendlík, okres/ORP sa určí automaticky. |
| **Krajina a okres zo zoznamu** | Klasický výber: krajina → okres / ORP. |
| **Poloha osoby alebo zariadenia** | Sleduje `person.*` alebo `device_tracker.*` (napr. telefón s aplikáciou HA). Keď sa presunie, výstrahy sa prepnú na nové územie – aj medzi krajinami. Mimo podporovaných krajín sú výstrahy *nedostupné* a senzor Územie ukáže „Mimo podporovaného územia“. |

Lokalít môžeš pridať ľubovoľne veľa – každá je samostatné zariadenie s vlastnými entitami. Dáta jedného zdroja sa sťahujú raz pre všetky lokality v danej krajine.

V možnostiach integrácie sa dá nastaviť interval aktualizácie (predvolene 15 min) a či sa má sťahovať plný text výstrahy.

## Entity (pre každú lokalitu)

| Entita | Stav | Atribúty |
|---|---|---|
| Územie | názov okresu / ORP | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Aktuálny stupeň výstrahy | 0–3, najvyšší stupeň práve platných výstrah | `color`, `phenomena`, `warnings` |
| Stupeň výstrahy dnes / zajtra / pozajtra | 0–3 | `date`, `color`, `phenomena`, `warnings` |
| Počet platných výstrah | počet | `phenomena`, `warnings` |
| Platné javy | napr. `Sneženie (2), Vietor na horách (1)` alebo `Žiadne` | – |
| Všetky výstrahy | počet platných a budúcich výstrah | `warnings` |
| Aktualizácia zdroja | čas vydania výstrah | – |
| Výstraha platí / dnes / zajtra (binárne) | Áno / Nie | `level`, `phenomena` |

Stupne: **0** bez výstrahy, **1** žltá, **2** oranžová, **3** červená (rovnako pre všetky krajiny).

Každá položka v atribúte `warnings`:

```yaml
phenomenon: Sneženie            # názov javu podľa zdroja
phenomenon_id: snezenie         # stabilný kľúč javu
level: 2
start: "2026-12-11T06:00:00+01:00"
end: "2026-12-14T06:00:00+01:00"   # null = do odvolania
value_label: Sneh                  # ak zdroj uvádza
value: 50 - 60 cm
description: "V okrese Banská Bystrica sa MIESTAMI … očakáva výskyt silného sneženia …"
instruction: "Jezdit a chodit velmi opatrně …"   # ak zdroj uvádza (ČHMÚ)
```

Stav „práve platí“ sa prepne presne v čase začiatku a konca výstrahy, nečaká na ďalšie stiahnutie dát.

## Príklad automatizácie

```yaml
automation:
  - alias: "Výstraha – notifikácia"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.domov_aktualny_stupen_vystrahy
        above: 0
    actions:
      - action: notify.mobile_app_telefon
        data:
          title: "⚠️ {{ state_attr('sensor.domov_uzemie', 'source') }}: {{ states('sensor.domov_uzemie') }}"
          message: >
            {% for w in state_attr(trigger.entity_id, 'warnings') %}
            {{ w.phenomenon }} ({{ w.level }}) do {{ as_timestamp(w.end) | timestamp_custom('%d.%m. %H:%M') }}
            {% endfor %}
```

## Spoľahlivosť

* Výstrahy sa **každý deň menia – to je v poriadku**, integrácia vždy číta to, čo zdroj práve zverejňuje (každých 15 min).
* Problém nastane len vtedy, keď **zdroj zmení formát** svojich dát. Preto:
  * pre ČHMÚ sa používa medzinárodný štandard **CAP**, ktorý sa prakticky nemení,
  * každý deň beží na GitHube [automatická kontrola](.github/workflows/live-check.yml) proti živým dátam všetkých zdrojov – pri zmene formátu príde správcovi e-mail ešte skôr, než si to všimnú používatelia,
  * ak by sa formát zmenil, entity dotknutej krajiny budú *nedostupné* (nie nesprávne) a v HA sa zobrazí **oprava (Repairs)** s vysvetlením.

## Pridanie ďalšej krajiny

1. `custom_components/weather_warnings/providers/<služba>.py` – trieda odvodená od `Provider`, ktorá vráti výstrahy pre všetky územia krajiny (`ProviderData`).
2. `custom_components/weather_warnings/data/<krajina>.json` – územia s názvami a hranicami (WGS84), viď `scripts/build_geodata.py`.
3. Záznam v `providers/__init__.py` a názov krajiny v prekladoch (`selector.country`).
4. Testy s uloženými dátami v `tests/fixtures/` a kontrola v `scripts/live_check.py`.

Ak služba publikuje CAP (väčšina európskych služieb kvôli MeteoAlarmu), stačí upraviť parser ČHMÚ.

## Logo

Ikona a logo sú priamo v integrácii v priečinku [`custom_components/weather_warnings/brand/`](custom_components/weather_warnings/brand). Home Assistant 2026.3 a novší ich zobrazí sám po inštalácii, staršie verzie ukážu namiesto ikony sivý štvorec. Zdrojové SVG súbory sú v priečinku [`brand/`](brand).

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
