<p align="center">
  <img src="../custom_components/zapny_weather_warnings/brand/icon.png" width="128" alt="Zapny">
</p>

<h1 align="center">Zapny Weather Warnings</h1>

<p align="center"><a href="../README.md">English</a> · <a href="README.sk.md">Slovensky</a> · <a href="README.cs.md">Česky</a> · <b>Polski</b> · <a href="README.de.md">Deutsch</a> · <a href="https://zapny.eu">zapny.eu</a></p>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Marketplace-Custom-orange.svg" alt="Marketplace: custom repository"></a>
  <img src="https://img.shields.io/github/v/release/zapny-ha/zapny-weather-warnings" alt="Release">
</p>

Integracja pobiera **oficjalne ostrzeżenia krajowych służb meteorologicznych** dla konkretnego obszaru (powiat, okres, ORP …) i tworzy z nich sensory oraz kalendarz: co obowiązuje **teraz**, co nastąpi **jako następne** i jakie ostrzeżenia wydano na **dziś, jutro i pojutrze** – razem z pełną treścią ostrzeżenia.

Część rodziny [Zapny](https://zapny.eu): małe, niezawodne dodatki do Home Assistant. Do integracji pasuje karta [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card).

> [!NOTE]
> Integracja przekazuje to, co publikują służby meteorologiczne. Nie zastępuje ich oficjalnych ostrzeżeń, a źródło może się spóźniać lub być niedostępne.

Celem jest stopniowe objęcie jak największej liczby krajów europejskich. Obecnie obsługiwane:

| Kraj | Źródło | Obszary | Format danych |
|---|---|---|---|
| 🇸🇰 Słowacja | [SHMÚ](https://www.shmu.sk/sk/?page=987) | 72 okresy | strona HTML z ostrzeżeniami |
| 🇨🇿 Czechy | [ČHMÚ](https://vystrahy-cr.chmi.cz/) | 206 ORP (gmin o rozszerzonych kompetencjach) | CAP 1.2 (standard) |
| 🇵🇱 Polska | [IMGW-PIB](https://meteo.imgw.pl/) | 380 powiatów | publiczne API JSON |
| 🇩🇪 Niemcy | [DWD](https://www.dwd.de/DE/wetter/warnungen_gemeinden/warnWetter_node.html) | 402 obszary ostrzeżeń (Kreise, połączone Kreis + miasto, części przybrzeżne) | JSON mapy ostrzeżeń DWD |
| 🇦🇹 Austria | [GeoSphere Austria](https://warnungen.zamg.at/) | 2114 gmin (Gemeinden, Wiedeń według dzielnic) | publiczne API JSON |
| 🇭🇷 Chorwacja | [DHMZ](https://meteo.hr/naslovnica-upozorenja.php?tab=upozorenja) | 21 żupanii (županije, w tym miasto Zagrzeb) | CAP 1.2 przez [MeteoAlarm](https://meteoalarm.org/) |
| 🇸🇮 Słowenia | [ARSO](https://meteo.arso.gov.si/met/sl/warning/) | 5 regionów ostrzeżeń + zlewnie rzek i morze (według położenia) | CAP 1.2 przez MeteoAlarm |
| 🇺🇦 Ukraina | [UHMC](https://www.meteo.gov.ua/) | 27 obwodów (w tym miasto Kijów, Krym i Sewastopol) | CAP 1.2 przez MeteoAlarm |
| 🇭🇺 Węgry | [HungaroMet](https://www.met.hu/idojaras/veszelyjelzes/) | 175 powiatów (járások, Budapeszt jako jeden obszar); prognoza na 4 dni według komitatów | otwarte dane XML ([odp.met.hu](https://odp.met.hu/)) |

## Instalacja

**Marketplace:** Otwórz **Ustawienia → Marketplace**, wybierz **Dodaj z linku** i wklej `https://github.com/zapny-ha/zapny-weather-warnings`. Zainstaluj i uruchom ponownie Home Assistant. W Home Assistant 2026.10 i starszych dodaj ten sam link w HACS przez **Custom repositories**, typ **Integration**.

**Ręcznie:** skopiuj folder `custom_components/zapny_weather_warnings` do `config/custom_components/` i uruchom ponownie Home Assistant.

**Karta:** [Zapny Weather Warnings Card](https://github.com/zapny-ha/zapny-weather-warnings-card) pokazuje jedną lokalizację na jednej karcie (zainstaluj ją z Marketplace w ten sam sposób).

## Przejście z Weather Warnings 0.9 i starszych

Wersja 0.10 zmienia nazwę integracji na `zapny_weather_warnings`. Home Assistant traktuje ją jako nową integrację, więc istniejące lokalizacje nie są przenoszone:

1. Zaktualizuj w Marketplace i uruchom ponownie Home Assistant.
2. Dodaj lokalizacje ponownie w **Zapny Weather Warnings**. Nowe encje mają nowe ID; zaktualizuj automatyzacje i dashboardy (karta wymaga wersji 0.8 lub nowszej i `type: custom:zapny-weather-warnings-card`).
3. Usuń stare wpisy **Weather Warnings** oraz, jeśli nadal istnieje, folder `config/custom_components/weather_warnings`, a potem ponownie uruchom.

## Dodawanie lokalizacji

**Ustawienia → Urządzenia oraz usługi → Dodaj integrację → „Zapny Weather Warnings”**, a następnie wybierz sposób określenia lokalizacji:

| Sposób | Działanie |
|---|---|
| **Lokalizacja domu** | Obszar zostanie określony na podstawie lokalizacji domu z ustawień Home Assistant. |
| **Miejsce na mapie** | Przesuń pinezkę – powiat / okres / ORP zostanie określony automatycznie. |
| **Kraj i obszar z listy** | Wybór kraju, a następnie powiatu / okresu / ORP. |
| **Osoba lub urządzenie** | Śledzi `person.*` lub `device_tracker.*` (np. telefon z aplikacją Home Assistant). Gdy się przemieści, ostrzeżenia przełączą się na nowy obszar – także między krajami. Poza obsługiwanymi krajami ostrzeżenia są *niedostępne*, a sensor Obszar pokazuje „Poza obsługiwanym obszarem”. |

Możesz dodać dowolnie wiele lokalizacji (np. dwa powiaty) przez **Zapny Weather Warnings → Dodaj usługę**. Każda lokalizacja to osobne urządzenie z własnymi encjami. Dane jednego źródła są pobierane raz dla wszystkich lokalizacji w danym kraju.

## Opcje

W opcjach lokalizacji (**Zapny Weather Warnings → ⚙️**) można ustawić:

* **Język ostrzeżeń** – *Jak w Home Assistant* (domyślnie), słowacki, czeski, polski, niemiecki, chorwacki, słoweński, ukraiński, węgierski lub angielski. Dotyczy nazw zjawisk, tekstów w stanach sensorów i kalendarza. Nazwy encji są zgodne z językiem Home Assistant.
  * Pełna treść ostrzeżenia pochodzi ze źródła: SHMÚ publikuje ją tylko po słowacku, ČHMÚ po czesku i angielsku, IMGW tylko po polsku, DWD tylko po niemiecku, GeoSphere po niemiecku i angielsku (dla języków innych niż niemiecki używany jest angielski), DHMZ, ARSO i UHMC w swoim języku i po angielsku (dla pozostałych języków używany jest angielski), HungaroMet po węgiersku i po angielsku (dla pozostałych języków używany jest angielski). Nazwy zjawisk integracja tłumaczy sama.
* **Interwał aktualizacji** – domyślnie 15 min.
* **Pobieraj pełną treść ostrzeżenia** (SHMÚ, GeoSphere).
* **Tłumacz treść ostrzeżeń za pomocą AI** (domyślnie wyłączone; nie dla HungaroMetu, którego warunki pozwalają tylko na niezmienione ostrzeżenia): jeśli źródło nie publikuje pełnej treści w języku ostrzeżeń, integracja tłumaczy opis, zalecenia i nazwę wartości za pomocą AI skonfigurowanej w Home Assistant ([Zadanie AI](https://www.home-assistant.io/integrations/ai_task/), Home Assistant 2025.8 lub nowszy – OpenAI, Anthropic, Google, lokalna Ollama …). Przykład: polski jako język ostrzeżeń dla czeskiego miasta daje tekst ČHMÚ po polsku.
  * **Encja zadania AI**: której AI użyć; puste = domyślna z *Ustawienia → Zadanie AI*.
  * Każdy tekst jest tłumaczony tylko raz i zapisywany, więc w typowy dzień wystarczy kilka zapytań. Dopóki tłumaczenie nie jest gotowe (zwykle kilka sekund), wyświetlany jest oryginał.
  * Przetłumaczony tekst kończy się dopiskiem *(Tłumaczenie maszynowe, oryginał: czeski)*; oryginalne teksty pozostają w atrybucie ostrzeżenia `original`. Wiążące jest brzmienie oficjalnego ostrzeżenia w oryginale.
  * Karty ani automatyzacje nie wymagają zmian – tłumaczenie trafia do zwykłych pól `description` i `instruction`.

## Encje (dla każdej lokalizacji)

| Encja | Stan | Atrybuty |
|---|---|---|
| **Obowiązuje teraz** | np. `Oblodzenie (1), Intensywne opady śniegu (1)` lub `Brak` | `phenomena`, `warnings` |
| **Ostrzeżenia dziś / jutro / pojutrze** | wszystkie ostrzeżenia danego dnia z godzinami, np. `Oblodzenie (1) od 17:00` | `date`, `level`, `color`, `phenomena`, `warnings` |
| **Najbliższe ostrzeżenie** | ostrzeżenie, które jeszcze się nie zaczęło, np. `Oblodzenie (1) – dziś 17:00` | `phenomenon`, `level`, `start`, `end`, `description` … |
| **Opis sytuacji** | obowiązujące i nadchodzące ostrzeżenia | `text` – pełna treść wszystkich ostrzeżeń (Markdown), `warnings` |
| **Ostrzeżenia** (kalendarz) | każde ostrzeżenie jako wydarzenie od–do z treścią | – |
| Aktualny stopień ostrzeżenia | 0–4, najwyższy stopień obowiązujących ostrzeżeń | `color`, `phenomena`, `warnings` |
| Stopień ostrzeżenia dziś / jutro / pojutrze | 0–4 | `date`, `color`, `phenomena`, `warnings` |
| Obszar | nazwa powiatu / okresu / ORP | `country`, `area_code`, `region`, `source`, `latitude`, `longitude` |
| Ostrzeżenie obowiązuje / dziś / jutro (binarne) | Tak / Nie | `level`, `phenomena` |
| *Diagnostyka:* Liczba obowiązujących ostrzeżeń, Wszystkie ostrzeżenia, Aktualizacja źródła | | |

Stopnie: **0** brak ostrzeżenia, **1** żółty, **2** pomarańczowy, **3** czerwony, **4** fioletowy (tak samo dla wszystkich krajów).

Stopień 4 (ekstremalnie niebezpieczna pogoda, fioletowy na mapie DWD) jest na razie używany tylko w Niemczech – system ostrzeżeń DWD ma cztery stopnie, pozostałe służby trzy. Upał DWD: silne obciążenie cieplne = 2, ekstremalne = 3. Wstępne informacje DWD (Vorabinformation) nie są pokazywane.

Każdy element atrybutu `warnings`:

```yaml
phenomenon: Oblodzenie            # nazwa zjawiska w języku ostrzeżeń
phenomenon_id: oblodzenie         # stały klucz zjawiska (niezależny od języka)
level: 1
start: "2026-12-12T17:00:00+01:00"
end: "2026-12-13T00:00:00+01:00"  # null = do odwołania
probability: 80                    # % – jeśli źródło podaje (IMGW)
description: "Prognozuje się zamarzanie mokrej nawierzchni dróg i chodników …"
```

Stan przełącza się dokładnie w momencie rozpoczęcia i zakończenia ostrzeżenia, bez czekania na kolejne pobranie danych.

## Przykłady

Karta z przeglądem:

```yaml
type: entities
title: Ostrzeżenia – Dom
entities:
  - sensor.dom_obowiazuje_teraz
  - sensor.dom_najblizsze_ostrzezenie
  - sensor.dom_ostrzezenia_dzis
  - sensor.dom_ostrzezenia_jutro
```

Pełna treść ostrzeżeń – jak szczegóły obszaru na stronie źródła:

```yaml
type: markdown
title: Ostrzeżenia – Dom
content: "{{ state_attr('sensor.dom_opis_sytuacji', 'text') }}"
```

Powiadomienie na początku każdego ostrzeżenia (przez kalendarz):

```yaml
automation:
  - alias: "Ostrzeżenie – powiadomienie"
    triggers:
      - trigger: calendar
        event: start
        entity_id: calendar.dom_ostrzezenia
    actions:
      - action: notify.mobile_app_telefon
        data:
          title: "⚠️ {{ trigger.calendar_event.summary }}"
          message: "{{ trigger.calendar_event.description }}"
```

Identyfikatory encji zależą od nazwy lokalizacji i języka Home Assistant.

## Niezawodność

* Ostrzeżenia **zmieniają się codziennie – to normalne**, integracja zawsze odczytuje to, co źródło aktualnie publikuje (co 15 min).
* Problem może wystąpić tylko wtedy, gdy **źródło zmieni format** danych. Dlatego:
  * wszędzie, gdzie to możliwe, używany jest standardowy lub oficjalny format maszynowy (CAP dla ČHMÚ i MeteoAlarmu, publiczne API dla IMGW i GeoSphere, JSON mapy ostrzeżeń DWD),
  * codziennie na GitHubie działa [automatyczna kontrola](../.github/workflows/live-check.yml) na danych na żywo ze wszystkich źródeł – przy zmianie formatu opiekun dostaje e-mail, zanim zauważą to użytkownicy,
  * jeśli format się zmieni, encje danego kraju będą *niedostępne* (a nie błędne), a Home Assistant pokaże **naprawę (Repairs)** z wyjaśnieniem.
* W Słowenii ostrzeżenia powodziowe (zlewnie rzek) i ostrzeżenia dla morza nie mają regionu; obowiązują tam, gdzie leży obserwowane miejsce (dla obszaru z listy – punkt wewnątrz niego).
* Na Węgrzech ostrzeżenia na najbliższe 3 godziny wydawane są dla powiatów (járás) i obowiązują do odwołania przez HungaroMet; prognoza na 4 dni wydawana jest dla komitatów i obowiązuje we wszystkich ich powiatach (Budapeszt według komitatu Pest). Warunki HungaroMetu pozwalają pokazywać jego ostrzeżenia tylko bez zmian, dlatego nigdy nie są tłumaczone: nazwy zjawisk i treści pozostają po węgiersku lub po angielsku.
* Granice obszarów są uproszczone (dokładność rzędu kilkuset metrów; żupanie chorwackie, obwody ukraińskie i powiaty węgierskie są mniej dokładne, ok. 1–3 km). Tuż przy granicy może zostać wybrany sąsiedni obszar; gdy obszary dwóch krajów się nakładają, wygrywa ten, w którym punkt leży głębiej.

## Dodawanie kolejnego kraju

1. `custom_components/zapny_weather_warnings/providers/<służba>.py` – klasa dziedzicząca po `Provider`, zwracająca ostrzeżenia dla wszystkich obszarów kraju (`ProviderData`) i podająca języki, w których źródło publikuje (`languages`).
2. `custom_components/zapny_weather_warnings/data/<kraj>.json` – obszary z nazwami i granicami (WGS84), zob. `scripts/build_geodata.py`.
3. Wpis w `providers/__init__.py`, nazwa kraju w tłumaczeniach (`selector.country`) i nazwy zjawisk w `phenomena.py`.
4. Testy z zapisanymi danymi w `tests/fixtures/` i kontrola w `scripts/live_check.py`.

Jeśli służba publikuje ostrzeżenia w MeteoAlarmie, można użyć `providers/meteoalarm.py`: podklasa potrzebuje tylko nazwy kanału i przypisania obszarów ostrzeżeń do kodów obszarów.

## Logo

Ikona i logo są częścią integracji w folderze [`custom_components/zapny_weather_warnings/brand/`](../custom_components/zapny_weather_warnings/brand). Home Assistant 2026.3 i nowsze wyświetlają je automatycznie, starsze wersje pokazują szary kwadrat. Źródłowe pliki SVG są w folderze [`brand/`](../brand).

## Rozwój

```bash
pip install -r requirements_test.txt
pytest
python scripts/live_check.py     # kontrola na danych na żywo
```

## Źródła danych

* © Slovenský hydrometeorologický ústav (SHMÚ) – ostrzeżenia i granice okresów
* © Český hydrometeorologický ústav (ČHMÚ) – ostrzeżenia (CAP) i mapa ORP
* Wykaz ORP (kod CISORP) – Český statistický úřad
* © Instytut Meteorologii i Gospodarki Wodnej – Państwowy Instytut Badawczy (IMGW-PIB) – ostrzeżenia
* Granice powiatów: Geoportal (GUGiK), przez [waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy](https://github.com/waszkiewiczja/GeoJSON-Polska-Wojewodztwa-Powiaty-Gminy) (domena publiczna)
* © Deutscher Wetterdienst (DWD) – ostrzeżenia i granice obszarów ostrzeżeń (GeoBasis-DE / BKG)
* © GeoSphere Austria – ostrzeżenia
* Granice gmin Austrii: Statistik Austria (CC BY 4.0), uproszczone przez Flooh Perlot, [ginseng666/GeoJSON-TopoJSON-Austria](https://github.com/ginseng666/GeoJSON-TopoJSON-Austria) (CC BY 4.0)
* Ostrzeżenia dla Chorwacji, Słowenii i Ukrainy: © DHMZ, © ARSO, © UHMC, przez [MeteoAlarm](https://feeds.meteoalarm.org/) (EUMETNET, CC BY 4.0)
* Granice żupanii chorwackich i obwodów ukraińskich: [Natural Earth](https://www.naturalearthdata.com/) (domena publiczna); regiony ostrzeżeń Słowenii: ARSO przez MeteoAlarm
* Database: Meteorological Database, HungaroMet Nonprofit Zrt. – ostrzeżenia ([odp.met.hu](https://odp.met.hu/)) i mapa powiatów ze strony ostrzeżeń, przeliczona na współrzędne według granic komitatów z Natural Earth

## Wsparcie

- Błędy i pomysły: [Issues](https://github.com/zapny-ha/zapny-weather-warnings/issues)
- Przy zgłoszeniu podaj wersję Home Assistant, wersję integracji i log (Ustawienia → System → Logi).
- Dokumentacja i nowości: [zapny.eu](https://zapny.eu)

---
<sub>Zapny is an independent project and is not affiliated with Home Assistant or Nabu Casa. / Zapny je nezávislý projekt, nie je spojený s Home Assistant ani Nabu Casa.</sub>
