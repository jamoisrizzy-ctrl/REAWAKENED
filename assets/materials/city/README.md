# Seoul building materials

![Twelve materials under the same offline lighting](previews/city-materials.png)

[Manifest](manifest.json) · [10×10 repeats](previews/) · [Project specification](../../../docs/city-materials.md)

## Roblox import

Use one shared MaterialVariant per surface for repeated walls. For UV-mapped MeshParts, use SurfaceAppearance and set the repeat scale in the UVs. Match filenames to the paths in the manifest.

| Roblox property | PNG | Interpretation |
| --- | --- | --- |
| ColorMap | `<slug>/basecolor.png` | sRGB, opaque |
| NormalMap | `<slug>/normal.png` | Tangent space, +Y up, linear data |
| RoughnessMap | `roblox/<slug>-roughness.png` | Linear grayscale |
| MetalnessMap | `roblox/<slug>-metalness.png` | Linear grayscale. Leave empty for a null manifest entry. |

Each `orm.png` packs ambient occlusion in red, roughness in green and metalness in blue. The grayscale exports contain exact copies of the green and nonzero blue channels. Roblox has no separate AO slot on these materials. Keep AO for offline use. Import only the files in the table. The runtime set totals 39 unique 256×256 images shared across the city.

Set the variant's BaseMaterial and StudsPerTile from the manifest. Start with a white part tint. Keep courses and flutes aligned at corners. Vary UV offsets between separate structures when authoring meshes, and break up long runs with facade geometry. Large uninterrupted planes can still reveal repetition.

| Material | Studs per repeat | Base color repeated 10×10 |
| --- | ---: | --- |
| [Weathered gray concrete](weathered-gray-concrete/) | 6 | [Preview](previews/weathered-gray-concrete-10x10.png) |
| [Dark stained concrete](dark-stained-concrete/) | 6 | [Preview](previews/dark-stained-concrete-10x10.png) |
| [Aged red brick](aged-red-brick/) | 4.29 | [Preview](previews/aged-red-brick-10x10.png) |
| [Dirty beige plaster](dirty-beige-plaster/) | 6 | [Preview](previews/dirty-beige-plaster-10x10.png) |
| [Worn white painted concrete](worn-white-painted-concrete/) | 6 | [Preview](previews/worn-white-painted-concrete-10x10.png) |
| [Dark metal cladding](dark-metal-cladding/) | 8 | [Preview](previews/dark-metal-cladding-10x10.png) |
| [Galvanized steel](galvanized-steel/) | 3 | [Preview](previews/galvanized-steel-10x10.png) |
| [Aged rooftop concrete](aged-rooftop-concrete/) | 7 | [Preview](previews/aged-rooftop-concrete-10x10.png) |
| [Dirty ceramic wall tiles](dirty-ceramic-wall-tiles/) | 4.29 | [Preview](previews/dirty-ceramic-wall-tiles-10x10.png) |
| [Faded blue exterior paint](faded-blue-exterior-paint/) | 6 | [Preview](previews/faded-blue-exterior-paint-10x10.png) |
| [Weathered stone facade](weathered-stone-facade/) | 6.43 | [Preview](previews/weathered-stone-facade-10x10.png) |
| [Industrial corrugated metal](industrial-corrugated-metal/) | 4 | [Preview](previews/industrial-corrugated-metal-10x10.png) |

## Source and checks

The AI-generated surface swatches in each `source.png` are 320×320 working inputs. The extra 64 pixels allow overlapping cuts along both axes. The build script quilts the swatches, adjusts low-frequency contrast and creates periodic material-specific relief, wear and joints. Normals come from wrapped height gradients. Roughness and metalness are authored estimates. The graphite cladding has a dielectric powder coat with exposed metal at scuffs.

To regenerate from this directory with Node.js 20+ and pngjs 7 installed, run the following commands. The build overwrites exported maps.

```sh
node build.cjs --unpack
node check.cjs
```

Use `node build.cjs --unpack-only` to split the existing ORM files. The previews are review snapshots. Each repeat image uses a 96 px reduction of the base color tiled ten times per axis. The labeled sheet uses a single repeat under simulated light with normal and ORM shading.

The checker verifies opaque RGB8 maps, positive-Z unit normals within quantization tolerance, grayscale channel fidelity and 10×10 preview periodicity. It reports mean absolute differences across each wrap divided by the mean difference inside the texture. A ratio near one is typical for natural grain. Compare structured surfaces with equivalent parts of their pattern, especially the crests of the metal flutes.

**Pending in Roblox Studio** — capture test renders on tiled walls under moving light, verify the imported color response and normal orientation at joints, and profile memory and frame time on target mobile and desktop hardware. The included renders were made offline.
