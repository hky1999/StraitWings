"""Geometric checks for B-2486 and the two Dreamliner lengths."""

from collections import Counter
from unittest import TestCase

from panda3d.core import NodePath

from src.airframe import Airframe
from src.flight import Flight, flap_settings
from src.hangar import Hangar
from src.loft import openings


class WingReview(TestCase):
    def test_different_flap_mechanisms_and_stowed_clearance(self):
        for reg, gear, engines, tip in [
            ("B-2486", 35.87, [(11.84, 27.08), (21.03, 35.71)], 55.19),
            ("B-2760", 28.72, [(9.73, 17.76)], 40.36),
            ("B-1566", 31.77, [(9.91, 20.8)], 43.36),
        ]:
            with self.subTest(reg=reg):
                aircraft = Airframe(NodePath("inspection"), reg=reg)
                rig = aircraft.rig
                self.assertAlmostEqual(rig.landing.main_d, gear)
                self.assertEqual(
                    aircraft.root.findAllMatches("**/underwing titles").getNumPaths(), 2
                )
                mounts = aircraft.root.findAllMatches("**/nacelle")
                self.assertEqual(len(mounts), 2 * len(engines))
                for mount in mounts:
                    lo, hi = mount.getTightBounds(aircraft.root)
                    x, d = min(engines, key=lambda p: abs(abs(lo.x + hi.x) / 2 - p[0]))
                    self.assertAlmostEqual(abs(lo.x + hi.x) / 2, x, delta=0.004)
                    self.assertAlmostEqual(rig.L / 2 - hi.y, d, delta=0.004)
                tips = aircraft.root.findAllMatches("**/tip cap")
                last = min(node.getTightBounds(aircraft.root)[0].y for node in tips)
                self.assertAlmostEqual(rig.L / 2 - last, tip, delta=0.004)
                for side in (-1, 1):
                    joints = [(name, h) for name, s, h in rig.joints if s == side]
                    counts = Counter(name for name, h in joints)
                    self.assertEqual(counts["flaps"], 1 if rig.jumbo else 2)
                    self.assertEqual(counts["double flap"], int(rig.jumbo))
                    self.assertEqual(counts["aft flap"], int(rig.jumbo))
                    self.assertEqual(counts["spoiler"], 6 if rig.jumbo else 7)
                    self.assertTrue(counts["krueger" if rig.jumbo else "slat"])
                    inner = next(h for name, h in joints if name in ("double flap", "flaps"))
                    motion = []
                    for setting in (0, 5, 15, 25, 30):
                        aircraft.update(Flight(mesh=rig.model, flaps=setting, gear=1), 0)
                        # At the gear centreline the hinge must stay behind the main leg.
                        origin = inner.node.getPos(aircraft.root)
                        t = (side * rig.spec["track"] / 2 - origin.x) / inner.axis.x
                        self.assertGreater(rig.L / 2 - (origin + inner.axis * t).y, gear + 0.3)
                        motion.append((rig.L / 2 - origin.y, -origin.z))
                        if rig.jumbo:
                            tab = next(h for name, h in joints if name == "aft flap")
                            self.assertEqual(tab.content.getParent().getParent(), inner.content)
                            self.assertEqual(tab.node.getQuat().getAngle() > 0.01, setting > 5)
                    self.assertTrue(
                        all(
                            a[0] < b[0] and a[1] < b[1]
                            for a, b in zip(motion, motion[1:], strict=False)
                        )
                    )
                if rig.jumbo:
                    apertures = list(openings(rig.structure, rig.L))
                    for index, count in ((0, 11), (1, 10)):
                        ahead = rig.structure["decks"][index]["positions"][0]
                        self.assertEqual(
                            sum(
                                i == index and k == "window" and d < ahead
                                for i, k, d, *_ in apertures
                            ),
                            count,
                        )
                else:
                    original = aircraft.root.find("**/underwing titles")
                    mark = next(
                        n
                        for n in aircraft.root.findAllMatches("**/underwing titles")
                        if n.getTag("side") == "-1"
                    )
                    old = mark.getTexture()
                    aircraft.switch("B-2761" if reg == "B-2760" else "B-7838")
                    self.assertFalse(original.isEmpty())
                    self.assertNotEqual(mark.getTexture(), old)
                aircraft.root.removeNode()

    def test_slider_and_flight_detents(self):
        for series, values in (
            ("747-8", (0, 1, 5, 10, 20, 25, 30)),
            ("787-8", (0, 1, 5, 15, 20, 25, 30)),
            ("787-9", (0, 1, 5, 15, 20, 25, 30)),
            ("737-800", (0, 1, 2, 5, 10, 15, 25, 30, 40)),
        ):
            g = Hangar.__new__(Hangar)
            g.f = Flight(mesh=series)
            self.assertEqual(g.f.flap_target, 5)
            self.assertEqual(Flight.inbound(series).flap_target, 30)
            self.assertEqual(flap_settings(series), values)
            g.slide(0, 578)
            self.assertEqual(g.f.flaps, values[-1])
            g.f.select_flap(-100)
            for target in values:
                self.assertEqual(g.f.flap_target, target)
                g.f.select_flap(1)
            self.assertEqual(g.f.flap_target, values[-1])
