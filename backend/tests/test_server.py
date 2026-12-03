import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))

from engine.demo_network import LINES, STOPS  # noqa: E402
from engine.graph import build_graph  # noqa: E402
from engine.server import make_handler  # noqa: E402


def _serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(build_graph(STOPS, LINES), demo=True))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def test_plan_api_returns_routes_with_paths():
    srv, base = _serve()
    try:
        url = base + "/api/plan?from=40.9906,29.0245&to=41.0370,28.9850&at=08:30"
        data = json.load(urllib.request.urlopen(url))
        assert data["routes"]
        legs = data["routes"][0]["legs"]
        assert all(len(l["path"]) >= 2 for l in legs)
        assert json.load(urllib.request.urlopen(base + "/api/network"))["demo"] is True
        assert urllib.request.urlopen(base + "/").status == 200
    finally:
        srv.shutdown()


def test_plan_api_rejects_bad_input_and_path_traversal():
    srv, base = _serve()
    try:
        for bad in ("/api/plan?from=x&to=y", "/..%2fengine/server.py", "/nope.js",
                    "/api/plan?from=nan,29&to=41,28.98", "/api/plan?from=41,inf&to=41,28.98",
                    "/api/plan?from=95,29&to=41,28.98", "/api/plan?from=41,29,1&to=41,28.98"):
            try:
                urllib.request.urlopen(base + bad)
                raise AssertionError("expected an HTTP error")
            except urllib.error.HTTPError as e:
                assert e.code in (400, 404)
    finally:
        srv.shutdown()
