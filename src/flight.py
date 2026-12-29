"""Local runway axes: x right, y along 05, z height above wheel contact. SI, degrees."""

import json
import math
from dataclasses import dataclass, field

from .airshow import AIRSHOW
from .contact import cause, geometry, pivot, support, wheel_plane
from .fdm import Dynamics
from .mesh import ROOT
from .performance import performance
from .structure import bending, up

ROLLOUT = json.loads((ROOT / "web/assets/rollout.json").read_text("utf8"))
DISPLAY_ROLLOUT = (2.6, 0.52, 0.8, 0, 0, 0.46)

FLAPS = (0, 1, 2, 5, 10, 15, 25, 30, 40)


def flap_settings(mesh):
    if mesh == "747-8":
        return (0, 1, 5, 10, 20, 25, 30)
    if mesh in ("787-8", "787-9"):
        return (0, 1, 5, 15, 20, 25, 30)
    return FLAPS


KT = 1.94384449
FT = 3.28084
RUNWAY = 3200.0
STEP = 1 / 120


def clamp(v, lo, hi):
    return min(hi, max(lo, v))


def slew(now, target, delta):
    return now + clamp(target - now, -delta, delta)


def advance(f, dt):
    """Wheel-constrained ground run using the same polar and load as JSBSim."""
    p = f.spec
    f.power += (f.lever - f.power) * dt / p.spool
    cl = p.lift(f.pitch, f.flaps, f.spoilers)
    cd = p.drag(cl, f.flaps, f.gear, f.spoilers)
    q = 0.6125 * p.area * f.v**2 / p.mass
    thrust = p.thrust(f.v) * f.power / p.mass
    angle = math.radians(f.pitch)
    return f.v + dt * (thrust * math.cos(angle) - q * cd), dt * (
        q * cl + thrust * math.sin(angle) - 9.80665
    )


