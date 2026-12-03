"""Small geo helpers: haversine distance and a grid index for 'stops near this point' queries."""
from __future__ import annotations

import math
from collections import defaultdict

M_PER_DEG_LAT = 111_320.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6_371_000.0 * math.asin(math.sqrt(a))


class GridIndex:
    """Buckets points into ~500 m cells so radius queries do not scan every stop."""

    def __init__(self, points: dict[int, tuple[float, float]], cell_deg: float = 0.005):
        self.points = points
        self.cell = cell_deg
        self.cells: dict[tuple[int, int], list[int]] = defaultdict(list)
        for pid, (lat, lon) in points.items():
            self.cells[self._key(lat, lon)].append(pid)

    def _key(self, lat: float, lon: float) -> tuple[int, int]:
        return (math.floor(lat / self.cell), math.floor(lon / self.cell))

    def within(self, lat: float, lon: float, radius_m: float) -> list[tuple[int, float]]:
        """(id, distance_m) of points within radius, nearest first."""
        dlat = radius_m / M_PER_DEG_LAT
        dlon = radius_m / (M_PER_DEG_LAT * max(0.2, math.cos(math.radians(lat))))
        r0, c0 = self._key(lat - dlat, lon - dlon)
        r1, c1 = self._key(lat + dlat, lon + dlon)
        found = []
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                for pid in self.cells.get((r, c), ()):
                    plat, plon = self.points[pid]
                    d = haversine_m(lat, lon, plat, plon)
                    if d <= radius_m:
                        found.append((pid, d))
        found.sort(key=lambda x: x[1])
        return found
