# REAWAKENED · E-rank starter equipment

[Equipment source](Source/Starter.blend) · [R6 fit scene](Source/R6-Fit.blend) · [Studio imports](StudioUV/) · [Standalone GLBs](GLB/) · [Node and texture manifest](Roblox.json) · [Triangle and reuse report](Optimization.md)

![All six classes with three equipment sets each](Showcase.jpg)

The plates frame each item separately. For relative size, use the [fixed-scale R6 sheet](R6.jpg). All 18 sets are original geometry. Hands, shield grips, hardware and animated pieces are included in the reported set totals.

## Roblox Studio

1. Import the chosen **StudioUV** GLB with hierarchy intact. It has the same indexed triangles, UVs, tangents and pivots as the corresponding standalone file. StudioUV deliberately has no images or material. Use **GLB** instead for a self-contained preview in a PBR viewer.
2. Use **0.28 metres per stud**. Check the longest axis against the manifest before rescaling. The longsword measures 4.431 studs from pommel to tip. A model already at the listed size needs no further conversion.
3. Upload the four maps below once for the experience. Record their published IDs on one SurfaceAppearance template named Forge256. Copy that template to each visual MeshPart. Use white tint, clear TextureID and keep backface culling enabled. Keep the visual meshes massless and noncolliding on a character.
4. Join each independently mounted part to the limb in its manifest entry. Use a separate joint for each moving piece. The layout positions of paired pieces are for inspection only.

| Template property | File | Encoding |
|---|---|---|
| ColorMap | [Forge256_Color](Textures/Forge256_Color.png) | sRGB |
| NormalMap | [Forge256_Normal](Textures/Forge256_Normal.png) | Linear tangent space, +Y |
| RoughnessMap | [Forge256_Roughness](Textures/Forge256_Roughness.png) | Linear grayscale |
| MetalnessMap | [Forge256_Metalness](Textures/Forge256_Metalness.png) | Linear grayscale |

The fifth image, Forge256_ORM, is the offline packed equivalent for Blender and glTF. It uses constant white in red, roughness in green and metalness in blue. The PNGs are shared across the pack. No asset IDs are preassigned.

## R6 alignment

![StudioUV meshes reimported and mounted on 18 five-stud-tall block rigs](R6.jpg)

The rig uses a 2 × 2 × 1 torso, 2 × 1 × 1 head and 1 × 2 × 1 limbs. The Blender fit file reimports every StudioUV GLB, converts its local coordinates back to the Roblox axes and places the nodes from Roblox.json. The mannequin bodies are reference meshes only. Each equipment node is parented to its limb or primary piece. The build checks the imported triangle totals, origins and resulting attachment offsets. These are static checks in Blender. Studio's importer, gameplay animation and device performance still need testing in the target experience.

- **Coordinates** are in studs, with Y up. GLB presentation faces +Z. The R6 torso looks down −Z. Each mount includes this orientation change. Use the row-major rotation directly without adding another turn.
- **Mounts** use limb-local transforms. A right-hand weapon generally originates at the palm on the bottom of Right Arm. The shield origin sits on the rear bar. The crossbow rotates into a forward firing pose. The lantern hangs by its bail. The grimoire pivots at the spine. The rigid string nodes allow replacement with a deforming string during a draw.
- **Moving parts** without a mount use pivotStuds relative to the set origin. The lantern core, book cover, pendant drop, strings, cams, bolt and trigger have separate origins. The pack supplies attachment geometry and neutral poses. It contains no gameplay controller or spell effects.
- **Wearables** use the lower arm for the gauntlets and bracelet, and the torso for the pendant. Standard R6 has no fingers. The 21 mm bore mana ring sits partially inset on the lower arm face to show the stone at physical scale. Use a finger attachment on a custom hand.
- **Clearance** is measured at the inner cuff cross-section against the square arm. The manifest records the smallest corner clearance for each cuff and the approximate grip radius for handled pieces. The angled arm poses provide shoulder and torso clearance. Pose angles are degrees about X and Z, applied as Rz × Rx around a shoulder half a stud above the arm centre.

For a MeshPart whose origin Studio reset to its bounding-box centre, recover the author pivot using the following Luau fragment. It assumes the mesh keeps its exported axes and size. Resolve `spec` from `manifest.sets[setId].nodes[meshPart.Name]` and `limb` from the R6 character. Skip the PivotOffset assignment if the importer already preserves the pivot.

```luau
local mount = spec.mount
local r = mount.rotationRows
local p = mount.localStuds
local offset = CFrame.new(p[1], p[2], p[3],
    r[1][1], r[1][2], r[1][3],
    r[2][1], r[2][2], r[2][3],
    r[3][1], r[3][2], r[3][3])
meshPart.PivotOffset = CFrame.new(table.unpack(spec.centerToPivotStuds))
meshPart:PivotTo(limb.CFrame * offset)
-- For a Motor6D use Part0 = limb, Part1 = meshPart,
-- C0 = offset and C1 = meshPart.PivotOffset.
```

## Editing and rebuilding

In Blender 4.3, open Starter.blend and isolate the desired collection. Each assembly has a named empty and editable meshes with a non-destructive n-gon triangulation modifier. Packed images keep the file portable. R6-Fit.blend is a separate import check. Editing the primary file does not update the rig scene automatically.

Run the following from this directory on Linux. The build uses Python 3.12, NumPy, SciPy, Pillow, Blender 4.3.2, oidn 0.2.1 and the URW Base35 fonts. Rebuilding replaces the generated files, including Blender edits. Save manual variants separately. The atlas recipes read the existing library three directories up under materials/props. Temporary geometry and transparent renders use /tmp.

```sh
python Build/atlas.py
python Build/forge.py
blender -b -t 2 --python-exit-code 1 -P Build/studio.py
python Build/verify.py
blender -b -t 2 --python-exit-code 1 -P Build/fit.py
python Build/plates.py
python Build/fitplate.py
```

The verifier rebuilds StudioUV, Roblox.json and Optimization.md and compares the binary geometry across both export paths. Use `python Build/count.py` to check proposed geometry budgets before rendering.
