# Dungeon gates

![Blue stable and unstable, followed by red stable and unstable](Previews/Gates.jpg)

Both gates share one mesh layout, three layer masks and one motion controller. The opaque vortex has two color grades. Each transition takes two seconds. The controller preserves the rotation of every layer when a transition reverses.

| Gate | Stable | Stable → Unstable | Unstable | Source | Model |
| --- | --- | --- | --- | --- | --- |
| Blue | [MP4](Previews/BlueStable.mp4) | [MP4](Previews/BlueTransition.mp4) | [MP4](Previews/BlueUnstable.mp4) | [Blender](Blender/BlueGate.blend) | [FBX](FBX/BlueGate.fbx) |
| Red | [MP4](Previews/RedStable.mp4) | [MP4](Previews/RedTransition.mp4) | [MP4](Previews/RedUnstable.mp4) | [Blender](Blender/RedGate.blend) | [FBX](FBX/RedGate.fbx) |

The clips are 640 × 640 Blender renders at 24 fps. The unstable sequences contain flashing lightning. For a calmer preview, use frames 1–96.

## Roblox Studio

1. Make a folder named `DungeonGates` in ReplicatedStorage. Import the FBXs as separate models named `BlueGate` and `RedGate` inside it. Preserve the four MeshParts per model, their names and UVs. Leave mesh merging off. Keep the `Textures` directory next to `FBX` during import. The controller normalizes scale and positions all layers relative to the gate center.
2. Verify the maps below were imported into the experience. The script reads TextureID or SurfaceAppearance.ColorMap. If a map is missing, set a **string** attribute on the folder with the indicated name and the image URI in the form `rbxassetid://123456789`. Use image IDs owned by or shared with the experience. The numbers here illustrate the format only.
3. Put [GateVFX.luau](Roblox/GateVFX.luau) in a ModuleScript named `GateVFX` under the folder. Put [GateClient.client.luau](Roblox/GateClient.client.luau) in a LocalScript under StarterPlayerScripts.
4. For a quick Play test, put [Demo.server.luau](Roblox/Demo.server.luau) in ServerScriptService. It places both gates near the world origin and changes state every six seconds in Studio. Remove it after testing.
5. For world placement, use an anchored invisible BasePart with collisions, touch and query off. Its CFrame marks the center and its LookVector points toward the viewer. Add the attributes below, parent it to Workspace and apply the `DungeonGate` tag. Change `State` on the server to transition. Removing the tag releases the local effects. Gameplay triggers remain separate.

| Anchor attribute | Type | Values |
| --- | --- | --- |
| Palette | String | Blue (default) or Red |
| State | String | Stable (default) or Unstable |
| Radius | Number | 2–250 studs, default 10. Leave extra room around the edge for discharges. |

| MeshPart | Triangles | Map / folder attribute | Size |
| --- | ---: | --- | --- |
| Heart | 672 | BlueVortex or RedVortex | 512 × 512 |
| Veil | 192 | Veil | 256 × 256 |
| Crown | 192 | Crown | 256 × 256 |
| Spirals | 384 | Filament | 256 × 256 |
| **One FBX** | **1,440** | | |

For maximum reuse, import just BlueGate and set the folder's RedVortex attribute to the uploaded RedVortex image. Red gates then reuse the blue model's mesh IDs. Mote is an optional 256 × 256 sprite override. Roblox uses its built-in sparkle sprite by default. Filament also drives wisps. Shard, Air and Ground maps serve only the Blender previews.

### Runtime behavior

The static FBX supplies the surfaces. GateVFX drives the animation locally. An opaque, gently recessed center carries the painted detail. Transparent geometry is limited to annuli and three tapered strips. Heart and Crown turn one way while Veil and Spirals turn the other way. Scale modulation deforms the rim. A PointLight pulses with the layers. The effect uses a front viewing direction. Orient the anchor toward the playable approach.

Ten rotating attachment sites emit inward sparks, mist and outward bursts. Five pooled, forked Beam chains use 80 single segments in total. Twelve WedgeParts tumble in toward the center. At 16 radii the controller hides debris, reduces arcs to two and reduces emissions. At 35 radii it stops generating particles, hides all arcs and disables the light. The mesh budget is 1,440 triangles plus 96 for the twelve wedges. Beams and particle sprites add variable rendering cost. The largest Blender scene including transient geometry and the presentation set has 2,324 triangles.

Direct client use without tags is also supported.

```lua
local assets = game:GetService("ReplicatedStorage"):WaitForChild("DungeonGates")
local Gate = require(assets:WaitForChild("GateVFX"))
local fx = Gate.mount(assets:WaitForChild("BlueGate"), "Blue", CFrame.new(0, 10, 0), 10, assets:GetAttributes())
fx:SetState("Unstable")
task.wait(4)
fx:SetState("Stable")
task.wait(3)
fx:Destroy()
```

The rendering path in Studio depends on texture permissions, Neon, lighting and device quality. Check texture alpha, front orientation, light falloff and particle cost in Play mode on the target devices. Studio was unavailable during authoring. Luau compilation and mocked state-controller tests were run outside Studio.

## Blender and regeneration

Open either packed source in Blender 4.3.2. Use the camera in Rendered mode or F12 for the emission, layered alpha and compositor glow. The sources open at frame 168. The timeline covers Stable (1–96), ramp up (97–144), Unstable (145–240) and ramp down (241–288). The next frame reaches the stable speed again. These are continuous shots with independent particle phases. The MP4 clips have natural cuts at their ends.

The FBX collection contains the four export meshes. Transients are keyed Blender geometry for previewing the Roblox effects. The preview collection provides the camera, atmosphere and wet ground. Neither auxiliary collection is exported. To regenerate from this directory, use Python with NumPy, SciPy and Pillow, Blender 4.3.2 and FFmpeg with libx264. Regeneration replaces the corresponding deliverables.

```sh
python Source/textures.py
blender -b -t 2 --python-exit-code 1 -P Source/build.py
blender -b -t 2 --python-exit-code 1 -P Source/verify.py
bash Source/render.sh
```

## Visual references

The supplied full-gate images guide the aperture proportions, blue-white center, red concentric brushwork and unstable bands. The original procedural maps use warped noise and painted color ramps. The official anime galleries for [episode 14, still 3](https://sololeveling-anime.net/story/?id=14) and [episode 18, still 5](https://sololeveling-anime.net/story/?id=18) informed the crimson spill and cyan-white sweep. The lightning, debris and wisps extend the supplied effects brief. The package contains no extracted anime frames.
