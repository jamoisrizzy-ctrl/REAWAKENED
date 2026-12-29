# Statue of God · REAWAKENED

![Sinister smile in blue light](renders/Cinematic_Grin.png)

[Motion reel](renders/Motion.mp4) · [Review scene](Review.blend) · [Source comparisons](Comparison.md) · [18 references](references/README.md) · [Optimization and checks](Optimization.md)

## Assets

| Asset | Editable Blender 4.3 | FBX | GLB | LOD 1 | LOD 2 |
| --- | --- | --- | --- | --- | --- |
| Statue | [Rig and clips](StatueOfGod.blend) | [Bind pose](exports/StatueOfGod.fbx) | [Eight clips](exports/StatueOfGod.glb) | [9,935](exports/StatueOfGod_LOD1.glb) | [5,290](exports/StatueOfGod_LOD2.glb) |
| Throne | [Static](StoneThrone.blend) | [Mesh](exports/StoneThrone.fbx) | [Mesh](exports/StoneThrone.glb) | [162](exports/StoneThrone_LOD1.glb) | [62](exports/StoneThrone_LOD2.glb) |

Open **Review.blend** to inspect the seated pose at frame 1 and the rise at frame 98. Hide StoneThrone for the solo clips starting at frame 207. The two standalone files each contain only their respective asset and studio setup. The static chair has no armature, animation, parent or shared vertices with the statue.

### Placement and import

1. Import both assets at the same scale. One Blender unit represents one stud. Check the unposed statue measures 65 studs from the soles to the tallest crown tip. If the importer converts units, scale both assets by the same factor. Preserve pivots and mesh parts.
2. In Blender the figure faces −Y, with Z up. Keep the rig origin on the floor and offset the chair origin by **(0, 11.66, 0)**. In a Y-up glTF coordinate system the offset is **(0, 0, −11.66)**. After orienting the statue to the game's forward direction, place the chair 11.66 studs behind the root. Avoid automatic centering.
3. Reuse the same [color](textures/Stone_Color.png), [OpenGL normal](textures/Stone_Normal.png) and [roughness](textures/Stone_Roughness.png) maps on all stone surfaces. For Roblox, use the same three asset IDs on each SurfaceAppearance. Leave metalness at zero. Keep the eye rings separate and check their glow in the destination renderer. Neon and BloomEffect can supply the glow if emission is dropped.
4. Use the GLB as the interchange reference for simultaneous skeletal and shape animation. Verify your importer handles arbitrary morph targets before shipping. A bone-only importer will miss the smile and seated garment corrections. The Blender files retain all controls. No Roblox Studio playtest or asset upload was performed.

### Animation index

Each FBX includes the animated statue for independent review. Import the take onto the existing rig for reuse. Each clip starts at local frame zero. The Blender timeline uses the inclusive ranges below at 24 fps. The silent clay preview samples alternate frames at 12 fps.

| Take | Timeline | Behavior |
| --- | --- | --- |
| [Seated idle](animations/SeatedIdle.fbx) | 1–97 | Four-second loop with a small chin and shoulder movement |
| [Rise](animations/Rise.fbx) | 98–206 | Hands release, torso tips forward, legs extend and fabric settles |
| [Head turn](animations/HeadTurn.fbx) | 207–295 | Slow turn and held gaze |
| [Sinister smile](animations/SinisterSmile.fbx) | 296–368 | Neutral to full grin, with a held end pose |
| [Heavy walk](animations/HeavyWalk.fbx) | 369–433 | In-place loop, approximately 17 studs of travel per cycle at 6.375 studs/s |
| [Stomp](animations/Stomp.fbx) | 434–496 | Left foot returns at local frame 40 |
| [Sweep](animations/Sweep.fbx) | 497–557 | Right arm crosses the front between local frames 24 and 40 |
| [Eye-beam charge](animations/EyeBeamCharge.fbx) | 558–636 | Windup, aim and hold. The clip supplies the pose only |

For a clean loop, omit the duplicate end sample in playback. Each review cut is independent. In the NLA editor, select the Performance strip and press Tab to edit the underlying action. The Visage mesh owns the SinisterSmile key. Vestments and both sleeves own Drape. Their strips run in sync with the armature. Mute the relevant NLA tracks before testing keys manually.

## Render gallery

| Front | Three-quarter | Side | Rear |
| --- | --- | --- | --- |
| ![Front](renders/Front.png) | ![Three-quarter](renders/ThreeQuarter.png) | ![Side](renders/Side.png) | ![Rear](renders/Rear.png) |

| Neutral | Sinister smile |
| --- | --- |
| ![Neutral](renders/Neutral.png) | ![Smile](renders/Smile.png) |

| Seated | Seat clearance | Throne |
| --- | --- | --- |
| ![Seated](renders/Cinematic_Throne.png) | ![Side fit](renders/SeatedSide.png) | ![Throne](renders/Throne.png) |

The screenshots and comic comparison are research material. Keep references out of game builds and confirm rights for distribution of the character and source artwork.
