"""Určenie územia podľa polohy."""

import pytest

from custom_components.zapny_weather_warnings.geo import get_area, load_areas, locate, point_inside

COUNTRIES = ["sk", "cz", "pl", "de", "at"]


@pytest.mark.parametrize(
    ("lat", "lon", "country", "name"),
    [
        (48.1486, 17.1077, "sk", "Bratislava"),
        (48.7363, 19.1462, "sk", "Banská Bystrica"),
        (48.7164, 21.2611, "sk", "Košice mesto"),
        (49.2232, 18.7394, "sk", "Žilina"),
        (49.0547, 20.2953, "sk", "Poprad"),
        (50.0875, 14.4213, "cz", "Hlavní město Praha"),
        (49.1951, 16.6068, "cz", "Brno"),
        (49.8347, 18.2820, "cz", "Ostrava"),
        (49.7475, 13.3776, "cz", "Plzeň"),
        (50.7671, 15.0562, "cz", "Liberec"),
        (48.9745, 14.4743, "cz", "České Budějovice"),
        (50.2294, 17.2046, "cz", "Jeseník"),
        (48.8555, 16.0488, "cz", "Znojmo"),
        (50.2239, 12.1950, "cz", "Aš"),  # na západnom okraji ČR
        (50.0614, 19.9366, "pl", "Kraków"),
        (52.2297, 21.0122, "pl", "Warszawa"),
        (54.3520, 18.6466, "pl", "Gdańsk"),
        (49.2992, 19.9496, "pl", "powiat tatrzański"),  # Zakopane
        # mestá rozdelené hranicou (rieka Olza) – stred mesta na každej strane
        (49.7494, 18.6323, "pl", "powiat cieszyński"),  # Cieszyn
        (49.7461, 18.6262, "cz", "Český Těšín"),
        (49.9041, 18.3576, "cz", "Bohumín"),
        (50.4167, 16.1630, "cz", "Náchod"),
        (50.4430, 16.2430, "pl", "powiat kłodzki"),  # Kudowa-Zdrój
        (50.9116, 14.6183, "cz", "Varnsdorf"),
        (48.8127, 14.3175, "cz", "Český Krumlov"),
        (49.4404, 12.9298, "cz", "Domažlice"),
        (53.4285, 14.5528, "pl", "Szczecin"),
        (49.4306, 22.5853, "pl", "powiat bieszczadzki"),  # Ustrzyki Dolne, juhovýchod Poľska
        (48.1374, 11.5755, "de", "Kreis und Stadt München"),
        (52.5163, 13.3777, "de", "Berlin"),
        (53.5511, 9.9937, "de", "Hansestadt Hamburg"),
        (50.9375, 6.9603, "de", "Stadt Köln"),
        (54.1800, 7.8850, "de", "Insel Helgoland"),
        (48.2085, 16.3731, "at", "Wien-Innere Stadt"),
        (48.1946, 16.3050, "at", "Wien-Penzing"),
        (47.2692, 11.4041, "at", "Innsbruck"),
        (47.0707, 15.4395, "at", "Graz"),
        (47.4579, 9.8372, "at", "Alberschwende"),
        # hranice DE/AT/CZ/PL/SK
        (48.2563, 13.0347, "at", "Braunau am Inn"),
        (48.2650, 13.0230, "de", "Kreis Rottal-Inn"),  # Simbach am Inn
        (47.5830, 12.1700, "at", "Kufstein"),
        (47.7240, 12.9070, "at", "Großgmain"),
        (47.7120, 12.8800, "de", "Kreis Berchtesgadener Land"),  # Bayerisch Gmain
        (48.1110, 17.1100, "sk", "Bratislava"),  # Petržalka
        (48.0820, 17.0700, "at", "Kittsee"),
        (48.7718, 14.9873, "at", "Gmünd"),
        (50.1500, 12.3830, "cz", "Cheb"),
        (49.9700, 12.3100, "de", "Kreis Tirschenreuth"),  # Waldsassen
        (51.1520, 14.9870, "de", "Kreis Görlitz - Tiefland"),
        (51.1490, 15.0080, "pl", "powiat zgorzelecki"),  # Zgorzelec
        (52.3420, 14.5530, "de", "Stadt Frankfurt (Oder)"),
        (52.3480, 14.5620, "pl", "powiat słubicki"),  # Słubice
        (48.6060, 13.8400, "at", "Kollerschlag"),
        (47.1300, 11.4500, "at", "Matrei am Brenner"),
        (47.0490, 16.0800, "at", "Fürstenfeld"),
    ],
)
def test_locate(lat, lon, country, name):
    area = locate(COUNTRIES, lat, lon)
    assert area is not None
    assert (area.country, area.name) == (country, name)


@pytest.mark.parametrize(
    ("lat", "lon"),
    [(47.4979, 19.0402), (54.6872, 25.2797), (48.8566, 2.3522), (46.9480, 7.4474), (55.6761, 12.5683)],
)
def test_locate_outside(lat, lon):
    """Budapešť, Vilnius, Paríž, Bern, Kodaň – mimo podporovaných krajín."""
    assert locate(COUNTRIES, lat, lon) is None


def test_area_lists():
    assert len(load_areas("sk")) == 72
    assert len(load_areas("cz")) == 206
    assert load_areas("cz")["2103"].name == "Brandýs nad Labem-Stará Boleslav"
    assert load_areas("sk")["KS"].region == "Košický kraj"
    assert len(load_areas("pl")) == 380
    assert load_areas("pl")["1261"].name == "Kraków"
    assert load_areas("pl")["1206"].region == "województwo małopolskie"
    assert len(load_areas("de")) == 402
    assert load_areas("de")["909184999"].name == "Kreis und Stadt München"
    assert load_areas("de")["909184999"].region == "Bayern"
    assert len(load_areas("at")) == 2114
    # obce zlúčené po roku 2021 – nový kód, starý kód ostáva platný
    assert load_areas("at")["70370"].name == "Matrei am Brenner"
    assert get_area("at", "70330").code == "70370"  # bývalý Mühlbachl
    assert get_area("at", "62252").code == "62280"  # bývalé Söchau
    assert get_area("at", "99999") is None
    assert load_areas("at")["60101"].region == "Bezirk Graz (Stadt), Steiermark"
    assert load_areas("at")["90101"].name == "Wien-Innere Stadt"


def test_point_inside():
    for country in COUNTRIES:
        for area in load_areas(country).values():
            lon, lat = point_inside(area)
            assert locate([country], lat, lon) == area
