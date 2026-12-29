"""Original simplified airshow cockpit with live displays and moving controls."""

from math import cos, pi, sin

from .cockpit import CHARCOAL, EDGE, INK, readouts
from .mesh import WHITE, Mesh, texture


class DisplayDeck:
    def __init__(self, world, shape):
        self.root = world.attachNewNode("airshow cockpit")
        self.layout = {"layout": "AIRSHOW", "fov": 85}
        self.last = -1
        self.shape = shape
        m = Mesh()
        for s in (-1, 1):
            m.box((s * 0.514, 0.39, -0.476), (0.263, 0.93, 0.363), CHARCOAL)
            for i in range(15):
                m.box(
                    (s * 0.422, 0.505 + i * 0.016, -0.233),
                    (0.044, 0.009, 0.018),
                    EDGE if i % 4 else INK,
                )

            def bow(i, s=s):
                a = pi * i / 48
                return s * 0.526 * cos(a), 0.764 + 0.082 * sin(a), -0.179 + 0.687 * sin(a)

            for i in range(24):
                m.tube(bow(i), bow(i + 1), 0.021, CHARCOAL, 8, caps=False)
            m.tube((s * 0.547, -0.27, -0.136), bow(0), 0.033, INK, 8)
            m.box((s * 0.139, 0.717, -0.155), (0.019, 0.068, 0.063), INK)
        m.box((0, 0.72, -0.43), (1.02, 0.169, 0.5), CHARCOAL)
        m.box((0, 0.704, -0.184), (0.93, 0.18, 0.052), INK)
        m.box((0, 0.58, -0.62), (0.76, 0.47, 0.217), CHARCOAL)
        for i in range(15):
            m.box((-0.322 + 0.046 * i, 0.626, -0.449), (0.031, 0.015, 0.02), EDGE)
        m.finish(self.root, "instrument hood")
        screen = Mesh()
        screen.face(
            [
                (-0.361, 0.622, -0.429),
                (0.361, 0.622, -0.429),
                (0.361, 0.622, -0.216),
                (-0.361, 0.622, -0.216),
            ],
            WHITE,
        )
        self.screen = screen.finish(self.root, "airshow avionics", kind=6)
        stick = Mesh()
        stick.tube((0, 0, 0), (0, 0, 0.253), 0.018, EDGE)
        stick.tube((0, 0, 0.241), (0, -0.022, 0.332), 0.029, INK)
        stick.box((0, -0.024, 0.33), (0.084, 0.068, 0.047), CHARCOAL)
        stick.box((-0.018, -0.061, 0.341), (0.021, 0.011, 0.022), (176, 62, 46))
        self.stick = stick.finish(self.root, "stick")
        self.stick.setPos(0.228 if shape["series"] == "F-16D" else 0, 0.38, -0.612)
        levers = Mesh()
        for i in range(shape["engines"]):
            x = i * 0.04
            levers.tube((x, 0, 0), (x, 0, 0.188), 0.011, EDGE)
            levers.box((x, 0, 0.19), (0.037, 0.065, 0.052), INK)
            levers.box((x, -0.031, 0.199), (0.022, 0.008, 0.012), EDGE)
        self.power = levers.finish(self.root, "power levers")
        self.power.setPos(-0.319, 0.409, -0.472)

    def position(self, f):
        return f.x, f.y, f.z + self.shape["z"]

    def update(self, f, t):
        self.root.setHpr(-f.yaw, f.pitch, f.bank)
        self.stick.setHpr(0, 13 * f.elevator, 16 * f.aileron)
        self.power.setP(19 - 42 * f.lever)
        if t - self.last > 1 / 18:
            self.screen.setTexture(texture(readouts(f, self.layout), False))
            self.last = t
