-- StarterPlayerScripts. Tag an anchored BasePart "DungeonGate".
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local assets = ReplicatedStorage:WaitForChild("DungeonGates")
local Gate = require(assets:WaitForChild("GateVFX"))
local tag = "DungeonGate"
local running = {}

local function detach(anchor)
    local entry = running[anchor]
    if not entry then return end
    running[anchor] = nil
    for _,connection in ipairs(entry.connections) do connection:Disconnect() end
    entry.fx:Destroy()
end

local function attach(anchor)
    if not anchor:IsA("BasePart") or not anchor:IsDescendantOf(workspace) then return end
    detach(anchor)
    local palette = anchor:GetAttribute("Palette") or "Blue"
    local radius = anchor:GetAttribute("Radius") or 10
    local template = assets:FindFirstChild(palette.."Gate")
    local maps = assets:GetAttributes()
    -- A single imported model can serve both colors with a second vortex image.
    if not template and maps[palette.."Vortex"] then
        template = assets:FindFirstChild("BlueGate") or assets:FindFirstChild("RedGate")
    end
    if not template then
        warn("Missing gate template for "..palette)
        return
    end
    local fx = Gate.mount(template,palette,anchor.CFrame,radius,maps)
    local function sync()
        fx:SetState(anchor:GetAttribute("State") or "Stable")
    end
    running[anchor] = {
        fx = fx,
        connections = {
            anchor:GetAttributeChangedSignal("State"):Connect(sync),
            anchor:GetPropertyChangedSignal("CFrame"):Connect(function() fx:SetFrame(anchor.CFrame) end),
            anchor:GetAttributeChangedSignal("Radius"):Connect(function() attach(anchor) end),
            anchor:GetAttributeChangedSignal("Palette"):Connect(function() attach(anchor) end),
        },
    }
    sync()
end

CollectionService:GetInstanceAddedSignal(tag):Connect(attach)
CollectionService:GetInstanceRemovedSignal(tag):Connect(detach)
for _,anchor in ipairs(CollectionService:GetTagged(tag)) do attach(anchor) end
