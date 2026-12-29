-- Optional Studio test only. Place in ServerScriptService.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
if not RunService:IsStudio() then return end

local anchors = {}
for i, palette in ipairs({"Blue","Red"}) do
    local anchor = Instance.new("Part")
    anchor.Name = palette.."GateDemo"
    anchor.Anchored = true
    anchor.Transparency = 1
    anchor.CanCollide = false
    anchor.CanTouch = false
    anchor.CanQuery = false
    anchor.CFrame = CFrame.new((i-1.5)*29,11,-38)*CFrame.Angles(0,math.pi,0)
    anchor:SetAttribute("Palette",palette)
    anchor:SetAttribute("Radius",10)
    anchor:SetAttribute("State","Stable")
    anchor.Parent = workspace
    CollectionService:AddTag(anchor,"DungeonGate")
    table.insert(anchors,anchor)
end
while task.wait(6) do
    for _,anchor in ipairs(anchors) do
        local stable = anchor:GetAttribute("State")=="Stable"
        anchor:SetAttribute("State",if stable then "Unstable" else "Stable")
    end
end
