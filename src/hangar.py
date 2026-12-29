"""One inspection scene shared by the desktop game and offline render tools."""

import time
from math import cos, radians, sin

from direct.showbase.DirectObject import DirectObject
from direct.showbase.ShowBase import ShowBase
from panda3d.core import BitMask32, ClockObject, Filename, Vec3, loadPrcFileData
from PIL import Image, ImageDraw

from .airframe import Airframe
from .airshow import AIRSHOW, MILITARY, UNITS, find, options
from .fleet import AIRLINES, DEFAULT, FLEET, TYPES, repaint_key, select, selected
from .flight import Flight, clamp, flap_settings
from .hud import ICE, MUTED, WHITE, Strip, label, mono
from .light import Daylight
from .session import STATE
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
SLIDER_STEP = 79
SLIDERS = [
    ("襟翼", "flaps", 0, 40),
    ("起落架", "gear", 0, 1),
    ("扰流板", "spoilers", 0, 1),
    ("副翼", "aileron", -1, 1),
    ("升降舵", "elevator", -1, 1),
    ("方向舵", "rudder", -1, 1),
    ("平尾配平", "trim", -4, 6),
    ("风扇转速", "power", 0, 1),
    ("反推装置", "reverse", 0, 1),
]
INK = "#0b2031"
PANEL = "#163447"
RULE = "#365164"
W, H = 630, 1640


PAGE = 10
VISIBLE = 7
DROP_TOP = 394
ROW = 95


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


