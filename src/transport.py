"""Metric station lofts and separate flying surfaces for the extended fleet."""

from math import sqrt

from panda3d.core import Vec3

from .design import BODY, structure
from .gear import LandingGear
from .joints import ALLOY, DARK, GLASS, METAL, Hinge
from .loft import Hull, StandardShell
from .mesh import WHITE, Mesh
from .wing import planform


class Transport:
    def __init__(self, root, spec):
        self.root = root
        self.spec = spec
        self.model = spec["series"]
        self.L = spec["length"]
        self.S = spec["span"] * 0.5
        self.R = spec["width"] * 0.5
        self.Z = spec["clearance"] + self.R
        self.wide = self.R > 2.3
        self.double = self.model == "A380-800"
        self.jumbo = self.model == "747-8"
        self.dream = self.model.startswith("787")
        self.airbus = self.model.startswith("A")
        self.fans = []
        self.gear = []
        self.axles = []
        self.doors = []
        self.joints = []
        self.details = Mesh()
        self.structure = structure(self.model)
        self.landing = LandingGear(self)
        if self.structure:
            Hull(self)
        else:
            self.loft()
        self.vertical()
        for side in (-1, 1):
            self.wing(side, False)
            self.wing(side, True)
        self.landing.install()
        self.details.finish(root, "fairings and air data")
        root.setTag("model_source", "Parametric")

    def sections(self):
        r = self.R
        z = self.Z
        # Radius ratios, crown and keel of the forward barrel. The 747 flight
        # deck sits above the radome and the crown descends behind the upper deck.
        nose = [
            (0, 0.003, -0.18, -0.19),
            (0.05, 0.167, -0.025, -0.32),
            (0.17, 0.30, 0.10, -0.46),
            (0.36, 0.425, 0.235, -0.58),
            (0.59, 0.546, 0.41, -0.69),
            (0.86, 0.662, 0.60, -0.78),
            (1.15, 0.761, 0.78, -0.86),
            (1.5, 0.86, 0.90, -0.92),
            (1.96, 0.944, 0.965, -0.98),
            (2.52, 0.99, 0.996, -1),
            (3.12, 1, 1, -1),
        ]
        if self.dream or self.model == "A350-900":
            nose = [(d * 1.16, b, h - (0.055 if 0.2 < d < 2 else 0), k) for d, b, h, k in nose]
        for d, b, h, k in nose:
            yield (self.L / 2 - r * d, r * b, z + r * (h * (1.36 if self.double else 1)), z + r * k)
        for frac, b, h, k in [
            (0.54, 1, 1, -1),
            (0.68, 1, 1, -1),
            (0.735, 0.998, 1, -0.986),
            (0.79, 0.972, 1, -0.87),
            (0.85, 0.85, 0.99, -0.61),
            (0.918, 0.565, 0.98, -0.095),
            (0.968, 0.293, 0.91, 0.35),
            (0.995, 0.093, 0.823, 0.636),
            (1, 0.051, 0.789, 0.683),
        ]:
            yield (
                (0.5 - frac) * self.L,
                b * r,
                z + h * r * (1.36 if self.double else 1),
                z + k * r,
            )

    def loft(self):
        sec = list(self.sections())
        for s in (-1, 1):
            shell = StandardShell(self, sec, s)

            def glass_point(d, a, out=0.015, shell=shell):
                return shell.point(d * self.R, a, out)

            # Coordinates in units of body radius and angular distance from crown.
            b = [(0.56, 0.016), (0.94, 0.703), (1.21, 0.938), (1.58, 0.94)]
            t = [(0.91, 0.016), (1.13, 0.57), (1.36, 0.75), (1.58, 0.806)]
            if self.airbus:
                b = [(0.43, 0.016), (0.787, 0.76), (1.04, 1.06), (1.46, 1.113)]
                t = [(0.78, 0.016), (1.00, 0.608), (1.24, 0.802), (1.48, 0.88)]
            for j in range(3):
                pane = Mesh()
                rim = []
                for level in range(5):
                    row = []
                    v = level / 4
                    for col in range(9):
                        u = 0.036 + 0.928 * col / 8
                        d, a = [
                            (1 - v) * (b[j][k] * (1 - u) + b[j + 1][k] * u)
                            + v * (t[j][k] * (1 - u) + t[j + 1][k] * u)
                            for k in range(2)
                        ]
                        row.append(glass_point(d, a, 0.012))
                    rim.append(row)
                pane.grid(rim, GLASS)
                pane.finish(self.root, "windscreen", kind=7)
                for edge in (rim[0], rim[-1], [v[0] for v in rim], [v[-1] for v in rim]):
                    for p, q in zip(edge, edge[1:], strict=False):
                        self.details.tube(
                            p, q, 0.014 if not self.wide else 0.022, DARK, 6, caps=False
                        )
            for d in (1.2, 1.43):
                p = glass_point(d, 1.5)
                self.details.tube(p, p + Vec3(0.09 * s, 0.18, 0), 0.027, METAL, 8, 0.014)
        y, r, h, k = sec[-1]
        self.details.tube((0, y, (h + k) / 2), (0, y + 0.07, (h + k) / 2), r, DARK, 16)
        for a in (-0.16, 0.075):
            z = self.Z + self.R * (1.36 if self.double else 1)
            self.details.tube(
                (0, self.L * a, z), (0, self.L * a, z + 0.055), 0.105, (240, 51, 45), 14
            )

    def vertical(self):
        length = self.L
        z = self.Z + self.R * 0.865 * (1.36 if self.double else 1)
        h = self.spec["height"] - z
        b = -0.47 * length
        # The same UV coordinates continue from the fixed fin over the rudder.
        self.fin = Hinge(self.root, "rudder", (0, b + 0.23 * h, z), (0, b + 0.078 * h, z + h))
        for side in (-1, 1):
            for moving in (False, True):
                m = Mesh()
                rows = []
                uv = []
                for v, lead, aft, thick in [
                    (0, 1.15, 0.14, 0.045),
                    (0.14, 0.871, 0.099, 0.044),
                    (0.29, 0.719, 0.083, 0.039),
                    (0.965, 0.244, -0.018, 0.016),
                    (1, 0.201, -0.02, 0.011),
                ]:
                    pivot = 0.23 - 0.152 * v
                    path = (
                        [(pivot - 0.002, 0.59), (aft, 0.08)]
                        if moving
                        else [
                            (lead, 0),
                            (0.9 * lead + 0.1 * pivot, 0.75),
                            (0.65 * lead + 0.35 * pivot, 1),
                            (pivot, 0.60),
                        ]
                    )
                    rows.append([(side * thick * h * w, b + u * h, z + v * h) for u, w in path])
                    uv.append([(0.5 + side * (u - 0.31) / 1.04, v) for u, _ in path])
                m.grid(rows, WHITE, uv)
                m.finish(
                    self.fin.content if moving else self.root,
                    "vertical fin",
                ).setTag("side", str(side))

    def wing(self, s, tail):
        length, r = self.L, self.R
        span = (
            (self.structure["tailspan"] / 2 if self.structure else self.S * 0.377)
            if tail
            else self.S
        )
        tip = self.spec["tip"]
        root_y = -0.324 * length if tail else 0.163 * length
        z = self.Z + 0.60 * r if tail else self.spec["clearance"] + 0.50 * r
        sweep = (0.70 if self.double else 0.762) if tail else 0.65 if self.wide else 0.528
        if self.model.startswith("777") or self.jumbo:
            sweep = 0.69
        chord = (0.094 if tail else 0.218) * length
        if self.model == "737-700":
            chord *= 1.105
        if self.double:
            chord *= 1.15
        if tail:
            sweep = min(sweep, (0.173 * length - 0.24 * chord) / span)
        if not tail:
            root_y, sweep, chord = {
                "C919": (6.84, 0.502, 8.42),
                "747-8": (16.7, 0.747, 16.5),
                "A380-800": (15.03, 0.697, 18.35),
                "787-8": (10.8, 0.705, 13.47),
                "787-9": (11.22, 0.705, 13.47),
                "A330-200": (11.61, 0.637, 13.82),
                "A330-300": (11.86, 0.637, 13.82),
            }.get(self.model, (root_y, sweep, chord))
        end = (
            1
            if tail or tip == "raked"
            else 1
            - {"tip": 1.32, "curved": 1.35, "fence": 0.062, "sabre": 2.36, "split": 1.25}.get(
                tip, 1.07
            )
            / span
        )

        def profile(t):
            x = t * span
            y = root_y - sweep * x
            if not tail and tip == "raked":
                y -= max(0, t - 0.82) ** 2 * 0.32 * span / 0.18
            k = 0.24 if tail else 0.17
            c = chord * ((1 - t) ** (1.1 if tail else 1.32) * (1 - k) + k)
            if not tail and tip == "raked":
                c *= 1 - 0.922 * max(0, (t - 0.85) / 0.15) ** 1.47
            h = z + x * (0.136 if tail else 0.089)
            if (self.dream or tip == "sabre") and not tail:
                h += span * 0.055 * t**4
            return y, h, c

        def at(t, u, f=0):
            y, h, c = profile(t)
            return (
                s * t * span,
                y - c * u,
                h + c * (0.019 * (1 - u) + f * 0.062 * (0.024 + 2.58 * sqrt(u) * (1 - u))),
            )

        parent = self.root
        if tail:
            pivot = Hinge(parent, "stabilizer", at(0.02, 0.34), at(0.23, 0.34))
            self.joints.append(("trim", s, pivot))
            parent = pivot.content

        def slab(t1, t2, u, v, name, moving=False, mount=None):
            base = parent if mount is None else mount
            hinge = None
            if moving:
                pivot = v if name == "slat" else u
                hinge = Hinge(base, name, at(t1, pivot), at(t2, pivot))
                base = hinge.content
                self.joints.append((name, s, hinge))
            m = Mesh()
            for f in (-1, 1):
                m.grid(
                    [
                        [at(t, u + (v - u) * (j / 14) ** 1.3, f) for j in range(15)]
                        for t in (t1, t2)
                    ],
                    BODY if moving else ALLOY,
                )
            for q in (u, v):
                m.face([at(t1, q, -1), at(t2, q, -1), at(t2, q, 1), at(t1, q, 1)], METAL)
            for t in (t1, t2):
                m.grid(
                    [[at(t, u + (v - u) * (j / 14) ** 1.3, f) for j in range(15)] for f in (-1, 1)],
                    METAL,
                )
            m.finish(base, name)
            return hinge

        if tail:
            slab(0.028, 1, 0, 0.69, "tailplane")
            slab(0.028, 1, 0.693, 1, "elevator", True)
            return
        planform(self, s, span, end, slab, at, profile)

    def update(self, f):
        self.fin.set(f.rudder * 27)
        k = (f.flaps / 40) ** 0.66
        for name, s, h in self.joints:
            if name == "trim":
                h.set(-s * f.trim)
            elif name == "elevator":
                h.set(-s * f.elevator * (23 if f.elevator > 0 else 18))
            elif name in ("flaps", "double flap"):
                travel = 0.65 if self.wide else 0.352
                h.set(
                    s * f.flaps * (0.71 if name == "double flap" else 0.898),
                    (0, -travel * k, -travel * 0.52 * k),
                )
            elif name == "aft flap":
                h.set(s * f.flaps * 0.31, (0, -0.17 * k, -0.052 * k))
            elif name == "krueger":
                h.set(s * 134 * min(1, f.flaps / 5))
            elif name == "slat":
                level = 0.61 * min(1, f.flaps / 3) + 0.39 * min(1, max(0, (f.flaps - 5) / 14))
                travel = (0.32 if self.wide else 0.215) * level
                h.set(-s * 23 * level, (0, travel, -travel * 0.38))
            elif name == "aileron":
                h.set(-s * f.surfaces(s)[0])
            elif name == "flaperon":
                h.set(s * (0.33 * f.flaps - 0.86 * f.surfaces(s)[0]))
            elif name == "spoiler":
                h.set(-s * f.surfaces(s)[1])
        self.landing.update(f)
