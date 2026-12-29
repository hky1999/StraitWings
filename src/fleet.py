"""The type selects the mesh and rig. Each registration binds a paint scheme."""

from pathlib import Path

from .airshow import MILITARY
from .design import SHAPES, read
from .design import TYPES as TYPES
from .session import STATE

DEFAULT = "B-5487"
AIRLINES = read("airlines")
SELECTION = STATE / "aircraft.txt"


def _combine(shape, paint, registration, **extra):
    geom = SHAPES[shape]
    series = geom["series"]
    brand = AIRLINES[paint]
    return {
        **geom,
        **brand,
        **extra,
        "paint": paint,
        "registration": registration,
        "label": brand["title"].upper(),
        "manufacturer": "AIRBUS"
        if series.startswith("A")
        else "COMAC"
        if series == "C919"
        else "BOEING",
    }


def build():
    result = {}
    for reg, row in read("fleet").items():
        shape = row.get("variant", row["series"])
        if SHAPES[shape]["series"] != row["series"]:
            raise ValueError(reg)
        result[reg] = _combine(shape, row["paint"], reg, type=row["type"], source=row["source"])
    return result


FLEET = build()


def repaint_key(current, paint):
    """Pick a documented example of this exact variant, or a labelled studio paint."""
    source = current.split("@")[0]
    orig = FLEET[source]
    if paint not in AIRLINES:
        raise ValueError(paint)
    if orig["paint"] == paint:
        return source
    return next(
        (key for key, v in FLEET.items() if v["mesh"] == orig["mesh"] and v["paint"] == paint),
        f"{source}@{paint}",
    )


def resolve(key):
    """Only the presentation layer combines a physical variant and a finish."""
    if key in MILITARY:
        return MILITARY[key]
    if key in FLEET:
        return FLEET[key]
    base, sep, paint = key.partition("@")
    if not sep or base not in FLEET or paint not in AIRLINES:
        raise ValueError(key)
    orig = FLEET[base]
    series = orig["series"]
    return _combine(
        orig["mesh"], paint, "SW-" + series.split("-")[0].replace(" ", ""), type=series, custom=True
    )


def selected():
    try:
        reg = SELECTION.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return DEFAULT
    try:
        resolve(reg)
    except ValueError:
        return DEFAULT
    return reg


def select(reg):
    resolve(reg)
    SELECTION.parent.mkdir(exist_ok=True)
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile(dir=SELECTION.parent, delete=False) as f:
        f.write(reg.encode("ascii"))
    Path(f.name).replace(SELECTION)
