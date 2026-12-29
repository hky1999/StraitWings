"""Local runway axes: x right, y along 05, z height above wheel contact. SI, degrees."""

import math
from dataclasses import dataclass, field

from .fdm import Dynamics

FLAPS = (0, 1, 2, 5, 10, 15, 25, 30, 40)
KT = 1.94384449
FT = 3.28084
RUNWAY = 3200.0
STEP = 1 / 120


def clamp(v, lo, hi):
    return min(hi, max(lo, v))


def slew(now, target, delta):
    return now + clamp(target - now, -delta, delta)


def advance(v, w, pitch, power, bank, flaps, gear, spoilers, stick, lever, trim, dt, lib=math):
    """Estimate wheel unloading and acceleration during the runway roll."""
    clip = clamp if lib is math else lib.clip
    angle = lib.degrees(lib.atan2(w, v)) if lib is math else lib.degrees(lib.arctan2(w, v))
    pitch = clip(pitch + (6.5 * stick + 0.43 * trim - 0.4 * (pitch - angle - 5)) * dt, -20, 24)
    power = power + (lever - power) * (dt / 2.6)
    aoa = pitch - angle
    cl = 0.35 + 0.84 * (flaps / 40) ** 0.55 + 0.087 * clip(aoa, -11, 15)
    cl *= (1 - 0.6 * spoilers) * clip(1 - 0.072 * (aoa - 15), 0.33, 1.0)
    cd = 0.025 + 0.045 * cl * cl + 0.065 * flaps / 40 + 0.017 * gear + 0.12 * spoilers
    q = 0.5 * 1.225 * 124.6 * (v * v + w * w) / 62000.0
    lift = q * cl * lib.cos(bank * math.pi / 180)
    horizontal = 3.82 * power - q * cd - lift * lib.sin(angle * math.pi / 180)
    return (
        clip(v + horizontal * dt, 0.0, 225.0),
        clip(w + (lift - 9.81) * dt, -90.0, 90.0),
        pitch,
        power,
    )


@dataclass
class Controls:
    stick: float = 0
    roll: float = 0
    rudder: float = 0
    throttle: float = 0
    trim: float = 0
    brake: bool = False


@dataclass
class Flight:
    x: float = 0
    y: float = 125
    z: float = 0
    v: float = 0
    w: float = 0
    pitch: float = 0
    bank: float = 0
    yaw: float = 0
    power: float = 0
    lever: float = 0
    flap_index: int = 3
    flaps: float = 5
    gear: float = 1
    gear_down: bool = True
    spoilers: float = 0
    speedbrake: bool = False
    elevator: float = 0
    aileron: float = 0
    rudder: float = 0
    trim: float = 0
    approach: bool = False
    airborne: bool = False
    touchdown: float | None = None
    end: str = ""
    success: bool = False
    dynamics: Dynamics | None = field(default=None, repr=False, compare=False)

    @classmethod
    def inbound(cls):
        return cls(
            y=-2250,
            z=135,
            v=72,
            w=-3.77,
            pitch=2.65,
            power=0.18,
            lever=0.18,
            trim=0.6,
            flap_index=7,
            flaps=30,
            approach=True,
            airborne=True,
        )

    @property
    def aoa(self):
        return self.pitch - math.degrees(math.atan2(self.w, self.v))

    @property
    def heading(self):
        return (50 + self.yaw) % 360

    def select_flap(self, inc):
        self.flap_index = clamp(self.flap_index + inc, 0, len(FLAPS) - 1)

    def surfaces(self, side):
        """Right is +1. Positive deflections lift the trailing edge."""
        up = self.aileron * side
        return (
            up * (20 if up > 0 else 15),
            max(48 * self.spoilers, 32 * clamp((up - 0.13) / 0.87, 0, 1)),
        )

    def step(self, c, dt=STEP):
        if self.end:
            return
        self.lever = clamp(self.lever + c.throttle * 0.38 * dt, 0.0, 1.0)
        self.trim = clamp(self.trim + c.trim * 1.35 * dt, -4.0, 6.0)
        self.flaps = slew(self.flaps, FLAPS[self.flap_index], dt * 1.6)
        self.gear = slew(self.gear, float(self.gear_down), dt / 6.0)
        self.spoilers = slew(self.spoilers, float(self.speedbrake), dt * 0.9)
        self.elevator = slew(self.elevator, c.stick, 3.2 * dt)
        self.aileron = slew(self.aileron, c.roll, 3 * dt)
        self.rudder = slew(self.rudder, c.rudder, 2.3 * dt)
        if not self.airborne:
            v, w, _, self.power = advance(
                self.v,
                self.w,
                self.pitch,
                self.power,
                self.bank,
                self.flaps,
                self.gear,
                self.spoilers,
                self.elevator,
                self.lever,
                self.trim,
                dt,
            )
            self.pitch = clamp(
                self.pitch
                + dt
                * (
                    7 * self.elevator * clamp((v - 47) / 22, 0, 1)
                    - 1.5 * self.pitch * (1 - abs(self.elevator))
                ),
                0,
                11,
            )
            self.v = max(0.0, v - dt * (0.14 + 3.7 * c.brake + 0.8 * self.spoilers))
            self.bank = 0.0
            self.yaw += self.rudder * clamp(v * 0.55, 0, 8) * dt
            if w > 0 and self.v > 50:
                self.airborne = True
                self.touchdown = None
                self.w = w
            self.x += self.v * math.sin(math.radians(self.yaw)) * dt
            self.y += self.v * math.cos(math.radians(self.yaw)) * dt
            self.z += self.w * dt
        else:
            if self.dynamics is None:
                self.dynamics = Dynamics(dt)
                self.dynamics.reset(
                    self.v,
                    self.w,
                    self.pitch,
                    self.power,
                    self.bank,
                    self.flaps,
                    self.gear,
                    self.spoilers,
                    self.elevator,
                    self.lever,
                    self.trim,
                    self.z,
                    self.yaw,
                )
            dyn = self.dynamics
            dyn.flaps, dyn.gear, dyn.brake = self.flaps, self.gear, self.spoilers
            dyn.stick, dyn.lever, dyn.trim = self.elevator, self.lever, self.trim
            dyn.tick(self.aileron, self.rudder)
            self.power = dyn.power
            self.v, self.w, self.z, self.pitch, self.bank, self.yaw, east, north = dyn.read()
            self.x += east * dt
            self.y += north * dt
        if self.airborne and self.z <= 0:
            self.dynamics = None
            self.touchdown = -self.w
            self.z = self.w = 0.0
            self.airborne = False
            if self.gear < 0.995:
                self.end = "起落架未放到位"
            elif self.touchdown > 4.5 or abs(self.bank) > 8 or abs(self.pitch) > 12:
                self.end = "接地过重或姿态超限"
            elif not (0 <= self.y <= RUNWAY and abs(self.x) < 22.5):
                self.end = "未在跑道上接地"
        if not self.airborne and not self.end:
            if abs(self.x) > 22.5 or not 0 <= self.y <= RUNWAY:
                self.end = "偏出跑道"
            elif self.approach and self.touchdown is not None and self.v < 0.5:
                self.end = f"着陆完成   /   接地率 {self.touchdown * 197:.0f} FT/MIN"
                self.success = True
        if max(abs(self.x), abs(self.y)) > 26000 or self.z > 6000:
            self.end = "已离开训练空域"
        if not self.approach and self.airborne and self.z * FT >= 500 and self.gear < 0.01:
            self.success = True
