# REAWAKENED Vehicle Pack V1
## Optimization manifest

**15 vehicles · 30 individual GLBs · 2 levels of detail · 1 shared PBR material**

The reference repository, existing material library and proposed numerical budgets were unavailable in this workspace. The caps below are local design targets. The artists' material set was built from scratch for this pack. Vehicle profiles are original designs based on Korean city traffic, without OEM badges. Plates, fleet numbers, passenger signs and courier identities are illustrative.

## Measured geometry

Triangle counts include every wheel instance at its actual placement. Bounds include mirrors, bumpers and roof equipment. The measurements below come from the game exports. Wheelbase is measured between axle pivots. Every entry is in metres.

| Asset | Type | LOD0 | LOD1 | Saved | L × W × H | Axles |
|---|---|---:|---:|---:|---|---:|
| 01 Haneul | Sedan | 9,030 | 2,550 | 71.8% | 4.83 × 2.16 × 1.50 | 2.720 |
| 02 Seoul Taxi | Sedan | 9,006 | 2,598 | 71.2% | 5.08 × 2.19 × 1.63 | 2.845 |
| 03 Patrol | Sedan | 9,074 | 2,622 | 71.1% | 5.02 × 2.19 × 1.62 | 2.840 |
| 04 Chairman | Sedan | 9,198 | 2,554 | 72.2% | 5.33 × 2.25 × 1.56 | 3.060 |
| 05 Duri | SUV | 8,852 | 2,604 | 70.6% | 4.54 × 2.16 × 1.67 | 2.645 |
| 06 Baekdu | SUV | 9,220 | 2,604 | 71.8% | 4.96 × 2.25 × 1.81 | 2.820 |
| 07 Summit | SUV | 8,790 | 2,604 | 70.4% | 5.16 × 2.31 × 1.88 | 2.948 |
| 08 Ganseon 271 | Bus | 10,470 | 3,034 | 71.0% | 11.31 × 3.08 × 3.39 | 5.320 |
| 09 Jiseon 7212 | Bus | 10,374 | 3,010 | 71.0% | 9.35 × 3.02 × 3.20 | 4.460 |
| 10 Dawn Box | Commercial | 8,634 | 2,292 | 73.5% | 5.29 × 2.23 × 2.67 | 2.677 |
| 11 Bongo Flatbed | Commercial | 9,654 | 2,248 | 76.7% | 5.25 × 2.23 × 1.96 | 2.677 |
| 12 Shuttle | Commercial | 8,244 | 2,528 | 69.3% | 5.43 × 2.33 × 2.01 | 3.275 |
| 13 Parcel Van | Commercial | 8,528 | 2,400 | 71.9% | 5.43 × 2.33 × 2.01 | 3.275 |
| 14 Quick Delivery | Two-wheeler | 4,498 | 1,598 | 64.5% | 2.00 × 0.94 × 1.35 | 1.369 |
| 15 Mirae GT | Two-wheeler | 4,948 | 1,692 | 65.8% | 2.03 × 0.94 × 1.27 | 1.369 |
| **Fleet** | **15** | **128,520** | **36,938** | **71.3%** | | |

### Provisional triangle caps per vehicle

| Family | LOD0 | LOD1 |
|---|---:|---:|
| Sedan | 10,000 | 2,800 |
| SUV | 10,000 | 2,800 |
| Commercial | 10,000 | 2,800 |
| Bus | 12,000 | 3,400 |
| Two-wheeler | 5,500 | 1,900 |

All files fall within these caps. The individual body meshes are smaller than the assembled counts. See Optimization.csv for indexed vertices, instance counts, unique triangles, full precision dimensions and file sizes. Optimization.json also records local part origins, mesh IDs and SHA-256 digests.

### Geometry decisions

- Parametric section lofts define the rooflines, waist, wheel arches and bumpers. Planar glass inserts, badge details, lamps and trim use separate surfaces. This is a modular game mesh with open sheet details and intersecting hard-surface parts. It is unsuitable for solid printing or subdivision without further work.
- Full-detail sources retain separately editable cabin proxies on enclosed vehicles. Glazing is opaque smoked PBR to avoid transparent sorting and interior overdraw. Hidden cabins are excluded from both GLB tiers. The models are designed for exterior views.
- Four-wheel vehicles store one body mesh and one shared wheel mesh with four instances. Two-wheelers store the body plus wheels of different widths. A single material is shared by all nodes. The resulting five or three mesh placements are not a guarantee of draw-call counts in the engine.
- LOD1 keeps the major contours, mirrors, wheel centres, lamp signatures and livery. It reduces wheel segments, bevels, arch subdivisions and trim and omits many seams, fasteners, wipers and narrow strips. These are separate models. No automatic swap or rig is embedded.
- Mesh objects reference indexed positions, split normals, normalized 16-bit UVs and unsigned 16-bit indices. The axis change is a proper rotation from Blender Z-up / −X forward to glTF Y-up / −Z forward. The assembly pivot is at road height on the centreline. Open sheet details use a double-sided material.

## Shared maps

| File | Stored PNG bytes | Role |
|---|---:|---|
| Metro512.png | 108,595 | sRGB base color, decal atlas and trim |
| Metro512_Metalness.png | 523 | Studio metalness extracted from B |
| Metro512_ORM.png | 1,639 | glTF data channels, R = white, G = roughness, B = metallic |
| Metro512_Roughness.png | 1,013 | Studio roughness extracted from G |

All files are 512 × 512. Use the two glTF images **or** the base color and two grayscale Studio channels. There are no per-model maps. Glass, ABS, paint, rubber, cabin fabrics, metal and lenses are distinct editable Blender materials. The exporter maps each color to the centre of a palette cell and uses the corresponding surface data in the ORM. Blender's emissive lens effect becomes a static color in the GLBs.

The palette occupies the lower-right 256 × 80 pixels. Its 32 × 20 cells run left to right and then down in Build/palette.json order. Material values there are sRGB hex, metallic and roughness. Build/uv.json gives the sign and trim rectangles in pixels from the top-left corner. These include repeated plates, service graphics, taxi checks, 271 and 7212 destination boards, lamps' surrounding grille pattern and safety chevrons. The 15 models share a small selection of registration graphics. Use separate dynamic numbers if gameplay needs unique plates.

Each standalone GLB embeds the same **110,234 bytes** of PNG data for portability. All 30 occupy 8,016,452 bytes together before ZIP compression. The optional StudioUV conversion removes the embedded copies and leaves the same texture coordinates. To realize reuse at runtime, assign the shared published maps once across the project. Separate uploads can create different asset IDs even for identical bytes. Two uncompressed 512² RGBA8 maps use 2 MiB before mipmaps, about 2.67 MiB with full mip chains. This is an illustrative memory estimate. GPU compression and engine residency vary.

## Verification and limits

Khronos glTF Validator checked every standalone file. Validation.json records the version and result per path. Blender 4.3.2 reopened the source files and imported all 30 GLBs. A second pass read raw GLB buffers to check map identity, bounds, axle positions, triangle area, index use and the provisional caps. The Game_LOD0 and Game_LOD1 preview pair is rendered from re-imported taxi exports. Other renders use source materials in a neutral studio with denoising. Real-time shading can differ, especially on glass and small markings.

Roblox Studio import, streaming behavior, device performance, physics, collisions and LOD transitions are untested. See STUDIO.md for setup. The assets have no gameplay scripts, active lights or drivable controllers.

