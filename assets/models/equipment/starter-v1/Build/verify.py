from pathlib import Path
import numpy as np, json, struct


def read(path):
    b = path.read_bytes()
    sz = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20 : 20 + sz])
    buf = b[28 + sz :]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        width = {"VEC3": 3, "VEC4": 4, "VEC2": 2, "SCALAR": 1}[a["type"]]
        return np.frombuffer(
            buf,
            dtype={5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]],
            count=a["count"] * width,
            offset=v.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(-1, width)

    return j, buf, acc


import os
from collections import Counter
from PIL import Image
from atlas import tiles
from scipy.spatial.transform import Rotation


def pack(j, buf, path):
    raw = json.dumps(j, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    assert len(buf) % 4 == 0
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(raw) + len(buf), len(raw), b"JSON")
        + raw
        + struct.pack("<I4s", len(buf), b"BIN\0")
        + buf
    )


def strip(j, buf, path):
    out = bytearray()
    remap = {}
    views = []
    for a in j["accessors"]:
        idx = a["bufferView"]
        if idx not in remap:
            view = j["bufferViews"][idx]
            pos = view.get("byteOffset", 0)
            remap[idx] = len(views)
            views.append(dict(view, byteOffset=len(out)))
            out.extend(buf[pos : pos + view["byteLength"]])
            out.extend(bytes(-len(out) % 4))
        a["bufferView"] = remap[idx]
    j["buffers"] = [dict(byteLength=len(out))]
    j["bufferViews"] = views
    for k in ["images", "textures", "samplers", "materials"]:
        j.pop(k, None)
    for mesh in j["meshes"]:
        for p in mesh["primitives"]:
            del p["material"]
    pack(j, out, path)


def xyz(arr):
    return np.asarray(arr)[..., [0, 2, 1]] * [1, 1, -1]


def rounded(v):
    return np.round(v, 6).tolist()


def attachment(id, key):
    left = key in ("Shield", "Left")
    limb = "Left Arm" if left else "Right Arm"
    delta = [0, -1, 0]
    angles = [-87, 180, 0]
    pitch = 72
    spread = 0
    if id == "F3":
        delta = [0, -0.535, 0]
        angles = [0, 180, 0]
        pitch = 14
        spread = 12 * (-1 if left else 1)
    elif id == "H1":
        delta = [0, -0.71, 0]
        angles = [0, 180, 0]
        pitch = 18
        spread = 12
    elif id == "H2":
        limb = "Torso"
        delta = [0, 0.6, -0.5]
        angles = [0, 180, 0]
        pitch = 0
    elif id == "M1":
        delta = [0, -0.842, -0.48]
        angles = [0, 180, 0]
        pitch = 12
    elif id in ("M2", "M3") or key == "Shield":
        if id == "M2":
            delta = [0, -1.035, 0.219]
        angles = [-72, 180, 0]
    elif id in ("R1", "R2"):
        pitch = 86
        angles = [-86, 16, 0]
        delta = [-0.126, -1.032, 0]
    elif id == "R3":
        pitch = 102
        angles = [-192, 29, 0]
        delta = [0, -1.06, -0.16]
    rotation = Rotation.from_euler("XYZ", angles, degrees=True).as_matrix()
    return dict(
        limb=limb,
        localStuds=delta,
        rotationRows=rounded(rotation),
        poseArmXZ=[pitch, spread],
    )


