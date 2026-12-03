"""Mode parameters and routing profiles. Values are starting points to calibrate on real data."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ModeParams:
    board_secs: float       # real seconds lost getting on (walk to platform, fare gates)
    board_penalty: float    # perceived extra cost of boarding, only used to rank routes
    default_headway: float  # seconds, used when a line has no frequency data
    reliability: float      # multiplier on ride time (traffic variance)


MODES: dict[str, ModeParams] = {
    "metro":     ModeParams(60, 120, 300, 1.00),
    "marmaray":  ModeParams(60, 150, 600, 1.00),
    "tram":      ModeParams(45, 120, 360, 1.10),
    "funicular": ModeParams(30, 90, 180, 1.00),
    "metrobus":  ModeParams(45, 150, 120, 1.10),
    "bus":       ModeParams(30, 180, 600, 1.35),
    "ferry":     ModeParams(120, 240, 1800, 1.05),
}

MODE_NAMES_TR = {
    "metro": "Metro", "marmaray": "Marmaray", "tram": "Tramvay", "funicular": "Füniküler",
    "metrobus": "Metrobüs", "bus": "Otobüs", "ferry": "Vapur",
}


@dataclass(frozen=True)
class Profile:
    name: str
    label: str
    time_mult: float = 1.0           # scales ride cost
    transfer_penalty: float = 0.0    # extra cost for every boarding
    walk_mult: float = 1.0           # >1 makes walking feel longer
    require_mode: str | None = None  # route must contain a leg of this mode
    mode_bias: dict[str, float] = field(default_factory=dict)


PROFILES: dict[str, Profile] = {
    "fastest":       Profile("fastest", "En hızlı"),
    "min_transfers": Profile("min_transfers", "En az aktarma", transfer_penalty=900, walk_mult=1.3),
    "scenic_ferry":  Profile("scenic_ferry", "Vapurlu", require_mode="ferry"),
}
