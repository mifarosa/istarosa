import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))

from engine.graph import LineSpec, StopSpec, build_graph  # noqa: E402
from engine.router import plan  # noqa: E402
from engine.text import fold  # noqa: E402
from engine.demo_network import LINES, STOPS  # noqa: E402


def test_fold_turkish():
    assert fold("Kadıköy İskelesi") == "kadikoy iskelesi"
    assert fold("ŞİŞLİ") == "sisli"


class Timetable:
    """Minimal stand-in for adapters.ferry.FerryService."""
    def __init__(self, deps):
        self.deps = deps

    def next_departure(self, t):
        return next((d for d in self.deps if d >= t), None)


def _line_graph():
    stops = [StopSpec("a", "A", 41.00, 29.00), StopSpec("b", "B", 41.01, 29.00), StopSpec("c", "C", 41.02, 29.00)]
    return build_graph(stops, [LineSpec("L1", "L1", "metro", ["a", "b", "c"], [120, 120], 300)])


def test_single_line_route():
    res = plan(_line_graph(), (41.00, 29.00), (41.02, 29.00), 8 * 3600, "A", "C")
    assert res
    best = res[0]
    assert len(best.rides) == 1 and best.transfers == 0
    assert best.arrive > best.depart


def test_demo_network_finds_routes_and_is_sorted():
    g = build_graph(STOPS, LINES)
    res = plan(g, (40.9906, 29.0245), (41.0370, 28.9850), 8 * 3600 + 1800, "Kadıköy", "Taksim")
    assert res
    arrivals = [r.arrive for r in res]
    assert arrivals == sorted(arrivals)


def test_no_route_when_far_from_network():
    assert plan(_line_graph(), (41.00, 29.00), (40.0, 27.0), 8 * 3600, "A", "X") == []
