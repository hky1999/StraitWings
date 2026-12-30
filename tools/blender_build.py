"""Author and rig a registration or bake B-5487 in Blender 4.5. Run under bpy (Python 3.11)."""

import argparse
import json
from math import cos, sin
from pathlib import Path

import bpy  # isort: skip
import bmesh  # isort: skip
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / ".local" / "stage"
ASSET = ROOT / "assets"
steel = (140, 157, 168)
dark = (42, 54, 70)
ceramic = (221, 226, 230)
amber = (242, 150, 51)
white = (248, 249, 249)
red = (191, 43, 44)
materials = {}


def material(rgb, tex=None, glass=False):
    key = tuple(rgb), tex, glass
    if key not in materials:
        mat = bpy.data.materials.new(tex or "Paint " + str(tuple(rgb)))
        mat.use_nodes = True
        base = mat.node_tree.nodes.get("Principled BSDF")
        mat.diffuse_color = tuple((c / 255) ** 2.2 for c in rgb[:3]) + (1.0,)
        base.inputs["Base Color"].default_value = mat.diffuse_color
        base.inputs["Roughness"].default_value = 0.34
        if glass:
            mat.diffuse_color = tuple(mat.diffuse_color[:3]) + (0.48,)
            base.inputs["Alpha"].default_value = 0.48
            base.inputs["Roughness"].default_value = 0.129
        if tuple(rgb) == steel:
            base.inputs["Metallic"].default_value = 0.74
        if tex:
            node = mat.node_tree.nodes.new("ShaderNodeTexImage")
            node.location = (-500, 200)
            node.image = bpy.data.images.load(str(STAGE / tex))
            node.image.pack()
            node.extension = "EXTEND"
            mat.node_tree.links.new(node.outputs["Color"], base.inputs["Base Color"])
        mat["srgb"] = list(rgb[:3])
        materials[key] = mat
    return materials[key]


def build_source(i, entry, objs):
    name = entry["name"]
    mesh = None
    if "coords" in entry:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(entry["coords"], [], entry["tris"])
        mesh.update()
        mesh.uv_layers.new()
        ids = np.array(entry["tris"], int).ravel()
        uv = np.asarray(entry["uv"], "f")[ids]
        mesh.uv_layers.active.data.foreach_set("uv", uv.ravel())
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
        normals = entry["normals"]
        if name == "pressure hull":
            # Average across coincident UV borders of the windshield cut-out.
            # The mirrored skin uses its own winding, so align vectors first.
            groups = {}
            for j, coord in enumerate(entry["coords"]):
                groups.setdefault(tuple(round(c, 4) for c in coord), []).append(j)
            for point, indices in groups.items():
                direction = Vector(normals[indices[0]])
                avg = Vector((0, 0, 0))
                for j in indices:
                    n = Vector(normals[j])
                    avg += n if n.dot(direction) >= 0 else -n
                if abs(point[0]) < 0.0001:
                    avg.x = 0
                if avg.length:
                    avg.normalize()
                    for j in indices:
                        normals[j] = list(avg if Vector(normals[j]).dot(avg) >= 0 else -avg)
        mesh.normals_split_custom_set_from_vertices(normals)
        palette = {}
        for face, tri in zip(mesh.polygons, entry["tris"], strict=True):
            rgb = tuple(entry["rgba"][tri[0]][:3])
            if rgb not in palette:
                palette[rgb] = len(palette)
                mesh.materials.append(material(rgb, entry.get("texture"), name == "canopy"))
            face.material_index = palette[rgb]
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob["sw_index"] = i
    if entry["parent"] >= 0:
        ob.parent = objs[entry["parent"]]
    if not mesh:
        ob.empty_display_size = 0.12
    ob.rotation_mode = "QUATERNION"
    ob.location, ob.rotation_quaternion = entry["pose"]
    if entry["pose2"] != entry["pose"]:
        for frame, pose in ((1, "pose"), (54, "pose2"), (90, "pose2"), (144, "pose")):
            ob.location, ob.rotation_quaternion = entry[pose]
            ob.keyframe_insert("location", frame=frame)
            ob.keyframe_insert("rotation_quaternion", frame=frame)
        ob["control"] = name
    return ob


