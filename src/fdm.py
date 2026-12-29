"""JSBSim rigid-body integrator and pilot-assist laws for the coastal game."""

import math
import os
from pathlib import Path

os.environ.setdefault("JSBSIM_DEBUG", "0")
import jsbsim

from .performance import performance

ROOT = Path(__file__).resolve().parents[1]
M = 0.3048
D = math.pi / 180


class Dynamics:
    def __init__(self, dt, mesh="737-800"):
        self.spec = performance(mesh)
        self.js = j = jsbsim.FGFDMExec(str(ROOT / "assets"))
        j.set_debug_level(0)
        j.set_aircraft_path(str(ROOT / "assets" / "fdm"))
        if not j.load_model(self.spec.model):
            raise RuntimeError(f"Cannot load {self.spec.model}.xml")
        j.set_dt(dt)
        self.dt = dt
        self.samples = 0

    def reset(
        self, v, w, pitch, power, bank, flaps, gear, spoilers, stick, lever, trim, height=150, yaw=0
    ):
        self.power = power
        self.flaps, self.gear, self.brake = flaps, gear, spoilers
        self.stick, self.lever, self.trim = stick, lever, trim
        self.bank = bank
        self.height = height
        self.v = v
        j = self.js
        j.reset_to_initial_conditions(2)
        j["ic/h-sl-ft"] = (height + 3) / M
        j["ic/psi-true-deg"] = yaw % 360
        j["ic/phi-deg"] = bank
        j["ic/theta-deg"] = pitch
        j["ic/vn-fps"] = v * math.cos(yaw * D) / M
        j["ic/ve-fps"] = v * math.sin(yaw * D) / M
        j["ic/vd-fps"] = -w / M
        for k in "pqr":
            j[f"ic/{k}-rad_sec"] = 0
        self.forces(v, height)
        for axis in ("pitch", "roll", "yaw"):
            j[f"sw/{axis}-rate"] = 0.0
        if not j.run_ic():
            raise RuntimeError("JSBSim initial condition failed")

    def forces(self, v, z):
        p = self.spec
        for key, x in (("flaps", self.flaps), ("gear", self.gear), ("spoilers", self.brake)):
            self.js["sw/" + key] = x
        each = p.thrust(v, z) * self.power / (p.engines * 4.448221615)
        for i in range(p.engines):
            self.js[f"external_reactions/fan{i}/magnitude"] = each

    def tick(self, roll=0.0, rudder=0.0):
        j = self.js
        aoa = j["aero/alpha-deg"]
        response = self.spec.response
        self.power += (self.lever - self.power) * self.dt / self.spec.spool
        self.forces(j["velocities/vtrue-fps"] * M, j["position/h-sl-ft"] * M - 3)
        bank = j["attitude/phi-rad"]
        pitch = j["attitude/theta-rad"]
        effective = max(-1.18, min(1.18, bank))
        yaw = (
            9.81 * math.tan(effective) / max(35, j["velocities/vg-fps"] * M)
            + rudder * 0.087 * response
        )
        q = (6.5 * response * self.stick + 0.43 * self.trim - 0.40 * (aoa - 5)) * D
        q -= max(0, pitch - 0.36) * 2 + min(0, pitch + 0.32) * 2
        p = roll * 0.49 * response - 0.28 * bank - 3 * (bank - effective)
        # Convert desired Euler rates to body-axis rates for damped control moments.
        j["sw/roll-rate"] = p - yaw * math.sin(pitch)
        j["sw/pitch-rate"] = q * math.cos(bank) + yaw * math.sin(bank) * math.cos(pitch)
        j["sw/yaw-rate"] = -q * math.sin(bank) + yaw * math.cos(bank) * math.cos(pitch)
        if not j.run():
            raise RuntimeError("JSBSim step failed")
        self.samples += 1

    def read(self):
        j = self.js
        return (
            j["velocities/vg-fps"] * M,
            -j["velocities/v-down-fps"] * M,
            j["position/h-sl-ft"] * M - 3,
            j["attitude/theta-deg"],
            j["attitude/phi-deg"],
            j["attitude/psi-deg"],
            j["velocities/v-east-fps"] * M,
            j["velocities/v-north-fps"] * M,
        )
