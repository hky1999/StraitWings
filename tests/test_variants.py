"""Regression checks for the studio, paint slots and shared physical rigs."""

from unittest import TestCase
from unittest.mock import Mock

from panda3d.core import NodePath, Vec3

from src.airframe import Airframe
from src.design import SHAPES, structure
from src.fleet import AIRLINES, FLEET, repaint_key, resolve
from src.flight import Flight
from src.hangar import DROP_TOP, ROW, VISIBLE, Hangar, matches
from src.loft import openings
from src.max_tip import LOWER, UPPER
from src.model_io import walk
from src.ng import NG_DOORS, NG_EXITS, window_stations


class VariantTests(TestCase):
    def test_filter_intersection_and_aliases(self):
        self.assertEqual(set(matches("", "A320neo", "china")), {"B-309G", "B-322G"})
        self.assertEqual(matches("309", "A320neo", "china"), ["B-309G"])
        self.assertEqual(matches("", "A320", "xiamen"), [])
        self.assertEqual(matches("737-8"), matches("MAX 8"))
        self.assertEqual(matches("A320-ceo"), matches("", "A320"))
        self.assertEqual(matches("737-800"), matches("", "737-800"))
        self.assertEqual(matches("LEAP1A", "A320neo"), ["G-TTNW"])
        self.assertIn("B-304F", matches("CFM56", "A320", "china"))

    def test_all_paint_keys_are_geometry_preserving(self):
        self.assertEqual(set(SHAPES), {row["mesh"] for row in FLEET.values()})
        for key, base in FLEET.items():
            for paint in AIRLINES:
                new = resolve(repaint_key(key, paint))
                self.assertEqual(new["paint"], paint)
                self.assertEqual(new["mesh"], base["mesh"])
                self.assertEqual(new["registration"].startswith("SW-"), bool(new.get("custom")))
        for shape in SHAPES.values():
            self.assertFalse(shape.keys() & {"operator", "paint", "registration", "source", "base"})

    def test_repaint_keeps_all_mesh_nodes_and_transforms(self):
        jet = Airframe(NodePath("apron"), reg="B-659K")
        jet.update(Flight(gear=0.46, flaps=30, aileron=0.6, rudder=0.67), 0.03)

        def pose():
            return [(p.node().this, p.getTransform()) for p, _ in walk(jet.root)]

        before = pose()
        for paint in AIRLINES:
            jet.repaint(paint)
            self.assertEqual(jet.spec["paint"], paint)
            self.assertEqual(before, pose())
            self.assertNotIn("paint", jet.rig.spec)
        jet.repaint("china")
        self.assertEqual(jet.reg, "B-659K")

    def test_max_tip_split_and_cabin_clearances(self):
        self.assertAlmostEqual(UPPER[-1][0], LOWER[-1][0], delta=0.05)
        self.assertGreater(UPPER[-1][3] - UPPER[0][3], 2)
        self.assertGreater(LOWER[0][3] - LOWER[-1][3], 0.55)
        self.assertGreater(LOWER[-1][2] - LOWER[-1][1], 0.2)
        for side in (-1, 1):
            stations = list(window_stations(side))
            self.assertGreater(len(stations), 40)
            # Check frame edges, not just window centres.
            for y in stations:
                for door in NG_DOORS:
                    self.assertGreater(abs(y - door) - 0.148 - 0.40, 0.2)
                for hatch in NG_EXITS:
                    self.assertGreater(abs(y - hatch) - 0.148 - 0.32, 0.15)
        for reg in ("B-1395", "B-5487"):
            jet = Airframe(NodePath("hangar"), reg=reg)
            jet.repaint("china")
            for part in ("NG cabin glass", "NG window frames"):
                self.assertEqual(jet.root.findAllMatches("**/" + part).getNumPaths(), 1)

    def test_actual_engine_centres_and_wingtip_extents(self):
        rigs = {}
        for reg in ("B-5487", "B-1395", "9M-AFE", "B-304F", "B-309G", "G-TTNW"):
            jet = Airframe(NodePath("apron"), reg=reg)
            rigs[reg] = jet
            mount = jet.root.find("**/nacelle")
            self.assertEqual(mount.getTag("engine"), jet.spec["engine"])
            lo, hi = mount.getTightBounds(jet.root)
            self.assertAlmostEqual(jet.spec["length"] / 2 - hi.y, jet.spec["inlet"], delta=0.004)
            self.assertAlmostEqual(
                abs(jet.fans[0].getX(jet.root)), jet.spec["station"], delta=0.001
            )
            self.assertGreater(lo.z, 0.2)
        ng, mx = rigs["B-5487"], rigs["B-1395"]
        self.assertAlmostEqual(mx.engine_pos[1] - ng.engine_pos[1], 0.36)
        self.assertGreater(mx.engine_pos[2], ng.engine_pos[2])

        def low_tip(j):
            return j.root.find("**/winglet").getTightBounds(j.root)[0].z

        self.assertGreater(low_tip(ng) - low_tip(mx), 0.5)
        self.assertEqual(rigs["9M-AFE"].spec["tip"], "fence")
        for reg in ("B-304F", "B-309G", "G-TTNW"):
            self.assertEqual(rigs[reg].spec["tip"], "shark")
        self.assertEqual(len({rigs[k].spec["engine"] for k in ("B-304F", "B-309G", "G-TTNW")}), 3)
        self.assertEqual(FLEET["9M-RAI"]["mesh"], "A320-shark")

    def test_hatch_sequence_and_differential_controls(self):
        jet = Airframe(NodePath("apron"), reg="A6-EOQ")

        def update(g):
            jet.update(Flight(gear=g, flaps=32, aileron=0.85, airborne=True), 0)

        for i in range(21):
            update(1 - i / 20)
            for _, _, hinge in jet.landing.hatches:
                self.assertGreater(hinge.node.getTightBounds(jet.root)[0].z, -0.015)
            if i in (2, 18):
                angle = next(
                    h.node.getQuat().getAngle()
                    for _, name, h in jet.landing.hatches
                    if name == "wing"
                )
                self.assertGreater(angle, 80)
                self.assertAlmostEqual(abs(jet.gear[0].getR()), 0 if i == 2 else 90)

        def deflection(name, side):
            h = next(h for label, s, h in jet.joints if label == name and s == side)
            return h.node.getQuat().xform(Vec3(0, -1, 0)).z

        self.assertGreater(deflection("aileron", 1), 0)
        self.assertLess(deflection("aileron", -1), 0)
        self.assertGreater(deflection("spoiler", 1), 0.2)
        self.assertAlmostEqual(deflection("spoiler", -1), 0)
        for side in [-1, 1]:
            self.assertLess(deflection("flaps", side), 0)
            self.assertGreater(deflection("slat", side), 0)

    def test_exit_counts(self):
        for model, n in [
            ("C919", 4),
            ("A320", 4),
            ("747-8", 6),
            ("787-8", 4),
            ("787-9", 4),
            ("A380-800", 8),
        ]:
            holes = list(openings(structure(model), SHAPES[model]["length"]))
            self.assertEqual(sum(item[1] != "window" for item in holes), n)
            self.assertEqual(
                len(structure(model)["lower"]),
                3 if model == "C919" or model.startswith("787") else 4,
            )

    def test_hangar_handoff_uses_game_object(self):
        g = Hangar.__new__(Hangar)
        g.host = Mock()
        g.fly()
        g.host.leave_hangar.assert_called_once_with(True)
        g.escape()
        g.host.leave_hangar.assert_called_with(False)

    def test_scroll_and_combine_filters(self):
        g = Hangar.__new__(Hangar)
        g.x0 = 1100
        g.jet = Mock(spec=FLEET["A6-ECM"])
        g.page = 3
        g.open_picker("series")
        for _ in range(24):
            g.zoom(1.12)
        self.assertEqual(g.page, 3)
        self.assertEqual(g.offset, len(g.choices()) - VISIBLE)
        top, _ = g.scrollbar()
        g.begin(1650, top + 7)
        g.move(1650, DROP_TOP)
        g.release()
        self.assertEqual(g.offset, 0)
        g.step_choice(g.choices().index("777-300ER") - g.cursor)
        g.apply()
        self.assertEqual(g.series, "777-300ER")
        g.open_picker("carrier")
        g.step_choice(g.choices().index("emirates") - g.cursor)
        g.begin(g.x0 + 150, DROP_TOP + ROW * (g.cursor - g.offset + 0.5))
        self.assertEqual(set(g.results()), {"A6-ECM", "A6-ENM", "A6-EQF"})
        g.open_picker("carrier")
        g.begin(0, 0)
        self.assertIsNone(g.picker)
        self.assertIsNone(g.drag)
        self.assertEqual(g.carrier, "emirates")

    def test_777_six_recessed_windshields(self):
        jet = Airframe(NodePath("bench"), reg="A6-ECM")
        glasses = jet.root.findAllMatches("**/windscreen")
        self.assertEqual(glasses.getNumPaths(), 6)
        base = jet.rig.structure
        low = base["lower"]
        self.assertLess(low[2][2], min(low[1][2], low[3][2]))
        for reg in ("A6-ENM", "A6-EQF", "B-1429"):
            self.assertIs(jet.switch(reg), jet)
            self.assertIs(jet.rig.structure, base)
        for row in ("upper", "lower"):
            for _, d, _ in base[row]:
                self.assertTrue(base["cut"][0] < d < base["cut"][1])
