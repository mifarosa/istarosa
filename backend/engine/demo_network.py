"""ILLUSTRATIVE demo network for trying the engine without real data.

Rail/tram/funicular stations, coordinates (approximate) and travel times below are made up
for demonstration; they are NOT official data. Ferry legs come from the real timetable seed.
Replace with the real adapters (IETT GTFS, Metro Istanbul API) as soon as that data is in.
"""
from __future__ import annotations

from .graph import LineSpec, StopSpec

_S = [  # id, name, lat, lon
    ("m2:yenikapi", "Yenikapı (M2)", 41.0056, 28.9513),
    ("m2:vezneciler", "Vezneciler", 41.0115, 28.9607),
    ("m2:halic", "Haliç", 41.0233, 28.9677),
    ("m2:sishane", "Şişhane", 41.0287, 28.9738),
    ("m2:taksim", "Taksim (M2)", 41.0370, 28.9850),
    ("m4:kadikoy", "Kadıköy (M4)", 40.9906, 29.0245),
    ("m4:ayrilik", "Ayrılık Çeşmesi (M4)", 40.9940, 29.0390),
    ("mr:ayrilik", "Ayrılık Çeşmesi (Marmaray)", 40.9942, 29.0393),
    ("mr:uskudar", "Üsküdar (Marmaray)", 41.0253, 29.0147),
    ("mr:sirkeci", "Sirkeci (Marmaray)", 41.0146, 28.9770),
    ("mr:yenikapi", "Yenikapı (Marmaray)", 41.0044, 28.9515),
    ("t1:eminonu", "Eminönü (T1)", 41.0173, 28.9718),
    ("t1:karakoy", "Karaköy (T1)", 41.0226, 28.9771),
    ("t1:kabatas", "Kabataş (T1)", 41.0335, 28.9920),
    ("f1:kabatas", "Kabataş (F1)", 41.0336, 28.9924),
    ("f1:taksim", "Taksim (F1)", 41.0365, 28.9855),
]

STOPS = [StopSpec(*row) for row in _S]

LINES = [
    LineSpec("M2", "M2", "metro", ["m2:yenikapi", "m2:vezneciler", "m2:halic", "m2:sishane", "m2:taksim"],
             [180, 120, 120, 120], 300, both_directions=True),
    LineSpec("M4", "M4", "metro", ["m4:kadikoy", "m4:ayrilik"], [240], 240, both_directions=True),
    LineSpec("MR", "Marmaray", "marmaray", ["mr:ayrilik", "mr:uskudar", "mr:sirkeci", "mr:yenikapi"],
             [330, 240, 180], 600, both_directions=True),
    LineSpec("T1", "T1", "tram", ["t1:eminonu", "t1:karakoy", "t1:kabatas"], [150, 240], 300, both_directions=True),
    LineSpec("F1", "F1", "funicular", ["f1:kabatas", "f1:taksim"], [120], 180, both_directions=True),
]
