"""Standalone inspection window. Animate the same Blender rig used in flight."""

import subprocess
import sys
import time
from math import cos, radians, sin

from direct.showbase.ShowBase import ShowBase
from panda3d.core import BitMask32, ClockObject, Filename, Vec3, loadPrcFileData
from PIL import Image, ImageDraw

from .airframe import Airframe
from .fleet import AIRLINES, DEFAULT, FLEET, TYPES, repaint_key, select, selected
from .flight import Flight, clamp
from .hud import ICE, MUTED, WHITE, Strip, label, mono
from .light import Daylight
from .session import STATE, WORK, child_env, command
from .window import DesktopWindow

VIEWS = [
    ("全机", (0, 0, 4.25), 59, 12, 66),
    ("侧面", (0, 0, 5.35), 90, 1, 68),
    ("正面", (0, 0, 5), 0, 2, 62),
    ("机鼻", (0, 17.42, 3.12), 58, 5, 8.4),
    ("发动机", (4.76, 5.45, 1.5), 23, 3, 6.8),
    ("机腹", (0, 0, 1.1), 155, -67, 12.3),
    ("机翼", (9, -2, 2.8), 152, 21, 25),
    ("尾翼", (0, -15.3, 6.6), 127, 9, 28),
    ("前轮", (0, 15.74, 1.0), 50, -18, 5.1),
]
SLIDERS = [
    ("襟翼", "flaps", 0, 40),
    ("起落架", "gear", 0, 1),
    ("扰流板", "spoilers", 0, 1),
    ("副翼", "aileron", -1, 1),
    ("升降舵", "elevator", -1, 1),
    ("方向舵", "rudder", -1, 1),
    ("平尾配平", "trim", -4, 6),
    ("风扇转速", "power", 0, 1),
]
INK = "#0b2031"
PANEL = "#163447"
RULE = "#365164"
W, H = 630, 1640


PAGE = 10


def matches(query, series=None, carrier=None):
    def clean(s):
        return "".join(ch for ch in s.upper() if ch.isalnum())

    q = clean(query)
    q = {"7378": "7378MAX", "MAX8": "737MAX8"}.get(q, q)
    return [
        r
        for r, a in FLEET.items()
        if (not series or a["series"] == series)
        and (not carrier or a["paint"] == carrier)
        and any(
            q in clean(str(a.get(k, ""))) or (q == "A320CEO" and a["series"] == "A320")
            for k in (
                "registration",
                "type",
                "series",
                "operator",
                "label",
                "manufacturer",
                "paint",
                "engine",
            )
        )
    ]


