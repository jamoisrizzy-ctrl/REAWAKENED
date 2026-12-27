# Seoul building props

[Manifest and import paths](manifest.json) · [10×10 repeats](previews/) · [City specification](../../../docs/city-materials.md)

![Thirty-two Seoul building prop finishes under the same offline lighting, labeled by number, material, category and physical repeat width](previews/prop-materials.png)

## Roblox Studio

1. Use the **roblox** object for each material in the manifest. Upload each distinct path once and reuse its asset ID. Give uploads the slug and channel as their display name to distinguish repeated filenames.
2. For tiled parts, create a MaterialVariant in MaterialService. Set BaseMaterial and StudsPerTile from the record, use regular tiling and match the part's Material and MaterialVariant. Keep panel joints, louvers and channels aligned.
3. For UV-mapped MeshParts, use SurfaceAppearance. Set the repeat count in the mesh UVs to face length in studs divided by studsPerTile, independently along U and V. One stud is 0.28 m. Keep pipe axes along V, glass reeds vertical and shutter courses horizontal.
4. Start with white tint and zero part transparency. Use part Color with variants or SurfaceAppearance.Color on a mesh. The optionalTints hex values are color multipliers. Tint frames, pipes and sign boxes before making more images.

| Property | Key in roblox | Input |
| --- | --- | --- |
| ColorMap | baseColor | Opaque RGB, sRGB |
| NormalMap | normal | Linear RGB, tangent +Y (OpenGL). Keep green as exported. |
| RoughnessMap | roughness | Linear grayscale, white is rough |
| MetalnessMap | metalness | Linear grayscale, white is metallic. Leave unset for null. |

**106 unique runtime images** cover 32 materials. There are 31 color, 31 normal, 30 roughness and 14 metalness images. The three plate-glass finishes share roughness. Reeded glass also borrows the flat glass color and wired glass borrows its normal. Stainless, tread and foil use a single white metal mask. Sixteen dielectric surfaces need no metal upload. The sole 512×512 material is the fan guard, whose 3.3 mm wires would occupy only 1.5 texels at 256. The other 31 materials use 256×256.

The offline `maps` object gives each folder a complete basecolor, normal and packed ORM. ORM red is ambient occlusion, green is roughness and blue is metalness. Only the split channels in `roblox/` are needed alongside color and normal in Studio. Skip the atlas, packed ORM, duplicate offline files and previews.

## Placement

- Keep using the [city pack](../city/) for galvanizing, corrugated siding, dark cladding, roof concrete and walls. Use jade polyurethane on the weatherproof topcoat and mineral cap sheet on secondary roofs.
- Use one fan tile per unit, one utility panel per access door and one water tank cassette per meter. These are static relief surfaces. Model exposed edges, working blades, handles and close-up openings separately. Mesh, vents and grates have opaque dark backing.
- Glazing represents dark interiors at street distance. For a visible interior, give the window a separate transparent pane. Signs are unlit and unlettered so one face can serve multiple storefronts. Add Hangul, pictograms and night lighting separately.
- Change UV offsets between independent props. Keep grain and drainage direction consistent. Short modular repeats such as pipe couplings and control panels should occupy their designated faces.

## Repeat index