def main():
    data = json.load(open(os.environ.get("FORGE_DATA", "/tmp/forge.json")))
    bounds = {
        "small": (300, 800),
        "dagger": (500, 1000),
        "pair": (1000, 2000),
        "medium": (800, 1500),
        "complex": (1500, 2500),
    }
    paths = {
        s + "Map": f"Textures/Forge256_{s}.png"
        for s in ["Color", "Normal", "Roughness", "Metalness"]
    }
    orm = np.array(Image.open("Textures/Forge256_ORM.png"))
    for key, path in paths.items():
        im = Image.open(path)
        assert im.size == (256, 256)
        if key in ("RoughnessMap", "MetalnessMap"):
            assert np.array_equal(
                np.asarray(im), orm[:, :, 1 if key == "RoughnessMap" else 2]
            )
    manifest = dict(
        metersPerStud=0.28,
        axes="X right, Y up. GLB display face +Z. R6 looks toward -Z.",
        surfaceAppearance=dict(Forge256=paths),
        sets={},
    )
    counts = Counter()
    rows = []
    assert len(data) == len(list(Path("GLB").glob("*.glb"))) == 18
    for id, item in data.items():
        file = next(Path("GLB").glob(id + "*.glb"))
        j, buf, acc = read(file)
        assert len(j["materials"]) == 1 and len(j["images"]) == 3
        assert not j["materials"][0].get("doubleSided", False)
        for image in j["images"]:
            view = j["bufferViews"][image["bufferView"]]
            pos = view["byteOffset"]
            assert (
                buf[pos : pos + view["byteLength"]]
                == Path("Textures/" + image["name"] + ".png").read_bytes()
            )
        assert len(j["meshes"]) == len(item["parts"])
        result = dict(file=file.name, surfaceAppearance="Forge256", nodes={})
        manifest["sets"][id] = result
        total = 0
        used = set()
        positions = []
        original = []
        for node in j["nodes"]:
            assert not ("scale" in node or "rotation" in node or "matrix" in node)
            if "mesh" not in node:
                assert "translation" not in node
                continue
            key = node["name"][3:]
            m = item["parts"][key]
            prim = j["meshes"][node["mesh"]]["primitives"]
            assert len(prim) == 1 and prim[0]["material"] == 0
            p = prim[0]
            a = p["attributes"]
            for channel in ["POSITION", "NORMAL", "TANGENT", "TEXCOORD_0"]:
                ar = acc(a[channel])
                assert np.isfinite(ar).all()
                original.append(ar.tobytes())
            idx = acc(p["indices"]).ravel()
            original.append(idx.tobytes())
            tris = len(idx) // 3
            assert tris == sum(len(f) - 2 for f in m["faces"])
            if id == "A2":
                assert 500 <= tris <= 1000
            total += tris
            verts = acc(a["POSITION"]) / 0.28
            v = verts[idx].reshape(-1, 3, 3)
            c = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            normals = acc(a["NORMAL"])[idx].reshape(-1, 3, 3)
            assert (np.linalg.norm(c, axis=1) > 1e-10).all()
            assert (np.einsum("ij,ij->i", normals[:, 0], c) > 0).all()
            uv = acc(a["TEXCOORD_0"]) * 256
            matched = np.zeros(len(uv), bool)
            for tile, (x, y, w, h) in tiles.items():
                mask = (
                    (uv >= [x + 4.99, y + 4.99]) & (uv <= [x + w - 4.99, y + h - 4.99])
                ).all(1)
                if mask.any():
                    used.add(tile)
                assert (mask[idx].reshape(-1, 3).sum(1) % 3 == 0).all()
                matched |= mask
            assert matched.all()
            pivot = np.array(node.get("translation", [0, 0, 0])) / 0.28
            assert np.allclose(pivot, xyz(np.add(m["origin"], m["offset"])), atol=1e-6)
            expected = xyz(np.subtract(m["verts"], m["origin"]))
            for fn in [np.min, np.max]:
                assert np.allclose(fn(verts, axis=0), fn(expected, axis=0), atol=1e-6)
            positions.append(verts + pivot)
            center = (verts.max(0) + verts.min(0)) * 0.5
            obj = dict(
                triangles=tris,
                pivotStuds=rounded(pivot),
                centerToPivotStuds=rounded(-center),
                sizeStuds=rounded(np.ptp(verts, axis=0)),
            )
            result["nodes"][node["name"]] = obj
            if key in ("Right", "Left", "Band", "Chest", "Shield"):
                obj["mount"] = attachment(id, key)
                assert np.allclose(m["origin"], 0)
                if id not in ["M1", "M2", "H1", "H2", "F3"]:
                    axis = 2 if id == "R3" else 1
                    # Find a cross-section at the grip centre, excluding remote parts.
                    crossing = v[
                        (v[:, :, axis].min(1) <= 0) & (v[:, :, axis].max(1) >= 0)
                    ]
                    near = crossing.reshape(-1, 3)
                    assert near[:, axis].min() < 0 < near[:, axis].max()
                    radius = np.linalg.norm(np.delete(near, axis, axis=1), axis=1)
                    assert 0.06 < radius.min() < 0.16
                    obj["gripRadiusStuds"] = round(float(radius.min()), 4)
                if id in ("F3", "H1"):
                    # Test all four corners of a 1 x 1 arm inside both inner loops.
                    from scipy.spatial import ConvexHull

                    start = 64 if id == "F3" else 0
                    inner = xyz(
                        np.array(m["verts"])[
                            list(range(start, start + 8)) + list(range(72, 80))
                        ]
                    )[:, [0, 2]]
                    hull = ConvexHull(inner)
                    corners = np.array(
                        [[0.5, 0.5], [0.5, -0.5], [-0.5, 0.5], [-0.5, -0.5]]
                    )
                    clear = -(
                        corners @ hull.equations[:, :2].T + hull.equations[:, 2]
                    ).max()
                    assert clear > 0.001
                    obj["cornerClearanceStuds"] = round(float(clear), 4)
        low, high = bounds[item["kind"]]
        assert low <= total <= high <= 2500
        result.update(
            triangles=total,
            tiles=sorted(used),
            sizeStuds=rounded(np.ptp(np.vstack(positions), axis=0)),
        )
        counts.update(used)
        size = " × ".join(f"{x:.3f}" for x in result["sizeStuds"])
        rows.append(
            f"| {id} | [{item['title']}](Previews/{file.stem}.jpg) | {total:,} | {low}–{high} | {len(prim) * len(j['meshes'])} | {size} |"
        )
        out = Path("StudioUV") / file.name
        strip(j, buf, out)
        copy, _, fetch = read(out)
        assert "images" not in copy and "materials" not in copy
        reread = []
        for n in copy["nodes"]:
            if "mesh" not in n:
                continue
            p = copy["meshes"][n["mesh"]]["primitives"][0]
            for key in ["POSITION", "NORMAL", "TANGENT", "TEXCOORD_0"]:
                reread.append(fetch(p["attributes"][key]).tobytes())
            reread.append(fetch(p["indices"]).ravel().tobytes())
        assert reread == original
        print(id, total)
    Path("Roblox.json").write_text(json.dumps(manifest, indent=2) + "\n")
    stats = list(manifest["sets"].values())
    Path("Optimization.md").write_text(
        f"""# Starter V1 geometry and texture audit

Measured from 18 GLBs, including both hands, shield fittings and moving nodes. All {sum(s["triangles"] for s in stats):,} triangles across the library use one surface. Maximum per set is {max(s["triangles"] for s in stats):,}. Twin daggers have {stats[4]["triangles"] // 2} triangles per hand. Dimensions include the display spacing of paired sets. See [Roblox.json](Roblox.json) for separate node sizes, mount transforms, grip radii and pivot offsets.

| ID | Preview | Triangles | Target | Meshes | X × Y × Z in studs |
|---|---|---:|---:|---:|---|
"""
        + "\n".join(rows)
        + """

## Reuse

Four 256² runtime images across all 18 sets. One UV channel and one material per mesh. No per-weapon images. Standalone GLBs embed byte-identical copies of the color, normal and packed ORM PNGs. StudioUV omits images entirely. Roughness and metalness match ORM green and blue exactly.

| Region | Sets using it | Pixel rectangle x, y, w, h |
|---|---:|---|
"""
        + "\n".join(
            f"| {k} | {counts[k]} | {', '.join(map(str, r))} |"
            for k, r in tiles.items()
        )
        + """

All UV triangles stay in one patch with a five-pixel inset. The iron, edge, steel, brass and black patches share brushed stainless and scuffed kick plate grain. The battens and unstriped canvas come from the props library. Leather and both crystal colors are procedural. Open backs on inset pins, socket ends and grip wraps omit buried faces. The joined meshes contain intersecting assemblies and are intended for rendering.

The verifier checks triangle areas, normals against winding, finite tangents, node bounds and transforms, embedded maps and identical indexed geometry in StudioUV. The node counts reflect rigid pieces, not measured draw calls. No device frame-time measurements were made.
"""
    )


if __name__ == "__main__":
    main()
