"""Span stations are fractions of the semi-span. Dimensions are in metres."""

from math import cos, pi, sin, sqrt

from .joints import ALLOY, METAL, Hinge
from .mesh import WHITE, Mesh
from .power import nacelle


def controls(rig):
    # Each end station completes one independent trailing-edge surface.
    if rig.double:
        return [
            (0.361, "flaps", 3),
            (0.672, "flaps", 5),
            (0.756, "aileron", 0),
            (0.846, "aileron", 0),
            (0.93, "aileron", 0),
        ]
    if rig.jumbo:
        return [
            (0.315, "double flap", 3),
            (0.4, "flaperon", 0),
            (0.696, "flaps", 3),
            (0.835, "aileron", 0),
        ]
    if rig.dream or rig.model.startswith("777"):
        return [
            (0.296, "flaps", 3),
            (0.381, "flaperon", 0),
            (0.704, "flaps", 4),
            (0.856, "aileron", 0),
        ]
    if rig.wide:
        return [
            (0.352, "flaps", 3),
            (0.704, "flaps", 3),
            (0.801, "aileron", 0),
            (0.91, "aileron", 0),
        ]
    name = "double flap" if rig.model.startswith(("737", "A321")) else "flaps"
    return [(0.317, name, 2), (0.726, name, 3), (0.911, "aileron", 0)]


def fairing(rig, hinge, p, s, chord):
    """The front fairing is fixed. The aft canoe rides on the carriage."""
    x, y, z = p
    width = min(0.231 if rig.wide else 0.159, 0.052 * chord)
    z -= width * 0.85
    for parent, shape in [
        (rig.root, [(0.27, 0.02, 1.0), (0.18, 0.76, 0.36), (0.09, 1, 0), (0, 0.99, 0)]),
        (
            hinge.content,
            [
                (0.103, 0.13, 0.46),
                (0.048, 0.685, 0.18),
                (0.002, 0.93, 0),
                (-0.14, 1, 0),
                (-0.265, 0.73, 0.1),
                (-0.396, 0.061, 0.28),
            ],
        ),
    ]:
        mesh = Mesh()
        rings = [
            [
                (
                    x + s * width * rad * cos(i * pi / 10),
                    y + dist * chord,
                    z + width * (rad * sin(i * pi / 10) + lift),
                )
                for i in range(21)
            ]
            for dist, rad, lift in shape
        ]
        mesh.grid(rings, ALLOY, loop=True)
        if parent == rig.root:
            mesh.tube(
                (x, y + 0.055 * chord, z),
                (x, y - 0.008 * chord, z - width * 0.17),
                width * 0.26,
                METAL,
                10,
            )
        mesh.finish(parent, "flap track fairing")


def spoiler(rig, s, at, a, b, i, n):
    # Interpolate the two actual ribs of the underlying bay so the spoiler
    # follows its surface even where the outer wing curves up sharply.
    def point(j, v):
        t = (i + 0.012 + j * 0.976) / n
        x, y, z = [u + (w - u) * t for u, w in zip(at(a, v, 1), at(b, v, 1), strict=True)]
        return x, y, z + 0.014

    hinge = Hinge(rig.root, "spoiler", point(0, 0.528), point(1, 0.528))
    rig.joints.append(("spoiler", s, hinge))
    m = Mesh()
    m.grid([[point(j, 0.528 + 0.189 * q / 6) for q in range(7)] for j in (0, 1)], (176, 188, 199))
    for j in (0, 1):
        m.tube(point(j, 0.53), point(j, 0.717), 0.009, METAL, 6)
    m.tube(point(0, 0.716), point(1, 0.716), 0.011, METAL, 6)
    m.finish(hinge.content, "spoiler panel")


