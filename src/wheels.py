"""Wheel assemblies shared across the NG and multi-axle bogies. X is the axle."""

from math import cos, sin, tau

from .mesh import Mesh

RUBBER = (24, 27, 32)
SHOULDER = (34, 37, 42)
STEEL = (137, 148, 158)
RIM = (212, 218, 223)
BRAKE = (65, 66, 68)


def pair(m, r, width, y=0, outer=0, segments=32, spacing=None):
    """Twin wheels, stepped hub flanges, recessed bolts, brake packs and treads."""
    for s in (-1, 1):
        x = s * (spacing * 0.5 if spacing else width * 0.74)

        def axle(a, b, rad, col, n=segments, x=x, s=s):
            m.tube((x + s * a * width, y, 0), (x + s * b * width, y, 0), r * rad, col, n)

        def loop(d, t, x=x, s=s):
            return [
                (
                    x + s * d * width,
                    y + r * t * cos(i * tau / segments),
                    r * t * sin(i * tau / segments),
                )
                for i in range(segments + 1)
            ]

        profile = [(-0.51, 0.48), (-0.52, 0.68), (-0.50, 0.84), (-0.43, 0.946), (-0.34, 0.986)]
        for p in (-0.245, -0.082, 0.082, 0.245):
            profile.extend(
                [(p - 0.021, 0.999), (p - 0.016, 0.975), (p + 0.016, 0.975), (p + 0.021, 0.999)]
            )
        profile.extend([(0.34, 0.986), (0.43, 0.946), (0.50, 0.84), (0.52, 0.68), (0.51, 0.48)])
        if segments < 28:
            profile = profile[:5] + [(0, 1)] + profile[-5:]
        m.grid([loop(d, t) for d, t in profile], RUBBER, loop=True)
        m.grid(
            [loop(0.517, 0.60), loop(0.528, 0.62), loop(0.528, 0.67), loop(0.517, 0.69)],
            SHOULDER,
            loop=True,
        )
        axle(-0.55, 0.51, 0.494, STEEL)
        axle(-0.61, -0.54, 0.44, BRAKE, 18)
        axle(-0.64, -0.61, 0.32, STEEL, 18)
        axle(0.51, 0.534, 0.452, RIM)
        if outer == s:
            axle(0.534, 0.589, 0.417, RIM)
            axle(0.586, 0.626, 0.26, STEEL)
            axle(0.626, 0.66, 0.13, RIM, 16)
        else:
            axle(0.534, 0.549, 0.385, BRAKE, 24)
            axle(0.549, 0.592, 0.251, RIM, 20)
            axle(0.592, 0.63, 0.135, STEEL, 16)
            axle(0.63, 0.65, 0.067, (44, 48, 53), 14)
        for j in range(10 if segments >= 28 else 6):
            a = j * tau / (10 if segments >= 28 else 6)
            z = r * 0.325 * sin(a)
            dy = y + r * 0.325 * cos(a)
            m.tube(
                (x + s * 0.528 * width, dy, z),
                (x + s * 0.603 * width, dy, z),
                r * (0.023 if s == outer else 0.052),
                BRAKE if s == outer else RIM,
                7,
            )
        m.box(
            (x + s * 0.534 * width, y + 0.70 * r, 0), (0.008, 0.057 * r, 0.018 * r), (229, 192, 84)
        )
    reach = spacing / 2 if spacing else width * 0.45
    m.tube((-reach, y, 0), (reach, y, 0), r * 0.174, STEEL, 16)


def strut(m, depth, radius, main=True):
    """Sliding chrome piston, upper barrel, collars, scissors and hydraulic lines."""
    z = -depth
    r = radius

    def part(a, b, mult, col):
        m.tube((0, 0, z + a * depth), (0, 0, z + b * depth), mult * r, col, 22)

    part(0, 0.56, 0.76, (135, 151, 164))
    part(0.42, 1, 1.0, RIM)
    for t in (0.11, 0.39, 0.45, 0.76, 0.91):
        part(t, t + 0.046, 1.14 if t > 0.35 else 0.91, STEEL)
    for side in (-1, 1):
        x = r * 0.60 * side
        knuckle = (x, -2.12 * r, z + 0.31 * depth)
        for other in [(x, -0.54 * r, z + 0.13 * depth), (x, -0.64 * r, z + 0.49 * depth)]:
            m.tube(knuckle, other, r * 0.188, RIM, 9)
        m.tube(
            (0, -2.12 * r, z + 0.31 * depth),
            (x * 1.45, -2.12 * r, z + 0.31 * depth),
            r * 0.24,
            STEEL,
            10,
        )
        for i in range(5):

            def hose(k, x=x):
                return (x * 1.31, r * (0.85 + 0.36 * sin(0.8 * k)), z + depth * (0.12 + 0.161 * k))

            m.tube(hose(i), hose(i + 1), 0.009, (40, 43, 47), 6)
    m.tube((0, 0, z * 0.56), (0, -0.55 if main else -0.29, 0), r * 0.33, STEEL, 12)


def bogie(parent, x, y, height, radius, count, ng=False, *, dimensions=None, pitch=0, truck=None):
    main = x != 0
    m = Mesh()
    depth = height - radius
    strut(m, depth, 0.126 if main else 0.078, main)
    if main:
        sign = 1 if x > 0 else -1
        m.tube((0, 0, -depth * 0.56), (-sign * 0.58, 0.14, 0), 0.048, STEEL)
    pitch = pitch or radius * 2.35
    joint = m.finish(parent, "main gear" if main else "nose gear")
    joint.setPos(x, y, height)
    mount = joint
    if count > 1:
        beam = Mesh()
        reach = (count - 1) * pitch * 0.5
        beam.box((0, 0, 0), (0.235, 2 * reach, 0.242), STEEL)
        for s in [-1, 1]:
            beam.tube((0, s * reach, 0), (0, s * 0.19, 0.22), 0.105, RIM, 12)
        mount = beam.finish(joint, "truck beam")
        mount.setZ(-depth)
        if truck is not None:
            truck.append(mount)
    rolls = []
    for j in range(count):
        w = Mesh()
        pair(
            w,
            radius,
            dimensions[1] if dimensions else (0.37 if ng and main else radius * 0.575),
            spacing=dimensions[2] if dimensions else None,
            outer=sign if main and ng else 0,
            segments=36 if ng or not main else 28,
        )
        axle = w.finish(mount, "rolling axle")
        axle.setPos(0, (j - (count - 1) * 0.5) * pitch, 0 if count > 1 else -depth)
        rolls.append((axle, radius))
    if main and ng:
        cover = Mesh()
        for offset, width, clr in ((0.22, 0.66, RIM), (0.18, 0.55, STEEL)):
            cover.box((sign * offset, -0.01, -0.25), (0.034, width, 0.50), clr)
        cover.finish(joint, "strut door")
    return joint, rolls
