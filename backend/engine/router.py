"""Time-dependent Dijkstra over the transit graph, plus alternative routes.

The label being minimised is a *generalised cost* (real seconds plus perceived penalties such
as transfers), while the real clock is carried along so ferries can use their timetable. Because
waiting for the next departure never lets you arrive earlier by leaving later (FIFO), this is a
valid time-dependent shortest path.

Alternatives use the penalty method: after each route, inflate the cost of its ride/board edges
and search again; routes made of the same lines count as the same alternative.
"""
from __future__ import annotations

import heapq
import math

from .geo import haversine_m
from .graph import Edge, Graph, WALK_DETOUR, WALK_SPEED_MPS
from .itinerary import SINK, Itinerary, Leg, Step, build_itinerary
from .profiles import MODES, PROFILES, Profile

INF = float("inf")
WALK_ONLY_MAX_M = 3000


def _edge_cost(e: Edge, tod: float, prof: Profile, penalty: dict[int, float]) -> tuple[float, float] | None:
    """(real_secs, generalised_secs) of taking edge e at time-of-day tod, or None if unusable."""
    if e.kind == "walk":
        return e.secs, e.secs * prof.walk_mult
    if e.kind == "alight":
        return 0.0, 0.0
    pen = penalty.get(e.eid, 1.0)
    if e.kind == "ride":
        return e.secs, e.secs * prof.time_mult * prof.mode_bias.get(e.mode, 1.0) * pen
    p = MODES[e.mode]
    if e.timetable is not None:
        nxt = e.timetable.next_departure(math.ceil(tod + p.board_secs))
        if nxt is None:
            return None                     # last departure has gone
        real = nxt - tod
    else:
        real = e.secs + p.board_secs
    return real, (real + p.board_penalty + prof.transfer_penalty) * pen


def dijkstra(g: Graph, access: dict[int, tuple[float, float]], egress: dict[int, tuple[float, float]],
             prof: Profile, depart: float, penalty: dict[int, float]) -> list[Step] | None:
    need = prof.require_mode
    f0 = 0 if need else 1
    best: dict[tuple[int, int], float] = {}
    arr: dict[tuple[int, int], float] = {}
    prev: dict[tuple[int, int], tuple] = {}
    heap: list[tuple[float, int, int]] = []

    for n, (w, m) in access.items():
        key, gc = (n, f0), w * prof.walk_mult
        if gc < best.get(key, INF):
            best[key], arr[key] = gc, depart + w
            prev[key] = (None, Edge(-1, n, "walk", w, meters=m), depart)
            heapq.heappush(heap, (gc, n, f0))

    end = None
    while heap:
        gc, n, f = heapq.heappop(heap)
        key = (n, f)
        if gc > best.get(key, INF):
            continue
        if n == SINK:
            end = key
            break
        t = arr[key]
        if f == 1 and n in egress:
            w, m = egress[n]
            sk, ng = (SINK, 1), gc + w * prof.walk_mult
            if ng < best.get(sk, INF):
                best[sk], arr[sk] = ng, t + w
                prev[sk] = (key, Edge(-2, SINK, "walk", w, meters=m), t)
                heapq.heappush(heap, (ng, SINK, 1))
        for e in g.adj[n]:
            cost = _edge_cost(e, t, prof, penalty)
            if cost is None:
                continue
            real, gen = cost
            nf = 1 if (need and e.kind == "ride" and e.mode == need) else f
            nk, ng = (e.to, nf), gc + gen
            if ng < best.get(nk, INF):
                best[nk], arr[nk] = ng, t + real
                prev[nk] = (key, e, t)
                heapq.heappush(heap, (ng, e.to, nf))

    if end is None:
        return None
    steps, k = [], end
    while True:
        pk, e, ts = prev[k]
        steps.append(Step(e, ts, arr[k]))
        if pk is None:
            break
        k = pk
    steps.reverse()
    return steps


def alternatives(g, access, egress, prof: Profile, depart: float, origin_name: str, dest_name: str,
                 origin_xy=None, dest_xy=None, k: int = 3, factor: float = 1.6, max_iter: int = 8) -> list[Itinerary]:
    penalty: dict[int, float] = {}
    found: dict[tuple, Itinerary] = {}
    for _ in range(max_iter):
        steps = dijkstra(g, access, egress, prof, depart, penalty)
        if steps is None:
            break
        it = build_itinerary(steps, g, origin_name, dest_name, depart, origin_xy, dest_xy)
        found.setdefault(it.signature, it)
        if len(found) >= k:
            break
        for s in steps:
            if s.edge.kind in ("ride", "board"):
                penalty[s.edge.eid] = penalty.get(s.edge.eid, 1.0) * factor
    return list(found.values())


def plan(g: Graph, origin: tuple[float, float], dest: tuple[float, float], depart: float,
         origin_name: str = "Başlangıç", dest_name: str = "Varış", profiles=tuple(PROFILES),
         limit: int = 4, radius_m: float = 800) -> list[Itinerary]:
    """Best routes from origin to dest (lat, lon) leaving at `depart` seconds after midnight."""
    access = g.nearest_stops(*origin, radius_m=radius_m)
    egress = g.nearest_stops(*dest, radius_m=radius_m)
    cands: dict[tuple, Itinerary] = {}

    straight = haversine_m(*origin, *dest)
    if straight <= WALK_ONLY_MAX_M:
        meters = straight * WALK_DETOUR
        secs = meters / WALK_SPEED_MPS
        walk = Leg("walk", origin_name, dest_name, depart, depart + secs, meters, path=[origin, dest])
        cands[("walk",)] = Itinerary(depart, depart + secs, [walk], ("walk",), ["Yürüyerek"])

    if access and egress:
        for name in profiles:
            prof = PROFILES[name]
            for rank, it in enumerate(alternatives(g, access, egress, prof, depart, origin_name, dest_name, origin, dest, k=2)):
                known = cands.get(it.signature)
                if known is None or it.arrive < known.arrive:
                    it.labels = (known.labels if known else []) + ([prof.label] if rank == 0 else [])
                    cands[it.signature] = it
                elif rank == 0 and prof.label not in known.labels:
                    known.labels.append(prof.label)
    ordered = sorted(cands.values(), key=lambda i: (i.arrive, i.transfers))
    # never drop the best route of a profile just because `limit` is small
    keep = [i for i in ordered if i.labels]
    rest = [i for i in ordered if not i.labels]
    return sorted((keep + rest)[:max(limit, len(keep))], key=lambda i: (i.arrive, i.transfers))
