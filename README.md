# SHMÚ výstrahy – Home Assistant integrácia

Integrácia pre Home Assistant, ktorá preberá **meteorologické výstrahy pre okresy Slovenska** zo stránky [SHMÚ](https://www.shmu.sk/sk/?page=987) a vytvára z nich senzory.

## Inštalácia

**HACS (vlastný repozitár):** HACS → Integrácie → ⋮ → *Custom repositories* → `https://github.com/stanogustafik/WeatherWarnings-HA-custom-integration`, kategória *Integration* → nainštalovať → reštartovať HA.

**Ručne:** priečinok `custom_components/shmu_vystrahy` skopíruj do `config/custom_components/` a reštartuj HA.

Potom: **Nastavenia → Zariadenia a služby → Pridať integráciu → „SHMÚ výstrahy“** a vyber okres. Pre viac okresov pridaj integráciu viackrát.

V možnostiach integrácie sa dá nastaviť interval aktualizácie (predvolene 15 min) a či sa má sťahovať plný text výstrahy.

## Entity (pre každý okres)

| Entita | Stav | Atribúty |
|---|---|---|
| `sensor.…_current_warning_level` – Aktuálny stupeň výstrahy | 0–3 (najvyšší stupeň práve platných výstrah) | `color`, `level_name`, `phenomena`, `warnings` |
| `sensor.…_warning_level_today` / `_tomorrow` / `_day_after_tomorrow` | 0–3 (stupeň okresu podľa mapy SHMÚ pre daný deň) | `date`, `color`, `phenomena`, `warnings` |
| `sensor.…_active_warnings` – Počet platných výstrah | počet | `phenomena`, `warnings` |
| `sensor.…_active_phenomena` – Platné javy | napr. `Sneženie (2. st.), Vietor na horách (1. st.)` alebo `Žiadne` | – |
| `sensor.…_all_warnings` – Všetky výstrahy | počet všetkých výstrah (dnes až pozajtra) | `warnings` |
| `sensor.…_shmu_last_update` | čas poslednej aktualizácie výstrah SHMÚ | – |
| `sensor.…_shmu_next_update` (predvolene vypnutá) | najneskorší čas ďalšej aktualizácie | – |
| `binary_sensor.…_warning_active` | `on` (Áno), ak práve platí výstraha | `level`, `phenomena` |
| `binary_sensor.…_warning_today` / `_tomorrow` | `on`, ak je v daný deň výstraha | `level`, `phenomena` |

Názvy entít aj `entity_id` sa riadia jazykom HA pri pridaní integrácie. V tabuľke sú anglické `entity_id`, v slovenskom HA budú napr. `sensor.shmu_vystrahy_banska_bystrica_aktualny_stupen_vystrahy`.

Každá položka v atribúte `warnings`:

```yaml
phenomenon: Sneženie
phenomenon_id: snezenie        # stabilný kľúč (podľa ikony SHMÚ)
level: 2
start: "2026-12-11T06:00:00+01:00"
end: "2026-12-14T06:00:00+01:00"
value_label: Sneh
value: 50 - 60 cm
description: "V okrese Banská Bystrica sa MIESTAMI … očakáva výskyt silného sneženia …"
icon_url: https://www.shmu.sk/img/vystrahy/znacky/snezenie2.png
```

Stupne: 0 = bez výstrahy, 1 = žltá, 2 = oranžová, 3 = červená.

Stav „práve platí“ sa prepočíta presne v čase začiatku a konca výstrahy, nečaká na ďalšie stiahnutie dát.

## Príklad automatizácie

```yaml
automation:
  - alias: "Výstraha SHMÚ – notifikácia"
    trigger:
      - platform: numeric_state
        entity_id: sensor.shmu_vystrahy_banska_bystrica_current_warning_level
        above: 0
    action:
      - service: notify.mobile_app_telefon
        data:
          title: "⚠️ SHMÚ: {{ state_attr(trigger.entity_id, 'level_name') }}"
          message: >
            {% for w in state_attr(trigger.entity_id, 'warnings') %}
            {{ w.phenomenon }} ({{ w.level }}. st.) do {{ as_timestamp(w.end) | timestamp_custom('%d.%m. %H:%M') }}
            {% endfor %}
```

## Ako to funguje

SHMÚ nemá verejné API pre okresné výstrahy, integrácia preto číta stránku výstrah:

- `https://www.shmu.sk/sk/?page=987&id=&d=0|1|2` – z inline JavaScriptu (`v_small_map_meteo_vystrahy_data`, `var d`, `HINTS_ITEMS`) berie stupeň pre každý okres a deň a zoznam výstrah (jav, stupeň, hodnota, trvanie),
- `https://www.shmu.sk/popups/meteo/vystrahy.php?region=KÓD` – plný text výstrahy pre okres (len ak má okres výstrahu).

Hlavné stránky sa sťahujú raz pre všetky nakonfigurované okresy (krátka cache), takže pri 15-minútovom intervale ide o 3 + (počet okresov s výstrahou) requestov.

Keďže ide o parsovanie HTML, zmena webu SHMÚ môže integráciu pokaziť – vtedy budú entity *nedostupné* a v logu bude chyba „Neočakávaný formát stránky SHMÚ“.

## Vývoj

```bash
pip install pytest-homeassistant-custom-component
pytest
```

Testy bežia nad uloženými stránkami SHMÚ v `tests/fixtures/`.

Dáta: © Slovenský hydrometeorologický ústav.
