"""Názvy javov v jazykoch integrácie.

Zdroje publikujú názov javu vo svojom jazyku (SHMÚ po slovensky, ČHMÚ po česky
a anglicky). Ak je zvolený iný jazyk, názov sa preloží podľa kľúča javu;
neznámy jav ostane v jazyku zdroja.
"""

from __future__ import annotations

import re
import unicodedata

from .models import Warning

# kľúč -> (sk, cs, en)
_NAMES: dict[str, tuple[str, str, str]] = {
    # SHMÚ – kľúč z názvu ikony výstrahy, resp. zo slovenského názvu
    "burka": ("Búrky", "Bouřky", "Thunderstorms"),
    "burky": ("Búrky", "Bouřky", "Thunderstorms"),
    "vietor": ("Vietor", "Vítr", "Wind"),
    "vietornahorach": ("Vietor na horách", "Vítr na horách", "Wind in the mountains"),
    "dazd": ("Dážď", "Déšť", "Rain"),
    "snezenie": ("Sneženie", "Sněžení", "Snowfall"),
    "zaveje": ("Snehové jazyky a záveje", "Sněhové jazyky a závěje", "Snowdrifts"),
    "snehovejazykyazaveje": ("Snehové jazyky a záveje", "Sněhové jazyky a závěje", "Snowdrifts"),
    "poladovica": ("Poľadovica", "Náledí", "Glaze ice"),
    "hmla": ("Hmla", "Mlha", "Fog"),
    "povoden": ("Povodeň", "Povodeň", "Flood"),
    "povodne": ("Povodne", "Povodně", "Floods"),
    "vysoketeploty": ("Vysoké teploty", "Vysoké teploty", "High temperatures"),
    "nizketeploty": ("Nízke teploty", "Nízké teploty", "Low temperatures"),
    # CAP / MeteoAlarm – awareness_type (ČHMÚ a ďalšie služby)
    "wind": ("Vietor", "Vítr", "Wind"),
    "snow-ice": ("Sneh a poľadovica", "Sníh a led", "Snow and ice"),
    "thunderstorm": ("Búrky", "Bouřky", "Thunderstorms"),
    "fog": ("Hmla", "Mlha", "Fog"),
    "high-temperature": ("Vysoké teploty", "Vysoké teploty", "High temperatures"),
    "low-temperature": ("Nízke teploty", "Nízké teploty", "Low temperatures"),
    "coastalevent": ("Pobrežné javy", "Pobřežní jevy", "Coastal event"),
    "forest-fire": ("Nebezpečenstvo požiarov", "Nebezpečí požárů", "Forest fire risk"),
    "avalanches": ("Lavíny", "Laviny", "Avalanches"),
    "rain": ("Dážď", "Déšť", "Rain"),
    "flooding": ("Povodeň", "Povodeň", "Flooding"),
    "rain-flood": ("Dážď a povodeň", "Déšť a povodeň", "Rain and flooding"),
}
_INDEX = {"sk": 0, "cs": 1, "en": 2}


def _slug(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in norm if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", ascii_text.lower())


def phenomenon_name(warning: Warning, language: str) -> str | None:
    """Názov javu v danom jazyku, alebo None, ak ho nepoznáme."""
    if (index := _INDEX.get(language)) is None:
        return None
    # podľa názvu má prednosť (napr. SHMÚ „teploty“ = vysoké aj nízke)
    names = _NAMES.get(_slug(warning.phenomenon)) or _NAMES.get(warning.phenomenon_id)
    return names[index] if names else None
