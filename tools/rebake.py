"""Export local meshes edited in assets/B-5487.blend; do not overwrite the source blend."""

import bpy  # isort: skip

from blender_build import ASSET, bake


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ASSET / "B-5487.blend"))
    scene = bpy.context.scene
    scene.frame_set(1)
    nodes = sorted(
        [o for o in scene.objects if o.get("sw_index", -1) >= 0], key=lambda o: o["sw_index"]
    )
    tree = []
    for i, ob in enumerate(nodes):
        if i != ob["sw_index"]:
            raise ValueError("Rig IDs are not contiguous. Check renamed or removed nodes.")
        tree.append(
            {"name": ob.name.split(".")[0], "parent": ob.parent["sw_index"] if ob.parent else -1}
        )
    bake(tree)


if __name__ == "__main__":
    main()
