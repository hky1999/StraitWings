"""Elastic bending in flight and local, irreversible contact damage. SI units.

A single damped mode at the contact point, with linear strain hardening.
All material parameters are game tuning values, not aircraft strength data.
"""

import json
from math import cos, hypot, radians, sin, sqrt

import numpy as np

from .airshow import AIRSHOW
from .design import SHAPES
from .mesh import ROOT

MODES = json.loads((ROOT / "web/assets/elasticity.json").read_text("utf8"))
RATE = 240


def up(pitch, bank):
    a, b = radians(pitch), radians(bank)
    return (-sin(b) * cos(a), sin(a), cos(b) * cos(a))


def bending(f, lift_g, dt):
    """First symmetric wing mode, driven by normal load. Zero at the parked datum."""
    p = f.spec
    half = p.span * 0.5
    soft = p.series.startswith(("787", "A350"))
    omega = 10.4 * sqrt(17.9 / half)
    target = (
        half
        * (0.016 if f.mesh in AIRSHOW and p.length < 30 else 0.071 if soft else 0.042)
        * max(-0.55, min(2.2, lift_g))
    )
    f.flex_rate += dt * (omega**2 * (target - f.flex) - 1.10 * omega * f.flex_rate)
    f.flex += dt * f.flex_rate


def beam(x, y, span, length):
    # Cantilever with a point load. Exclude the tailplane and lock the wing box.
    t = np.clip((np.abs(x) / span - 0.072) / 0.428, 0, 1)
    return (y > -0.29 * length) * (0.5 * t * t * (3 - t))


def mode(f):
    if f.wheel_hit:
        return "gear"
    x, y, _ = f.impact
    if abs(x) > 0.28 * f.spec.span:
        return "wing"
    if y < -0.18 * f.spec.length:
        return "tail"
    if y > 0.28 * f.spec.length:
        return "nose"
    if abs(x) > 0.10 * f.spec.span:
        return "engine"
    return "belly"


def compression(f):
    """Integrate once. Return metres of deflection sampled at RATE, independent of FPS."""
    kind = mode(f)
    prop = MODES[kind]
    p = f.spec
    x, y, z = f.impact
    width = (AIRSHOW.get(f.mesh) or SHAPES[f.mesh])["width"]
    scale = width / 3.76
    # Effective mass along the contact normal: inverse mass plus inverse
    # rotational inertia about the contact point. Body axes are right, forward, up.
    ix, iy, iz = p.inertia
    nx, ny, nz = up(f.pitch, f.bank)
    z -= width * 0.78
    inv = (
        1 / p.mass
        + (y * nz - z * ny) ** 2 / iy
        + (z * nx - x * nz) ** 2 / ix
        + (x * ny - y * nx) ** 2 / iz
    )
    # Beam stiffness scales with the transverse dimension for similar airframes.
    omega = prop["omega"] * sqrt(min(2.25, max(0.25, prop["refKg"] * scale * inv)))
    velocity = hypot(f.closing, prop["shear"] * f.v)
    limit = prop["limitM"] * (p.span / 35.79 if kind == "wing" else scale)
    threshold = prop["yieldM"] * scale
    pos = plastic = 0.0
    samples = [0.0]
    for _ in range(RATE):
        velocity -= (omega**2 * (pos - plastic) + 0.54 * omega * velocity) / RATE
        pos += velocity / RATE
        if pos >= limit:
            pos, velocity = limit, 0.0
        # One-sided return mapping. Unloading is elastic about the new rest length.
        plastic = max(plastic, (pos - threshold) / (1 + prop["hardening"]))
        samples.append(max(0, pos))
        if velocity <= 0 and pos <= plastic:
            break
    samples[-1] = plastic
    return samples


def displacement(f, xyz):
    """Continuous body-space displacement per metre of compression, including trim."""
    x, y, z = xyz.T
    a, b, c = f.impact
    side = 1 if a >= 0 else -1
    width = (AIRSHOW.get(f.mesh) or SHAPES[f.mesh])["width"]
    p = f.spec
    dx, dy, dz = (x - a) / width, (y - b) / width, (z - c) / width
    kind = mode(f)
    nx, ny, nz = up(f.pitch, f.bank)
    if kind == "wing":
        u = np.clip((side * x - 0.095 * p.span) / (0.405 * p.span), 0, 1)
        q = (0.5 * u * u * (3 - u)) * (y > -0.29 * p.length)
        # An oblique strike folds the outer panel inward and back. The
        # compressive component buckles it even in a near-vertical bank.
        buckle = np.maximum(0, u - 0.66) ** 2 * 8
        return np.column_stack(
            (
                q * nx * 0.78 - side * buckle * 0.16,
                q * (ny * 0.36 - 0.54),
                q * (0.66 + 0.28 * nz) + 0.36 * buckle,
            )
        )
    if kind == "nose":
        u = np.clip((y / p.length - 0.255) / 0.245, 0, 1)
        q = u**3
        # Collapse longitudinally, with a circumferential crease in the frames.
        # Ring spacing follows diameter. Creases grow toward the nose and
        # skew under lateral loading instead of scaling the whole flight deck.
        fold = 0.216 * np.sin(18.0 * dy + 2.9 * dx + 1.3 * dz) * q
        return np.column_stack(
            (
                q * 0.18 * nx + fold * x / width * 2.35,
                -q * 0.94,
                q * (0.66 - 0.78 * dz) + fold * (z / width - 0.70) * 2.35,
            )
        )
    if kind == "gear":
        # Both mains share the load on a level touchdown, only the low bogie
        # strokes on a banked touchdown. Keep the tyre close to circular.
        if abs(f.bank) < 2 and abs(a) > 0.01:
            dx = (np.abs(x) - abs(a)) / width
        q = np.clip(1 - (dx / 0.46) ** 2 - (dy / 0.75) ** 2, 0, 1) ** 2
        q *= np.clip(1.52 - 2.4 * z / width, 0, 1)
        return np.column_stack((q * nx * 0.55, -q * 0.32, q))
    sx, sy, sz = {
        "engine": (0.50, 0.94, 0.62),
        "tail": (0.51, 1.18, 0.45),
        "belly": (0.67, 1.15, 0.51),
    }[kind]
    q = np.clip(1 - (dx / sx) ** 2 - (dy / sy) ** 2 - (dz / sz) ** 2, 0, 1) ** 2
    pleat = 0.105 * np.sin(dy * 14 + dx * 5)
    return np.column_stack((q * (nx + 0.44 * dx), q * (ny - 0.29 + pleat), q * (nz + pleat)))
