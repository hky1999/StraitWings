"""Single Windows front door. Leave the renderer and the model off Tk's event loop."""

import json
import os
import subprocess
import sys
import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Thread
from urllib.parse import urlencode

from tools.browser_preview import game_server

from .session import FROZEN, ROOT, STATE, WORK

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

    def url(self, pilot, routes=False):
        if pilot not in self.servers:
            server = game_server(pilot=pilot)
            Thread(target=server.serve_forever, args=(0.1,), daemon=True).start()
            self.servers[pilot] = server
        args = {"aircraft": registration()}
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


class Launcher:
    def __init__(self):
        import tkinter as tk

        from PIL import Image, ImageTk

        if sys.platform == "win32":
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        root = self.root = tk.Tk()
        root.withdraw()
        root.title("海峡之翼   ·   Strait Wings")
        root.configure(bg=NAVY)
        root.resizable(False, False)
        self.web = WebSessions()
        self.pilot = tk.BooleanVar(value=False)
        self.pending = False
        self.child = None
        self.results = SimpleQueue()
        self.icon = ImageTk.PhotoImage(emblem())
        root.iconphoto(True, self.icon)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        scale = min(max(1, root.winfo_fpixels("1i") / 96), (sw - 48) / 800, (sh - 100) / 462)

        def px(n):
            return round(n * scale)

        def font(size, bold=False, latin=False):
            return (
                "Consolas" if latin else "Microsoft YaHei UI",
                -px(size),
                "bold" if bold else "normal",
            )

        w, h = px(800), px(462)
        root.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(0, (sh - h) // 2 - px(20))}")
        banner = self.banner_canvas = tk.Canvas(root, bg=NAVY, highlightthickness=0)
        banner.place(x=0, y=0, width=w, height=px(246))
        # Fit the game's own screenshot to a HUD-free viewport, leaving space for the title.
        with Image.open(ROOT / "docs/previews/airborne.png") as view:
            width, height = view.size
            crop = (0, int(height * 0.14), width, int(height * 0.793))
            scene = view.resize((px(630), px(246)), Image.Resampling.LANCZOS, box=crop).convert(
                "RGB"
            )
        ramp = Image.new("L", (scene.width, 1))
        ramp.putdata([min(255, max(0, round((x / scale - 12) * 1.53))) for x in range(scene.width)])
        scene = Image.composite(scene, Image.new("RGB", scene.size, NAVY), ramp.resize(scene.size))
        self.banner = ImageTk.PhotoImage(scene)
        banner.create_image(w, 0, anchor="ne", image=self.banner)

        def caption(x, y, text, size, color, latin=False):
            return banner.create_text(
                px(x), px(y), text=text, font=font(size, True, latin), anchor="w", fill=color
            )

        caption(34, 49, "S T R A I T   W I N G S", 14, CYAN, True)
        caption(31, 100, "海峡之翼", 46, WHITE)
        caption(35, 157, "当前座机", 17, WHITE)
        self.reg = caption(35, 193, "", 15, MUTED, True)

        def button(x, text, action, primary=False):
            normal, hover = (CYAN, "#acfff1") if primary else (TILE, "#234d65")
            fg = NAVY if primary else WHITE
            b = tk.Button(
                root,
                text=text,
                command=action,
                cursor="hand2",
                font=font(18, True),
                bg=normal,
                fg=fg,
                activebackground=hover,
                activeforeground=fg,
                relief="flat",
                bd=0,
                highlightthickness=0,
            )
            b.bind("<Enter>", lambda _: b.configure(bg=hover))
            b.bind("<Leave>", lambda _: b.configure(bg=normal))
            b.place(x=px(x), y=px(270), width=px(232), height=px(60))
            return b

        self.fly = button(32, "开始飞行    ↵", lambda: self.native(False), True)
        self.hangar = button(284, "机库选机", lambda: self.native(True))
        self.browser = button(536, "网页飞行", self.open_web)
        for x, text in [
            (32, "桌面训练  ·  按住 W 加油门"),
            (284, "选机后按 F5 起飞"),
            (536, "高崎  /  翔安  /  金门"),
        ]:
            label = tk.Label(root, text=text, fg=MUTED, bg=NAVY, font=font(14))
            label.place(x=px(x), y=px(336), width=px(232), height=px(28))
        tk.Frame(root, bg="#204157").place(x=px(32), y=px(383), width=px(736), height=px(1))
        self.status = tk.Label(root, text="", anchor="w", font=font(14), bg=NAVY, fg=CYAN)
        self.status.place(x=px(32), y=px(400), width=px(502), height=px(40))
        self.toggle = tk.Checkbutton(
            root,
            text="网页航线使用本机 AI",
            font=font(15),
            variable=self.pilot,
            bg=NAVY,
            fg=WHITE,
            cursor="hand2",
            activebackground=NAVY,
            activeforeground=CYAN,
            selectcolor=TILE,
            highlightthickness=0,
            bd=0,
        )
        self.toggle.place(x=px(536), y=px(400), width=px(232), height=px(40))
        root.bind("<Return>", self.enter)
        root.bind("<Escape>", lambda _: self.close())
        root.bind("l", lambda _: self.hangar.invoke())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()
        if "--check-launcher" not in sys.argv:
            root.deiconify()

    def enter(self, event):
        target = event.widget
        if target not in (self.hangar, self.browser, self.toggle):
            target = self.fly
        target.invoke()
        return "break"

    def refresh(self):
        reg_text = registration()[:25]
        self.banner_canvas.itemconfigure(self.reg, text=reg_text)
        if not self.web.servers:
            self.status.configure(text="按 Enter 直接起飞，按 L 打开机库")

    def native(self, hangar):
        if self.child or self.pending:
            return
        cmd = [sys.executable]
        if not FROZEN:
            cmd.append(str(ROOT / "desktop.py"))
        cmd.extend(["--hangar", "--linked"] if hangar else ["--depart"])
        # A one-file child can reuse our extraction while the launcher waits for it.
        try:
            self.child = subprocess.Popen(
                cmd, cwd=WORK, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
        except OSError:
            self.status.configure(text="启动失败，请查看 .local 中的日志")
            return
        self.root.withdraw()
        self.root.after(180, self.watch, hangar)

    def watch(self, hangar):
        result = self.child.poll()
        if result is None:
            self.root.after(180, self.watch, hangar)
            return
        self.child = None
        self.refresh()
        if hangar and result == 42:
            self.native(False)
        if not self.child:
            if result and result != 42:
                self.status.configure(text="启动失败，请查看 .local 中的日志")
            self.root.deiconify()

    def open_web(self):
        if self.pending or self.child:
            return
        if not self.pilot.get():
            self.browse(False, False)
            return
        self.pending = True
        self.status.configure(text="正在连接本机 AI 飞行员，稍候将自动打开航线…")
        for button in (self.fly, self.hangar, self.browser):
            button.configure(state="disabled")
        self.toggle.configure(state="disabled")
        Thread(target=self.connect, daemon=True).start()
        self.root.after(100, self.poll_model)

    def connect(self):
        try:
            ready = start_model()
        except Exception:
            import traceback

            traceback.print_exc()
            ready = False
        self.results.put(ready)

    def poll_model(self):
        try:
            ready = self.results.get_nowait()
        except Empty:
            self.root.after(100, self.poll_model)
            return
        self.pending = False
        for button in (self.fly, self.hangar, self.browser):
            button.configure(state="normal")
        self.toggle.configure(state="normal")
        self.browse(ready, True)

    def browse(self, pilot, routes):
        try:
            url = self.web.url(pilot, routes)
            opened = webbrowser.open(url)
        except (OSError, webbrowser.Error):
            self.status.configure(text="无法启动网页飞行，请检查默认浏览器")
            return
        if opened:
            note = (
                "已连接本机 AI" if pilot else "AI 离线，已切换规则驾驶" if routes else "网页已打开"
            )
            self.status.configure(text=note + "。游玩时请保留此窗口，可最小化。")
        else:
            self.root.clipboard_clear()
            self.root.clipboard_append(url)
            self.status.configure(text="已复制本机地址，请粘贴到浏览器中打开")

    def close(self):
        self.web.close()
        self.root.destroy()

    def check(self):
        """Exercise packaged Tk, the fleet catalogue and both server modes without a browser."""
        try:
            self.root.update_idletasks()
            for enabled in (False, True):
                url = self.web.url(enabled, enabled)
                server = self.web.servers[enabled]
                conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                try:
                    conn.request("GET", "/assets/fleet/catalog.json")
                    response = conn.getresponse()
                    fleet = json.loads(response.read())
                    if response.status != 200 or "B-5487" not in fleet:
                        raise RuntimeError("Invalid browser bundle")
                    print("Launcher", url, "aircraft", len(fleet), flush=True)
                finally:
                    conn.close()
            print("Local model ready", model_ready(), flush=True)
        finally:
            self.close()
