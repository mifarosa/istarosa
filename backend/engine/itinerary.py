"""Turn a router path (list of timed steps) into legs a person can follow."""
from __future__ import annotations

from dataclasses import dataclass, field

from .graph import Edge, Graph
from .profiles import MODE_NAMES_TR

SINK = -1


@dataclass
class Step:
    edge: Edge
    t_start: float   # seconds after midnight when the edge starts
    t_end: float


@dataclass
class Leg:
    kind: str                      # 'walk' | 'ride'
    from_name: str
    to_name: str = ""
    depart: float = 0.0
    arrive: float = 0.0
    meters: float = 0.0
    mode: str | None = None
    line: str | None = None
    stops: int = 0
    wait: float = 0.0
    path: list[tuple[float, float]] = field(default_factory=list)   # (lat, lon) polyline for maps


@dataclass
class Itinerary:
    depart: float
    arrive: float
    legs: list[Leg]
    signature: tuple
    labels: list[str] = field(default_factory=list)

    @property
    def total_secs(self) -> float:
        return self.arrive - self.depart

    @property
    def rides(self) -> list[Leg]:
        return [l for l in self.legs if l.kind == "ride"]

    @property
    def transfers(self) -> int:
        return max(0, len(self.rides) - 1)

    @property
    def walk_meters(self) -> float:
        return sum(l.meters for l in self.legs if l.kind == "walk")


def build_itinerary(steps: list[Step], graph: Graph, origin_name: str, dest_name: str,
                    depart: float, origin_xy: tuple[float, float] | None = None,
                    dest_xy: tuple[float, float] | None = None) -> Itinerary:
    legs: list[Leg] = []
    walk: Leg | None = None
    ride: Leg | None = None
    cur = origin_name
    cur_xy = origin_xy

    def xy_of(node: int) -> tuple[float, float] | None:
        if node == SINK:
            return dest_xy
        n = graph.nodes[node]
        return (n.lat, n.lon)

    for s in steps:
        e = s.edge
        to_xy = xy_of(e.to)
        if e.kind == "walk":
            to = dest_name if e.to == SINK else graph.nodes[e.to].name
            if walk is None:
                walk = Leg("walk", cur, to, s.t_start, s.t_end, e.meters, path=[p for p in (cur_xy,) if p])
            else:
                walk.to_name, walk.arrive, walk.meters = to, s.t_end, walk.meters + e.meters
            if to_xy:
                walk.path.append(to_xy)
            cur, cur_xy = to, to_xy
            continue
        if walk is not None:
            legs.append(walk)
            walk = None
        if e.kind == "board":
            ride = Leg("ride", cur, depart=s.t_end, mode=e.mode, line=e.line, wait=s.t_end - s.t_start,
                       path=[p for p in (cur_xy,) if p])
        elif e.kind == "ride" and ride is not None:
            ride.stops += 1
            ride.to_name, ride.arrive = graph.nodes[e.to].name, s.t_end
            if to_xy:
                ride.path.append(to_xy)
        elif e.kind == "alight" and ride is not None:
            legs.append(ride)
            cur, cur_xy = graph.nodes[e.to].name, to_xy
            ride = None
    if walk is not None:
        legs.append(walk)
    arrive = steps[-1].t_end if steps else depart
    signature = tuple(l.line for l in legs if l.kind == "ride") or ("walk",)
    return Itinerary(depart, arrive, legs, signature)


def itinerary_to_dict(it: Itinerary) -> dict:
    """JSON-friendly form for the web map."""
    legs = []
    for l in it.legs:
        legs.append({
            "kind": l.kind, "mode": l.mode, "mode_tr": MODE_NAMES_TR.get(l.mode, "Yürü") if l.mode else "Yürü",
            "line": l.line, "from": l.from_name, "to": l.to_name,
            "depart": fmt_tod(l.depart), "arrive": fmt_tod(l.arrive),
            "minutes": _mins(l.arrive - l.depart), "meters": int(round(l.meters, -1)),
            "stops": l.stops, "wait_min": int(round(l.wait / 60)), "path": [[round(a, 5), round(b, 5)] for a, b in l.path],
        })
    return {"minutes": _mins(it.total_secs), "depart": fmt_tod(it.depart), "arrive": fmt_tod(it.arrive),
            "transfers": it.transfers, "walk_meters": int(round(it.walk_meters, -1)),
            "labels": it.labels, "legs": legs}


def fmt_tod(secs: float) -> str:
    m = int(round(secs / 60))
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def _mins(secs: float) -> int:
    return max(1, int(round(secs / 60)))


def format_itinerary(it: Itinerary, index: int) -> str:
    label = f" [{', '.join(it.labels)}]" if it.labels else ""
    head = (f"{index}. {_mins(it.total_secs)} dk · {fmt_tod(it.depart)} → {fmt_tod(it.arrive)} · "
            f"{it.transfers} aktarma · {int(round(it.walk_meters, -1))} m yürüme{label}")
    lines = [head]
    for l in it.legs:
        if l.kind == "walk":
            lines.append(f"     Yürü: {l.from_name} → {l.to_name} · {_mins(l.arrive - l.depart)} dk ({int(round(l.meters, -1))} m)")
        else:
            wait = f" · bekleme {_mins(l.wait)} dk" if l.wait >= 60 else ""
            lines.append(f"     {MODE_NAMES_TR.get(l.mode, l.mode)} {l.line}: {l.from_name} ({fmt_tod(l.depart)}) → "
                         f"{l.to_name} ({fmt_tod(l.arrive)}) · {l.stops} durak{wait}")
    return "\n".join(lines)
