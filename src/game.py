import argparse
import time
from datetime import datetime
from math import cos, radians, sin

from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    BitMask32,
    ClockObject,
    Filename,
    KeyboardButton,
    Vec3,
    WindowProperties,
    loadPrcFileData,
)

from .airframe import Airframe
from .airport import airport
from .cockpit import Cockpit
from .flight import STEP, Controls, Flight
from .hud import HUD
from .light import Daylight
from .mesh import ROOT
from .predict import Coach
from .sound import Sounds


class Game(ShowBase):
    def __init__(self, capture=False, device="NPU", size=None):
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
        sw, sh = (ctypes.windll.user32.GetSystemMetrics(i) for i in [0, 1])
        self.native = (sw, sh)
        if size:
            sw, sh = map(int, size.split("x"))
        self.fullscreen = size is None
        self.coach = Coach(device)
        (ROOT / ".local").mkdir(exist_ok=True)
        loadPrcFileData(
            "",
            f"""
            window-title Strait Wings  |  B-5487
            win-size {sw} {sh}
            win-origin 0 0
            undecorated {int(self.fullscreen)}
            framebuffer-multisample false
            multisamples 0
            gl-version 3 3
            textures-power-2 none
            depth-bits 24
            show-frame-rate-meter false
            sync-video true
            notify-level warning
        """,
        )
        if capture:
            loadPrcFileData(
                "",
                "window-type offscreen\naudio-library-name null\nsync-video false\nmultisamples 0\nframebuffer-multisample false",
            )
        super().__init__()
        self.disableMouse()
        self.camLens.setNearFar(0.12, 74000)
        self.world = self.render.attachNewNode("airport")
        self.world.hide(BitMask32.bit(2))
        self.lighting = Daylight(self)
        self.enable_samples()
        self.jet = Airframe(self.render)
        airport(self.world)
        self.cockpit = Cockpit(self.world)
        self.f = Flight()
        self.t = 0
        self.view = 0
        self.menu = True
        self.pause = False
        self.help_open = False
        self.orbit = [61.0, 5.0, 51.0]
        self.drag = None
        self.hud = HUD(self)
        self.sound = Sounds(self)
        self.accept("n", self.mute)
        self.accept("f10", self.hide_ui)
        self.acc = 0
        self.accept("escape", self.escape)
        self.accept("enter", self.start)
        self.accept("t", self.reset, [True])
        self.accept("r", lambda: self.reset(self.f.approach))
        self.accept("m", self.home)
        self.accept("p", self.paused)
        self.accept("h", self.help_toggle)
        self.accept("c", self.cycle)
        self.accept("g", self.gear)
        self.accept("b", self.speedbrake)
        self.accept("f", self.flap, [1])
        self.accept("v", self.flap, [-1])
        for i in range(6):
            self.accept(str(i + 1), self.select, [i])
        self.accept("f11", self.resize)
        self.accept("f12", self.screen)
        self.accept("mouse1", self.click)
        self.accept("mouse1-up", self.release)
        self.accept("wheel_up", self.zoom, [0.91])
        self.accept("wheel_down", self.zoom, [1.10])
        self.refresh(0)
        self.taskMgr.add(self.update, "simulation")

    def enable_samples(self):
        from direct.filter.FilterManager import FilterManager
        from panda3d.core import AntialiasAttrib, FrameBufferProperties

        self.filters = FilterManager(self.win, self.cam)
        fb = FrameBufferProperties()
        fb.setMultisamples(4)
        fb.setDepthBits(24)
        quad = self.filters.renderSceneInto(fbprops=fb)
        self.samples = 0
        if quad is not None:
            quad.setColor(1, 1, 1, 1)
            self.samples = self.filters.buffers[0].getFbProperties().getMultisamples()
            self.render.setAntialias(AntialiasAttrib.MMultisample)
            self.lighting.buffer.setSort(-2000)

    def mute(self):
        self.sound.muted = not self.sound.muted

    def hide_ui(self):
        root = self.hud.root
        if root.isHidden():
            root.show()
        elif not self.menu:
            root.hide()

    def paused(self):
        self.hud.root.show()
        if not self.menu:
            self.pause = not self.pause
            self.help_open = False

    def help_toggle(self):
        self.hud.root.show()
        self.help_open = not self.help_open

    def escape(self):
        if self.help_open:
            self.help_open = False
        elif self.menu:
            self.userExit()
        elif self.pause:
            self.home()
        else:
            self.paused()

    def start(self):
        if self.menu:
            self.reset(False)

    def reset(self, approach=False):
        self.hud.root.show()
        self.f = Flight.inbound() if approach else Flight()
        self.menu = self.pause = self.help_open = False
        self.view = 0
        self.drag = None
        self.acc = 0.0
        self.coach.reset()

    def home(self):
        self.reset()
        self.menu = True
        self.orbit = [61.0, 5.0, 51.0]

    def select(self, i):
        if self.menu:
            self.menu = False
        self.view = i

    def cycle(self):
        self.select(5 if self.menu else (self.view + 1) % 6)

    def gear(self):
        if self.f.airborne and not self.f.end and not self.pause and not self.help_open:
            self.f.gear_down = not self.f.gear_down

    def speedbrake(self):
        if not self.pause and not self.help_open and not self.f.end:
            self.f.speedbrake = not self.f.speedbrake

    def flap(self, inc):
        if not self.pause and not self.help_open and not self.f.end:
            self.f.select_flap(inc)

    def resize(self):
        self.fullscreen = not self.fullscreen
        props = WindowProperties()
        w, h = self.native
        if self.fullscreen:
            props.setOrigin(0, 0)
            props.setSize(w, h)
        else:
            props.setSize(int(w * 0.8), int(h * 0.8))
            props.setOrigin(int(w * 0.1), int(h * 0.075))
        props.setUndecorated(self.fullscreen)
        self.win.requestProperties(props)

    def screen(self):
        self.win.saveScreenshot(
            Filename.fromOsSpecific(
                str(ROOT / ".local" / datetime.now().strftime("SW-%Y%m%d-%H%M%S.png"))
            )
        )

    def click(self):
        if not self.mouseWatcherNode.hasMouse():
            return
        p = self.mouseWatcherNode.getMouse()
        h = self.win.getYSize() * 2880 / self.win.getXSize()
        x, y = (p.x + 1) * 1440, (1 - p.y) * h / 2
        if self.help_open:
            self.help_open = False
        elif self.menu and h - 279 <= y <= h - 149 and (108 <= x <= 571 or 610 <= x <= 1058):
            self.reset(x >= 610)
        else:
            self.drag = (p.x, p.y)

    def release(self):
        self.drag = None

    def zoom(self, k):
        if not self.menu:
            self.view = 4
        self.orbit[2] = min(150, max(23, self.orbit[2] * k))

    def update(self, task):
        dt = min(ClockObject.getGlobalClock().getDt(), 0.10)
        mw = self.mouseWatcherNode
        if self.drag and mw.hasMouse():
            p = mw.getMouse()
            dx, dy = p.x - self.drag[0], p.y - self.drag[1]
            if not self.menu:
                self.view = 4
            self.orbit[0] -= dx * 109
            self.orbit[1] = min(85, max(-45, self.orbit[1] + dy * 64))
            self.drag = (p.x, p.y)
        if not (self.menu or self.pause or self.help_open or self.f.end):

            def down(k):
                return int(mw.isButtonDown(KeyboardButton.asciiKey(k)))

            kb = KeyboardButton
            controls = Controls(
                int(mw.isButtonDown(kb.down())) - int(mw.isButtonDown(kb.up())),
                down("d") - down("a"),
                down("e") - down("q"),
                down("w") - down("s"),
                down("k") - down("j"),
                mw.isButtonDown(kb.space()),
            )
            self.acc += dt
            while self.acc >= STEP:
                self.f.step(controls)
                self.acc -= STEP
        self.refresh(dt)
        return task.cont

    def refresh(self, dt):
        f = self.f
        self.t += dt
        if not self.pause and not self.help_open:
            self.coach.update(f, self.t)
        self.jet.update(f, 0 if self.pause else dt)
        self.jet.root.show(BitMask32.bit(1))
        self.cockpit.root.hide()
        pos = Vec3(f.x, f.y, f.z)
        cam = self.camera

        def frame(offset, target, fov):
            a = radians(f.yaw)

            def point(x, y, z):
                return pos + Vec3(cos(a) * x + sin(a) * y, cos(a) * y - sin(a) * x, z)

            p = point(*offset)
            p.z = max(1.1, p.z)
            cam.setPos(p)
            cam.lookAt(point(*target))
            self.camLens.setFov(fov)

        if self.menu or self.view == 4:
            a, b, r = self.orbit
            d = r * cos(radians(b))
            frame(
                (sin(radians(a)) * d, cos(radians(a)) * d, 3.35 + sin(radians(b)) * r),
                (0, 0, 5.15),
                52,
            )
        elif self.view == 0:
            frame((0, -57, 14.5), (0, 4, 6.65), 58)
        elif self.view == 1:
            self.jet.root.hide(BitMask32.bit(1))
            self.cockpit.root.show()
            self.cockpit.update(f, self.t)
            cam.setPos(*self.cockpit.position(f))
            cam.setQuat(self.cockpit.root.getQuat())
            cam.setP(cam, -8)
            self.camLens.setFov(87)
        elif self.view == 2:
            cam.setPos(self.jet.root, 2.05, -6.1, 3.95)
            cam.lookAt(self.jet.root, 10.5, -1.6, 2.45)
            self.camLens.setFov(78)
        elif self.view == 3:
            frame((-33, -41, 15), (0, -2, 5), 54)
        elif self.view == 5:
            p = self.jet.root.getMat(self.render)
            cam.setPos(p.xformPoint(Vec3(12, 26, 4.43)))
            cam.lookAt(p.xformPoint(Vec3(0, 14, 2.2)))
            self.camLens.setFov(43)
        self.lighting.update(self.jet.root.getPos() + Vec3(0, 0, 4), cam.getPos(), self.t)
        self.sound.update(
            f, self.view == 1, self.pause or self.menu or self.help_open or bool(f.end)
        )
        self.hud.update()

    def snapshot(self, name):
        for _ in range(4):
            self.graphicsEngine.renderFrame()
        self.win.saveScreenshot(Filename.fromOsSpecific(str(ROOT / ".local" / f"{name}.png")))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--capture", action="store_true")
    p.add_argument("--size", help="width x height, e.g. 1920x1080")
    p.add_argument("--cpu", action="store_true")
    args = p.parse_args()
    game = Game(args.capture, "CPU" if args.cpu else "NPU", args.size)
    print(
        game.win.getGsg().getDriverRenderer(),
        game.win.getXSize(),
        game.win.getYSize(),
        "MSAA",
        game.samples,
        flush=True,
    )
    try:
        if args.capture:
            for _ in range(80):
                game.refresh(0.08)
                if game.coach.result is not None:
                    break
                time.sleep(0.025)
            print("Inference:", game.coach.status)
            game.snapshot("main")
            game.reset(False)
            game.refresh(0.1)
            game.snapshot("depart")
            game.view = 5
            game.refresh(0.1)
            game.snapshot("nose")
            game.reset(True)
            for _ in range(100):
                game.refresh(0.08)
                if game.coach.result is not None:
                    break
                time.sleep(0.005)
            for i, name in [(1, "cockpit"), (3, "airborne"), (2, "wing")]:
                game.view = i
                game.refresh(0.1)
                game.snapshot(name)
            game.destroy()
        else:
            game.run()
    finally:
        game.coach.close()


if __name__ == "__main__":
    main()
