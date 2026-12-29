# Starter V1 geometry and texture audit

Measured from 18 GLBs, including both hands, shield fittings and moving nodes. All 24,935 triangles across the library use one surface. Maximum per set is 2,432. Twin daggers have 856 triangles per hand. Dimensions include the display spacing of paired sets. See [Roblox.json](Roblox.json) for separate node sizes, mount transforms, grip radii and pivot offsets.

| ID | Preview | Triangles | Target | Meshes | X × Y × Z in studs |
|---|---|---:|---:|---:|---|
| F1 | [Longsword](Previews/F1_Longsword.jpg) | 1,132 | 800–1500 | 1 | 0.810 × 4.431 × 0.236 |
| F2 | [Battle axe](Previews/F2_Battle_axe.jpg) | 1,490 | 800–1500 | 1 | 1.560 × 4.097 × 0.312 |
| F3 | [Gauntlets](Previews/F3_Gauntlets.jpg) | 2,000 | 1500–2500 | 2 | 3.040 × 1.830 × 1.293 |
| A1 | [Straight dagger](Previews/A1_Straight_dagger.jpg) | 856 | 500–1000 | 1 | 0.470 × 2.220 × 0.236 |
| A2 | [Twin daggers](Previews/A2_Twin_daggers.jpg) | 1,712 | 1000–2000 | 2 | 1.290 × 2.220 × 0.236 |
| A3 | [Curved dagger](Previews/A3_Curved_dagger.jpg) | 912 | 500–1000 | 1 | 0.752 × 2.133 × 0.236 |
| T1 | [Sword & shield](Previews/T1_Sword_shield.jpg) | 2,432 | 1500–2500 | 2 | 2.909 × 3.625 × 1.007 |
| T2 | [Mace & shield](Previews/T2_Mace_shield.jpg) | 2,295 | 1500–2500 | 2 | 2.831 × 3.154 × 1.243 |
| T3 | [Warhammer](Previews/T3_Warhammer.jpg) | 1,769 | 1500–2500 | 1 | 1.382 × 4.125 × 0.597 |
| M1 | [Mana ring](Previews/M1_Mana_ring.jpg) | 682 | 300–800 | 1 | 0.095 × 0.046 × 0.116 |
| M2 | [Mana lantern](Previews/M2_Mana_lantern.jpg) | 1,010 | 800–1500 | 2 | 0.852 × 1.932 × 0.852 |
| M3 | [Grimoire](Previews/M3_Grimoire.jpg) | 1,152 | 800–1500 | 2 | 1.274 × 1.663 × 0.540 |
| R1 | [Recurve bow](Previews/R1_Recurve_bow.jpg) | 1,368 | 800–1500 | 2 | 0.606 × 4.894 × 0.206 |
| R2 | [Compound bow](Previews/R2_Compound_bow.jpg) | 1,752 | 1500–2500 | 4 | 1.153 × 4.322 × 0.206 |
| R3 | [Crossbow](Previews/R3_Crossbow.jpg) | 1,504 | 1500–2500 | 4 | 2.886 × 3.038 × 1.008 |
| H1 | [Healing bracelet](Previews/H1_Healing_bracelet.jpg) | 502 | 300–800 | 1 | 1.218 × 0.354 × 1.363 |
| H2 | [Restoration pendant](Previews/H2_Restoration_pendant.jpg) | 552 | 300–800 | 2 | 0.945 × 0.866 × 0.168 |
| H3 | [Healing staff](Previews/H3_Healing_staff.jpg) | 1,815 | 1500–2500 | 1 | 0.616 × 6.115 × 0.616 |

## Reuse

Four 256² runtime images across all 18 sets. One UV channel and one material per mesh. No per-weapon images. Standalone GLBs embed byte-identical copies of the color, normal and packed ORM PNGs. StudioUV omits images entirely. Roughness and metalness match ORM green and blue exactly.

| Region | Sets using it | Pixel rectangle x, y, w, h |
|---|---:|---|
| steel | 18 | 0, 0, 160, 80 |
| edge | 17 | 160, 0, 96, 40 |
| brass | 18 | 160, 40, 96, 40 |
| iron | 18 | 0, 80, 160, 64 |
| black | 15 | 160, 80, 96, 64 |
| hide | 17 | 0, 144, 96, 112 |
| oak | 8 | 96, 144, 64, 112 |
| linen | 4 | 160, 144, 96, 48 |
| blue | 3 | 160, 192, 48, 64 |
| green | 3 | 208, 192, 48, 64 |

All UV triangles stay in one patch with a five-pixel inset. The iron, edge, steel, brass and black patches share brushed stainless and scuffed kick plate grain. The battens and unstriped canvas come from the props library. Leather and both crystal colors are procedural. Open backs on inset pins, socket ends and grip wraps omit buried faces. The joined meshes contain intersecting assemblies and are intended for rendering.

The verifier checks triangle areas, normals against winding, finite tangents, node bounds and transforms, embedded maps and identical indexed geometry in StudioUV. The node counts reflect rigid pieces, not measured draw calls. No device frame-time measurements were made.