@dataclass
class Controls:
    stick: float = 0
    roll: float = 0
    rudder: float = 0
    throttle: float = 0
    trim: float = 0
    brake: bool = False
    autobrake: bool = False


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
    flap_index: int = -1
    flaps: float = 5
    gear: float = 1
    gear_down: bool = True
    spoilers: float = 0
    speedbrake: bool = False
    reverse: float = 0
    reverse_power: float = 0
    reverse_armed: bool = True
    deployed: bool = False
    ground_time: float = 0
    rollout: float = 0
    wheel_brake: float = 0
    elevator: float = 0
    aileron: float = 0
    rudder: float = 0
    trim: float = 0
    approach: bool = False
    airborne: bool = False
    touchdown: float | None = None
    end: str = ""
    impact: tuple | None = None
    wheel_hit: bool = False
    closing: float = 0
    damage_time: float = 0
    flex: float = 0
    flex_rate: float = 0
    rotation: float | None = None
    success: bool = False
    dynamics: Dynamics | None = field(default=None, repr=False, compare=False)

    mesh: str = "737-800"

    def __post_init__(self):
        if self.flap_index < 0:
            self.flap_index = flap_settings(self.mesh).index(5)

    @property
    def flap_target(self):
        return flap_settings(self.mesh)[self.flap_index]

    @property
    def spec(self):
        return performance(self.mesh)

    @classmethod
    def inbound(cls, mesh="737-800"):
        p = performance(mesh)
        power = p.approach[1]
        return cls(
            y=-2250,
            z=135,
            mesh=mesh,
            v=p.ref,
            w=-p.ref * math.tan(math.radians(3)),
            pitch=2.65,
            power=power,
            lever=power,
            trim=0.6,
            flap_index=flap_settings(mesh).index(30),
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
        self.flap_index = clamp(self.flap_index + inc, 0, len(flap_settings(self.mesh)) - 1)

    def surfaces(self, side):
        """Right is +1. Positive deflections lift the trailing edge."""
        up = self.aileron * side
        return (
            up * (20 if up > 0 else 15),
            max(48 * self.spoilers, 32 * clamp((up - 0.13) / 0.87, 0, 1)),
        )

    @property
    def tail_limit(self):
        return geometry(self.mesh)["limit"]

    def strike(self, reason, point, previous=None, *, wheel=False):
        self.wheel_hit = wheel
        self.closing = -self.w
        if previous:
            pitch, bank, dt = previous
            velocity = (
                sum(
                    (b - a) * r
                    for a, b, r in zip(
                        up(pitch, bank), up(self.pitch, self.bank), point, strict=True
                    )
                )
                / dt
            )
            self.closing -= velocity
        self.closing = max(0, self.closing)
        self.end = reason
        self.success = self.airborne = False
        self.dynamics = None
        self.impact = tuple(point)
        self.touchdown = -self.w
        self.w = 0
        self.z = max(0, self.z)

    def step(self, c, dt=STEP):
        if self.end:
            return
        previous = (self.pitch, self.bank, dt)
        self.lever = clamp(self.lever + c.throttle * 0.38 * dt, 0.0, 1.0)
        self.trim = clamp(self.trim + c.trim * 1.35 * dt, -4.0, 6.0)
        p = self.spec
        self.flaps = slew(self.flaps, self.flap_target, dt * 1.6 * math.sqrt(p.response))
        self.gear = slew(self.gear, float(self.gear_down), dt / p.gear_time)
        target, spoiler_time, sleeve_time, strength, idle_kt, delay = (
            DISPLAY_ROLLOUT if self.mesh in AIRSHOW else ROLLOUT[p.series]
        )
        landed = self.touchdown is not None and not self.airborne and self.gear > 0.99
        idle = landed and self.lever < 0.06
        if landed:
            self.ground_time += dt
            self.rollout += self.v * dt
            if idle and not self.deployed and self.v > 12 and self.ground_time >= 0.12:
                self.deployed = self.speedbrake = True
            elif self.lever > 0.16:
                self.deployed = self.speedbrake = False
        self.spoilers = slew(
            self.spoilers, float(self.speedbrake), dt / (spoiler_time if landed else 0.9)
        )
        release = (
            strength > 0
            and idle
            and self.reverse_armed
            and self.ground_time > 0.38
            and self.v * KT > 32
        )
        self.reverse = slew(self.reverse, float(release), dt / sleeve_time)
        demand = (
            clamp((self.v * KT - idle_kt + 14) / 14, 0.08, 1)
            if release and self.reverse >= 0.96
            else 0
        )
        self.reverse_power = slew(
            self.reverse_power, demand, dt / (1.65 if demand > self.reverse_power else 0.88)
        )
        self.elevator = slew(self.elevator, c.stick, 3.2 * dt)
        self.aileron = slew(self.aileron, c.roll, 3 * dt)
        self.rudder = slew(self.rudder, c.rudder, 2.3 * dt)
        if not self.airborne:
            v, w = advance(self, dt)
            bending(self, 1 + w / (9.80665 * dt), dt)
            if self.elevator > 0.1 and v * KT > p.rotate - 30 and self.rotation is None:
                self.rotation = v * KT
            if self.pitch < 0.1 and self.elevator <= 0:
                self.rotation = None
            # A normal rotation eases as the tail approaches the runway. Early
            # rotation still has full authority and can run out of clearance.
            early = self.rotation is not None and self.rotation < p.rotate - 5
            gain = (
                6.5 if early else 3.6 * clamp((self.tail_limit - self.pitch - 1.05) / 2.5, 0.035, 1)
            )
            rotation_rate = gain * p.response * self.elevator * clamp(
                (v - p.rotate / KT + 18) / 16, 0, 1
            ) - 1.5 * self.pitch * (1 - abs(self.elevator))
            self.pitch = clamp(self.pitch + dt * rotation_rate, 0, self.tail_limit)
            if self.pitch >= self.tail_limit:
                self.strike(
                    "起飞擦尾" if not landed else "滑跑擦尾",
                    geometry(self.mesh)["tail"],
                    (self.pitch - dt * rotation_rate, self.bank, dt),
                )
                return
            load = clamp(-w / (dt * 9.80665), 0.08, 1)
            drag = strength * self.reverse_power * self.reverse * clamp(v / 48, 0, 1) if idle else 0
            capacity = 4.16 * load
            brake = float(c.brake)
            if not brake and c.autobrake and idle and self.ground_time > delay:
                demand = target * clamp((self.ground_time - delay) / 1.15, 0, 1)
                brake = clamp((demand + (v - self.v) / dt - 0.14 - drag) / capacity, 0, 1)
            self.wheel_brake = slew(self.wheel_brake, brake, dt * 1.8)
            self.v = max(0, v - dt * (0.14 + capacity * self.wheel_brake + drag))
            self.bank = 0.0
            self.yaw += self.rudder * clamp(v * 0.55 * p.response, 0, 8) * dt
            if w > 0 and self.v > 50:
                self.airborne = True
                self.touchdown = None
                self.reverse = self.reverse_power = self.wheel_brake = 0
                self.reverse_armed = True
                self.deployed = False
                self.w = w
            self.x += self.v * math.sin(math.radians(self.yaw)) * dt
            self.y += self.v * math.cos(math.radians(self.yaw)) * dt
            self.z += self.w * dt
        else:
            if self.dynamics is None:
                self.dynamics = Dynamics(dt, self.mesh)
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
            if self.rotation is not None and self.z < 2 and dyn.stick > 0:
                dyn.stick *= clamp(0.22 + self.z * 0.45, 0.22, 1)
            else:
                self.rotation = None
            dyn.tick(self.aileron, self.rudder)
            self.power = dyn.power
            self.v, self.w, self.z, self.pitch, self.bank, self.yaw, east, north = dyn.read()
            # JSBSim computes the aerodynamic force in the body frame.
            bending(self, -dyn.js["forces/fbz-aero-lbs"] * 4.448221615 / (p.mass * 9.80665), dt)
            self.x += east * dt
            self.y += north * dt
        if self.airborne and self.z < max(p.span, p.length) * 0.65:
            origin = self.z + pivot(self)
            floor, point = support(self.mesh, self.pitch, self.bank, self.flex)
            if origin <= floor:
                self.strike(cause(self, point), point, previous)
                return
            if (
                self.gear >= 0.995
                and (abs(self.bank) > 8 or self.pitch < -3)
                and origin <= wheel_plane(self.mesh, self.pitch, self.bank)
            ):
                self.strike(
                    "接地姿态超限",
                    wheel_plane(self.mesh, self.pitch, self.bank, point=True),
                    previous,
                    wheel=True,
                )
                return
        if self.airborne and self.z <= 0:
            self.dynamics = None
            self.touchdown = -self.w
            self.rollout = self.ground_time = 0
            self.rotation = None
            if self.gear < 0.995:
                self.strike("起落架未放到位", point, previous)
                return
            if self.touchdown > 4.5 or abs(self.bank) > 8 or self.pitch < -3 or self.pitch > 12:
                self.strike(
                    "接地过重或姿态超限",
                    wheel_plane(self.mesh, self.pitch, self.bank, point=True),
                    previous,
                    wheel=True,
                )
                return
            self.z = self.w = 0.0
            self.airborne = self.success = False
            if not (0 <= self.y <= RUNWAY and abs(self.x) < 22.5):
                self.end = "未在跑道上接地"
        if not self.airborne and not self.end:
            if abs(self.x) > 22.5 or not 0 <= self.y <= RUNWAY:
                self.end = "偏出跑道"
            elif self.approach and self.touchdown is not None and self.v < 0.5:
                self.end = f"着陆完成   /   接地率 {self.touchdown * 197:.0f} FT/MIN   /   滑跑 {self.rollout:.0f} m"
                self.success = True
        if max(abs(self.x), abs(self.y)) > 26000 or self.z > 6000:
            self.end = "已离开训练空域"
        if not self.approach and self.airborne and self.z * FT >= 500 and self.gear < 0.01:
            self.success = True
