"""Runway interactions must follow the selected rig, including repaints."""

from unittest import TestCase

from panda3d.core import NodePath

from src.airframe import Airframe
from src.contact import geometry, pivot, support, wheel_plane
from src.design import SHAPES
from src.fleet import FLEET
from src.flight import KT, Controls, Flight
from src.pilot import Pilot
from tools.airframe_review import SAMPLES


class ContactTests(TestCase):
    def test_contact_data_for_every_registration(self):
        self.assertEqual(set(SAMPLES), set(SHAPES))
        for reg, info in FLEET.items():
            mesh = info["mesh"]
            limit = geometry(mesh)["limit"]
            self.assertGreater(limit, 5, reg)
            self.assertLess(limit, 18, reg)
            self.assertAlmostEqual(
                support(mesh, limit, 0)[0], wheel_plane(mesh, limit), delta=0.005, msg=reg
            )
            self.assertLess(support(mesh, limit - 0.5, 0)[0], wheel_plane(mesh, limit - 0.5), reg)
            self.assertGreater(
                support(mesh, limit + 0.5, 0)[0], wheel_plane(mesh, limit + 0.5), reg
            )

    def test_early_rotation_all_rigs(self):
        for mesh in SHAPES:
            with self.subTest(mesh=mesh):
                f = Flight(mesh=mesh)
                f.v = f.spec.rotate / KT - 9
                for _ in range(1300):
                    f.step(Controls(stick=1))
                    if f.end or f.airborne:
                        break
                self.assertIn("擦尾", f.end)
                self.assertEqual(f.pitch, f.tail_limit)
                self.assertFalse(f.success)
                self.assertLess(f.impact[1], 0)
                self.assertAlmostEqual(pivot(f), support(mesh, f.pitch, 0)[0], delta=0.005)
                frozen = (f.x, f.y, f.z, f.pitch)
                f.step(Controls(throttle=1))
                self.assertEqual(frozen, (f.x, f.y, f.z, f.pitch))

    def test_low_wing_nose_and_tail(self):
        for mesh in SHAPES:
            for pitch, bank, reason in (
                (-6, 74, "右翼"),
                (-6, -74, "左翼"),
                (-28, 0, "机鼻"),
                (20, 0, "擦尾"),
            ):
                with self.subTest(mesh=mesh, pitch=pitch, bank=bank):
                    floor, _ = support(mesh, pitch, bank)
                    f = Flight(
                        mesh=mesh,
                        airborne=True,
                        v=70,
                        z=floor - 0.05,
                        pitch=pitch,
                        bank=bank,
                        gear=0,
                        gear_down=False,
                        success=True,
                    )
                    f.step(Controls())
                    self.assertIn(reason, f.end)
                    self.assertFalse(f.success or f.airborne)
                    self.assertGreater(f.z, 0)

    def test_final_mesh_above_pavement(self):
        world = NodePath("test")
        for mesh, reg in SAMPLES.items():
            jet = Airframe(world, reg=reg)
            for pitch, bank, gear in ((-6, 74, 0.55), (0, -64, 0), (geometry(mesh)["limit"], 0, 1)):
                with self.subTest(mesh=mesh, bank=bank):
                    f = Flight(
                        mesh=mesh,
                        z=0,
                        bank=bank,
                        pitch=pitch,
                        gear=gear,
                        flaps=30,
                        end="impact",
                        yaw=42,
                    )
                    jet.update(f, 0)
                    self.assertAlmostEqual(jet.root.getTightBounds(world)[0].z, 0.026, delta=0.002)
            jet.root.removeNode()

    def test_takeover_in_climb_and_approach(self):
        for mesh in ("737-800", "777-300ER", "A380-800"):
            p = Pilot(clock=lambda: 10)
            f = Flight(mesh=mesh)
            f.v = f.spec.rotate / KT - 15
            f.power = f.lever = 1
            p.toggle(f)
            p.next = 100
            for i in range(11500):
                if not i % 12:
                    p.poll(f)
                f.step(p.control(f))
                if f.end:
                    break
            self.assertTrue(f.success and p.enabled, mesh)
            self.assertLess(abs(f.w), 1)
            p.toggle(f)
            self.assertFalse(p.enabled)
            f = Flight.inbound(mesh)
            p.toggle(f)
            for i in range(11500):
                if not i % 12:
                    p.poll(f)
                f.step(p.control(f))
                if f.end:
                    break
            self.assertTrue(f.success, mesh)
            self.assertTrue(950 < f.rollout < 2100, mesh)
            self.assertEqual(f.reverse, 0)
            self.assertEqual(f.spoilers, 1)
            p.poll(f)
            self.assertFalse(p.enabled)
