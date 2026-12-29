# Essence stones

[Blender source](Blender/EssenceStones.blend) · [Shared atlas](Textures/Essence.png) · [Front](Previews/Front.png) · [Side](Previews/Side.png) · [Back](Previews/Back.png) · [Three-quarter](Previews/ThreeQuarter.png) · [Comparison](Previews/Comparison.png)

![Four white essence stones with red inlays, rendered from the exported meshes](Previews/Front.png)

Each FBX contains one closed, triangulated mesh with a centered pivot. The four stones use one opaque pearl material. The red inlays, narrow rims and ridge highlights are painted into the same 256 × 256 RGB atlas. The reference shows the front only. The reverse has shallower facets and no marks.

| Model | Triangles | Limit | Red dots | Width × height × depth in studs |
| --- | ---: | ---: | ---: | --- |
| [Elongated diamond](FBX/Essence_Simple.fbx) | 24 | 50 | 1 | 1.108 × 1.110 × 0.258 |
| [Notched blade](FBX/Essence_Notched.fbx) | 96 | 100 | 3 | 1.115 × 1.115 × 0.223 |
| [Angular stone](FBX/Essence_Angular.fbx) | 200 | 200 | 9 | 1.104 × 1.108 × 0.267 |
| [Eight-pointed star](FBX/Essence_Star.fbx) | 288 | 300 | 15 | 1.328 × 1.322 × 0.285 |

## Roblox Studio

1. Keep the FBX and Textures directories together. Import the desired FBX with Y up, keeping the supplied normals and UVs. The working scale is 0.28 metres per stud. The table gives the intended size, using 200 reference pixels per stud. Scale uniformly if a different inventory or world size is needed.
2. Upload Essence.png once and reuse its image ID in each MeshPart's TextureID. Use a white part color, SmoothPlastic, zero transparency and zero reflectance. The single color map requires no extra maps or effects.
3. In Blender the marked face points toward −Y with Z up. The FBX uses +Z toward the viewer with Y up. The UV islands deliberately share repeated blade surfaces and the unmarked reverse swatch. Keep these overlaps when editing.

## Reference review

The [comparison sheet](Previews/Comparison.png) pairs a separate manual silhouette trace of the supplied Solo Leveling frame with each front render. The original screenshot is not bundled. Open [Compare.html](Previews/Compare.html) locally with Comparison.png beside it. Drop or paste the full 998 × 686 screenshot to replace the traces with aligned crops. Print the comparison to save a copy. All processing stays in the browser.

Blender 4.3.2 reimport checks cover face counts, winding, closed geometry, vertices, custom normal presence, UV coordinates and texture resolution. The previews use these reimported FBXs. Measured against the manual traces, front mask intersection over union was 98.6–99.2% and the largest red center offset was 0.35 reference pixels. These figures measure agreement with the traces. They do not measure pixel differences from the original screenshot. Roblox Studio import was not tested.

## Rebuild

Run from this folder in a **clean working copy**. The commands regenerate the assets and preview sheets. They use Blender 4.3, Python 3 with NumPy, Pillow and SciPy, and the Open Sans and DejaVu Sans Mono fonts at the Linux paths in Source/plates.py.

```sh
work=$(mktemp -d)
python3 Source/design.py "$work/input.json"
blender -b --factory-startup --python-exit-code 1 --python Source/build.py -- "$work" 840
python3 -B Source/plates.py "$work"
```
