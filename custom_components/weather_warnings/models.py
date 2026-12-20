"""Spoločný dátový model výstrah – nezávislý od zdroja (krajiny)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any


@dataclass(slots=True)
class Warning:
    """Jedna výstraha pre územie."""

    phenomenon: str  # názov javu v jazyku zdroja, napr. "Sneženie"
    phenomenon_id: str  # stabilný kľúč javu, napr. "snezenie", "snow-ice"
    level: int  # 1 = žltá, 2 = oranžová, 3 = červená, 4 = fialová (extrémna, DWD)
    start: datetime | None
    end: datetime | None  # None = do odvolania
    value_label: str | None = None
    value: str | None = None
    description: str | None = None
    instruction: str | None = None
    icon_url: str | None = None
    probability: int | None = None  # %, ak zdroj uvádza (IMGW)
    # pôvodné texty, ak boli description / instruction / value_label strojovo preložené
    original: dict[str, str] | None = None

    @property
    def key(self) -> tuple:
        """Kľúč na odstránenie duplicít."""
        return (self.phenomenon_id, self.level, self.start, self.end)

    def is_active(self, now: datetime) -> bool:
        """Platí výstraha v danom čase?"""
        if self.start is not None and now < self.start:
            return False
        return self.end is None or now < self.end

    def is_expired(self, now: datetime) -> bool:
        return self.end is not None and self.end <= now

    def overlaps(self, start: datetime, end: datetime) -> bool:
        """Zasahuje výstraha do intervalu [start, end)?"""
        return (self.start is None or self.start < end) and (
            self.end is None or self.end > start
        )

    def as_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "phenomenon": self.phenomenon,
            "phenomenon_id": self.phenomenon_id,
            "level": self.level,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
        }
        if self.value is not None:
            data["value_label"] = self.value_label
            data["value"] = self.value
        if self.description:
            data["description"] = self.description
        if self.instruction:
            data["instruction"] = self.instruction
        if self.icon_url:
            data["icon_url"] = self.icon_url
        if self.probability is not None:
            data["probability"] = self.probability
        if self.original is not None:
            data["original"] = self.original
        return data


@dataclass(slots=True)
class AreaWarnings:
    """Výstrahy pre jedno územie (okres, ORP …)."""

    warnings: list[Warning] = field(default_factory=list)
    # Ak zdroj publikuje vlastný stupeň pre deň (napr. mapa SHMÚ), uloží sa sem.
    day_levels: dict[int, int] | None = None

    def add(self, warning: Warning) -> None:
        if all(w.key != warning.key for w in self.warnings):
            self.warnings.append(warning)


@dataclass(frozen=True, slots=True)
class PolygonWarning:
    """Výstraha pre územie bez kódu (napr. povodie rieky) – platí tam, kde leží polygón."""

    polygons: tuple[tuple[tuple[float, float], ...], ...]  # (lon, lat)
    warning: Warning


@dataclass(slots=True)
class ProviderData:
    """Všetky výstrahy jedného zdroja."""

    areas: dict[str, AreaWarnings]
    tz: tzinfo
    updated: datetime | None = None
    next_update: datetime | None = None
    polygon_warnings: list[PolygonWarning] = field(default_factory=list)


DAYS = 3


@dataclass(slots=True)
class LocationData:
    """Výstrahy pre sledovanú lokalitu – to, čo zobrazujú entity."""

    country: str | None = None
    area_code: str | None = None
    area_name: str | None = None
    region: str | None = None
    provider: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    tz: tzinfo | None = None
    warnings: list[Warning] = field(default_factory=list)
    explicit_day_levels: dict[int, int] | None = None
    updated: datetime | None = None
    next_update: datetime | None = None

    @property
    def supported(self) -> bool:
        """Leží lokalita v podporovanom území?"""
        return self.area_code is not None

    def active_warnings(self, now: datetime) -> list[Warning]:
        return sorted(
            (w for w in self.warnings if w.is_active(now)),
            key=lambda w: (-w.level, w.start or now),
        )

    def current_level(self, now: datetime) -> int:
        return max((w.level for w in self.active_warnings(now)), default=0)

    def day_bounds(self, day: int, now: datetime) -> tuple[date, datetime, datetime]:
        local = now.astimezone(self.tz) if self.tz else now
        day_date = (local + timedelta(days=day)).date()
        start = datetime.combine(day_date, datetime.min.time(), local.tzinfo)
        return day_date, start, start + timedelta(days=1)

    def day_warnings(self, day: int, now: datetime) -> list[Warning]:
        _date, start, end = self.day_bounds(day, now)
        start = max(start, now) if day == 0 else start
        return sorted(
            (w for w in self.warnings if w.overlaps(start, end)),
            key=lambda w: (-w.level, w.start or start),
        )

    def day_level(self, day: int, now: datetime) -> int:
        if self.explicit_day_levels is not None and day in self.explicit_day_levels:
            return self.explicit_day_levels[day]
        return max((w.level for w in self.day_warnings(day, now)), default=0)

    def upcoming_warnings(self, now: datetime) -> list[Warning]:
        """Platné a budúce výstrahy."""
        return sorted(
            (w for w in self.warnings if not w.is_expired(now)),
            key=lambda w: (w.start or now, -w.level),
        )

    def boundaries_after(self, now: datetime) -> list[datetime]:
        return sorted(
            {t for w in self.warnings for t in (w.start, w.end) if t is not None and t > now}
        )
