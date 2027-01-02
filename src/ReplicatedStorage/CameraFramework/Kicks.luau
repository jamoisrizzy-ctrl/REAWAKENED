--!strict
-- One-off reactions: landings, recoil, hits. Springs carry each one back to exactly zero.
local Config = require(script.Parent.Config)
local Spring = require(script.Parent.Spring)
local Settings = Config.Kicks

local Kicks = {}
Kicks.__index = Kicks
export type Kicks = typeof(setmetatable(
	{} :: {
		position: Spring.Spring<Vector3>, rotation: Spring.Spring<Vector3>,
		fieldOfView: Spring.Spring<number>, distance: Spring.Spring<number>,
	},
	Kicks
))

local function limit(value: Vector3, max: number): Vector3
	local size = value.Magnitude
	return if size > 1e-5 then value * (max * math.tanh(size / max) / size) else Vector3.zero
end

function Kicks.new(): Kicks
	return setmetatable({
		position = Spring.new(Vector3.zero, Settings.Position.Frequency, Settings.Position.Damping),
		rotation = Spring.new(Vector3.zero, Settings.Rotation.Frequency, Settings.Rotation.Damping),
		fieldOfView = Spring.new(0, Settings.FieldOfView.Frequency, Settings.FieldOfView.Damping),
		distance = Spring.new(0, Settings.Distance.Frequency, Settings.Distance.Damping),
	}, Kicks)
end

function Kicks.step(self: Kicks, dt: number): (Vector3, Vector3, number, number)
	local position = limit(self.position:step(dt), Settings.MaxPosition)
	local rotation = limit(self.rotation:step(dt), Settings.MaxRotation)
	return position, rotation, self.fieldOfView:step(dt), self.distance:step(dt)
end

function Kicks.clear(self: Kicks)
	self.position:snap(Vector3.zero)
	self.rotation:snap(Vector3.zero)
	self.fieldOfView:snap(0)
	self.distance:snap(0)
end

return Kicks
