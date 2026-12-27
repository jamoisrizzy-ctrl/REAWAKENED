# City material pack — v1

## Art direction
Gritty, weathered contemporary Seoul-inspired architecture. Materials must remain believable on hundreds of reused building meshes without obvious tiling artifacts.

## First 12 materials
1. Weathered gray concrete
2. Dark stained concrete
3. Aged red brick
4. Dirty beige plaster
5. Worn white painted concrete
6. Dark metal cladding
7. Galvanized steel
8. Aged rooftop concrete
9. Dirty ceramic wall tiles
10. Faded blue exterior paint
11. Weathered stone facade
12. Industrial corrugated metal

## Export standard
- 256×256 PNG per texture map unless a documented exception is justified.
- Color, tangent-space normal, and packed ORM (R ambient occlusion, G roughness, B metalness).
- Seamlessly tile in both directions. No baked lighting or directional shadows.
- Realistic material scale, low-frequency variation and subtle weathering. Avoid unique large cracks or stains that repeat.
- Roblox SurfaceAppearance uses a color/normal/roughness/metalness setup; unpack ORM channels when importing if necessary. MaterialVariants may be better for tiled building faces.
- Provide source files, material manifest (name, intended use, texel scale, maps), 10×10 tiled previews, and Roblox test renders.
- Check normal handedness, transparency, imported color space, and memory/performance on devices before approval.

## Folder convention
`assets/materials/city/<material-slug>/` contains `basecolor.png`, `normal.png`, `orm.png`, and a source/project file when available. Keep previews under `previews/`.
