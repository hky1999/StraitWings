import argparse
import time
from datetime import datetime
from math import cos, radians, sin
from random import Random

from direct.showbase.DirectObject import DirectObject
from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    BitMask32,
    ClockObject,
    Filename,
    KeyboardButton,
    Vec3,
)

from .airframe import Airframe
from .airport import airport
from .cockpit import Cockpit
from .fleet import select as save_selection
from .fleet import selected
from .flight import STEP, Controls, Flight, flap_settings
from .hud import (
    DESTINATIONS,
    DISPLAY_HANGAR,
    HUD,
    ROUTE_BACK,
    SELECT_PLANE,
    flight_buttons,
    hit,
    pause_buttons,
)
from .launcher import Routes
from .light import Daylight
from .mesh import Mesh
from .pilot import Pilot
from .predict import Coach
from .session import STATE
from .sound import Sounds
from .window import DesktopWindow


class Game(DesktopWindow, ShowBase):
    def __init__(self, capture=False, device="NPU", size=None):
        self.configure("Strait Wings", size, capture)
        self.coach = Coach(device)
        self.pilot = Pilot()
        self.studio = None
        self.inputs = DirectObject()
        self.routes = Routes(self)
        self.choosing_route = False
        self.capture = capture
        STATE.mkdir(exist_ok=True)
        super().__init__()
        self.disableMouse()
        self.camLens.setNearFar(0.12, 74000)
        self.world = self.render.attachNewNode("airport")
        self.world.hide(BitMask32.bit(2))
        self.lighting = Daylight(self)
        self.enable_samples()
        self.jet = Airframe(self.render, reg="B-5487" if capture else selected())
        airport(self.world)
        self.cockpit = self.make_deck()
        self.f = Flight(mesh=self.jet.shape["mesh"])
        self.t = 0
        self.scrape = None
        self.view = 0
        self.menu = True
        self.pause = False
        self.help_open = False
        self.orbit = [61.0, 5.0, 51.0]
        self.drag = None
        self.hud = HUD(self)
        self.sound = Sounds(self)
        self.acc = 0
        self.bind_flight()
        self.refresh(0)
        self.taskMgr.add(self.update, "simulation")

    def make_deck(self):
        if self.jet.military:
            from .display_deck import DisplayDeck

            return DisplayDeck(self.world, self.jet.shape)
        return Cockpit(self.world, self.jet.shape["mesh"])

    def bind_flight(self):
        self.inputs.accept("n", self.mute)
        self.inputs.accept("x", self.regional, [False])
        self.inputs.accept("u", self.regional, [True])
        self.inputs.accept("f10", self.hide_ui)
        self.inputs.accept("escape", self.escape)
        self.inputs.accept("enter", self.start)
        self.inputs.accept("t", self.reset, [True])
        self.inputs.accept("r", lambda: self.reset(self.f.approach))
        self.inputs.accept("m", self.home)
        self.inputs.accept("p", self.paused)
        self.inputs.accept("h", self.help_toggle)
        self.inputs.accept("l", self.hangar)
        self.inputs.accept("f4", self.hangar, [True])
        self.inputs.accept("i", self.toggle_pilot)
        for key in ("w", "s", "a", "d", "q", "e", "j", "k", "space", "arrow_up", "arrow_down"):
            self.inputs.accept(key, self.takeover)
        self.inputs.accept("c", self.cycle)
        self.inputs.accept("g", self.gear)
        self.inputs.accept("b", self.speedbrake)
        self.inputs.accept("z", self.reverser)
        self.inputs.accept("f", self.flap, [1])
        self.inputs.accept("v", self.flap, [-1])
        for i in range(6):
            self.inputs.accept(str(i + 1), self.select, [i])
        self.inputs.accept("f11", self.resize)
        self.inputs.accept("f12", self.screen)
        self.inputs.accept("mouse1", self.click)
        self.inputs.accept("mouse1-up", self.release)
        self.inputs.accept("wheel_up", self.zoom, [0.91])
        self.inputs.accept("wheel_down", self.zoom, [1.10])

    def draw_background(self, active):
        # Keep the native window pumping events while WebView2 owns the client.
        for buffer in [self.lighting.buffer, *self.filters.buffers]:
            buffer.setActive(active)
        if not active:
            self.hud.update(force=True)

    def regional(self, assisted):
        if self.menu and not self.help_open:
            self.drag = None
            if self.routes.pending:
                return
            if not assisted:
                self.routes.start()
                return
            self.choosing_route = True
            self.hud.root.show()
            self.inputs.ignoreAll()
            self.inputs.accept("escape", self.route_selected)
            self.inputs.accept("mouse1", self.click)
            self.inputs.accept("f11", self.resize)
            self.inputs.accept("f12", self.screen)
            for n, (_, _, destination, *_) in enumerate(DESTINATIONS, 1):
                self.inputs.accept(str(n), self.route_selected, [destination])

    def route_selected(self, destination=None):
        if not self.choosing_route:
            return
        self.choosing_route = False
        self.inputs.ignoreAll()
        self.bind_flight()
        if destination:
            self.routes.start(True, destination)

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
        if not self.menu and not self.f.end:
            self.pilot.invalidate()
            self.pause = not self.pause
            self.help_open = False

    def help_toggle(self):
        self.hud.root.show()
        self.pilot.invalidate()
        self.help_open = not self.help_open

    def escape(self):
        if getattr(self, "routes", None) and self.routes.pending:
            self.routes.leave()
        elif self.help_open:
            self.help_open = False
        elif self.menu:
            self.userExit()
        elif self.f.end:
            self.home()
        else:
            self.paused()

    def start(self):
        if self.menu:
            self.reset(False)

    def reset(self, approach=False):
        if self.routes.pending:
            self.routes.leave()
        self.hud.root.show()
        self.pilot.stop()
        if self.scrape:
            self.scrape.removeNode()
            self.scrape = None
        mesh = self.jet.shape["mesh"]
        self.f = Flight.inbound(mesh) if approach else Flight(mesh=mesh)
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
        if self.routes.pending:
            self.routes.leave()
        if self.menu:
            self.menu = False
        self.view = i

    def cycle(self):
        self.select(5 if self.menu else (self.view + 1) % 6)

    def gear(self):
        self.takeover()
        if self.f.airborne and not self.f.end and not self.pause and not self.help_open:
            self.f.gear_down = not self.f.gear_down

    def reverser(self):
        if (
            not (self.menu or self.help_open or self.pause or self.f.airborne or self.f.end)
            and self.f.touchdown is not None
        ):
            self.takeover()
            self.f.reverse_armed = not self.f.reverse_armed

    def speedbrake(self):
        self.takeover()
        if not self.pause and not self.help_open and not self.f.end:
            self.f.speedbrake = not self.f.speedbrake

    def flap(self, inc):
        self.takeover()
        if not self.pause and not self.help_open and not self.f.end:
            self.f.select_flap(inc)

    def hangar(self, airshow=None):
        if self.studio is not None or self.routes.active:
            return
        from .hangar import Studio

        if self.routes.pending:
            self.routes.leave()
        self.pilot.invalidate()
        self.inputs.ignoreAll()
        self.sound.update(self.f, False, True)
        self.drag = None
        self.hud.root.hide()
        sky = self.lighting.sky
        sky.reparentTo(self.render)
        sky.setShaderInput("kind", 8.0)
        self.world.hide()
        self.jet.root.show(BitMask32.bit(1))
        self.camLens.setNearFar(0.032, 74000)
        self.studio = Studio(self)
        self.studio.toggle_list()
        if airshow is not None:
            self.studio.section(airshow)
        self.studio.refresh(0)

    def leave_hangar(self, fly=False):
        page = self.studio
        if page is None:
            return
        key = page.jet.key if fly else page.applied
        if fly and not self.capture:
            save_selection(key)
        page.ignoreAll()
        page.ui.removeNode()
        self.studio = None
        self.jet = page.jet
        self.world.show()
        self.world.hide(BitMask32.bit(2))
        sky = self.lighting.sky
        sky.reparentTo(self.world)
        sky.setShaderInput("kind", 1.0)
        self.camLens.setNearFar(0.12, 74000)
        self.camLens.setFilmOffset(0, 0)
        self.inputs.ignoreAll()
        self.bind_flight()
        self.hud.root.show()
        self.hud.cache = None
        self.change_aircraft(key)
        if fly:
            self.reset(False)
        elif not self.menu and not self.pause:
            self.paused()
        self.refresh(0)

    def toggle_pilot(self):
        if self.menu:
            self.start()
        if not (self.pause or self.help_open or self.f.end):
            self.hud.root.show()
            self.pilot.toggle(self.f)

    def takeover(self):
        if self.pilot.enabled and not (self.pause or self.help_open):
            self.pilot.stop("已手动接管")

    def screen(self):
        self.win.saveScreenshot(
            Filename.fromOsSpecific(str(STATE / datetime.now().strftime("SW-%Y%m%d-%H%M%S.png")))
        )

    def click(self):
        if not self.mouseWatcherNode.hasMouse():
            return
        p = self.mouseWatcherNode.getMouse()
        h = self.hud.height
        x, y = 1440 + p.x * self.hud.width / 2, (1 - p.y) * h / 2
        if not self.activate(x, y):
            self.drag = (p.x, p.y)

    def activate(self, x, y):
        if self.hud.root.isHidden():
            return False
        h = self.hud.height
        if self.help_open:
            self.help_open = False
        elif self.choosing_route:
            if h - 279 <= y <= h - 149:
                for left, right, destination, *_ in DESTINATIONS:
                    if left <= x <= right:
                        self.route_selected(destination)
                        return True
                if ROUTE_BACK[0] <= x <= ROUTE_BACK[1]:
                    self.route_selected()
        elif self.menu and hit(DISPLAY_HANGAR, x, y):
            self.hangar(True)
        elif self.menu and hit(SELECT_PLANE, x, y):
            self.hangar()
        elif self.menu and h - 279 <= y <= h - 149 and (1584 <= x <= 2032 or 2071 <= x <= 2772):
            self.regional(x >= 2071)
        elif self.menu and h - 279 <= y <= h - 149 and 1097 <= x <= 1545:
            self.hangar(False)
        elif self.menu and h - 279 <= y <= h - 149 and (108 <= x <= 571 or 610 <= x <= 1058):
            self.reset(x >= 610)
        elif not self.menu:
            actions = dict(
                home=self.home,
                hangar=self.hangar,
                pilot=self.toggle_pilot,
                pause=self.paused,
                retry=lambda: self.reset(self.f.approach),
            )
            if self.pause:
                for box, _, action in pause_buttons(h):
                    if hit(box, x, y):
                        actions[action]()
                        return True
            for left, right, _, action in flight_buttons(self):
                if hit((left, 149, right, 239), x, y):
                    actions[action]()
                    return True
            return self.pause
        else:
            return False
        return True

    def release(self):
        self.drag = None

    def zoom(self, k):
        if not self.menu:
            self.view = 4
        self.orbit[2] = min(150, max(5 if self.f.impact else 23, self.orbit[2] * k))

    def destroy(self):
        self.taskMgr.remove("simulation")
        self.inputs.ignoreAll()
        if self.studio:
            self.studio.ignoreAll()
        self.routes.close()
        super().destroy()

    def change_aircraft(self, key):
        self.jet = self.jet.switch(key)
        mesh = self.jet.shape["mesh"]
        if mesh == self.f.mesh:
            return
        # A new mass and trim point cannot inherit the previous integrator.
        self.cockpit.root.removeNode()
        self.cockpit = self.make_deck()
        menu, pause = self.menu, self.pause
        self.reset(self.f.approach and not menu)
        self.menu, self.pause = menu, pause

    def update(self, task):
        dt = min(ClockObject.getGlobalClock().getDt(), 0.10)
        if self.studio is not None:
            return self.studio.tick(task)
        if self.routes.tick():
            time.sleep(0.018)
            return task.cont
        if not self.capture and self.win.getProperties().getMinimized():
            if not self.menu and not self.pause:
                self.paused()
                self.sound.update(self.f, self.view == 1, True)
            time.sleep(0.04)
            return task.cont
        mw = self.mouseWatcherNode
        if self.drag and mw and mw.hasMouse():
            p = mw.getMouse()
            dx, dy = p.x - self.drag[0], p.y - self.drag[1]
            if not self.menu:
                self.view = 4
            self.orbit[0] -= dx * 109
            self.orbit[1] = min(85, max(-45, self.orbit[1] + dy * 64))
            self.drag = (p.x, p.y)
        if not (self.menu or self.pause or self.help_open or self.f.end):

            def down(k):
                return int(bool(mw) and mw.isButtonDown(KeyboardButton.asciiKey(k)))

            kb = KeyboardButton
            controls = (
                Controls(
                    int(mw.isButtonDown(kb.down())) - int(mw.isButtonDown(kb.up())),
                    down("d") - down("a"),
                    down("e") - down("q"),
                    down("w") - down("s"),
                    down("k") - down("j"),
                    mw.isButtonDown(kb.space()),
                )
                if mw
                else Controls()
            )
            if any(vars(controls).values()):
                self.takeover()
            self.pilot.poll(self.f)
            self.acc += dt
            while self.acc >= STEP:
                self.f.step(self.pilot.control(self.f) if self.pilot.enabled else controls)
                self.acc -= STEP
                if self.f.end:
                    self.hud.root.show()
                    break
        self.refresh(dt)
        return task.cont

    def contact_effect(self, dt):
        f = self.f
        if not self.scrape:
            self.view = 4
            side = 1 if f.impact[0] >= 0 else -1
            self.orbit = {
                "tail": [-116, 3, 23],
                "nose": [-62, 8, 15],
                "wing": [side * 164, 9, 21],
                "engine": [side * 53, 7, 18],
                "gear": [side * 118, 3, 19],
                "belly": [107, 3, 23],
            }[self.jet.damage.kind]
            point = self.jet.root.getMat(self.render).xformPoint(self.jet.damage.focus())
            point.z = 0.055
            self.scrape = self.world.attachNewNode("contact")
            self.scrape.setPos(point)
            self.scrape.setH(-f.yaw)
            rng = Random(5487)
            marks = Mesh()
            for _ in range(9):
                x = rng.uniform(-0.19, 0.19)
                marks.box((x, 4, 0.005), (0.038, rng.uniform(7, 12), 0.008), (48, 42, 39))
            marks.finish(self.scrape, "scratches", kind=6)
            sparks = Mesh()
            for _ in range(120):
                distance = rng.uniform(0.5, 13)
                x, y, z = (
                    rng.uniform(-1, 1) * (1 + distance * 0.3),
                    -distance,
                    rng.uniform(0.07, 0.11 + distance * 0.077),
                )
                sparks.tube(
                    (x * 0.81, y * 0.81, z * 0.92),
                    (x, y, z),
                    0.034,
                    (255, rng.randrange(92, 230), 30),
                    n=4,
                    tip=0.005,
                    caps=False,
                )
            self.sparks = sparks.finish(self.scrape, "sparks", kind=6)
            self.age = 0
        self.age = min(1, self.age + dt * 0.69)
        self.sparks.setScale(0.95 + self.age, 0.85 + self.age, max(0.01, 1 - self.age**2))
        if self.age >= 1:
            self.sparks.hide()

    def refresh(self, dt):
        f = self.f
        self.t += dt
        if not self.pause and not self.help_open and not f.end and not self.jet.military:
            self.coach.update(f, self.t)
        if f.end and self.pilot.enabled:
            self.pilot.stop()
        self.jet.update(f, 0 if self.pause or self.help_open else dt)
        if not f.end and f.z < 2:
            self.jet.root.setZ(self.jet.root.getZ() + 0.021 * (1 - max(f.z, 0) / 2))
        if f.impact:
            self.contact_effect(0 if self.pause or self.help_open else dt)
        self.jet.root.show(BitMask32.bit(1))
        self.cockpit.root.hide()
        pos = self.jet.root.getPos()
        cam = self.camera
        spec = self.jet.spec
        sz = max(spec["span"] / 35.79, spec["length"] / 39.47)
        if self.jet.military:
            sz = max(spec["span"] / 35.79, spec["length"] / 39.47)
        cabin = spec["width"] / 3.76
        length = spec["length"] / 39.47

        def frame(offset, target, fov):
            a = radians(f.yaw)

            def point(x, y, z):
                return pos + Vec3(cos(a) * x + sin(a) * y, cos(a) * y - sin(a) * x, z) * sz

            p = point(*offset)
            p.z = max(1.1, p.z)
            cam.setPos(p)
            cam.lookAt(point(*target))
            self.field(fov)

        if self.menu or self.view == 4:
            a, b, r = self.orbit
            d = r * cos(radians(b))
            if f.impact:
                # Orbit the damaged region, blending back to the whole jet when zoomed out.
                target = self.jet.root.getMat(self.render).xformPoint(self.jet.damage.focus())
                blend = min(1, max(0, (r - 25) / 45))
                target = target * (1 - blend) + (pos + Vec3(0, 0, 3.25 * sz)) * blend
                target.z += min(2.5, r * 0.11) * sz * (1 - blend)
                cam.setPos(
                    target
                    + Vec3(
                        sin(radians(a + f.yaw)) * d,
                        cos(radians(a + f.yaw)) * d,
                        sin(radians(b)) * r,
                    )
                    * sz
                )
                cam.setZ(max(0.72, cam.getZ()))
                cam.lookAt(target)
                self.field(52)
            else:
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
            eye = self.cockpit.position(f)
            if self.jet.military:
                eye = self.jet.root.getMat(self.render).xformPoint(
                    Vec3(0, self.jet.y(spec["canopy"][0] + 0.059), spec["z"] + spec["width"] * 0.49)
                )
            elif self.jet.variant:
                v = self.jet.variant
                eye = self.jet.root.getMat(self.render).xformPoint(
                    Vec3(
                        0,
                        v.L * 0.5 - v.R * (1.83 if v.jumbo else 1.6),
                        v.Z + v.R * (1.23 if v.jumbo else 0.45),
                    )
                )
                if v.structure:
                    _, d, z = v.structure["lower"][0]
                    eye = self.jet.root.getMat(self.render).xformPoint(
                        Vec3(-0.49, v.L / 2 - d - 1.19, z + 0.33)
                    )
            self.cockpit.update(f, self.t)
            self.cockpit.root.setPos(*eye)
            cam.setPos(*eye)
            cam.setQuat(self.cockpit.root.getQuat())
            cam.setP(cam, -15)
            self.field(self.cockpit.layout["fov"])
        elif self.view == 2 and self.jet.military:
            cam.setPos(
                self.jet.root,
                0.08 * spec["span"],
                -0.32 * spec["length"],
                spec["z"] + 0.152 * spec["span"],
            )
            cam.lookAt(self.jet.root, 0.29 * spec["span"], -0.10 * spec["length"], spec["z"])
            self.field(68)
        elif self.view == 2:
            cam.setPos(
                self.jet.root,
                2.05 * cabin,
                -6.1 * length,
                3.95 * cabin + spec["clearance"] - cabin * 1.01,
            )
            cam.lookAt(self.jet.root, spec["span"] * 0.2934, -1.6 * length, 2.45 * cabin)
            self.field(78)
        elif self.view == 3:
            frame((-33, -41, 15), (0, -2, 5), 54)
        elif self.view == 5:
            p = self.jet.root.getMat(self.render)
            cam.setPos(
                p.xformPoint(Vec3(12 * cabin, spec["length"] * 0.5 + 6.265 * cabin, 4.43 * cabin))
            )
            cam.lookAt(p.xformPoint(Vec3(0, spec["length"] * 0.5 - 5.735 * cabin, 2.2 * cabin)))
            self.field(43)
        self.lighting.update(self.jet.root.getPos() + Vec3(0, 0, 4), cam.getPos(), self.t)
        self.sound.update(
            f, self.view == 1, self.pause or self.menu or self.help_open or bool(f.end)
        )
        self.hud.update()

    def snapshot(self, name):
        for _ in range(4):
            self.graphicsEngine.renderFrame()
        self.win.saveScreenshot(Filename.fromOsSpecific(str(STATE / f"{name}.png")))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--capture", action="store_true")
    p.add_argument("--size", help="width x height, e.g. 1920x1080")
    p.add_argument("--hangar", action="store_true")
    p.add_argument("--check-launcher", action="store_true")
    p.add_argument("--check-routes", action="store_true")
    p.add_argument("--depart", action="store_true")
    p.add_argument("--cpu", action="store_true")
    args = p.parse_args()
    if args.hangar and args.capture:
        from .hangar import main as show

        return show(args.capture, args.size)
    game = Game(args.capture, "CPU" if args.cpu else "NPU", args.size)
    if args.hangar:
        game.hangar()
    elif args.depart:
        game.start()
    print(
        game.win.getGsg().getDriverRenderer(),
        game.win.getXSize(),
        game.win.getYSize(),
        "MSAA",
        game.samples,
        flush=True,
    )
    try:
        if args.check_launcher or args.check_routes:
            from .check_window import verify

            try:
                verify(game, args.check_routes)
            finally:
                game.destroy()
        elif args.capture:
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
            # Exercise the actual packaged JSBSim data and integrator as well as rendering.
            game.f.step(Controls())
            print("Flight model:", game.f.dynamics.spec.model, flush=True)
            for _ in range(100):
                game.refresh(0.08)
                if game.coach.result is not None:
                    break
                time.sleep(0.005)
            for i, name in [(1, "cockpit"), (3, "airborne"), (2, "wing")]:
                game.view = i
                game.refresh(0.1)
                game.snapshot(name)
            game.f.y = 605
            game.f.z = 240
            game.f.v = 101
            game.f.w = 9.4
            game.f.pitch = 8.9
            game.f.lever = game.f.power = 0.82
            game.f.gear = 0
            game.f.gear_down = False
            game.f.flaps = 5
            game.f.flap_index = flap_settings(game.f.mesh).index(5)
            game.f.approach = False
            game.f.success = True
            game.view = 4
            game.orbit = [75, 24, 57]
            game.coach.reset()
            for _ in range(30):
                game.refresh(0.05)
                if game.coach.result is not None:
                    break
                time.sleep(0.004)
            game.hud.update(force=True)
            game.snapshot("apron")
            from .airshow import AIRSHOW
            from .design import SHAPES

            for mesh in (*SHAPES, *AIRSHOW):
                sample = Flight.inbound(mesh)
                sample.step(Controls())
                if sample.dynamics.spec.mesh != mesh:
                    raise RuntimeError(f"Incorrect airframe for {mesh}")
            print("Checked flight models:", len(SHAPES), "+", len(AIRSHOW), flush=True)
            game.destroy()
        else:
            game.run()
    finally:
        game.coach.close()


if __name__ == "__main__":
    main()
