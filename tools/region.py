"""Build the two destination airfields from Overpass OSM geometry."""

import json
import math
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from shapely import get_parts
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

from .gaoqi import flat

QUERY = '[out:json][timeout:65];(way["natural"="coastline"](24.235,117.97,24.84,118.66);way["aeroway"](24.38,118.308,24.59,118.425);way["highway"~"^(motorway|trunk|primary|secondary|motorway_link|trunk_link)$"](24.345,118.178,24.63,118.48);way["building"](24.406,118.31,24.46,118.41);way["building"](24.505,118.313,24.592,118.39););out tags geom;'


def project(p):
    e = (p["lon"] - 118.1144097) * 101325
    n = (p["lat"] - 24.5347291) * 110765
    a = math.radians(52.037)
    return e * math.cos(a) - n * math.sin(a), e * math.sin(a) + n * math.cos(a) - 149


COVER = '[out:json][timeout:75];(way["landuse"~"^(farmland|forest|orchard|residential|industrial|meadow|vineyard|grass)$"](24.37,118.24,24.60,118.44);way["natural"~"^(water|wood|scrub|wetland|beach|sand)$"](24.37,118.23,24.60,118.44);way["leisure"="park"](24.37,118.23,24.60,118.44););out tags geom;'


def read_osm(path, query):
    if not path.exists():
        req = urllib.request.Request(
            "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(query),
            headers={"User-Agent": "StraitWings/0.1 (local OSM scenery exporter)"},
        )
        with urllib.request.urlopen(req, timeout=150) as response:
            data = response.read()
            assert json.loads(data)["elements"]
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
    return json.loads(path.read_bytes())


def build(path):
    records = read_osm(path, QUERY)
    cover = read_osm(path.with_name("vegetation.json"), COVER)
    data = dict(
        land=[],
        fields=[],
        taxi=[],
        apron=[],
        blocks=[],
        roads=[],
        bridges=[],
        source=records["osm3s"]["timestamp_osm_base"],
    )
    extent = Polygon(
        [
            project(dict(lon=x, lat=y))
            for x, y in [(118.055, 24.28), (118.54, 24.28), (118.54, 24.72), (118.055, 24.72)]
        ]
    )
    old = box(-9000, -8500, 9000, 9700)
    coast = []
    for el in records["elements"]:
        t = el["tags"]
        line = LineString([project(pt) for pt in el["geometry"]])
        if t.get("natural") == "coastline":
            coast.append(line)
        if t.get("aeroway") in ("taxiway", "apron", "jet_bridge"):
            data[dict(taxiway="taxi", apron="apron", jet_bridge="bridges")[t["aeroway"]]].append(
                flat(line.simplify(0.8))
            )
        if "building" in t and line.is_ring:
            area = Polygon(line)
            if area.area > 85:
                h = 29 if el["id"] == 1456198967 else 6 + el["id"] % 10
                data["blocks"].append([h, 1 if h == 29 else 0, flat(area.simplify(1.4).exterior)])
        if "highway" in t and t.get("tunnel", "no") == "no":
            for road in get_parts(line.difference(old)):
                if road.length > 12:
                    data["roads"].append(
                        [
                            12 if t["highway"] in ("motorway", "primary", "trunk") else 8,
                            9 if t.get("bridge") == "yes" else 0,
                            flat(road.simplify(4)),
                        ]
                    )
    regions = list(polygonize(unary_union([extent.boundary, *coast])))
    # The reference is in open water south of both airfields.
    ocean = next(p for p in regions if p.contains(Point(*project(dict(lon=118.415, lat=24.331)))))
    land = extent.difference(ocean).difference(old).simplify(8)
    for el in cover["elements"]:
        t = el["tags"]
        key = t.get("natural", t.get("landuse", "park"))
        if len(el["geometry"]) < 4:
            continue
        p = Polygon([project(pt) for pt in el["geometry"]])
        if not p.is_valid or p.area < 2200:
            continue
        if key == "water" and p.area > 17000 and land.contains(p):
            land = land.difference(p)
        else:
            kind = {
                "forest": 0,
                "wood": 0,
                "residential": 1,
                "industrial": 1,
                "park": 2,
                "grass": 2,
                "beach": 3,
                "sand": 3,
                "farmland": 4,
                "water": 5,
                "wetland": 5,
            }.get(key, 2)
            for clip in get_parts(p.intersection(land)):
                if clip.area > 2200:
                    data["fields"].append([kind, flat(clip.simplify(5).exterior)])
    for p in get_parts(land):
        if p.area > 9000:
            data["land"].append(
                [flat(p.exterior), *[flat(h) for h in p.interiors if Polygon(h).area > 10000]]
            )
    print({k: len(v) for k, v in data.items()}, round(land.area / 1e6, 2))
    for x, s in [(13047, 18368), (15250, 17716), (24269, 10632)]:
        assert land.contains(Point(x, s)), (x, s)
    Path("web/assets/region.mjs").write_text(
        "// © OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright\nexport const region="
        + json.dumps(data, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".local/region.json"))