class Inspection:
    host = None
    airshow = False
    cursor = 0
    offset = 0
    hover = None
    browse = False
    query = ""
    page = 0
    picker = None
    series = None
    carrier = None
    saved = False

    def setup(self, capture):
        self.capture = capture
        self.airshow = self.jet.military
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
        self.accept("f4", self.section)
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
        self.accept("arrow_up", self.step_choice, [-1])
        self.accept("arrow_down", self.step_choice, [1])
        self.accept("home", self.step_choice, [-100])
        self.accept("end", self.step_choice, [100])
        for key in "abcdefghijklmnopqrstuvwxyz0123456789-":
            self.accept(key, self.type_key, [key])
        self.refresh(0)

    def section(self, military=None):
        self.airshow = not self.airshow if military is None else military
        self.clear_filters()
        self.close_picker()
        if self.airshow != self.jet.military:
            fallback = "054" if self.airshow else DEFAULT
            previous = self.applied if (self.applied in MILITARY) == self.airshow else fallback
            self.choose(previous)
            self.reset()
        self.browse = True
        self.last_paint = -1

    def results(self):
        return (find if self.airshow else matches)(self.query, self.series, self.carrier)

    def choices(self):
        if self.airshow:
            return [None, *list(AIRSHOW if self.picker == "series" else UNITS)]
        if self.picker == "livery":
            return list(AIRLINES)
        return [None, *list(TYPES if self.picker == "series" else AIRLINES)]

    def open_picker(self, kind):
        if kind == "livery" and (self.airshow or self.jet.military):
            if not self.browse and self.jet.military:
                keys = options(self.jet.key)
                self.choose(keys[(keys.index(self.jet.key) + 1) % len(keys)])
            return
        if kind == self.picker:
            self.close_picker()
            return
        self.browse = True
        self.picker = kind
        keys = self.choices()
        value = self.jet.spec["paint"] if kind == "livery" else getattr(self, kind)
        self.cursor = keys.index(value)
        self.offset = clamp(self.cursor - VISIBLE // 2, 0, len(keys) - VISIBLE)
        self.hover = None
        self.drag = None

    def step_choice(self, delta):
        if not self.picker:
            return
        self.cursor = clamp(self.cursor + delta, 0, len(self.choices()) - 1)
        self.offset = clamp(self.offset, self.cursor - VISIBLE + 1, self.cursor)
        self.hover = None

    def pick(self, index):
        key = self.choices()[index]
        if self.picker == "livery":
            self.paint_as(key)
        else:
            self.filter_by(key)
        self.drag = None

    def scrollbar(self):
        count = len(self.choices())
        height = ROW * VISIBLE
        thumb = round(height * VISIBLE / count)
        top = DROP_TOP + round((height - thumb) * self.offset / max(1, count - VISIBLE))
        return top, thumb

    def close_picker(self):
        if self.picker == "livery":
            self.browse = False
        self.picker = None
        self.drag = None

    def filter_by(self, key):
        setattr(self, self.picker, key)
        self.picker = None
        self.page = 0

    def paint_as(self, key):
        self.choose(repaint_key(self.jet.key, key))

    def fly(self):
        if self.picker:
            self.close_picker()
            return
        if self.browse:
            self.apply()
            if self.browse:
                return
        if self.host:
            self.host.leave_hangar(True)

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
            if self.host:
                self.host.leave_hangar(False)
            else:
                self.userExit()

    def toggle_list(self):
        self.last_paint = -1
        self.browse = not self.browse
        if self.airshow != getattr(self.jet, "military", False):
            self.airshow = self.jet.military
            self.clear_filters()
        self.picker = None
        self.query = ""
        reg = getattr(self.jet, "key", self.jet.reg).split("@")[0]
        items = self.results()
        self.page = items.index(reg) // PAGE if reg in items else 0
        self.drag = None

    def turn_page(self, delta):
        if self.picker:
            self.step_choice(delta * VISIBLE)
        elif self.browse:
            self.page = (self.page + delta) % max(1, (len(self.results()) + PAGE - 1) // PAGE)

    def reset(self):
        self.f = Flight(y=0, flaps=0, airborne=True, mesh=self.jet.shape["mesh"])
        self.anim = False
        self.preset(0)

    def apply(self):
        if self.picker:
            self.pick(self.hover if self.hover is not None else self.cursor)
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
        regs = list(MILITARY if self.airshow else FLEET)
        key = self.jet.key.split("@")[0]
        reg = regs[(regs.index(key) + 1) % len(regs)] if key in regs else regs[0]
        self.choose(reg)

    def choose(self, reg):
        self.browse = False
        self.query = ""
        self.picker = None
        old = self.jet
        if self.airshow != (reg in MILITARY):
            self.clear_filters()
        self.airshow = reg in MILITARY
        self.jet = old.switch(reg)
        self.f.flex = 0
        self.f.mesh = self.jet.shape["mesh"]
        self.f.flaps = min(self.f.flaps, flap_settings(self.f.mesh)[-1])
        if self.jet is not old:
            self.preset(self.index)

    def preset(self, index):
        self.index = index
        _, point, self.az, self.el, self.dist = VIEWS[index]
        self.target = Vec3(*point)
        v = self.jet.variant
        if self.jet.military:
            m = self.jet.rig
            a = m.spec
            scale = max(m.L / 39.47, a["span"] / 35.79)
            self.dist *= scale
            self.target = Vec3(0, 0, m.Z + a["height"] * 0.055)
            if index == 3:
                self.target = Vec3(0, m.y(sum(a["canopy"]) * 0.5), m.Z + 0.56 * m.R)
                self.dist = 0.40 * m.L
            elif index == 4:
                self.target = Vec3(*m.engine_pos)
                self.dist = 4.7 * a["diameter"]
            elif index == 5:
                self.target = Vec3(0, -0.05 * m.L, m.Z - 0.52)
                self.dist = 2.3 * a["track"]
            elif index == 6:
                self.target = Vec3(0.46 * m.S, -0.074 * m.L, m.Z)
            elif index == 7:
                self.target = Vec3(0, -0.323 * m.L, 0.61 * a["height"])
            elif index == 8:
                self.target = Vec3(0, m.L * 0.5 - a["nose"], m.Z * 0.36)
                self.dist = 2.22 * m.Z
            return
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
        if self.picker:
            step = -1 if k < 1 else 1
            self.offset = clamp(self.offset + step, 0, len(self.choices()) - VISIBLE)
            self.cursor = clamp(self.cursor, self.offset, self.offset + VISIBLE - 1)
            self.hover = None
        elif self.browse:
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
        if self.host and not pan and not self.picker:
            if 62 <= x <= 380 and 207 <= y <= 279:
                self.host.leave_hangar(False)
                return
            if not self.browse:
                if 400 <= x <= 844 and 207 <= y <= 279:
                    self.fly()
                    return
                if 62 <= x <= 380 and 297 <= y <= 369:
                    self.apply()
                    self.host.leave_hangar(False)
                    self.host.home()
                    return
                if 400 <= x <= 844 and 297 <= y <= 369:
                    self.toggle_list()
                    return
        if self.picker:
            u = x - self.x0
            if 46 <= u <= 584 and DROP_TOP <= y < DROP_TOP + ROW * VISIBLE:
                if u >= 533:
                    top, thumb = self.scrollbar()
                    self.drag = ("scroll", y - top if top <= y <= top + thumb else thumb / 2, 0)
                    self.move(x, y)
                else:
                    self.pick(self.offset + int((y - DROP_TOP) // ROW))
                return
            if self.picker != "livery" and 292 <= y <= 376 and 46 <= u <= 584:
                self.open_picker("series" if u < 315 else "carrier")
            else:
                self.close_picker()
            return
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
                if abs(y - (772 + i * SLIDER_STEP)) <= SLIDER_STEP // 2:
                    self.anim = False
                    self.drag = ("slider", i, None)
                    self.slide(i, x)
                    return

    def slide(self, i, x):
        _, key, lo, hi = SLIDERS[i]
        if self.f.mesh in AIRSHOW and key == "reverse":
            key = "flex"
        if key == "flaps":
            hi = flap_settings(self.f.mesh)[-1]
        v = clamp((x - 52) / (W - 104), 0, 1)
        if lo < 0 and abs(v + lo / (hi - lo)) < 0.025:
            v = -lo / (hi - lo)
        setattr(self.f, key, lo + v * (hi - lo))

    def move(self, x, y):
        mode, a, b = self.drag
        if mode == "scroll":
            if self.picker:
                _, thumb = self.scrollbar()
                last = len(self.choices()) - VISIBLE
                self.offset = clamp(
                    round(last * (y - a - DROP_TOP) / max(1, VISIBLE * ROW - thumb)), 0, last
                )
                self.cursor = clamp(self.cursor, self.offset, self.offset + VISIBLE - 1)
                self.hover = None
            return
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

        im = Image.new("RGBA", (825, 324))
        d = ImageDraw.Draw(im)
        mono(d, (0, 25), "S T R A I T    W I N G S     /     STUDIO", 24, ICE)
        label(
            d,
            (0, 98),
            ("军机机库" if self.airshow else "民航机库") if self.browse else "航模查看",
            62,
        )
        mono(d, (305, 104), self.jet.reg, 44, MUTED)
        if self.host:
            d.rounded_rectangle((0, 156, 318, 228), 11, fill=PANEL, outline=RULE, width=2)
            label(
                d, (159, 189), "‹   返回主菜单" if self.host.menu else "‹   返回飞行", 30, ICE, "mm"
            )
            if not self.browse:
                d.rounded_rectangle((338, 156, 782, 228), 11, fill=ICE)
                label(d, (560, 191), f"驾驶 {self.jet.reg} 起飞", 32, INK, "mm")
                d.rounded_rectangle((0, 246, 318, 318), 11, fill=PANEL, outline=RULE, width=2)
                label(d, (159, 282), "选用并回主菜单", 30, WHITE, "mm")
                d.rounded_rectangle((338, 246, 782, 318), 11, fill=PANEL, outline=RULE, width=2)
                label(d, (560, 282), "重新选机   F2", 30, WHITE, "mm")
        self.title.draw(im, 62, 51)
        im = Image.new("RGBA", (1320, 80))
        d = ImageDraw.Draw(im)
        label(
            d,
            (0, 35),
            (
                (
                    "按机型或队伍筛选   ·   F4 切换机库   ·   F5 起飞"
                    if self.airshow
                    else "在右侧筛选机型和航司，点击机号，再点「驾驶」即可起飞"
                )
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

        if self.browse:
            found = self.results()
            pages = max(1, (len(found) + PAGE - 1) // PAGE)
            btn(46, 27, 176, 61, "民航机库", lambda: self.section(False), not self.airshow)
            btn(236, 27, 180, 61, "军机机库", lambda: self.section(True), self.airshow)
            btn(442, 27, 142, 61, "返回", self.toggle_list)
            d.rounded_rectangle((46, 115, 584, 205), 11, PANEL, outline=ICE, width=2)
            mono(d, (69, 160), self.query + "_", 36, ICE)
            label(d, (46, 246), f"输入机号或机型    ·    {len(found)} 架", 26, MUTED)
            btn(432, 219, 152, 54, "清空", self.clear_filters)
            btn(
                46,
                292,
                259,
                84,
                ("A320ceo" if self.series == "A320" else self.series or "全部机型") + "   ",
                lambda: self.open_picker("series"),
                bool(self.series),
            )
            btn(
                324,
                292,
                259,
                84,
                (
                    (UNITS[self.carrier][0] if self.carrier else "全部队伍")
                    if self.airshow
                    else (AIRLINES[self.carrier]["operator"] if self.carrier else "全部航司")
                )
                + "   ",
                lambda: self.open_picker("carrier"),
                bool(self.carrier),
            )
            if self.picker == "livery":
                d.rectangle((0, 0, W, H), INK)
                label(d, (46, 86), "更换涂装", 47)
                label(d, (46, 167), "保留机体与姿态，SW 表示试涂", 27, MUTED)
                btn(46, 292, 538, 84, spec["operator"], self.close_picker, True)
            else:
                for x, chosen, kind in (
                    (278, self.series, "series"),
                    (558, self.carrier, "carrier"),
                ):
                    color = INK if chosen else ICE
                    j = -1 if self.picker == kind else 1
                    d.line([(x - 9, 334 - j * 5), (x, 334 + j * 5), (x + 9, 334 - j * 5)], color, 4)
            if self.picker:
                self.draw_dropdown(d)
                self.sidebar.draw(im, self.x0, 0)
                return
            for i, r in enumerate(found[self.page * PAGE : (self.page + 1) * PAGE]):
                a = (MILITARY if self.airshow else FLEET)[r]
                y = 419 + i * 104
                active = r == self.jet.key
                btn(46, y, 538, 89, "", lambda r=r: self.choose(r), active)
                mono(
                    d,
                    (65, y + 45),
                    a["number"] or "—" if self.airshow else r,
                    31 if len(r) > 6 else 35,
                    INK if active else ICE,
                )
                label(d, (257, y + 25), a.get("display", a["type"]), 28, INK if active else WHITE)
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
        btn(45, 256, 162, 76, "选机 F2", self.toggle_list)
        if self.airshow and len(options(self.jet.key)) == 1:
            btn(218, 256, 160, 76, "民航 F4", self.section)
        else:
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
            y = 757 + i * SLIDER_STEP
            if self.f.mesh in AIRSHOW and key == "reverse":
                name, key = "翼尖挠度", "flex"
            if key == "flaps":
                hi = flap_settings(self.f.mesh)[-1]
            value = getattr(self.f, key)
            txt = f"{value:.1f}°" if key in ("flaps", "trim") else f"{value:.0%}"
            if key == "flex":
                txt = f"{value:.2f} m"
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

    def draw_dropdown(self, d):
        entries = self.choices()
        paint = self.picker == "livery"
        planes = self.picker == "series"
        current = self.jet.spec["paint"] if paint else getattr(self, self.picker)
        active = self.cursor if self.hover is None else self.hover
        bottom = DROP_TOP + VISIBLE * ROW
        d.rounded_rectangle(
            (45, DROP_TOP - 4, 585, bottom + 4), 14, fill=PANEL, outline=RULE, width=2
        )
        for row, key in enumerate(entries[self.offset : self.offset + VISIBLE]):
            i = row + self.offset
            y = DROP_TOP + row * ROW
            if i == active:
                d.rounded_rectangle((51, y + 4, 533, y + ROW - 4), 9, fill="#245367")
            text = (
                (
                    ("A320ceo" if key == "A320" else key)
                    if planes
                    else (UNITS[key][0] if self.airshow else AIRLINES[key]["operator"])
                )
                if key
                else ("全部机型" if planes else "全部队伍" if self.airshow else "全部航司")
            )
            if paint:
                code = repaint_key(self.jet.key, key)
                note = "创意试涂" if "@" in code else code
            else:
                search = find if self.airshow else matches
                count = len(
                    search(self.query, key, self.carrier)
                    if planes
                    else search(self.query, self.series, key)
                )
                note = f"{count} 架"
            if key == current:
                d.line([(66, y + 46), (75, y + 55), (91, y + 36)], ICE, 4)
            label(d, (110, y + 46), text, 32, ICE if current == key else WHITE)
            label(d, (505, y + 46), note, 26, MUTED, "rm")
        y, h = self.scrollbar()
        d.rounded_rectangle((546, DROP_TOP, 567, bottom), 10, INK)
        d.rounded_rectangle((546, y, 567, y + h), 10, ICE)
        label(d, (46, bottom + 70), "滚轮滑动    ↑ ↓ 选择    Enter 确认", 27, MUTED)
        label(d, (46, bottom + 124), "Esc 收起", 26, MUTED)

    def studio_shadows(self):
        a = self.jet.spec
        v = self.jet.variant
        four = a["engines"] == 4 and not self.jet.military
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
            self.f.flaps = flap_settings(self.f.mesh)[-1] * t
            self.f.spoilers = t
            self.f.reverse = t
            self.f.aileron = 0.6 * sin(self.elapsed * 1.72)
        self.f.airborne = self.f.gear < 0.99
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
            self.airshow,
            self.series,
            self.carrier,
            self.picker,
            self.offset,
            self.cursor,
            self.hover,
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

    def tick(self, task):
        if not self.capture and self.win.getProperties().getMinimized():
            time.sleep(0.05)
            return task.cont
        if self.picker and not self.drag:
            pos = self.pointer()
            if pos != getattr(self, "pointer_last", None):
                self.pointer_last = pos
                self.hover = None
                if (
                    pos
                    and 46 <= pos[0] - self.x0 <= 532
                    and DROP_TOP <= pos[1] < DROP_TOP + VISIBLE * ROW
                ):
                    self.hover = self.offset + int((pos[1] - DROP_TOP) // ROW)
        if self.drag:
            pos = self.pointer()
            if pos:
                self.move(*pos)
        self.refresh(min(0.1, ClockObject.getGlobalClock().getDt()))
        return task.cont

    def snapshot(self, name):
        STATE.mkdir(exist_ok=True)
        self.last_paint = -1
        self.refresh(0)
        for _ in range(4):
            self.graphicsEngine.renderFrame()
        target = STATE / (name + ".png")
        if not self.win.saveScreenshot(Filename.fromOsSpecific(str(target))):
            raise OSError(target)


class Studio(Inspection, DirectObject):
    def __init__(self, game):
        self.host = game
        for key in (
            "jet",
            "camera",
            "camLens",
            "pixel2d",
            "win",
            "lighting",
            "graphicsEngine",
            "mouseWatcherNode",
            "resize",
        ):
            setattr(self, key, getattr(game, key))
        self.setup(game.capture)


class Hangar(Inspection, DesktopWindow, ShowBase):
    """Offscreen fixture for mesh export and gallery tools."""

    def __init__(self, capture=True, size=None):
        self.configure("Strait Wings", size, capture)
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
        self.setup(capture)
        self.taskMgr.add(self.tick, "inspector")

    def destroy(self):
        self.taskMgr.remove("inspector")
        super().destroy()


def main(capture=False, size=None):
    if not capture:
        from .game import Game

        g = Game(size=size)
        g.hangar()
        g.run()
    else:
        g = Hangar(True, size)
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
