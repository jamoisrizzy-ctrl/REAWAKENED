--!strict
-- The player's camera preferences for this session. The menu, the director and any future save system all go through here.
local GuiService = game:GetService("GuiService")
local Config = require(script.Parent.Config)

export type Kind = "number" | "boolean"
export type Entry = { Key: string, Label: string, Kind: Kind, Default: any, Min: number?, Max: number?, Step: number?, Percent: boolean?, Hint: string? }

local defaults = Config.Presets[Config.DefaultPreset]
local Settings = {}

Settings.Schema = {
	{ Key = "Sensitivity", Label = "Camera sensitivity", Kind = "number", Default = 1, Min = 0.2, Max = 3, Step = 0.1 },
	{ Key = "InvertY", Label = "Invert Y-axis", Kind = "boolean", Default = false },
	{ Key = "Distance", Label = "Camera distance", Kind = "number", Default = Config.View.DefaultZoom, Min = Config.View.MinZoom, Max = 20, Step = 0.5 },
	{ Key = "Shake", Label = "Camera shake", Kind = "number", Default = defaults.Shake, Min = 0, Max = 1.5, Step = 0.05, Percent = true },
	{ Key = "HeadBob", Label = "Head bob", Kind = "number", Default = defaults.HeadBob, Min = 0, Max = 1.5, Step = 0.05, Percent = true },
	{ Key = "Inertia", Label = "Camera inertia", Kind = "number", Default = defaults.Inertia, Min = 0, Max = 1.5, Step = 0.05, Percent = true },
	{ Key = "Cinematic", Label = "Cinematic effects", Kind = "number", Default = defaults.Cinematic, Min = 0, Max = 1.5, Step = 0.05, Percent = true },
	{ Key = "CombatAssist", Label = "Combat camera assistance", Kind = "number", Default = 0.5, Min = 0, Max = 1, Step = 0.05, Percent = true },
	{ Key = "DynamicFOV", Label = "Dynamic field of view", Kind = "boolean", Default = true },
	{ Key = "FirstPerson", Label = "Allow first person", Kind = "boolean", Default = true },
	{ Key = "ReducedMotion", Label = "Reduce motion", Kind = "boolean", Default = GuiService.ReducedMotionEnabled },
} :: { Entry }

local entries: { [string]: Entry } = {}
local values: { [string]: any } = {}
for _, entry in Settings.Schema do
	entries[entry.Key] = entry
	values[entry.Key] = entry.Default
end

local changed = Instance.new("BindableEvent")
Settings.Changed = changed.Event

-- Read every frame by the director, so they are plain fields rather than lookups.
Settings.Scale = { Shake = 0, HeadBob = 0, Inertia = 0, Cinematic = 0 }

local function refresh()
	local limit = if values.ReducedMotion then Config.ReducedMotion else nil
	for key in Settings.Scale do
		local own = values[key]
		Settings.Scale[key] = if limit then own * limit[key] else own
	end
end
refresh()

function Settings.get(key: string): any
	return values[key]
end

local function clean(entry: Entry, value: any): any
	if entry.Kind == "boolean" then
		return if type(value) == "boolean" then value else nil
	end
	if type(value) ~= "number" or value ~= value then
		return nil
	end
	local step = entry.Step or 0.01
	return math.clamp(math.round(value / step) * step, entry.Min or -math.huge, entry.Max or math.huge)
end

-- Ignores anything malformed, so saved data can be fed in directly.
function Settings.set(key: string, value: any)
	local entry = entries[key]
	local cleaned = entry and clean(entry, value)
	if cleaned == nil or cleaned == values[key] then
		return
	end
	values[key] = cleaned
	refresh()
	changed:Fire(key, cleaned)
end

function Settings.applyPreset(name: string)
	for key, value in Config.Presets[name] do
		Settings.set(key, value)
	end
end

-- The preset matching the current sliders, or nil once one has been moved.
function Settings.currentPreset(): string?
	for name, preset in Config.Presets do
		local same = true
		for key, value in preset do
			same = same and math.abs(values[key] - value) < 0.011
		end
		if same then
			return name
		end
	end
	return nil
end

function Settings.reset()
	for _, entry in Settings.Schema do
		Settings.set(entry.Key, entry.Default)
	end
end

-- For a save system: store serialize() and hand the same table back to load().
function Settings.serialize(): { [string]: any }
	return table.clone(values)
end

function Settings.load(saved: { [string]: any })
	for key, value in saved do
		Settings.set(key, value)
	end
end

return Settings
