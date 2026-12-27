"""Blender 4.3.2. Store coordinates are in metres with the shopfront at y=0."""

import os, sys, json, struct

sys.dont_write_bytecode = True
from pathlib import Path
from math import pi, cos, sin
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "assets/buildings/source"))
import generate as g
from generate import (
    box,
    rod,
    wall,
    module,
    Part,
    prism,
    outline,
    metal,
    gray,
    white,
    brick,
    tile,
    zinc,
    steel,
    jade,
    coal,
    stone,
)

NAMES = ["CS01_Corner", "CS02_24Hour", "CS03_Urban"]
PRINT = "Merchandise"
SIGN = "StoreGraphics"
GLASS = "ShopGlass"
LAMP = "OpalLight"


def sw(i):
    return -1 - i


(
    black,
    iron,
    mid,
    silver,
    ivory,
    wood,
    oak,
    brown,
    green,
    sun,
    blue,
    aqua,
    red,
    yellow,
    leaf,
    pine,
    sky,
    slate,
    cream,
    ice,
    orange,
) = map(sw, range(21))
maps = {}


def material(k, simple=False):
    name = k if isinstance(k, str) else g.label(k)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    b = bs.inputs
    tint = "FFFFFF"

    def link(output, socket):
        nt.links.new(output, socket)

    def texture(path, x, y, data=False):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(path), check_existing=True)
        t.location = x, y
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        return t.outputs[0]

    if k in [PRINT, SIGN]:
        path = ROOT / "Textures" / (k + ".png")
        col = texture(path, -600, 300)
        b["Roughness"].default_value = 0.49
        files = [path]
    else:
        r = g.info(g.glass if k == GLASS else g.opal if k == LAMP else k)
        tint = r["tint"]
        path = (g.ROOT / r["maps"]["baseColor"]).resolve()
        files = [path, path.with_name("normal.png"), path.with_name("orm.png")]
        col = texture(path, -850, 300)
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.location = (-340, -570)
        link(texture(files[1], -850, -630, True), n.inputs["Color"])
        link(n.outputs[0], b["Normal"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-340, -120)
        link(texture(files[2], -850, -165, True), sep.inputs[0])
        link(sep.outputs[1], b["Roughness"])
        link(sep.outputs[2], b["Metallic"])
        if tint != "FFFFFF":
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.location = (-400, 300)
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            mix.inputs[2].default_value = g.linear(tint)
            link(col, mix.inputs[1])
            col = mix.outputs[0]
        if k == GLASS:
            b["Alpha"].default_value = 0.155
            m.surface_render_method = "BLENDED"
            m.show_transparent_back = False
    link(col, b["Base Color"])
    if k in [SIGN, LAMP]:
        link(col, b["Emission Color"])
        b["Emission Strength"].default_value = 0.62 if k == SIGN else 4
    maps[name] = dict(files=[os.path.relpath(f, ROOT) for f in files], tint=tint)
    m.diffuse_color = g.linear(tint)
    return m


g.material = material
oldface = g.face


def quad(k, points, region):
    x, y, w, h = region
    a = 1.5
    st = [
        ((x + a + (w - 2 * a) * u) / 512, 1 - (y + a + (h - 2 * a) * v) / 512)
        for u, v in [(0, 1), (1, 1), (1, 0), (0, 0)]
    ]
    g.P.faces.append((k, points, st))


def face(k, pts, uv=None):
    if isinstance(k, int) and k < 0:
        i = -k - 1
        x, y = 16 + i % 16 * 32, 464 + i // 16 * 32
        # Keep each polygon inside its solid colour swatch.
        if uv is None:
            uv = [p[:2] for p in pts]
        a, b = zip(*uv)

        def s(u, values):
            return 12 * ((u - min(values)) / (max(values) - min(values) or 1) - 0.5)

        g.P.faces.append((PRINT, pts, [((x + s(u, a)) / 512, 1 - (y + s(v, b)) / 512) for u, v in uv]))
    elif k in [GLASS, LAMP]:
        oldface(g.glass if k == GLASS else g.opal, pts, uv)
        _, p, t = g.P.faces.pop()
        g.P.faces.append((k, p, t))
    else:
        oldface(k, pts, uv)


g.face = face


def decal(x, y, z, w, h, r, m=SIGN, back=False):
    if back:
        w = -w
    u, v = x - w / 2, x + w / 2
    quad(m, [(u, y, z), (v, y, z), (v, y, z + h), (u, y, z + h)], r)


def dept(i):
    return (i % 4 * 128, 416 + i // 4 * 48, 128, 48)


def poster(i):
    return (96 * i, 288, 96, 128)


def pack(i):
    return (64 * (i % 8), 96 * (i // 8), 64, 96)


def lcd(i):
    return (128 * i, 412, 128, 36)


def price(x, y, z, w, i):
    decal(x, y, z, w, 0.036, (i % 8 * 64, 384, 64, 28), PRINT)


static = []


def put(p, x, y, z=0, a=0, group="Fitout", name=None):
    if p.mesh is None:
        p.mesh = g.create_mesh(p.name, p.faces)
    o = bpy.data.objects.new(name or p.name, p.mesh)
    if group not in bpy.data.collections:
        bpy.context.scene.collection.children.link(bpy.data.collections.new(group))
    bpy.data.collections[group].objects.link(o)
    o.location = x, y - D / 2, z
    o.rotation_euler.z = a
    if group in ("Roof", "Lighting", "Storefront", "MX03", "Structure") or p.name in (
        "entry",
        "riser",
        "condenser",
        "sash",
    ):
        static.append((o, p))
    return o


# Stock is part of the bay mesh, with independent takeable items on the counters.
def packet(i, x, y, z, w, d, h, kind, enclosed=False):
    # Narrow heat-sealed tops, tapered noodle tubs, cartons or faceted bottles.
    if kind == "bottle":
        n = 6
        r = w * 0.5

        def row(radius, height):
            return [
                (x + sin((j - 1) * pi / 3) * radius, y - cos((j - 1) * pi / 3) * radius, z + height)
                for j in range(n)
            ]

        bottom = row(r, 0)
        top = row(r, h * 0.8)
        cap = row(r * 0.48, h * 0.94)
        for j in [5, 0, 1, 2]:
            l = (j + 1) % n
            points = [bottom[j], bottom[l], top[l], top[j]]
            if j < 2:
                u, v, uw, vh = pack(i)
                quad(PRINT, points, (u + j * 31, v, 33, vh))
            else:
                quad(PRINT, points, pack(i))
            face(sky, [top[j], top[l], cap[l], cap[j]], [(0, 0), (1, 0), (1, 1), (0, 1)])
        face(ivory, cap)
        return
    lo, hi = (0.82, 1) if kind == "cup" else (1, 1)

    def layer(z, w, d):
        return [(a, b, z) for a, b in outline(w, d, 0, x, y)]

    layers = [layer(z, w * lo, d * lo)]
    if kind == "bag":
        layers.append(layer(z + h * 0.72, w * 0.96, d * 0.87))
    layers.append(layer(z + h, w * hi, d * hi if kind != "bag" else 0.009))
    for k, (a, b) in enumerate(zip(layers, layers[1:])):
        for j in range(4):
            if j == 2 and enclosed:
                continue
            l = (j + 1) % 4
            u, v, uw, vh = pack(i)
            if kind == "bag":
                v += 25 if k == 0 else 0
                vh = 71 if k == 0 else 28
            if j % 2:
                uw = 12
            quad(PRINT, [a[j], a[l], b[l], b[j]], (u, v, uw, vh))
    face(ivory if kind == "cup" else silver, layers[-1])


@module
def Gondola(style, end):
    box(iron, 0, 0, 0, 1.3, 0.79, 0.145, "b")
    box(silver, 0, 0, 0.14, 1.28, 0.055, 1.33)
    for x in [-0.628, 0.628]:
        box(mid, x, 0, 0.14, 0.036, 0.126, 1.39)
    for k in range(5):
        z = 0.144 + k * 0.328
        box(ivory, 0, 0, z, 1.31, 0.855, 0.032)
        for s in [-1, 1]:
            box(black, 0, s * 0.429, z - 0.014, 1.31, 0.014, 0.044, "bt")
            if k == 4:
                continue
            kind = ["bag", "cup", "carton"][(style + k // 2) % 3]
            count = 7 if kind == "bag" else 8
            for j in range(count):
                i = (style * 3 + 2 * k + j // 2 + (s + 1) * 2) % 8
                if kind == "cup":
                    i = 8 + i % 4
                if kind == "carton":
                    i += 24 if style == 2 else 8
                x = (j + 0.5 - count / 2) * 1.24 / count
                h = {"bag": 0.239, "cup": 0.155, "carton": 0.213}[kind] + 0.009 * (i % 3)
                packet(i, x, s * 0.312, z + 0.033, 1.15 / count, 0.145, h, kind)
                if j % 2 == 0:
                    decal(x, s * 0.437, z - 0.011, 0.088, 0.036, (i % 8 * 64, 384, 64, 28), PRINT, s > 0)
            # Secondary stock occupies the depth behind the front row.
            box(sw([20, 6, 3, 9, 8, 2][(k + style) % 6]), 0, s * 0.139, z + 0.033, 1.19, 0.18, h * 0.81, "b")
    box(iron, 0, 0, 1.5, 1.3, 0.068, 0.106)
    # Promotional end boards with a shadow gap and top rail.
    for side in [-1, 1]:
        if side != end and end != 0:
            continue
        x = side * 0.672
        box(iron, x, 0, 0.139, 0.025, 0.587, 1.372)
        box(wood, x + side * 0.019, 0, 0.213, 0.019, 0.533, 1.232)
        x += 0.031 * side
        a, b = -0.241 * side, 0.241 * side
        quad(SIGN, [(x, a, 0.663), (x, b, 0.663), (x, b, 1.304), (x, a, 1.304)], poster(style))
        box(black, x, 0, 0.494, 0.042, 0.508, 0.048)

    for s in [-1, 1]:
        decal(0, s * 0.036, 1.502, 0.284, 0.101, dept(4 + style), SIGN, s > 0)


@module
def ColdCase(style):
    box(iron, 0, 0.26, 0, 0.884, 0.18, 2.185, "b")
    for x in [-0.42, 0.42]:
        box(silver, x, -0.083, 0.02, 0.04, 0.52, 2.165)
        box(LAMP, x * 0.94, -0.311, 0.228, 0.012, 0.016, 1.737)
    box(black, 0, -0.075, 0, 0.84, 0.54, 0.23)
    for k in range(4):
        box(mid, 0, -0.348, 0.062 + k * 0.034, 0.74, 0.012, 0.009, "2")
    box(ivory, 0, -0.075, 1.976, 0.84, 0.54, 0.21)
    decal(0, -0.347, 1.992, 0.48, 0.18, dept(2 + style % 2))
    for k in range(6):
        z = 0.23 + 0.29 * k
        box(silver, 0, -0.078, z, 0.79, 0.47, 0.02)
        box(black, 0, -0.31, z - 0.01, 0.79, 0.02, 0.04)
        count = 7 if k % 2 else 6
        for j in range(count):
            i = (j // 3 + k * 3 + style * 4) % 8
            x = (j + 0.5 - count / 2) * 0.765 / count
            packet(
                16 + i if k % 2 else 24 + i,
                x,
                -0.221,
                z + 0.021,
                0.69 / count,
                0.111,
                0.241 if k % 2 else 0.206,
                "bottle" if k % 2 else "carton",
                True,
            )
            if j % 3 == 1:
                price(x, -0.322, z - 0.009, 0.09, i)
        box(slate, 0, 0.018, z + 0.021, 0.746, 0.32, 0.19, "b")


@module
def CoolerDoor():
    for x in [0.016, 0.85]:
        box(black, x, 0, 0, 0.032, 0.044, 1.76)
    for z in [0, 1.728]:
        box(black, 0.433, 0, z, 0.81, 0.044, 0.032)
    box(silver, 0.802, -0.055, 0.61, 0.026, 0.04, 0.54)
    for z in [0.61, 1.12]:
        box(black, 0.802, -0.03, z, 0.03, 0.074, 0.03)
    wall(GLASS, 0.433, 0, 0.03, 0.808, 1.70)


def cooler(x, y, i, a=0):
    put(ColdCase(i % 3), x, y, group="Refrigeration")
    o = put(
        CoolerDoor(),
        x - 0.433 * cos(a) + 0.38 * sin(a),
        y - 0.433 * sin(a) - 0.38 * cos(a),
        0.222,
        a,
        "Doors",
    )
    o["swing_degrees"] = -95


@module
def Checkout():
    box(black, 0, 0, 0, 2.25, 0.69, 0.108)
    box(oak, 0, 0, 0.107, 2.31, 0.733, 0.795)
    for j in range(22):
        box(wood, (j - 10.5) * 0.103, -0.377, 0.11, 0.081, 0.028, 0.785, "2bt")
    box(iron, 0, 0, 0.899, 2.41, 0.836, 0.069)
    box(cream, 0, 0, 0.966, 2.39, 0.83, 0.022)
    box(black, -0.56, -0.403, 0.359, 0.777, 0.039, 0.309)
    decal(-0.56, -0.425, 0.365, 0.764, 0.295, dept(0))
    for x in [-0.55, 0.55]:
        box(brown, x, 0.374, 0.216, 0.981, 0.02, 0.583)
        box(mid, x, 0.403, 0.69, 0.22, 0.039, 0.029)


@module
def Register():
    box(iron, 0, 0, 0, 0.425, 0.308, 0.087)
    box(black, 0, 0, 0.08, 0.075, 0.097, 0.26)
    box(black, 0, 0, 0.221, 0.476, 0.08, 0.294)
    decal(0, 0.042, 0.296, 0.415, 0.12, lcd(0), PRINT, True)
    box(mid, 0, -0.093, 0.354, 0.341, 0.103, 0.139)
    decal(0, -0.146, 0.37, 0.317, 0.096, lcd(0), PRINT)
    box(iron, 0.382, -0.15, 0, 0.181, 0.21, 0.075)
    box(black, 0.382, -0.15, 0.075, 0.166, 0.18, 0.014)
    for j in range(3):
        box([aqua, silver, orange][j], 0.345 + 0.038 * j, -0.188, 0.09, 0.023, 0.04, 0.009)


@module
def SnackTray():
    box(oak, 0, 0, 0, 0.655, 0.285, 0.078)
    for j in range(5):
        packet(j, (j - 2) * 0.125, 0, 0.078, 0.118, 0.128, 0.18, "bag")


@module
def HotBar(width):
    box(iron, 0, 0, 0, width - 0.09, 0.596, 0.875)
    for j in range(4):
        x = (j - 1.5) * width / 4
        box(wood, x, -0.311, 0.114, width / 4 - 0.019, 0.046, 0.74)
        box(black, x, -0.351, 0.74, 0.196, 0.033, 0.033)
    box(cream, 0, 0, 0.876, width + 0.05, 0.722, 0.069)
    box(wood, 0, 0.309, 0.945, width, 0.071, 1.266)
    box(iron, 0, 0.212, 1.895, width, 0.277, 0.306)
    decal(0, 0.07, 1.911, 0.737, 0.272, dept(1))
    box(LAMP, 0, 0.199, 1.866, width - 0.12, 0.07, 0.026)
    for j in [0, 1]:
        decal(0.711 + j * 0.345, 0.27, 1.342, 0.315, 0.423, poster(j * 2))
    for x in [-0.828, 0.27]:
        box(silver, x, 0.256, 1.469, 0.156, 0.028, 0.088)
        for u in [-0.036, 0.036]:
            box(iron, x + u, 0.235, 1.483, 0.044, 0.021, 0.056)


@module
def Microwave():
    box(silver, 0, 0, 0, 0.624, 0.439, 0.379)
    box(black, -0.054, -0.225, 0.037, 0.45, 0.02, 0.304)
    box(slate, -0.067, -0.24, 0.069, 0.354, 0.013, 0.23)
    box(iron, 0.224, -0.226, 0.039, 0.111, 0.028, 0.298)
    decal(0.224, -0.242, 0.252, 0.107, 0.04, lcd(1), PRINT)
    for z in [0.105, 0.172]:
        box(ivory, 0.22, -0.25, z, 0.055, 0.026, 0.035)
    box(ivory, 0.133, -0.266, 0.044, 0.025, 0.053, 0.291)


@module
def Boiler():
    box(iron, 0, 0.097, 0, 0.475, 0.206, 0.688)
    box(silver, 0, 0, 0.441, 0.479, 0.394, 0.258)
    box(mid, 0, -0.02, 0, 0.475, 0.466, 0.069)
    box(black, 0, -0.044, 0.066, 0.363, 0.301, 0.01)
    decal(0, -0.2, 0.536, 0.311, 0.093, lcd(1), PRINT)
    for x in [-0.088, 0.088]:
        rod(black, x, -0.117, 0.369, 0.027, 0.078)
        box(red if x < 0 else aqua, x, -0.208, 0.466, 0.051, 0.026, 0.041)


@module
def Cup(i):
    n = 10

    def ring(r, z):
        return [(sin((j - 1.5) * 2 * pi / n) * r, -cos((j - 1.5) * 2 * pi / n) * r, z) for j in range(n)]

    a, b = ring(0.047, 0), ring(0.071, 0.132)
    u, v, w, h = pack(i)
    for j in range(n):
        k = (j + 1) % n
        quad(PRINT, [a[j], a[k], b[k], b[j]], (u + (j % 3) * 20, v, 23, h))
    face(cream, a[::-1])
    rod(ivory, 0, 0, 0.13, 0.074, 0.007, n)
    rod(red if i == 8 else blue, 0, 0, 0.137, 0.068, 0.002, n)
    # Disposable wooden chopsticks
    for x in [-0.018, -0.01]:
        box(wood, x, 0, 0.139, 0.006, 0.198, 0.005)


@module
def Condiments():
    box(oak, 0, 0, 0, 0.312, 0.159, 0.047)
    rod(iron, -0.086, 0, 0.047, 0.06, 0.129, 8)
    for j in range(8):
        box(
            wood,
            -0.108 + (j % 4) * 0.015,
            0.012 * (1 if j < 4 else -1),
            0.176,
            0.009,
            0.011,
            0.116 + 0.012 * (j % 3),
        )
    box(ivory, 0.063, 0, 0.047, 0.152, 0.12, 0.105)
    box(mid, 0.063, 0, 0.152, 0.11, 0.027, 0.003)
    box(cream, 0.063, 0, 0.154, 0.083, 0.009, 0.061)


@module
def Stool():
    rod(black, 0, 0, 0, 0.209, 0.042, 10)
    rod(mid, 0, 0, 0.04, 0.044, 0.629)
    rod(black, 0, 0, 0.271, 0.131, 0.024)
    rod(oak, 0, 0, 0.654, 0.185, 0.052, 10)
    rod(wood, 0, 0, 0.706, 0.187, 0.019, 10)


@module
def WindowBar(w):
    box(wood, 0, 0, 0.972, w, 0.53, 0.069)
    for s in [-1, 1]:
        box(iron, s * (w / 2 - 0.108), 0, 0, 0.066, 0.425, 0.974)


@module
def EntryLeaf(w, side):
    # Local origin on outer jamb. Sliding panels sit ahead of the fixed panes.
    x = side * w / 2
    for u in [0.028, w - 0.028]:
        box(iron, u * side, 0, 0, 0.056, 0.068, 2.381)
    for z, h in [(0, 0.12), (2.311, 0.07)]:
        box(iron, x, 0, z, w - 0.11, 0.072, h)
    wall(GLASS, x, 0, 0.12, w - 0.112, 2.191)
    box(silver, x, -0.041, 0.064, w - 0.096, 0.017, 0.045)
    box(accent, x, 0, 0.953, w - 0.109, 0.026, 0.061)
    if I == 0:
        for t in [-1, 1]:
            box(silver, side * (w - 0.13), 0.085 * t, 0.782, 0.035, 0.033, 0.636)
            for z in [0.781, 1.385]:
                box(silver, side * (w - 0.13), 0.048 * t, z, 0.036, 0.092, 0.036)
        decal(x, -0.012, 1.22, 0.259, 0.074, lcd(2), PRINT)


@module
def FixedGlass(w, num, ads):
    box(coal, 0, 0, 0, w, 0.19, 0.197)
    box(zinc, 0, 0, 0.181, w + 0.018, 0.227, 0.055)
    wall(GLASS, 0, 0, 0.232, w, 2.656)
    for j in range(num + 1):
        x = -w / 2 + w * j / num
        box(metal, x, 0, 0.23, 0.052, 0.096, 2.69)
        box(silver, x, -0.052, 0.23, 0.017, 0.009, 2.66, "2")
    for z, h in [(0.232, 0.071), (2.389, 0.063), (2.829, 0.085)]:
        box(metal, 0, 0, z, w, 0.103, h)
    for z, h, m in [(0.935, 0.077, primary), (1.031, 0.024, accent)]:
        box(m, 0, -0.012, z, w, 0.014, h, "bt")
    for j in range(num):
        x = -w / 2 + (j + 0.5) * w / num
        if ads and (j == 0 or num > 3 and j == num - 1):
            decal(x, -0.02, 1.312, 0.442, 0.59, poster((j + ads - 1) % 4))
            decal(x, 0.021, 1.312, 0.442, 0.59, poster((j + ads - 1) % 4), SIGN, True)
        if j % 2 == 0:
            decal(x, -0.022, 0.942, 0.269, 0.065, (0, I * 96, 384, 96))


@module
def Fascia(w, kind):
    box(metal, 0, 0, -0.044, w, 0.346, 0.895)
    box(primary, 0, -0.173, 0.012, w, 0.056, 0.761, "2")
    for z, t, m in [(0.005, 0.064, accent), (0.092, 0.021, ivory), (0.75, 0.035, accent)]:
        box(m, 0, -0.209, z, w, 0.03, t, "2")
    if kind:
        r = (0, I * 96, 384, 96) if kind == 1 else (384, I * 96, 128, 96)
        width = min(w - 0.039, 2.66 if kind == 1 else 0.83)
        decal(0, -0.206, 0.114, width, 0.635, r)
        if kind == 1 and w > 7:
            decal(w / 2 - 1.402, -0.208, 0.178, 1.01, 0.501, (384, 352, 128, 64))
            decal(-w / 2 + 0.71, -0.208, 0.146, 0.74, 0.564, (384, I * 96, 128, 96))


@module
def Blade():
    for z in [0.22, 0.783]:
        box(metal, 0, 0.257, z, 0.106, 0.55, 0.083)
    box(black, 0, -0.489, 0, 0.224, 1.097, 1.028)
    for side in [-1, 1]:
        x = 0.117 * side
        y = -0.491
        box(primary, x, y, 0.041, 0.026, 1.016, 0.946)
        u, v = y - 0.476 * side, y + 0.476 * side
        x = 0.132 * side
        quad(SIGN, [(x, u, 0.154), (x, v, 0.154), (x, v, 0.874), (x, u, 0.874)], (384, I * 96, 128, 96))


@module
def Awning(w):
    g.slope(g.canvas, -w / 2, w / 2, -1.04, -0.04, 2.396, 2.901, 0.057)
    box(g.canvas, 0, -1.025, 2.254, w, 0.05, 0.148)
    for x in [-w / 2 + 0.067, w / 2 - 0.067]:
        box(metal, x, -0.531, 2.385, 0.036, 0.997, 0.042)
        box(metal, x, -0.029, 2.278, 0.06, 0.071, 0.561)


@module
def IceChest():
    box(iron, 0, 0, 0, 1.402, 0.661, 0.122)
    box(ivory, 0, 0, 0.118, 1.5, 0.755, 0.725)
    box(sky, 0, -0.382, 0.145, 1.458, 0.02, 0.61)
    decal(0, -0.397, 0.342, 1.002, 0.283, lcd(3), PRINT)
    box(silver, 0, 0, 0.842, 1.533, 0.78, 0.067)
    for x in [-0.364, 0.364]:
        box(slate, x, 0, 0.908, 0.698, 0.703, 0.021)
        box(ivory, x, -0.25, 0.929, 0.232, 0.03, 0.035)


@module
def Bench():
    for x in [-0.698, 0.698]:
        box(iron, x, 0, 0, 0.062, 0.469, 0.436)
    for j in range(4):
        box(oak, 0, (j - 1.5) * 0.13, 0.433, 1.711, 0.119, 0.058)


@module
def Bin(color):
    box(mid, 0, 0, 0, 0.414, 0.421, 0.826)
    box(color, 0, 0, 0.812, 0.443, 0.448, 0.098)
    box(black, 0, 0, 0.91, 0.256, 0.216, 0.008)
    box(cream, 0, -0.216, 0.54, 0.227, 0.018, 0.137)
    box(color, 0, -0.228, 0.578, 0.148, 0.011, 0.061)


@module
def Table():
    rod(iron, 0, 0, 0, 0.292, 0.055, 12)
    rod(black, 0, 0, 0.053, 0.061, 0.67)
    box(oak, 0, 0, 0.71, 0.832, 0.84, 0.064)
    for j in range(6):
        box(wood, (j - 2.5) * 0.139, 0, 0.772, 0.131, 0.835, 0.017)


@module
def Chair():
    for x in [-0.183, 0.183]:
        for y in [-0.168, 0.168]:
            box(iron, x, y, 0, 0.033, 0.033, 0.445 if y < 0 else 0.886)
    box(red, 0, 0, 0.435, 0.429, 0.421, 0.052)
    for j in range(2):
        box(red, 0, 0.172, 0.613 + j * 0.133, 0.433, 0.055, 0.107)


@module
def Planter():
    box(iron, 0, 0, 0, 1.434, 0.413, 0.468)
    box(brown, 0, 0, 0.467, 1.381, 0.373, 0.02)
    for j in range(12):
        x = (j - 5.5) * 0.111
        for k in range(3):
            y = (k - 1) * 0.119
            h = 0.731 + 0.149 * cos(j * 14 + k * 7)
            u = x + 0.109 * sin(j + k)
            v = y * 1.59
            pts = [(x - 0.052, y, 0.48), (x + 0.06, y, 0.48), (u + 0.044, v, h), (u - 0.044, v, h)]
            face([pine, leaf, sw(23)][(j + k) % 3], pts, [(0, 0), (1, 0), (1, 1), (0, 1)])


@module
def ACDeck():
    box(coal, 0, 0, 0, 1.351, 1.053, 0.112)
    box(white, 0, 0, 0.112, 1.28, 0.981, 0.915)
    wall(g.vent, 0, 0.496, 0.211, 1.16, 0.71, True)
    box(metal, 0, 0, 1.023, 1.322, 1.021, 0.064)
    quad(
        g.fan,
        [(-0.45, -0.45, 1.089), (0.45, -0.45, 1.089), (0.45, 0.45, 1.089), (-0.45, 0.45, 1.089)],
        (0, 0, 512, 512),
    )


@module
def CeilingPanel():
    box(silver, 0, 0, -0.072, 1.194, 0.34, 0.071, "t")
    box(LAMP, 0, 0, -0.084, 1.134, 0.276, 0.016, "t")


@module
def SplitAC():
    box(ivory, 0, 0, 0, 0.955, 0.955, 0.093)
    box(mid, 0, 0, -0.011, 0.609, 0.609, 0.015)
    for s in [-1, 1]:
        box(iron, s * 0.39, 0, -0.016, 0.068, 0.72, 0.02)
        box(iron, 0, s * 0.39, -0.016, 0.72, 0.068, 0.02)


@module
def Mat():
    box(iron, 0, 0, 0, 1.72, 0.783, 0.014)
    for j in range(11):
        box(black, 0, (j - 5) * 0.063, 0.013, 1.664, 0.023, 0.004, "b")


@module
def Suspended(i):
    box(iron, 0, 0, 0, 0.802, 0.091, 0.313)
    decal(0, -0.047, 0.014, 0.773, 0.286, dept(i))
    decal(0, 0.047, 0.014, 0.773, 0.286, dept(i), SIGN, True)
    for x in [-0.27, 0.27]:
        rod(iron, x, 0, 0.313, 0.009, 0.363, 5)


@module
def Kiosk():
    box(iron, 0, 0, 0, 0.742, 0.601, 1.849)
    box(silver, 0, -0.317, 0.126, 0.638, 0.058, 0.713)
    box(black, 0, -0.334, 0.957, 0.648, 0.107, 0.684)
    box(slate, 0, -0.391, 1.127, 0.494, 0.011, 0.377)
    decal(0, -0.399, 1.273, 0.445, 0.134, lcd(0), PRINT)
    box(mid, 0, -0.444, 0.859, 0.676, 0.282, 0.093)
    for j in range(3):
        box(ivory, 0.013, -0.387, 1 + 0.028 * j, 0.301, 0.03, 0.013)
    box(aqua, 0, -0.334, 0.53, 0.329, 0.06, 0.083)
    box(black, 0, -0.375, 0.551, 0.284, 0.046, 0.038)
    decal(0, -0.303, 1.655, 0.491, 0.181, dept(6))
    for sign in [-1, 1]:
        box(primary, sign * 0.348, -0.334, 0.712, 0.044, 0.059, 1.136)


@module
def WallDisplay():
    box(wood, 0, 0.078, 0, 1.298, 0.259, 2.204)
    box(iron, 0, -0.06, 0.28, 1.236, 0.126, 1.648)
    for j in range(5):
        z = 0.309 + j * 0.316
        box(silver, 0, -0.157, z, 1.283, 0.259, 0.038)
        for k in range(7):
            packet(
                (j * 3 + k // 2) % 8 + 8, (k - 3) * 0.167, -0.203, z + 0.039, 0.151, 0.137, 0.228, "carton"
            )
    decal(0, -0.061, 1.946, 0.595, 0.226, dept(7))


def fitout():
    # Public floor. The staff side of each till is accessible from the aisle end.
    cx = [-2.338, -3.954, -3.69][I]
    cy = [1.51, 1.74, 1.77][I]
    put(Checkout(), cx, cy, name="Checkout_Counter")
    put(Register(), cx + 0.253, cy, 0.988, group="Interactive")
    put(SnackTray(), cx - 0.666, cy - 0.121, 0.988, group="Interactive")
    put(Suspended(0), cx, cy, 2.324)
    put(Mat(), entry, 0.598)
    # Wall-side merchandising, reachable from each end of the shop.
    aleft = [-3.8, -5.8, -5.311][I]
    put(WallDisplay(), aleft + 0.486, 2.895, 0, pi / 2, "Aisles")
    if I:
        if I == 1:
            put(Kiosk(), aleft + 0.576, 4.615, 0, pi / 2, "Interactive", name="Self_Service")
        else:
            put(WallDisplay(), aleft + 0.486, 4.492, 0, pi / 2, "Aisles")
        put(WallDisplay(), aleft + 0.486, 6.081, 0, pi / 2, "Aisles")
    if I == 2:
        put(WallDisplay(), aleft + 0.486, 7.412, 0, pi / 2, "Aisles")
    if not I:
        put(WallDisplay(), W / 2 - 0.486, 4.464, 0, -pi / 2, "Aisles")

    for n, x in enumerate([[-1.523, 1.433], [-3.34, -0.638, 2.056], [-3.056, -0.512, 2.106, 4.74]][I]):
        y = [3.82, 4.835, 5.841][I]
        for j in range(I + 1):
            put(
                Gondola((n + j) % 4, 0 if not I else -1 if j == 0 else 1 if j == I else 2),
                x,
                y + 1.321 * (j - I / 2),
                0,
                pi / 2,
                "Aisles",
            )
        if I:
            put(Suspended(4 + n), x, y - 0.514 * I, 2.324)
    for j in range([6, 10, 9][I]):
        cooler([-2.24, -4.061, -4.015][I] + j * 0.898, D - 0.577, j)
    if I:
        hx, hy, a = (5.226, 5.368, -pi / 2) if I == 1 else (5.447, D - 0.613, pi)

        def hot(p, x, y=0, z=0.945):
            put(p, hx + x * cos(a) - y * sin(a), hy + x * sin(a) + y * cos(a), z, a, "Interactive")

        hot(HotBar(2.823), 0, 0, 0)
        hot(Microwave(), -0.917)
        hot(Boiler(), -0.241)
        hot(Microwave(), 0.441)
        hot(Condiments(), 1.079, 0.143)
        for k in range(2):
            hot(Cup(8 + k), 1.074, -0.213 + 0.162 * k)
        for k in range(2):
            hot(Cup(10 - k), 0.872, -0.149 + 0.157 * k)
        bx = [0, 2.847, 3.583][I]
        w = [0, 3.751, 5.209][I]
        put(WindowBar(w), bx, 0.45)
        put(Condiments(), bx - w / 2 + 0.214, 0.414, 1.041, group="Interactive")
        for j in range(4 + I):
            x = bx + w * ((j + 0.5) / (4 + I) - 0.5)
            put(Stool(), x, 1.212)
            if j % 3 == 1:
                put(Cup(8 + j % 4), x, 0.466, 1.041, group="Interactive")
    if I == 2:
        for j in range(4):
            cooler(6.914, 4.639 + j * 0.9, j, -pi / 2)
        for x in [1.37, 3.611, 5.852]:
            put(Table(), x, -1.631, group="Terrace")
            for s in [-1, 1]:
                put(Chair(), x + s * 0.774, -1.631, 0, -s * pi / 2, "Terrace")
            put(Cup(9), x + 0.165, -1.631, 0.79, group="Interactive")
            put(Planter(), x, -2.724, group="Terrace")
    if I == 0:
        put(IceChest(), -2.573, -0.625, group="Interactive")
        put(Bench(), 3.14, -0.552, 0, pi / 4, "Street")
    if I == 1:
        put(Planter(), 3.447, -0.478, group="Street")
        put(Planter(), 1.926, -0.478, group="Street")
        put(IceChest(), -4.142, -0.622, group="Interactive")
    for j in range(2):
        put(Bin([green, blue][j]), W / 2 + 0.44, cut + 0.621 + 0.475 * j, 0, pi / 2, "Street")


def envelope():
    g.P = Part("Podium")
    r = W / 2
    left = -r if I != 2 else -5.311
    right = r - cut
    rear = [brick, tile, gray][I]
    # Splayed glass or square corner, and a separate street entrance to MX03 upstairs.
    if I == 2:
        box(stone, (-r + left) / 2, D / 2, 0, r + left, D, 4.02, "bt")
        put(g.entry(1.579, 0), -6.418, 0, group="Street", name="Upper_Lobby")
        decal(-6.411, -0.026, 2.784, 1.084, 0.542, (384, 288, 128, 64))
        put(g.sash(1.84, 1.796, metal, g.smoke, 2, 0), -r, 2.178, 0.64, -pi / 2, "Street")
    box(rear, left + 0.117, D / 2 - 0.0015, 0, 0.234, D - 0.003, 3.0, "bt")
    box(rear, (r + left) / 2, D - 0.119, 0, r - left - 0.004, 0.238, 3.0, "bt")
    ret = [3.531, 3.635, 3.924][I]
    box(rear, r - 0.119, (D + ret) / 2 - 0.119, 0, 0.238, D - ret - 0.238, 3.0, "bt")
    for x in [left + 0.246, r - 0.246]:
        start = 0 if x < 0 else ret
        box(cream, x, (D + start) / 2, 0.083, 0.027, D - start - 0.03, 2.925, "bt")
        box(primary, x, (D + start) / 2, 2.369, 0.056, D - start - 0.041, 0.218)
        box(accent, x, (D + start) / 2, 2.327, 0.059, D - start - 0.041, 0.031)
        box(iron, x, (D + start) / 2, 0, 0.063, D - start - 0.03, 0.123, "b")
    for z, h, m in [(0, 3, cream), (2.362, 0.225, primary), (2.323, 0.032, accent)]:
        box(m, (left + r) / 2, D - (0.248 if not z else 0.279), z, r - left - 0.456, 0.041, h, "2bt")
    # Floor and suspended acoustic grid, clipped to the corner line.
    poly = outline(r - left, D, cut, (left + r) / 2, D / 2)
    face(tile, [(x, y, 0) for x, y in poly])
    prism(rear, poly, 3, 1.02 if I == 2 else 1.0, jade, "t" if I == 2 else "")
    face(ivory, [(x, y, 2.998) for x, y in reversed(poly)])
    for j in range(1, int(D / 0.612) + 1):
        y = j * 0.612
        end = r - max(0.16, cut - y + 0.146)
        box(silver, (left + end) / 2, y, 2.987, end - left, 0.013, 0.012, "t")
    for j in range(1, int((r - left) / 0.612) + 1):
        x = left + j * 0.612
        start = max(0.12, x - right + 0.103)
        box(silver, x, (D + start) / 2, 2.986, 0.013, D - start, 0.013, "t")
    for j in range(3 + I):
        for k in range(3 + I):
            x = left + (j + 0.5) * (r - left) / (3 + I)
            y = (k + 0.5) * D / (3 + I)
            put(CeilingPanel(), x, y, 2.983, group="Lighting")
    for x in [left + (r - left) * 0.336, left + (r - left) * 0.664]:
        put(SplitAC(), x, D * 0.41, 2.897, group="Lighting")
    # Framing and entry track
    for x in [left + 0.196, right - 0.091]:
        box(rear, x, 0.068, 0, 0.37 if x < 0 else 0.225, 0.313, 3.0, "bt")
    if cut:
        box(rear, r - 0.052, cut + 0.078, 0, 0.301, 0.229, 3.01, "bt")
    for a, b, i in [(left + 0.374, entry - gap / 2, 1), (entry + gap / 2, right - 0.185, 2)]:
        put(FixedGlass(b - a, max(1, round((b - a) / 1.377)), i), (a + b) / 2, 0.085, group="Storefront")
    put(
        FixedGlass(ret - cut - 0.209, max(1, round((ret - cut) / 1.36)), 3),
        r - 0.087,
        (ret + cut + 0.19) / 2,
        0,
        pi / 2,
        "Storefront",
    )
    if cut:
        put(
            FixedGlass(cut * 2**0.5 - 0.266, 2, 0),
            r - cut / 2 - 0.066,
            cut / 2 + 0.066,
            0,
            pi / 4,
            "Storefront",
        )
    for s in [-1, 1]:
        x = entry - s * gap / 2
        box(metal, x, 0.055, 0, 0.084, 0.17, 2.931, "bt")
        o = put(
            EntryLeaf(gap / 2, s),
            x,
            -0.084,
            0.008,
            group="Doors",
            name="Entry_West" if s == 1 else "Entry_East",
        )
        if I:
            o["travel_x_m"] = -s * gap / 2
        else:
            o["swing_degrees"] = -s * 96.0
    wall(GLASS, entry, -0.081, 2.431, gap, 0.412)
    box(iron, entry, -0.03, 2.389, gap + 0.114, 0.233, 0.157)
    box(silver, entry, -0.15, 2.424, gap + 0.092, 0.019, 0.068)
    box(black, entry, -0.177, 2.457, 0.279, 0.064, 0.078)
    box(aqua, entry, -0.212, 2.48, 0.047, 0.009, 0.018)
    box(metal, (left + right) / 2, 0.029, 2.808, right - left, 0.329, 0.195)
    box(metal, r - 0.038, (ret + cut) / 2, 2.808, 0.323, ret - cut, 0.195)
    if cut:
        p = Part("CornerHeader")
        save = g.P
        g.P = p
        box(metal, 0, 0, 2.807, cut * 2**0.5, 0.337, 0.196)
        g.P = save
        put(p, r - cut / 2, cut / 2, 0, pi / 4, "Storefront")
    put(Fascia(right - left + 0.14, 1), (left + right) / 2, -0.224, 2.921, group="Storefront")
    if cut:
        put(
            Fascia(cut * 2**0.5 + 0.195, 2),
            r - cut / 2 + 0.158,
            cut / 2 - 0.158,
            2.921,
            pi / 4,
            "Storefront",
        )
    swidth = ret - cut + 0.57
    put(
        Fascia(swidth, 1 if I else 2),
        r + 0.219,
        cut + swidth / 2 - (0.089 if cut else 0.316),
        2.921,
        pi / 2,
        "Storefront",
    )
    # Return trim covers the mitres between differently angled light boxes.
    for x, y in ([(right + 0.13, -0.284), (r + 0.29, cut - 0.117)] if cut else [(r + 0.155, -0.178)]):
        rod(metal, x, y, 2.879, 0.208, 0.894, 8)
    put(Blade(), right - 0.317, -0.554, 3.218 if I == 2 else 3.391, group="Storefront")
    if I == 0:
        put(Awning(2.401), -2.48, 0, group="Storefront")
    else:
        # Slim aluminium canopy. A deeper timber soffit covers the urban terrace.
        width = right - left + 0.094
        depth = 1.154 if I == 1 else 2.552
        x = (right + left) / 2
        box(metal, x, -depth / 2, 2.719, width, depth, 0.163)
        box(accent, x, -depth - 0.014, 2.747, width, 0.033, 0.035)
        box(LAMP, x, -depth + 0.142, 2.705, width - 0.192, 0.052, 0.018)
        if I == 2:
            for j in range(13):
                box(oak, 3.667, -0.19 - j * 0.17, 2.681, 7.387, 0.144, 0.049, "t")
            for px in [0.117, 7.187]:
                box(iron, px, -2.287, 0, 0.118, 0.118, 2.699, "bt")
                box(steel, px, -2.287, 0.013, 0.165, 0.165, 0.39)
        for j in range(8):
            px = left + (j + 0.5) * (right - left) / 8
            box(LAMP, px, -depth * 0.612, 2.661, 0.204, 0.188, 0.035)
    put(g.entry(1.125, 2), r - 1.727, D, 0, pi, "Street", name="Service_Facade")
    for j in range(1 + I):
        put(g.condenser(), r, D - 1.865 - j * 1.259, 1.921, pi / 2, "Street")
    put(g.condenser(), left if I != 2 else -r, D - 2.792, 1.789, -pi / 2, "Street")
    if I != 2:
        for side in [-1, 1]:
            put(g.riser(4.207, side == 1), side * r, D - 0.823, 0, side * pi / 2, "Street")
        for j, (x, y, w, a) in enumerate(g.edges(poly)):
            put(g.parapet(round(w, 5)), x, y, 4 + 0.002 * (j % 3), a, "Roof")
        for j in range(I + 1):
            put(ACDeck(), -r + 1.51 + j * 1.472, D - 1.613, 4, group="Roof")
        for j in range(2):
            x = r - 1.215 - 0.414 * j
            rod(zinc, x, D - 1.317, 4, 0.088, 0.679 - j * 0.165)
            rod(metal, x, D - 1.317, 4.679 - j * 0.165, 0.147, 0.098)
        box(metal, 0, D - 0.819, 4, 2 * r - 2.31, 0.216, 0.107, "b")
        if I:
            for k in range(5):
                box(metal, 0, 0.066, 4.459 + k * 0.104, W - 0.459, 0.112, 0.057)
            for j in [-1, 0, 1]:
                box(iron, (W / 2 - 0.408) * j, 0.114, 4.256, 0.078, 0.071, 0.667)
    put(g.P, 0, 0, group="Structure")
    if I == 2:
        # Regenerate the exact original MX03 above the ground-storey band.
        spec = g.streets[2]
        assert spec[:4] == ("MX03", "Seongsu", W, D)
        g.idx = 3
        g.phase = (3 * 0.314159) % 1
        g.main, g.accent = spec[5:7]
        g.instances = []
        g.P = Part("MX03_Upper")
        retail = g.retail
        g.retail = lambda *args: g.P.faces.clear()
        g.street(spec)
        g.retail = retail
        put(g.P, 0, D / 2, group="MX03")
        for p, x, y, z, a in g.instances:
            put(p, x, y + D / 2, z, a, "MX03")
        g.phase = 0


def studio(name):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(os.getenv("SAMPLES", "12"))
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 2
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 1
    sc.cycles.use_fast_gi = True
    sc.cycles.ao_bounces = 2
    sc.cycles.sample_clamp_indirect = 2.8
    sc.cycles.use_adaptive_sampling = False
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Daylight")
    sc.world.color = (0.58, 0.702, 0.902)
    sc.world.light_settings.distance = 1.23

    def light(label, kind, pos, power, c):
        l = bpy.data.lights.new(label, kind)
        l.energy = power
        l.color = c
        obj = g.link(label, l)
        obj.location = pos
        return obj

    o = light("Afternoon", "SUN", (0, 0, 18), 4.24, (1, 0.858, 0.714))
    o.data.angle = 0.157
    o.rotation_euler = Vector((0.613, 0.891, -1.22)).to_track_quat("-Z", "Y").to_euler()
    for j in range(2 + I):
        for k in range(2):
            x = (W - (2.16 if I == 2 else 0)) * ((j + 0.5) / (2 + I) - 0.5) + (1.08 if I == 2 else 0)
            y = D * (k - 0.5) * 0.471
            o = light("ShopFill", "AREA", (x, y, 2.773), 139 + I * 44, (1, 0.939, 0.818))
            o.data.size = 2.53
    cam = sc.camera = g.link("StreetView", bpy.data.cameras.new("StreetView"))
    cam.data.clip_end = 500

    def aim(pos, target, lens):
        cam.location = pos
        cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens

    L = int(os.getenv("SIZE", "1280"))

    def frame():
        sc.render.resolution_x = L
        sc.render.resolution_y = round(L * 0.75)
        cam.data.type = "ORTHO"
        view = Vector((0.518, -0.854, 0.364 if I != 2 else 0.406)).normalized()
        q = (-view).to_track_quat("-Z", "Y")
        points = [
            q.inverted() @ (ob.matrix_world @ v.co)
            for ob in sc.objects
            if ob.type == "MESH"
            for v in ob.data.vertices
        ]
        low, high = [Vector([fn(axis) for axis in zip(*points)]) for fn in [min, max]]
        cam.data.ortho_scale = max((high - low).x, (high - low).y / 0.75) * 1.148
        cam.location = q @ ((low + high) * 0.5) + view * 81
        cam.rotation_euler = q.to_euler()

    frame()
    return frame, aim, L


def render(name, aim, L):
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.008))
    m = bpy.data.materials.new("Ground")
    m.diffuse_color = (0.459, 0.482, 0.493, 1)
    bpy.context.object.data.materials.append(m)

    def snap(suffix):
        sc.render.filepath = str(ROOT / "Previews" / (name + "_" + suffix + ".png"))
        bpy.ops.render.render(write_still=True)

    snap("Exterior")
    sc.camera.data.type = "PERSP"
    sc.render.resolution_y = round(L * 0.625)
    if I == 2:
        aim((10.852, -23.141, 4.573), (0.186, -4.42, 2.703), 42)
        snap("Terrace")
    if I == 1:
        aim((8.581, -19.962, 3.581), (0.14, -3.84, 2.103), 43)
        sc.world.color = (0.069, 0.128, 0.292)
        bpy.data.lights["Afternoon"].energy = 0.341
        sign = bpy.data.materials[SIGN].node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"]
        sign.default_value = 2.32
        snap("Dusk")
        sign.default_value = 0.62
        sc.world.color = (0.58, 0.702, 0.902)
        bpy.data.lights["Afternoon"].energy = 4.24

    aim(
        [(-0.391, -2.79, 1.702), (-1.868, -3.657, 1.724), (-1.779, -4.725, 1.747)][I],
        [(0, 0.755, 1.303), (0.15, 0.736, 1.392), (0.45, 0.495, 1.37)][I],
        [15, 16, 17][I],
    )
    snap("Interior")
    if I == 2:
        aim((-1.804, -1.694, 1.583), (-3.806, -3.974, 1.406), 21)
        snap("Checkout")
    if I == 1:
        aim((3.181, -0.946, 1.64), (5.231, 1.119, 1.171), 19)
        snap("Ramen")


make_mesh = g.create_mesh


def triangulate_caps(name, faces):
    # Tangent generation requires tris or quads. These n-gons are convex caps.
    result = []
    for k, pts, uv in faces:
        if len(pts) <= 4:
            result.append((k, pts, uv))
        else:
            for i in range(1, len(pts) - 1):
                result.append((k, [pts[0], pts[i], pts[i + 1]], [uv[0], uv[i], uv[i + 1]]))
    return make_mesh(name, result)


g.create_mesh = triangulate_caps


def compact(doc, blob):
    # Keep tangents only on normal-mapped primitives, and remove orphaned
    # accessors from this single-buffer, unskinned export.
    prims = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    for p in prims:
        if "normalTexture" not in doc["materials"][p["material"]]:
            p["attributes"].pop("TANGENT", None)

    def remap(label, refs):
        used = sorted({item[key] for item, key in refs})
        ids = {index: i for i, index in enumerate(used)}
        for item, key in refs:
            item[key] = ids[item[key]]
        doc[label] = [doc[label][i] for i in used]

    remap(
        "accessors",
        [(p, "indices") for p in prims] + [(p["attributes"], k) for p in prims for k in p["attributes"]],
    )
    remap("bufferViews", [(a, "bufferView") for a in doc["accessors"] + doc["images"]])
    binary = bytearray()
    for v in doc["bufferViews"]:
        i = v.get("byteOffset", 0)
        v["byteOffset"] = len(binary)
        binary.extend(blob[i : i + v["byteLength"]])
        binary.extend(bytes(-len(binary) % 4))
    doc["buffers"][0]["byteLength"] = len(binary)
    return struct.pack("<I4s", len(binary), b"BIN\0") + binary


def export(name):
    # Batch architecture by finish while preserving all independently reusable fixtures.
    fixed = {}
    for ob, part in static:
        matrix = ob.matrix_world.copy()
        for k, pts, uv in part.faces:
            fixed.setdefault(k, []).append((k, [tuple(matrix @ Vector(p)) for p in pts], uv))
        bpy.data.objects.remove(ob, do_unlink=True)
    for k, faces in fixed.items():
        label = "Shell_" + material(k).name
        g.link(label, g.create_mesh(label, faces))
    path = ROOT / (name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_extras=True,
        export_attributes=False,
        export_tangents=True,
    )
    # Blender 4.3 omits constant MixRGB multipliers on export. Restore in linear space,
    # make embedded texture names unambiguous, and tag the existing ORM red channel.
    buf = path.read_bytes()
    n = struct.unpack_from("<I", buf, 12)[0]
    doc = json.loads(buf[20 : 20 + n])
    for m in doc["materials"]:
        pbr = m["pbrMetallicRoughness"]
        record = maps[m["name"]]
        if record["tint"] != "FFFFFF":
            pbr["baseColorFactor"] = g.linear(record["tint"])
        if "metallicRoughnessTexture" in pbr:
            m["occlusionTexture"] = pbr["metallicRoughnessTexture"]
        for t, f in zip(
            [pbr["baseColorTexture"], m.get("normalTexture"), pbr.get("metallicRoughnessTexture")],
            record["files"],
        ):
            image = doc["images"][doc["textures"][t["index"]]["source"]]
            image["name"] = Path(f).parent.name + "_" + Path(f).stem
    payload = compact(doc, buf[28 + n :])
    raw = json.dumps(doc, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 20 + len(payload) + len(raw), len(raw), b"JSON") + raw + payload
    )


def run(i):
    global I, W, D, entry, gap, cut, primary, accent
    I = i
    name = NAMES[i]
    W, D, entry, gap, cut = [
        (7.6, 6.6, -0.419, 1.56, 1.45),
        (11.6, 8.6, -1.94, 1.948, 0),
        (15, 11, -1.334, 2.136, 0),
    ][i]
    primary, accent = [(green, sun), (blue, aqua), (red, yellow)][i]
    g.clear()
    maps.clear()
    static.clear()
    for fn in g.modules:
        fn.cache_clear()
    g.L = 0
    g.P = Part("Root")
    g.phase = 0
    g.cat = "mixed-use"
    g.main = [brick, tile, gray][i]
    envelope()
    fitout()
    g.frame_source()
    for mat in bpy.data.materials:
        nodes = mat.node_tree.nodes
        nodes.active = next(n for n in nodes if n.type == "TEX_IMAGE")
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.shading.color_type = "TEXTURE"

    frame, aim, L = studio(name)
    if not os.getenv("PREVIEW_ONLY"):
        for image in bpy.data.images:
            if image.source == "FILE":
                image.filepath = "//" + os.path.relpath(image.filepath, ROOT)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(ROOT / (name + ".blend")), compress=True, relative_remap=False
        )
        export(name)
        (ROOT / (name + ".json")).write_text(
            json.dumps(dict(parcel_m=[W, D], materials=maps), indent=2) + "\n"
        )
    if not os.getenv("NO_RENDER"):
        render(name, aim, L)


args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["1", "2", "3"]
for arg in args:
    run(int(arg) - 1)
