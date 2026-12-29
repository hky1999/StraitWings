"""Extract a local airport scene from Geofabrik's Fujian OSM PBF.

Run with python -m tools.gaoqi .local/fujian.osm.pbf. The local cache
is an intermediate to speed up iteration. It is keyed to the PBF's mtime.
"""

import json
import math
import sys
from pathlib import Path
from random import Random

import osmium
from shapely import STRtree, get_parts
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

SITE = Path("web/assets/gaoqi.mjs")
ROADS = set(
    "motorway trunk primary secondary tertiary residential unclassified motorway_link trunk_link primary_link secondary_link tertiary_link".split()
)


def extract(src):
    cache = src.with_suffix(".gao2.json")
    if cache.exists() and cache.stat().st_mtime > src.stat().st_mtime:
        return json.loads(cache.read_text(encoding="utf8"))
    ways = []
    processor = (
        osmium.FileProcessor(str(src))
        .with_locations("sparse_mem_array")
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(
            osmium.filter.KeyFilter(
                "aeroway", "natural", "building", "highway", "landuse", "railway", "man_made"
            )
        )
    )
    for w in processor:
        if len(w.nodes) < 2:
            continue
        n = w.nodes[0]
        if not n.location.valid() or not (24.32 < n.lat < 24.77 and 117.89 < n.lon < 118.37):
            continue
        t = dict(w.tags)
        if not (
            t.get("natural") in ("coastline", "water", "wood")
            or t.get("aeroway")
            or "building" in t
            or t.get("highway") in ROADS
            or t.get("landuse") in ("industrial", "residential", "forest")
            or t.get("railway") in ("rail", "subway")
            or t.get("man_made") in ("pier", "bridge")
        ):
            continue
        pts = [(round(n.lon, 7), round(n.lat, 7)) for n in w.nodes if n.location.valid()]
        if len(pts) > 1:
            ways.append([t, pts])
    cache.write_text(json.dumps(ways, ensure_ascii=False), encoding="utf8")
    return ways


def axes(ways):
    selected = [
        (t, p)
        for t, p in ways
        if t.get("aeroway") == "runway" and 118.10 < p[0][0] < 118.16 and 24.52 < p[0][1] < 24.565
    ]
    print("Runway", [(t, p[0], p[-1]) for t, p in selected])
    pts = [pt for t, p in selected for pt in p]
    lo, hi = min(pts), max(pts)
    east, north = 101325, 110765
    dx, dy = (hi[0] - lo[0]) * east, (hi[1] - lo[1]) * north
    length = math.hypot(dx, dy)
    angle = math.atan2(dx, dy)
    print("Runway length and azimuth", length, math.degrees(angle))
    assert 3300 < length < 3500
    sn, cs = math.sin(angle), math.cos(angle)

    def project(p):
        e, n = (p[0] - lo[0]) * east, (p[1] - lo[1]) * north
        return e * cs - n * sn, (e * sn + n * cs) * 3400 / length - 149

    return project, round(math.degrees(angle), 3), lo


def flat(line):
    return [round(v) for pair in line.coords for v in pair]


def coastlines(local, extent):
    # OSM coastlines run with land on their left. Projecting into runway axes
    # preserves orientation, even though rendering uses z = -station.
    lines = [line.intersection(extent) for t, line in local if t.get("natural") == "coastline"]
    faces = list(polygonize(unary_union([*lines, extent.boundary])))
    seeds = []
    for g in lines:
        for line in get_parts(g):
            a, b = max(
                zip(line.coords, list(line.coords)[1:], strict=False),
                key=lambda seg: math.dist(*seg),
            )
            d = math.dist(a, b)
            seeds.append(
                Point((a[0] + b[0]) / 2 + (a[1] - b[1]) / d, (a[1] + b[1]) / 2 + (b[0] - a[0]) / d)
            )
    shore = unary_union([p for p in faces if any(p.contains(pt) for pt in seeds)])
    assert shore.contains(Point(0, 30)) and not shore.contains(Point(-2710, 3200))
    ponds = []
    for t, line in local:
        if t.get("natural") == "water" and line.is_ring:
            pg = Polygon(line)
            if pg.area > 22000 and pg.is_valid:
                ponds.append(pg)
    shore = shore.difference(unary_union(ponds)).simplify(5)
    return [
        [flat(p.exterior), *[flat(h) for h in p.interiors if Polygon(h).area > 12000]]
        for p in get_parts(shore)
        if p.area > 5000
    ]


def height(t, p, airport):
    try:
        if "height" in t:
            return round(float(t["height"].rstrip("m ")))
        if "building:levels" in t:
            return round(float(t["building:levels"]) * 3.4)
    except ValueError:
        pass
    if airport:
        return 23 if p.area > 8400 else 11
    # Missing OSM heights are visual estimates. Keep the approach clear.
    x, s = p.centroid.coords[0]
    k = (abs(round(x * 11 + s * 17)) % 47) / 47
    estimate = 9 + 19 * k if p.area > 3000 else 7 + 54 * k * k
    return round(
        min(estimate, 10 + max(0, abs(x) - 60) * 0.09 + max(0, abs(s - 1530) - 1650) * 0.032)
    )


