# REAWAKENED Vehicle Pack V1 for Roblox Studio

Each GLB has one ground-level root, one static body and axle-centred wheel nodes. Passenger seats and dashboards in the Blender sources are proxies. The game exports have opaque glazing and omit hidden cabins. These are exterior assets, without a chassis controller, constraints, collision rig or automatic LOD system.

## Share the maps

1. Choose **one** import route. The full pack's `GLB` files include a ready-to-view PBR material. The optional `StudioUV` files contain exactly the same indexed geometry and UVs with no embedded images. They will appear plain until assigned textures. The UV-only version avoids repeated image uploads. To make these copies from the full pack, run `python Build/studio_copies.py` from the pack root.
2. Import the three PNGs below once for the experience. Keep one set of published content IDs. For GLBs with embedded materials, check whether Studio created redundant textures and repoint the imported appearances to your shared IDs.
3. In Studio create one SurfaceAppearance template with these assignments. Keep MeshPart.Color white and leave its TextureID empty when using the template. Use a copy of the template for the body and each wheel, reusing the same IDs for both levels of detail. Avoid stacking appearances. Enable MeshPart.DoubleSided for the thin glass, decals and sheet details if the importer drops the material flag.
4. Import a single vehicle at first. Keep separate wheel nodes and check the output against the corresponding dimensions and axle spacing in Optimization.csv. The source units are metres. At the convention of 0.28 m per stud, a 2.845 m taxi wheelbase is about 10.16 studs. Use your city's scale if different. Check the importer's unit handling before applying another scale.
5. Use a simple invisible collision hull for traffic. Disable collisions on visual meshes as appropriate. Place each model pivot on the ground between the wheels at the authored root. Inspect wheel origins after import because some importers re-centre meshes. Use the local offsets in Optimization.json if needed.

| SurfaceAppearance | Shared file | Purpose |
|---|---|---|
| ColorMap | Textures/Metro512.png | Paint, material swatches, lettering, grille and trim |
| RoughnessMap | Textures/Metro512_Roughness.png | Grayscale roughness |
| MetalnessMap | Textures/Metro512_Metalness.png | Grayscale metallic response |

The full pack's ORM image is the glTF channel-packed equivalent. Do not use it in a single grayscale input. Lamps have emissive shading in the editable sources. The exports use opaque colors for the lens geometry. Drive lights separately if nighttime illumination is needed.

## Scene use

LOD0 is for nearby traffic. Try LOD1 below roughly 180 pixels of projected vehicle length and switch back above 220 pixels. Treat these as tuning suggestions. Use one visible level at a time and test on target hardware. Studio can also simplify meshes through RenderFidelity. Check the interaction with manual LOD switching before city-wide use.

The glTF forward axis is −Z and up is +Y. The wheel axle is X. Left wheels on four-wheel models have a half-turn about Y to face outward. Reverse local spin signs on that side or rotate around a common vehicle-space axle. The scooter and motorcycle each have one centred wheel per axle. No live Roblox Studio performance test was carried out.
