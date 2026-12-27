# REAWAKENED Vehicle Pack V1

[Blender sources](Source/) · [GLBs](GLB/) · [Roblox Studio setup](STUDIO.md) · [Optimization manifest](Optimization.md)

![Vehicle lineup and triangle counts](Fleet.jpg)

All 15 models have two levels of detail. Use [StudioUV](StudioUV/) for imports without embedded images. Assign the [shared maps](Textures/) once across the fleet.

| Folder | Contents |
|---|---|
| Source | Editable Blender 4.3.2 fleet files for LOD0 and LOD1, plus Metro_Materials.blend |
| GLB | Self-contained game exports by detail level, with one shared PBR material definition |
| Textures | A 512² color and marking atlas, the packed glTF surface map and two Studio grayscale extracts |
| Previews | 15 full-detail model views, four rear views and two re-imported GLB renders |
| Build | Geometry, atlas, render, export and verification scripts |
| Optimization.md | Triangle budgets, measurements, design decisions and limitations |
| Optimization.csv / .json | Per-asset data, with node origins and checksums in JSON |
| STUDIO.md | Roblox scale, texture reuse, pivots and placement |
| Validation.json | Khronos validator results for the 30 GLBs |

## Editing

Open **Source/REAWAKENED_V1_LOD0.blend**. The first scene uses collection instances to show the fleet. Use the scene menu to enter an individual model at the world origin. Press Home over the viewport to frame it. Use Material Preview for the atlas and painted finishes. Overlays start off for the overview. Toggle them with Shift+Alt+Z in a default keymap. Each source collection is marked as an asset.

Move the vehicle root to position the complete model. Wheels use linked geometry where sizes match. Rotate about the axle to animate. Make an individual wheel single-user before changing its mesh independently. The separate LOD1 file has matching roots and wheel centres. Use File → Append → Metro_Materials.blend → Material to bring finishes into another Blender project. The Game PBR material expects the optimized GLB's palette UVs.

The GLBs are ready for individual import. For a standard editable export from Blender, select the individual scene's vehicle hierarchy, optionally omit Cabin, and export selected objects to glTF Binary. This preserves the original material slots. To preserve the single-material optimization after geometry edits, use the supplied export code with the established object conventions. The exporter reads root-local body vertices and wheel translations, so apply transforms to edited body meshes and preserve the existing wheel rotations. The generator rebuilds from code and does not collect hand edits from saved files.

## Rebuilding a copy

These commands assume a shell in the pack root and a separate working copy. They overwrite generated outputs. Blender 4.3.2 includes the scripting dependencies. No third-party add-ons are needed. Build scripts use the standard Blender studio environment for rendering only. Pillow, NumPy and the Noto Sans CJK collection are needed when rebuilding maps and auditing with external Python. All packed PNGs are already present.

```sh
# Regenerate colors and atlas only if changing the palette or graphics
PAL=1 blender -b --python-exit-code 1 -P Build/main.py
python Build/atlas.py

# Recreate the fleet and shader library
PACKAGE=0 blender -b --python-exit-code 1 -P Build/main.py
PACKAGE=1 blender -b --python-exit-code 1 -P Build/main.py
blender -b --python-exit-code 1 -P Build/materials.py

# Check the generated binaries with Blender, then Khronos gltf-validator via Node
blender -b --python-exit-code 1 -P Build/check_blender.py
node Build/validate.cjs
python Build/audit.py
python Build/report.py
```

The validation command requires the npm package gltf-validator. For the optional texture-free Studio copies run `python Build/studio_copies.py`. Use that version when assigning the shared images by hand.

To render a subset, use zero-based model indices. For example, `TEST=0,4,7 RES=1120 SAMPLES=13 blender -b -P Build/main.py`. Add `REAR=1` for rear views or `L=1` for the lower detail tier. Build/roundtrip.py renders the taxi from each GLB. Preview postprocessing used the optional Python oidn 0.2.1 wrapper and Build/denoise.py. That script takes explicit PNG paths and writes the denoised results in place. Build/sheet.py composes the lineup from the front renders using Open Sans, Noto Sans CJK and DejaVu Sans Mono. Font paths and Blender studio light locations may vary by system.

The package uses original, fictionalized traffic models and a locally created material set. Refer to Optimization.md for provisional budget assumptions. These are exterior art assets. Drivability and device testing are outside the delivered models.
