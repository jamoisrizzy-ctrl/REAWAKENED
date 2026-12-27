"""Read-only audit, Blender 4.3.2, run with --python-exit-code 1."""

import bpy
import numpy as np
from pathlib import Path
import json, struct
from collections import deque
import sys

ROOT = Path(__file__).resolve().parents[1]


def check_glb(path, records):
    buf = path.read_bytes()
    magic, version, total, n, tag = struct.unpack_from("<4sIII4s", buf)
    assert (magic, version, total, tag) == (b"glTF", 2, len(buf), b"JSON")
    g = json.loads(buf[20 : 20 + n])
    blob = buf[28 + n :]
    assert len(blob) == g["buffers"][0]["byteLength"]
    images = []
    for im in g["images"]:
        assert im["mimeType"] == "image/png" and "uri" not in im
        v = g["bufferViews"][im["bufferView"]]
        i = v.get("byteOffset", 0)
        images.append(blob[i : i + v["byteLength"]])
    assert len(set(images)) == len(images)

    def image(tex):
        return images[g["textures"][tex["index"]]["source"]]

    assert {m["name"] for m in g["materials"]} == set(records)
    for m in g["materials"]:
        r = records[m["name"]]
        p = m["pbrMetallicRoughness"]
        textures = [p["baseColorTexture"]]
        if len(r["files"]) == 3:
            textures.extend([m["normalTexture"], p["metallicRoughnessTexture"]])
            assert m["occlusionTexture"] == textures[-1]
        for t, f in zip(textures, r["files"], strict=True):
            side = 512 if "condenser-fan-guard" in f or f.startswith("Textures/") else 256
            data = image(t)
            assert data == (ROOT / f).read_bytes(), f
            assert struct.unpack_from(">II", data, 16) == (side, side)
        if m["name"] == "ShopGlass":
            assert m["alphaMode"] == "BLEND" and 0 < p["baseColorFactor"][3] < 0.25
        if m["name"] in ["StoreGraphics", "OpalLight"]:
            assert min(m["emissiveFactor"]) > 0 and image(m["emissiveTexture"]) == image(textures[0])
        if r["tint"] != "FFFFFF":
            rgb = [((u / 255 + 0.055) / 1.055) ** 2.4 for u in bytes.fromhex(r["tint"])]
            assert np.allclose(rgb, p["baseColorFactor"][:3])
    prims = [p for n in g["nodes"] for p in g["meshes"][n["mesh"]]["primitives"]]
    counts = [g["accessors"][p["indices"]]["count"] // 3 for p in prims]
    assert max(counts) < 10000
    for p in prims:
        if "normalTexture" in g["materials"][p["material"]]:
            assert "TANGENT" in p["attributes"]
    print(
        "GLB",
        len(g["nodes"]),
        "nodes",
        len(g["meshes"]),
        "unique meshes",
        len(prims),
        "sections",
        max(counts),
        "largest section",
        len(images),
        "maps",
    )
    return sum(counts)


def audit_scene():
    bpy.context.view_layer.update()
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert {"Entry_West", "Entry_East", "Checkout_Counter", "Register"} <= {o.name for o in obs}
    assert len({o.data for o in obs}) < len(obs)
    positions = []
    tris = 0
    bounds = {}
    for o in obs:
        m = o.data
        assert m.uv_layers.active and all(m.materials)
        tri = np.array([t.loops[:] for t in m.loop_triangles])
        uv = np.array([v.uv[:] for v in m.uv_layers.active.data])[tri]
        assert np.isfinite(uv).all()
        delta = uv[:, 1:] - uv[:, 0:1]
        assert (np.abs(np.linalg.det(delta)) > 1e-12).all(), o.name
        assert min(t.area for t in m.loop_triangles) > 1e-12, o.name
        tris += len(tri)
        pts = np.array([(o.matrix_world @ v.co)[:] for v in m.vertices])
        assert np.isfinite(pts).all()
        bounds[o.name] = (pts.min(0), pts.max(0))
        positions.extend(pts)
    vertices = np.array(positions)
    assert abs(vertices[:, 2].min()) < 0.0001
    return tris, vertices, bounds


def routes(bounds, w, d):
    # Conservative footprint test. All fixture AABBs, closed fridge leaves and
    # the interior wall finish obstruct a 72 cm square. Use open public doors.
    pitch = 0.04
    r = 0.36
    x = np.arange(-w / 2, w / 2, pitch)[:, None]
    y = np.arange(-d / 2, d / 2, pitch)[None, :]
    left = -5.311 if w == 15 else -w / 2
    free = (x > left + 0.29 + r) & (x < w / 2 - 0.29 - r) & (y < d / 2 - 0.29 - r)
    west = bounds["Entry_West"][0][0]
    east = bounds["Entry_East"][1][0]
    free &= (y > -d / 2 + 0.23 + r) | ((x > west + 0.09 + r) & (x < east - 0.09 - r))
    if w < 8:
        free &= y + d / 2 > x - (w / 2 - 1.45) + 0.22 + 2 * r
    targets = []
    for name, (a, b) in bounds.items():
        if name.startswith(("Shell_", "Entry_")) or a[2] > 1.8 or b[2] < 0.04:
            continue
        free &= ~((x > a[0] - r) & (x < b[0] + r) & (y > a[1] - r) & (y < b[1] + r))
        if name.startswith(("CoolerDoor", "Gondola", "Checkout_Counter", "HotBar", "WindowBar")):
            targets.append((name, a, b))
    seed = (int(np.argmin(abs(x - (west + east) / 2))), 0)
    assert free[seed]
    q = deque([seed])
    seen = np.zeros_like(free)
    seen[seed] = True
    while q:
        i, j = q.popleft()
        for u, v in [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]:
            if 0 <= u < len(x) and 0 <= v < y.size and free[u, v] and not seen[u, v]:
                seen[u, v] = True
                q.append((u, v))
    for name, a, b in targets:
        if name.startswith("Gondola"):
            for side in [a[0] - 0.51, b[0] + 0.51]:
                assert np.any(seen & (abs(x - side) < 0.145) & (abs(y - (a[1] + b[1]) / 2) < 0.25)), name
        else:
            assert np.any(
                seen & (x > a[0] - 0.8) & (x < b[0] + 0.8) & (y > a[1] - 0.8) & (y < b[1] + 0.8)
            ), name
    print("Accessible targets", len(targets))


def verify(path):
    print(path.name)
    rec = json.loads(path.with_suffix(".json").read_text())
    records = rec["materials"]
    count = check_glb(path, records)
    bpy.ops.wm.open_mainfile(filepath=str(path.with_suffix(".blend")), load_ui=False)
    textures = {str((ROOT / f).resolve()) for m in records.values() for f in m["files"]}
    found = set()
    for i in bpy.data.images:
        if i.source != "FILE":
            continue
        assert i.filepath.startswith("//") and i.size[0] > 0
        found.add(str(Path(bpy.path.abspath(i.filepath)).resolve()))
    assert textures == found
    a, v, _ = audit_scene()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    b, w, bounds = audit_scene()
    assert a == b == count, (a, b, count)
    # Every vertex must have a partner within 0.1 mm, including after batching.
    from mathutils.kdtree import KDTree

    for source, target in [(v, w), (w, v)]:
        tree = KDTree(len(target))
        for i, p in enumerate(target):
            tree.insert(p, i)
        tree.balance()
        assert max(tree.find(p)[2] for p in source) < 0.0001
    routes(bounds, *rec["parcel_m"])
    print("PASS", path.name, count, "triangles", np.round(w.max(0) - w.min(0), 3), "m")


args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
paths = sorted(ROOT.glob("CS*.glb"))
assert len(paths) == 3
for p in paths:
    if not args or p.name in args:
        verify(p)
