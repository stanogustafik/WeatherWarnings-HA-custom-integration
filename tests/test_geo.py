"""Určenie územia podľa polohy."""

import pytest

from custom_components.weather_warnings.geo import load_areas, locate

COUNTRIES = ["sk", "cz"]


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
    ],
)
def test_locate(lat, lon, country, name):
    area = locate(COUNTRIES, lat, lon)
    assert area is not None
    assert (area.country, area.name) == (country, name)


@pytest.mark.parametrize(("lat", "lon"), [(48.2082, 16.3738), (52.52, 13.405), (47.4979, 19.0402)])
def test_locate_outside(lat, lon):
    """Viedeň, Berlín, Budapešť – mimo podporovaných krajín."""
    assert locate(COUNTRIES, lat, lon) is None


def test_area_lists():
    assert len(load_areas("sk")) == 72
    assert len(load_areas("cz")) == 206
    assert load_areas("cz")["2103"].name == "Brandýs nad Labem-Stará Boleslav"
    assert load_areas("sk")["KS"].region == "Košický kraj"
