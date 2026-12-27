# REAWAKENED / Convenience stores

Three Korean storefronts for the [Seoul building set](../../assets/buildings/README.md). Each GLB is self-contained. The editable Blender sources read shared files from this checkout. All three brands are fictional.

| 골목단짝 • Corner | 새벽별 • 24-hour | 도시한입 • Urban |
|---|---|---|
| [![Brick corner shop](Previews/CS01_Corner_Exterior.png)](Previews/CS01_Corner_Exterior.png) | [![Store with canopy](Previews/CS02_24Hour_Exterior.png)](Previews/CS02_24Hour_Exterior.png) | [![Seongsu building](Previews/CS03_Urban_Exterior.png)](Previews/CS03_Urban_Exterior.png) |
| [![Corner interior](Previews/CS01_Corner_Interior.png)](Previews/CS01_Corner_Interior.png) | [![24-hour interior](Previews/CS02_24Hour_Interior.png)](Previews/CS02_24Hour_Interior.png) | [![Urban interior](Previews/CS03_Urban_Interior.png)](Previews/CS03_Urban_Interior.png) |
| [GLB](CS01_Corner.glb) · [Blender](CS01_Corner.blend) · [Maps](CS01_Corner.json) | [GLB](CS02_24Hour.glb) · [Blender](CS02_24Hour.blend) · [Maps](CS02_24Hour.json) | [GLB](CS03_Urban.glb) · [Blender](CS03_Urban.blend) · [Maps](CS03_Urban.json) |

[24-hour at dusk](Previews/CS02_24Hour_Dusk.png) · [Ramen station](Previews/CS02_24Hour_Ramen.png) · [Urban checkout](Previews/CS03_Urban_Checkout.png) · [Terrace](Previews/CS03_Urban_Terrace.png)

## Placement

| Store | Parcel in m | Full width × depth × height in m | Triangles placed | Largest primitive | Unique meshes / nodes | Material sections placed |
|---|---|---|---:|---:|---:|---:|
| CS01 | 7.6 × 6.6 | 8.808 × 8.902 × 5.089 | 12,736 | 1,238 | 36 / 45 | 71 |
| CS02 | 11.6 × 8.6 | 12.808 × 10.902 × 5.089 | 24,118 | 1,202 | 51 / 78 | 126 |
| CS03 | 15 × 11 | 16.208 × 14.641 × 19.470 | 38,054 | 1,866 | 64 / 111 | 176 |

Use metres, 1 stud = 0.28 m. The file origin sits at ground level in the parcel center. In Blender the street faces −Y with Z up. In glTF the street faces +Z with Y up. Allow extra pavement for the projecting signs, furniture, awnings and terrace. CS03 replaces the ground floor of [MX03 Seongsu](../../assets/buildings/mixed-use/MX03_Seongsu/) and retains its original upper massing, terrace, glazing, roof and services. Its upper floors, side lobby and rear utility entrances are exterior details.

### Roblox Studio

- Import one GLB as a model, preserve hierarchy and file pivot, and check the bounds above. Anchor static parts. Use simple collision boxes for floors, exterior walls, counters and aisles. Keep thin signs, stock, trim and glazing out of collision. A single hull around the building will block the entrance.
- The GLB batches fixed architecture by finish under `Shell_*`. The Blender files retain the original linked architectural modules. Move a whole `Gondola`, `WallDisplay` or `ColdCase` to reposition its stock. Move the matching `CoolerDoor` with its case. Checkout, POS, small merchandise trays, appliances, cups and furniture have individual origins. Repeated packages are integrated into the display meshes to avoid per-product objects.
- Group each door's imported finish pieces under its original pivot. CS01 has two outward-swinging leaves at the jambs (west −96°, east +96°). CS02 and CS03 slide on X by ±0.974 m and ±1.068 m respectively, west negative. Cooler leaves pivot −95° about local up. The GLB extras store `swing_degrees` or `travel_x_m` where applicable. Doors ship closed. Bind interactions, animations, collision and lighting in Studio.
- The previews use Cycles lighting and an offline ground plane. Use local lights for the ceiling fixtures and canopy. Check emissive signage and set double-sided rendering on thin glazing and foliage. If the importer drops the alpha factor, set `ShopGlass` to 0.845 transparency. The upstairs rain-marked glass remains opaque.
- Use instancing, streaming and device profiling when placing multiple interiors. The section counts describe glTF primitives across placed nodes. They do not measure engine draw calls or frame time.

## Texture library

The companion JSON files list paths relative to this directory. Each finish has a base color, then normal and ORM where present, and an sRGB tint to apply once. For Roblox SurfaceAppearance use shared asset IDs and the standalone roughness and metalness paths under `roblox` in the [city](../../assets/materials/city/manifest.json) and [props](../../assets/materials/props/manifest.json) manifests. Resolve those paths from their own library folder. Keep null slots empty. The GLBs use the original packed maps with AO in R, roughness in G and metalness in B.

Library surfaces follow the building generator's metres-per-repeat values. Tileable UVs extend outside 0–1. Unit details such as fan guards use one fitted image. The library maps are 256² except the existing 512² fine-wire fan guard. Only two new PNGs are shared across all three stores.

- [Merchandise](Textures/Merchandise.png) fits 32 original package fronts, price tickets, equipment displays and fixture swatches in 512². Each package has a 64 × 96 cell.
- [StoreGraphics](Textures/StoreGraphics.png) uses 512² to keep Hangul readable on three light boxes, secondary signs, posters, address and department panels.

## Rebuild and audit

Run from this folder with Blender 4.3.2, fontTools accessible to Blender, Python 3.11+ and Pillow. The artwork uses Noto Sans CJK KR Bold (OFL 1.1) at index 1 of the Bold TTC. Set `SEOUL_FONT` to override the system path. The optional repository denoising step uses NumPy and oidn 0.2.1.

```sh
# Read-only audit
blender -b --factory-startup --python-exit-code 1 -P Source/verify.py

# Rebuild outputs. Back up hand edits first.
python Source/printwork.py
blender -b --factory-startup --python-exit-code 1 -P Source/build.py
python ../../assets/models/city/vehicles-v1/Build/denoise.py Previews/*.png
```

Append `-- 2` to the build command for CS02 alone. Use `NO_RENDER=1` to skip renders or `PREVIEW_ONLY=1` to skip asset writes. The generator imports the repository's original building tools and generates each scene in memory. The audit compares embedded PNGs byte for byte, checks UV and triangle areas and verifies the reimported GLB against the Blender source in both directions within 0.1 mm. A 4 cm grid tests routes from the open storefront to both sides of every gondola and the service fixtures using a 72 cm square footprint, 1.8 m high. These offline checks leave Studio collision, gameplay and target-device performance to in-engine testing.
