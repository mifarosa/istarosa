"""Ferry timetable seed -> internal ferry services.

Ferries run on fixed timetables, so unlike buses they are not modelled with a headway: the
router asks for the next departure after a given time (a time-dependent edge). Input is the
JSON in backend/pipeline/seed/ (see the README there for provenance and quality caveats).
"""
from __future__ import annotations

import bisect
import json
import statistics
from dataclasses import dataclass, field
from pathlib import Path

from .common import fix_mojibake

DAY_SECS = 24 * 3600


@dataclass
class FerryService:
    route_id: str
    operator: str
    from_name: str
    to_name: str
    journey_secs: int | None
    departures: list[int]              # sorted seconds after midnight, 'day' + 'night' lists merged
    provenance: str                    # 'operator' | 'ibb-gtfs' | 'unknown'
    footnote_markers: dict[int, str] = field(default_factory=dict)  # departure -> '*', '**'
    mode: str = "ferry"

    def next_departure(self, t: int) -> int | None:
        """First departure at or after t (seconds after midnight); None when service has ended."""
        i = bisect.bisect_left(self.departures, t)
        return self.departures[i] if i < len(self.departures) else None

    def wait_secs(self, t: int) -> int | None:
        nxt = self.next_departure(t)
        return None if nxt is None else nxt - t

    def headway_secs(self) -> int | None:
        gaps = [b - a for a, b in zip(self.departures, self.departures[1:]) if b > a]
        return int(statistics.median(gaps)) if gaps else None


def _parse_hhmm(value: str) -> int | None:
    try:
        h, m = value.strip().split(":")[:2]
        return int(h) * 3600 + int(m) * 60
    except ValueError:
        return None


def _provenance(route: dict) -> str:
    notes = " ".join(route.get("notes") or []).lower()
    if "resmi tarife" in notes or "şehir hatları üsküdar" in notes:
        return "operator"
    if "gtfs" in notes:
        return "ibb-gtfs"
    return "unknown"


def load(path: Path) -> list[FerryService]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    services: list[FerryService] = []
    for route in data["routes"]:
        for d in route.get("directions", []):
            entries = (d.get("day") or []) + (d.get("night") or [])
            times: dict[int, str] = {}
            for e in entries:
                secs = _parse_hhmm(e.get("time", ""))
                if secs is not None:
                    times.setdefault(secs, e.get("markers", ""))  # duplicates collapse to one
            journey = d.get("journeyMinutes") or route.get("journeyMinutes")
            services.append(FerryService(
                route_id=route["id"], operator=route.get("operator", ""),
                from_name=fix_mojibake(d.get("from", "")), to_name=fix_mojibake(d.get("to", "")),
                journey_secs=int(journey) * 60 if journey else None,
                departures=sorted(times),
                provenance=_provenance(route),
                footnote_markers={t: m for t, m in times.items() if m}))
    return _dedupe(services)


def _dedupe(services: list[FerryService]) -> list[FerryService]:
    """The seed lists eminonu-uskudar and uskudar-eminonu as two routes with the same legs."""
    seen: dict[tuple, FerryService] = {}
    for s in services:
        key = (s.operator, s.from_name, s.to_name, tuple(s.departures))
        seen.setdefault(key, s)
    return list(seen.values())