def detail(parent, name, segments):
    """Build tapered metal sections in the selected hinge's local space."""
    bm = bmesh.new()
    mesh = bpy.data.meshes.new(name)
    palette = []
    for a, b, r1, r2, col in segments:
        x, y = Vector(a), Vector(b)
        if col not in palette:
            palette.append(col)
            mesh.materials.append(material(col))
        delta = y - x
        mat = delta.to_track_quat("Z", "Y").to_matrix().to_4x4()
        mat.translation = (x + y) * 0.5
        result = bmesh.ops.create_cone(
            bm, cap_ends=True, segments=16, radius1=r1, radius2=r2, depth=delta.length, matrix=mat
        )
        for f in {f for v in result["verts"] for f in v.link_faces}:
            f.material_index = palette.index(col)
            f.smooth = len(f.verts) == 4
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob["sw_index"] = -1
    return ob


def detail_pass(objects):
    root = objects[0]
    for side in (-1, 1):
        # Port and starboard probes, pressure ports and landing lights.
        seg = []
        for y, x, h in ((17.66, 1.02, 2.76), (17.43, 1.08, 2.56), (17.05, 1.18, 2.42)):
            seg.extend(
                [
                    (
                        (x * side, y, h),
                        ((x + 0.12) * side, y + 0.09, h + 0.006),
                        0.049,
                        0.024,
                        steel,
                    ),
                    (
                        ((x + 0.12) * side, y + 0.09, h + 0.006),
                        ((x + 0.13) * side, y + 0.31, h + 0.006),
                        0.024,
                        0.012,
                        dark,
                    ),
                ]
            )
        for y in (14.18, 14.3):
            seg.append(((side * 1.60, y, 2.22), (side * 1.68, y, 2.22), 0.042, 0.04, steel))
        seg.append(((side * 2.32, 4.4, 2.19), (side * 2.32, 4.68, 2.19), 0.17, 0.145, dark))
        for i in (-1, 1):
            seg.append(
                (
                    (side * 2.32 + i * 0.062, 4.68, 2.19),
                    (side * 2.32 + i * 0.062, 4.70, 2.19),
                    0.051,
                    0.051,
                    white,
                )
            )
        detail(root, "Air data probes and landing lights", seg)
    for ob in list(objects):
        name = ob.name.split(".")[0]
        if name == "CFM56 fan":
            # Spiral fixed to the rotating spinner.
            helix = []

            def spiral(k):
                a = k * 0.26
                r = 0.021 + k * 0.00445
                return (r * cos(a), 0.438 - 2.04 * r, r * sin(a))

            for i in range(33):
                helix.append((spiral(i), spiral(i + 1), 0.012, 0.012, white))
            detail(ob, "Spinner spiral", helix)
        elif name == "main gear":
            detail(
                ob,
                "Trunnion fittings",
                [
                    ((-0.155, 0, -0.083), (0.155, 0, -0.083), 0.069, 0.069, steel),
                    ((0, -0.15, -0.4), (0, 0.12, -0.4), 0.067, 0.074, ceramic),
                ],
            )
        elif name == "nose gear":
            seg = [
                ((0, 0.068, -0.775), (0, 0.155, -0.775), 0.082, 0.071, dark),
                ((0, 0.154, -0.775), (0, 0.166, -0.775), 0.06, 0.057, white),
            ]
            detail(ob, "Taxi lamp", seg)
        elif (
            name in ("elevator", "aileron", "main flap", "aft flap", "flight spoiler")
            and ob.type == "EMPTY"
        ):
            mesh = next(c for c in ob.children[0].children if c.type == "MESH")
            verts = [v.co.copy() for v in mesh.data.vertices]
            v0 = verts[0]
            v1 = verts[15] if len(verts) > 15 else verts[1]
            # Pairs of hinge knuckles on the lower edge of each moving leaf.
            pins = []
            for ratio in (0.15, 0.52, 0.86):
                p = v0.lerp(v1, ratio)
                p.z -= 0.032
                axis = (v1 - v0).normalized()
                pins.append((p - axis * 0.092, p + axis * 0.092, 0.031, 0.031, steel))
            detail(ob.children[0], "Actuator knuckles", pins)
        elif name == "nacelle":
            mount = ob.parent
            x = next(c for c in mount.children if c.name.startswith("CFM56 fan")).location.x
            # Fan cowl latch line, access markings and exhaust rings.
            seg = []
            for s in (-1, 1):
                for y in (2.81, 3.66, 4.28):
                    seg.append(
                        (
                            (x + s * 1.215, y, 1.28),
                            (x + s * 1.219, y + 0.12, 1.28),
                            0.018,
                            0.018,
                            dark,
                        )
                    )
                seg.append(
                    ((x + s * 1.218, 4.25, 1.51), (x + s * 1.22, 4.33, 1.51), 0.021, 0.021, red)
                )
            for y, r in ((0.35, 0.575), (0.69, 0.64), (1.09, 0.714)):
                seg.append(((x, y, 1.385), (x, y + 0.042, 1.385), r, r + 0.005, steel))
            detail(mount, "Cowling hardware", seg)


