"""Standalone inspection window. Animate the same Blender rig used in flight."""

import time
from math import cos, radians, sin

from direct.showbase.ShowBase import ShowBase
from panda3d.core import BitMask32, ClockObject, Filename, Vec3, loadPrcFileData
from PIL import Image, ImageDraw

from .airframe import Airframe
from .fleet import DEFAULT, FLEET, select, selected
from .flight import Flight, clamp
from .hud import ICE, MUTED, WHITE, Strip, label, mono
from .light import Daylight
from .mesh import ROOT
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


class Hangar(DesktopWindow, ShowBase):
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
        self.f = Flight(y=0, flaps=0, airborne=True)
        self.drag = None
        self.buttons = []
        self.anim = False
        self.elapsed = 0
        self.applied = self.jet.reg
        self.ui = self.pixel2d.attachNewNode("inspector UI")
        self.sidebar = Strip(self.ui, "model controls")
        self.title = Strip(self.ui, "title")
        self.hint = Strip(self.ui, "instructions")
        self.cache = None
        self.last_paint = -1
        self.preset(0)
        self.accept("escape", self.userExit)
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
        self.accept("r", self.reset)
        for i in range(len(VIEWS)):
            self.accept(str(i + 1), self.preset, [i])
        self.taskMgr.add(self.tick, "inspector")
        self.refresh(0)

    def reset(self):
        self.f = Flight(y=0, flaps=0, airborne=True)
        self.anim = False
        self.preset(0)

    def apply(self):
        if not self.capture:
            select(self.jet.reg)
        self.applied = self.jet.reg

    def switch(self):
        regs = list(FLEET)
        reg = regs[(regs.index(self.jet.reg) + 1) % len(regs)]
        if FLEET[reg]["mesh"] != FLEET[self.jet.reg]["mesh"]:
            self.jet.root.removeNode()
            self.jet = Airframe(self.render, reg=reg)
        else:
            self.jet.paint(reg)

    def preset(self, index):
        self.index = index
        _, point, self.az, self.el, self.dist = VIEWS[index]
        self.target = Vec3(*point)

    def zoom(self, k):
        self.dist = clamp(self.dist * k, 0.7, 160)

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

    def panel(self):
        spec = FLEET[self.jet.reg]
        im = Image.new("RGBA", (W, H), INK)
        d = ImageDraw.Draw(im)
        self.buttons = []

        def btn(x, y, width, height, text, action, on=False):
            d.rounded_rectangle((x, y, x + width, y + height), 11, ICE if on else PANEL)
            label(d, (x + width / 2, y + height / 2), text, 28, INK if on else WHITE, "mm")
            self.buttons.append((x, y, x + width, y + height, action))

        mono(d, (46, 57), "01    /    AIRCRAFT", 26, ICE)
        label(d, (46, 131), f"波音 {spec['type']}", 48)
        label(d, (47, 200), f"{spec['operator']}   ·   {self.jet.reg}", 32, MUTED)
        btn(45, 256, 249, 76, "切换机型 / 涂装", self.switch)
        active = self.applied == self.jet.reg
        btn(310, 256, 273, 76, "已用于飞行" if active else "用于飞行", self.apply, not active)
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
        im = Image.new("RGBA", (825, 172))
        d = ImageDraw.Draw(im)
        mono(d, (0, 25), "S T R A I T    W I N G S     /     STUDIO", 24, ICE)
        label(d, (0, 98), "航模查看", 62)
        mono(d, (305, 104), self.jet.reg, 44, MUTED)
        self.title.draw(im, 62, 51)
        im = Image.new("RGBA", (1320, 80))
        d = ImageDraw.Draw(im)
        label(d, (0, 35), "左键旋转    ·    右键平移    ·    滚轮缩放    ·    1–9 视角", 27)
        self.hint.draw(im, 62, 0)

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
        self.lighting.update(Vec3(0, 0, 4), self.camera.getPos(), self.elapsed)
        key = (
            w,
            h,
            self.jet.reg,
            self.applied,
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
        self.refresh(0)
        for _ in range(4):
            self.graphicsEngine.renderFrame()
        self.win.saveScreenshot(Filename.fromOsSpecific(str(ROOT / ".local" / (name + ".png"))))


def main(capture=False, size=None):
    g = Hangar(capture, size)
    if not capture:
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
        g.preset(8)
        g.snapshot("nosegear")
        g.switch()
        g.preset(1)
        g.f.gear = 1
        g.f.flaps = 30
        g.snapshot("southern")
        g.destroy()


if __name__ == "__main__":
    main()
