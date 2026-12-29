"""The type selects the mesh and rig. Each registration binds a paint scheme."""

import json
from pathlib import Path

from .mesh import ROOT

ASSETS = ROOT / "assets"
DEFAULT = "B-5487"
FLEET = json.loads((ASSETS / "fleet.json").read_text(encoding="utf8"))
SELECTION = ROOT / ".local" / "aircraft.txt"
for reg, entry in FLEET.items():
    data = json.loads((ASSETS / f"{reg}.json").read_text(encoding="utf-8-sig"))
    if data["registration"] != reg or data["series"] != "737-800":
        raise ValueError(f"{reg} requires a compatible rig and flight model")
    entry.update(data)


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
