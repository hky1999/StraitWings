from unittest import TestCase

from panda3d.core import NodePath

from src.airframe import Airframe
from src.design import SHAPES, TYPES
from src.flight import ROLLOUT, Controls, Flight
from tools.airframe_review import SAMPLES


class RolloutTests(TestCase):
    def test_gear_contact_and_reverse_joints_on_every_shape(self):
        self.assertEqual(set(ROLLOUT), set(TYPES))
        self.assertEqual(set(SAMPLES), set(SHAPES))
        for mesh, reg in SAMPLES.items():
            with self.subTest(mesh=mesh):
                jet = Airframe(NodePath("qa"), reg=reg)
                f = Flight(mesh=mesh, gear=1, flaps=30)
                jet.update(f, 0)
                for axle, _ in jet.axles:
                    self.assertAlmostEqual(axle.getTightBounds(jet.root)[0].z, 0, delta=0.01)
                self.assertEqual(len(jet.reversers), 4 if mesh == "747-8" else 2)
                if mesh == "A380-800":
                    inner = min(abs(fan.getX()) for fan in jet.fans)
                    for pod in jet.root.findAllMatches("**/reverser assembly"):
                        self.assertAlmostEqual(abs(pod.getX()), inner)
                for t in (0, 0.5, 1, 0):
                    f.spoilers = f.reverse = t
                    jet.update(f, 0)
                    for sleeve, hinges, length in jet.reversers:
                        if mesh in ("A319", "A320", "A320-shark"):
                            self.assertEqual(len(hinges), 4)
                            for hinge in hinges:
                                self.assertAlmostEqual(
                                    hinge.node.getQuat().getAngle(), 31 * t, delta=0.01
                                )
                        else:
                            self.assertAlmostEqual(sleeve.getY(), -t * length, places=5)
                    for _, hinge in jet.ground_panels:
                        self.assertAlmostEqual(hinge.node.getQuat().getAngle(), 55 * t, delta=0.01)
                jet.root.removeNode()

    def test_idle_interlocks_and_stow(self):
        for mesh in SHAPES:
            f = Flight(mesh=mesh, v=69, flaps=30, lever=0.5, touchdown=1.2, approach=True)
            for _ in range(60):
                f.step(Controls())
            self.assertEqual(f.reverse, 0)
            self.assertEqual(f.spoilers, 0)
            f.lever = 0
            for _ in range(600):
                f.step(Controls())
            self.assertEqual(f.reverse, 1, mesh)
            self.assertEqual(f.spoilers, 1, mesh)
            self.assertGreater(f.reverse_power, 0.5, mesh)
            for _ in range(3500):
                f.step(Controls(brake=True))
                if f.end:
                    break
            self.assertTrue(f.success, mesh)
            self.assertEqual(f.reverse, 0, mesh)
            self.assertGreater(f.rollout, 500, mesh)
            self.assertLess(f.rollout, 2300, mesh)
