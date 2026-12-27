# REAWAKENED / Street Pack V1

[Offline model browser](index.html) · [Contact sheet](previews/catalog.jpg) · [Material usage](manifest.json) · [Dimensions and counts](counts.csv) · [Example layout](Intersection.blend)

![Street modules assembled in Blender with the repository's Seoul storefronts](previews/intersection.png)

45 independently placeable models, 11,113 triangles for one of each. The most detailed model is the utility pole at 1,074 triangles. 24 models use one material, 17 use two, and four use three. These are geometry and material counts. Draw calls and memory usage depend on the engine and placements.

Extract the entire tree together. Open `index.html` locally to browse by category and retrieve individual GLBs, source files and renders. The GLBs are self-contained. The editable Blender files use relative references to shared PNGs under `assets/materials` and `street-v1/textures`. Use Material Preview for full shading. The example scene uses linked mesh copies. Existing mixed-use buildings appear only in the context render. They remain in the separate building library.

## Placement

All dimensions are meters. Blender uses +Z up. A prop faces −Y, which becomes +Z in the Y-up GLBs. The origin is the placement pivot. Keep the file pivot even on asymmetrical models. The manifest includes Blender-space bounds and XYZ sizes in studs. Rotations below are about Blender Z.

| Range | Components | Connection |
| --- | --- | --- |
| RD01–08 | Two local lengths, alley, boulevard, taper, T, four-way, quarter turn | Drive along Y. Road surface at Z = 0, base at −0.14 m. Local width 8 m, alley 4 m, boulevard 16 m. |
| SW01–07 | Full and half walks, dropped curb, tactile edge, junction fillet, two curved walks | 2 m wide with the curb at Y = −1 m. Place at the road datum. Top at 0.15 m. |
| MK01–10 | Centerline, edge, lane dashes, crosswalk, stop bar, through and left arrows, advance diamond, curved centerline, 30 | Flat removable overlays at 6 mm above the road. Place their pivots at Z = 0. Approach from −Y. |
| PR01–08 | Signal gantry, pedestrian signal, lantern, speed and crossing signs, bus flag, shelter and bench | Base pivot. Place on sidewalk top. Shelter projects 0.87 m toward the road. Allow extra waiting space. |
| PR09–17 | Bollard, cone, guardrail, median, hydrant, cabinet, utility pole, sorting bins, planter | Ground pivot. Guardrail repeats every 2.4 m, median every 2 m along X. |
| PR18–20 | Drain, manhole, safety mirror | Drain and manhole sit on the road. Mirror post sits on the sidewalk. |

**Straight block** — Place RD01 at the origin. Place SW01 at (5, 0, 0) rotated +90° and (−5, 0, 0) rotated −90°. Repeat the group every 8 m along Y. For a crossing, swap the sidewalks for SW03 and center MK04 between them. End lane lines before the crosswalk so paint planes never overlap.

**Intersection** — Center RD07 at the origin. Place RD01 at (0, ±10) and (±10, 0), rotating the east and west pieces by 90°. Set SW05 at (6, 6) rotated 180° and duplicate around the origin at 90° intervals. RD06 uses the two northern fillets and ends at Y = −4 on its straight side. SW05 fills the space inside the curved curb. For a bend stack RD08, SW06, SW07 and MK09 on one pivot. The centerline endpoints are (8, 0) and (0, 8).

## Shared finishes

12 existing finishes serve the pack directly. All paved roads use the same asphalt. Every sidewalk uses weathered gray concrete. Dark concrete forms recessed joints on bends. The yellow line is a tint of the same worn white paint used for the other markings. Oak, glazing, tactile warnings, grates, galvanizing, stainless, powder coat, hazard paint and tread plate retain the library repeats. See the material-to-model lists and per-model triangle breakdowns in [manifest.json](manifest.json).

| Additional shared finish | Why it is needed | UVs |
| --- | --- | --- |
| [Street asphalt](textures/street-asphalt/) | The library mineral cap sheet has a raised roof lap. The builder removes that course from the grain, then adds fine aggregate and derives wrapped normals and roughness. | 256², 1.6 m per tile, 160 texels/m. Concrete and painted lines use 1.68 m at 152.38 texels/m. |
| [Seoul wayfinding](textures/seoul-wayfinding/) | One opaque atlas combines Korean lettering, lane-side signs, bus information, safety pictograms, indicator lenses and narrow color trims. It reuses chips from the powder coat. Halving it would reduce 15 px romanization to 7.5 px and thin strokes to less than one pixel. | 512². [Rectangles](textures/atlas.json) in left, top, right, bottom pixel order. The same atlas serves 19 props. |

Tiling UVs deliberately extend beyond 0–1. Scale remains fixed per physical material. Sign faces fit individual atlas regions and uniform trim colors occupy padded swatches. UV islands may share texels. This UV channel is for repeating surfaces and decals, not a lightmap. Thin overlay faces are single sided. Attachments intersect their supports. The bus glazing is opaque, the mirror uses brushed metal, and the signals and lights are static. Place utility spans, collision proxies and gameplay scripts separately.

## Roblox Studio

1. Import a GLB with the 3D Importer in meters and preserve its pivot. Check RD01 at approximately 28.571 × 28.571 studs in plan. One stud is 0.28 m. The 0.15 m curb rises about 0.536 studs.
2. Keep static parts anchored. Verify material splits on multi-finish imports. A GLB contains one mesh with a primitive per material. If your importer flattens the materials, separate by material from the Blender source before import, preserving origins.
3. Use the material keys in the manifest. Paths resolve relative to this directory. Each GLB carries identical copies of the shared PNGs it references for portability. Upload each distinct runtime map path once and reuse its ID on every matching MeshPart. There are 46 runtime paths for the entire set. Clear redundant TextureIDs. White part tint works with SurfaceAppearance. Apply each listed tint once, accounting for any imported base color factor.
4. Use `baseColor` for ColorMap in sRGB. Use linear `normal` (+Y), `roughness` and `metalness` for the corresponding maps. Leave null or absent channels empty. Skip `orm` in Studio. Its RGB channels hold ambient occlusion, roughness and metalness for GLB viewers. No per-instance baking is needed.
5. Use simple blockers for travel surfaces. Disable collisions on paint, foliage, thin trim and drain covers. Keep a clear path through the lowered curb. Check thin overlay visibility and mipmaps at distance. The Blender renders and automated checks do not establish Roblox mobile frame time. Test lighting, import scale, collision, memory and frame pacing in Studio and on a target phone.

## Source and audit

Built with Blender 4.3.2 and repository revision `652a1e5`. Run from this directory with Blender and Python 3.11+ with NumPy, Pillow and SciPy. Texture and catalog generation use Noto Sans CJK KR Bold (TTC index 1, SIL OFL 1.1). No font binaries are distributed. The Blender exporter writes indexed glTF triangles directly from mesh loops so embedded maps remain byte-identical to the shared inputs.

Read-only checks

```sh
python source/check.py
blender -b --factory-startup --python-exit-code 1 -P source/check_blender.py
```

Rebuild in the repository after backing up manual edits. Only the context render needs the separate building files. Use `-- PR08` after the build or render script to select a model. A texture change requires a full export.

```sh
python source/textures.py
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b --factory-startup --python-exit-code 1 -P source/render.py
WIDTH=1920 SAMPLES=32 blender -b --factory-startup --python-exit-code 1 -P source/intersection.py
python source/catalog.py
```

The audit checks the GLB structures, embedded PNG identity, file hashes, finite data, positive triangle and UV areas in magnitude, normals, road and walk scale, matching arc vertices, material use and preview readability. The Blender audit opens all sources, checks image dependencies, validates meshes, reimports GLBs and compares vertex positions and triangle counts by finish.
