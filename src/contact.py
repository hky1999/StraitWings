"""Ground support of the game meshes in Panda coordinates, metres and degrees."""

import json
import math
from functools import lru_cache

import numpy as np

from .mesh import ROOT
from .performance import performance
from .structure import beam


@lru_cache(None)
def geometry(mesh):
    return _catalogue()[mesh]


@lru_cache(1)
def _catalogue():
    data = json.loads((ROOT / "web/assets/contacts.json").read_text("utf8"))
    data.update(json.loads((ROOT / "assets/airshow-contacts.json").read_text("utf8")))
    for shape in data.values():
        shape["hull"] = np.array(shape["hull"])
    return data


def wheel_plane(mesh, pitch, bank=0, *, point=False):
    """Height of the local origin with the lowest tyre just touching the runway."""
    a, b = math.radians(pitch), math.radians(bank)
    u, v, w = abs(math.sin(b)) * math.cos(a), -math.sin(a), 1 - math.cos(a) * math.cos(b)
    wheels = geometry(mesh)["wheels"]
    if point:
        x, y, r = max(wheels, key=lambda item: item[0] * u + item[1] * v + item[2] * w)
        return math.copysign(x, bank), y, r
    return max(x * u + y * v + r * w for x, y, r in wheels)


def pivot(f):
    # JSBSim height is wheel clearance. Rotate around the rear bogie on the runway,
    # smoothly returning to the flight datum as the main wheels leave the ground.
    if f.pitch <= 0 or f.z >= 6 or f.gear <= 0.90:
        return 0
    return wheel_plane(f.mesh, f.pitch) * (1 - max(0, f.z) / 6) * min(1, (f.gear - 0.90) * 10)


@lru_cache(None)
def bending_weights(mesh):
    p = performance(mesh)
    x, y, _ = geometry(mesh)["hull"].T
    return beam(x, y, p.span, p.length)


def support(mesh, pitch, bank, flex=0):
    # Vertical row of Panda's heading / pitch / roll transform. Mirror port side.
    a, b = math.radians(pitch), math.radians(bank)
    ca = math.cos(a)
    hull = geometry(mesh)["hull"]
    heights = hull @ (abs(math.sin(b)) * ca, -math.sin(a), -math.cos(b) * ca)
    if flex:
        heights -= bending_weights(mesh) * (flex * math.cos(b) * ca)
    index = heights.argmax()
    x, y, z = hull[index]
    return float(heights[index]), (math.copysign(x, bank), float(y), float(z))


def cause(f, point):
    x, y, _ = point
    if abs(x) > 0.28 * f.spec.span:
        return ("右" if x > 0 else "左") + "翼触地"
    if y < -0.18 * f.spec.length and f.pitch > 0:
        return "擦尾"
    if y > 0.28 * f.spec.length and f.pitch < 0:
        return "机鼻撞地"
    if abs(x) > 0.10 * f.spec.span:
        return ("右" if x > 0 else "左") + "发动机触地"
    return "机身触地"
