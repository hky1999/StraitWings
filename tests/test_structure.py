"""Exercise the real contact solver and the posed Panda meshes."""

import unittest

import numpy as np
from panda3d.core import NodePath

from src.airframe import Airframe
from src.contact import geometry, support
from src.design import SHAPES
from src.flight import Controls, Flight
from src.structure import bending, compression, displacement, mode
from tools.contact_bake import vertices


class StructureTests(unittest.TestCase):
    def test_bending_from_jsbsim_and_unloading(self):
        for mesh in ("737 MAX 8", "787-9", "A350-900"):
            f = Flight.inbound(mesh)
            for _ in range(250):
                f.step(Controls())
            self.assertGreater(f.flex, 0.025 * f.spec.span / 2)
            self.assertLess(support(mesh, 0, 60, f.flex)[0], support(mesh, 0, 60)[0])
            for _ in range(400):
                bending(f, 0, 1 / 120)
            self.assertAlmostEqual(f.flex, 0, delta=0.001)

    def test_elastic_limit_and_yield_for_every_rig(self):
        for mesh in SHAPES:
            f = Flight(mesh=mesh, pitch=-24)
            self.assertEqual(geometry(mesh)["massKg"], f.spec.mass)
            self.assertEqual(geometry(mesh)["pitchRadius"], f.spec.pitch_radius)
            f.strike("nose", support(mesh, -24, 0)[1])
            self.assertEqual(mode(f), "nose")
            f.closing = 0.25
            light = compression(f)
            self.assertGreater(max(light), 0)
            self.assertEqual(light[-1], 0)
            f.closing = 11
            medium = compression(f)
            f.closing = 29
            heavy = compression(f)
            self.assertGreater(heavy[-1], medium[-1], mesh)
            self.assertGreater(max(heavy), heavy[-1])
            self.assertGreater(medium[-1], 0)

    def test_zone_and_mirroring(self):
        for mesh in SHAPES:
            f = Flight(mesh=mesh, bank=68, v=80, w=-8)
            f.strike("wing", support(mesh, -6, 68)[1])
            x, y, z = f.impact
            self.assertEqual(mode(f), "wing")
            pts = np.array([[x, y, z], [-x, y, z], [0, 0, 0]])
            right = displacement(f, pts)
            self.assertGreater(right[0, 2], 0.4)
            self.assertFalse(np.any(right[1:]))
            f.bank = -68
            f.impact = (-x, y, z)
            left = displacement(f, pts)
            np.testing.assert_allclose(right[0], left[1] * [-1, 1, 1])
            f.impact = tuple(geometry(mesh)["tail"])
            self.assertEqual(mode(f), "tail", mesh)

    def test_real_impact_and_clean_reset(self):
        root = NodePath("test")
        for reg in ("B-5487", "B-1395", "A6-ECM"):
            jet = Airframe(root, reg=reg)
            for pitch, bank, zone in [(-26, 0, "nose"), (-4, 71, "wing"), (0, 0, "gear")]:
                f = Flight.inbound(jet.shape["mesh"])
                f.z, f.y, f.pitch, f.bank, f.w = 0.01, 420, pitch, bank, -16
                f.gear = float(zone == "gear")
                f.gear_down = bool(f.gear)
                f.step(Controls())
                self.assertEqual(mode(f), zone)
                f.flex = 0
                jet.update(f, 0)
                base = vertices(jet.root)
                for dt in (0.06, 0.12, 0.5, 0.5):
                    jet.update(f, dt)
                    self.assertAlmostEqual(jet.root.getTightBounds(root)[0].z, 0.026, delta=0.002)
                changed = vertices(jet.root)
                self.assertGreater(np.max(np.abs(changed - base)), 0.05)
                self.assertEqual(jet.damage.amount, jet.damage.samples[-1])
                f.impact = None
                f.end = ""
                jet.update(f, 0)
                self.assertIsNone(jet.damage)
                np.testing.assert_array_equal(vertices(jet.root), base)
            jet.root.removeNode()

    def test_saddle_and_flap_clearance(self):
        for reg in ("B-5487", "B-1395"):
            jet = Airframe(NodePath("root"), reg=reg)
            for flaps in (0, 1, 5, 10, 15, 25, 30, 40):
                jet.update(Flight(mesh=jet.shape["mesh"], flaps=flaps), 0)
                for path in jet.root.findAllMatches("**/+GeomNode"):
                    if path.name not in (
                        "main flap",
                        "aft flap",
                        "wing root fairing",
                        "pressure hull",
                    ):
                        continue
                    data = path.node().getGeom(0).getVertexData()
                    xyz = np.frombuffer(data.getArray(0), np.float32).reshape(-1, 9)[:, :3]
                    m = np.asarray(path.getMat(jet.root))
                    x, y, z = (xyz @ m[:3, :3] + m[3, :3]).T
                    if "flap" in path.name:
                        self.assertGreater(np.abs(x).min(), 2.30)
                    elif path.name == "pressure hull":
                        sill = z[(np.abs(y) < 0.86) & (np.abs(x) > 1.6)]
                        self.assertLess(sill.min(), 2.30)
                    else:
                        self.assertLess(np.abs(x[y < 0]).max(), 2.31)
            jet.root.removeNode()
