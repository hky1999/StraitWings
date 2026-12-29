"""Metric station lofts and separate flying surfaces for the extended fleet."""

from math import cos, pi, sin, sqrt, tau

from panda3d.core import Vec3

from .airframe import ALLOY, DARK, GLASS, METAL, TIRE, Hinge
from .liveries import cowling_texture
from .mesh import WHITE, Mesh
from .paint import BODY, body_texture, door_texture, tail_texture, winglet_texture
from .wheels import bogie


class Transport:
    def __init__(self, root, spec):
        self.root = root
        self.spec = spec
        self.reg = spec["registration"]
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
        self.loft()
        self.vertical()
        for side in (-1, 1):
            self.wing(side, False)
            self.wing(side, True)
        self.undercarriage()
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
        if self.jumbo:
            nose = [
                (0, 0.004, 0.02, 0.015),
                (0.1, 0.28, 0.31, -0.22),
                (0.3, 0.49, 0.53, -0.44),
                (0.55, 0.65, 0.74, -0.61),
                (0.8, 0.75, 0.86, -0.72),
                (1, 0.836, 1.08, -0.83),
                (1.32, 0.932, 1.52, -0.92),
                (1.7, 0.975, 1.73, -0.98),
                (2, 1, 1.79, -1),
                (3.2, 1, 1.8, -1),
                (6.3, 1, 1.79, -1),
                (7.2, 1, 1.65, -1),
                (8.1, 1, 1.32, -1),
                (9.2, 1, 1.046, -1),
                (10, 1, 1, -1),
            ]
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
            mesh = Mesh()
            rows = []
            uv = []

            def vertex(y, r, h, k, a, s=s):
                return s * r * sin(a), y, 0.5 * (h + k + (h - k) * cos(a))

            for y, r, h, k in sec:
                rows.append([vertex(y, r, h, k, pi * i / 52) for i in range(53)])
                # A polar chart collapses all stripes into a point on the radome.
                # Over the nose use true waterlines, easing to angular UV before door 1.
                blend = min(1.0, max(0.0, (0.088 - (0.5 - y / self.L)) / 0.048))
                blend = blend * blend * (3 - 2 * blend)
                line = []
                for i, (_, _, z) in enumerate(rows[-1]):
                    level = (z - self.Z) / self.R
                    projected = (0.45 if self.double else 0.5) + level * 0.3183
                    if self.jumbo and y > 0:
                        # Fixed waterlines keep both decks straight below the hump.
                        blend = min(1.0, y / (0.09 * self.L))
                        projected = 0.47 + level * 0.274
                    line.append(
                        (0.5 + s * y / self.L, (1 - blend) * (1 - i / 52) + blend * projected)
                    )
                uv.append(line)
            mesh.grid(rows, WHITE, uv)
            mesh.finish(self.root, "pressure hull", body_texture(s, self.reg)).setTag(
                "side", str(s)
            )

            # Follow the same hull triangles at all windshield sample points.
            def glass_point(d, a, out=0.015, s=s):
                y = self.L * 0.5 - self.R * d
                for p, q in zip(sec, sec[1:], strict=False):
                    if p[0] >= y >= q[0]:
                        t = (y - p[0]) / (q[0] - p[0])
                        _, r, h, k = [v + (w - v) * t for v, w in zip(p, q, strict=True)]
                        return Vec3(
                            s * (r + out) * sin(a),
                            y,
                            (h + k) * 0.5 + ((h - k) * 0.5 + out) * cos(a),
                        )
                raise ValueError(y)

            # Coordinates in units of body radius and angular distance from crown.
            offset = 0.39 if self.jumbo else 0.16 if self.dream else 0.0
            b = [(0.56, 0.016), (0.94, 0.703), (1.21, 0.938), (1.58, 0.94)]
            t = [(0.91, 0.016), (1.13, 0.57), (1.36, 0.75), (1.58, 0.806)]
            if self.double:
                b = [(0.30, 0.016), (0.57, 0.83), (0.817, 1.104), (1.09, 1.192)]
                t = [(0.51, 0.016), (0.706, 0.686), (0.92, 0.89), (1.106, 1.009)]
            elif self.airbus or self.model == "C919":
                b = [(0.43, 0.016), (0.787, 0.76), (1.04, 1.06), (1.46, 1.113)]
                t = [(0.78, 0.016), (1.00, 0.608), (1.24, 0.802), (1.48, 0.88)]
            if self.jumbo:
                b = [(0.64, 0.012), (0.84, 0.464), (1.08, 0.61), (1.34, 0.62)]
                t = [(0.9, 0.012), (1.02, 0.4), (1.18, 0.48), (1.37, 0.5)]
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
                        row.append(glass_point(d + offset, a, 0.029))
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
                    tail_texture(side, self.reg),
                ).setTag("side", str(side))

    def wing(self, s, tail):
        length, r = self.L, self.R
        span = self.S * (0.377 if tail else 1)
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
        end = 1 if tail or tip == "raked" else 0.954 if tip != "fence" else 0.996

        def profile(t):
            x = t * span
            y = root_y - sweep * x
            if not tail and tip == "raked":
                y -= max(0, t - 0.82) ** 2 * 0.32 * span / 0.18
            k = 0.24 if tail else 0.17
            c = chord * ((1 - t) ** (1.1 if tail else 1.32) * (1 - k) + k)
            if not tail and tip == "raked":
                c *= 1 - 0.72 * max(0, (t - 0.85) / 0.15)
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

        def slab(t1, t2, u, v, name, moving=False, top=False):
            base = parent
            if moving:
                hinge = Hinge(parent, name, at(t1, u, 1 if top else 0), at(t2, u, 1 if top else 0))
                base = hinge.content
                self.joints.append((name, s, hinge))
            m = Mesh()
            for f in (1,) if top else (1, -1):
                rows = []
                for t in (t1, t2):
                    line = []
                    for j in range(13):
                        x, y, h = at(t, u + (v - u) * (j / 12) ** 1.3, f)
                        line.append((x, y, h + (0.019 if top else 0)))
                    rows.append(line)
                m.grid(rows, BODY if moving and not top else ALLOY if not top else METAL)
            if not top:
                for q in (u, v):
                    m.face([at(t1, q, -1), at(t2, q, -1), at(t2, q, 1), at(t1, q, 1)], METAL)
                for t in (t1, t2):
                    m.grid(
                        [[at(t, u + (v - u) * j / 12, f) for j in range(13)] for f in (-1, 1)],
                        METAL,
                    )
            m.finish(base, name)

        if tail:
            slab(0.028, 1, 0, 0.69, "tailplane")
            slab(0.028, 1, 0.693, 1, "elevator", True)
            return
        stations = [0.057, 0.317, 0.54, 0.74, 0.86, end]
        for i, (a, b) in enumerate(zip(stations, stations[1:], strict=False)):
            slab(a, b, 0, 0.723, "wing box")
            slab(a, b, 0.727, 1, "flaps" if i < 3 else "aileron", True)
            if i < 3:
                slab(a + 0.002, b - 0.002, 0.526, 0.711, "spoiler", True, True)
            self.details.tube(at(a, 0.036, 1), at(b, 0.036, 1), 0.016, METAL, 6)
            if i < 3:
                x, y, h = at(b, 0.79, -1)
                self.details.tube(
                    (x, y + 0.31, h),
                    (x, y - profile(b)[2] * 0.37, h - 0.04),
                    0.151,
                    ALLOY,
                    12,
                    0.032,
                )
        y, h, c = profile(end)
        if end < 1:
            m = Mesh()
            size = span * (
                {"fence": 0.039, "shark": 0.132, "sabre": 0.087, "tip": 0.084, "split": 0.138}.get(
                    tip, 0.15
                )
            )
            for k in (1, -1) if tip in ("fence", "split") else (1,):
                rows = []
                uv = []
                for u in (0, 0.125, 0.245, 0.49, 0.78, 1):
                    x = span * (end + (1 - end) * u**0.55)
                    dy = y - size * u * (0.63 if k == 1 else 0.38)
                    dz = h + size * u**1.21 * (1 if k == 1 else -0.56)
                    rows.append(
                        [
                            (s * (x + off * (1 - u)), dy - d * c * (1 - 0.72 * u), dz)
                            for d, off in [
                                (0, 0),
                                (0.18, 0.035),
                                (1, 0.004),
                                (0.18, -0.035),
                                (0, 0),
                            ]
                        ]
                    )
                    uv.append([(v, u) for v in (0, 0.18, 1, 0.18, 0)])
                m.grid(rows, WHITE, uv, loop=True)
            m.finish(parent, "winglet", winglet_texture(self.reg))
        self.details.tube(
            (s * min(end * span, span - 0.072), y, h),
            (s * min(end * span, span - 0.072), y + 0.095, h),
            0.071,
            (249, 47, 26) if s < 0 else (36, 214, 97),
            10,
        )
        for t in (0.305, 0.585) if self.spec["engines"] == 4 else (0.327,):
            front, high, _ = profile(t)
            self.engine(t * s * span, front, high)

    def engine(self, x, front, high):
        r = self.spec["diameter"] * 0.5
        low = 0.44 if not self.wide else 0.68
        z = max(r + low, high - 0.96 * r)
        y = front + 1.57 * r
        self.engine_pos = getattr(self, "engine_pos", (abs(x), y, z))
        m = Mesh()

        def ring(u, v, scallop=0):
            return [
                (
                    x + r * v * sin(i * tau / 60),
                    y - r * (u + scallop * (i % 3 == 0)),
                    z + r * v * cos(i * tau / 60),
                )
                for i in range(61)
            ]

        def bands(profile, color):
            m.grid([ring(*p) for p in profile], color, loop=True)

        # Named node for material changes on the same airframe.
        cowling = Mesh()
        scallop = 0.14 if self.dream or self.jumbo or self.model == "737 MAX 8" else 0
        cowling.grid(
            [
                ring(*p)
                for p in [
                    (0.15, 0.961),
                    (0.35, 0.991),
                    (0.74, 1),
                    (1.65, 0.978),
                    (2.09, 0.894),
                    (2.3, 0.86, scallop),
                ]
            ],
            WHITE,
            loop=True,
        )
        cowling.finish(self.root, "cowling", cowling_texture(self.reg))
        bands([(0.25, 0.827), (0.046, 0.853), (0, 0.9), (0.032, 0.932), (0.15, 0.961)], METAL)
        bands([(0.25, 0.827), (0.586, 0.798)], DARK)
        bands([(2.3, 0.86, scallop), (2.33, 0.797, scallop), (2.06, 0.674), (2, 0.502)], TIRE)
        bands([(2.02, 0.604), (2.89, 0.506), (3.06, 0.452), (3.01, 0.40)], METAL)
        bands([(3.01, 0.4), (2.97, 0.035)], TIRE)
        bands([(2.94, 0.321), (3.5, 0.045)], DARK)
        for u, v in ((0.78, 1.002), (1.64, 0.981), (2.089, 0.897)):
            bands([(u, v), (u + 0.017, v)], METAL)
        m.tube((x, y - 0.62 * r, z), (x, y - 0.58 * r, z), 0.807 * r, TIRE, 44)
        fan = Mesh()
        for i in range(22):
            a = tau * i / 22
            fan.grid(
                [
                    [
                        (
                            sin(a + t + j * 0.189) * v * r,
                            (j * 0.066 - 0.04) * r,
                            cos(a + t + j * 0.189) * v * r,
                        )
                        for j in (0, 1)
                    ]
                    for v, t in ((0.18, 0), (0.52, 0.176), (0.785, 0.387))
                ],
                METAL,
            )
        fan.tube((0, 0, 0), (0, 0.25 * r, 0), 0.23 * r, DARK, 28, 0.051 * r)
        fan.tube((0, 0.22 * r, 0), (0, 0.26 * r, 0), 0.057 * r, ALLOY, 12)
        rotor = fan.finish(self.root, "fan")
        rotor.setPos(x, y - 0.532 * r, z)
        self.fans.append(rotor)

        def section(side):
            return [
                (x + side * 0.128 * r, y - u * r, w)
                for u, w in [
                    (0.66, z + 0.92 * r),
                    (1.52, high + 0.04 * r),
                    (2.35, high - 0.025 * r),
                    (3.91, high - 0.241 * r),
                    (2.47, z + 0.522 * r),
                    (1.69, z + 0.78 * r),
                ]
            ]

        for s in (-1, 1):
            m.face(section(s), ALLOY)
        m.grid([section(s) + section(s)[:1] for s in (-1, 1)], ALLOY)
        m.finish(self.root, "nacelle")

    def undercarriage(self):
        c = self.spec["clearance"]
        r = 0.67 if self.wide else 0.57
        y = self.L * 0.5 - self.spec["nose"]
        height = c + 0.49
        self.nose, rolls = bogie(self.root, 0, y, height, 0.46 if self.wide else 0.37, 1)
        self.axles.extend(rolls)
        self.legs = []
        for s in (-1, 1):
            a = 0.44 * s
            b = c + 0.14
            d = Hinge(self.root, "nose door", (a, y - 0.63, b), (a, y + height, b))
            m = Mesh()
            panel = [
                (a, y + (height - 0.63) * 0.5 + s * du * (height + 0.63) * 0.5, b - depth)
                for du, depth in ((-1, 0.44), (1, 0.44), (1, 0), (-1, 0))
            ]
            m.face(panel, WHITE)
            inner = Mesh()
            inner.face([(x - 0.008 * s, py, z) for x, py, z in panel], METAL)
            inner.finish(d.content, "door liner")
            m.finish(d.content, "nose doors", door_texture(self.reg))
            self.doors.append((s, d))
            positions = [(s * self.spec["track"] * 0.5, -0.027 * self.L, self.spec["axles"])]
            if self.jumbo or self.double:
                positions.append((s * self.R * 0.46, -0.09 * self.L, 3 if self.double else 2))
            for i, (x, y0, count) in enumerate(positions):
                level = c + self.R * (0.41 if i == 0 else 0.27)
                joint, rolls = bogie(self.root, x, y0, level, r, count)
                self.gear.append(joint)
                self.axles.extend(rolls)
                self.legs.append((s, x, level, joint, i))
                if not i:
                    cover = Mesh()
                    cover.box((s * 0.19, 0.04, -0.22), (0.044, 0.69, 0.76), ALLOY)
                    cover.finish(joint, "gear door")

    def update(self, f):
        self.fin.set(f.rudder * 27)
        k = (f.flaps / 40) ** 0.66
        for name, s, h in self.joints:
            if name == "trim":
                h.set(-s * f.trim)
            elif name == "elevator":
                h.set(-s * f.elevator * (23 if f.elevator > 0 else 18))
            elif name == "flaps":
                h.set(s * f.flaps * 0.85, (0, -0.49 * k, -0.16 * k))
            elif name == "aileron":
                h.set(-s * f.surfaces(s)[0])
            else:
                h.set(-s * f.surfaces(s)[1])
        u = 1 - f.gear
        self.nose.setP(90 * min(1, u / 0.80))
        self.nose.setH(-f.rudder * 26 if not f.airborne and u == 0 else 0)
        for s, d in self.doors:
            d.set(s * 90 * max(0, (u - 0.8) / 0.2))
        for s, x, z, joint, body in self.legs:
            joint.setR(0 if body else s * 90 * u)
            joint.setP(-90 * u if body else 0)
            joint.setX(x * (1 - 0.39 * u * u) if not body else x)
            joint.setZ(z + 0.21 * u)
            if u >= 0.999:
                joint.hide()
            else:
                joint.show()
