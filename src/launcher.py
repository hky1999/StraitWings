"""In-window route service and optional asynchronous local pilot startup."""

import json
import os
import subprocess
import sys
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from queue import SimpleQueue
from threading import Thread
from urllib.parse import urlencode

from tools.browser_preview import game_server

from .session import STATE

NAVY, TILE, WHITE, CYAN, MUTED = "#091d2e", "#16364a", "#f6fcff", "#80efe0", "#abc5d6"


def model_ready():
    conn = HTTPConnection("127.0.0.1", 18157, timeout=1.5)
    try:
        conn.request("GET", "/v1/models")
        response = conn.getresponse()
        if response.status != 200:
            return False
        return any(
            row["id"] == "game2player-4b" for row in json.loads(response.read(65536))["data"]
        )
    except (OSError, HTTPException, KeyError, TypeError, ValueError):
        return False
    finally:
        conn.close()


def start_model():
    if model_ready():
        return True
    # Never execute files discovered next to an arbitrary downloaded copy of the EXE.
    # The optional lab is external to the bundle. Only use a configured workspace.
    lab = Path(os.environ.get("STRAITWINGS_HOME", r"D:\Workspace\StraitWings"))
    python = lab / ".venv/Scripts/python.exe"
    service = lab / ".local/pilot-lab/serve.py"
    if not (lab.is_absolute() and python.is_file() and service.is_file()):
        return False
    try:
        startup = subprocess.run(
            [str(python), "-I", "-B", str(service), "start"],
            cwd=service.parent,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdin=subprocess.DEVNULL,
            stdout=sys.stderr,
            stderr=sys.stderr,
            timeout=90,
        )
        return startup.returncode == 0 and model_ready()
    except (OSError, subprocess.TimeoutExpired):
        return False


def registration():
    try:
        value = (STATE / "aircraft.txt").read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return "B-5487"
    return value or "B-5487"


class WebSessions:
    """Use separate loopback origins for assisted and unassisted browser tabs."""

    def __init__(self):
        self.servers = {}

    def url(self, pilot, routes=False, aircraft=None):
        if pilot not in self.servers:
            server = game_server(pilot=pilot)
            Thread(target=server.serve_forever, args=(0.1,), daemon=True).start()
            self.servers[pilot] = server
        args = {"aircraft": aircraft or registration()}
        if pilot:
            args["pilot"] = "local"
        if routes:
            args["start"] = "routes"
        return f"http://127.0.0.1:{self.servers[pilot].server_port}/?{urlencode(args)}"

    def close(self):
        for server in self.servers.values():
            server.shutdown()
            server.server_close()
        self.servers.clear()


def emblem():
    """A swept wing in the same colours as the in-game title."""
    from PIL import Image, ImageDraw

    image = Image.new("RGBA", (256, 256))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((4, 4, 251, 251), radius=58, fill=NAVY)
    pen.polygon([(34, 65), (229, 65), (35, 145)], fill=CYAN)
    pen.polygon([(35, 164), (165, 117), (100, 182), (35, 199)], fill=WHITE)
    return image


class Routes:
    """WebGL missions are displayed inside the game's existing client area."""

    def __init__(self, game):
        self.game = game
        self.sessions = WebSessions()
        self.panel = None
        self.active = False
        self.pending = False
        self.results = SimpleQueue()
        self.status = ""
        self.serial = 0
        self.destination = None

    def start(self, assisted=False, destination=None):
        if destination is not None and (not assisted or destination not in ("xiang", "kinmen")):
            raise ValueError("Unknown assisted destination")
        if self.active or self.pending:
            return
        self.destination = destination
        if assisted:
            self.pending = True
            self.status = "正在连接本机 AI，按 Esc 取消"
            request = self.serial
            Thread(target=lambda: self.results.put((request, start_model())), daemon=True).start()
        else:
            self.open(False, False)

    def open(self, assisted, routes):
        from .embedded import RouteView

        try:
            if not self.panel:
                self.panel = RouteView(self.game.win.getWindowHandle().getIntHandle())
            plane = self.game.jet.key.split("@")[0]
            url = self.sessions.url(assisted, routes, plane).replace("/?", "/desktop.html?")
            if routes and self.destination:
                url += "&destination=" + self.destination
            if routes and not assisted:
                url += "&offline=1"
            self.panel.navigate(url)
            self.active = True
            self.status = "正在加载厦门航线…"
            self.game.inputs.ignoreAll()
            self.game.draw_background(False)
        except Exception as e:
            self.failed(e)

    def failed(self, error):
        print("Embedded routes:", repr(error), file=sys.stderr, flush=True)
        self.leave()
        if self.panel:
            self.panel.close()
            self.panel = None
        self.status = "航线加载失败，请检查 WebView2 运行时"

    def tick(self):
        if not self.results.empty():
            serial, ok = self.results.get_nowait()
            if serial == self.serial and self.pending:
                self.pending = False
                self.open(ok, True)
        if self.panel:
            try:
                if self.panel.back:
                    reg = self.panel.aircraft
                    self.leave()
                    if reg and reg != self.game.jet.key.split("@")[0]:
                        from .airshow import MILITARY
                        from .fleet import FLEET, select

                        if reg in FLEET or reg in MILITARY:
                            self.game.change_aircraft(reg)
                            if not self.game.capture:
                                select(reg)
                self.panel.update(self.game.win.getXSize(), self.game.win.getYSize())
            except Exception as e:
                self.failed(e)
        return self.active

    def leave(self):
        self.serial += 1
        self.destination = None
        self.status = ""
        self.pending = False
        if self.active:
            self.active = False
            self.game.draw_background(True)
            self.game.bind_flight()
            self.panel.hide()
            self.game.hud.cache = None

    def close(self):
        if self.panel:
            self.panel.close()
        self.sessions.close()
