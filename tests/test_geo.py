"""Určenie územia podľa polohy."""

import pytest

from custom_components.weather_warnings.geo import load_areas, locate

COUNTRIES = ["sk", "cz", "pl"]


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
    ],
)
def test_locate(lat, lon, country, name):
    area = locate(COUNTRIES, lat, lon)
    assert area is not None
    assert (area.country, area.name) == (country, name)


@pytest.mark.parametrize(
    ("lat", "lon"), [(48.2082, 16.3738), (52.52, 13.405), (47.4979, 19.0402), (54.6872, 25.2797)]
)
def test_locate_outside(lat, lon):
    """Viedeň, Berlín, Budapešť, Vilnius – mimo podporovaných krajín."""
    assert locate(COUNTRIES, lat, lon) is None


def test_area_lists():
    assert len(load_areas("sk")) == 72
    assert len(load_areas("cz")) == 206
    assert load_areas("cz")["2103"].name == "Brandýs nad Labem-Stará Boleslav"
    assert load_areas("sk")["KS"].region == "Košický kraj"
    assert len(load_areas("pl")) == 380
    assert load_areas("pl")["1261"].name == "Kraków"
    assert load_areas("pl")["1206"].region == "województwo małopolskie"
