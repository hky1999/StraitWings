"""Landing gear footprints, cavity outlines, door pivots and independent bogie motion."""

from math import pi, sin

from .joints import ALLOY, DARK, METAL, TIRE, Hinge
from .mesh import WHITE, Mesh
from .wheels import bogie


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class LandingGear:
    def __init__(self, rig):
        self.r = rig
        spec = rig.spec
        wide = rig.wide
        cfg = (rig.structure or {}).get("gear", {})
        self.height = spec["clearance"]
        self.nose_d = spec["nose"]
        wheelbase = spec.get("wheelbase", cfg.get("wheelbase"))
        self.main_d = self.nose_d + wheelbase if wheelbase else 0.527 * rig.L
        self.nose = cfg.get("nose", (0.465, 0.30, 0.63) if wide else (0.38, 0.23, 0.49))
        self.main = cfg.get("main", (0.675, 0.476, 0.99) if wide else (0.56, 0.39, 0.78))
        self.pitch = cfg.get("pitch", self.main[0] * 2.35)
        self.body = cfg.get("body")
        self.hatches = []
        self.legs = []
        self.trucks = []
        self.bays = []
        self.layout()

    def layout(self):
        r = self.r
        # Limits in metres aft of the radome and half aperture in radians.
        self.nose_split = self.nose_d - 0.52
        self.bays.append(
            (
                self.nose_d - (3.05 if r.wide else 2.13),
                self.nose_d + 0.72,
                13 if r.jumbo else 12 if r.wide else 10,
                "nose",
            )
        )
        half = 0.91 + (r.spec["axles"] - 1) * self.pitch * 0.5
        self.bays.append((self.main_d - half, self.main_d + half, 28 if r.wide else 29, "wing"))
        if self.body:
            b = self.main_d + self.body[0]
            self.bays[-1] = (self.main_d - half, b - 1.55, 28, "wing")
            self.bays.append((b - 1.55, b + 4.75, 27, "body"))

    def install(self):
        r = self.r
        half = r.L / 2
        z = self.height + (0.91 if r.wide else 0.69)
        self.pivot = z
        r.nose, rolls = bogie(
            r.root, 0, half - self.nose_d, z, self.nose[0], 1, dimensions=self.nose
        )
        r.axles.extend(rolls)
        for s in (-1, 1):
            positions = [(r.spec["track"] / 2, self.main_d, r.spec["axles"], self.main)]
            if self.body:
                delta, track, count, width = self.body
                positions.append((track / 2, self.main_d + delta, count, (*self.main[:2], width)))
            for i, (x, d, count, dim) in enumerate(positions):
                height = self.height + (0.97 if not r.wide else 1.18)
                trucks = []
                gear, rolls = bogie(
                    r.root,
                    s * x,
                    half - d,
                    height,
                    self.main[0],
                    count,
                    dimensions=dim,
                    pitch=self.pitch,
                    truck=trucks,
                )
                self.legs.append((s, x, height, gear, bool(i), trucks))
                r.gear.append(gear)
                r.axles.extend(rolls)
                panel = Mesh()
                offset = s * (dim[2] * 0.5 + dim[1] * 0.52 + 0.045)
                bottom = -height + 2 * dim[0] + 0.055
                if not i:
                    # The strut door travels with the leg. Leave clearance for the sidewall.
                    for dx, col in [(0, ALLOY), (0.026, METAL)]:
                        panel.face(
                            [
                                (offset - s * dx, k * width, h)
                                for k, width, h in [
                                    (-1, 0.385, bottom),
                                    (1, 0.385, bottom),
                                    (1, 0.495, 0),
                                    (-1, 0.495, 0),
                                ]
                            ],
                            col,
                        )
                    for arm in (bottom + 0.09, -0.2):
                        panel.tube((0, 0, arm), (offset, 0, arm), 0.038, METAL, 10)
                    panel.finish(gear, "strut door")

    def panels(self, s, a, b, n, label, hull):
        # Geometry of each door is sampled from exactly the same rings as the cut-out.
        r = self.r

        def p(d, j, offset=0):
            angle = pi - j * pi / 112
            return hull.point(d, angle, offset)

        runs = [(a, b, label)]
        if label == "nose":
            runs = [(a, self.nose_split, "forward doors"), (self.nose_split, b, "nose doors")]
        inner = Mesh()
        # Bulkheads and a dark upper liner inside the opening.
        ceiling = self.height + (2.89 if r.wide else 2.09)
        for end in (a, b):
            line = [p(end, j) for j in range(n + 1)]
            inner.grid([line, [(x, y, ceiling) for x, y, z in line]], DARK)
        strip = [p(d, n) for d in hull.ds if a <= d <= b]
        edge = [(x, y, ceiling) for x, y, z in strip]
        inner.grid([strip, edge], METAL)
        inner.grid([edge, [(0, y, z) for x, y, z in edge]], TIRE)
        for i in range(1, 6):
            x, y, z = p(a + (b - a) * i / 6, n)
            inner.tube((x, y, z), (x, y, ceiling), 0.021, ALLOY, 8)
        inner.finish(r.root, label + " bay lining")
        for start, end, name in runs:
            outer = name in ("nose doors", "forward doors")
            axis = n if outer else 0
            door = Hinge(r.root, name + " hinge", p(start, axis), p(end, axis))
            leaves = [(0, n, name, door)]
            if not outer and r.wide:
                # A second articulated leaf keeps the long covers clear of the
                # ground and the body bogies while the wheels travel inboard.
                mid = n // 2
                fold = Hinge(door.content, name + " fold", p(start, mid), p(end, mid))
                leaves = [(0, mid, name, door), (mid, n, "fold", fold)]
            for lo, hi, joint_name, door in leaves:
                m = Mesh()
                trim = Mesh()
                line = sorted({start, end} | {d for d in hull.ds if start < d < end})
                # Split wheel doors at the centreline, hinge the small nose leaves outboard.
                rows = [[p(d, j, 0.008) for j in range(lo, hi + 1)] for d in line]
                uv = [
                    [
                        (
                            ((d - start) / (end - start) if s < 0 else (end - d) / (end - start)),
                            j / n,
                        )
                        for j in range(lo, hi + 1)
                    ]
                    for d in line
                ]
                if name == "nose doors":
                    m.grid(rows, WHITE, uv)
                    m.finish(door.content, name)
                else:
                    m.grid(rows, WHITE, [[hull.chart(v) for v in row] for row in rows])
                    m.finish(door.content, "pressure hull").setTag("side", str(s))
                trim.grid([[p(d, j, -0.008) for j in range(lo, hi + 1)] for d in line], METAL)
                for d in (start, end):
                    for j in range(lo, hi):
                        trim.tube(p(d, j, 0.009), p(d, j + 1, 0.009), 0.007, DARK, 5, caps=False)
                for d, e in zip(line, line[1:], strict=False):
                    for j in (lo, hi):
                        trim.tube(p(d, j, 0.009), p(e, j, 0.009), 0.006, DARK, 5, caps=False)
                for i in range(1, 4):
                    d = start + (end - start) * i / 4
                    for j in range(lo, hi - 2, 2):
                        trim.tube(p(d, j, -0.02), p(d, j + 2, -0.02), 0.014, ALLOY, 6)
                trim.finish(door.content, "hatch ribs")
                self.hatches.append((s, joint_name, door))

    def update(self, f):
        r = self.r
        u = 1 - f.gear
        k = smooth((u - 0.12) / 0.76)
        for s, name, hinge in self.hatches:
            if name == "nose doors":
                angle = 83 * (1 - smooth((u - 0.88) / 0.12))
            elif name == "forward doors":
                angle = 88 * smooth(u / 0.12) * (1 - smooth((u - 0.88) / 0.12))
            else:
                angle = (
                    (-151 if name == "fold" else 99)
                    * smooth(u / 0.12)
                    * (1 - smooth((u - 0.88) / 0.12))
                )
            # Hinge axis runs aft, from lower d to higher d.
            hinge.set((s if name in ("nose doors", "forward doors") else -s) * angle)
        r.nose.setH(-f.rudder * 26 if not f.airborne and u == 0 else 0)
        r.nose.setP(90 * k)
        r.nose.setY(r.L * 0.5 - self.nose_d - 0.37 * k)
        r.nose.setZ(self.pivot + 0.22 * k)
        for s, x, h, joint, body, trucks in self.legs:
            if body:
                joint.setP(-90 * k)
                joint.setX(s * (x * (1 - k * k) + 1.24 * k))
                joint.setZ(h + 0.7 * k)
            else:
                joint.setR(s * 90 * k)
                shift = x - (h - self.main[0]) - (1.17 if r.wide else 0.81)
                joint.setX(s * (x - k * shift))
                joint.setZ(h + (0.82 if r.wide else 0.57) * k)
            for truck in trucks:
                truck.setP(90 * k if body else -11 * sin(pi * k))