class Hangar(DesktopWindow, ShowBase):
    browse = False
    query = ""
    page = 0
    picker = None
    series = None
    carrier = None
    linked = False
    saved = False

    def __init__(self, capture=False, size=None):
        self.configure("Strait Wings  |  Model Studio", size, capture)
        loadPrcFileData("", "audio-library-name null")
        super().__init__()

        self.disableMouse()
        self.camLens.setNearFar(0.032, 74000)
        self.world = self.render.attachNewNode("studio")
        self.world.hide(BitMask32.bit(2))
        self.lighting = Daylight(self)
        self.lighting.sky.setShaderInput("kind", 8.0)
        self.enable_samples()
        self.jet = Airframe(self.render, reg=DEFAULT if capture else selected())
        self.capture = capture
        self.f = Flight(y=0, flaps=0, airborne=True, mesh=self.jet.shape["mesh"])
        self.drag = None
        self.buttons = []
        self.anim = False
        self.elapsed = 0
        self.applied = self.jet.key
        self.ui = self.pixel2d.attachNewNode("inspector UI")
        self.sidebar = Strip(self.ui, "model controls")
        self.title = Strip(self.ui, "title")
        self.hint = Strip(self.ui, "instructions")
        self.cache = None
        self.last_paint = -1
        self.preset(0)
        self.accept("escape", self.escape)
        self.accept("f2", self.toggle_list)
        self.accept("f3", self.open_picker, ["livery"])
        self.accept("f5", self.fly)
        self.accept("backspace", self.type_key, ["backspace"])
        self.accept("page_up", self.turn_page, [-1])
        self.accept("page_down", self.turn_page, [1])
        self.accept("f11", self.resize)
        self.accept("mouse1", self.press, [0])
        self.accept("mouse3", self.press, [1])
        for k in ("mouse1-up", "mouse3-up"):
            self.accept(k, self.release)
        self.accept("wheel_up", self.zoom, [0.88])
        self.accept("wheel_down", self.zoom, [1 / 0.88])
        self.accept("space", self.animate)
        self.accept("tab", self.switch)
        self.accept("enter", self.apply)
        for key in "abcdefghijklmnopqrstuvwxyz0123456789-":
            self.accept(key, self.type_key, [key])
        self.taskMgr.add(self.tick, "inspector")
        self.refresh(0)

    def results(self):
        return matches(self.query, self.series, self.carrier)

    def open_picker(self, kind):
        self.browse = True
        self.picker = kind
        self.drag = None

    def close_picker(self):
        if self.picker == "livery":
            self.browse = False
        self.picker = None

    def filter_by(self, key):
        setattr(self, self.picker, key)
        self.picker = None
        self.page = 0

    def paint_as(self, key):
        self.choose(repaint_key(self.jet.key, key))

    def fly(self):
        if self.capture:
            return
        select(self.jet.key)
        if self.linked:
            raise SystemExit(42)
        subprocess.Popen(
            command("src.game", "--depart"),
            cwd=WORK,
            env=child_env(),
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.userExit()

    def type_key(self, key):
        if self.picker:
            return
        if self.browse:
            self.query = self.query[:-1] if key == "backspace" else (self.query + key.upper())[:18]
            self.page = 0
        elif key == "r":
            self.reset()
        elif key in "123456789":
            self.preset(int(key) - 1)

    def escape(self):
        if self.picker:
            self.close_picker()
        elif self.browse:
            self.toggle_list()
        else:
            self.userExit()

    def toggle_list(self):
        self.browse = not self.browse
        self.picker = None
        self.query = ""
        reg = getattr(self.jet, "key", self.jet.reg).split("@")[0]
        items = self.results()
        self.page = items.index(reg) // PAGE if reg in items else 0
        self.drag = None

    def turn_page(self, delta):
        if self.browse:
            self.page = (self.page + delta) % max(1, (len(self.results()) + PAGE - 1) // PAGE)

    def reset(self):
        self.f = Flight(y=0, flaps=0, airborne=True, mesh=self.jet.shape["mesh"])
        self.anim = False
        self.preset(0)

    def apply(self):
        if self.picker:
            return
        if self.browse:
            items = self.results()[self.page * PAGE :]
            if items:
                self.choose(items[0])
            return
        if not self.capture:
            select(self.jet.key)
        self.applied = self.jet.key
        self.saved = True

    def switch(self):
        regs = list(FLEET)
        reg = regs[(regs.index(self.jet.key.split("@")[0]) + 1) % len(regs)]
        self.choose(reg)

    def choose(self, reg):
        self.browse = False
        self.query = ""
        self.picker = None
        old = self.jet
        self.jet = old.switch(reg)
        self.f.mesh = self.jet.shape["mesh"]
        if self.jet is not old:
            self.preset(self.index)

    def preset(self, index):
        self.index = index
        _, point, self.az, self.el, self.dist = VIEWS[index]
        self.target = Vec3(*point)
        v = self.jet.variant
        if not v and index == 4:
            self.target = Vec3(*self.jet.engine_pos)
        if v:
            a = v.spec
            k = max(a["span"] / 35.79, v.L / 39.47)
            self.dist *= k
            self.target = Vec3(0, 0, v.Z + (0.23 if index == 0 else 0.32) * a["height"] * 0.5)
            if index == 3:
                self.target = Vec3(
                    0, 0.5 * v.L - 1.2 * v.R, v.Z + (0.80 if v.jumbo else 0.21) * v.R
                )
                self.dist = 5.2 * v.R
            elif index == 4:
                self.target = Vec3(*v.engine_pos)
                self.dist = 3.5 * a["diameter"]
            elif index == 5:
                self.target = Vec3(0, -v.L * 0.04, a["clearance"])
                self.dist = 2.51 * a["track"]
            elif index == 6:
                self.target = Vec3(v.S * 0.48, -v.L * 0.05, v.Z)
            elif index == 7:
                self.target = Vec3(0, -0.395 * v.L, a["height"] * 0.52)
            elif index == 8:
                self.target = Vec3(0, v.L * 0.5 - a["nose"], a["clearance"] * 0.69)
                self.dist = 4.7 + 1.52 * a["clearance"]

    def zoom(self, k):
        if self.browse:
            self.turn_page(-1 if k < 1 else 1)
        else:
            self.dist = clamp(self.dist * k, 0.7, 340)

    def animate(self):
        self.anim = not self.anim
        self.elapsed = 0

    def layout(self):
        w, h = max(1, self.win.getXSize()), max(1, self.win.getYSize())
        self.scale = min(h / H, w / 1510)
        self.x0 = w / self.scale - W
        self.ui.setScale(self.scale)
        self.sidebar.node.setX(self.x0)
        self.hint.node.setZ(121 - h / self.scale)
        # Keep the centre of the viewport in the middle of the unobscured region.
        self.camLens.setFov(42)
        self.camLens.setFilmOffset(0.5 * self.camLens.getFilmSize().x * W * self.scale / w, 0)
        return w, h

    def pointer(self):
        if not self.mouseWatcherNode or not self.mouseWatcherNode.hasMouse():
            return None
        p = self.mouseWatcherNode.getMouse()
        return (p.x + 1) * self.win.getXSize() / (2 * self.scale), (
            1 - p.y
        ) * self.win.getYSize() / (2 * self.scale)

    def press(self, pan):
        pos = self.pointer()
        if pos:
            self.begin(*pos, pan)

    def begin(self, x, y, pan=0):
        self.drag = None
        if x < self.x0:
            self.drag = ("pan" if pan else "orbit", x, y)
        elif not pan:
            x -= self.x0
            for a, b, c, d, action in self.buttons:
                if a <= x <= c and b <= y <= d:
                    action()
                    return
            if self.browse:
                return
            for i in range(len(SLIDERS)):
                if abs(y - (772 + i * 89)) <= 43:
                    self.anim = False
                    self.drag = ("slider", i, None)
                    self.slide(i, x)
                    return

    def slide(self, i, x):
        _, key, lo, hi = SLIDERS[i]
        v = clamp((x - 52) / (W - 104), 0, 1)
        if lo < 0 and abs(v + lo / (hi - lo)) < 0.025:
            v = -lo / (hi - lo)
        setattr(self.f, key, lo + v * (hi - lo))

    def move(self, x, y):
        mode, a, b = self.drag
        if mode == "slider":
            self.slide(a, x - self.x0)
            return
        dx = x - a
        dy = y - b
        if mode == "orbit":
            self.az -= dx * 0.14
            self.el = clamp(self.el + dy * 0.125, -89.7, 89.7)
        else:
            q = self.camera.getQuat()
            self.target += (q.getUp() * dy - q.getRight() * dx) * (0.76 * self.dist / (self.x0 + W))
        self.drag = (mode, x, y)

    def release(self):
        self.drag = None

    def clear_filters(self):
        self.page = 0
        self.series = self.carrier = None
        self.query = ""

    def panel(self):
        spec = self.jet.spec
        self.buttons = []

        def btn(x, y, width, height, text, action, on=False):
            d.rounded_rectangle((x, y, x + width, y + height), 11, ICE if on else PANEL)
            label(d, (x + width / 2, y + height / 2), text, 28, INK if on else WHITE, "mm")
            self.buttons.append((x, y, x + width, y + height, action))

        im = Image.new("RGBA", (825, 172))
        d = ImageDraw.Draw(im)
        mono(d, (0, 25), "S T R A I T    W I N G S     /     STUDIO", 24, ICE)
        label(d, (0, 98), "航模查看", 62)
        mono(d, (305, 104), self.jet.reg, 44, MUTED)
        self.title.draw(im, 62, 51)
        im = Image.new("RGBA", (1320, 80))
        d = ImageDraw.Draw(im)
        label(
            d,
            (0, 35),
            (
                "Esc 返回模型    ·    F2 机库    ·    F3 换涂装"
                if self.browse
                else (
                    "已保存这架飞机   ·   F5 进入游戏   ·   1–9 视角"
                    if self.applied == self.jet.key and self.saved
                    else "左键旋转   ·   滚轮缩放   ·   1–9 视角   ·   Enter 保存选机   ·   F5 飞行"
                )
            ),
            27,
        )
        self.hint.draw(im, 62, 0)
        im = Image.new("RGBA", (W, H), INK)
        d = ImageDraw.Draw(im)

        if self.picker:
            paint = self.picker == "livery"
            planes = self.picker == "series"
            label(
                d,
                (46, 65),
                {"series": "筛选机型", "carrier": "筛选航司", "livery": "更换涂装"}[self.picker],
                43,
            )
            btn(445, 32, 139, 70, "返回", self.close_picker)
            label(
                d, (46, 159), "保留机体和当前姿态" if paint else "可同时筛选机型和航司", 27, MUTED
            )
            entries = list(TYPES if planes else AIRLINES)
            if not paint:
                entries.insert(0, None)
            for i, key in enumerate(entries):
                text = (
                    (("A320ceo" if key == "A320" else key) if planes else AIRLINES[key]["operator"])
                    if key
                    else "全部"
                )
                active = key == (spec["paint"] if paint else getattr(self, self.picker))
                x = 45 + (i % 2) * 276
                y = 236 + (i // 2) * 137
                btn(
                    x,
                    y,
                    261,
                    104,
                    "",
                    lambda k=key: (
                        self.paint_as(k) if self.picker == "livery" else self.filter_by(k)
                    ),
                    active,
                )
                label(d, (x + 130, y + 32), text, 26, INK if active else WHITE, "mm")
                if paint:
                    preview = repaint_key(self.jet.key, key)
                    note = "创意试涂" if "@" in preview else preview
                else:
                    count = len(
                        matches(self.query, key, self.carrier)
                        if planes
                        else matches(self.query, self.series, key)
                    )
                    note = f"{count} 架"
                label(d, (x + 130, y + 74), note, 23, INK if active else MUTED, "mm")
            label(
                d,
                (46, 1522),
                "SW 编号仅代表试涂方案" if paint else "先选一个条件，再选另一个",
                27,
                MUTED,
            )
            self.sidebar.draw(im, self.x0, 0)
            return
        if self.browse:
            found = self.results()
            pages = max(1, (len(found) + PAGE - 1) // PAGE)
            mono(d, (46, 59), f"FLEET   /   {len(found):02d} MATCHES", 26, ICE)
            btn(442, 27, 142, 61, "返回", self.toggle_list)
            d.rounded_rectangle((46, 115, 584, 205), 11, PANEL, outline=ICE, width=2)
            mono(d, (69, 160), self.query + "_", 36, ICE)
            label(d, (46, 246), "键入机号或关键词", 26, MUTED)
            btn(432, 219, 152, 54, "清空", self.clear_filters)
            btn(
                46,
                292,
                259,
                84,
                "A320ceo" if self.series == "A320" else self.series or "全部机型",
                lambda: self.open_picker("series"),
                bool(self.series),
            )
            btn(
                324,
                292,
                259,
                84,
                AIRLINES[self.carrier]["operator"] if self.carrier else "全部航司",
                lambda: self.open_picker("carrier"),
                bool(self.carrier),
            )
            for i, r in enumerate(found[self.page * PAGE : (self.page + 1) * PAGE]):
                a = FLEET[r]
                y = 419 + i * 104
                active = r == self.jet.reg
                btn(46, y, 538, 89, "", lambda r=r: self.choose(r), active)
                mono(d, (65, y + 45), r, 35, INK if active else ICE)
                label(d, (257, y + 25), a["type"], 28, INK if active else WHITE)
                label(d, (257, y + 62), a["operator"], 25, INK if active else MUTED)
            if not found:
                label(d, (46, 525), "没有匹配项，试试清空筛选", 29)
            btn(46, 1490, 162, 86, "上一页", lambda: self.turn_page(-1))
            mono(d, (315, 1533), f"{self.page + 1} / {pages}", 32, WHITE, "mm")
            btn(422, 1490, 162, 86, "下一页", lambda: self.turn_page(1))
            self.sidebar.draw(im, self.x0, 0)
            return
        mono(d, (46, 57), "01    /    " + spec["manufacturer"], 26, ICE)
        label(d, (46, 131), spec["type"], 48)
        if spec.get("engine") and not spec.get("custom"):
            mono(d, (565, 131), spec["engine"], 23, ICE, "rm")
        label(d, (47, 200), f"{spec['operator']}   ·   {self.jet.reg}", 32, MUTED)
        if spec.get("custom"):
            label(d, (578, 132), "试涂", 27, ICE, "rm")
        btn(45, 256, 162, 76, "机库 F2", self.toggle_list)
        btn(218, 256, 160, 76, "涂装 F3", lambda: self.open_picker("livery"))
        btn(390, 256, 195, 76, "进入游戏", self.fly, True)
        mono(d, (46, 398), "02    /    CAMERA", 26, ICE)
        for i, (text, *_) in enumerate(VIEWS):
            btn(
                46 + 183 * (i % 3),
                445 + 80 * (i // 3),
                170,
                66,
                text,
                lambda k=i: self.preset(k),
                self.index == i,
            )
        mono(d, (46, 713), "03    /    RIG", 26, ICE)
        for i, (name, key, lo, hi) in enumerate(SLIDERS):
            y = 757 + i * 89
            value = getattr(self.f, key)
            txt = f"{value:.1f}°" if key in ("flaps", "trim") else f"{value:.0%}"
            if key == "gear":
                txt = ("放下  " if value == 1 else "收上  " if value == 0 else "行程  ") + txt
            label(d, (50, y), name, 28)
            label(d, (W - 50, y), txt, 28, ICE, "rm")
            x = 52 + (W - 104) * (value - lo) / (hi - lo)
            x0 = 52 + (W - 104) * (-lo) / (hi - lo)
            y += 34
            d.line((52, y, W - 52, y), RULE, 7)
            if lo < 0:
                d.line((x0, y - 9, x0, y + 9), MUTED, 3)
            d.line((x0, y, x, y), ICE, 7)
            d.ellipse((x - 12, y - 12, x + 12, y + 12), WHITE)
        btn(46, 1490, 344, 86, "停止联动" if self.anim else "播放收放动画", self.animate, True)
        btn(406, 1490, 178, 86, "复位", self.reset)
        self.sidebar.draw(im, self.x0, 0)

    def studio_shadows(self):
        a = self.jet.spec
        v = self.jet.variant
        four = a["engines"] == 4
        self.lighting.sky.setShaderInput(
            "studioGear",
            a["track"] * 0.5,
            v.L / 2 - v.landing.main_d if v else -0.025,
            a["length"] * 0.5 - a["nose"],
            float(self.f.gear),
        )
        self.lighting.sky.setShaderInput(
            "studioBody",
            a["length"] / 39.47,
            1.0 + (a["axles"] - 1) * 0.76,
            v.landing.body[1] * 0.5 if four else 0.0,
            v.L / 2 - v.landing.main_d - v.landing.body[0] if four else 0.0,
        )

    def refresh(self, dt):
        w, h = self.layout()
        self.elapsed += dt
        if self.anim:
            t = 0.5 - 0.5 * cos(self.elapsed * 0.86)
            self.f.gear = 1 - t
            self.f.flaps = 40 * t
            self.f.spoilers = t
            self.f.aileron = 0.6 * sin(self.elapsed * 1.72)
        self.jet.update(self.f, dt if self.f.power > 0.001 else 0)
        a, b = radians(self.az), radians(self.el)
        radius = self.dist * max(w / (w - W * self.scale), w / (2 * h))
        self.camera.setPos(self.target + Vec3(sin(a) * cos(b), cos(a) * cos(b), sin(b)) * radius)
        self.camera.lookAt(self.target)
        self.studio_shadows()
        self.lighting.update(Vec3(0, 0, 4), self.camera.getPos(), self.elapsed)
        key = (
            w,
            h,
            self.jet.key,
            self.series,
            self.carrier,
            self.picker,
            self.applied,
            self.saved,
            self.browse,
            self.query,
            self.page,
            self.index,
            self.anim,
            *(round(getattr(self.f, v[1]), 3) for v in SLIDERS),
        )
        now = time.monotonic()
        if self.cache != key and (self.capture or now - self.last_paint > 0.034):
            self.panel()
            self.layout()
            self.cache = key
            self.last_paint = now

    def destroy(self):
        self.taskMgr.remove("inspector")
        super().destroy()

    def tick(self, task):
        if self.win.getProperties().getMinimized():
            time.sleep(0.05)
            return task.cont
        if self.drag:
            pos = self.pointer()
            if pos:
                self.move(*pos)
        self.refresh(min(0.1, ClockObject.getGlobalClock().getDt()))
        return task.cont

    def snapshot(self, name):
        STATE.mkdir(exist_ok=True)
        self.refresh(0)
        for _ in range(4):
            self.graphicsEngine.renderFrame()
        target = STATE / (name + ".png")
        if not self.win.saveScreenshot(Filename.fromOsSpecific(str(target))):
            raise OSError(target)


def main(capture=False, size=None):
    g = Hangar(capture, size)
    if not capture:
        g.linked = "--linked" in sys.argv
        g.run()
    else:
        g.snapshot("studio")
        g.preset(3)
        g.snapshot("windshield")
        g.az = 29
        g.el = 0
        g.snapshot("quarter")
        g.preset(4)
        g.snapshot("engine")
        g.preset(5)
        g.f.gear = 0
        g.snapshot("wells")
        g.f.gear = 1
        g.snapshot("main-gear")
        g.f.gear = 0
        g.preset(8)
        g.snapshot("nosegear")
        g.f.gear = 1
        g.snapshot("nose-gear-down")
        g.switch()
        g.preset(1)
        g.f.gear = 1
        g.f.flaps = 30
        g.snapshot("southern")
        g.preset(3)
        g.snapshot("southern-nose")
        g.choose("A6-EOQ")
        g.preset(0)
        g.toggle_list()
        g.snapshot("fleet")
        g.destroy()


if __name__ == "__main__":
    main()
