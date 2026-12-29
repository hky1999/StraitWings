"""Protect the boundary between paint, geometry and dynamics."""

import unittest
from unittest.mock import patch

from panda3d.core import NodePath

from src.cabin import marking_bays
from src.cockpit import LAYOUTS, Cockpit
from src.design import SHAPES, TYPES, structure
from src.fleet import FLEET
from src.flight import Controls, Flight
from src.liveries import fuselage
from src.loft import DECKS, openings
from src.performance import FDM, performance
from src.predict import airframe_features, features
from tools.build_fdm import render
from tools.check_fdm import trial


class AircraftModels(unittest.TestCase):
    def test_windows_clear_seals_on_each_deck(self):
        for mesh, spec in SHAPES.items():
            series = spec["series"]
            if series in ("737-800", "737 MAX 8"):
                continue  # Separate loft, tested on both sides in test_variants.
            with self.subTest(mesh=mesh):
                data = structure(series, spec.get("cabin"))
                holes = list(openings(data, spec["length"]))
                for deck in range(len(data["decks"])):
                    windows = [(d, w) for i, k, d, z, w, h in holes if i == deck and k == "window"]
                    self.assertGreater(len(windows), 5)
                    for i, k, x, _z, width, _h in holes:
                        if i != deck or k == "window":
                            continue
                        for d, w in windows:
                            skin = abs(x - d) - (w + width) / 2 - 0.014 - 0.032
                            self.assertGreaterEqual(skin, 0.17 if k == "door" else 0.115)

    def test_wordmarks_leave_room_for_exit_frames(self):
        from PIL import ImageDraw

        for reg in ("B-32CU", "B-309G", "B-32L6", "B-1395", "A6-EOQ", "B-301E", "A6-ECM"):
            spec = FLEET[reg]
            bays = list(marking_bays(spec))
            nose = []
            if spec["series"] == "777-300ER":
                # The model designation sits under the windshield, ahead of L1/R1.
                length = spec["length"]
                doors = openings(structure(spec["series"]), length)
                edge = min(d - w / 2 for _, kind, d, _, w, _ in doors if kind == "door")
                nose.append((0, (edge - 0.24) / length))
            for side in (-1, 1):
                with (
                    self.subTest(reg=reg, side=side),
                    patch.object(ImageDraw.ImageDraw, "text") as draw,
                ):
                    fuselage(side, reg)
                    checked = 0
                    for call in draw.call_args_list:
                        if call.kwargs.get("anchor") != "mm":
                            continue
                        (x, y), txt = call.args[:2]
                        if y >= 400:
                            continue
                        left, _, right, _ = call.kwargs["font"].getbbox(txt, anchor="mm")
                        center = 0.5 - side * (x - 2048) / 4095
                        half = max(-left, right) / 4095
                        spans = nose if txt == "BOEING 777-300ER" else bays
                        self.assertTrue(
                            any(lo <= center - half and center + half <= hi for lo, hi in spans),
                            txt,
                        )
                        checked += 1
                    self.assertGreaterEqual(checked, 3)

    def test_different_a321neo_cabins(self):
        for reg, counts in {"B-301E": (4, 0), "B-32CU": (3, 2), "B-32L6": (3, 1)}.items():
            s = FLEET[reg]
            deck = DECKS[s.get("cabin", s["series"])]
            self.assertEqual((len(deck["positions"]), len(deck["exits"])), counts)

    def test_fdm_matches_source_and_loads(self):
        self.assertEqual(set(TYPES), set(LAYOUTS))
        self.assertEqual(len({performance(k).model for k in SHAPES}), len(SHAPES))
        self.assertEqual(len({tuple(airframe_features(performance(k))) for k in TYPES}), len(TYPES))
        for mesh in SHAPES:
            with self.subTest(mesh=mesh):
                f = Flight.inbound(mesh)
                p = f.spec
                self.assertEqual((FDM / p.model / (p.model + ".xml")).read_text("utf8"), render(p))
                f.step(Controls())
                self.assertIs(f.dynamics.spec, p)
                j = f.dynamics.js
                self.assertAlmostEqual(
                    j["aero/sw/cl"], p.lift(j["aero/alpha-deg"], 30, 0), delta=0.002
                )
                self.assertEqual(features(f).shape, (512, 20))
                c = Cockpit(NodePath("bench"), mesh)
                self.assertIs(c.spec, p)
                self.assertEqual(len(c.handles), p.engines + 2)
                self.assertEqual(c.side, p.series.startswith("A") or p.series == "C919")
                c.update(f, 1)
                c.root.removeNode()

    def test_departure_and_landing(self):
        for mesh in SHAPES:
            with self.subTest(mesh=mesh):
                lift, roll, _, climb, vertical, approach, _, threshold, sink, brake = trial(mesh)
                self.assertLess(roll, 2750)
                self.assertGreater(lift, approach)
                self.assertLess(climb, 90)
                self.assertAlmostEqual(approach, performance(mesh).ref, delta=0.5)
                self.assertAlmostEqual(-vertical / approach, 0.0524, delta=0.003)
                self.assertTrue(0 < threshold < 950)
                self.assertLess(sink, 2.5)
                self.assertLess(brake + threshold, 3200)
