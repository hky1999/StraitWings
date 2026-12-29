from pathlib import Path
from unittest import TestCase

from panda3d.core import NodePath

from src.airframe import Airframe
from src.fleet import AIRLINES, FLEET, TYPES, read
from src.flight import Flight
from src.hangar import Hangar, matches
from src.mesh import ROOT
from tools.catalog import registration, render


class FleetTests(TestCase):
    def test_list_and_photos(self):
        refs = read("references")
        self.assertEqual(render(refs), (ROOT / "docs/FLEET.md").read_text(encoding="utf8"))
        self.assertEqual(set(TYPES), {a["series"] for a in FLEET.values()})
        self.assertEqual(set(AIRLINES), {a["paint"] for a in FLEET.values()})
        for r, a in FLEET.items():
            self.assertTrue((ROOT / "docs/fleet" / (r + ".png")).is_file())
            self.assertTrue(a["source"].startswith("https://"))
            self.assertIn(r, matches(r))
        for path, r in [
            ("B2723-1.jpg", "B-2723"),
            ("B-301E.webp", "B-301E"),
            ("b-659k.jpg", "B-659K"),
            ("9M-MTA-1.jpg", "9M-MTA"),
        ]:
            self.assertEqual(registration(Path(path)), r)

    def test_search_and_controls(self):
        g = Hangar.__new__(Hangar)
        g.jet = type("Selection", (), {"reg": "B-5487"})()
        g.f = Flight()
        g.buttons = []
        g.x0 = 900
        g.toggle_list()
        g.turn_page(1)
        self.assertEqual(g.page, 1)
        for key in "b659k":
            g.type_key(key)
        self.assertEqual(matches(g.query), ["B-659K"])
        self.assertEqual(g.page, 0)
        g.type_key("backspace")
        self.assertEqual(g.query, "B659")
        self.assertIn("A6-EOQ", matches("emirates"))
        self.assertIn("B-5699", matches("737800"))
        g.begin(955, 885)
        self.assertEqual(g.f.gear, 1)
        g.escape()
        self.assertFalse(g.browse)

    def test_gear_and_surface_layouts(self):
        for reg, wheels in [
            ("B-659K", 6),
            ("B-1566", 10),
            ("A6-ECM", 14),
            ("B-2486", 18),
            ("A6-EOQ", 22),
        ]:
            with self.subTest(reg=reg):
                jet = Airframe(NodePath("root"), reg=reg)
                f = Flight(y=0, flaps=0)
                jet.update(f, 0)
                self.assertEqual(len(jet.axles) * 2, wheels)
                self.assertEqual(len(jet.fans), jet.spec["engines"])
                for axle, _ in jet.axles:
                    self.assertAlmostEqual(axle.getTightBounds(jet.root)[0].z, 0, delta=0.01)
                lo, hi = jet.root.getTightBounds()
                for value, key in zip(hi - lo, ("span", "length", "height"), strict=True):
                    self.assertAlmostEqual(value, jet.spec[key], delta=0.06)
                f.v = 45
                jet.update(f, 1 / 60)
                self.assertTrue(all(abs(w.getP()) > 1 for w, _ in jet.axles))
                f.airborne = True
                f.gear = 0.5
                f.flaps = 30
                f.elevator = 1
                f.aileron = 0.6
                f.spoilers = 0.4
                f.trim = 1
                f.rudder = 0.7
                jet.update(f, 0)
                self.assertAlmostEqual(jet.gear[0].getR(), -45, places=3)
                self.assertTrue(
                    all(abs(h.node.getQuat().getAngle()) > 0.1 for _, _, h in jet.variant.joints)
                )
                f.gear = 0
                jet.update(f, 0)
                self.assertFalse(any(p.isHidden() for p in jet.gear))
                for _, _, h in jet.landing.hatches:
                    self.assertLess(h.node.getQuat().getAngle(), 0.01)
                for axle, _ in jet.axles:
                    low, high = axle.getTightBounds(jet.root)
                    self.assertGreater(low.z, jet.spec["clearance"])
                    self.assertLess(max(abs(low.x), abs(high.x)), jet.R)
                self.assertAlmostEqual(jet.gear[0].getR(), -90, places=3)
                f.gear = 1
                jet.update(f, 0)
                self.assertFalse(any(p.isHidden() for p in jet.gear))

    def test_ng_folded_nose_wheels(self):
        jet = Airframe(NodePath("root"))
        f = Flight(y=0, airborne=True, gear=0.2)
        jet.update(f, 0)
        for door in jet.doors:
            self.assertLess(door.node.getQuat().getAngle(), 0.01)
        f.gear = 0
        jet.update(f, 0)
        lo, hi = jet.axles[0][0].getTightBounds(jet.root)
        self.assertGreater(lo.z, 1.11)
        self.assertGreater(lo.y, 15.03)
        self.assertLess(hi.y, 16.85)
        self.assertLess(hi.x, 0.322)

    def test_multitype_livery_switch(self):
        jet = Airframe(NodePath("root"), reg="9M-AFE")
        original = jet.root.find("**/cowling").getTexture()
        jet.paint("B-6286")
        self.assertEqual(jet.spec["registration"], "B-6286")
        self.assertNotEqual(original, jet.root.find("**/cowling").getTexture())
        with self.assertRaises(ValueError):
            jet.paint("B-2486")
