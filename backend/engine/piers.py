"""Ferry piers: name -> coordinates, and conversion of ferry timetables into graph specs.

The timetable seed has terminal *names* only. Coordinates below are APPROXIMATE (a few hundred
metres) and exist only so the engine can run before the IBB pier dataset is wired in. Replace
with data/deniz_iskele_verisi.geojson (property ISKELE_AD) matched on folded names.
"""
from __future__ import annotations

from typing import Iterable

from .graph import FerrySpec, StopSpec
from .text import fold

# folded name fragment -> (display name, lat, lon)
PIERS: dict[str, tuple[str, float, float]] = {
    "eminonu":         ("Eminönü İskelesi", 41.0170, 28.9735),
    "kadikoy":         ("Kadıköy İskelesi", 40.9917, 29.0217),
    "uskudar":         ("Üsküdar İskelesi", 41.0265, 29.0155),
    "karakoy":         ("Karaköy İskelesi", 41.0225, 28.9770),
    "kabatas":         ("Kabataş İskelesi", 41.0338, 28.9930),
    "besiktas":        ("Beşiktaş İskelesi", 41.0410, 29.0074),
    "yenikapi":        ("Yenikapı İskelesi", 41.0040, 28.9500),
    "buyukada":        ("Büyükada İskelesi", 40.8748, 29.1295),
    "anadolu kavagi":  ("Anadolu Kavağı İskelesi", 41.1792, 29.0746),
    "asiyan":          ("Aşiyan İskelesi", 41.0870, 29.0557),
    "yalova":          ("Yalova İskelesi", 40.6563, 29.2745),
}


def find_pier(name: str) -> tuple[str, tuple[str, float, float]] | None:
    folded = fold(name)
    for key, val in PIERS.items():
        if key in folded:
            return key, val
    return None


def _ferry_name(a: str, b: str, operator: str) -> str:
    short = lambda n: n.replace(" İskelesi", "")
    return f"{short(a)}–{short(b)}" + (f" ({operator.title()})" if operator else "")


def ferry_specs(services: Iterable) -> tuple[list[StopSpec], list[FerrySpec], list[str]]:
    """services: objects like adapters.ferry.FerryService. Returns (pier stops, ferry specs, skipped)."""
    stops: dict[str, StopSpec] = {}
    specs: list[FerrySpec] = []
    skipped: list[str] = []
    for s in services:
        a, b = find_pier(s.from_name), find_pier(s.to_name)
        if not a or not b or not s.journey_secs or not s.departures:
            skipped.append(f"{s.route_id} {s.from_name}->{s.to_name}")
            continue
        for key, (name, lat, lon) in (a, b):
            stops.setdefault(f"pier:{key}", StopSpec(f"pier:{key}", name, lat, lon))
        specs.append(FerrySpec(
            id=f"{s.route_id}:{a[0]}>{b[0]}", name=_ferry_name(a[1][0], b[1][0], s.operator),
            from_stop=f"pier:{a[0]}", to_stop=f"pier:{b[0]}", journey_secs=s.journey_secs,
            timetable=s, operator=s.operator))
    return list(stops.values()), specs, skipped
