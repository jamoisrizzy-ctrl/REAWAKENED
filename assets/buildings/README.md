# REAWAKENED / Seoul exteriors 01

[Asset manifest](manifest.json) · [Triangle counts and dimensions](counts.csv) · [Full contact sheet](previews/seoul-01.jpg)

![Thirty individually framed renders of the building exports](previews/seoul-01.jpg)

Thirty original contemporary Seoul street types, named for the districts that informed their design. The footprints are fictional. All four sides and the roof are modeled. Glazing is opaque and there are no interiors.

| Folder | IDs | Design cues |
| --- | --- | --- |
| [Mixed-use](mixed-use/) | MX01–10 | Neighborhood shops, clipped corners, Hangul blade signs, retractable awnings, exterior condensers and terrace setbacks |
| [Residential](residential/) | RS01–08 | Brick villas, open piloti parking, security bars, enclosed verandas, numbered apartment blocks and loft roofs |
| [Office](office/) | OF01–06 | Rounded and faceted curtain walls, podiums, brise-soleil, projecting stair towers and rooftop plant |
| [Industrial](industrial/) | IN01–06 | Sawtooth glazing, twin gables, raised roof monitors, cold storage, loading shutters and exhaust stacks |

## Import into Roblox Studio

1. Choose a single `*_LOD0.fbx` in the 3D Importer. Import as a model, preserve the file pivot and keep the mesh hierarchy. Keep the mesh parts anchored for static placement. Use meters at 1× scale. The FBX declares 100 cm per unit. Confirm the resulting extents against [counts.csv](counts.csv) before placing copies. One stud is 0.28 m.
2. The pivot is at **ground level in the center of the original parcel**. Canopies, risers, cores and balconies can extend past the parcel. The FBX uses +Y up and the street faces +Z. Blender uses +Z up and a street facing −Y. Keep the same model pivot across levels, even when bounds differ. For example, an omitted antenna reduces the distant model's height.
3. Use one MeshPart per finish. The part name is the key in the manifest's `materials` dictionary. Reuse the files from [city](../materials/city/) and [props](../materials/props/) via shared Roblox asset IDs. For each part set SurfaceAppearance ColorMap, NormalMap, RoughnessMap and MetalnessMap from `maps` in that order. Leave null slots unset. Apply the hex `tint` once on SurfaceAppearance.Color with the underlying part white. Clear any redundant imported TextureID. The FBX references external textures. Importer support for PBR channels and tints varies.
4. Keep UVs unwrapped beyond 0–1. Fins, glass, brick courses and cladding use the library repeats. Single unit faces such as fan guards, panels and steel doors fit their designated tile. No image is embedded or generated for a single tenant. The sign letters are geometry.
5. Choose one level per placement. LOD1 drops lettering and fine hardware. LOD2 prioritizes massing, openings and roof profiles with consolidated finishes. These are explicit alternative files. Studio does not switch these filenames automatically. Use your own streaming or distance logic if swapping them. Profile before setting distances. For collision, use simple separate blockers that leave parking bays and overhangs clear. Thin facade pieces and signs are visual surfaces.

## Files and verification

Each model directory contains an editable compressed Blender file, three triangulated FBX files and an `asset.json` record. The source retains linked window, mechanical and facade meshes. In Blender, use Material Preview for the full PBR maps. Export flattens the instances by finish to limit the part count. The meshes are exterior shells with open-backed trim and intentional intersections at attachments. They are not watertight solids.

Paths in the index and individual records resolve from `assets/buildings/`. The `lods` array is ordered from 0 to 2. Each record lists the SHA-256, triangle counts by MeshPart, Blender-space bounds in meters, and width, depth and height in studs. The PNGs are 900 × 900 Cycles renders of the LOD0 FBX reimports, with the library shader connections restored and an offline shadow plane. The sheet frames each asset independently.

Run from this directory with Blender 4.3.2 and Python 3.11+.

```sh
# Read-only audit of all files in the manifest
blender -b --factory-startup --python-exit-code 1 -P source/verify.py

# Optional example rebuild of one model and the catalog
blender -b --factory-startup --python-exit-code 1 -P source/generate.py -- MX01
python source/catalog.py
```

Omit `-- MX01` to regenerate all model outputs. Back up manual edits first. The generator reads both material manifests and their existing maps. It uses fontTools in Blender's Python and Noto Sans CJK KR Bold (index 1 in the Noto Sans CJK Bold collection, SIL OFL 1.1) for original shop names and building numbers. Set `SEOUL_FONT` to the TTC path if needed. The catalog uses Pillow and DejaVu Sans/Mono. No font files are bundled.

The generator imports every FBX back into Blender and checks triangles, UV area, finish names and ground level. The independent audit reads the raw FBX data, checks units, identity transforms, finite coordinates, bounds, UVs, per-part triangles, image paths and hashes, then opens each source, checks linked copies and matches its vertices to the detailed export within 0.1 mm. Roblox Studio import, lighting, collision and target-device frame times still need in-engine review.
