"""Re-index completed exports. Uses the asset sidecars, never edits the material packs."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {"mixed-use": 10, "residential": 8, "office": 6, "industrial": 6}


def material_index(names):
    catalog = {}
    for pack in ("city", "props"):
        data = json.loads((ROOT.parent / "materials" / pack / "manifest.json").read_text())
        assert data["metersPerStud"] == 0.28
        for rec in data["materials"]:
            catalog[rec["slug"]] = pack, rec
    result = {}
    for name in sorted(names):
        slug, _, color = name.partition("_")
        pack, rec = catalog[slug]
        channels = {**rec["maps"], **rec["roblox"]}
        paths = {
            k: f"../materials/{pack}/{channels[k]}" if channels[k] else None
            for k in ("baseColor", "normal", "roughness", "metalness")
        }
        assert all((ROOT / p).is_file() for p in paths.values() if p)
        result[name] = {
            "slug": slug,
            "pack": pack,
            "tint": "#" + (color or "FFFFFF"),
            "studsPerTile": rec["studsPerTile"],
            "maps": paths,
        }
    return result


def index():
    rows = [json.loads(p.read_text()) for p in ROOT.glob("*/*/asset.json")]
    rows.sort(key=lambda row: (list(CATEGORIES).index(row["category"]), row["id"]))
    assert Counter(r["category"] for r in rows) == CATEGORIES
    assert len({r["id"] for r in rows}) == 30
    names = set()
    for row in rows:
        assert row["linkedCopies"] > 0
        assert (ROOT / row["source"]).is_file()
        t0, t1, t2 = [level["triangles"] for level in row["lods"]]
        assert 8000 >= t0 >= 1500 and t0 > t1 > t2 > 0, row["id"]
        for level in row["lods"]:
            assert level["triangles"] == sum(level["meshes"].values())
            data = (ROOT / level["file"]).read_bytes()
            assert data.startswith(b"Kaydara FBX Binary")
            assert hashlib.sha256(data).hexdigest() == level["sha256"]
            names.update(level["meshes"])
    manifest = {
        "version": 1,
        "collection": "Seoul 01",
        "categories": CATEGORIES,
        "metersPerStud": 0.28,
        "pivot": "parcel center on ground",
        "fbx": {"version": 7400, "unit": "meter", "up": "+Y", "street": "+Z"},
        "bounds_m": "Blender XYZ min then max",
        "size_studs": "width, depth, height",
        "materials": material_index(names),
        "buildings": rows,
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    with (ROOT / "counts.csv").open("w", newline="") as dst:
        out = csv.writer(dst, lineterminator="\n")
        out.writerow(
            [
                "id",
                "category",
                "name",
                "floors",
                "width_studs",
                "depth_studs",
                "height_studs",
                "LOD0_triangles",
                "LOD1_triangles",
                "LOD2_triangles",
                "LOD0_parts",
                "LOD1_parts",
                "LOD2_parts",
                "linked_copies",
            ]
        )
        for row in rows:
            ls = row["lods"]
            out.writerow(
                [
                    row["id"],
                    row["category"],
                    row["name"],
                    row["floors"],
                    *ls[0]["size_studs"],
                    *(l["triangles"] for l in ls),
                    *(len(l["meshes"]) for l in ls),
                    row["linkedCopies"],
                ]
            )
    return rows


def sheet(rows):
    # Label the Blender renders without modifying the individual PNGs.
    fonts = Path("/usr/share/fonts/truetype/dejavu")

    def font(size, family="Sans-Bold"):
        return ImageFont.truetype(str(fonts / f"DejaVu{family}.ttf"), size)

    mono = font(19, "SansMono")
    title = font(25)
    small = font(19)
    cell = 416
    margin = 42
    gutter = 13
    width = margin * 2 + cell * 5 + gutter * 4
    height = 196 + 6 * (cell + 68 + gutter) + 56
    bg = "#172126"
    paper = "#FAFAF7"
    board = Image.new("RGB", (width, height), bg)
    pen = ImageDraw.Draw(board)
    pen.text((margin, 37), "REAWAKENED    /    SEOUL", font=font(60), fill=paper)
    pen.text(
        (margin, 123),
        "EXTERIORS     01 – 30      /      LOD 0      /      TRIANGLES",
        font=font(24, "SansMono"),
        fill="#ADBFCA",
    )
    colors = ["#B0442E", "#2D7562", "#315C90", "#815125"]
    for i, (category, color) in enumerate(zip(CATEGORIES, colors)):
        x = width - margin - (4 - i) * 229
        pen.rectangle([x, 122, x + 18, 140], fill=color)
        pen.text((x + 29, 119), category.upper(), font=small, fill=paper)
    for i, row in enumerate(rows):
        x, y = margin + i % 5 * (cell + gutter), 184 + i // 5 * (cell + 68 + gutter)
        im = Image.open(ROOT / row["preview"])
        assert im.size == (900, 900)
        board.paste(im.resize((cell, cell), Image.Resampling.LANCZOS), (x, y))
        y += cell
        pen.rectangle([x, y, x + cell - 1, y + 67], fill=paper)
        pen.rectangle([x, y, x + 6, y + 67], fill=colors[list(CATEGORIES).index(row["category"])])
        pen.text((x + 19, y + 22), row["id"], font=mono, fill=colors[list(CATEGORIES).index(row["category"])])
        pen.text((x + 85, y + 18), row["name"], font=title, fill=bg)
        pen.text(
            (x + cell - 15, y + 23),
            f"{row['lods'][0]['triangles']:,}",
            font=mono,
            fill="#495860",
            anchor="ra",
        )
    pen.text(
        (margin, height - 52), "30 MODELS    /    90 FBX    /    BLENDER CYCLES", font=mono, fill="#ADBFCA"
    )
    pen.text(
        (width - margin, height - 52),
        "INDIVIDUALLY FRAMED   •   1 STUD = 0.28 M",
        font=mono,
        fill="#ADBFCA",
        anchor="ra",
    )
    board.save(ROOT / "previews" / "seoul-01.jpg", quality=92, subsampling=0, optimize=True)


if __name__ == "__main__":
    sheet(index())
