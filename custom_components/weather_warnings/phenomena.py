"""Názvy javov v jazykoch integrácie.

Zdroje publikujú názov javu vo svojom jazyku (SHMÚ po slovensky, ČHMÚ po česky
a anglicky, IMGW po poľsky, DWD po nemecky, GeoSphere po nemecky a anglicky). Ak je zvolený iný jazyk, názov sa preloží podľa
kľúča javu alebo podľa pôvodného názvu; neznámy jav ostane v jazyku zdroja.
"""

from __future__ import annotations

import re
import unicodedata

from .models import Warning

_LANGS = ("sk", "cs", "en", "pl", "de", "hr", "sl", "uk", "hu")

# (kľúče javu), (sk, cs, en, pl, de, hr, sl, uk, hu)
_TABLE: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    # SHMÚ – kľúč z názvu ikony výstrahy
    (("burka",), ("Búrky", "Bouřky", "Thunderstorms", "Burze", "Gewitter", "Grmljavinsko nevrijeme", "Nevihte", "Грози", "Zivatar")),
    (("vietor",), ("Vietor", "Vítr", "Wind", "Wiatr", "Wind", "Vjetar", "Veter", "Вітер", "Szél")),
    (("vietornahorach",), ("Vietor na horách", "Vítr na horách", "Wind in the mountains", "Wiatr w górach", "Wind im Bergland", "Vjetar u planinama", "Veter v gorah", "Вітер у горах", "Szél a hegyekben")),
    (("dazd",), ("Dážď", "Déšť", "Rain", "Deszcz", "Regen", "Kiša", "Dež", "Дощ", "Eső")),
    (("snezenie",), ("Sneženie", "Sněžení", "Snowfall", "Opady śniegu", "Schneefall", "Snježne oborine", "Sneženje", "Снігопад", "Havazás")),
    (("zaveje",), ("Snehové jazyky a záveje", "Sněhové jazyky a závěje", "Snow drifts and snowdrifts", "Zawieje i zaspy śnieżne", "Schneeverwehungen und Schneewechten", "Snježni jezici i nanosi", "Snežni jeziki in zameti", "Снігові язики та замети", "Hófúvás és hóakadályok")),
    (("poladovica", "black-ice"), ("Poľadovica", "Náledí", "Glaze ice", "Gołoledź", "Glatteis", "Poledica", "Žled", "Ожеледь", "Ónos jegesedés")),
    (("hmla",), ("Hmla", "Mlha", "Fog", "Mgła", "Nebel", "Magla", "Megla", "Туман", "Köd")),
    (("povoden",), ("Povodeň", "Povodeň", "Flood", "Powódź", "Hochwasser", "Poplava", "Poplava", "Повінь", "Árvíz")),
    (("povodne",), ("Povodne", "Povodně", "Floods", "Powodzie", "Hochwasserlagen", "Poplave", "Poplave", "Повені", "Árvizek")),
    ((), ("Vysoké teploty", "Vysoké teploty", "High temperatures", "Wysokie temperatury", "Hohe Temperaturen", "Visoke temperature", "Visoke temperature", "Високі температури", "Magas hőmérséklet")),
    ((), ("Nízke teploty", "Nízké teploty", "Low temperatures", "Niskie temperatury", "Tiefe Temperaturen", "Niske temperature", "Nizke temperature", "Низькі температури", "Alacsony hőmérséklet")),
    # CAP / MeteoAlarm – awareness_type (ČHMÚ a ďalšie služby)
    (("wind",), ("Vietor", "Vítr", "Wind", "Wiatr", "Wind", "Vjetar", "Veter", "Вітер", "Szél")),
    (("snow-ice",), ("Sneh a poľadovica", "Sníh a led", "Snow and ice", "Śnieg i lód", "Schnee und Eis", "Snijeg i led", "Sneg in led", "Сніг і ожеледь", "Hó és jég")),
    (("thunderstorm",), ("Búrky", "Bouřky", "Thunderstorms", "Burze", "Gewitter", "Grmljavinsko nevrijeme", "Nevihte", "Грози", "Zivatar")),
    (("fog",), ("Hmla", "Mlha", "Fog", "Mgła", "Nebel", "Magla", "Megla", "Туман", "Köd")),
    (("high-temperature",), ("Vysoké teploty", "Vysoké teploty", "High temperatures", "Wysokie temperatury", "Hohe Temperaturen", "Visoke temperature", "Visoke temperature", "Високі температури", "Magas hőmérséklet")),
    (("low-temperature",), ("Nízke teploty", "Nízké teploty", "Low temperatures", "Niskie temperatury", "Tiefe Temperaturen", "Niske temperature", "Nizke temperature", "Низькі температури", "Alacsony hőmérséklet")),
    (("coastalevent",), ("Pobrežné javy", "Pobřežní jevy", "Coastal event", "Zjawiska przybrzeżne", "Küstenereignis", "Obalni događaji", "Obalni dogodki", "Прибережні явища", "Parti jelenségek")),
    (("forest-fire",), ("Nebezpečenstvo požiarov", "Nebezpečí požárů", "Forest fire risk", "Zagrożenie pożarowe", "Waldbrandgefahr", "Opasnost od šumskih požara", "Nevarnost gozdnih požarov", "Пожежна небезпека", "Erdőtűzveszély")),
    (("avalanches",), ("Lavíny", "Laviny", "Avalanches", "Lawiny", "Lawinen", "Lavine", "Snežni plazovi", "Лавини", "Lavinák")),
    (("rain",), ("Dážď", "Déšť", "Rain", "Deszcz", "Regen", "Kiša", "Dež", "Дощ", "Eső")),
    (("flooding",), ("Povodeň", "Povodeň", "Flooding", "Powódź", "Überflutung", "Poplavljivanje", "Poplavljanje", "Підтоплення", "Elöntés")),
    (("rain-flood",), ("Dážď a povodeň", "Déšť a povodeň", "Rain and flooding", "Deszcz i powódź", "Regen und Hochwasser", "Kiša i poplave", "Dež in poplave", "Дощ і підтоплення", "Eső és elöntés")),
    # IMGW – kľúč z poľského názvu
    ((), ("Búrky s krupobitím", "Bouřky s kroupami", "Thunderstorms with hail", "Burze z gradem", "Gewitter mit Hagel", "Grmljavina s tučom", "Nevihte s točo", "Грози з градом", "Zivatar jégesővel")),
    ((), ("Intenzívny dážď", "Intenzivní déšť", "Heavy rain", "Intensywne opady deszczu", "Intensiver Regen", "Obilna kiša", "Močan dež", "Сильний дощ", "Intenzív eső")),
    ((), ("Intenzívny dážď s búrkami", "Intenzivní déšť s bouřkami", "Heavy rain with thunderstorms", "Intensywne opady deszczu z burzami", "Intensiver Regen mit Gewittern", "Obilna kiša s grmljavinom", "Močan dež z nevihtami", "Сильний дощ із грозами", "Intenzív eső zivatarokkal")),
    ((), ("Intenzívne sneženie", "Intenzivní sněžení", "Heavy snowfall", "Intensywne opady śniegu", "Intensiver Schneefall", "Obilan snijeg", "Močno sneženje", "Сильний снігопад", "Intenzív havazás")),
    ((), ("Silný vietor", "Silný vítr", "Strong wind", "Silny wiatr", "Starker Wind", "Jak vjetar", "Močan veter", "Сильний вітер", "Erős szél")),
    ((), ("Silný vietor s dažďom", "Silný vítr s deštěm", "Strong wind with rain", "Silny wiatr z deszczem", "Starker Wind mit Regen", "Jak vjetar s kišom", "Močan veter z dežjem", "Сильний вітер із дощем", "Erős szél esővel")),
    ((), ("Horúčava", "Vedro", "Heat", "Upał", "Hitze", "Vrućina", "Vročina", "Спека", "Hőség")),
    ((), ("Silný mráz", "Silný mráz", "Severe frost", "Silny mróz", "Strenger Frost", "Jak mraz", "Močan mraz", "Сильний мороз", "Erős fagy")),
    ((), ("Mráz", "Mráz", "Frost", "Mróz", "Frost", "Mraz", "Mraz", "Мороз", "Fagy")),
    ((), ("Prízemné mrazy", "Přízemní mrazíky", "Ground frost", "Przymrozki", "Bodenfrost", "Prizemni mraz", "Talna zmrzal", "Приморозки", "Talaj menti fagy")),
    ((), ("Hustá hmla s námrazou", "Hustá mlha s námrazou", "Dense fog with rime", "Gęsta mgła powodująca osadzanie szadzi", "Dichter Nebel mit Raureif", "Gusta magla s injem", "Gosta megla z ivjem", "Густий туман із памороззю", "Sűrű köd zúzmarával")),
    ((), ("Zľadovatenie", "Ledovka", "Icy surfaces", "Oblodzenie", "Glätte", "Zaleđene površine", "Poledenele površine", "Ожеледиця", "Jegesedés")),
    ((), ("Mrznúce zrážky", "Mrznoucí srážky", "Freezing precipitation", "Opady marznące", "Gefrierender Niederschlag", "Ledena oborina", "Zmrzujoče padavine", "Крижані опади", "Ónos csapadék")),
    ((), ("Snehové fujavice", "Sněhové vánice", "Blowing snow", "Zawieje/zamiecie śnieżne", "Schneetreiben", "Mećava", "Snežni metež", "Заметіль", "Hófúvás")),
    ((), ("Topenie snehu", "Tání sněhu", "Thaw", "Roztopy", "Tauwetter", "Otapanje snijega", "Odjuga", "Відлига", "Hóolvadás")),
    # ČHMÚ – ďalšie javy SIVS (kľúč z českého názvu): teploty, sneh, ľad, búrky,
    # zrážky, povodne, požiare, sucho a smogové situácie
    ((), ("Veľmi vysoké teploty", "Velmi vysoké teploty", "Very high temperatures", "Bardzo wysokie temperatury", "Sehr hohe Temperaturen", "Vrlo visoke temperature", "Zelo visoke temperature", "Дуже високі температури", "Nagyon magas hőmérséklet")),
    ((), ("Extrémne vysoké teploty", "Extrémně vysoké teploty", "Extremely high temperatures", "Ekstremalnie wysokie temperatury", "Extrem hohe Temperaturen", "Ekstremno visoke temperature", "Izjemno visoke temperature", "Екстремально високі температури", "Rendkívül magas hőmérséklet")),
    ((), ("Veľmi silný mráz", "Velmi silný mráz", "Very severe frost", "Bardzo silny mróz", "Sehr strenger Frost", "Vrlo jak mraz", "Zelo močan mraz", "Дуже сильний мороз", "Nagyon erős fagy")),
    ((), ("Extrémny mráz", "Extrémní mráz", "Extreme frost", "Ekstremalny mróz", "Extremer Frost", "Ekstremni mraz", "Izjemen mraz", "Екстремальний мороз", "Extrém hideg")),
    ((), ("Mráz vo vegetačnom období", "Mráz ve vegetačním období", "Frost in the growing season", "Przymrozki w okresie wegetacji", "Frost in der Vegetationsperiode", "Mraz u vegetacijskom razdoblju", "Pozeba v rastni dobi", "Заморозки у вегетаційний період", "Fagy a vegetációs időszakban")),
    ((), ("Prudký pokles teploty", "Prudký pokles teploty", "Sharp drop in temperature", "Gwałtowny spadek temperatury", "Starker Temperaturrückgang", "Nagli pad temperature", "Nenaden padec temperature", "Різке зниження температури", "Hirtelen lehűlés")),
    ((), ("Veľmi silný vietor", "Velmi silný vítr", "Very strong wind", "Bardzo silny wiatr", "Sehr starker Wind", "Vrlo jak vjetar", "Zelo močan veter", "Дуже сильний вітер", "Nagyon erős szél")),
    ((), ("Extrémne silný vietor", "Extrémně silný vítr", "Extremely strong wind", "Ekstremalnie silny wiatr", "Extrem starker Wind", "Ekstremno jak vjetar", "Izjemno močan veter", "Надзвичайно сильний вітер", "Rendkívül erős szél")),
    ((), ("Nová snehová pokrývka", "Nová sněhová pokrývka", "New snow cover", "Nowa pokrywa śnieżna", "Neuschnee", "Novi snježni pokrivač", "Nova snežna odeja", "Новий сніговий покрив", "Új hótakaró")),
    ((), ("Vysoká nová snehová pokrývka", "Vysoká nová sněhová pokrývka", "High new snow cover", "Wysoka nowa pokrywa śnieżna", "Hohe Neuschneedecke", "Visoki novi snježni pokrivač", "Visoka nova snežna odeja", "Значний новий сніговий покрив", "Vastag új hótakaró")),
    ((), ("Extrémna snehová pokrývka", "Extrémní sněhová pokrývka", "Extreme snow cover", "Ekstremalna pokrywa śnieżna", "Extreme Schneedecke", "Ekstremni snježni pokrivač", "Izjemna snežna odeja", "Екстремальний сніговий покрив", "Rendkívüli hótakaró")),
    ((), ("Vysoká celková snehová pokrývka", "Vysoká celková sněhová pokrývka", "High total snow cover", "Wysoka całkowita pokrywa śnieżna", "Hohe Gesamtschneedecke", "Visoki ukupni snježni pokrivač", "Visoka skupna snežna odeja", "Значний загальний сніговий покрив", "Vastag teljes hótakaró")),
    ((), ("Silné sneženie", "Silné sněžení", "Heavy snowfall", "Silne opady śniegu", "Starker Schneefall", "Obilan snijeg", "Močno sneženje", "Сильний снігопад", "Intenzív havazás")),
    ((), ("Extrémne silné sneženie", "Extrémně silné sněžení", "Extremely heavy snowfall", "Ekstremalnie silne opady śniegu", "Extrem starker Schneefall", "Ekstremno obilan snijeg", "Izjemno močno sneženje", "Надзвичайно сильний снігопад", "Rendkívül erős havazás")),
    ((), ("Snehové jazyky", "Sněhové jazyky", "Snow finger drifts", "Języki śnieżne", "Schneezungen", "Snježni jezici", "Snežni jeziki", "Снігові язики", "Hónyelvek")),
    ((), ("Záveje", "Závěje", "Snowdrifts", "Zaspy śnieżne", "Schneeverwehungen", "Snježni nanosi", "Snežni zameti", "Снігові замети", "Hótorlaszok")),
    ((), ("Snehová búrka", "Sněhová bouře", "Snowstorm", "Burza śnieżna", "Schneesturm", "Snježna oluja", "Snežni vihar", "Снігова буря", "Hóvihar")),
    ((), ("Silné zľadovatenie", "Silná ledovka", "Strong glaze", "Silne oblodzenie", "Starkes Glatteis", "Jaka poledica", "Močan žled", "Сильна ожеледь", "Erős ónos jegesedés")),
    ((), ("Veľmi silné zľadovatenie", "Velmi silná ledovka", "Very strong glaze", "Bardzo silne oblodzenie", "Sehr starkes Glatteis", "Vrlo jaka poledica", "Zelo močan žled", "Дуже сильна ожеледь", "Nagyon erős ónos jegesedés")),
    ((), ("Mrznúce hmly", "Mrznoucí mlhy", "Freezing fog", "Marznące mgły", "Gefrierender Nebel", "Ledena magla", "Zmrzujoča megla", "Крижаний туман", "Zúzmarás köd")),
    ((), ("Silná námraza", "Silná námraza", "Strong icing", "Silna sadź", "Starker Raueisansatz", "Jako zaleđivanje", "Močno zaledenitev", "Сильне обмерзання", "Erős zúzmara")),
    ((), ("Silné búrky", "Silné bouřky", "Strong thunderstorms", "Silne burze", "Starke Gewitter", "Jako grmljavinsko nevrijeme", "Močne nevihte", "Сильні грози", "Erős zivatarok")),
    ((), ("Veľmi silné búrky", "Velmi silné bouřky", "Very strong thunderstorms", "Bardzo silne burze", "Sehr starke Gewitter", "Vrlo jako grmljavinsko nevrijeme", "Zelo močne nevihte", "Дуже сильні грози", "Nagyon erős zivatarok")),
    ((), ("Extrémne silné búrky", "Extrémně silné bouřky", "Extremely strong thunderstorms", "Ekstremalnie silne burze", "Extrem starke Gewitter", "Ekstremno jako grmljavinsko nevrijeme", "Izjemno močne nevihte", "Надзвичайно сильні грози", "Rendkívül erős zivatarok")),
    ((), ("Výdatný dážď", "Vydatný déšť", "Heavy rainfall", "Obfite opady deszczu", "Ergiebiger Regen", "Obilne oborine", "Močne padavine", "Сильні опади", "Bőséges eső")),
    ((), ("Veľmi výdatný dážď", "Velmi vydatný déšť", "Very heavy rainfall", "Bardzo obfite opady deszczu", "Sehr ergiebiger Regen", "Vrlo obilne oborine", "Zelo močne padavine", "Дуже сильні опади", "Nagyon bőséges eső")),
    ((), ("Extrémne zrážky", "Extrémní srážky", "Extreme precipitation", "Ekstremalne opady", "Extremer Niederschlag", "Ekstremne oborine", "Izjemne padavine", "Екстремальні опади", "Rendkívüli csapadék")),
    ((), ("Povodňová bdelosť", "Povodňová bdělost", "Flood vigilance", "Czujność powodziowa", "Hochwasser-Vorwarnung", "Poplave – pripravnost", "Poplave – pripravljenost", "Повінь – пильність", "Árvízi készültség – figyelés")),
    ((), ("Povodňová pohotovosť", "Povodňová pohotovost", "Flood alert", "Pogotowie powodziowe", "Hochwasser-Bereitschaft", "Poplave – uzbuna", "Poplave – opozorilo", "Повінь – тривога", "Árvízi készültség")),
    ((), ("Povodňové ohrozenie", "Povodňové ohrožení", "Flood threat", "Zagrożenie powodziowe", "Hochwassergefahr", "Opasnost od poplava", "Nevarnost poplav", "Загроза повені", "Árvízveszély")),
    ((), ("Extrémne povodňové ohrozenie", "Extrémní povodňové ohrožení", "Extreme flood threat", "Ekstremalne zagrożenie powodziowe", "Extreme Hochwassergefahr", "Ekstremna opasnost od poplava", "Izjemna nevarnost poplav", "Надзвичайна загроза повені", "Rendkívüli árvízveszély")),
    ((), ("Vysoké nebezpečenstvo požiarov", "Vysoké nebezpečí požárů", "High danger of fires", "Wysokie zagrożenie pożarowe", "Hohe Brandgefahr", "Velika opasnost od požara", "Velika nevarnost požarov", "Висока пожежна небезпека", "Nagy tűzveszély")),
    ((), ("Stav sucha", "Stav sucha", "Drought", "Susza", "Trockenheit", "Suša", "Suša", "Посуха", "Aszály")),
    ((), ("Hydrologické sucho", "Hydrologické sucho", "Hydrological drought", "Susza hydrologiczna", "Hydrologische Dürre", "Hidrološka suša", "Hidrološka suša", "Гідрологічна посуха", "Hidrológiai aszály")),
    ((), ("Smogová situácia – prízemný ozón O3", "Smogová situace - troposférický ozón O3", "Smog situation – ground-level ozone O3", "Sytuacja smogowa – ozon troposferyczny O3", "Smoglage – bodennahes Ozon O3", "Smog – prizemni ozon O3", "Smog – prizemni ozon O3", "Смог – приземний озон O3", "Szmoghelyzet – talaj közeli ózon O3")),
    ((), ("Varovanie – prízemný ozón O3", "Varování - troposférický ozón O3", "Warning – ground-level ozone O3", "Ostrzeżenie – ozon troposferyczny O3", "Warnung – bodennahes Ozon O3", "Upozorenje – prizemni ozon O3", "Opozorilo – prizemni ozon O3", "Попередження – приземний озон O3", "Figyelmeztetés – talaj közeli ózon O3")),
    ((), ("Smogová situácia – prachové častice PM10", "Smogová situace - suspendované částice PM10", "Smog situation – particulate matter PM10", "Sytuacja smogowa – pył zawieszony PM10", "Smoglage – Feinstaub PM10", "Smog – lebdeće čestice PM10", "Smog – delci PM10", "Смог – тверді частинки PM10", "Szmoghelyzet – szálló por PM10")),
    ((), ("Regulácia – prachové častice PM10", "Regulace - suspendované částice PM10", "Regulation – particulate matter PM10", "Regulacja – pył zawieszony PM10", "Regulierung – Feinstaub PM10", "Regulacija – lebdeće čestice PM10", "Regulacija – delci PM10", "Регулювання – тверді частинки PM10", "Korlátozás – szálló por PM10")),
    ((), ("Smogová situácia – oxid siričitý SO2", "Smogová situace - oxid siřičitý SO2", "Smog situation – sulphur dioxide SO2", "Sytuacja smogowa – dwutlenek siarki SO2", "Smoglage – Schwefeldioxid SO2", "Smog – sumporov dioksid SO2", "Smog – žveplov dioksid SO2", "Смог – діоксид сірки SO2", "Szmoghelyzet – kén-dioxid SO2")),
    ((), ("Regulácia – oxid siričitý SO2", "Regulace - oxid siřičitý SO2", "Regulation – sulphur dioxide SO2", "Regulacja – dwutlenek siarki SO2", "Regulierung – Schwefeldioxid SO2", "Regulacija – sumporov dioksid SO2", "Regulacija – žveplov dioksid SO2", "Регулювання – діоксид сірки SO2", "Korlátozás – kén-dioxid SO2")),
    ((), ("Smogová situácia – oxid dusičitý NO2", "Smogová situace - oxid dusičitý NO2", "Smog situation – nitrogen dioxide NO2", "Sytuacja smogowa – dwutlenek azotu NO2", "Smoglage – Stickstoffdioxid NO2", "Smog – dušikov dioksid NO2", "Smog – dušikov dioksid NO2", "Смог – діоксид азоту NO2", "Szmoghelyzet – nitrogén-dioxid NO2")),
    ((), ("Regulácia – oxid dusičitý NO2", "Regulace - oxid dusičitý NO2", "Regulation – nitrogen dioxide NO2", "Regulacja – dwutlenek azotu NO2", "Regulierung – Stickstoffdioxid NO2", "Regulacija – dušikov dioksid NO2", "Regulacija – dušikov dioksid NO2", "Регулювання – діоксид азоту NO2", "Korlátozás – nitrogén-dioxid NO2")),
    # DWD – kľúč z nemeckého názvu udalosti (event), inak podľa typu javu
    (("snow",), ("Sneh", "Sníh", "Snow", "Śnieg", "Schnee", "Snijeg", "Sneg", "Сніг", "Hó")),
    (("cold",), ("Mráz", "Mráz", "Cold", "Mróz", "Kälte", "Hladnoća", "Mraz", "Холод", "Hideg")),
    (("uv",), ("UV žiarenie", "UV záření", "UV radiation", "Promieniowanie UV", "UV-Strahlung", "UV zračenje", "UV sevanje", "УФ-випромінювання", "UV-sugárzás")),
    ((), ("Silné búrky", "Silné bouřky", "Strong thunderstorms", "Silne burze", "Starkes Gewitter", "Jako grmljavinsko nevrijeme", "Močne nevihte", "Сильні грози", "Erős zivatarok")),
    ((), ("Búrky s víchricou", "Bouřky s orkánem", "Thunderstorms with hurricane-force gusts", "Burze z huraganowymi porywami", "Schweres Gewitter mit Orkanböen", "Grmljavina s orkanskim udarima vjetra", "Nevihte z orkanskimi sunki vetra", "Грози з ураганними поривами", "Zivatar orkános széllökésekkel")),
    ((), ("Búrky s extrémnou víchricou", "Bouřky s extrémním orkánem", "Thunderstorms with extreme hurricane-force gusts", "Burze z ekstremalnymi porywami", "Schweres Gewitter mit extremen Orkanböen", "Grmljavina s ekstremnim orkanskim udarima vjetra", "Nevihte z izjemnimi orkanskimi sunki vetra", "Грози з екстремальними ураганними поривами", "Zivatar extrém orkános széllökésekkel")),
    ((), ("Búrky s prívalovým dažďom", "Bouřky s přívalovými srážkami", "Thunderstorms with heavy rain", "Burze z ulewnym deszczem", "Schweres Gewitter mit heftigem Starkregen", "Grmljavina s obilnom kišom", "Nevihte z nalivi", "Грози зі зливами", "Zivatar felhőszakadással")),
    ((), ("Búrky s prívalovým dažďom a krupobitím", "Bouřky s přívalovými srážkami a kroupami", "Thunderstorms with heavy rain and hail", "Burze z ulewnym deszczem i gradem", "Schweres Gewitter mit heftigem Starkregen und Hagel", "Grmljavina s obilnom kišom i tučom", "Nevihte z nalivi in točo", "Грози зі зливами та градом", "Zivatar felhőszakadással és jégesővel")),
    ((), ("Extrémne búrky", "Extrémní bouřky", "Extreme thunderstorms", "Ekstremalne burze", "Extremes Gewitter", "Ekstremno grmljavinsko nevrijeme", "Izjemne nevihte", "Екстремальні грози", "Extrém zivatarok")),
    ((), ("Nárazy vetra", "Nárazy větru", "Wind gusts", "Porywy wiatru", "Windböen", "Udari vjetra", "Sunki vetra", "Пориви вітру", "Széllökés")),
    ((), ("Nárazy vetra", "Nárazy větru", "Gusts", "Porywy", "Böen", "Udari", "Sunki", "Пориви", "Széllökések")),
    ((), ("Búrlivé nárazy vetra", "Bouřlivé nárazy větru", "Gale-force gusts", "Porywy sztormowe", "Sturmböen", "Olujni udari vjetra", "Viharni sunki vetra", "Штормові пориви", "Viharos széllökések")),
    ((), ("Silné búrlivé nárazy vetra", "Silné bouřlivé nárazy větru", "Severe gale-force gusts", "Silne porywy sztormowe", "Schwere Sturmböen", "Jaki olujni udari vjetra", "Močni viharni sunki vetra", "Сильні штормові пориви", "Erős viharos széllökések")),
    ((), ("Nárazy vetra s rýchlosťou víchrice", "Nárazy větru o síle orkánu", "Violent storm gusts", "Porywy o sile huraganu", "Orkanartige Böen", "Udari vjetra orkanske jačine", "Sunki vetra orkanske moči", "Пориви ураганної сили", "Heves viharos széllökések")),
    ((), ("Víchrica", "Orkán", "Hurricane-force gusts", "Porywy huraganowe", "Orkanböen", "Orkanski udari vjetra", "Orkanski sunki vetra", "Ураганні пориви", "Orkános széllökések")),
    ((), ("Extrémna víchrica", "Extrémní orkán", "Extreme hurricane-force gusts", "Ekstremalne porywy huraganowe", "Extreme Orkanböen", "Ekstremni orkanski udari vjetra", "Izjemni orkanski sunki vetra", "Екстремальні ураганні пориви", "Extrém orkános széllökések")),
    ((), ("Silný vietor", "Silný vítr", "Strong wind", "Silny wiatr", "Starkwind", "Jak vjetar", "Močan veter", "Сильний вітер", "Erős szél")),
    ((), ("Búrka", "Bouře", "Storm", "Sztorm", "Sturm", "Oluja", "Vihar", "Шторм", "Vihar")),
    ((), ("Silná búrka", "Silná bouře", "Severe storm", "Silny sztorm", "Schwerer Sturm", "Jaka oluja", "Močan vihar", "Сильний шторм", "Erős vihar")),
    ((), ("Trvalý dážď", "Trvalý déšť", "Persistent rain", "Ciągły deszcz", "Dauerregen", "Dugotrajna kiša", "Dolgotrajen dež", "Тривалий дощ", "Tartós eső")),
    ((), ("Výdatný trvalý dážď", "Vydatný trvalý déšť", "Heavy persistent rain", "Obfity ciągły deszcz", "Ergiebiger Dauerregen", "Obilna dugotrajna kiša", "Močan dolgotrajen dež", "Сильний тривалий дощ", "Bőséges tartós eső")),
    ((), ("Extrémne výdatný trvalý dážď", "Extrémně vydatný trvalý déšť", "Extremely heavy persistent rain", "Ekstremalnie obfity ciągły deszcz", "Extrem ergiebiger Dauerregen", "Ekstremno obilna dugotrajna kiša", "Izjemno močan dolgotrajen dež", "Надзвичайно сильний тривалий дощ", "Rendkívül bőséges tartós eső")),
    ((), ("Prívalový dážď", "Přívalový déšť", "Heavy rain showers", "Ulewny deszcz", "Starkregen", "Jaki pljuskovi", "Nalivi", "Зливи", "Felhőszakadás")),
    ((), ("Silný prívalový dážď", "Silný přívalový déšť", "Very heavy rain showers", "Silny ulewny deszcz", "Heftiger Starkregen", "Vrlo jaki pljuskovi", "Zelo močni nalivi", "Дуже сильні зливи", "Erős felhőszakadás")),
    ((), ("Extrémny prívalový dážď", "Extrémní přívalový déšť", "Extremely heavy rain showers", "Ekstremalny ulewny deszcz", "Extrem heftiger Starkregen", "Ekstremno jaki pljuskovi", "Izjemno močni nalivi", "Надзвичайно сильні зливи", "Extrém felhőszakadás")),
    ((), ("Slabé sneženie", "Slabé sněžení", "Light snowfall", "Słabe opady śniegu", "Leichter Schneefall", "Slab snijeg", "Šibko sneženje", "Слабкий снігопад", "Gyenge havazás")),
    ((), ("Snehové záveje", "Sněhové závěje", "Snowdrifts", "Zawieje śnieżne", "Schneeverwehung", "Snježni nanosi", "Snežni zameti", "Снігові замети", "Hótorlaszok")),
    ((), ("Silné snehové záveje", "Silné sněhové závěje", "Heavy snowdrifts", "Silne zawieje śnieżne", "Starke Schneeverwehung", "Jaki snježni nanosi", "Močni snežni zameti", "Сильні снігові замети", "Erős hófúvás")),
    ((), ("Extrémne snehové záveje", "Extrémní sněhové závěje", "Extreme snowdrifts", "Ekstremalne zawieje śnieżne", "Extrem starke Schneeverwehung", "Ekstremni snježni nanosi", "Izjemni snežni zameti", "Екстремальні снігові замети", "Extrém hófúvás")),
    ((), ("Výrazná poľadovica", "Výrazné náledí", "Significant icy surfaces", "Znaczne oblodzenie", "Markante Glätte", "Znatna zaleđenost", "Izrazita poledica", "Значна ожеледиця", "Jelentős jegesedés")),
    ((), ("Extrémna poľadovica", "Extrémní ledovka", "Extreme black ice", "Ekstremalna gołoledź", "Extremes Glatteis", "Ekstremna poledica", "Izjemna poledica", "Екстремальна ожеледиця", "Extrém ónos jegesedés")),
    ((), ("Mrznúci dážď", "Mrznoucí déšť", "Freezing rain", "Marznący deszcz", "Gefrierender Regen", "Ledena kiša", "Zmrzujoči dež", "Крижаний дощ", "Ónos eső")),
    ((), ("Silné topenie snehu", "Silné tání sněhu", "Strong thaw", "Silne roztopy", "Starkes Tauwetter", "Jako otapanje snijega", "Močna odjuga", "Сильна відлига", "Erős hóolvadás")),
    ((), ("Silná tepelná záťaž", "Silná tepelná zátěž", "Strong heat stress", "Silne obciążenie cieplne", "Starke Wärmebelastung", "Jako toplinsko opterećenje", "Močna toplotna obremenitev", "Сильне теплове навантаження", "Erős hőterhelés")),
    ((), ("Extrémna tepelná záťaž", "Extrémní tepelná zátěž", "Extreme heat stress", "Ekstremalne obciążenie cieplne", "Extreme Wärmebelastung", "Ekstremno toplinsko opterećenje", "Izjemna toplotna obremenitev", "Екстремальне теплове навантаження", "Extrém hőterhelés")),
    ((), ("Vysoký UV index", "Vysoký UV index", "High UV index", "Wysoki indeks UV", "UV-Index", "Visoki UV indeks", "Visok UV indeks", "Високий УФ-індекс", "Magas UV-index")),
    (("rizikovesnehovejevy",), ("Rizikové snehové javy", "Rizikové sněhové jevy", "Snow-related impact", "Ryzykowne zjawiska śnieżne", "Schneebedingte Gefahren", "Snježne pojave", "Snežni pojavi", "Снігові явища", "Hóval kapcsolatos veszélyek")),
]


def _slug(text: str) -> str:
    """Kľúč názvu bez diakritiky a interpunkcie; písmená iných abecied (azbuka) ostanú."""
    norm = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    plain = "".join(c for c in norm if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", "", plain.lower())


def _build_index() -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]]:
    by_id: dict[str, tuple[str, ...]] = {}
    by_name: dict[str, tuple[str, ...]] = {}
    for keys, names in _TABLE:
        for key in keys:
            by_id.setdefault(key, names)
        for name in names:
            if slug := _slug(name):
                by_name.setdefault(slug, names)
    return by_id, by_name


_BY_ID, _BY_NAME = _build_index()


def phenomenon_name(warning: Warning, language: str) -> str | None:
    """Názov javu v danom jazyku, alebo None, ak ho nepoznáme."""
    if language not in _LANGS:
        return None
    # podľa názvu má prednosť (napr. SHMÚ „teploty“ = vysoké aj nízke)
    names = _BY_NAME.get(_slug(warning.phenomenon)) or _BY_ID.get(warning.phenomenon_id)
    return names[_LANGS.index(language)] if names else None
