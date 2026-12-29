"""Physical types and variants only. No operator or registration is needed for a rig."""

import json
from types import MappingProxyType

from .mesh import ROOT

ASSETS = ROOT / "assets"


def read(name):
    return json.loads((ASSETS / f"{name}.json").read_text(encoding="utf-8-sig"))


TYPES = read("types")
STRUCTURES = read("structure")


FOREBODIES = read("forebodies")
DECKS = read("decks")


def structure(series, cabin=None):
    if series in ("A319", "A321", "A321neo"):
        # Common A320 flight deck. Only stretch the constant barrel.
        base = STRUCTURES["A320"]
        delta = TYPES[series]["length"] - TYPES["A320"]["length"]
        sections = [
            [round(d + delta, 6) if d > 20 else d, *section] for d, *section in base["sections"]
        ]
        return {**base, "sections": sections, "decks": [DECKS[cabin or series]], "gear": {}}
    family = "A330" if series.startswith("A330-") else series
    if family in FOREBODIES:
        return {**FOREBODIES[family], "decks": [DECKS[series]]}
    if series == "A320neo":
        return STRUCTURES["A320"]
    return STRUCTURES.get("787" if series.startswith("787-") else series)


def engine_stations(shape):
    """Lateral thrust lines on one side of the fuselage, in metres."""
    if "station" in shape:
        return [shape["station"]]
    hull = structure(shape["series"], shape.get("cabin"))
    return hull.get("engines", [0.164 * shape["span"]])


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
