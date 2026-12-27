"""Audit existing Blender sources and binary FBX files without rebuilding assets."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from io_scene_fbx.parse_fbx import parse

ROOT = Path(__file__).resolve().parents[1]


def child(obj, tag):
    return next(e for e in obj.elems if e.id == tag)


def props(obj):
    return {x.props[0]: x.props[4:] for x in child(obj, b"Properties70").elems}


def name(ob):
    return ob.props[1].split(b"\0")[0].decode()


def check_fbx(lod, materials):
    path = ROOT / lod["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == lod["sha256"]
    root, version = parse(str(path))
    assert version == 7400
    settings = props(child(root, b"GlobalSettings"))
    assert settings[b"UnitScaleFactor"] == [100.0]
    assert settings[b"UpAxis"] == [1] and settings[b"UpAxisSign"] == [1]
    objects = child(root, b"Objects").elems
    count = Counter()
    clouds = []
    textures = set()
    models = {}
    for ob in objects:
        if ob.id == b"Model":
            assert ob.props[2] == b"Mesh"
            transform = props(ob)
            for key, default in [
                (b"Lcl Translation", [0] * 3),
                (b"Lcl Rotation", [0] * 3),
                (b"Lcl Scaling", [1] * 3),
            ]:
                assert np.allclose(transform.get(key, default), default, atol=1e-5)
            models[ob.props[0]] = name(ob)
        elif ob.id == b"Texture":
            rel = child(ob, b"RelativeFilename").props[0].decode()
            tex = (path.parent / rel).resolve()
            assert not Path(rel).is_absolute() and tex.is_file()
            textures.add(tex)
    assert set(models.values()) == set(lod["meshes"])
    assert {name(o) for o in objects if o.id == b"Material"} == set(models.values())
    links = {
        co.props[1]: co.props[2]
        for co in child(root, b"Connections").elems
        if co.props[0] == b"OO" and co.props[2] in models
    }
    for ob in objects:
        if ob.id != b"Geometry":
            continue
        key = models[links[ob.props[0]]]
        vertices = np.array(child(ob, b"Vertices").props[0]).reshape(-1, 3)
        triangles = np.array(child(ob, b"PolygonVertexIndex").props[0]).reshape(-1, 3)
        assert (triangles[:, :2] >= 0).all() and (triangles[:, 2] < 0).all()
        triangles[:, 2] = -triangles[:, 2] - 1
        xyz = vertices[triangles]
        assert np.isfinite(xyz).all() and np.ptp(vertices, axis=0).min() > 0.004, (path, key)
        area = np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1)
        assert area.min() > 1e-10
        uv = child(ob, b"LayerElementUV")
        coords = np.array(child(uv, b"UV").props[0]).reshape(-1, 2)
        indices = np.array(child(uv, b"UVIndex").props[0]).reshape(-1, 3)
        assert len(indices) == len(triangles) and np.isfinite(coords).all()
        a, b, c = coords[indices].transpose(1, 0, 2)
        area2 = (b - a)[:, 0] * (c - a)[:, 1] - (c - a)[:, 0] * (b - a)[:, 1]
        assert np.abs(area2).min() > 1e-12
        # FBX right, up, street -> Blender right, rear, up.
        clouds.append(vertices[:, [0, 2, 1]] * [1, -1, 1])
        count[key] += len(triangles)
        for ch in ("baseColor", "normal"):
            path_ref = materials[key]["maps"][ch]
            assert (ROOT / path_ref).resolve() in textures, (key, ch)
    assert count == lod["meshes"] and sum(count.values()) == lod["triangles"]
    points = np.concatenate(clouds)
    lo, hi = points.min(axis=0), points.max(axis=0)
    assert np.allclose([lo, hi], lod["bounds_m"], atol=0.0001)
    assert np.allclose((hi - lo) / 0.28, lod["size_studs"], atol=0.0006)
    assert abs(lo[2]) < 0.0001 and min(hi - lo) > 5
    assert np.all(lo[:2] < 0) and np.all(hi[:2] > 0)
    assert np.linalg.matrix_rank(points - points.mean(axis=0)) == 3
    # Coordinates distributed through all axes, with multiple facade planes.
    assert min(len(np.unique(axis.round(3))) for axis in points.T) > 10
    return points


def check_blend(row, xyz):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / row["source"]), load_ui=False)
    obs = list(bpy.context.scene.objects)
    assert all(o.type == "MESH" for o in obs)
    assert len(obs) - len({o.data for o in obs}) == row["linkedCopies"] > 0
    assert sum(len(o.data.loop_triangles) for o in obs) == row["lods"][0]["triangles"]
    for img in bpy.data.images:
        if img.source == "FILE" and img.filepath:
            assert img.filepath.startswith("//") and Path(bpy.path.abspath(img.filepath)).is_file()
    original = np.array([tuple(o.matrix_world @ v.co) for o in obs for v in o.data.vertices])
    assert np.allclose(original.min(axis=0), xyz.min(axis=0), atol=0.0001)
    assert np.allclose(original.max(axis=0), xyz.max(axis=0), atol=0.0001)
    # Compare every source vertex with an actual exported vertex, allowing for float32.
    from mathutils.kdtree import KDTree

    tree = KDTree(len(xyz))
    for i, v in enumerate(xyz):
        tree.insert(v, i)
    tree.balance()
    assert max(tree.find(v)[2] for v in original) < 0.0001


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    rows = manifest["buildings"]
    assert Counter(r["category"] for r in rows) == {
        "mixed-use": 10,
        "residential": 8,
        "office": 6,
        "industrial": 6,
    }
    hashes = set()
    for row in rows:
        if "--" in sys.argv and row["id"] not in sys.argv[sys.argv.index("--") + 1 :]:
            continue
        counts = [level["triangles"] for level in row["lods"]]
        assert 1500 <= counts[0] <= 8000 and counts[0] > counts[1] > counts[2] > 0
        for i, level in enumerate(row["lods"]):
            xyz = check_fbx(level, manifest["materials"])
            digest = hashlib.sha256(xyz.round(4).tobytes()).hexdigest()
            assert digest not in hashes
            hashes.add(digest)
            if i == 0:
                check_blend(row, xyz)
        print("PASS", row["id"], *counts, flush=True)
    assert hashes
    print(f"Validated {len(hashes)} exports.")


if __name__ == "__main__":
    main()
