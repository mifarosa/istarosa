"""Multimodal transit graph.

Layers (see docs): Stop nodes (physical stops) and RouteStop nodes (one per stop per line
pattern). Edges: board (stop -> routestop), ride (routestop -> next routestop), alight
(routestop -> stop) and walk (stop -> nearby stop). A transfer is simply another `board`,
so its cost needs no special handling. Ferries carry a timetable so the router can compute
the real wait for the next departure instead of assuming a headway.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Protocol

from .geo import GridIndex, haversine_m
from .profiles import MODES

WALK_SPEED_MPS = 1.2
WALK_DETOUR = 1.25         # street distance is longer than the straight line
MIN_WALK_SECS = 45
WAIT_CAP_SECS = 1200       # expected wait for frequency-based lines never exceeds 20 min


class Timetable(Protocol):
    def next_departure(self, t: int) -> int | None: ...


@dataclass(frozen=True)
class StopSpec:
    id: str
    name: str
    lat: float
    lon: float


@dataclass
class LineSpec:
    id: str
    name: str
    mode: str
    stop_ids: list[str]
    ride_secs: list[float]            # len(stop_ids) - 1
    headway_secs: int | None = None
    both_directions: bool = False     # also build the reverse pattern


@dataclass
class FerrySpec:
    id: str
    name: str
    from_stop: str
    to_stop: str
    journey_secs: float
    timetable: Timetable
    operator: str = ""


@dataclass(slots=True)
class Node:
    kind: str       # 'stop' | 'ride'
    stop_id: str
    name: str
    lat: float
    lon: float


@dataclass(slots=True)
class Edge:
    eid: int
    to: int
    kind: str       # 'board' | 'ride' | 'alight' | 'walk'
    secs: float
    mode: str | None = None
    line: str | None = None
    timetable: Timetable | None = None
    meters: float = 0.0


class Graph:
    def __init__(self):
        self.nodes: list[Node] = []
        self.adj: list[list[Edge]] = []
        self.stop_node: dict[str, int] = {}
        self.index: GridIndex | None = None
        self.stats: dict[str, int] = defaultdict(int)
        self._eid = 0

    def add_node(self, kind: str, stop_id: str, name: str, lat: float, lon: float) -> int:
        self.nodes.append(Node(kind, stop_id, name, lat, lon))
        self.adj.append([])
        return len(self.nodes) - 1

    def add_edge(self, a: int, b: int, kind: str, secs: float, **kw) -> None:
        self.adj[a].append(Edge(self._eid, b, kind, secs, **kw))
        self._eid += 1

    def nearest_stops(self, lat: float, lon: float, radius_m: float = 800,
                      limit: int = 8) -> dict[int, tuple[float, float]]:
        """{stop node: (walk_secs, walk_meters)} for the closest stops."""
        out = {}
        for nid, d in (self.index.within(lat, lon, radius_m) if self.index else [])[:limit]:
            meters = d * WALK_DETOUR
            out[nid] = (max(MIN_WALK_SECS, meters / WALK_SPEED_MPS), meters)
        return out


def _add_pattern(g: Graph, spec, ids: list[str], secs: list[float], mode: str, line: str,
                 wait: float | None, timetable: Timetable | None) -> None:
    params = MODES[mode]
    if len(secs) != len(ids) - 1 or any(i not in g.stop_node for i in ids) or len(ids) < 2:
        g.stats["patterns_skipped"] += 1
        return
    rs = []
    for sid in ids:
        n = g.nodes[g.stop_node[sid]]
        rs.append(g.add_node("ride", sid, n.name, n.lat, n.lon))
    for i, sid in enumerate(ids):
        sn = g.stop_node[sid]
        if i < len(ids) - 1:
            g.add_edge(sn, rs[i], "board", wait or 0.0, mode=mode, line=line, timetable=timetable)
            g.add_edge(rs[i], rs[i + 1], "ride", secs[i] * params.reliability, mode=mode, line=line)
        if i > 0:
            g.add_edge(rs[i], sn, "alight", 0.0, mode=mode, line=line)
    g.stats["patterns"] += 1


def build_graph(stops: Iterable[StopSpec], lines: Iterable[LineSpec],
                ferries: Iterable[FerrySpec] = (), walk_max_m: float = 400,
                max_walk_links: int = 12) -> Graph:
    g = Graph()
    for s in stops:
        g.stop_node[s.id] = g.add_node("stop", s.id, s.name, s.lat, s.lon)
    g.stats["stops"] = len(g.stop_node)

    for line in lines:
        headway = line.headway_secs or MODES[line.mode].default_headway
        wait = min(headway / 2, WAIT_CAP_SECS)
        _add_pattern(g, line, line.stop_ids, line.ride_secs, line.mode, line.name, wait, None)
        if line.both_directions:
            _add_pattern(g, line, line.stop_ids[::-1], line.ride_secs[::-1], line.mode, line.name, wait, None)

    for f in ferries:
        _add_pattern(g, f, [f.from_stop, f.to_stop], [f.journey_secs], "ferry", f.name, None, f.timetable)

    points = {nid: (g.nodes[nid].lat, g.nodes[nid].lon) for nid in g.stop_node.values()}
    g.index = GridIndex(points)
    for nid, (lat, lon) in points.items():
        near = [(o, d) for o, d in g.index.within(lat, lon, walk_max_m) if o != nid][:max_walk_links]
        for o, d in near:
            meters = d * WALK_DETOUR
            g.add_edge(nid, o, "walk", max(MIN_WALK_SECS, meters / WALK_SPEED_MPS), meters=meters)
    return g


def straight_line_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    return haversine_m(a[0], a[1], b[0], b[1])
