"""Open the static game on loopback. No external Python packages required."""

import argparse
import json
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from re import fullmatch
from threading import BoundedSemaphore


class GameServer(ThreadingHTTPServer):
    # WebView opens many module and texture connections on entering a route.
    request_queue_size = 64


class GameHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".mjs": "text/javascript",
        ".glb": "model/gltf-binary",
    }

    def send_response(self, code, message=None):
        super().send_response(code, message)
        # Only content-addressed paint can be reused across aircraft changes.
        if code == 200 and fullmatch(r"/assets/(?:fleet|airshow)/[0-9a-f]{24}\.webp", self.path):
            self.send_header("Cache-Control", "private, max-age=86400, immutable")

    def do_POST(self):
        port = self.server.server_port
        host = f"127.0.0.1:{port}"
        if (
            not self.server.with_pilot
            or self.headers.get("Host") != host
            or self.headers.get("Origin") != "http://" + host
            or self.headers.get("X-Strait-Wings") != "route"
            or self.headers.get("Content-Length", "0") != "0"
        ):
            self.send_error(403)
            return
        hint = PROMPTS.get(self.path)
        if not hint:
            self.send_error(404)
            return
        if not BUSY.acquire(blocking=False):
            self.send_error(429)
            return
        try:
            from src.pilot import decide

            result = {"key": decide(hint, route=True)}
        except (OSError, ValueError, KeyError, TypeError, IndexError, ImportError):
            result = {"key": None}
        finally:
            BUSY.release()
        payload = json.dumps(result).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(payload)
        except ConnectionError:
            pass


BUSY = BoundedSemaphore(1)
PROMPTS = {
    "/pilot/roll": "按住 W 加油门至 100%    ·    145 KT 抬轮",
    "/pilot/up": "G  收起落架    ·    爬升至 500 FT",
    "/pilot/slow": "S  收油门减速    ·    准备进近",
    "/pilot/flap": "F  放下襟翼    ·    进入着陆构型",
    "/pilot/down": "G  放下起落架    ·    对正跑道",
}


def game_server(port=0, *, pilot=False):
    root = Path(__file__).resolve().parents[1] / "web"
    handler = partial(GameHandler, directory=str(root))
    server = GameServer(("127.0.0.1", port), handler)
    server.with_pilot = pilot
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument(
        "--pilot", action="store_true", help="Offer local Game2Player assist on the route screen"
    )
    args = parser.parse_args()
    with game_server(args.port, pilot=args.pilot) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        if args.pilot:
            url += "?pilot=local"
        print("Strait Wings - ZSAM", url, "(Ctrl+C to stop)", flush=True)
        if not args.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
