import json
from pathlib import Path
o=json.load(open('Optimization.json'));a=o['assets'];hi=a[:15];lo=a[15:]
f=open('Optimization.md','w')
def emit(s):print(s,file=f)
emit("""# REAWAKENED Vehicle Pack V1
## Optimization manifest

**15 vehicles · 30 individual GLBs · 2 levels of detail · 1 shared PBR material**

The reference repository, existing material library and proposed numerical budgets were unavailable in this workspace. The caps below are local design targets. The artists' material set was built from scratch for this pack. Vehicle profiles are original designs based on Korean city traffic, without OEM badges. Plates, fleet numbers, passenger signs and courier identities are illustrative.

## Measured geometry

Triangle counts include every wheel instance at its actual placement. Bounds include mirrors, bumpers and roof equipment. The measurements below come from the game exports. Wheelbase is measured between axle pivots. Every entry is in metres.

| Asset | Type | LOD0 | LOD1 | Saved | L × W × H | Axles |
|---|---|---:|---:|---:|---|---:|""")
for h,l in zip(hi,lo):
    name=h['id'].replace('_',' ')
    emit(f"| {name} | {h['category']} | {h['triangles']:,} | {l['triangles']:,} | {1-l['triangles']/h['triangles']:.1%} | {h['length_m']:.2f} × {h['width_m']:.2f} × {h['height_m']:.2f} | {h['wheelbase_m']:.3f} |")
t,u=o['fleet_triangles']
emit(f'| **Fleet** | **15** | **{t:,}** | **{u:,}** | **{1-u/t:.1%}** | | |')
emit("""
### Provisional triangle caps per vehicle

| Family | LOD0 | LOD1 |
|---|---:|---:|""")
for typ,b in o['provisional_budgets'].items():emit(f"| {typ} | {b[0]:,} | {b[1]:,} |")
emit("""
All files fall within these caps. The individual body meshes are smaller than the assembled counts. See Optimization.csv for indexed vertices, instance counts, unique triangles, full precision dimensions and file sizes. Optimization.json also records local part origins, mesh IDs and SHA-256 digests.

### Geometry decisions

- Parametric section lofts define the rooflines, waist, wheel arches and bumpers. Planar glass inserts, badge details, lamps and trim use separate surfaces. This is a modular game mesh with open sheet details and intersecting hard-surface parts. It is unsuitable for solid printing or subdivision without further work.
- Full-detail sources retain separately editable cabin proxies on enclosed vehicles. Glazing is opaque smoked PBR to avoid transparent sorting and interior overdraw. Hidden cabins are excluded from both GLB tiers. The models are designed for exterior views.
- Four-wheel vehicles store one body mesh and one shared wheel mesh with four instances. Two-wheelers store the body plus wheels of different widths. A single material is shared by all nodes. The resulting five or three mesh placements are not a guarantee of draw-call counts in the engine.
- LOD1 keeps the major contours, mirrors, wheel centres, lamp signatures and livery. It reduces wheel segments, bevels, arch subdivisions and trim and omits many seams, fasteners, wipers and narrow strips. These are separate models. No automatic swap or rig is embedded.
- Mesh objects reference indexed positions, split normals, normalized 16-bit UVs and unsigned 16-bit indices. The axis change is a proper rotation from Blender Z-up / −X forward to glTF Y-up / −Z forward. The assembly pivot is at road height on the centreline. Open sheet details use a double-sided material.

## Shared maps

| File | Stored PNG bytes | Role |
|---|---:|---|""")
roles={'Metro512':'sRGB base color, decal atlas and trim','Metro512_ORM':'glTF data channels, R = white, G = roughness, B = metallic','Metro512_Roughness':'Studio roughness extracted from G','Metro512_Metalness':'Studio metalness extracted from B'}
for name,info in o['images'].items():emit(f"| {name}.png | {info['bytes']:,} | {roles[name]} |")
tex=sum(o['images'][k]['bytes'] for k in ['Metro512','Metro512_ORM'])
size=sum(row['glb_bytes'] for row in a)
emit(f"""
All files are 512 × 512. Use the two glTF images **or** the base color and two grayscale Studio channels. There are no per-model maps. Glass, ABS, paint, rubber, cabin fabrics, metal and lenses are distinct editable Blender materials. The exporter maps each color to the centre of a palette cell and uses the corresponding surface data in the ORM. Blender's emissive lens effect becomes a static color in the GLBs.

The palette occupies the lower-right 256 × 80 pixels. Its 32 × 20 cells run left to right and then down in Build/palette.json order. Material values there are sRGB hex, metallic and roughness. Build/uv.json gives the sign and trim rectangles in pixels from the top-left corner. These include repeated plates, service graphics, taxi checks, 271 and 7212 destination boards, lamps' surrounding grille pattern and safety chevrons. The 15 models share a small selection of registration graphics. Use separate dynamic numbers if gameplay needs unique plates.

Each standalone GLB embeds the same **{tex:,} bytes** of PNG data for portability. All 30 occupy {size:,} bytes together before ZIP compression. The optional StudioUV conversion removes the embedded copies and leaves the same texture coordinates. To realize reuse at runtime, assign the shared published maps once across the project. Separate uploads can create different asset IDs even for identical bytes. Two uncompressed 512² RGBA8 maps use 2 MiB before mipmaps, about 2.67 MiB with full mip chains. This is an illustrative memory estimate. GPU compression and engine residency vary.

## Verification and limits

Khronos glTF Validator checked every standalone file. Validation.json records the version and result per path. Blender 4.3.2 reopened the source files and imported all 30 GLBs. A second pass read raw GLB buffers to check map identity, bounds, axle positions, triangle area, index use and the provisional caps. The Game_LOD0 and Game_LOD1 preview pair is rendered from re-imported taxi exports. Other renders use source materials in a neutral studio with denoising. Real-time shading can differ, especially on glass and small markings.

Roblox Studio import, streaming behavior, device performance, physics, collisions and LOD transitions are untested. See STUDIO.md for setup. The assets have no gameplay scripts, active lights or drivable controllers.
""")
