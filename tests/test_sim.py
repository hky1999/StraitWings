import unittest

import numpy as np
from panda3d.core import NodePath

from src.airframe import Airframe
from src.flight import FLAPS, KT, STEP, Controls, Flight
from src.predict import BATCH, SCENARIOS, Predictor, features


class Simulation(unittest.TestCase):
    def test_departure(self):
        f = Flight()
        for _ in range(round(55 / STEP)):
            f.step(Controls(stick=int(f.v * KT > 145 and f.pitch < 10), throttle=1))
            if f.airborne:
                f.gear_down = False
            if f.success:
                break
        self.assertTrue(f.success)
        self.assertLess(f.y, 3200)
        self.assertEqual(f.gear, 0)

    def test_approach_flare_and_stop(self):
        f = Flight.inbound()
        started = None
        for i in range(round(65 / STEP)):
            if f.z < 9.15 and started is None:
                started = i
            f.step(
                Controls(
                    stick=int(started is not None and (i - started) * STEP < 0.65),
                    throttle=-int(started is not None),
                    brake=not f.airborne,
                )
            )
        self.assertTrue(f.success)
        self.assertLess(f.touchdown, 3.0)
        self.assertTrue(0 < f.y < 3200)

    def test_landing_failures(self):
        for c in [dict(gear=0), dict(bank=12), dict(w=-8), dict(x=40)]:
            f = Flight.inbound()
            f.z = 0.01
            f.y = 200
            for k, v in c.items():
                setattr(f, k, v)
            f.step(Controls())
            self.assertTrue(f.end)
            self.assertFalse(f.success)

    def test_jsbsim_turn(self):
        f = Flight.inbound()
        for _ in range(120):
            f.step(Controls(roll=1, rudder=0.2))
        self.assertEqual(f.dynamics.samples, 120)
        self.assertGreater(f.bank, 10)
        self.assertAlmostEqual(f.dynamics.js["metrics/bw-ft"] * 0.3048, 35.79, places=3)
        self.assertAlmostEqual(f.dynamics.js["metrics/Sw-sqft"] * 0.3048**2, 124.6, places=2)

    def test_controls(self):
        f = Flight()
        f.select_flap(20)
        self.assertEqual(FLAPS[f.flap_index], 40)
        f.step(Controls(roll=1, rudder=-1, stick=1))
        self.assertLess(f.flaps, 5.1)
        for _ in range(120):
            f.step(Controls(roll=1, rudder=-1, stick=1))
        self.assertEqual(f.surfaces(1), (20, 32))
        self.assertEqual(f.surfaces(-1), (-15, 0))
        self.assertEqual(f.rudder, -1)
        self.assertEqual(f.elevator, 1)

    def test_geometry_and_hinges(self):
        p = Airframe(NodePath("test"))
        self.assertEqual(p.root.getTag("model_source"), "Blender")
        self.assertFalse(p.root.find("**/Spinner spiral*").isEmpty())
        f = Flight(flaps=0)
        p.update(f, 0)
        lo, hi = p.root.getTightBounds()
        for actual, ref in zip(hi - lo, (35.79, 39.47, 12.55), strict=False):
            self.assertAlmostEqual(actual, ref, delta=0.045)
        f.elevator = f.aileron = f.rudder = 1
        f.trim = 2
        f.flaps = 30
        p.update(f, STEP)
        for w in p.wings:
            for h in (p.fin, w.aileron, w.trim, w.elevator, w.flaps[0][0], w.slats[-1]):
                self.assertGreater(h.node.getQuat().getAngle(), 1)

    def test_cpu_fallback_batch(self):
        p = Predictor("CPU")
        y = p.run(features(Flight.inbound()))
        self.assertEqual(y.shape, (SCENARIOS, BATCH, 3))
        self.assertTrue(np.isfinite(y).all())
        self.assertLess(y[0, 0, 0], -5)
        self.assertGreater(y[0, 0, 0], -25)


if __name__ == "__main__":
    unittest.main()