def planform(rig, s, span, end, slab, at, profile):
    a = rig.R * 1.085 / span
    slab(0.039, a, 0, 1, "wing root")
    gap = 0.014 / span
    engine_x = (rig.structure or {}).get("engines", [0.328 * span])
    if "station" in rig.spec:
        engine_x = [rig.spec["station"]]
    for x in engine_x:
        front, high, _ = profile(x / span)
        nacelle(rig, s * x, front, high)
    for b, name, panels in controls(rig):
        slab(a, b, 0.127, 0.721, "wing box")
        # Leave a short, rigid leading edge over the engine pylons.
        cuts = [a, b]
        for x in engine_x:
            for d in (-0.23, 0.23):
                t = (x + d) / span
                if a + gap < t < b - gap:
                    cuts.append(t)
        cuts.sort()
        for left, r in zip(cuts, cuts[1:], strict=False):
            static = any(abs((left + r) * 0.5 * span - x) < 0.23 for x in engine_x)
            div = 1 if static else max(1, round((r - left) / 0.143))
            for i in range(div):
                t1 = left + (r - left) * i / div
                t2 = left + (r - left) * (i + 1) / div
                if rig.jumbo:
                    slab(t1, t2, 0, 0.125, "fixed leading edge")
                    if not static:
                        hinge = Hinge(rig.root, "krueger", at(t1, 0.029, -1), at(t2, 0.029, -1))
                        rig.joints.append(("krueger", s, hinge))
                        leaf = Mesh()
                        leaf.grid(
                            [
                                [
                                    (x, y, z - 0.014)
                                    for x, y, z in [
                                        at(t, 0.029 + 0.091 * j / 8, -1) for j in range(9)
                                    ]
                                ]
                                for t in (t1, t2 - gap)
                            ],
                            METAL,
                        )
                        leaf.finish(hinge.content, "leading edge leaf")
                else:
                    slab(t1, t2 - gap, 0, 0.125, "pylon bridge" if static else "slat", not static)
        for i in range(panels):
            spoiler(rig, s, at, a, b, i, panels)
        split = name == "double flap"
        hinge = slab(a + gap, b - gap, 0.725, 0.89 if split else 1, name, True)
        if split:
            slab(a + gap, b - gap, 0.893, 1, "aft flap", True, hinge.content)
        if panels:
            # A rolled flap nose sits beneath the wing cover in the clean
            # position. During deployment the curved nose defines the slot.
            nose = Mesh()
            rows = []
            for t in (a + gap, b - gap):
                x, y, z = at(t, 0.725)
                tmax = at(t, 0.725, 1)[2] - z
                rows.append(
                    [
                        (x, y + 1.67 * tmax * sin(i * pi / 12), z + tmax * cos(i * pi / 12))
                        for i in range(13)
                    ]
                )
            nose.grid(rows, METAL)
            nose.finish(hinge.content, "flap nose")
            for station in (0.34, 0.82) if b < 0.5 else (0.15, 0.54, 0.91):
                t = a + (b - a) * station
                fairing(rig, hinge, at(t, 0.762, -1), s, profile(t)[2])
        a = b
    for j in range(9):
        slab(a + (end - a) * j / 9, a + (end - a) * (j + 1) / 9, 0, 1, "tip cap")
    y, h, c = profile(end)
    if end < 1:
        winglet(rig, s, end * span, y, h, c)
    x = s * min(end * span, span - 0.073)
    rig.details.tube(
        (x, y, h), (x, y + 0.095, h), 0.07, (249, 47, 26) if s < 0 else (36, 214, 97), 10
    )


