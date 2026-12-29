# REAWAKENED · Hunter Association licenses

[Blender source](Source/HunterCards.blend) · [FBX files](FBX/) · [Shared maps](Textures/) · [Luau module](Roblox/HunterCard.luau) · [Front and back renders](Previews/) · [Angled view](Previews/Gold_Study.png)

![Six ranks with the common reverse](Showcase.png)

## Studio setup

For a single fixed rank, import its FBX with its embedded color texture. For **dynamic ranks**, import just one FBX and use the steps below. The six embedded textures are standalone previews of each finish. You can skip importing them for the shared setup.

1. Import at 0.28 metres per stud. Check the MeshPart size against **2 × 0.92 × 0.024 studs** in local X, Y, Z. The center is the origin. Front faces −Z, up is +Y and the printed right edge is at −X. Keep the original axes, flat normals and aspect ratio. For a held prop, make the part massless and noncolliding and weld it to the hand.
2. Clear the MeshPart TextureID, set its color to white and keep it opaque. Use a single SurfaceAppearance. Upload each PNG once, set its corresponding property in Studio and choose **AlphaMode = TintMask**. Keep the same template when cloning the part.
3. Copy [HunterCard.luau](Roblox/HunterCard.luau) into a ModuleScript named HunterCard in ReplicatedStorage. Set a string attribute named LicenseAtlas on the MeshPart to the same published image URI as ColorMap, including the rbxassetid:// prefix. A game script cannot read the protected ColorMap property directly.
4. Call `apply` on issue and when rank or identity changes. It replaces only the HunterLicenseUI SurfaceGui on this part. Use the dynamic setup for this module so the baked FBX glyph cannot show underneath it.

| Property | Shared 512 × 512 PNG | Use |
| --- | --- | --- |
| ColorMap | [License_Color](Textures/License_Color.png) | sRGB ink, alpha selects tint and supplies the glyph strip |
| MetalnessMap | [License_Metalness](Textures/License_Metalness.png) | Linear grayscale, metallic border and satin ink |
| RoughnessMap | [License_Roughness](Textures/License_Roughness.png) | Linear grayscale, polished trim and matte stock |

Preserve straight RGB even where alpha is nearly zero. A normal transparency viewer will hide much of the printing because alpha stores the tint mask. The border and smoke take the rank color. The reverse and pale ink use minimal tint. The maps contain no illumination, bloom or reflections. The barcode is decorative and shared by all cards.

### Example

For a Script under the prepared MeshPart, this displays an S card with completely empty identity fields.

```lua
local Card = require(game:GetService("ReplicatedStorage"):WaitForChild("HunterCard"))
local part = script.Parent
local atlas = part:GetAttribute("LicenseAtlas")
Card.apply(part, atlas, "S")
```

In the player equipment code, pass the current player data as the fourth argument. Supply a ready transparent portrait URI or omit it. The module creates no portrait object when the value is absent. Keep the registration number as a string to preserve leading zeroes.

```lua
local function updateLicense(part, player, rank, className, registration, portraitUri)
    local Card = require(game:GetService("ReplicatedStorage"):WaitForChild("HunterCard"))
    return Card.apply(part, part:GetAttribute("LicenseAtlas"), rank, {
        username = player.Name,
        class = className,
        registration = registration,
        avatar = portraitUri,
    })
end
```

## Exact SurfaceGui placement

Set Face to Front, SizingMode to FixedSize, CanvasSize to 1000 × 460, AnchorPoint to (0, 0) on each child, AlwaysOnTop to false and LightInfluence to 1. Use the **full part bounds** with x increasing right and y down from the top left. The normalized fractions below are exact. The last column gives the equivalent canvas rectangles in pixels.

| Element | X | Y | Width | Height | x, y, w, h |
| --- | --- | --- | --- | --- | --- |
| Avatar, Fit | 28/500 | 60/230 | 130/500 | 130/230 | 56, 120, 260, 260 |
| Username | 178/500 | 82/230 | 176/500 | 17/230 | 356, 164, 352, 34 |
| Class | 178/500 | 117/230 | 176/500 | 17/230 | 356, 234, 352, 34 |
| Registration | 178/500 | 152/230 | 176/500 | 17/230 | 356, 304, 352, 34 |
| Rank glyph | 403/500 | 105/230 | 76/500 | 68/230 | 806, 210, 152, 136 |

All children have fully transparent backgrounds. Values sit below the printed labels and above the rules. Use left alignment, centered vertically, and a 29 px maximum text size. For a live avatar, replace the ImageLabel with a transparent ViewportFrame at the same coordinates.

## Atlas and source

The front occupies (6, 5, 500, 230) and the back (6, 243, 400, 184) in PNG pixels. The bevel follows the print and the side wall samples the graphite swatch beside the reverse. Each white glyph uses an ImageRectSize of 76 × 68. The module colors it independently of the foil.

| Rank | ImageRectOffset | Foil tint | Letter ink | Front | Back |
| --- | --- | --- | --- | --- | --- |
| E | 8, 438 | #C6D2ED | #DCE4FA | [Silver](Previews/Hunter_E_Front.png) | [E](Previews/Hunter_E_Back.png) |
| D | 92, 438 | #49ED99 | #79FFAC | [Emerald](Previews/Hunter_D_Front.png) | [D](Previews/Hunter_D_Back.png) |
| C | 176, 438 | #54A4FF | #83C1FF | [Sapphire](Previews/Hunter_C_Front.png) | [C](Previews/Hunter_C_Back.png) |
| B | 260, 438 | #C475FF | #E29AFF | [Amethyst](Previews/Hunter_B_Front.png) | [B](Previews/Hunter_B_Back.png) |
| A | 344, 438 | #FF5159 | #FF767A | [Crimson](Previews/Hunter_A_Front.png) | [A](Previews/Hunter_A_Back.png) |
| S | 428, 438 | #FFBF4C | #FFDA83 | [Gold](Previews/Hunter_S_Front.png) | [S](Previews/Hunter_S_Back.png) |

The tints are brighter than the reference base swatches to preserve contrast under lighting. Open the packed Blender 4.3 file in Material Preview or render with F12. All six objects link to one mesh and one shader. Object Color controls the foil, Pass Index 0 through 5 selects E through S and the LetterInk custom property colors the glyph. The objects are spaced for review. Each FBX is centered individually. The [vector ink master](Source/License.svg) contains white paths on transparent ground for both faces and all rank glyphs. Inspect it over a dark canvas.

## Verification

Each FBX was imported into a clean Blender scene. All six have 32 vertices, 60 triangles, closed consistently wound geometry, identical UVs, the same size and pivot, and one embedded 512 × 512 color PNG. The orthographic previews show the shared shader on both sides. The Luau layout was checked with mock objects for every rank, including blank and populated states. Studio rendering and device performance still need a live check. Verify that the lettering reads forward, the rank changes without a second letter and no UI shows through the reverse. Check legibility in the experience’s brightest and darkest lighting.
