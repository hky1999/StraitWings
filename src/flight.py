"""Local runway axes: x right, y along 05, z height above wheel contact. SI, degrees."""
import math
from dataclasses import dataclass

FLAPS = (0, 1, 2, 5, 10, 15, 25, 30, 40)
KT = 1.94384449
FT = 3.28084
RUNWAY = 3200.
STEP = 1 / 120


def clamp(v, lo, hi):
    return min(hi, max(lo, v))


def slew(now, target, delta):
    return now + clamp(target - now, -delta, delta)


def advance(v, w, pitch, power, bank, flaps, gear, spoilers, stick, lever, trim, dt, lib=math):
    """Airborne point-mass step. Shared with vectorised generation of predictor targets."""
    clip = clamp if lib is math else lib.clip
    angle = lib.degrees(lib.atan2(w, v)) if lib is math else lib.degrees(lib.arctan2(w, v))
    pitch = clip(pitch + (6.5 * stick + .43 * trim - .4 * (pitch - angle - 5)) * dt, -20, 24)
    power = power + (lever - power) * (dt / 2.6)
    aoa = pitch - angle
    cl = (.35 + .84 * (flaps / 40) ** .55 + .087 * clip(aoa, -11, 15))
    cl *= (1 - .6 * spoilers) * clip(1 - .072 * (aoa - 15), .33, 1.)
    cd = .025 + .045 * cl * cl + .065 * flaps / 40 + .017 * gear + .12 * spoilers
    q = .5 * 1.225 * 124.6 * (v * v + w * w) / 62000.
    lift = q * cl * lib.cos(bank * math.pi / 180)
    horizontal = 3.82 * power - q * cd - lift * lib.sin(angle * math.pi / 180)
    return (clip(v + horizontal * dt, 0., 225.),
            clip(w + (lift - 9.81) * dt, -90., 90.), pitch, power)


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

    @classmethod
    def inbound(cls):
        return cls(y=-2250, z=135, v=72, w=-3.77, pitch=2.65, power=.18, lever=.18,
                   trim=0.6, flap_index=7, flaps=30, approach=True, airborne=True)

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
        return (up * (20 if up > 0 else 15),
                max(48 * self.spoilers, 32 * clamp((up - .13) / .87, 0, 1)))

    def step(self, c, dt=STEP):
        if self.end:
            return
        self.lever = clamp(self.lever + c.throttle * .38 * dt, 0., 1.)
        self.trim = clamp(self.trim + c.trim * 1.35 * dt, -4., 6.)
        self.flaps = slew(self.flaps, FLAPS[self.flap_index], dt * 1.6)
        self.gear = slew(self.gear, float(self.gear_down), dt / 6.)
        self.spoilers = slew(self.spoilers, float(self.speedbrake), dt * .9)
        self.elevator = slew(self.elevator, c.stick, 3.2 * dt)
        self.aileron = slew(self.aileron, c.roll, 3 * dt)
        self.rudder = slew(self.rudder, c.rudder, 2.3 * dt)
        v, w, pitch, self.power = advance(
            self.v, self.w, self.pitch, self.power, self.bank, self.flaps, self.gear,
            self.spoilers, self.elevator, self.lever, self.trim, dt)
        ground = not self.airborne
        if ground:
            self.pitch = clamp(self.pitch + dt * (7 * self.elevator * clamp((v-47)/22, 0, 1)
                                                  - 1.5 * self.pitch * (1-abs(self.elevator))), 0, 11)
            self.v = max(0., v - dt * (.14 + 3.7 * c.brake + .8 * self.spoilers))
            self.bank = 0.
            self.yaw += self.rudder * clamp(v * .55, 0, 8) * dt
            if w > 0 and self.v > 50:
                self.airborne = True
                self.touchdown = None
                self.w = w
        else:
            self.v, self.w, self.pitch = v, w, pitch
            self.bank = clamp(self.bank + (self.aileron * 28 - self.bank * .28) * dt, -68, 68)
            turn = math.degrees(9.81 * math.tan(math.radians(self.bank)) / max(self.v, 25))
            self.yaw += (turn + self.rudder * 5) * dt
        self.x += self.v * math.sin(math.radians(self.yaw)) * dt
        self.y += self.v * math.cos(math.radians(self.yaw)) * dt
        self.z += self.w * dt
        if self.airborne and self.z <= 0:
            self.touchdown = -self.w
            self.z = self.w = 0.
            self.airborne = False
            if self.gear < .995:
                self.end = "起落架未放到位"
            elif self.touchdown > 4.5 or abs(self.bank) > 8 or abs(self.pitch) > 12:
                self.end = "接地过重或姿态超限"
            elif not (0 <= self.y <= RUNWAY and abs(self.x) < 22.5):
                self.end = "未在跑道上接地"
        if not self.airborne and not self.end:
            if abs(self.x) > 22.5 or not 0 <= self.y <= RUNWAY:
                self.end = "偏出跑道"
            elif self.approach and self.touchdown is not None and self.v < .5:
                self.end = f"着陆完成   /   接地率 {self.touchdown * 197:.0f} FT/MIN"
                self.success = True
        if max(abs(self.x), abs(self.y)) > 26000 or self.z > 6000:
            self.end = "已离开训练空域"
        if not self.approach and self.airborne and self.z * FT >= 500 and self.gear < .01:
            self.success = True