def winglet(rig, s, base, y, h, chord):
    """Loft through (span, sweep in chords, rise in m, residual chord, roll)."""
    tip = rig.spec["tip"]
    mesh = Mesh()
    root = (0, 0, 0, 1, 0)
    profiles = {
        "tip": [
            root,
            (0.11, 0.08, 0.083, 0.935, 0.45),
            (0.22, 0.18, 0.229, 0.83, 0.86),
            (0.973, 0.856, 1.48, 0.316, 0.98),
            (1, 0.89, 1.51, 0.28, 0.98),
        ],
        "curved": [
            root,
            (0.23, 0.105, 0.045, 0.91, 0.21),
            (0.48, 0.269, 0.154, 0.786, 0.46),
            (0.71, 0.52, 0.359, 0.57, 0.70),
            (0.91, 0.807, 0.665, 0.288, 0.97),
            (1, 0.972, 0.847, 0.092, 1.08),
        ],
        "sabre": [
            root,
            (0.29, 0.19, 0.133, 0.84, 0.28),
            (0.52, 0.39, 0.436, 0.73, 0.56),
            (0.74, 0.65, 0.989, 0.595, 0.82),
            (0.897, 0.932, 1.718, 0.356, 1.17),
            (1, 1.304, 2.781, 0.056, 1.38),
        ],
        "shark": [
            root,
            (0.39, 0.135, 0.10, 0.889, 0.38),
            (0.57, 0.262, 0.32, 0.775, 0.92),
            (0.74, 0.53, 0.87, 0.64, 1.26),
            (0.959, 1.212, 2.254, 0.259, 1.35),
            (1, 1.32, 2.364, 0.16, 1.35),
        ],
        "blend": [
            root,
            (0.29, 0.11, 0.075, 0.905, 0.26),
            (0.53, 0.242, 0.28, 0.81, 0.76),
            (0.65, 0.422, 0.573, 0.72, 1.22),
            (0.963, 1.46, 2.682, 0.313, 1.43),
            (1, 1.54, 2.756, 0.248, 1.43),
        ],
        "split": [
            root,
            (0.174, 0.1, 0.05, 0.932, 0.4),
            (0.58, 0.56, 1.25, 0.557, 1.11),
            (0.89, 1.015, 2.061, 0.275, 1.16),
            (0.963, 1.158, 2.22, 0.177, 1.14),
        ],
    }
    if tip == "fence":
        high = 1.26 if rig.double else 0.787
        profiles[tip] = [
            (0.58, 0.65, -high * 0.77, 0.205, pi * 0.5),
            (0.38, 0.236, -high * 0.29, 0.688, pi * 0.5),
            (0.32, -0.089, 0, 1.21, pi * 0.5),
            (0.41, 0.145, 0.347 * high, 0.85, pi * 0.5),
            (0.73, 0.786, high, 0.155, pi * 0.5),
        ]
    stacks = [profiles[tip]]
    if tip == "split":
        stacks.append([root, (0.26, 0.195, -0.23, 0.745, -0.85), (1.0, 1.31, -0.725, 0.045, -0.62)])
    for stack in stacks:
        rows = []
        uv = []
        for frac, dy, dz, k, roll in stack:
            row = []
            tex = []
            for f in (1, -1):
                for j in range(17):
                    u = j / 16 if f == 1 else 1 - j / 16
                    thick = (
                        k
                        * chord
                        * (0.019 * (1 - u) + f * 0.062 * (0.024 + 2.58 * sqrt(u) * (1 - u)))
                    )
                    if tip == "fence":
                        thick = 0.023 * f * (0.1 + 3 * sqrt(u) * (1 - u))
                    x = min(rig.S, base + (rig.S - base) * frac - thick * sin(roll))
                    row.append((s * x, y - (dy + u * k) * chord, h + dz + thick * cos(roll)))
                    tex.append(
                        (
                            u,
                            0
                            if stack[-1][2] < 0
                            else (dz - stack[0][2]) / (stack[-1][2] - stack[0][2]),
                        )
                    )
            rows.append(row + [row[0]])
            uv.append(tex + [tex[0]])
        mesh.grid(rows, WHITE, uv, loop=True)
        for i in (0, -1):
            mesh.grid([rows[i][:17], rows[i][-2:16:-1]], WHITE, [uv[i][:17], uv[i][-2:16:-1]])
        for lo, hi in zip(rows, rows[1:], strict=False):
            rig.details.tube(lo[0], hi[0], 0.012, METAL, 7, caps=False)
    mesh.finish(rig.root, "winglet")
