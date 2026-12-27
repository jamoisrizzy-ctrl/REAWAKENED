"""Seoul exteriors • run with Blender 4.3 in background. Dimensions in metres."""

import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin
from pathlib import Path

import bpy
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from mathutils import Vector, geometry

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT.parent / "materials"
catalog = {}
for pack in ("city", "props"):
    for rec in json.loads((LIB / pack / "manifest.json").read_text())["materials"]:
        catalog[rec["slug"]] = pack, rec

# Map aliases and part colours. There are no per-building images.
gray, coal, brick, beige, white, metal, zinc, tar, tile, blue, stone, tin = range(1, 13)
(
    glass,
    reed,
    wire,
    block,
    steel,
    copper,
    enamel,
    tread,
    oak,
    door,
    kick,
    shutter,
    perf,
    fan,
    coil,
    vent,
    panel,
    tray,
    hazard,
    jade,
    felt,
    tank,
    pipe,
    foil,
    flex,
    opal,
    led,
    vinyl,
    tactile,
    mesh,
    grate,
    canvas,
) = range(13, 45)
keys = {i + 1: k for i, k in enumerate(catalog)}


def tint(mat, color):
    return mat, color


ink = tint(metal, "85868D")
smoke = tint(glass, "566577")
sea = tint(glass, "7399A9")
light = tint(glass, "94ADB1")
bronze = tint(zinc, "9A765E")
red = tint(vinyl, "C03926")
navy = tint(vinyl, "294765")
green = tint(vinyl, "167569")
gold = tint(vinyl, "FFAF31")
teal = tint(tin, "35768C")
rust = tint(tin, "9D4737")


def info(m):
    k, col = m if isinstance(m, tuple) else (m, "FFFFFF")
    slug = keys[k]
    pack, r = catalog[slug]
    paths = {**r["maps"], **r["roblox"]}
    return {
        "slug": slug,
        "tint": col,
        "repeat_m": r["studsPerTile"] * 0.28,
        "maps": {
            ch: f"../materials/{pack}/{paths[ch]}" if paths[ch] else None
            for ch in ("baseColor", "normal", "roughness", "metalness")
        },
    }


def label(m):
    r = info(m)
    return r["slug"] + ("_" + r["tint"] if r["tint"] != "FFFFFF" else "")


