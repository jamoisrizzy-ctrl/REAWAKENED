"""blender -b -t 2 -P Build/studio.py. Set QUICK=1 for draft renders only."""

import bpy, json, os, math
from pathlib import Path
from mathutils import Vector as V, Matrix

sets = json.load(open(os.environ.get("FORGE_DATA", "/tmp/forge.json")))
base = Path.cwd()
quick = os.getenv("QUICK")
only = os.getenv("ONLY", "").split()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
mat = bpy.data.materials.new("REAWAKENED | Forge 256")
mat.use_nodes = True
mat.use_backface_culling = True
bpy.context.preferences.filepaths.save_version = 0
nodes = mat.node_tree.nodes
wire = mat.node_tree.links.new
p = nodes.get("Principled BSDF")


def texture(s, y):
    node = nodes.new("ShaderNodeTexImage")
    node.location = (-860, y)
    im = bpy.data.images.load(str(base / f"Textures/Forge256_{s}.png"))
    if s != "Color":
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    node.image = im
    return node.outputs[0]


wire(texture("Color", 360), p.inputs["Base Color"])
sep = nodes.new("ShaderNodeSeparateColor")
sep.location = (-490, 0)
wire(texture("ORM", 30), sep.inputs[0])
wire(sep.outputs[1], p.inputs["Roughness"])
wire(sep.outputs[2], p.inputs["Metallic"])
nm = nodes.new("ShaderNodeNormalMap")
nm.location = (-490, -310)
wire(texture("Normal", -310), nm.inputs["Color"])
wire(nm.outputs[0], p.inputs["Normal"])
roots = {}


def slug(id):
    return id + "_" + sets[id]["title"].replace(" & ", "_").replace(" ", "_")


for index, (id, s) in enumerate(sets.items()):
    name = slug(id)
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    roots[id] = root
    root.empty_display_size = 0.04
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for k, m in s["parts"].items():
        mesh = bpy.data.meshes.new(id + "_" + k)
        mesh.from_pydata(
            [0.28 * (V(v) - V(m["origin"])) for v in m["verts"]], [], m["faces"]
        )
        mesh.update()
        assert not mesh.validate(verbose=True)
        uv = mesh.uv_layers.new(name="ForgeUV")
        for poly, cs in zip(mesh.polygons, m["uv"]):
            for l, c in zip(poly.loop_indices, cs):
                uv.data[l].uv = c
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(mesh.name, mesh)
        col.objects.link(obj)
        obj.parent = root
        mod = obj.modifiers.new("Split n-gons for tangents", "TRIANGULATE")
        mod.min_vertices = 5
        obj.location = 0.28 * (V(m["origin"]) + V(m["offset"]))
        obj.select_set(True)
    if not quick:
        bpy.ops.export_scene.gltf(
            filepath=str(base / f"GLB/{name}.glb"),
            use_selection=True,
            export_format="GLB",
            export_yup=True,
            export_tangents=True,
            export_apply=True,
        )
    root.location = V(((index % 3) * 1.31, -(index // 3) * 1.57, 0))
bpy.ops.object.select_all(action="DESELECT")
scene.world = bpy.data.worlds.new("Slate")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.17, 0.21, 0.28, 1)
bg.inputs[1].default_value = 0.66
scene.render.engine = "CYCLES"
scene.cycles.samples = 4 if quick else 10
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.render.film_transparent = True
scene.render.resolution_x = 580 if quick else 1280
scene.render.resolution_y = 420 if quick else 960
scene.render.resolution_percentage = 100
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
if not quick:
    bpy.ops.wm.save_as_mainfile(
        filepath=str(base / "Source/Starter.blend"), compress=True
    )
# Studio fixture, view vector in model axes and clockwise image roll
views = {
    "F1": ((0.31, -1, 0.24), 61),
    "F2": ((0.35, -1, 0.42), 53),
    "F3": ((0.38, -1, 0.265), -13),
    "A1": ((0.27, -1, 0.32), 61),
    "A2": ((0.33, -1, 0.37), 58),
    "A3": ((0.22, -1, 0.32), 47),
    "T1": ((0.265, -1, 0.47), 34),
    "T2": ((0.24, -1, 0.44), 32),
    "T3": ((0.29, -1, 0.39), 54),
    "M1": ((0.58, -1, 0.57), -18),
    "M2": ((0.46, -1, 0.31), -8),
    "M3": ((-0.56, -1, 0.6), 23),
    "R1": ((0.15, -1, 0.47), 60),
    "R2": ((0.34, -1, 0.44), 56),
    "R3": ((0.87, -1, -0.76), 61),
    "H1": ((0.66, -1, 0.49), -13),
    "H2": ((0.24, -1, 0.21), -11),
    "H3": ((0.31, -1, 0.32), 60),
}


def create(kind, name):
    data = (
        getattr(bpy.data, kind).new(name, "AREA")
        if kind == "lights"
        else bpy.data.cameras.new(name)
    )
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


scene.camera = cam = create("cameras", "Portrait")
cam.data.type = "ORTHO"
cam.data.clip_start = 0.001
lights = []
for x, y, z, w, h, power, color in [
    (-1, 1.2, 1.4, 1.85, 0.86, 83, (1, 0.91, 0.82)),
    (0.62, 0.84, -0.8, 2, 0.31, 98, (0.67, 0.79, 1)),
    (1.37, -0.32, 0.56, 0.32, 1.89, 42, (0.87, 0.94, 1)),
    (-0.26, -1, 0.21, 1.4, 0.33, 16, (1, 0.82, 0.68)),
    (-1.16, -0.1, -0.61, 0.28, 1.6, 56, (0.93, 0.94, 1)),
]:
    a = create("lights", "Softbox")
    a.data.energy = power * 0.38
    a.data.shape = "RECTANGLE"
    a.data.size = w
    a.data.size_y = h
    a.data.color = color
    lights.append((a, V((x, y, z))))
for id, root in roots.items():
    if only and id not in only:
        continue
    for other in roots.values():
        for obj in other.children:
            obj.hide_render = other != root
    direction, roll = views[id]
    rot = V(direction).to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(
        math.radians(roll), 3, "Z"
    )
    cam.rotation_euler = rot.to_euler()
    bpy.context.view_layer.update()
    points = [
        rot.transposed() @ (obj.matrix_world @ v.co)
        for obj in root.children
        for v in obj.data.vertices
    ]
    bounds = list(zip(*points))
    center = rot @ V([(min(a) + max(a)) * 0.5 for a in bounds])
    cam.location = center + rot @ V([0, 0, 3])
    cam.data.ortho_scale = (
        max(
            max(bounds[0]) - min(bounds[0]),
            (max(bounds[1]) - min(bounds[1]))
            * scene.render.resolution_x
            / scene.render.resolution_y,
        )
        * 1.106
    )
    for a, v in lights:
        a.location = center + rot @ v
        a.rotation_euler = (rot @ v.to_track_quat("Z", "Y").to_matrix()).to_euler()
    scene.render.filepath = os.environ.get("RENDERS", "/tmp") + "/" + id + ".png"
    bpy.ops.render.render(write_still=True)
