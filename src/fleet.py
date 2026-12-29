"""The type selects the mesh and rig. Each registration binds a paint scheme."""

import json
from pathlib import Path

from .mesh import ROOT

ASSETS = ROOT / "assets"
DEFAULT = "B-5487"


def read(name):
    return json.loads((ASSETS / f"{name}.json").read_text(encoding="utf-8-sig"))


TYPES = read("types")
AIRLINES = read("airlines")
SELECTION = ROOT / ".local" / "aircraft.txt"


def build():
    result = {}
    for reg, row in read("fleet").items():
        series = row["series"]
        plane = {**TYPES[series], **AIRLINES[row["paint"]], **row}
        plane["registration"] = reg
        plane["label"] = plane["title"].upper()
        plane["mesh"] = "B-5487.mesh.npz" if series == "737-800" else f"{series}-{plane['tip']}"
        plane["manufacturer"] = (
            "AIRBUS" if series.startswith("A") else "COMAC" if series == "C919" else "BOEING"
        )
        result[reg] = plane
    return result


FLEET = build()


def selected():
    try:
        reg = SELECTION.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return DEFAULT
    return reg if reg in FLEET else DEFAULT


def select(reg):
    if reg not in FLEET:
        raise ValueError(reg)
    SELECTION.parent.mkdir(exist_ok=True)
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile(dir=SELECTION.parent, delete=False) as f:
        f.write(reg.encode("ascii"))
    Path(f.name).replace(SELECTION)