def linear(hexcode):
    return tuple(((int(hexcode[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)) + (1.0,)


def material(m, simple=False):
    r = info(m)
    name = label(m)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = linear(r["tint"])
    nt = mat.node_tree
    bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = mat.diffuse_color
    for i, (ch, path) in enumerate(r["maps"].items()):
        if not path:
            continue
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str((ROOT / path).resolve()), check_existing=True)
        tex.location = (-860, 260 - i * 320)
        if ch != "baseColor":
            tex.image.colorspace_settings.name = "Non-Color"
        out = tex.outputs[0]
        if ch == "normal":
            bump = nt.nodes.new("ShaderNodeNormalMap")
            bump.location = (-460, -120)
            nt.links.new(out, bump.inputs["Color"])
            out = bump.outputs[0]
        if ch == "baseColor" and r["tint"] != "FFFFFF" and not simple:
            mul = nt.nodes.new("ShaderNodeMixRGB")
            mul.location = (-460, 220)
            mul.blend_type = "MULTIPLY"
            mul.inputs[0].default_value = 1
            mul.inputs[2].default_value = mat.diffuse_color
            nt.links.new(out, mul.inputs[1])
            out = mul.outputs[0]
        nt.links.new(
            out,
            bs.inputs[
                {
                    "baseColor": "Base Color",
                    "normal": "Normal",
                    "roughness": "Roughness",
                    "metalness": "Metallic",
                }[ch]
            ],
        )
    return mat


# Each module builds in its own local frame with the street along -Y.
class Part:
    def __init__(self, name):
        self.name = name
        self.faces = []
        self.mesh = None


def place(part, x=0, y=0, z=0, a=0):
    if part.faces:
        instances.append((part, x, y, z, a))


def face(m, verts, uv=None):
    if uv is None:
        u, v = (
            (0, 1)
            if all(p[2] == verts[0][2] for p in verts)
            else (0 if abs(verts[1][0] - verts[0][0]) >= abs(verts[1][1] - verts[0][1]) else 1, 2)
        )
        uv = [(p[u], p[v]) for p in verts]
    s = info(m)["repeat_m"]
    P.faces.append((m, verts, [(u / s + phase, v / s) for u, v in uv]))


def wall(m, x, o, z, w, h, fit=False):
    # Outward-facing sheet on a solid backing.
    l, r = x - w / 2, x + w / 2
    ps = [(l, -o, z), (r, -o, z), (r, -o, z + h), (l, -o, z + h)]
    if fit:
        P.faces.append((m, ps, [(0, 0), (1, 0), (1, 1), (0, 1)]))
    else:
        face(m, ps)


def outline(w, d, c=0, x=0, y=0, arc=1):
    l, r, b, t = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    if not c:
        return [(l, b), (r, b), (r, t), (l, t)]
    curve = [
        (r - c + c * sin(i * pi / (2 * arc)), b + c - c * cos(i * pi / (2 * arc))) for i in range(arc + 1)
    ]
    return [(l, b), *curve, (r, t), (l, t)]


def edges(poly):
    for (x, y), (u, v) in zip(poly, poly[1:] + poly[:1]):
        yield (x + u) / 2, (y + v) / 2, hypot(u - x, v - y), atan2(v - y, u - x)


def prism(m, poly, z, h, top=None, skip="", offset=0):
    base = [(x, y, z) for x, y in poly]
    cap = [(x, y, z + h) for x, y in poly]
    if "b" not in skip:
        face(m, base[::-1])
    if "t" not in skip:
        face(top or m, cap)
    for i, (x, y, w, a) in enumerate(edges(poly)):
        if str(i) not in skip:
            j = (i + 1) % len(poly)
            face(
                m,
                [base[i], base[j], cap[j], cap[i]],
                [(offset, z), (offset + w, z), (offset + w, z + h), (offset, z + h)],
            )
        offset += w


def box(m, x, y, z, w, d, h, skip="", top=None):
    prism(m, outline(w, d, 0, x, y), z, h, top, skip)


def trim(m, x, o, z, w, d, h):
    box(m, x, -o + d / 2, z, w, d, h, "2")


def rod(m, x, y, z, r, h, n=8):
    prism(m, [(x + r * cos(i * 2 * pi / n), y + r * sin(i * 2 * pi / n)) for i in range(n)], z, h, skip="b")


def slope(m, x0, x1, y0, y1, z0, z1, t):
    # Folded awning, constant thickness, higher at back.
    profile = [(y0, z0), (y1, z1), (y1, z1 + t), (y0, z0 + t)]
    end = [(x1, y, z) for y, z in profile]
    start = [(x0, y, z) for y, z in profile]
    face(m, end, profile)
    face(m, start[::-1], profile[::-1])
    for i in range(4):
        j = (i + 1) % 4
        length = math.dist(profile[i], profile[j])
        face(m, [start[i], start[j], end[j], end[i]], [(x0, 0), (x0, length), (x1, length), (x1, 0)])


# Geometric shop lettering. Sample the CFF outlines sparingly at street scale.
font = TTFont(os.getenv("SEOUL_FONT", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"), fontNumber=1)
glyphs = font.getGlyphSet()


class Pen(BasePen):
    def _moveTo(self, p):
        self.rings.append([p])

    def _lineTo(self, p):
        self.rings[-1].append(p)

    def _curveToOne(self, b, c, d):
        a = self.rings[-1][-1]
        for t in (0.5, 1) if math.dist(a, d) > 85 else (1,):
            self._lineTo(
                tuple(
                    (1 - t) ** 3 * i + 3 * t * (1 - t) ** 2 * j + 3 * t * t * (1 - t) * k + t**3 * l
                    for i, j, k, l in zip(a, b, c, d)
                )
            )


@lru_cache(None)
def glyph(ch):
    pen = Pen(glyphs)
    pen.rings = []
    glyphs[font.getBestCmap()[ord(ch)]].draw(pen)
    contours = []
    for ring in pen.rings:
        pts = []
        for p in ring:
            if not pts or math.dist(pts[-1], p) > 5:
                pts.append(p)
        if math.dist(pts[0], pts[-1]) < 6:
            pts.pop()
        if len(pts) > 2:
            contours.append([Vector((x, y)) for x, y in pts])
    pts = [point for contour in contours for point in contour]
    center = [(max(q) + min(q)) / 2 for q in zip(*pts)]
    result = []
    faces = []
    start = 0
    for ring in contours:
        ccw = sum(p.cross(q) for p, q in zip(ring, ring[1:] + ring[:1])) > 0
        faces.append(list(range(start, start + len(ring)))[:: 1 if ccw else -1])
        start += len(ring)
    pts, _, tris, _, _, inside = geometry.delaunay_2d_cdt(pts, [], faces, 1, 0.01)
    for (a, b, c), ids in zip(tris, inside):
        if len(ids) % 2 == 0:
            continue
        tri = [pts[a], pts[b], pts[c]]
        area = (tri[1] - tri[0]).cross(tri[2] - tri[0])
        if abs(area) < 2:
            continue
        if area < 0:
            tri.reverse()
        result.append([((x - center[0]) * 0.001, (y - center[1]) * 0.001) for x, y in tri])
    return result


def text(m, word, x, o, z, size, pitch=1.1, vertical=False):
    for i, ch in enumerate(word):
        dist = (i - (len(word) - 1) * 0.5) * size * pitch
        for tri in glyph(ch):
            face(
                m,
                [
                    (x + u * size + (0 if vertical else dist), -o, z + v * size - (dist if vertical else 0))
                    for u, v in tri
                ],
                [(u * size, v * size) for u, v in tri],
            )


def module(fn):
    @lru_cache(None)
    def build(*args):
        global P
        last = P
        P = Part(fn.__name__)
        fn(*args)
        result = P
        P = last
        return result

    modules.append(build)
    return build


modules = []


@module
def sash(w, h, frame, glazing, n, kind):
    # The backing, glass and sash are staggered in depth. Outer jambs are
    # shared by the panes. kind 0 = alley, 1 = slider, 2 = enclosed veranda.
    wall(frame, 0, 0.029, 0, w, h)
    if L == 2:
        wall(glazing, 0, 0.047, 0.06, w - 0.12, h - 0.12)
        return
    if kind and L == 0:
        for side in (-1, 1):
            trim(frame, side * (w / 2 - 0.036), 0.084, 0.022, 0.072, 0.098, h - 0.044)
        trim(frame, 0, 0.105, -0.035, w + 0.15, 0.135, 0.085)
        trim(frame, 0, 0.092, h - 0.042, w + 0.07, 0.119, 0.078)
    for j in range(n):
        dx = (w - 0.075) / n
        x = -w / 2 + 0.0375 + dx * (j + 0.5)
        color = smoke if kind and j == n - 1 and glazing != smoke and not L else glazing
        wall(color, x, 0.047, 0.07, dx - 0.058, h - 0.14)
    if kind == 2 or (kind and not L and h > 1.75):
        wall(frame, 0, 0.066, 0.59 if kind == 2 else h - 0.46, w, 0.055)
    if kind == 2 and not L:
        for j in range(2):
            trim(frame, 0, 0.19, 0.29 + j * 0.52, w + 0.08, 0.05, 0.048)
        for j in range(1, round(w / 0.29)):
            wall(frame, -w / 2 + j * w / round(w / 0.29), 0.18, 0.29, 0.024, 0.54)
        for sign in (-1, 1):
            trim(frame, sign * (w / 2 - 0.02), 0.19, 0.19, 0.05, 0.21, 0.68)


@module
def balcony(w, finish, rail, solid):
    box(finish, 0, -0.485, 0, w, 1.03, 0.155, "2")
    if solid:
        trim(finish, 0, 1.015, 0.15, w, 0.145, 0.67)
    else:
        trim(rail, 0, 0.99, 0.25, w, 0.06, 0.05)
    if L == 2:
        return
    for sign in (-1, 1):
        box(finish, sign * (w / 2 - 0.068), -0.47, 0.15, 0.136, 0.96, 0.98, "b")
    trim(rail, 0, 0.995, 1.13, w, 0.078, 0.07)
    if L:
        return
    for j in range(1, round(w / 0.15)):
        x = w * (j / round(w / 0.15) - 0.5)
        if j % 5 == 0:
            box(rail, x, -0.954, 0.15, 0.044, 0.046, 1, "bt")
        else:
            wall(rail, x, 0.94, 0.8 if solid else 0.28, 0.025, 0.35 if solid else 0.86)


@module
def condenser():
    box(white, 0, -0.272, 0, 0.89, 0.48, 0.635)
    if L:
        return
    wall(fan, -0.115, 0.516, 0.038, 0.56, 0.56, True)
    wall(ink, 0.255, 0.516, 0.45, 0.22, 0.058)
    for sign in (-1, 1):
        box(metal, sign * 0.32, -0.245, -0.065, 0.065, 0.58, 0.07, "t")
        box(metal, sign * 0.32, -0.042, -0.275, 0.06, 0.084, 0.25, "t")
    rod(pipe, 0.424, -0.126, -0.34, 0.048, 0.42, 6)
    box(pipe, 0.426, -0.083, -0.369, 0.089, 0.23, 0.088)


@module
def riser(h, service):
    rod(pipe, 0, -0.079, 0.12, 0.067, h - 0.12, 8 if not L else 5)
    if L:
        return
    for j in range(int(h / 3) + 1):
        box(metal, 0, -0.078, 0.36 + j * (h - 0.6) / max(1, int(h / 3)), 0.16, 0.172, 0.067, "2")
    if service:
        box(zinc, 0.385, -0.09, 0.72, 0.51, 0.2, 0.68, "2")
        wall(panel, 0.385, 0.195, 0.76, 0.45, 0.56, True)
        for k in range(2):
            rod(metal, 0.33 + k * 0.139, -0.067, 0.115, 0.025, 0.615, 6)
            rod(metal, 0.33 + k * 0.139, -0.067, 1.39, 0.025, h - 1.44, 6)


@module
def entry(w, style):
    trim(metal, 0, 0.13, 0, w, 0.14, 2.42)
    wall(oak if style == 1 else door if style == 2 else smoke, 0, 0.142, 0.055, w - 0.16, 2.26, style == 2)
    if L == 2:
        return
    if style == 0:
        wall(zinc, 0, 0.16, 0, 0.055, 2.38)
        wall(zinc, 0, 0.16, 0.2, w, 0.08)
    if not L:
        for s in [1, -1] if not style else [1]:
            box(zinc, s * (0.119 if not style else w * 0.33), -0.19, 0.81, 0.04, 0.103, 0.57)
        box(metal, 0, -0.33, 2.49, w + 0.44, 0.76, 0.095)
        wall(panel, -w / 2 - 0.17, 0.026, 1.14, 0.19, 0.26, True)


def roof(x, y, w, d, z, c=0, arc=1):
    poly = outline(w, d, c, x, y, arc)
    # Cap flashing, open parapet and waterproof deck
    for i, (ex, ey, width, a) in enumerate(edges(poly)):
        place(parapet(round(width, 4)), ex, ey, z, a)
    cw = min(w * 0.39, 4.4)
    cd = min(d * 0.45, 4.1)
    px, py = x - w * (0.262 if idx % 2 == 0 else 0.18), y + d * (0.223 if idx % 2 == 0 else 0.14)
    if idx % 4 == 3 and cat != "office":
        cw *= 1.18
        cd *= 0.73
    core = white if main != white else gray
    box(core, px, py, z, cw, cd, 2.57, "b")
    box(metal, px, py, z + 2.56, cw + 0.26, cd + 0.26, 0.159)
    if L == 2:
        return
    if L == 0 and idx % 2 == 0:
        place(solar(), x + w * 0.024, y - d * 0.305, z)
    place(entry(1.0, 2), px, py - cd / 2, z)
    if not L:
        for j in range(6):
            box(metal, px + cw / 2 + 0.015, py, z + 1.42 + 0.105 * j, 0.065, 1.3, 0.056, "3")
        rod(metal, px - 0.45, py + 0.72, z + 2.71, 0.046, 2.07)
        rod(zinc, px - 0.45, py + 0.72, z + 4.77, 0.024, 0.63, 6)
        for i in range(2):
            box(zinc, px - 0.45, py + 0.72, z + 4.28 + 0.27 * i, 1.17, 0.04, 0.035)
    if idx % 3 == 0 or cat == "office":
        box(metal, px, py, z + 2.71, cw * 0.75, cd * 0.71, 0.26, "b")
        box(tank, px, py, z + 2.96, cw * 0.71, cd * 0.68, 1.43, "b")
        box(zinc, px, py, z + 4.38, cw * 0.73, cd * 0.7, 0.123)
    if cat == "office" or idx % 3 == 1:
        for j in range(2 if w > 9 else 1):
            u, v = x + w * 0.239, y + d * 0.22 - j * 1.63
            box(metal, u, v, z, 2.09, 1.4, 0.19, "b")
            box(vent, u, v, z + 0.189, 1.99, 1.3, 1.04, "b", white)
            if L == 0:
                for shift in (-0.44, 0.44):
                    rod(metal, u + shift, v, z + 1.228, 0.395, 0.082, 12)
                    face_guard(u + shift, v, z + 1.312, 0.765)
    else:
        for i in range(2):
            rod(zinc, x + w * 0.253, y + d * 0.18 - i * 0.72, z, 0.123, 0.86, 8)
            rod(metal, x + w * 0.253, y + d * 0.18 - i * 0.72, z + 0.86, 0.196, 0.105, 8)


def face_guard(x, y, z, w):
    P.faces.append((fan, [(a, b, z) for a, b in outline(w, w, 0, x, y)], [(0, 0), (1, 0), (1, 1), (0, 1)]))


@module
def parapet(w):
    box(main, 0, 0.079, 0, w + 0.033, 0.177, 0.434, "b")
    if L < 2:
        box(metal, 0, 0.079, 0.43, w + 0.058, 0.233, 0.067, "b")


# Ground floor kit. Signs, recessed sliding doors, shutters and canvas hoods.
shops = [
    ("한빛약국", green),
    ("서울세탁", navy),
    ("골목식당", red),
    ("우리마트", green),
    ("달빛커피", ink),
    ("만두집", red),
    ("동네서점", navy),
    ("봄꽃", gold),
    ("시장분식", red),
    ("한강부동산", gold),
    ("안경", navy),
    ("동백빵집", ink),
    ("소리음악", green),
    ("가람치과", navy),
    ("나무공방", ink),
    ("김밥", red),
    ("우편문구", gold),
]


@module
def shop(w, num, hood, closed):
    word, color = shops[num]
    h = 2.87
    trim(metal, 0, 0.07, 0, w, 0.089, h)
    if closed:
        wall(shutter, 0, 0.082, 0.05, w - 0.24, h - 0.22)
        trim(metal, 0, 0.28, h - 0.27, w, 0.29, 0.28)
        if not L:
            trim(ink, 0, 0.15, 0.07, w, 0.1, 0.083)
            wall(red, 0, 0.1, 1.21, 0.38, 0.16)
    else:
        wall(smoke, 0, 0.08, 0.14, w - 0.2, h - 0.23)
        if L < 2:
            doorx = w * 0.5 - 1.33
            for u in (doorx, doorx + 0.565, -0.64):
                trim(zinc, u, 0.136, 0.067, 0.049, 0.081, h - 0.13)
            trim(zinc, 0, 0.129, 2.21, w, 0.072, 0.065)
            trim(metal, -0.633, 0.166, 0, w - 1.26, 0.165, 0.31)
            if not L:
                for u in (doorx + 0.49, doorx + 0.64):
                    box(zinc, u, -0.189, 0.819, 0.034, 0.11, 0.56)
                wall(color, -0.635, 0.085, 1.01, w - 1.43, 0.093)
                wall(opal, -0.635, 0.086, 1.115, w - 1.43, 0.026)
                box(opal, doorx + 0.793, -0.098, 1.56, 0.26, 0.052, 0.34)
    trim(color, 0, 0.318, 2.913, w + 0.04, 0.365, 0.876)
    if L == 2:
        return
    trim(metal, 0, 0.343, 3.792, w + 0.091, 0.373, 0.056)
    if L == 0:
        text(ink if color == gold else opal, word, 0, 0.329, 3.356, min(0.57, w / (len(word) * 1.43)), 1.24)
    if hood:
        hoodmat = canvas if hood == 1 else color
        slope(hoodmat, -w / 2, w / 2, -1.08, -0.073, 2.514, 2.902, 0.055)
        trim(hoodmat, 0, 1.08, 2.36, w, 0.052, 0.165)
        if L == 0:
            for s in (-1, 1):
                box(metal, s * (w / 2 - 0.076), -0.516, 2.468, 0.042, 1.015, 0.042)


@module
def blade(word, col):
    # Mounted perpendicularly to the facade, with two readable faces.
    box(col, 0, -0.692, 0, 0.204, 1.019, 3.064)
    for k in (0.23, 2.73):
        box(metal, 0, -0.13, k, 0.125, 0.31, 0.103)
    if not L:
        for sign in (-1, 1):
            for m, ps, uv in letterstrip(word, ink if col == gold else opal).faces:
                P.faces.append((m, [(sign * 0.11, -0.692 + sign * x, z) for x, y, z in ps], uv))


@module
def letterstrip(word, col):
    text(col, word, 0, 0, 1.53, min(0.711, 2.61 / len(word)), 1.04, True)


# Street blocks and multi-family villas. The setback list specifies the
# level, left, right and front offsets. Coordinates stay on the parcel grid.
# ID, district, width, depth, floors, finish, trim, bays, cut, style, steps
streets = [
    ("MX01", "Mangwon", 12, 10, 4, brick, white, 3, 0, "veranda", [(3, 0, 2, 1.45)]),
    ("MX02", "Euljiro", 9.2, 13, 5, tile, blue, 3, 2.1, "ribbon", []),
    ("MX03", "Seongsu", 15, 11, 4, gray, metal, 4, 0, "loft", [(2, 3.1, 0, 1.9)]),
    ("MX04", "Yeonnam", 8.2, 9.6, 3, beige, brick, 2, 0, "terrace", [(2, 1.7, 0, 1.28)]),
    ("MX05", "Jongno", 16, 12, 6, stone, coal, 4, 3.2, "corner", [(5, 0, 2.8, 2)]),
    ("MX06", "Sindang", 10.4, 14, 4, blue, white, 3, 0, "shops", []),
    ("MX07", "Hapjeong", 13, 10.5, 5, white, metal, 3, 0, "terrace", [(3, 0, 0, 1.75), (4, 2.9, 0, 1.48)]),
    ("MX08", "Mullae", 17, 9.5, 3, brick, gray, 4, 1.65, "shops", []),
    ("MX09", "Sangsu", 7.8, 12, 6, metal, brick, 2, 0, "loft", [(4, 0, 0, 2.23)]),
    ("MX10", "Guro", 14, 15, 5, beige, white, 4, 2.52, "veranda", []),
    ("RS01", "Bongcheon", 12.4, 11, 4, brick, stone, 3, 0, "villa", [(3, 0, 2.8, 1)]),
    ("RS02", "Sillim", 9, 13, 5, tile, coal, 3, 0, "piloti", [(4, 0, 0, 1.95)]),
    ("RS03", "Nowon", 21, 10, 8, white, blue, 5, 0, "apart", []),
    ("RS04", "Ihwa", 10, 8.3, 3, beige, brick, 3, 0, "gable", []),
    ("RS05", "Seogyo", 14, 12, 5, gray, white, 4, 2.25, "piloti", [(3, 2.6, 0, 0), (4, 2.2, 0, 2.25)]),
    ("RS06", "Hwayang", 16, 9, 4, brick, beige, 4, 0, "gable", [(3, 3.4, 0, 0)]),
    ("RS07", "Dunchon", 15, 13, 9, white, stone, 4, 0, "apart", [(7, 2.85, 0, 0)]),
    ("RS08", "Huam", 11.8, 11, 4, white, metal, 3, 0, "villa", [(2, 0, 0, 2.15), (3, 2.7, 0, 1.65)]),
]


def retail(w, d, c):
    span = w - c
    n = max(1, int((span - 1.63) / 3.53))
    width = (span - 1.86) / n
    for j in range(n):
        u = -w / 2 + 1.68 + width * (j + 0.5)
        place(
            shop(
                width - 0.177,
                (idx * 2 + j - 2) % len(shops),
                (idx + j) % 3 if j or idx % 2 else 0,
                idx in (6, 8) and j == 0,
            ),
            u,
            -d / 2,
        )
        box(accent, u + width / 2 - 0.015, -d / 2 - 0.077, 0, 0.157, 0.211, 3.94, "2")
    place(entry(1.27, 0), -w / 2 + 0.84, -d / 2)
    if idx in (2, 5, 6, 8, 9):
        board = min(span - 1.16, 7.42)
        shopname, col = {
            2: ("을지로치과", navy),
            5: ("종로내과", green),
            6: ("신당노래방", red),
            8: ("문래철물", gold),
            9: ("상수공방", ink),
        }[idx]
        x = -w / 2 + 0.499 + board / 2
        sign_depth = 0.438 if idx == 9 else 0.228
        trim(col, x, d / 2 + sign_depth, 6.727 if idx in (6, 8) else 7.034, board, sign_depth + 0.032, 0.732)
        if not L:
            text(
                ink if col == gold else opal,
                shopname,
                x,
                d / 2 + sign_depth + 0.012,
                7.096 if idx in (6, 8) else 7.403,
                0.489,
                1.32,
            )
        if idx in (2, 5, 8) and L < 2:
            place(blade(shopname, col), -w / 2 + 0.267, -d / 2, 7.81 if idx != 8 else 6.69)
    if L < 2:
        word, col = shops[(idx * 2 - 2) % len(shops)]
        place(blade(word, col), w / 2 - c - 0.31, -d / 2, 4.17)
    if c:
        h = c * 2**0.5
        place(shop(h - 0.29, (idx + 6) % len(shops), 0, False), w / 2 - c / 2, -d / 2 + c / 2, 0, pi / 4)
    for j in range(2):
        place(
            sash((d - c) * 0.31, 2.46, metal, smoke, 3, 1),
            w / 2,
            -d / 2 + c + (d - c) * (0.217 + j * 0.344),
            0.33,
            pi / 2,
        )
    place(entry(1.1, 2), w / 2, d / 2 - 1.43, 0, pi / 2)


def piloti(w, d, h, c):
    box(gray, 0, 0, 0, w, d, 0.074)
    box(coal, -w * 0.28, 0.69, 0.074, w * 0.359, d - 0.92, h - 0.074, "bt")
    place(entry(1.74, 0), -w * 0.28, 1.15 - d / 2, 0.074)
    box(gray, 0, d * 0.415, 0.074, w * 0.998, d * 0.165, h - 0.074, "bt")
    for u in (-w / 2 + 0.319, 0.26, w / 2 - 0.319):
        for v in (-d / 2 + 0.419, d * 0.18):
            if c and u > 1 and v < 0:
                v += c
            box(accent, u, v, 0.074, 0.49, 0.52, h - 0.074, "bt")
            if L == 0:
                box(hazard, u, v, 0.54, 0.504, 0.531, 0.473, "bt")
    if not L:
        for i in range(int((0.54 * w) / 2.4) + 1):
            box(white, -w * 0.08 + i * 2.4, -0.19, 0.073, 0.083, d * 0.72, 0.009, "b")


def street(s):
    _, _, W, D, floors, _, _, bays, c, style, steps = s
    mix = cat == "mixed-use"
    ap = style == "apart"
    openbase = style in ("piloti", "villa")
    ground = 4.02 if mix else 2.85 if openbase else 3.13
    fh = 3.35 if style in ("corner", "loft", "ribbon") else 2.96
    x = y = z = 0
    w, d = W, D
    heights = [ground] + [fh] * (floors - 1)
    starts = {level: (l, r, f) for level, l, r, f in steps}
    for k, h in enumerate(heights):
        if k in starts:
            l, r, f = starts[k]
            if f:
                for q in range(2):
                    box(metal, x - c / 2, y - d / 2 + 0.089, z + 0.39 + 0.64 * q, w - c, 0.061, 0.064)
                for q in range(1 + math.ceil(w / 1.4)):
                    box(
                        metal,
                        x - w / 2 + 0.047 + (w - c - 0.094) * q / math.ceil(w / 1.4),
                        y - d / 2 + 0.089,
                        z,
                        0.052,
                        0.052,
                        1.04,
                    )
            for dist, side in [(l, -1), (r, 1)]:
                if dist:
                    cut = c if side > 0 else 0
                    box(main, x + side * (w / 2 - 0.115), y + cut / 2, z, 0.23, d - cut, 0.96, "b")
                    if cut:
                        place(
                            parapet(round(cut * 2**0.5, 4)),
                            x + w / 2 - cut / 2,
                            y - d / 2 + cut / 2,
                            z,
                            pi / 4,
                        )
            x += (l - r) / 2
            y += f / 2
            w -= l + r
            d -= f
            c = max(0, c - r - f)
        poly = outline(w, d, c, x, y)
        if k == 0 and openbase:
            piloti(w, d, h, c)
            z += h
            continue
        body = coal if k == 0 and mix else accent if k == 0 else main
        if style == "terrace" and k == floors - 1:
            body = accent
        exposed = k + 1 in starts or k == floors - 1
        prism(
            body,
            poly,
            z,
            h,
            jade if exposed else body,
            ("" if k == 0 or (openbase and k == 1) else "b") + ("" if exposed else "t"),
        )
        if k == 0 and mix:
            retail(w, d, c)
        if (
            k == 0
            or style in ("corner", "veranda", "shops", "terrace", "ribbon", "loft")
            or openbase
            and k == 1
        ):
            e = 0.122 if k == 0 or style == "terrace" else 0.059
            prism(accent, outline(w + 2 * e, d + 2 * e, c + e * 0.58 if c else 0, x, y), z + h - 0.202, 0.195)
        if k == 0 and mix:
            z += h
            continue
        for side, (ex, ey, length, a) in enumerate(edges(poly)):
            front = side == 0
            angle = c and side == 1
            flank = side in (len(poly) - 1, len(poly) - 3)
            right = side == len(poly) - 3
            if angle:
                n = 1
            elif front:
                n = max(2, round(bays * length / (W - s[8])))
            elif flank:
                n = 1 if ap else max(2, int(length / 3.73))
            else:
                n = max(2, int(length / 3.9))
            margin = 0.41 if front or angle else 0.86
            step = (length - margin * 2) / n
            for j in range(n):
                along = step * (j + 0.5 - n * 0.5)
                u, v = ex + along * cos(a), ey + along * sin(a)
                if not k and not mix and not flank and not front and not angle and not L:
                    place(security(round(step * 0.45 + 0.16, 4)), u, v, 0.91, a)
                if not k and front and j == 0:
                    place(entry(1.52, 1 if style == "gable" else 0), u, v, z, a)
                    continue
                if flank and ap:
                    if k == floors - 2 and L < 2:
                        place(number(str(100 + idx)), ex, ey, z, a)
                    if k == 1 or k == floors - 1:
                        place(band(length, accent), ex, ey, z, a)
                    continue
                if flank and j == 0 and right and not mix and n > 2:
                    continue
                if style == "gable" and not k and j == 0 and flank and not L:
                    place(security(round(step * 0.45 + 0.16, 4)), u, v, 0.91, a)
                large = front or angle
                enclosed = front and (
                    ap or (style == "veranda" and j != 0) or (style == "villa" and j == n - 1)
                )
                porch = (
                    front
                    and k
                    and (
                        (style == "villa" and j == 0)
                        or (style == "terrace" and k not in starts)
                        or (style == "piloti" and j == k % n)
                        or (style == "gable" and j == 1)
                    )
                )
                ribbon = large and style in ("loft", "ribbon", "corner", "shops")
                wide = round(step * (0.953 if ribbon or enclosed else 0.716 if large else 0.45), 4)
                wh = 2.28 if enclosed or porch else 2.21 if ribbon else 1.48 if large else 1.26
                base = 0.264 if enclosed or porch else 0.69 if ribbon else 0.925
                frame = white if style in ("apart", "villa", "shops", "veranda", "ribbon") else metal
                gl = (
                    (sea, smoke, light, sea)[(j + k * 3 + side + idx) % 4]
                    if large
                    else smoke
                    if k % 3
                    else sea
                )
                depth = 0.53 if enclosed else 0.32 if (front and style == "loft" and j == 0) else 0
                if depth:
                    box(
                        accent if ap and j == 0 else main,
                        u,
                        v - depth * 0.5 + 0.012,
                        z,
                        step - 0.051,
                        depth + 0.024,
                        h - 0.007,
                    )
                    v -= depth
                place(
                    sash(
                        wide,
                        wh,
                        frame,
                        gl,
                        4 if enclosed else 3 if ribbon else 2,
                        2 if enclosed and not ap else 1 if large else 0,
                    ),
                    u,
                    v,
                    z + base,
                    a,
                )
                if porch:
                    place(balcony(step - 0.083, accent, metal, style == "villa"), u, v, z + 0.052)
                if right and mix and idx in (2, 5, 6, 9) and j == 0 and k == 1 and L < 2:
                    tenant = shops[(idx + 6) % len(shops)] if c else shops[(idx * 2 - 2) % len(shops)]
                    place(blade(*tenant), u, v, z + 0.127, a)
                if L == 0 and right and j == n - 1 and k % 2 == 1:
                    place(condenser(), u, v, z + 0.25, a)
                if front and style in ("loft", "corner", "shops") and L < 2:
                    box(accent, u - step * 0.5, v - 0.095, z, 0.123, 0.248, h, "bt")
                if (
                    front
                    and not porch
                    and not enclosed
                    and not ribbon
                    and k % 3 == 1
                    and j == n - 1
                    and L < 2
                ):
                    place(condenser(), u, v, z + 0.24)
        z += h
    if style == "gable":
        # Partial attic with a flat service deck behind the ridge.
        gable(x, y - d * 0.229, w + 0.29, d * 0.56, z, 1.79, metal, main)
        box(main, x - w * 0.141, y + d * 0.287, z, 2.74, 2.65, 2.68, "b")
        box(metal, x - w * 0.141, y + d * 0.287, z + 2.68, 3.01, 2.94, 0.15)
        rod(zinc, x + w * 0.24, y + d * 0.27, z, 0.19, 1.35)
        rod(metal, x + w * 0.24, y + d * 0.27, z + 1.35, 0.259, 0.126)
        if L < 2:
            place(entry(0.94, 2), x - w * 0.141, y + d * 0.287 + 1.325, z, pi)
            for side in (-1, 1):
                px = x + side * (w / 2 + 0.1)
                box(zinc, px, y - d * 0.229, z - 0.083, 0.154, d * 0.56 + 0.35, 0.161)
                rod(pipe, px, y - 0.38 * d, 0.098, 0.058, z - 0.15)
    else:
        roof(x, y, w, d, z, c)
    if L < 2:
        for side in (-1, 1):
            height = z
            for k, l, r, f in steps:
                if l if side < 0 else r:
                    height = sum(heights[:k])
                    break
            place(
                riser(height, side > 0),
                W / 2 * side,
                D / 2 - (1.97 if ap else 0.96 if side < 0 else 0.76),
                0,
                side * pi / 2,
            )
        place(riser(z, False), x - w * 0.36, y + d / 2, 0, pi)
    if ap:
        # Colour-blocked stair ends and apartment marker, plus a covered entrance.
        for side in (-1, 1):
            column_h = sum(heights[: steps[0][0]]) if steps and side < 0 else z
            box(accent, side * (W / 2 + 0.047), D * 0.24, 0, 0.147, 1.14, column_h - 0.015)
        gx = -W / 2 + 0.41 + (W - 0.82) / bays / 2
        box(accent, gx, -D / 2 - 0.743, 2.67, 3.35, 1.62, 0.31)
        for side in (-1, 1):
            box(accent, gx + side * 1.48, -D / 2 - 1.32, 0, 0.29, 0.37, 2.67, "bt")
        # projecting lift lobby and vertically glazed escape stair
        box(accent, -W * 0.15, D / 2 + 0.628, 0, 3.4, 1.32, z + 1.38)
        for k in range(floors):
            place(sash(1.44, 2.24, metal, sea, 2, 0), -W * 0.15, D / 2 + 1.288, k * fh + 0.47, pi)


@module
def number(word):
    text(metal, word, 0, 0.044, 1.32, 1.97, 0.68)


@module
def band(w, m):
    wall(m, 0, 0.022, 0.02, w, 0.72)


def gable(x, y, w, d, z, rise, sheet, end):
    # Triangular end walls and sheet roof folded over ridge.
    for s in (-1, 1):
        a = x + s * (w / 2 - 0.125)
        front, back = y - d / 2, y + d / 2
        edge = x + s * w / 2
        face(
            end,
            [(x, front, z), (a, front, z), (x, front, z + rise)][::s],
            [(x, z), (a, z), (x, z + rise)][::s],
        )
        face(
            end,
            [(x, back, z), (a, back, z), (x, back, z + rise)][::-s],
            [(x, z), (a, z), (x, z + rise)][::-s],
        )
        folded(sheet, x, edge, front - 0.175, back + 0.175, z + rise, z - 0.041, 0.136)
    if not L:
        for i in range(4):
            trim(metal, x, d / 2 - y + 0.084, z + 0.21 + i * 0.125, w * 0.19, 0.12, 0.066)


def folded(m, x0, x1, y0, y1, h0, h1, t):
    if x1 < x0:
        x0, x1, h0, h1 = x1, x0, h1, h0
    front = [(x0, y0, h0), (x1, y0, h1), (x1, y0, h1 + t), (x0, y0, h0 + t)]
    back = [(x, y1, z) for x, y, z in front]
    face(m, front)
    face(m, back[::-1])
    for i in range(4):
        j = (i + 1) % 4
        w = math.dist(front[i], front[j])
        face(m, [front[i], back[i], back[j], front[j]], [(0, y0), (0, y1), (w, y1), (w, y0)])


@module
def solar():
    for i in (-1, 0, 1):
        x = i * 1.065
        slope(metal, x - 0.53, x + 0.53, -0.67, 0.67, 0.122, 0.81, 0.068)
        slope(smoke, x - 0.488, x + 0.488, -0.637, 0.633, 0.21, 0.862, 0.016)
        for side in (-1, 1):
            box(zinc, x + side * 0.376, 0.55, 0, 0.057, 0.064, 0.773, "bt")
            box(metal, x + side * 0.376, -0.569, 0, 0.064, 0.062, 0.203, "bt")


@module
def security(w):
    for h in (0, 1.33):
        trim(metal, 0, 0.179, h, w, 0.20, 0.039)
    for j in range(10):
        wall(metal, (j / 9 - 0.5) * w, 0.155, 0.033, 0.027, 1.311)


# Office envelopes. Setbacks are per tier; curved corners use chord segments.
offices = [
    ("OF01", "Yeouido", 22, 17, 11, metal, zinc, 6.8, 7, "한강타워", [(0, 0, 0, 0)]),
    ("OF02", "Teheran", 16, 19, 13, stone, metal, 0, 1, "미래센터", [(0, 0, 0, 0), (3, 0, 2.45, 2.7)]),
    ("OF03", "Seocho", 18, 13, 7, beige, bronze, 2.75, 1, "정우빌딩", [(0, 0, 0, 0)]),
    (
        "OF04",
        "Gasan",
        28,
        16,
        8,
        white,
        metal,
        0,
        1,
        "가산테크",
        [(0, 0, 0, 0), (4, 6, 0, 1.9), (6, 6, 5.8, 3.9)],
    ),
    ("OF05", "Jamsil", 20, 20, 15, coal, bronze, 5.2, 2, "새빛금융", [(0, 0, 0, 0), (11, 1.55, 1.55, 1.55)]),
    (
        "OF06",
        "Seongsu",
        14,
        15.6,
        6,
        gray,
        ink,
        0,
        1,
        "소담건축",
        [(0, 0, 0, 0), (2, 2, 0, 0), (4, 0, 1.5, 1.32)],
    ),
]


@module
def curtain(length, height, count, floor, visible):
    frame = accent
    gap = length / count
    if not L:
        for j in range(1, count):
            x = (j - count * 0.5) * gap
            if idx == 3 or idx == 2 and j % 3 == 0 or idx == 6 and j % 2 == 0:
                trim(main, x, 0.386, 0, 0.394, 0.416, height)
            elif idx == 5 or idx == 6 and visible:
                trim(frame, x, 0.349, 0, 0.108, 0.41, height)
            else:
                trim(frame, x, 0.107, 0, 0.079, 0.135, height)
    elif L == 1:
        for j in range(1, count):
            x = (j - count * 0.5) * gap
            thick = idx in (2, 3, 5, 6) and j % 2 == 0
            if thick:
                trim(main if idx != 5 else frame, x, 0.321, 0, 0.19, 0.353, height)
            else:
                wall(frame, x, 0.098, 0, 0.082, height)
    if L == 2:
        return
    for i in range(floor):
        z = i * 3.72
        if idx in (1, 4, 6):
            wall(frame, 0, 0.052, z + 1.08, length, 0.07)
        if L:
            continue
        for j in range(count):
            x = (j + 0.5 - count * 0.5) * gap
            val = (i * 29 + j * 17 + idx * 3) % 13
            if val in (1, 5, 6, 11) and length > 1.9:
                wall(light if val == 1 else sea if idx == 5 else smoke, x, 0.025, z + 0.52, gap - 0.08, 2.41)
            if visible and val == 0 and idx != 3:
                # Top-hung vent light tilted outward.
                a = x - gap * 0.415
                b = x + gap * 0.415
                face(
                    smoke,
                    [
                        (a, -0.294, z + 1.06),
                        (b, -0.294, z + 1.06),
                        (b, -0.07, z + 1.95),
                        (a, -0.07, z + 1.95),
                    ],
                )
                trim(frame, x, 0.31, z + 1.03, gap * 0.874, 0.26, 0.07)
    if idx == 6 and visible and not L:
        for i in range(floor):
            for j in range(3):
                trim(accent, 0, 0.638, i * 3.72 + 2.51 + j * 0.185, length, 0.535, 0.062)


@module
def entrance(name, w):
    trim(metal, 0, 0.239, 0, w, 0.265, 3.78)
    if L == 2:
        wall(sea, 0, 0.27, 0.14, w - 0.33, 2.71)
        return
    for s in (-1, 1):
        place_local = entry(1.83, 0)
        for m, ps, uv in place_local.faces:
            P.faces.append((m, [(x + s * 0.931, y - 0.24, z) for x, y, z in ps], uv))
        box(main, s * (w / 2 - 0.23), -0.535, 0, 0.453, 1.12, 4.78, "bt")
    box(accent, 0, -1.23, 3.64, w + 0.82, 2.52, 0.269)
    trim(metal, 0, 0.307, 2.572, w - 0.944, 0.115, 1.033)
    if not L:
        text(opal, name, 0, 0.323, 3.062, 0.615, 1.23)
        for j in range(6):
            box(zinc, (j - 2.5) * 0.82, -1.25, 3.56, 0.091, 2.311, 0.114)
        for sign in (-1, 1):
            rod(zinc, sign * (w * 0.5 + 0.37), -1.65, 0, 0.118, 0.77)
            rod(ink, sign * (w * 0.5 + 0.37), -1.65, 0.58, 0.123, 0.073)


def office(s):
    _, _, W, D, n, _, _, cut, arc, title, tiers = s
    H = 4.79
    pitch = 3.72
    total = H + (n - 1) * pitch
    poly = outline(W, D, cut, 0, 0, arc)
    prism(smoke, poly, 0, H)
    entrance_x = -cut * 0.5
    place(entrance(title, 5.75), entrance_x, -D / 2)
    for side, (ex, ey, length, a) in enumerate(edges(poly)):
        count = max(1, round(length / 2.6))
        step = length / count
        for j in range(count):
            offset = (j + 0.5 - count * 0.5) * step
            if not side and abs(offset) < 3:
                continue
            if L < 2:
                place(
                    pier(0.254 if idx != 3 else 0.633, H, main),
                    ex + offset * cos(a),
                    ey + offset * sin(a),
                    0,
                    a,
                )
        if side == len(poly) - 2:
            place(entry(1.14, 2), ex, ey, 0, a)
    for level, (start, l, r, f) in enumerate(tiers):
        last = level == len(tiers) - 1
        end = n if last else tiers[level + 1][0]
        base = max(start, 1)
        floors = end - base
        z = H + (base - 1) * pitch
        x, y = (l - r) * 0.5, f * 0.5
        w, d = W - l - r, D - f
        poly = outline(w, d, cut, x, y, arc)
        glazing = {1: sea, 2: smoke, 3: smoke, 4: sea, 5: tint(glass, "648389"), 6: sea}[idx]
        prism(glazing, poly, z, floors * pitch, jade, skip="bt" if idx != 6 else "t")
        for i in range(floors + 1):
            h = z + pitch * i
            belt = (0.91, 1.11, 1.29, 1.04, 0.85, 1.06)[idx - 1]
            e = (0.087, 0.17, 0.244, 0.354, 0.079, 0.29)[idx - 1]
            if i == 0:
                e += 0.07
            rim = outline(w + 2 * e, d + 2 * e, cut + e if cut else 0, x, y, arc)
            mat = main if idx != 5 else metal
            prism(
                mat,
                rim,
                h - belt * 0.62,
                belt if i < floors else belt * 0.62 + 0.018,
                jade if i == floors else None,
                "b" if L == 2 else "",
            )
            if L == 0 and idx in (1, 2, 4, 5):
                lip = outline(w + 2 * e + 0.078, d + 2 * e + 0.078, cut + e if cut else 0, x, y, arc)
                prism(accent, lip, h - belt * 0.635, 0.102)
        for side, (ex, ey, length, a) in enumerate(edges(poly)):
            count = max(1, round(length / (2.48 if idx == 3 else 1.61)))
            height = floors * pitch
            place(curtain(round(length, 4), height, count, floors, side <= arc + 1), ex, ey, z, a)
            if L < 2:
                cx, cy = poly[side]
                wd = 0.432 if idx == 3 else 0.198
                box(main if idx in (2, 3, 6) else accent, cx, cy, z, wd, wd, height)
        if not last and L < 2:
            for ex, ey, length, a in edges(poly):
                place(parapet(round(length, 4)), ex, ey, z + floors * pitch + 0.018, a)
    roof(x, y, w, d, total + 0.018, cut, arc)
    # Full-height fire stair with a narrow strip of landing windows.
    if idx in (2, 4, 6):
        side = 1 if idx == 2 else -1
        u = side * (W / 2 - 0.37)
        v = D * 0.242
        cw = 7.02 if idx == 4 else 3.3
        if idx == 4:
            u += 1.64
        if idx == 6:
            u -= 0.151
        box(main, u, v, 0, cw, 4.86, total + 1.63, top=jade)
        box(accent, u, v, total + 1.618, cw + 0.21, 5.07, 0.244)
        for j in range(n):
            place(
                sash(1.04, 2.13, accent, smoke, 1, 0), u + side * cw / 2, v, 0.94 + j * pitch, side * pi / 2
            )
        if idx == 2:
            box(stone, W / 2 - 1.67, D * 0.262, 0.01, 3.18, 3.37, total + 0.26)
    if idx == 5:
        # Double-height crown fins flush with the stepped top.
        for j in range(7):
            box(
                accent,
                x - w / 2 + 0.25 + j * (w - cut - 0.5) / 6,
                y - d / 2 - 0.162,
                total - 7.44,
                0.202,
                0.377,
                9.12,
            )
        box(accent, x - cut / 2, y - d / 2 - 0.1, total + 1.5, w - cut, 0.46, 0.23)
    if idx == 1:
        # Horizontal fins at the curved corner across the executive level
        for i, (ex, ey, length, a) in enumerate(edges(poly)):
            if 0 < i <= arc and not L:
                place(eyebrow(round(length, 4)), ex, ey, total - 3.34, a)
    if L < 2:
        place(riser(total, True), x + w * 0.36, D / 2, 0, pi)
        for i in range(3):
            place(condenser(), x - w * 0.25 + i * 1.08, D / 2, 0.52, pi)
        if idx in (1, 3, 5):
            place(plant_screen(round(w * 0.55, 4)), x, y + d * 0.401, total + 0.019, pi)


@module
def pier(w, h, m):
    box(m, 0, -0.092, 0, w, 0.316, h, "bt")


@module
def plant_screen(w):
    for i in (-1, 0, 1):
        box(zinc, i * (w / 2 - 0.1), 0, 0, 0.133, 0.15, 1.93, "b")
    if not L:
        for j in range(9):
            trim(metal, 0, 0.215, 0.276 + j * 0.192, w, 0.19, 0.117)
    else:
        wall(metal, 0, 0.16, 0.25, w, 1.67)


@module
def eyebrow(w):
    for j in range(3):
        trim(zinc, 0, 0.489, 0.205 * j, w + 0.109, 0.511, 0.091)


# Manufacturing halls. Width includes attached gatehouses and dispatch wings.
# A floor count here refers to the tallest occupied wing.
factories = [
    ("IN01", "Mullae", 19, 18, 1, brick, teal, "saw", 0, 6.2, 3, "문래정밀"),
    ("IN02", "Guro", 27, 21, 2, tin, blue, "twin", 6.3, 7.4, 2, "서울물류"),
    ("IN03", "Seongsu", 16, 23, 2, brick, metal, "monitor", 4.7, 6.1, 1, "동진인쇄"),
    ("IN04", "Doksan", 22, 14, 3, gray, teal, "works", 0, 10.7, 3, "대성공업"),
    ("IN05", "Garak", 25, 17, 1, teal, white, "cold", 0, 6.65, 4, "가락냉장"),
    ("IN06", "Changsin", 13, 16, 2, beige, rust, "shed", 4.2, 5.4, 1, "한솔봉제"),
]


@module
def freight(w, h, canopy):
    trim(metal, 0, 0.152, 0.01, w, 0.177, h)
    wall(perf if idx % 2 else shutter, 0, 0.168, 0.064, w - 0.27, h - 0.164)
    if canopy:
        slope(accent, -w / 2 - 0.23, w / 2 + 0.23, -1.28, -0.09, h + 0.223, h + 0.391, 0.124)
        trim(metal, 0, 1.31, h + 0.167, w + 0.527, 0.13, 0.175)
    if L == 2:
        return
    trim(zinc, 0, 0.322, h - 0.11, w + 0.097, 0.37, 0.293)
    trim(ink, 0, 0.248, 0.045, w - 0.1, 0.11, 0.101)
    for sign in (-1, 1):
        x = sign * (w * 0.5 - 0.103)
        trim(metal, x, 0.275, 0.145, 0.159, 0.264, h - 0.185)
        if not L:
            wall(hazard, x, 0.284, 0.31, 0.148, 1.17)
            if canopy:
                trim(metal, x, 1.196, h + 0.141, 0.086, 1.216, 0.114)
            rod(hazard, x + sign * 0.265, -0.63, 0.01, 0.095, 0.803)
            rod(metal, x + sign * 0.265, -0.63, 0.801, 0.102, 0.087)
    if not L:
        wall(panel, w / 2 + 0.272, 0.048, 1.17, 0.229, 0.31, True)
        if idx in (2, 5):
            for x in [-0.95, 0, 0.95]:
                wall(ink, x, 0.177, 1.49, 0.762, 0.347)
                wall(smoke, x, 0.182, 1.542, 0.656, 0.244)


@module
def transom(w, h):
    wall(metal, 0, 0.041, 0, w, h)
    if L:
        wall(sea, 0, 0.057, 0.09, w - 0.158, h - 0.18)
    else:
        n = max(2, round(w / 0.74))
        for j in range(n):
            wall(
                smoke if j % 5 == 2 else sea,
                (j + 0.5 - n * 0.5) * (w - 0.073) / n,
                0.06,
                0.061,
                (w - 0.073) / n - 0.051,
                h - 0.127,
            )
        trim(metal, 0, 0.108, h * 0.56, w, 0.088, 0.048)
        trim(metal, 0, 0.17, -0.06, w + 0.108, 0.204, 0.086)


@module
def roofvent():
    rod(zinc, 0, 0, 0, 0.247, 0.54)
    rod(metal, 0, 0, 0.527, 0.46, 0.124, 10)
    rod(vent, 0, 0, 0.638, 0.415, 0.296, 10)
    rod(zinc, 0, 0, 0.93, 0.505, 0.076, 10)
    if not L:
        rod(zinc, 0, 0, 1, 0.321, 0.084)


@module
def stack(h, r):
    rod(coal, 0, 0, 0, r * 1.37, 0.685, 12)
    rod(zinc, 0, 0, 0.679, r, h - 0.679, 12)
    for i in range(3):
        rod(rust, 0, 0, h - 0.68 - i * 1.04, r + 0.009, 0.52, 12)
    rod(ink, 0, 0, h - 0.079, r + 0.06, 0.113, 12)
    if not L:
        for i in range(int(h / 1.4) - 2):
            rod(metal, 0, 0, 0.954 + i * 1.37, r + 0.048, 0.069, 10)


def sawtooth(x, y, w, d, z, count):
    span = w / count
    for i in range(count):
        a = x - w / 2 + i * span
        b = a + span
        rise = 2.34
        ridge = b - 0.42
        for v, sign in [(y - d / 2, 1), (y + d / 2, -1)]:
            face(main, [(a, v, z), (b, v, z), (ridge, v, z + rise)][::sign])
        folded(accent, a, ridge, y - d / 2 - 0.2, y + d / 2 + 0.21, z, z + rise, 0.141)
        folded(sea, ridge, b, y - d / 2, y + d / 2, z + rise, z, 0.082)
        if L == 0:
            n = round(d / 1.6)
            for j in range(n + 1):
                v = y - d / 2 + j * d / n
                folded(metal, ridge, b + 0.024, v - 0.034, v + 0.034, z + rise, z, 0.14)


def industry(s):
    _, _, W, D, _, _, _, style, wing, h, bays, title = s
    x = wing / 2
    w = W - wing
    y = -D / 2
    pitched = style in ("twin", "monitor", "shed")
    box(main, x, 0, 0, w, D, h, top=jade if style == "works" else tar)
    box(coal, x, 0, 0.008, w + 0.068, D + 0.068, 0.64, "b")
    if style == "saw":
        sawtooth(x, 0, w, D, h, 3)
    elif pitched:
        count = 2 if style == "twin" else 1
        for i in range(count):
            cx = x + (i + 0.5 - count * 0.5) * w / count
            gable(cx, 0, w / count + 0.038, D, h, 1.89, teal if idx == 2 else accent, main)
            if style == "monitor":
                box(ink, cx, 0.5, h + 0.93, 3.47, D * 0.79, 1.99, "b")
                box(metal, cx, 0.5, h + 2.91, 3.96, D * 0.82, 0.23)
                for side in (-1, 1):
                    for j in range(4):
                        place(
                            transom(round(D * 0.18, 4), 0.82),
                            cx + side * 1.735,
                            0.5 + (j - 1.5) * D * 0.192,
                            h + 1.989,
                            side * pi / 2,
                        )
            if L < 2:
                for j in range(3):
                    place(roofvent(), cx, (j - 1) * D * 0.274, h + (3.132 if style == "monitor" else 2.004))
    elif style == "works":
        roof(x, 0, w, D, h)
        for j in range(2):
            base = 4.34 + j * 3.1
            box(accent, x, 0, base, w + 0.34, D + 0.34, 0.29)
            for sign in (-1, 1):
                for i in range(4):
                    place(
                        transom(4.81, 1.87),
                        (i - 1.5) * w * 0.25,
                        sign * D / 2,
                        base + 0.679,
                        pi if sign > 0 else 0,
                    )
    else:
        box(white, x, 0, h - 0.5, w + 0.374, D + 0.374, 0.513, top=felt)
        if L < 2:
            for j in range(3):
                xx = x + (j - 1) * 6.16
                box(metal, xx, 0.411, h, 4.31, 2.76, 0.449, "b")
                box(vent, xx, 0.411, h + 0.435, 4.19, 2.59, 1.75, "b", zinc)
                for k in range(3):
                    rod(metal, xx + (k - 1) * 1.273, 0.411, h + 2.181, 0.589, 0.159, 12)
                    face_guard(xx + (k - 1) * 1.273, 0.411, h + 2.344, 1.137)
                box(zinc, xx, 2.563, h + 0.278, 0.66, 2.041, 0.665)
            box(zinc, x, 3.6, h + 0.274, 12.76, 0.731, 0.738)
        slope(white, -w / 2 + 0.33, w / 2 - 0.33, y - 2.741, y - 0.025, 4.07, 4.376, 0.181)
        trim(accent, x, -y + 2.813, 3.951, w - 0.312, 0.167, 0.308)
        for i in range(5):
            box(metal, (i - 2) * 5.419, y - 2.408, 0, 0.15, 0.156, 4.138, "bt")
    if wing:
        wd = D * (0.58 if idx == 3 else 0.81)
        xx = -W / 2 + wing * 0.5
        yy = y + wd * 0.5 - 0.82
        wh = 7.053 if idx != 6 else 6.646
        box(white if idx == 2 else gray if idx == 3 else brick, xx, yy, 0, wing, wd, wh, top=jade)
        box(metal, xx, yy, wh - 0.17, wing + 0.246, wd + 0.23, 0.224, top=jade)
        box(accent, xx, yy, 3.368, wing + 0.18, wd + 0.17, 0.23)
        place(entry(1.41, 0), xx - wing * 0.232, y - 0.82)
        place(transom(round(wing * 0.36, 3), 1.54), xx + wing * 0.208, y - 0.82, 0.913)
        place(transom(wing - 0.88, 1.79), xx, y - 0.82, 4.261)
        if L < 2:
            place(condenser(), xx - wing / 2, yy, 3.605, -pi / 2)
            place(riser(wh, False), xx - wing / 2, y + 0.22, 0, -pi / 2)
            box(vent, xx, yy, wh + 0.054, 2.56, 2.03, 1.383, "b", zinc)
            place(roofvent(), xx, yy, wh + 1.426)
        for k in range(2):
            for j in range(3):
                place(
                    transom(round(wd * 0.252, 4), 1.39),
                    -W / 2,
                    yy + (j - 1) * wd * 0.31,
                    0.88 + k * 3.423,
                    -pi / 2,
                )
    margin = 0 if wing else 2.924
    step = (w - margin) / bays
    if not wing:
        place(entry(1.29, 2), -W / 2 + 1.501, y)
    for j in range(bays):
        u = x - w / 2 + margin + step * (j + 0.5)
        width = min(4.56, step - 0.916)
        place(freight(round(width, 4), 3.567, style != "cold"), u, y)
        if style in ("twin", "monitor", "shed"):
            place(transom(round(step * 0.59, 3), 0.744), u, y, h - 1.073)
        if style == "cold" and L < 2:
            place(bay_id(str(j + 1)), u + 0.101, y, 4.92)
    if style in ("twin", "monitor", "shed"):
        anchor = -W / 2 + wing / 2
        sy = y - 0.82
        sz = 2.55
        sw = wing - 0.09
    else:
        anchor = -W / 2 + 4.16
        sy = y
        sz = h - 1.498 if style != "works" else 3.704
        sw = 7.215
    if style == "works":
        # Offset marquee beyond the projecting loading canopy.
        sz = 4.243
        sy -= 0.163
        sw = 6.71
    if style == "cold":
        sz = 5.068
        sw = 4.12
        anchor = -W / 2 + 2.491
    sign = ink if idx in (1, 3, 6) else navy
    box(sign, anchor, sy - 0.16, sz, sw, 0.352, 0.852, "2")
    if not L:
        text(opal, title, anchor, -sy + 0.347, sz + 0.435, min(0.57, sw / 6.4), 1.31)
    spans = max(3, round(D / 4.7))
    for side in (-1, 1):
        if side < 0 and wing:
            continue
        for j in range(spans):
            cy = (j + 0.5 - spans * 0.5) * D / spans
            if style != "cold":
                for k in [1, 2] if style == "works" else [0]:
                    zz = 2.62 if not k else 0.796 + 3.36 * k + 0.69
                    place(transom(round(D / spans * 0.794, 4), 1.408), side * W / 2, cy, zz, side * pi / 2)
            else:
                place(louver(), side * W / 2, cy, 2.28, side * pi / 2)
        for j in range(1, spans):
            cy = (j / spans - 0.5) * D
            box(metal if idx != 1 else brick, side * (W / 2 + 0.079), cy, 0.018, 0.285, 0.245, h - 0.018)
        if L < 2:
            for k in (-1, 1):
                place(riser(h, k == 1), side * W / 2, k * (D / 2 - 0.44), 0, side * pi / 2)
            box(zinc, side * (W / 2 + 0.114), 0, h - 0.14, 0.196, D + 0.33, 0.182)
    place(entry(1.13, 2), x - w * 0.313, D / 2, 0, pi)
    for i in range(3):
        place(transom(round(w * 0.224, 4), 1.09), x + (i - 1) * w * 0.308, D / 2, h - 1.674, pi)
    if style in ("monitor", "works", "saw", "shed"):
        # Riveted flue bases, connecting duct and external process stacks.
        for j in range(2 if idx == 4 else 1):
            yy = D * 0.266 - j * 1.605
            place(stack(h + 4.929 - j * 1.5, 0.417), W / 2 + 0.859, yy)
            box(zinc, W / 2 + 0.44, yy, 1.491, 1, 0.641, 0.654)
            if not L:
                for k in range(1, int(h / 2.22) + 1):
                    box(metal, W / 2 + 0.47, yy, k * 2.051, 1.04, 0.219, 0.138)
    if L < 2:
        for j in range(2):
            box(vent, W / 2 + 0.383, -D * 0.334 + j * 1.22, 0.077, 0.8, 1.13, 1.463, top=zinc)
            if not L:
                place(grille(), W / 2 + 0.786, -D * 0.334 + j * 1.22, 0.629, pi / 2)


@module
def grille():
    wall(fan, 0, 0, 0, 0.77, 0.77, True)


@module
def louver():
    trim(ink, 0, 0.158, 0, 2.33, 0.195, 1.41)
    if not L:
        for k in range(9):
            trim(zinc, 0, 0.247, 0.128 + k * 0.139, 2.168, 0.14, 0.063)


@module
def bay_id(num):
    wall(ink, 0, 0.059, 0, 1.082, 0.932)
    if not L:
        text(white, num, 0, 0.068, 0.471, 0.858)


def create_mesh(name, faces, simple=False):
    verts, polys, uvs, ids, slots = {}, [], [], [], {}
    for m, ps, st in faces:
        ids.append(slots.setdefault(m, len(slots)))
        polys.append([verts.setdefault(tuple(p), len(verts)) for p in ps])
        uvs.extend(st)
    me = bpy.data.meshes.new(name)
    me.from_pydata(list(verts), [], polys)
    for m in slots:
        me.materials.append(material(m, simple))
    me.polygons.foreach_set("material_index", ids)
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [a for pair in uvs for a in pair])
    me.update()
    return me


def link(name, data):
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    return ob


def frame_source():
    import numpy as np

    # Open the Layout workspace on the entire building. The solid viewport
    # uses mean library colours while Material Preview uses the full maps.
    bpy.context.view_layer.update()
    coords = [ob.matrix_world @ Vector(p) for ob in bpy.context.scene.objects for p in ob.bound_box]
    low, high = [Vector([f(axis) for axis in zip(*coords)]) for f in (min, max)]
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image.filepath.endswith("basecolor.png"):
                rgb = np.empty(4 * node.image.size[0] * node.image.size[1], np.float32)
                node.image.pixels.foreach_get(rgb)
                mat.diffuse_color = tuple(np.mean(rgb.reshape(-1, 4), axis=0) * np.array(mat.diffuse_color))
    for area in bpy.context.screen.areas:
        if area.type != "VIEW_3D":
            continue
        view = area.spaces.active
        view.overlay.show_overlays = False
        view.shading.color_type = "MATERIAL"
        view.shading.show_cavity = True
        view.region_3d.view_perspective = "ORTHO"
        view.region_3d.view_location = (low + high) * 0.5
        view.region_3d.view_rotation = Vector((-0.55, 0.84, -0.434)).to_track_quat("-Z", "Y")
        view.region_3d.view_distance = 1.48 * max(high - low)


def source(path):
    for part, x, y, z, a in instances:
        if part.mesh is None:
            part.mesh = create_mesh(part.name, part.faces)
        ob = link(part.name, part.mesh)
        ob.location = (x, y, z)
        ob.rotation_euler.z = a
    frame_source()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=True)
    return len(instances) - len({p for p, *_ in instances})


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0


def finish(m):
    # Consolidate small fittings as they recede, retaining the facade palette.
    if not L or m in (main, accent, metal, jade):
        return m
    k = m[0] if isinstance(m, tuple) else m
    if k == glass:
        return smoke if L == 1 and m == smoke else sea
    if k in (zinc, door, pipe, vent, tank, panel, white, shutter, perf):
        return white if L == 1 else accent
    if k in (vinyl, canvas):
        return m if L == 1 else metal
    if k in (tin, brick, beige, stone):
        return m if L == 1 else main
    return metal


def batch():
    result = defaultdict(list)
    for part, x, y, z, a in instances:
        u, v = cos(a), sin(a)
        for m, ps, st in part.faces:
            pts = [(x + u * i - v * j, y + v * i + u * j, z + k) for i, j, k in ps]
            target = finish(m)
            if target != m:
                scale = info(m)["repeat_m"] / info(target)["repeat_m"]
                st = [(s * scale, t * scale) for s, t in st]
            result[target].append((target, pts, st))
    return result


def edge_returns():
    # Thin finishes like a single shutter should still import with nonzero
    # dimensions. Return their perimeter into the backing, ignoring diagonals.
    for m, faces in batch().items():
        points = [p for _, ps, _ in faces for p in ps]
        if min(max(q) - min(q) for q in zip(*points)) > 0.005:
            continue
        border = {}
        for _, ps, _ in faces:
            normal = geometry.normal([Vector(v) for v in ps])
            for a, b in zip(ps, ps[1:] + ps[:1]):
                if (b, a) in border:
                    del border[b, a]
                else:
                    border[a, b] = normal
        for (a, b), n in border.items():
            inset = tuple(-0.012 * v for v in n)
            ea, eb = [tuple(i + j for i, j in zip(p, inset)) for p in (a, b)]
            w = math.dist(a, b)
            face(m, [b, a, ea, eb], [(w, 0), (0, 0), (0, 0.012), (w, 0.012)])


def export(path):
    clear()
    groups = batch()
    total = 0
    for m, faces in groups.items():
        name = label(m)
        obj = link(name, create_mesh(name, faces, True))
        total += len(obj.data.loop_triangles)
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=False,
        object_types={"MESH"},
        global_scale=1,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        use_mesh_modifiers=False,
        bake_anim=False,
        add_leaf_bones=False,
        path_mode="RELATIVE",
        embed_textures=False,
        use_triangles=True,
        use_custom_props=False,
    )
    return total, groups


def inspect(path):
    clear()
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    obs = list(bpy.context.scene.objects)
    bpy.context.view_layer.update()
    points = []
    tris = 0
    for ob in obs:
        assert ob.type == "MESH" and ob.matrix_world.translation.length < 0.00001
        me = ob.data
        assert min(ob.dimensions) > 0.004, (path, ob.name, ob.dimensions)
        assert len(me.materials) == 1 and me.materials[0].name == ob.name
        assert me.uv_layers.active and len(me.polygons) > 0
        points.extend(ob.matrix_world @ v.co for v in me.vertices)
        uv = me.uv_layers.active.data
        for tri in me.polygons:
            assert len(tri.vertices) == 3 and tri.area > 1e-10, (path, ob.name, tri.index, tri.area)
            a, b, c = [uv[i].uv for i in tri.loop_indices]
            assert abs((b - a).cross(c - a)) > 1.0e-12, (path, ob.name, tri.index, "UV")
        tris += len(me.polygons)
    lo, hi = [Vector([f(q) for q in zip(*points)]) for f in (min, max)]
    assert abs(lo.z) < 0.0001 and min(hi - lo) > 5.0 and max(hi - lo) < 85.0, (lo, hi)
    assert all(math.isfinite(c) for v in points for c in v)
    return tris, obs, lo, hi


def render(path, obs, lo, hi, mats, azimuth):
    # Render the reimport. Restore tint multipliers using the shared PBR files.
    for m in bpy.data.materials:
        m.name = "import_" + m.name
    for ob in obs:
        ob.data.materials[0] = material(mats[ob.name])
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(os.getenv("SAMPLES", "12"))
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 1
    sc.cycles.use_fast_gi = True
    sc.cycles.ao_bounces = 1
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 1
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.sample_clamp_indirect = 2
    sc.render.resolution_x = sc.render.resolution_y = int(os.getenv("SIZE", "900"))
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (0.69, 0.81, 0.982)
    sc.world.light_settings.distance = 2.54
    sun = bpy.data.lights.new("Afternoon", "SUN")
    sun.energy = 4.6
    sun.angle = 0.14
    sun.color = (1, 0.876, 0.728)
    ob = link("Key", sun)
    ob.rotation_euler = Vector((0.65, 1, -1.38)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.012))
    base = bpy.data.materials.new("Floor")
    base.diffuse_color = (0.542, 0.56, 0.566, 1)
    bpy.context.object.data.materials.append(base)
    data = bpy.data.cameras.new("Review")
    data.type = "ORTHO"
    sc.camera = cam = link("Review", data)
    view = Vector((sin(azimuth), -cos(azimuth), 0.416 if cat != "industrial" else 0.54)).normalized()
    q = (-view).to_track_quat("-Z", "Y")
    bounds = [q.inverted() @ (ob.matrix_world @ v.co) for ob in obs for v in ob.data.vertices]
    u, v = [Vector([f(axis) for axis in zip(*bounds)]) for f in (min, max)]
    data.ortho_scale = max((v - u)[:2]) * 1.17
    cam.rotation_euler = q.to_euler()
    cam.location = q @ ((u + v) * 0.5) + view * 105
    data.clip_end = 300
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def generate(s, category):
    global cat, idx, L, P, instances, main, accent, phase
    cat = category
    code, district, w, d, floors, main, accent = s[:7]
    idx = int(code[-2:])
    name = f"{code}_{district}"
    folder = ROOT / cat / name
    folder.mkdir(parents=True, exist_ok=True)

    def file(ext):
        return folder / (name + ext)

    phase = (idx * 0.314159) % 1.0
    item = {
        "id": code,
        "category": cat,
        "name": district,
        "parcel_m": [w, d],
        "floors": floors,
        "source": str(file(".blend").relative_to(ROOT)),
        "preview": f"previews/{name}.png",
        "lods": [],
    }
    # Write a separate record for selective rebuilds.
    for L in range(3):
        clear()
        for fn in modules:
            fn.cache_clear()
        instances = []
        P = Part(name)
        if category == "office":
            office(s)
        elif category == "industrial":
            industry(s)
        else:
            street(s)
        place(P)
        edge_returns()
        if not L:
            item["linkedCopies"] = source(file(".blend"))
        path = file(f"_LOD{L}.fbx")
        total, groups = export(path)
        actual, obs, lo, hi = inspect(path)
        assert total == actual, (total, actual)
        names = {label(m): m for m in groups}
        assert set(names) == {o.name for o in obs}
        dims = hi - lo
        print("CHECK", name, L, total, len(obs), [round(x, 3) for x in dims], flush=True)
        item["lods"].append(
            {
                "file": str(path.relative_to(ROOT)),
                "triangles": actual,
                "meshes": {ob.name: len(ob.data.polygons) for ob in sorted(obs, key=lambda o: o.name)},
                "bounds_m": [[round(x, 4) for x in p] for p in (lo, hi)],
                "size_studs": [round(x / 0.28, 3) for x in dims],
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
        if not L and "NO_RENDER" not in os.environ:
            render(ROOT / item["preview"], obs, lo, hi, names, 0.573 if cat != "industrial" else 0.65)
    (folder / "asset.json").write_text(json.dumps(item, indent=2, ensure_ascii=False) + "\n")
    return item


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for spec in streets + offices + factories:
        if not args or spec[0] in args:
            generate(
                spec,
                {"MX": "mixed-use", "RS": "residential", "OF": "office", "IN": "industrial"}[spec[0][:2]],
            )
