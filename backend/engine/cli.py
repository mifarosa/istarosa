"""Command line trip planner.

    cd backend
    python -m engine.cli --demo --from Kadıköy --to Taksim --at 08:30
    python -m engine.cli --from 40.99,29.02 --to 41.04,28.98 --demo
    python -m engine.cli --iett ../data/iett --ferry pipeline/seed/ferry-schedules.istanbulasim.json \
        --from "Kadıköy" --to "Taksim"

--demo uses an illustrative rail network (see demo_network.py) plus the real ferry timetable seed.
With --iett, bus lines come from the real IETT GTFS directory (adapters/iett.py).
"""
from __future__ import annotations

import argparse
import difflib
import statistics
import sys
import time
from pathlib import Path

from .geo import haversine_m
from .graph import Graph, LineSpec, StopSpec, build_graph
from .itinerary import format_itinerary
from .piers import ferry_specs
from .router import plan
from .text import fold

HERE = Path(__file__).resolve().parent
DEFAULT_FERRY = HERE.parent / "pipeline" / "seed" / "ferry-schedules.istanbulasim.json"


def parse_time(text: str) -> float:
    h, m = text.split(":")[:2]
    return int(h) * 3600 + int(m) * 60


def parse_point(g: Graph, query: str) -> tuple[tuple[float, float], str]:
    """'lat,lon' or a (partial) stop name."""
    try:
        lat, lon = (float(x) for x in query.split(","))
        return (lat, lon), f"{lat:.4f},{lon:.4f}"
    except ValueError:
        pass
    q = fold(query)
    hits = [n for n in g.nodes if n.kind == "stop" and q in fold(n.name)]
    if not hits:
        names = sorted({n.name for n in g.nodes if n.kind == "stop"})
        close = difflib.get_close_matches(query, names, n=5, cutoff=0.4)
        raise SystemExit(f"'{query}' adında durak bulunamadı. Benzerler: {', '.join(close) or '-'}")
    clat = statistics.mean(n.lat for n in hits)
    clon = statistics.mean(n.lon for n in hits)
    best = min(hits, key=lambda n: haversine_m(clat, clon, n.lat, n.lon))  # medoid, not an empty centroid
    return (best.lat, best.lon), query


def load_network(args) -> Graph:
    sys.path.insert(0, str(HERE.parent / "pipeline"))
    from adapters import ferry as ferry_adapter  # noqa: E402

    stops: list[StopSpec] = []
    lines: list[LineSpec] = []
    if args.demo:
        from .demo_network import LINES, STOPS
        stops += STOPS
        lines += LINES
    if args.iett:
        from adapters import iett as iett_adapter
        res = iett_adapter.load(Path(args.iett))
        print(f"IETT: {res.stats}", file=sys.stderr)
        stops += [StopSpec(s.id, s.name, s.lat, s.lon) for s in res.stops.values()]
        lines += [LineSpec(p.route_id, p.line, "bus", p.stop_ids, p.ride_secs, p.headway_secs) for p in res.patterns]
    services = ferry_adapter.load(Path(args.ferry))
    pier_stops, ferries, skipped = ferry_specs(services)
    if skipped:
        print(f"vapur: {len(skipped)} sefer hattı atlandı (iskele/süre eksik): {skipped[:3]}...", file=sys.stderr)
    stops += pier_stops
    if not stops or not (lines or ferries):
        raise SystemExit("Ağ boş: --demo veya --iett verin.")
    return build_graph(stops, lines, ferries)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="İstanbul toplu taşıma rota hesaplayıcı")
    ap.add_argument("--from", dest="origin", required=True, help="durak adı veya 'lat,lon'")
    ap.add_argument("--to", dest="dest", required=True)
    ap.add_argument("--at", default=time.strftime("%H:%M"), help="kalkış saati HH:MM (varsayılan: şimdi)")
    ap.add_argument("--demo", action="store_true", help="örnek (gerçek olmayan) raylı ağı + gerçek vapur tarifesi")
    ap.add_argument("--iett", help="İETT GTFS klasörü")
    ap.add_argument("--ferry", default=str(DEFAULT_FERRY), help="vapur tarife JSON'u")
    ap.add_argument("--limit", type=int, default=4)
    args = ap.parse_args(argv)

    t0 = time.time()
    g = load_network(args)
    print(f"ağ: {g.stats['stops']} durak, {g.stats['patterns']} hat/yön, kurulum {time.time() - t0:.1f}s", file=sys.stderr)
    o, oname = parse_point(g, args.origin)
    d, dname = parse_point(g, args.dest)
    depart = parse_time(args.at)
    t1 = time.time()
    results = plan(g, o, d, depart, oname, dname, limit=args.limit)
    if not results:
        print("Rota bulunamadı (bu saatte sefer yok ya da duraklar ağa bağlı değil).")
        return 1
    print(f"\n{oname} → {dname}, kalkış {args.at}\n")
    for i, it in enumerate(results, 1):
        print(format_itinerary(it, i), end="\n\n")
    print(f"hesaplama {time.time() - t1:.2f}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
