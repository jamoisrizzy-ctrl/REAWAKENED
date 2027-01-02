--!strict
-- Camera shake. Every source is smooth noise under an envelope that starts and ends at zero, so nothing is ever left over.
-- Only the returned offsets exist: the shake never reads or writes the camera.
local Config = require(script.Parent.Config)

export type Preset = {
	Position: Vector3, -- studs at full intensity
	Rotation: Vector3, -- degrees: pitch, yaw, roll
	Frequency: number, -- Hz
	Attack: number,
	Hold: number, -- math.huge sustains until stop()
	Decay: number,
	Priority: number,
	Radius: number?, -- studs from the source at which it can no longer be felt
	FullRadius: number?,
}
export type Options = { Intensity: number?, Position: Vector3?, Radius: number? }
export type Source = {
	preset: Preset,
	intensity: number,
	origin: Vector3?,
	radius: number?,
	age: number,
	seed: number,
	stopping: number?, -- seconds left in a requested fade
	fade: number,
	dead: boolean,
	setIntensity: (self: Source, intensity: number) -> (),
	stop: (self: Source, fade: number?) -> (),
}

local Source = {}
Source.__index = Source

function Source.setIntensity(self: any, intensity: number)
	self.intensity = math.max(intensity, 0)
end

function Source.stop(self: any, fade: number?)
	if not self.stopping then
		self.fade = math.max(fade or 0.3, 1e-3)
		self.stopping = self.fade
	end
end

local Shake = {}
Shake.__index = Shake
export type Shake = typeof(setmetatable({} :: { sources: { Source }, seed: number }, Shake))

function Shake.new(): Shake
	return setmetatable({ sources = {} :: { Source }, seed = 0 }, Shake)
end

local function envelope(source: Source): number
	local preset, age = source.preset, source.age
	local level
	if age < preset.Attack then
		level = math.sin(age / preset.Attack * math.pi / 2)
	elseif age < preset.Attack + preset.Hold then
		level = 1
	else
		local left = 1 - (age - preset.Attack - preset.Hold) / preset.Decay
		level = if left > 0 then left * left else 0
	end
	if source.stopping then
		level *= math.max(source.stopping, 0) / source.fade
	end
	return level
end

local function falloff(source: Source, listener: Vector3): number
	local origin = source.origin
	local radius = source.radius or source.preset.Radius
	if not origin or not radius then
		return 1
	end
	local near = source.preset.FullRadius or radius * 0.15
	local away = math.clamp(((listener - origin).Magnitude - near) / math.max(radius - near, 1e-3), 0, 1)
	return (1 - away) * (1 - away)
end

-- A full pool drops its weakest source. A weaker newcomer is refused instead.
local function makeRoom(sources: { Source }, priority: number, intensity: number): boolean
	if #sources < Config.Shake.MaxSources then
		return true
	end
	local weakest, score = 0, priority + math.min(intensity, 1) * 0.5
	for i, source in sources do
		local own = source.preset.Priority + math.min(source.intensity * envelope(source), 1) * 0.5
		if own < score then
			weakest, score = i, own
		end
	end
	if weakest == 0 then
		return false
	end
	sources[weakest].dead = true
	table.remove(sources, weakest)
	return true
end

function Shake.play(self: Shake, preset: string | Preset, options: Options?): Source?
	local found = if type(preset) == "string" then Config.Shake.Presets[preset] else preset
	assert(found, `Unknown shake preset {preset}`)
	local intensity = math.max(options and options.Intensity or 1, 0)
	if not makeRoom(self.sources, found.Priority, intensity) then
		return nil
	end
	self.seed = (self.seed + 17.31) % 1000
	local source: Source = setmetatable({
		preset = found, intensity = intensity, origin = options and options.Position, radius = options and options.Radius,
		age = 0, seed = self.seed, stopping = nil, fade = 1, dead = false,
	}, Source) :: any
	table.insert(self.sources, source)
	return source
end

local noise = math.noise
local function wave(time: number, seed: number): number
	return math.clamp(noise(time, seed) * 1.7, -1, 1)
end

-- Approaches the limit smoothly, so stacked sources never clip.
local function soften(value: Vector3, limit: number): Vector3
	local size = value.Magnitude
	return if size > 1e-5 then value * (limit * math.tanh(size / limit) / size) else Vector3.zero
end

-- Returns the summed offset (studs) and rotation (degrees).
function Shake.step(self: Shake, dt: number, listener: Vector3): (Vector3, Vector3)
	local sources = self.sources
	local position, rotation = Vector3.zero, Vector3.zero
	local top, topLevel = 0, 0
	for i = #sources, 1, -1 do
		local source = sources[i]
		source.age += dt
		if source.stopping then
			source.stopping -= dt
		end
		local preset = source.preset
		if source.age >= preset.Attack + preset.Hold + preset.Decay or (source.stopping and source.stopping <= 0) then
			source.dead = true
			table.remove(sources, i)
		elseif preset.Priority > top then
			top, topLevel = preset.Priority, math.min(envelope(source) * source.intensity, 1)
		end
	end
	for _, source in sources do
		local preset = source.preset
		local level = envelope(source) * source.intensity * falloff(source, listener)
		if preset.Priority < top then
			level *= 1 - Config.Shake.Ducking * topLevel -- the important hit reads clearly over background rumble
		end
		if level > 1e-4 then
			local t, seed = source.age * preset.Frequency, source.seed
			position += preset.Position * Vector3.new(wave(t, seed), wave(t, seed + 3.7), wave(t, seed + 7.1)) * level
			rotation += preset.Rotation * Vector3.new(wave(t, seed + 11.3), wave(t, seed + 15.9), wave(t, seed + 19.2)) * level
		end
	end
	return soften(position, Config.Shake.MaxPosition), soften(rotation, Config.Shake.MaxRotation)
end

function Shake.clear(self: Shake)
	for _, source in self.sources do
		source.dead = true
	end
	table.clear(self.sources)
end

function Shake.count(self: Shake): number
	return #self.sources
end

return Shake
