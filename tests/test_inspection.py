import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from panda3d.core import NodePath, Vec3

from src import fleet
from src.airframe import Airframe, windscreen
from src.cockpit import Cockpit
from src.flight import FT, Flight
from src.game import Game
from src.hangar import SLIDER_STEP, SLIDERS, Hangar
from src.mesh import Mesh
from src.pilot import Pilot


class InspectionTests(unittest.TestCase):
    def test_no_inverted_facets_around_glass(self):
        class Skin:
            def grid(self, rows, *args):
                self.vertices = np.array(rows)

        for side in (1, -1):
            skin = Skin()
            root = NodePath("skin")
            windscreen(skin, root, Mesh(), side)
            self.assertEqual(len(root.findAllMatches("**/windscreen")), 3)
            a = skin.vertices
            p = a[:-1, :-1]
            r = a[1:, 1:]
            for v, w in [(a[:-1, 1:], r), (r, a[1:, :-1])]:
                normal = np.cross(v - p, w - p)
                outward = np.sum((p - [0, 16, 2.5]) * normal, axis=2)
                self.assertTrue((side * outward > 0).all())

    def test_wheels_retract_into_rims(self):
        jet = Airframe(NodePath("test"))
        f = Flight(y=0, airborne=True)
        for u in (1, 0.75, 0.5, 0.25, 0):
            f.gear = u
            jet.update(f, 0)
            self.assertAlmostEqual(jet.gear[1].getR(), 90 * (1 - u), places=3)
        for s, assembly in zip((-1, 1), jet.gear, strict=True):
            hub = jet.root.getRelativePoint(assembly, Vec3(0.519 * s, 0, -1.13))
            self.assertAlmostEqual(hub.x, 1.34 * s, places=3)
            self.assertAlmostEqual(hub.z, 0.925, places=3)
        self.assertGreater(jet.nose.getTightBounds()[0].z, 1.06)
        for door in jet.doors:
            self.assertAlmostEqual(door.node.getQuat().getAngle(), 90, places=3)
        f.gear = 1
        jet.update(f, 0)
        self.assertAlmostEqual(jet.nose.getTightBounds()[0].z, 0, places=3)

    def test_interchangeable_livery(self):
        jet = Airframe(NodePath("test"))
        parts = ["pressure hull", "vertical fin", "nose doors", "winglet"]

        def textures():
            return [n.getTexture() for p in parts for n in jet.root.findAllMatches("**/" + p)]

        original = textures()
        self.assertEqual(len(original), 10)
        jet.paint("B-5699")
        self.assertTrue(all(a != b for a, b in zip(original, textures(), strict=True)))
        jet.paint("B-5487")
        self.assertEqual(textures(), original)
        with TemporaryDirectory() as home, patch.object(fleet, "SELECTION", Path(home) / "choice"):
            fleet.select("B-5699")
            self.assertEqual(fleet.selected(), "B-5699")
            fleet.SELECTION.write_text("unknown")
            self.assertEqual(fleet.selected(), "B-5487")

    def test_mouse_travel(self):
        g = Hangar.__new__(Hangar)
        g.x0 = 1760
        g.buttons = []
        g.f = Flight()
        for i, (_, key, lo, hi) in enumerate(SLIDERS):
            y = 791 + i * SLIDER_STEP
            g.begin(g.x0 + 52, y)
            self.assertEqual(getattr(g.f, key), lo)
            g.move(g.x0 + 578, y)
            self.assertEqual(getattr(g.f, key), hi)
            g.release()

    def test_cockpit_handles(self):
        deck = Cockpit(NodePath("test"))
        deck.update(Flight(lever=0, flaps=0), 0)
        angles = [p.getP() for p in deck.handles]
        deck.update(Flight(lever=1, spoilers=1, flaps=40, elevator=1, aileron=1), 0.1)
        self.assertTrue(
            all(abs(p.getP() - a) > 30 for p, a in zip(deck.handles, angles, strict=True))
        )
        self.assertAlmostEqual(deck.wheel.getR(), 72)
        self.assertAlmostEqual(deck.column.getP(), 8)

    def test_escape_preserves_mission(self):
        g = Game.__new__(Game)
        g.pilot = Pilot()
        g.hud = SimpleNamespace(root=NodePath("hud"))
        g.f = f = Flight.inbound()
        g.help_open = True
        g.menu = g.pause = False
        g.escape()
        self.assertFalse(g.pause or g.help_open)
        g.escape()
        self.assertTrue(g.pause)
        g.escape()
        self.assertFalse(g.pause or g.menu)
        self.assertIs(g.f, f)
        self.assertTrue(g.f.approach)


class PilotTests(unittest.TestCase):
    def test_live_control_and_late_result(self):
        gate = Event()
        calls = []

        def blocking(hint):
            calls.append(hint)
            gate.wait(2)
            return "G"

        f = Flight(airborne=True, z=4, v=78, w=4, pitch=9, lever=1, power=1)
        p = Pilot(infer=blocking)
        p.toggle(f)
        p.poll(f)
        try:
            start = f.y
            for _ in range(120):
                p.poll(f)
                f.step(p.control(f))
            self.assertGreater(f.y, start + 60)
            self.assertEqual(len(calls), 1)
            self.assertIsNotNone(p.pending)
            p.stop()
            p.toggle(f)
            p.next = p.clock() + 10
        finally:
            gate.set()
        result = p.results.get(timeout=3)
        p.results.put(result)
        p.poll(f)
        p.control(f)
        self.assertFalse(p.observations[-1][-1])
        self.assertTrue(f.gear_down)

    def test_wrong_phase_and_expired(self):
        for phase, t0 in [("roll", 9), ("gear", 0)]:
            f = Flight(airborne=True, z=8, w=3)
            p = Pilot(clock=lambda: 10)
            p.toggle(f)
            p.next = 30
            p.results.put(((p.generation, t0, phase), "G"))
            p.poll(f)
            p.control(f)
            self.assertFalse(p.observations[-1][-1])
            self.assertTrue(f.gear_down)

    def test_model_cues_and_fallback(self):
        for available in (True, False):
            f = Flight()
            p = Pilot(clock=lambda: 3)
            p.toggle(f)
            p.results.put(((p.generation, 2, "roll"), "W" if available else None))
            p.poll(f)
            self.assertEqual(p.control(f).throttle, 1)
            f.airborne = True
            f.z, f.w = 6, 4
            if available:
                p.results.put(((p.generation, 2, "gear"), "G"))
            p.poll(f)
            p.control(f)
            self.assertEqual(f.gear_down, not available)
            f.z = 146 / FT
            p.control(f)
            self.assertFalse(f.gear_down)
            self.assertEqual(p.actions[-1][1], "model" if available else "assist")
