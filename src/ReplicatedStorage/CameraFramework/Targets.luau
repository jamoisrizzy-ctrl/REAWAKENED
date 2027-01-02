--!strict
-- Who can be framed. Combat code tags a model or part "CameraTarget" on either side of the network, or calls add().
local CollectionService = game:GetService("CollectionService")
local Config = require(script.Parent.Config)

export type Target = {
	instance: Instance,
	part: BasePart,
	humanoid: Humanoid?,
	height: number,
	width: number,
	aim: number, -- offset from the part's centre to the point worth looking at
	bottom: number, -- offset from the part's centre to the feet
	boss: boolean,
}

local Targets = {}
Targets.list = {} :: { [Instance]: Target }

local function build(instance: Instance): Target?
	local part: BasePart?
	local center, size
	if instance:IsA("Model") then
		part = (instance:FindFirstChild("HumanoidRootPart") or instance.PrimaryPart or instance:FindFirstChildWhichIsA("BasePart", true)) :: BasePart?
		if part then
			local box, extents = instance:GetBoundingBox()
			center, size = box.Position, extents
		end
	elseif instance:IsA("BasePart") then
		part, center, size = instance, instance.Position, instance.Size
	end
	if not part then
		return nil
	end
	local boss = instance:GetAttribute("CameraBoss")
	local isBoss = if type(boss) == "boolean" then boss else size.Y >= Config.Boss.MinHeight
	local share = instance:GetAttribute("CameraAimHeight")
	local aim = if type(share) == "number" then share elseif isBoss then Config.Boss.AimHeight else 0.62
	local bottom = center.Y - size.Y / 2 - part.Position.Y
	return {
		instance = instance,
		part = part,
		humanoid = instance:FindFirstChildOfClass("Humanoid"),
		height = size.Y,
		width = math.max(size.X, size.Z),
		aim = bottom + size.Y * aim,
		bottom = bottom,
		boss = isBoss,
	}
end

-- Adding twice refreshes the same record, so anything already holding it stays valid.
function Targets.add(instance: Instance): Target?
	local target, known = build(instance), Targets.list[instance]
	if target and known then
		for key, value in target :: any do
			(known :: any)[key] = value
		end
		return known
	end
	Targets.list[instance] = target :: any
	return target
end

function Targets.remove(instance: Instance)
	Targets.list[instance] = nil
end

function Targets.valid(target: Target): boolean
	return Targets.list[target.instance] == target
		and target.part:IsDescendantOf(workspace)
		and (not target.humanoid or target.humanoid.Health > 0)
end

function Targets.point(target: Target): Vector3
	return target.part.Position + Vector3.yAxis * target.aim
end

local connections: { RBXScriptConnection } = {}
function Targets.start()
	local tag = Config.Tags.Target
	table.insert(connections, CollectionService:GetInstanceAddedSignal(tag):Connect(function(instance)
		task.defer(function() -- a streamed model's parts arrive just after its tag
			if not Targets.add(instance) then
				instance.DescendantAdded:Once(function()
					task.defer(Targets.add, instance)
				end)
			end
		end)
	end))
	table.insert(connections, CollectionService:GetInstanceRemovedSignal(tag):Connect(Targets.remove))
	for _, instance in CollectionService:GetTagged(tag) do
		Targets.add(instance)
	end
end

function Targets.stop()
	for _, connection in connections do
		connection:Disconnect()
	end
	table.clear(connections)
	table.clear(Targets.list)
end

return Targets
