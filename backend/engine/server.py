"""Tiny HTTP server: static map UI + JSON API on top of the routing engine (stdlib only).

    cd backend
    python3 -m engine.server --demo            # then open http://127.0.0.1:8000
    python3 -m engine.server --iett ../data/iett

GET /api/network              rail/ferry lines and stations to draw on the map
GET /api/plan?from=lat,lon&to=lat,lon&at=HH:MM
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .cli import DEFAULT_FERRY, load_network, parse_time
from .itinerary import itinerary_to_dict
from .router import plan

WEB_ROOT = Path(__file__).resolve().parent.parent / "web"
NON_DRAWN_MODES = {"bus"}   # too many lines to draw; they still take part in routing


def network_json(g) -> dict:
    """Stations and line polylines of the non-bus modes."""
    lines, used = {}, set()
    seen: dict[tuple, list] = {}
    for nid, edges in enumerate(g.adj):
        for e in edges:
            if e.kind == "ride" and e.mode not in NON_DRAWN_MODES:
                a, b = g.nodes[nid], g.nodes[e.to]
                seen.setdefault((e.mode, e.line), []).append([[a.lat, a.lon], [b.lat, b.lon]])
                used.add(a.stop_id)
                used.add(b.stop_id)
    for (mode, line), segs in seen.items():
        lines[f"{mode}:{line}"] = {"mode": mode, "line": line, "segments": segs}
    stops = [{"id": sid, "name": g.nodes[nid].name, "lat": g.nodes[nid].lat, "lon": g.nodes[nid].lon}
             for sid, nid in g.stop_node.items() if sid in used]
    return {"lines": list(lines.values()), "stops": stops, "stats": dict(g.stats)}


def make_handler(g, demo: bool = False):
    net_cache = network_json(g)
    net_cache["demo"] = demo

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # keep the console quiet
            pass

        def _json(self, obj, status=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _static(self, rel: str):
            path = (WEB_ROOT / rel.lstrip("/")).resolve()
            if WEB_ROOT.resolve() not in path.parents and path != WEB_ROOT.resolve() or not path.is_file():
                self.send_error(404)
                return
            body = path.read_bytes()
            ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", f"{ctype}; charset=utf-8" if ctype.startswith("text/") or ctype.endswith("javascript") else ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/api/network":
                return self._json(net_cache)
            if url.path == "/api/plan":
                q = parse_qs(url.query)
                try:
                    o = tuple(float(x) for x in q["from"][0].split(","))
                    d = tuple(float(x) for x in q["to"][0].split(","))
                    at = parse_time(q.get("at", [time.strftime("%H:%M")])[0])
                    if len(o) != 2 or len(d) != 2:
                        raise ValueError
                except (KeyError, ValueError):
                    return self._json({"error": "from, to (lat,lon) ve at (HH:MM) gerekli"}, 400)
                t0 = time.time()
                results = plan(g, o, d, at)
                return self._json({"routes": [itinerary_to_dict(r) for r in results],
                                   "compute_ms": int((time.time() - t0) * 1000)})
            return self._static("index.html" if url.path == "/" else url.path)

    return Handler


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="İstanbul rota haritası sunucusu")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--iett")
    ap.add_argument("--ferry", default=str(DEFAULT_FERRY))
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args(argv)
    g = load_network(args)
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(g, demo=args.demo))
    print(f"http://{args.host}:{args.port}  (durdurmak için Ctrl+C)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
