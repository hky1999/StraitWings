"""Fixed-load training points. SI except rotation (kt) and aerodynamic angles (deg)."""

import json
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from math import cos, pi, radians, sin, tan
from pathlib import Path

from .airshow import AIRSHOW
from .design import SHAPES

FDM = Path(__file__).resolve().parents[1] / "assets" / "fdm"
DATA = json.loads((FDM / "training.json").read_text("utf8"))
# Variant deltas follow the physical rig, never its current paint.
OPTIONS = {
    "A320-shark": ("A320S", 0.96, 0, 0),
    "A320neo-PW": ("A20NP", 1.0, 0.35, 120.1),
    "A321-shark": ("A321S", 0.96, 0, 0),
    "A321neo-classic": ("A21NP", 1.0, 0.32, 147.3),
    "A321neo-single": ("A21NS", 1.0, 0, 0),
}


def interp(curve, x):
    for (a, left), (b, right) in zip(curve, curve[1:], strict=False):
        if x <= b:
            return left + (right - left) * max(0, x - a) / (b - a)
    return curve[-1][1]


@dataclass(frozen=True)
class Performance:
    mesh: str
    series: str
    span: float
    length: float
    engines: int
    model: str
    rating: float
    mass: float
    area: float
    chord: float
    sweep: float
    thrust_kN: float
    rotate: int
    ref: float
    cd0: float
    induced: float
    gear_drag: float
    spool: float
    response: float
    gear_time: float
    pitch_radius: float

    @property
    def inertia(self):
        ix = self.mass * (self.span * 0.152) ** 2
        iy = self.mass * (self.length * self.pitch_radius) ** 2
        return (ix, iy, 0.931 * (ix + iy))

    @property
    def flare(self):
        return 9.15 / self.response**0.5

    @property
    def alpha_slope(self):
        # Finite swept wing approximation, with taper and compressibility folded into eta.
        ar = self.span**2 / self.area
        return radians(
            2 * pi * ar / (2 + (4 + (ar / 0.95) ** 2 * (1 + tan(radians(self.sweep)) ** 2)) ** 0.5)
        )

    @property
    def polar(self):
        a = self.alpha_slope
        root = 0.31 + 0.04 * (self.area / self.mass) / 0.002
        return (
            (-90, -0.18),
            (-14, root - 12 * a),
            (-9, root - 9 * a),
            (0, root),
            (12, root + 12 * a),
            (15, root + 14 * a),
            (21, root + 10 * a),
            (32, root + 5 * a),
            (90, 0.20),
        )

    def thrust(self, v, z=0):
        return (
            self.engines
            * self.thrust_kN
            * 1000
            * self.rating
            * max(0.58, 1 - 0.00143 * v)
            * max(0.48, 1 - 0.000080 * z)
        )

    def drag(self, cl, flaps, gear, spoilers):
        return (
            self.cd0
            + self.induced * cl**2
            + 0.00155 * flaps
            + self.gear_drag * gear
            + 0.12 * spoilers
        )

    @cached_property
    def approach(self):
        # Equilibrium of lift and body-axis thrust on a 3 degree glideslope
        # about the middle of the approach. Returns flap lift increment and lever.
        q = 0.5 * 1.216 * (self.ref / cos(radians(3))) ** 2 * self.area
        weight = self.mass * 9.80665
        thrust = 0
        for _ in range(6):
            cl = (weight * cos(radians(3)) - thrust * sin(radians(5.65))) / q
            thrust = (q * self.drag(cl, 30, 1, 0) - weight * sin(radians(3))) / cos(radians(5.65))
        return cl - interp(self.polar, 5.65), thrust / self.thrust(self.ref, 68)

    @cached_property
    def flap_curve(self):
        inc, _ = self.approach
        v = self.rotate / 1.94384449 + 4.45
        to = self.mass * 9.80665 / (0.6125 * self.area * v * v) - interp(self.polar, 8.7)
        to = max(0.10, min(0.72 * inc, to))
        return (
            (0, 0),
            (1, to * 0.47),
            (5, to),
            (15, 0.48 * inc + 0.52 * to),
            (30, inc),
            (40, 1.14 * inc),
        )

    def lift(self, aoa, flaps, spoilers):
        return (interp(self.polar, aoa) + interp(self.flap_curve, flaps)) * (1 - 0.6 * spoilers)


@lru_cache(None)
def performance(mesh="737-800"):
    spec = AIRSHOW.get(mesh) or SHAPES[mesh]
    base = Performance(
        mesh,
        **{k: spec[k] for k in ("series", "span", "length", "engines")},
        **(spec.get("training") or DATA[spec["series"]]),
    )
    if mesh not in OPTIONS:
        return base
    name, efficiency, lag, thrust = OPTIONS[mesh]
    return replace(
        base,
        model=name,
        induced=base.induced * efficiency,
        spool=base.spool + lag,
        thrust_kN=thrust or base.thrust_kN,
    )
