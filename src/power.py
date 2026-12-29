"""Forward stations, inlet sections, fan discs and pylons for turbofan installations."""

from math import cos, sin, tau

from .joints import ALLOY, DARK, METAL, TIRE
from .mesh import WHITE, Mesh


def nacelle(rig, x, front, high):
    r = rig.spec["diameter"] * 0.5
    low = 0.44 if not rig.wide else 0.68
    z = max(r + low, high - 0.96 * r)
    y = front + 1.57 * r
    engine = rig.spec.get("engine")
    if "inlet" in rig.spec:
        y = rig.spec["length"] * 0.5 - rig.spec["inlet"]
        z = rig.spec["axis"]
    if "inlets" in rig.spec:
        index = rig.structure["engines"].index(abs(x))
        y = rig.L * 0.5 - rig.spec["inlets"][index]
        z = (2.83, 3.59)[index]
    blades = rig.spec.get("blades", 22)
    rotor_radius = rig.spec.get("fan", 1.57 * r) / (2 * r)
    throat = rotor_radius + 0.017
    stretch = {
        "LEAP-1B": 1.29,
        "LEAP-1C": 1.32,
        "LEAP-1A": 1.24,
        "PW1127G-JM": 1.34,
        "CFM56-5B": 1.11,
    }.get(engine, 1)
    rig.engine_pos = getattr(rig, "engine_pos", (abs(x), y, z))
    m = Mesh()

    def ring(u, v, scallop=0):
        return [
            (
                x + r * v * sin(i * tau / 60),
                y - stretch * r * (u + scallop * (i % 3 == 0)),
                z + r * v * cos(i * tau / 60),
            )
            for i in range(61)
        ]

    def bands(profile, color):
        m.grid([ring(*p) for p in profile], color, loop=True)

    # Named node for material changes on the same airframe.
    cowling = Mesh()
    scallop = (
        0.14
        if rig.spec["series"].startswith("787")
        or rig.spec["series"] == "747-8"
        or engine == "LEAP-1B"
        else 0
    )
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
    cowling.finish(rig.root, "cowling")
    bands(
        [(0.25, throat + 0.019), (0.046, throat + 0.046), (0, 0.9), (0.032, 0.932), (0.15, 0.961)],
        METAL,
    )
    bands([(0.25, throat + 0.019), (0.586, throat)], DARK)
    bands([(2.3, 0.86, scallop), (2.33, 0.797, scallop), (2.06, 0.674), (2, 0.502)], TIRE)
    bands([(2.02, 0.604), (2.89, 0.506), (3.06, 0.452), (3.01, 0.40)], METAL)
    bands([(3.01, 0.4), (2.97, 0.035)], TIRE)
    bands([(2.94, 0.321), (3.5, 0.045)], DARK)
    for u, v in ((0.78, 1.002), (1.64, 0.981), (2.089, 0.897)):
        bands([(u, v), (u + 0.017, v)], METAL)
    m.tube(
        (x, y - stretch * 0.62 * r, z),
        (x, y - stretch * 0.58 * r, z),
        (throat + 0.012) * r,
        TIRE,
        44,
    )
    fan = Mesh()
    for i in range(blades):
        a = tau * i / blades
        fan.grid(
            [
                [
                    (
                        sin(a + t + j * 4.35 / blades) * v * r,
                        (j * 0.066 - 0.04) * r,
                        cos(a + t + j * 4.35 / blades) * v * r,
                    )
                    for j in (0, 1)
                ]
                for v, t in (
                    (0.18, 0),
                    (0.52, 0.176),
                    (rotor_radius, 0.275 if blades > 24 else 0.385),
                )
            ],
            METAL,
        )
    fan.tube((0, 0, 0), (0, 0.25 * r, 0), 0.23 * r, DARK, 28, 0.051 * r)
    fan.tube((0, 0.22 * r, 0), (0, 0.26 * r, 0), 0.057 * r, ALLOY, 12)
    rotor = fan.finish(rig.root, "fan")
    rotor.setPos(x, y - stretch * 0.532 * r, z)
    rig.fans.append(rotor)

    def section(side):
        return [
            (x + side * 0.128 * r, y - u * r * stretch, w)
            for u, w in [
                (0.66, z + 0.92 * r),
                (1.52, max(high + 0.04 * r, z + 1.06 * r)),
                (2.35, max(high - 0.025 * r, z + 0.94 * r)),
                (3.91, high - 0.241 * r),
                (2.47, z + 0.522 * r),
                (1.69, z + 0.78 * r),
            ]
        ]

    for s in (-1, 1):
        m.grid([section(s)[:3], section(s)[::-1][:3]], ALLOY)
    m.grid([section(s) + section(s)[:1] for s in (-1, 1)], ALLOY)
    m.finish(rig.root, "nacelle").setTag("engine", engine or "generic")
