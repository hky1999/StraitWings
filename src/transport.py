"""Metric station lofts and separate flying surfaces for the extended fleet."""

from math import sqrt

from .design import BODY, structure
from .gear import LandingGear
from .joints import ALLOY, METAL, Hinge
from .loft import Hull
from .mesh import WHITE, Mesh
from .wing import planform, wing_profile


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
        self.structure = structure(self.model, spec.get("cabin"))
        self.landing = LandingGear(self)
        Hull(self)
        self.vertical()
        for side in (-1, 1):
            self.wing(side, False)
            self.wing(side, True)
        self.landing.install()
        self.details.finish(root, "fairings and air data")
        root.setTag("model_source", "Parametric")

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
                "A380-800": (15.03, 0.697, 18.35),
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

        def base_profile(t):
            x = t * span
            y = root_y - sweep * x
            if not tail and tip == "raked":
                y -= max(0, t - 0.82) ** 2 * 0.32 * span / 0.18
            k = 0.24 if tail else 0.17
            c = chord * ((1 - t) ** (1.1 if tail else 1.32) * (1 - k) + k)
            if not tail and tip == "raked":
                c *= 1 - 0.922 * max(0, (t - 0.85) / 0.15) ** 1.47
            h = z + x * (0.136 if tail else 0.089)
            if tip == "sabre" and not tail:
                h += span * 0.055 * t**4
            return y, h, c

        profile = base_profile if tail else wing_profile(self, base_profile)

        def at(t, u, f=0):
            y, h, c = profile(t)
            if not tail and (self.jumbo or self.dream) and u > 0.127:
                # Narrow the inboard flap at the leg. Leave a continuous
                # rear spar behind the main strut and its moving door.
                inner = 0.315 if self.jumbo else 0.296
                reserve = (2.6 if self.jumbo else 2.72) * max(0, 1 - t / inner)
                u += reserve / c * min((u - 0.127) / 0.598, (1 - u) / 0.275)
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
                rows = [
                    [at(t, u + (v - u) * (j / 14) ** 1.3, f) for j in range(15)] for t in (t1, t2)
                ]
                if f < 0 and name == "wing box" and 0.36 < t1 < 0.43 and (self.dream or self.jumbo):
                    # Material slot on the actual lower skin, not a floating decal.
                    skin = Mesh()
                    uv = [
                        [(0.5 - s * (k - 0.5), 1 - (j / 14) ** 1.3) for j in range(15)]
                        for k in range(2)
                    ]
                    skin.grid(rows, WHITE, uv)
                    skin.finish(base, "underwing titles").setTag("side", str(s))
                else:
                    color = BODY if moving or (self.dream and not tail) else ALLOY
                    m.grid(rows, color)
            if (self.dream or self.jumbo) and name in (
                "slat",
                "fixed leading edge",
                "tip cap",
                "pylon bridge",
            ):
                # Polished erosion strip wraps around the leading radius.
                for f in (-1, 1):
                    m.grid(
                        [
                            [
                                (x, y + 0.002, z + 0.003 * f)
                                for x, y, z in [at(t, 0.032 * (i / 8) ** 1.4, f) for i in range(9)]
                            ]
                            for t in (t1, t2)
                        ],
                        METAL,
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
        # The common game control is a demand, not a 40-degree physical
        # hinge. First translate the main element, then open the rear slot.
        demand = min(1.0, f.flaps / 30)
        extension = demand * (2 - demand)
        tab = max(0, (demand - 0.17) / 0.83)
        for name, s, h in self.joints:
            if name == "trim":
                h.set(-s * f.trim)
            elif name == "elevator":
                h.set(-s * f.elevator * (23 if f.elevator > 0 else 18))
            elif name in ("flaps", "double flap"):
                if self.jumbo or self.dream:
                    inner = abs(h.pt.x) < self.S * 0.25
                    angle = 22.0 if name == "double flap" else 31.0 if inner else 29.0
                    travel = (0.79 if inner else 0.52) * extension
                    h.set(s * angle * demand, (0, -travel, -travel * (0.35 + 0.21 * demand)))
                    continue
                travel = 0.65 if self.wide else 0.352
                h.set(
                    s * f.flaps * (0.71 if name == "double flap" else 0.898),
                    (0, -travel * k, -travel * 0.52 * k),
                )
            elif name == "aft flap":
                if self.jumbo:
                    h.set(s * 12.5 * tab, (0, -0.19 * tab, -0.074 * tab))
                else:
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
                droop = 11.0 * demand if self.jumbo or self.dream else 0.33 * f.flaps
                h.set(s * (droop - 0.86 * f.surfaces(s)[0]))
            elif name == "spoiler":
                h.set(-s * f.surfaces(s)[1])
        self.landing.update(f)
