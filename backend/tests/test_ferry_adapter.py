import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "pipeline"
sys.path.insert(0, str(ROOT))

from adapters import ferry  # noqa: E402

SEED = ROOT / "seed" / "ferry-schedules.istanbulasim.json"


def make_feed(tmp_path, routes):
    p = tmp_path / "f.json"
    p.write_text(json.dumps({"routes": routes}), encoding="utf-8")
    return p


def test_next_departure_and_wait_and_end_of_service(tmp_path):
    p = make_feed(tmp_path, [{"id": "a-b", "operator": "x", "journeyMinutes": 20, "directions": [
        {"from": "A", "to": "B", "day": [{"time": "07:00"}, {"time": "07:30", "markers": "*"}], "night": []}]}])
    (s,) = ferry.load(p)
    assert s.departures == [7 * 3600, 7 * 3600 + 1800]
    assert s.wait_secs(7 * 3600 + 60) == 1740       # next boat at 07:30
    assert s.wait_secs(7 * 3600) == 0               # boat leaving right now
    assert s.wait_secs(8 * 3600) is None             # service ended
    assert s.journey_secs == 1200
    assert s.footnote_markers == {7 * 3600 + 1800: "*"}
    assert s.headway_secs() == 1800


def test_direction_journey_overrides_route_and_bad_times_are_skipped(tmp_path):
    p = make_feed(tmp_path, [{"id": "a-b", "operator": "x", "journeyMinutes": 20, "directions": [
        {"from": "A", "to": "B", "journeyMinutes": 30, "day": [{"time": "bad"}, {"time": "08:00"}]}]}])
    (s,) = ferry.load(p)
    assert s.journey_secs == 1800 and s.departures == [8 * 3600]


def test_duplicate_legs_from_reverse_routes_collapse(tmp_path):
    leg = {"from": "A", "to": "B", "day": [{"time": "07:00"}]}
    p = make_feed(tmp_path, [{"id": "a-b", "operator": "x", "directions": [leg]},
                             {"id": "b-a", "operator": "x", "directions": [dict(leg)]}])
    assert len(ferry.load(p)) == 1


@pytest.mark.skipif(not SEED.exists(), reason="seed file missing")
def test_real_seed_loads_and_has_sane_values():
    services = ferry.load(SEED)
    assert len(services) >= 20
    assert {s.provenance for s in services} >= {"operator", "ibb-gtfs"}
    for s in services:
        assert s.departures == sorted(s.departures)
        assert all(0 <= t < ferry.DAY_SECS for t in s.departures)
        assert s.from_name and s.to_name and s.from_name != s.to_name
