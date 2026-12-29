# Geometry, materials and verification

## Geometry

These counts come from summing the indexed primitives in the shipped GLBs after triangulation. They exclude studio objects and preview staging.

| Asset | LOD 0 | Budget | LOD 1 | LOD 2 |
| --- | ---: | ---: | ---: | ---: |
| Statue | 16,254 | 20,000 | 9,935 | 5,290 |
| Throne | 300 | 5,000 | 162 | 62 |
| Both visible | 16,554 | 25,000 | 10,097 | 5,352 |

| Statue component | Triangles |
| --- | ---: |
| Visage including teeth and cut lines | 4,960 |
| Eyes, two meshes | 480 |
| Crown and veil | 1,680 |
| Collar and overlapping panels | 2,192 |
| Tunic, sash and continuous skirt | 2,630 |
| Sleeves including wrists | 1,488 |
| Hands | 1,736 |
| Feet | 1,088 |

The full statue uses 12 skinned meshes with five materials, a 22-bone hierarchy and at most four influences per vertex. The chair is one static mesh made from five beveled stone blocks. Its base measures 33.94 studs across the widest section. The highest point of the back sits at 58.30 studs. The armrests reach 23.08 studs and the seat reaches 10.40 studs.

The smile changes the jaw, lips, eye surrounds, cheeks and two rows of 16 teeth. The eyes are separate rings bound to Head. Fingers share a curl bone per hand. The garment bends with the leg chains and has a separate seated correction. There is no simulated cloth.

The lower GLBs retain the skeleton and morph targets. They omit duplicate animation takes. Bind the same named bones, then drive SinisterSmile and Drape on the corresponding meshes with the LOD suffix. Keep LOD 0 for facial shots, LOD 1 for midrange gameplay and LOD 2 for distant silhouettes. The reduction preserves more geometry on the face than on sleeves or lower robes. Switch distances depend on camera FOV and screen coverage. No device-specific frame rates are assumed.

## Shared PBR set

| Map | Color interpretation | Size on disk |
| --- | --- | ---: |
| Stone_Color.png | sRGB | 387,962 bytes |
| Stone_Normal.png | Tangent space, +Y, non-color | 453,781 bytes |
| Stone_Roughness.png | Linear grayscale | 168,783 bytes |

All three maps repeat at 512 × 512. Total PNG size is 1,010,526 bytes. Two RGB8 images and one R8 image cost 1.75 MiB uncompressed, about 2.33 MiB with full mip chains. Three RGBA8 allocations would use 3 MiB before mipmaps. Engine compression and caching determine the actual footprint. Each GLB embeds its own set for portability. Deduplicate those maps after import. glTF stores roughness in the green channel of its material texture.

The project's weathered stone facade uses rectangular grout lines at 256 × 256. A new continuous stone surface avoids carrying that pattern across the face. The color and roughness vary with mineral grain, pits and branching fractures. The normal map comes from a height field. UVs use repeating projections, with a tighter scale on the face. The set contains no lighting, shadow or AO bake. Blue and red light in the cinematic images belongs to the render setup.

## Checks and limits

- Sampled all 636 animation frames at 24 fps before export. The minimum vertex height across all sampled poses stayed within 0.00001 stud of the floor or higher.
- Compared evaluated vertices against the seat, rail and backrest volumes through all 97 idle and 109 rise samples. No vertex exceeded the 0.001 stud penetration tolerance. The test uses simplified box volumes and does not prove triangle-level clearance or the absence of self-intersections.
- Inspected the seated silhouette from the side and reviewed the lifted foot, walk, turning head, arm sweep and smile. The sleeve, collar and tunic are overlapping carvings. The cuts at garment boundaries are intentional. Test additional poses before extending the animation set.
- Checked GLB triangle budgets, joint counts, skin attributes, embedded image counts, clip names and smile/cloth animation channels. Reimported both base FBXs and all eight take files. Checked weight sums and morph endpoints after reimport. The animated FBXs retain polygon faces because triangulating a temporary mesh during FBX export froze the morph curves. The bind-pose FBXs and GLBs are triangulated.
- These checks cover Blender and file contents. Validate the target engine's import scale, surface appearance, morph playback, collision and performance in Studio. No gameplay code, hitboxes or attack effects are bundled.

## Reproduction

Use Blender 4.3.2 with its bundled FBX and glTF extensions. Run each command separately from this directory. The build scripts recreate generated files and will replace manual edits. Work in a copy.

```sh
python source/stone.py
blender -b --python-exit-code 1 -P source/build.py -- verify
blender -b --python-exit-code 1 -P source/build.py -- export
blender -b --python-exit-code 1 -P source/validate.py
blender -b --python-exit-code 1 -P source/build.py -- render
blender -b --python-exit-code 1 -P source/build.py -- cinema
python source/finish.py renders/*.png
blender -b Review.blend --python-exit-code 1 -P source/preview.py
```

Texture generation and render finishing use NumPy, SciPy and Pillow in a regular Python environment. The optional finish pass uses Intel Open Image Denoise 2.3.3 with oidnDenoise on PATH. Run it only once on freshly rendered images. The preview requires a working Workbench context and FFmpeg support.