| ID | Surface | Width (mm) | Studs per tile | Base color |
| ---: | --- | ---: | ---: | --- |
| 01 | [Rain marked glass](rain-marked-glass/) | 840 | 3.0 | [10×10](previews/rain-marked-glass-10x10.png) |
| 02 | [Reeded glass](reeded-glass/) | 192 | 0.6857 | [10×10](previews/reeded-glass-10x10.png) |
| 03 | [Wired safety glass](wired-safety-glass/) | 160 | 0.5714 | [10×10](previews/wired-safety-glass-10x10.png) |
| 04 | [Pressed glass block](pressed-glass-block/) | 400 | 1.4286 | [10×10](previews/pressed-glass-block-10x10.png) |
| 05 | [Brushed stainless](brushed-stainless/) | 420 | 1.5 | [10×10](previews/brushed-stainless-10x10.png) |
| 06 | [Patinated copper](patinated-copper/) | 448 | 1.6 | [10×10](previews/patinated-copper-10x10.png) |
| 07 | [Chipped powder coat](chipped-powder-coat/) | 560 | 2.0 | [10×10](previews/chipped-powder-coat-10x10.png) |
| 08 | [Raised tread plate](raised-tread-plate/) | 280 | 1.0 | [10×10](previews/raised-tread-plate-10x10.png) |
| 09 | [Oak batten door](oak-batten-door/) | 480 | 1.7143 | [10×10](previews/oak-batten-door-10x10.png) |
| 10 | [Pressed steel door](pressed-steel-door/) | 900 | 3.2143 | [10×10](previews/pressed-steel-door-10x10.png) |
| 11 | [Scuffed kick plate](scuffed-kick-plate/) | 320 | 1.1429 | [10×10](previews/scuffed-kick-plate-10x10.png) |
| 12 | [Interlocking shutter](interlocking-shutter/) | 512 | 1.8286 | [10×10](previews/interlocking-shutter-10x10.png) |
| 13 | [Perforated shutter](perforated-shutter/) | 512 | 1.8286 | [10×10](previews/perforated-shutter-10x10.png) |
| 14 | [Condenser fan guard](condenser-fan-guard/) | 560 | 2.0 | [10×10](previews/condenser-fan-guard-10x10.png) |
| 15 | [Aluminium coil fins](aluminium-coil-fins/) | 128 | 0.4571 | [10×10](previews/aluminium-coil-fins-10x10.png) |
| 16 | [Louvered AC casing](louvered-ac-casing/) | 320 | 1.1429 | [10×10](previews/louvered-ac-casing-10x10.png) |
| 17 | [Utility access panel](utility-access-panel/) | 420 | 1.5 | [10×10](previews/utility-access-panel-10x10.png) |
| 18 | [Slotted cable tray](slotted-cable-tray/) | 192 | 0.6857 | [10×10](previews/slotted-cable-tray-10x10.png) |
| 19 | [Hazard stripe paint](hazard-stripe-paint/) | 424 | 1.5143 | [10×10](previews/hazard-stripe-paint-10x10.png) |
| 20 | [Jade polyurethane](jade-polyurethane/) | 1120 | 4.0 | [10×10](previews/jade-polyurethane-10x10.png) |
| 21 | [Mineral cap sheet](mineral-cap-sheet/) | 900 | 3.2143 | [10×10](previews/mineral-cap-sheet-10x10.png) |
| 22 | [Water tank cassette](water-tank-cassette/) | 1000 | 3.5714 | [10×10](previews/water-tank-cassette-10x10.png) |
| 23 | [PVC socket pipe](pvc-socket-pipe/) | 320 | 1.1429 | [10×10](previews/pvc-socket-pipe-10x10.png) |
| 24 | [Foil spiral jacket](foil-spiral-jacket/) | 224 | 0.8 | [10×10](previews/foil-spiral-jacket-10x10.png) |
| 25 | [Flexible conduit](flexible-conduit/) | 80 | 0.2857 | [10×10](previews/flexible-conduit-10x10.png) |
| 26 | [Opal acrylic](opal-acrylic/) | 700 | 2.5 | [10×10](previews/opal-acrylic-10x10.png) |
| 27 | [LED sign matrix](led-sign-matrix/) | 160 | 0.5714 | [10×10](previews/led-sign-matrix-10x10.png) |
| 28 | [Woven sign vinyl](woven-sign-vinyl/) | 128 | 0.4571 | [10×10](previews/woven-sign-vinyl-10x10.png) |
| 29 | [Tactile warning tile](tactile-warning-tile/) | 300 | 1.0714 | [10×10](previews/tactile-warning-tile-10x10.png) |
| 30 | [Expanded mesh](expanded-mesh/) | 192 | 0.6857 | [10×10](previews/expanded-mesh-10x10.png) |
| 31 | [Iron trench grate](iron-trench-grate/) | 300 | 1.0714 | [10×10](previews/iron-trench-grate-10x10.png) |
| 32 | [Striped market canvas](striped-market-canvas/) | 400 | 1.4286 | [10×10](previews/striped-market-canvas-10x10.png) |

## Source and automated checks

Use Python 3.11+ in a virtual environment with DejaVu Sans Bold and DejaVu Sans Mono available to Pillow for sheet labels. Run from this directory.

```sh
python -m pip install -r requirements.txt
python check.py
```

To rebuild, run `python build.py`, then `python check.py`. The builder overwrites this pack's PNG exports and manifest. The check is read-only and expects the sibling city manifest and maps to be present.

The original AI-generated 3×3 atlas in [source.png](source.png) supplies rain marks, brushed steel, enamel chips, veneer, mineral grit, roof coating, copper, iron and runoff. The builder quilts overlapping margins, layers periodic profiles and wear, and calculates normals with wrapped gradients. Roughness and metalness are authored approximations. The sheet uses simulated studio light. The 10×10 images repeat a 96 px reduction of each unlit color map.

The checker tests PNG format and dimensions, normal length and orientation, scale, city collisions, runtime sharing, exact ORM splits, missing or stray files and every preview pixel. It compares wrap differences in both directions with typical and high-contrast internal edges. This detects abrupt seams but cannot judge the visual prominence of a repeated mark.

**Studio verification pending.** Inspect a lit and shaded wall, a close-up and a distant prop under moving light. Check mip shimmer on the fan, mesh and LED grid, verify that conduit rings look raised and profile texture memory on a target phone before approval.
