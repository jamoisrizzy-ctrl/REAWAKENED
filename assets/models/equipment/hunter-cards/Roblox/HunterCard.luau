-- Put this ModuleScript in ReplicatedStorage. See ../README.md for map setup.
-- The atlas ID is passed separately because game scripts cannot read ColorMap.
local HunterCard = {}
local rgb = Color3.fromRGB
local ranks = {
    -- tile, foil, glyph
    E = { 0, rgb(198, 210, 237), rgb(220, 228, 250) },
    D = { 1, rgb( 73, 237, 153), rgb(121, 255, 172) },
    C = { 2, rgb( 84, 164, 255), rgb(131, 193, 255) },
    B = { 3, rgb(196, 117, 255), rgb(226, 154, 255) },
    A = { 4, rgb(255,  81,  89), rgb(255, 118, 122) },
    S = { 5, rgb(255, 191,  76), rgb(255, 218, 131) },
}

-- Pixel edges on the 500 x 230 face, measured from the top left.
local function place(gui, kind, name, x, y, w, h)
    local item = Instance.new(kind)
    item.Name = name
    item.BackgroundTransparency = 1
    item.BorderSizePixel = 0
    item.Position = UDim2.fromScale(x / 500, y / 230)
    item.Size = UDim2.fromScale(w / 500, h / 230)
    item.Parent = gui
    return item
end

local function field(gui, name, y, value)
    local label = place(gui, "TextLabel", name, 178, y, 176, 17)
    label.Text = tostring(value or "")
    label.Font = Enum.Font.GothamMedium
    label.TextColor3 = rgb(235, 240, 250)
    label.TextXAlignment = Enum.TextXAlignment.Left
    label.TextYAlignment = Enum.TextYAlignment.Center
    label.TextScaled = true
    label.TextWrapped = false
    label.RichText = false
    local size = Instance.new("UITextSizeConstraint")
    size.MinTextSize = 1
    size.MaxTextSize = 29
    size.Parent = label
end

-- Apply when issuing/updating a card. All player data is optional.
function HunterCard.apply(part, atlasId, rank, data)
    local style = assert(ranks[rank], "Expected E, D, C, B, A or S")
    local surface = assert(part:FindFirstChildOfClass("SurfaceAppearance"), "Missing license material")
    assert(type(atlasId) == "string" and atlasId ~= "", "Pass the uploaded atlas content ID")
    data = data or {}
    local gui = Instance.new("SurfaceGui")
    gui.Name = "HunterLicenseUI"
    gui.Face = Enum.NormalId.Front
    gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
    gui.CanvasSize = Vector2.new(1000, 460)
    gui.AlwaysOnTop = false
    gui.LightInfluence = 1
    gui.Adornee = part

    local glyph = place(gui, "ImageLabel", "Rank", 403, 105, 76, 68)
    glyph.Image = atlasId
    glyph.ImageRectOffset = Vector2.new(8 + style[1] * 84, 438)
    glyph.ImageRectSize = Vector2.new(76, 68)
    glyph.ImageColor3 = style[3]

    field(gui, "Username", 82, data.username)
    field(gui, "Class", 117, data.class)
    field(gui, "Registration", 152, data.registration)
    if data.avatar and data.avatar ~= "" then
        local portrait = place(gui, "ImageLabel", "Avatar", 28, 60, 130, 130)
        portrait.ScaleType = Enum.ScaleType.Fit
        portrait.Image = data.avatar
        portrait.Visible = portrait.IsLoaded
        if not portrait.Visible then
            portrait:GetPropertyChangedSignal("IsLoaded"):Connect(function()
                portrait.Visible = portrait.IsLoaded
            end)
        end
    end

    local old = part:FindFirstChild(gui.Name)
    if old and old:IsA("SurfaceGui") then old:Destroy() end
    surface.AlphaMode = Enum.AlphaMode.TintMask
    surface.Color = style[2]
    gui.Parent = part
    return gui
end

return HunterCard
