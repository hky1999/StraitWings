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
        self.assertEqual(find("歼-20"), ["61223"])
        self.assertEqual(find("歼35"), ["J35-N", "64061"])
        self.assertEqual(find("歼轰7"), ["73177"])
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

    def test_twin_jet_detail_clearances(self):
        for key in ("61223", "J35-N", "64061"):
            with self.subTest(key=key):
                jet = Airframe(NodePath("world"), reg=key)

                def parts(name, root=jet.root):
                    return list(root.findAllMatches("**/" + name))

                for part in ("canopy rails", "seat and instrument hood", "chin glazing"):
                    self.assertEqual(len(parts(part)), 1)
                self.assertFalse(parts("canopy")[0].getDepthWrite())
                self.assertEqual(len(parts("inlet lips")), 2)
                self.assertEqual(len(parts("nozzle petals")), 2)
                # The aft taper must clear the insides of both nozzles.
                start = 0.92 if key == "61223" else 0.914 if key == "J35-N" else 0.916
                inner = jet.spec["stations"][0] - (0.609 if key == "61223" else 0.528) * 0.835
                for t in np.linspace(start, jet.sections[-1][0], 20):
                    self.assertLess(jet.body(t, np.pi / 2, 1)[0], inner)
                for command in (-1, 0, 1):
                    f = Flight(mesh=jet.series, gear=0, airborne=True)
                    f.elevator = command
                    jet.update(f, 0.01)
                    for panel in parts("all moving stabilizer"):
                        lo, hi = panel.getTightBounds(jet.root)
                        self.assertGreater(max(lo.x, -hi.x), jet.spec["stations"][0] + 0.42)
                self.assertEqual(len(parts("all moving stabilizer")), 0 if jet.duck else 2)
                jet.root.removeNode()

    def test_cockpit_openings_and_intake_lips(self):
        def coords(node):
            data = node.node().getGeom(0).getVertexData()
            stride = data.getFormat().getArray(0).getStride() // 4
            return np.frombuffer(data.getArray(0), np.float32).reshape(-1, stride)[:, :3]

        for key, a in MILITARY.items():
            if a["family"] in ("transport", "badger"):
                continue
            with self.subTest(key=key):
                jet = Airframe(NodePath("world"), reg=key)
                glass = coords(jet.root.find("**/canopy")).reshape(jet.opening.STEPS + 1, -1, 3)
                tub = coords(jet.root.find("**/cockpit tub"))[: len(glass) * 10].reshape(-1, 10, 3)
                np.testing.assert_allclose(glass[:, (0, -1)], tub[:, (0, -1)], atol=1e-5)
                self.assertEqual(len(jet.root.findAllMatches("**/ejection seat")), a["seats"])
                # Both outside rails land on the cut hull, with no skin under the glass.
                for node in jet.root.findAllMatches("**/airshow hull"):
                    hull = coords(node).reshape(-1, 31, 3)
                    edge = glass[:, 0 if node.getTag("side") == "1" else -1]
                    i = int(np.argmin(np.abs(hull[:, 0, 1] - edge[0, 1])))
                    np.testing.assert_allclose(hull[i : i + len(edge), 0], edge, atol=1e-5)
                    self.assertGreater(tub[len(tub) // 2, 0, 2] - tub[len(tub) // 2, 5, 2], 0.36)
                intakes = jet.root.findAllMatches("**/inlet lips")
                self.assertEqual(len(intakes), a["engines"])
                if key in ("8325", "054"):
                    # On 054 the lower lip projects forward, on the SG it recedes.
                    for node in intakes:
                        lip = coords(node)[:33]
                        out = lip[4, 1] - lip[20, 1]
                        self.assertGreater(out if key == "8325" else -out, 0.15)
                        self.assertGreater(float(np.ptp(lip[:, 2])), 0.93)
                jet.root.removeNode()

    def test_every_rig(self):
        root = NodePath("world")
        for key, shape in MILITARY.items():
            with self.subTest(key=key):
                jet = Airframe(root, reg=key)
                mesh = shape["mesh"]
                self.assertEqual(len(jet.fans), shape["engines"])
                if not jet.large:
                    bodies = jet.root.findAllMatches("**/nozzle petals")
                    self.assertEqual(len(bodies), shape["engines"])
                    self.assertFalse(jet.root.find("**/canopy").isEmpty())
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
