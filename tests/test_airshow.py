"""Independent roster, game dynamics and movable airshow models."""

import unittest

import numpy as np
from panda3d.core import NodePath

from src.airframe import Airframe
from src.airshow import AIRSHOW, MILITARY, find, options
from src.contact import geometry
from src.fleet import FLEET, resolve
from src.flight import Flight
from src.milpaint import plan, vertical
from src.performance import FDM, performance
from tools.build_fdm import render
from tools.check_fdm import trial
from tools.contact_bake import vertices


class AirshowTests(unittest.TestCase):
    def test_isolation(self):
        self.assertFalse(MILITARY.keys() & FLEET.keys())
        self.assertEqual(len(AIRSHOW), 16)
        self.assertEqual(find("su", unit="knights"), ["52", "RF-81706"])
        self.assertEqual(find("飞豹"), ["73177"])
        self.assertEqual(find("j35a"), ["64061"])
        self.assertEqual(resolve("054")["series"], "Su-57")
        self.assertEqual(resolve("RF-81706")["series"], "Su-30SM")
        self.assertNotIn("Su-30MKK", AIRSHOW)
        self.assertEqual(find(unit="rsa"), ["8325", "677"])
        self.assertNotIn("SG-18", MILITARY)
        self.assertEqual(options("M45-07"), ["M45-07"])
        for plane in MILITARY.values():
            self.assertTrue(plane["source"].startswith("https://"))

    def test_sukhoi_markings(self):
        # Compare fixed locations in aircraft coordinates, independent of
        # lighting. The stripe belongs to the dorsal face, not the belly.
        for key in ("52", "RF-81706"):
            image = np.asarray(plan(key))
            h, w = image.shape[0] // 2, image.shape[1]
            upper, lower = image[:h], image[h:]
            red_top = (upper[:, :, 0] > 150) & (upper[:, :, 1] < 100)
            red_bottom = (lower[:, :, 0] > 150) & (lower[:, :, 1] < 100)
            self.assertGreater(red_top.sum(), 3 * red_bottom.sum())
            fin = np.asarray(vertical(MILITARY[key], 1))
            outer, inner = np.split(fin, 2)
            self.assertGreater(np.count_nonzero(outer[:, :, 0] > outer[:, :, 2]), 500)
            self.assertFalse(np.array_equal(inner, outer))
            self.assertGreater(w, 500)
        felon = np.asarray(plan("054"))
        h, w = felon.shape[0] // 2, felon.shape[1]
        # No random light flecks along the inner, upper wing panel.
        ridge = felon[int(0.55 * h) : int(0.72 * h), : int(0.2 * w)]
        self.assertLess(int(ridge.max()), 145)
        # The light strip sits between the star and the grey wingtip cap.
        outer = felon[int(0.71 * h) : int(0.78 * h), int(0.895 * w) : int(0.934 * w)]
        self.assertGreater(float(np.median(outer)), 180)

    def test_every_rig(self):
        root = NodePath("world")
        for key, shape in MILITARY.items():
            with self.subTest(key=key):
                jet = Airframe(root, reg=key)
                mesh = shape["mesh"]
                self.assertEqual(len(jet.fans), shape["engines"])
                self.assertGreater(len(geometry(mesh)["hull"]), 45)
                self.assertTrue(jet.military)
                self.assertEqual(jet.duck, mesh in ("J-10C", "J-20", "Su-30SM", "J-15T"))
                f = Flight(mesh=mesh)
                jet.update(f, 0)
                points = vertices(jet.root)
                self.assertTrue(np.isfinite(points).all())
                self.assertLess(abs(float(points[:, 2].min())), 0.003)
                self.assertGreater(np.ptp(points[:, 0]), shape["span"] * 0.98)
                self.assertGreater(np.ptp(points[:, 1]), shape["length"] * 0.96)
                self.assertGreater(len(points), 5500)
                for gear in [0.75, 0.5, 0.25, 0]:
                    f.gear = gear
                    f.flaps = 40 * gear
                    f.elevator = gear - 0.33
                    jet.update(f, 0.014)
                    self.assertTrue(np.isfinite(vertices(jet.root)).all())
                self.assertGreater(float(vertices(jet.root)[:, 2].min()), 0.20)
                jet.root.removeNode()

    def test_flight_models(self):
        self.assertEqual(len({performance(name).model for name in AIRSHOW}), 16)
        for name in AIRSHOW:
            with self.subTest(name=name):
                p = performance(name)
                self.assertEqual(render(p), (FDM / p.model / (p.model + ".xml")).read_text("utf8"))
                _, roll, _, _, _, _, _, touchdown, sink, runout = trial(name)
                self.assertTrue(0 < roll < 3200)
                self.assertTrue(0 < sink < 4.5)
                self.assertLess(runout + touchdown, 3200)