def bake(scene):
    """Bake triangle corners with their Blender normals, colours and UVs."""
    data = {}
    manifest = {"tree": [[n["name"], n["parent"]] for n in scene], "meshes": []}
    dtype = np.dtype([("v", "<f4", 3), ("n", "<f4", 3), ("rgba", "u1", 4), ("uv", "<f4", 2)])
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or "sw_index" not in ob:
            continue
        wrapper = ob.evaluated_get(dg)
        mesh = wrapper.to_mesh()
        mesh.calc_loop_triangles()
        tri = mesh.loop_triangles
        corners = np.empty((len(tri), 3), np.int32)
        tri.foreach_get("loops", corners.ravel())
        idx = corners.ravel()
        buf = np.zeros(len(idx), dtype)
        vertex = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", vertex)
        pos = np.empty((len(mesh.vertices), 3), "f")
        mesh.vertices.foreach_get("co", pos.ravel())
        buf["v"] = pos[vertex[idx]]
        normals = np.empty((len(mesh.loops), 3), "f")
        mesh.corner_normals.foreach_get("vector", normals.ravel())
        buf["n"] = normals[idx]
        if mesh.uv_layers.active:
            uv = np.empty((len(mesh.loops), 2), "f")
            mesh.uv_layers.active.data.foreach_get("uv", uv.ravel())
            buf["uv"] = uv[idx]
        slots = np.empty(len(tri), np.int32)
        tri.foreach_get("material_index", slots)
        colors = np.asarray([list(m["srgb"]) + [255] for m in mesh.materials], np.uint8)
        buf["rgba"] = np.repeat(colors[slots], 3, axis=0)
        data[str(len(manifest["meshes"]))] = buf.view("u1")
        manifest["meshes"].append([ob.name, ob["sw_index"], ob.parent["sw_index"]])
        wrapper.to_mesh_clear()
    np.savez_compressed(ASSET / "B-5487.mesh.npz", manifest=json.dumps(manifest), **data)
    print(
        f"Blender bake: {len(data)} meshes, {sum(len(a) for a in data.values()) // 108} triangles"
    )


def main(reg="B-5487"):
    global STAGE
    primary = reg == "B-5487"
    fleet = json.loads((ASSET / "fleet.json").read_text(encoding="utf-8"))
    if reg in fleet:
        series = fleet[reg]["series"]
        expected_name = reg
        specs = "types.json"
    else:
        military = json.loads((ASSET / "military.json").read_text(encoding="utf-8"))
        if reg not in military:
            raise ValueError(reg)
        series, _, number, _ = military[reg]
        expected_name = number or series
        specs = "airshow.json"
    spec = json.loads((ASSET / specs).read_text(encoding="utf-8"))[series]
    size = max(spec["span"] / 35.79, spec["length"] / 39.47)
    output = (ASSET if primary else ROOT / "dist") / f"{reg}.blend"
    output.parent.mkdir(exist_ok=True)
    if not primary:
        STAGE = STAGE / reg
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.frame_end = 144
    src = json.loads((STAGE / "rig.json").read_text())
    objs = []
    for i, item in enumerate(src):
        objs.append(build_source(i, item, objs))
    if src[0]["name"] != expected_name:
        raise ValueError("Run tools.stage for this registration first")
    if series == "737-800":
        detail_pass(objs)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    if primary:
        bake(src)
    world = bpy.data.worlds.new("Overcast sky")
    world.color = (0.37, 0.47, 0.59)
    scene.world = world
    bpy.ops.object.light_add(type="SUN", location=(7, 8, 21), rotation=(0.45, -0.55, 1.2))
    bpy.context.object.data.energy = 2.6
    bpy.ops.object.camera_add(location=(49 * size, 27 * size, 10 * size))
    camera = bpy.context.object
    camera.rotation_euler = (
        (Vector((0, 0, 4.5 * size)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.lens = 43
    scene.camera = camera
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 53 * size
            area.spaces.active.region_3d.view_location = (0, 0, 4.5 * size)
            area.spaces.active.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print(bpy.app.version_string, "saved", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reg", nargs="?", default="B-5487")
    main(parser.parse_args().reg)
