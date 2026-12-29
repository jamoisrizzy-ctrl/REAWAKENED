"""Round-trip the shipping StudioUV files and apply the manifest to block R6 rigs."""

import bpy, json, math
from mathutils import Vector as V, Matrix as M
from pathlib import Path

base = Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
s = bpy.context.scene
s.unit_settings.system = "METRIC"
cfg = json.load(open("Roblox.json"))
scale = cfg["metersPerStud"]
with bpy.data.libraries.load(str(base / "Source/Starter.blend")) as (src, dst):
    dst.materials = src.materials
forge = dst.materials[0]


def rot(axis, degrees):
    return M.Rotation(math.radians(degrees), 4, axis)


def shift(v):
    return M.Translation(V(v) * scale)


def empty(name, mat=None):
    obj = bpy.data.objects.new(name, None)
    group.objects.link(obj)
    obj.empty_display_size = 0.046
    if mat:
        obj.matrix_world = mat
    return obj


def add(obj, parent, local):
    obj.parent = parent
    obj.matrix_parent_inverse = M.Identity(4)
    obj.matrix_basis = local


def clay(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    return m


sleeve = clay("Arm", (0.23, 0.269, 0.31))
body = clay("Torso", (0.09, 0.119, 0.157))
legs = clay("Leg", (0.063, 0.078, 0.1))


def rig_block(key, position, size, material):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    s.collection.objects.unlink(obj)
    group.objects.link(obj)
    obj.name = id + " " + key
    for v in obj.data.vertices:
        for j in range(3):
            v.co[j] *= size[j] * scale
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Edge light", "BEVEL")
    bevel.width = 0.008
    bevel.segments = 2
    add(obj, rig, position)
    return obj


seen = 0
for i, (id, item) in enumerate(cfg["sets"].items()):
    group = bpy.data.collections.new(id + " R6")
    s.collection.children.link(group)
    rig = empty(
        id + " R6",
        shift([((i % 6) - 2.5) * 6.36, 0, (1 - i // 6) * 8.6])
        @ rot("Z", 153)
        @ rot("X", 90),
    )
    limbs = {"Torso": rig_block("Torso", M.Identity(4), (2, 2, 1), body)}
    rig_block("Head", shift([0, 1.5, 0]), (2, 1, 1), sleeve)
    for sign, name in [(-1, "Left"), (1, "Right")]:
        rig_block(name + " Leg", shift([sign * 0.5, -2, 0]), (1, 2, 1), legs)
        arm = name + " Arm"
        pitch, spread = next(
            (
                p["mount"]["poseArmXZ"]
                for p in item["nodes"].values()
                if p.get("mount", {}).get("limb") == arm
            ),
            (0, 0),
        )
        transform = (
            shift((1.5 * sign, 0.5, 0))
            @ rot("Z", spread)
            @ rot("X", pitch)
            @ shift([0, -0.5, 0])
        )
        limbs[arm] = rig_block(arm, transform, (1, 2, 1), sleeve)
    bpy.ops.import_scene.gltf(
        filepath=str(base / "StudioUV" / item["file"]), merge_vertices=False
    )
    root = bpy.data.objects[Path(item["file"]).stem]
    moving = list(root.children)
    assert len(moving) == len(item["nodes"])
    primary = next(
        obj
        for obj in moving
        if "mount" in item["nodes"][obj.name] and obj.name[3:] not in ("Left", "Shield")
    )
    for obj in moving:
        props = item["nodes"][obj.name]
        assert len(obj.data.polygons) == props["triangles"]
        pivot = V(props["pivotStuds"])
        assert (obj.location - rot("X", 90).to_3x3() @ pivot * scale).length < 1e-5
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        group.objects.link(obj)
        obj.data.materials.clear()
        obj.data.materials.append(forge)
        if "mount" in props:
            m = props["mount"]
            mount = (
                shift(m["localStuds"]) @ M(m["rotationRows"]).to_4x4() @ rot("X", -90)
            )
            add(obj, limbs[m["limb"]], mount)
        else:
            add(obj, primary, shift(rot("X", 90).to_3x3() @ pivot))
        seen += 1
    bpy.data.objects.remove(root, do_unlink=True)
    bpy.context.view_layer.update()
    for obj in moving:
        mount = item["nodes"][obj.name].get("mount")
        if mount:
            rel = limbs[mount["limb"]].matrix_world.inverted() @ obj.matrix_world
            assert (rel.translation / scale - V(mount["localStuds"])).length < 1e-5
        else:
            assert (
                obj.matrix_local.translation / scale
                - rot("X", 90).to_3x3() @ V(item["nodes"][obj.name]["pivotStuds"])
            ).length < 1e-5
print("Verified R6 nodes", seen)
bpy.ops.object.camera_add(location=(0, -13, 0.831))
cam = s.camera = bpy.context.object
cam.rotation_euler = (math.radians(87), 0, 0)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 11.44
s.render.engine = "CYCLES"
s.cycles.samples = 5
s.cycles.use_denoising = False
s.cycles.max_bounces = 2
s.render.resolution_x = 2136
s.render.resolution_y = 1410
s.render.resolution_percentage = 100
s.world = bpy.data.worlds.new("Fit studio")
s.world.color = (0.34, 0.395, 0.49)
s.render.film_transparent = True
for loc, power in [((-4, -5, 6), 900), ((5, -4, 2), 450), ((2, 3, 5), 850)]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.data.energy = power
    lamp.data.size = 5
    lamp.rotation_euler = V(loc).to_track_quat("Z", "Y").to_euler()
s.render.filepath = "/tmp/mannequins.png"
bpy.ops.wm.save_as_mainfile(filepath=str(base / "Source/R6-Fit.blend"), compress=True)
bpy.ops.render.render(write_still=True)
