"""The airshow roster is distinct from both airline registrations and repaints."""

from .design import read

UNITS = {
    "rsa": ("新加坡空军", "RSAF"),
    "my": ("马来西亚空军", "RMAF"),
    "knights": ("俄罗斯勇士", "RUSSIAN KNIGHTS"),
    "sukhoi": ("苏霍伊 · 珠海航展", "ZHUHAI 2024"),
    "pla": ("中国空军", "PLAAF"),
    "plan": ("中国海军", "PLAN"),
}
NAMES = {"JH-7A": "歼轰-7A 飞豹", "Y-20A": "运-20A", "H-6K": "轰-6K"}
AIRSHOW = {k: dict(data, mesh=k, series=k, military=True) for k, data in read("airshow").items()}
MILITARY = {}
for key, (mesh, paint, number, source) in read("military").items():
    unit, label = UNITS[paint]
    if source and source.isdigit():
        source = "https://www.jetphotos.com/photo/" + source
    MILITARY[key] = dict(
        AIRSHOW[mesh],
        operator=unit,
        label=label,
        type=mesh,
        display=NAMES.get(mesh, mesh),
        registration=number or mesh,
        number=number,
        paint=paint,
        source=source,
    )


def find(query="", series=None, unit=None):
    def norm(s):
        for word, short in (("歼轰", "JH"), ("歼", "J"), ("运", "Y"), ("轰", "H")):
            if s.startswith(word):
                s = short + s[len(word) :]
                break
        return "".join(c for c in s.upper() if c.isalnum()).replace("FA18", "F18")

    return [
        key
        for key, a in MILITARY.items()
        if (not series or a["mesh"] == series)
        and (not unit or a["paint"] == unit)
        and norm(query)
        in norm(
            " ".join((key, a["display"], a["mesh"], a["label"], a["operator"], a["manufacturer"]))
        )
    ]


def options(key):
    return find(series=MILITARY[key]["mesh"])
