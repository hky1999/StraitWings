"""JSBSim rigid-body integrator and pilot-assist laws for the coastal game."""

import math
import os
from pathlib import Path

os.environ.setdefault("JSBSIM_DEBUG", "0")
import jsbsim

ROOT = Path(__file__).resolve().parents[1]
M = 0.3048
D = math.pi / 180


class Dynamics:
    def __init__(self, dt):
        self.js = j = jsbsim.FGFDMExec(None)
        j.set_debug_level(0)
        j.set_aircraft_path(str(ROOT / "assets" / "fdm"))
        if not j.load_model("B738W"):
            raise RuntimeError("Cannot load B738W.xml")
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
        self.forces(pitch - math.degrees(math.atan2(w, v)))
        for axis in ("pitch", "roll", "yaw"):
            j[f"sw/{axis}-rate"] = 0.0
        if not j.run_ic():
            raise RuntimeError("JSBSim initial condition failed")

    def forces(self, aoa):
        j = self.js
        cl = 0.35 + 0.84 * (self.flaps / 40) ** 0.55 + 0.087 * max(-11, min(15, aoa))
        cl *= (1 - 0.60 * self.brake) * max(0.33, min(1, 1 - 0.072 * (aoa - 15)))
        j["sw/cl"] = cl
        j["sw/cd"] = (
            0.025
            + 0.045 * cl * cl
            + 0.065 * self.flaps / 40
            + 0.017 * self.gear
            + 0.12 * self.brake
        )
        j["sw/thrust-lb"] = 53244.0 * self.power

    def tick(self, roll=0.0, rudder=0.0):
        j = self.js
        aoa = j["aero/alpha-deg"]
        self.power += (self.lever - self.power) * self.dt / 2.6
        self.forces(aoa)
        bank = j["attitude/phi-rad"]
        pitch = j["attitude/theta-rad"]
        effective = max(-1.18, min(1.18, bank))
        yaw = 9.81 * math.tan(effective) / max(35, j["velocities/vg-fps"] * M) + rudder * 0.087
        q = (6.5 * self.stick + 0.43 * self.trim - 0.40 * (aoa - 5)) * D
        q -= max(0, pitch - 0.36) * 2 + min(0, pitch + 0.32) * 2
        p = roll * 0.49 - 0.28 * bank - 3 * (bank - effective)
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