def fill_neighbourhoods(result):
    # Illustrative low-rise infill only inside mapped residential districts.
    # The synthetic footprints carry type 4 so they can be omitted downstream.
    def points(flattened):
        return list(zip(flattened[::2], flattened[1::2], strict=True))

    occupied = [Polygon(points(p)).buffer(5) for _, _, p in result["blocks"]]
    occupied.extend(LineString(points(p)).buffer(w * 0.5 + 5) for w, _, _, p in result["roads"])
    index = STRtree(occupied)
    rng = Random(5487)
    for kind, p in result["districts"]:
        if kind != 2:
            continue
        area = Polygon(points(p)).buffer(0)
        x0, s0, x1, s1 = map(int, area.bounds)
        if x1 < -5700 or x0 > 5400 or s1 < -5500 or s0 > 6000:
            continue
        for x in range(x0 + 20, x1, 49):
            for s in range(s0 + 17, s1, 39):
                if abs(x) < 220 and -900 < s < 4000 or rng.random() < 0.23:
                    continue
                a, b = x + rng.randint(-6, 6), s + rng.randint(-4, 4)
                w, half_length = rng.randint(9, 17), rng.randint(6, 12)
                footprint = box(a - w, b - half_length, a + w, b + half_length)
                if not area.contains(footprint) or len(
                    index.query(footprint, predicate="intersects")
                ):
                    continue
                h = min(10 + int(abs(a) * 0.041), rng.randint(7, 32))
                result["blocks"].append([h, 4, flat(footprint.exterior)])


def build(src):
    ways = extract(src)
    project, heading, origin = axes(ways)
    extent = box(-9000, -8500, 9000, 9700)
    local = []
    for t, p in ways:
        line = LineString([project(pt) for pt in p])
        if line.intersects(extent):
            local.append((t, line))
    result = dict(
        azimuth=heading,
        origin=origin,
        land=coastlines(local, extent),
        blocks=[],
        roads=[],
        taxi=[],
        aprons=[],
        jetways=[],
        stands=[],
        districts=[],
    )
    for t, line in local:
        x, s = line.centroid.coords[0]
        air = t.get("aeroway", "")
        if air == "taxiway":
            result["taxi"].append(flat(line.simplify(1)))
        if air == "apron":
            result["aprons"].append(flat(line.simplify(1)))
        if air in ("jet_bridge", "parking_position"):
            result["jetways" if air == "jet_bridge" else "stands"].append(flat(line.simplify(1)))
        if "building" in t or air == "terminal":
            if len(line.coords) < 4 or not line.is_ring:
                continue
            p = Polygon(line)
            airport = -110 < x < 1000 and -180 < s < 3400
            if p.area < (70 if airport or abs(x) + abs(s - 1400) < 3600 else 310):
                continue
            if t.get("building") in ["roof", "construction"]:
                continue
            special = air == "terminal"
            h = 24 if special else max(3, min(195, height(t, p, airport)))
            result["blocks"].append(
                [
                    h,
                    1 if special else 2 if airport else 0,
                    flat(p.simplify(0.65 if special else 1.7).exterior),
                ]
            )
        if t.get("landuse") in ("industrial", "residential", "forest") and line.is_ring:
            if Polygon(line).area > 18500:
                result["districts"].append(
                    [
                        {"forest": 0, "industrial": 1, "residential": 2}[t["landuse"]],
                        flat(line.simplify(6)),
                    ]
                )
        road = t.get("highway")
        minor = road in ("residential", "unclassified")
        if minor and (abs(x) > 4000 or abs(s - 1200) > 4200):
            continue
        if road not in ROADS or t.get("tunnel", "no") != "no" or t.get("area") == "yes":
            continue
        link = road.endswith("_link")
        bridge = t.get("bridge", "no") != "no"
        cross = bridge and t.get("name", "").endswith("大桥")
        lanes = t.get("lanes", "")
        width = (
            round(1.5 + 3.6 * min(6, int(lanes)))
            if lanes.isdigit()
            else 7
            if link
            else 12
            if road in ("motorway", "trunk", "primary")
            else 8
        )
        layer = t.get("layer", "1")
        layer = max(1, min(4, int(layer) if layer.isdigit() else 1))
        altitude = (13 if cross else 5.3 * layer) if bridge else 0
        for segment in get_parts(line.intersection(extent)):
            if segment.length < 2:
                continue
            result["roads"].append(
                [
                    width,
                    altitude,
                    3
                    if cross
                    else 2
                    if link
                    else 1
                    if road in ("motorway", "trunk", "primary")
                    else 0,
                    flat(segment.simplify(1.4 if link else 2.4)),
                ]
            )
    fill_neighbourhoods(result)
    # Add the landmark tower as scenery at an approximate apron location.
    result["blocks"].append([56, 3, [488, 1432, 501, 1432, 501, 1445, 488, 1445, 488, 1432]])
    print({k: len(v) for k, v in result.items() if isinstance(v, list)})
    SITE.write_text(
        "// Derived from © OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright\nexport const mapData="
        + json.dumps(result, separators=(",", ":"))
        + ";\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
