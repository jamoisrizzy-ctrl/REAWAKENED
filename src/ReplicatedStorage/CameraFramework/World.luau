--!strict
-- What surrounds the player: rooms, alleys, open streets and dungeon gates. One short ray at a time, never a workspace scan.
local CollectionService = game:GetService("CollectionService")

local Collision = require(script.Parent.Collision)
local Config = require(script.Parent.Config)
local Shake = require(script.Parent.Shake)
local Spring = require(script.Parent.Spring)
local Settings = Config.World

local function smoothstep(a: number, b: number, x: number): number
	local t = math.clamp((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end

local COMPASS = {}
for i = 1, 8 do
	local angle = math.pi / 4 * (i - 1)
	COMPASS[i] = Vector3.new(math.cos(angle), 0.08, math.sin(angle)).Unit * Settings.ProbeRange
end

type Gate = { part: BasePart, connection: RBXScriptConnection, state: string }

local World = {}
World.__index = World
export type World = typeof(setmetatable(
	{} :: {
		collision: Collision.Collision, shake: Shake.Shake, connections: { RBXScriptConnection },
		clock: number, slot: number, ring: { number }, ceiling: number,
		enclosed: Spring.Spring<number>, open: Spring.Spring<number>,
		gates: { [Instance]: Gate }, gateClock: number, tension: Spring.Spring<number>, rumble: Shake.Source?,
		onGate: ((gate: BasePart, state: string) -> ())?,
	},
	World
))

local function removeGate(self: World, part: Instance)
	local gate = self.gates[part]
	if gate then
		gate.connection:Disconnect()
		self.gates[part] = nil
	end
end

local function addGate(self: World, part: Instance)
	if not part:IsA("BasePart") or self.gates[part] then
		return
	end
	local function read(): string
		return (part:GetAttribute("State") :: string?) or "Stable"
	end
	local gate
	gate = {
		part = part,
		state = read(),
		connection = part:GetAttributeChangedSignal("State"):Connect(function()
			local state = read()
			if state ~= gate.state then
				gate.state = state
				if self.onGate then
					self.onGate(part, state)
				end
			end
		end),
	}
	self.gates[part] = gate
end

function World.new(collision: Collision.Collision, shake: Shake.Shake): World
	local self = setmetatable({
		collision = collision, shake = shake, connections = {} :: { RBXScriptConnection },
		clock = 0, slot = 0, ring = table.create(8, Settings.ProbeRange), ceiling = Settings.ProbeRange,
		enclosed = Spring.new(0, Settings.BlendFrequency), open = Spring.new(0, Settings.BlendFrequency),
		gates = {} :: { [Instance]: Gate }, gateClock = 0, tension = Spring.new(0, Config.Gate.Frequency), rumble = nil :: Shake.Source?,
		onGate = nil :: ((BasePart, string) -> ())?,
	}, World)
	table.insert(self.connections, CollectionService:GetInstanceAddedSignal(Config.Tags.Gate):Connect(function(part)
		addGate(self, part)
	end))
	table.insert(self.connections, CollectionService:GetInstanceRemovedSignal(Config.Tags.Gate):Connect(function(part)
		removeGate(self, part)
	end))
	for _, part in CollectionService:GetTagged(Config.Tags.Gate) do
		addGate(self, part)
	end
	return self
end

local function probe(self: World, origin: Vector3)
	self.slot = self.slot % 9 + 1
	if self.slot == 9 then
		local hit = self.collision:cast(origin, Vector3.yAxis * Settings.ProbeRange, 0)
		self.ceiling = if hit then hit.Distance else Settings.ProbeRange
		local total, nearest, second = 0, math.huge, math.huge
		for i, distance in self.ring do
			total += distance
			local opposite = distance + self.ring[(i + 3) % 8 + 1]
			if opposite < nearest then
				nearest = opposite
			end
		end
		second = nearest / 2 -- half the width of the narrowest gap the player stands in
		local average = total / 8
		local roof = 1 - smoothstep(Settings.CeilingNear, Settings.CeilingFar, self.ceiling)
		local room = roof * (1 - smoothstep(Settings.RoomNear, Settings.RoomFar, average))
		local alley = 0.55 * (1 - smoothstep(Settings.AlleyNear, Settings.AlleyFar, second))
		self.enclosed.target = math.max(room, alley)
		self.open.target = (1 - roof) * smoothstep(Settings.OpenNear, Settings.OpenFar, average)
	else
		local hit = self.collision:cast(origin, COMPASS[self.slot], 0)
		self.ring[self.slot] = if hit then hit.Distance else Settings.ProbeRange
	end
end

local function senseGates(self: World, origin: Vector3)
	local gateConfig = Config.Gate
	local best, shakeBy = 0, 0
	for part, gate in self.gates do
		local size = part:GetAttribute("Radius")
		local radius = if type(size) == "number" then size else 10
		local away = (gate.part.Position - origin).Magnitude / radius
		local unstable = gate.state == "Unstable"
		best = math.max(best, (if unstable then gateConfig.UnstableWeight else gateConfig.StableWeight) * (1 - smoothstep(gateConfig.NearRadii, gateConfig.FarRadii, away)))
		if unstable then
			shakeBy = math.max(shakeBy, 1 - smoothstep(gateConfig.NearRadii, gateConfig.VibrationRadii, away))
		end
	end
	self.tension.target = best
	if shakeBy > 0.02 then
		if not self.rumble or self.rumble.dead then
			self.rumble = self.shake:play("GateUnstable", { Intensity = 0 })
		end
		if self.rumble then
			self.rumble:setIntensity(shakeBy)
		end
	elseif self.rumble then
		self.rumble:stop(0.6)
		self.rumble = nil
	end
end

-- Returns a distance multiplier and a field of view offset.
function World.step(self: World, dt: number, origin: Vector3, strength: number): (number, number)
	self.clock += dt
	if self.clock >= 1 / Settings.ProbeRate then
		self.clock = math.min(self.clock - 1 / Settings.ProbeRate, 1 / Settings.ProbeRate)
		probe(self, origin)
	end
	self.gateClock += dt
	if self.gateClock >= 1 / Config.Gate.CheckRate then
		self.gateClock = 0
		senseGates(self, origin)
	end
	local enclosed, open, tension = self.enclosed:step(dt), self.open:step(dt), self.tension:step(dt) * math.min(strength, 1)
	return 1 + enclosed * Settings.EnclosedDistance + open * Settings.OpenDistance + tension * Config.Gate.Distance,
		enclosed * Settings.EnclosedFieldOfView + open * Settings.OpenFieldOfView + tension * Config.Gate.FieldOfView
end

function World.destroy(self: World)
	for _, connection in self.connections do
		connection:Disconnect()
	end
	table.clear(self.connections)
	for part in self.gates do
		removeGate(self, part)
	end
end

return World
