"""Physical types and variants only. No operator or registration is needed for a rig."""

import json
from types import MappingProxyType

from .mesh import ROOT

ASSETS = ROOT / "assets"


def read(name):
    return json.loads((ASSETS / f"{name}.json").read_text(encoding="utf-8-sig"))


TYPES = read("types")
STRUCTURES = read("structure")


def structure(series):
    if series == "A320neo":
        return STRUCTURES["A320"]
    return STRUCTURES.get("787" if series.startswith("787-") else series)


def build_shapes():
    shapes = {s: dict(a, series=s, mesh=s) for s, a in TYPES.items()}
    for name, variant in read("variants").items():
        shapes[name] = {**shapes[variant["series"]], **variant, "mesh": name}
    return MappingProxyType({s: MappingProxyType(a) for s, a in shapes.items()})


SHAPES = build_shapes()
NG = SHAPES["737-800"]
HALF = NG["length"] / 2
SPAN = NG["span"] / 2
HEIGHT = NG["height"]
BODY = (247, 249, 252)
