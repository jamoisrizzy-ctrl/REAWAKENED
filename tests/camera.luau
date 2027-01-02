--!nonstrict
-- Headless checks for the math that must hold at any frame rate. Run with: lune run tests/camera
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local base = "src/ReplicatedStorage/CameraFramework/"
local cache = {}
local siblings = setmetatable({}, { __index = function(_, name) return name end })
local function load(name)
	if cache[name] then
		return cache[name]
	end
	local environment = {
		script = { Parent = siblings }, require = load, Vector3 = roblox.Vector3, Vector2 = roblox.Vector2, CFrame = roblox.CFrame, Enum = roblox.Enum,
		typeof = typeof, game = { GetService = function() return {} end },
	}
	local chunk = luau.load(luau.compile(fs.readFile(base .. name .. ".luau")), { debugName = name, environment = environment })
	cache[name] = chunk()
	return cache[name]
end

local passed, failed = 0, 0
local function check(label, ok, detail)
	if ok then
		passed += 1
	else
		failed += 1
		print("FAIL", label, detail or "")
	end
end

local Spring = load("Spring")
local RATES = { 15, 30, 60, 144, 240 }

-- Same answer at every frame rate, for under-, critically and over-damped springs
for _, damping in { 0.5, 1, 1.6 } do
	local first
	for _, fps in RATES do
		local spring = Spring.new(0, 2, damping)
		spring.target = 10
		for _ = 1, fps do
			spring:step(1 / fps)
		end
		first = first or spring.position
		check(`spring d={damping} {fps} fps`, math.abs(spring.position - first) < 1e-6, spring.position)
	end
end
do -- uneven frames agree with even ones
	local a, b = Spring.new(0, 3, 0.6), Spring.new(0, 3, 0.6)
	a.target, b.target = 5, 5
	for _ = 1, 60 do
		a:step(1 / 60)
	end
	local left = 1
	local random = { 0.004, 0.05, 0.011, 0.09, 0.02 }
	local i = 0
	while left > 0 do
		i += 1
		local dt = math.min(random[i % 5 + 1], left)
		b:step(dt)
		left -= dt
	end
	check("uneven frames", math.abs(a.position - b.position) < 1e-6, b.position)
end
do -- a huge frame cannot explode it
	local spring = Spring.new(0, 6, 0.3)
	spring:kick(5)
	spring:step(30)
	check("long stall", math.abs(spring.position) < 1e-3, spring.position)
end
for _, damping in { 0.4, 0.62, 1 } do -- a kick peaks where it says
	local spring = Spring.new(0, 2, damping)
	spring:kick(1)
	local peak = 0
	for _ = 1, 4000 do
		peak = math.max(peak, spring:step(1 / 2000))
	end
	check(`kick peak d={damping}`, math.abs(peak - 1) < 0.002, peak)
end
do -- feed-forward removes lag behind a steady mover
	local spring = Spring.new(0, 3.6, 1)
	local goal = 0
	for _ = 1, 240 do
		goal += 20 / 60
		spring.target = goal
		spring:step(1 / 60, 20)
	end
	check("moving target", math.abs(spring.position - goal) < 1e-3, spring.position - goal)
end
do -- works on vectors
	local V = roblox.Vector3.new
	local spring = Spring.new(V(0, 0, 0), 2, 1)
	spring.target = V(1, 2, 3)
	for _ = 1, 300 do
		spring:step(1 / 60)
	end
	check("vector spring", (spring.position - V(1, 2, 3)).Magnitude < 1e-3)
end

local Shake = load("Shake")
local Config = load("Config")
local origin = roblox.Vector3.new(0, 0, 0)
for name, preset in Config.Shake.Presets do -- every preset stays bounded, and ends at exactly zero
	local shake = Shake.new()
	local source = shake:play(name)
	local peak = 0
	local sustained = preset.Hold == math.huge
	for frame = 1, 600 do
		if sustained and frame == 120 then
			source:stop(0.3)
		end
		local position, rotation = shake:step(1 / 60, origin)
		check(name .. " bounds", position.Magnitude <= Config.Shake.MaxPosition and rotation.Magnitude <= Config.Shake.MaxRotation)
		peak = math.max(peak, position.Magnitude + rotation.Magnitude)
	end
	local position, rotation = shake:step(1 / 60, origin)
	check(name .. " residue", position.Magnitude == 0 and rotation.Magnitude == 0 and shake:count() == 0)
	check(name .. " moves", peak > 0.01, peak)
end
do -- flooding it neither grows nor exceeds the limits, and important shakes survive
	local shake = Shake.new()
	local important = shake:play("Explosion")
	for _ = 1, 200 do
		shake:play("LightImpact")
	end
	check("pool capped", shake:count() <= Config.Shake.MaxSources, shake:count())
	check("priority kept", not important.dead)
	local position, rotation = shake:step(1 / 60, origin)
	check("stack bounded", position.Magnitude <= Config.Shake.MaxPosition and rotation.Magnitude <= Config.Shake.MaxRotation)
end
do -- distance falloff
	local function peak(away)
		local shake = Shake.new()
		shake:play("GroundSlam", { Position = roblox.Vector3.new(away, 0, 0) })
		local most = 0
		for _ = 1, 60 do
			local p = shake:step(1 / 60, origin)
			most = math.max(most, p.Magnitude)
		end
		return most
	end
	local near, mid, far = peak(5), peak(45), peak(95)
	check("falloff", near > mid and mid > 0 and far == 0, `{near} {mid} {far}`)
end

local Cinematics = load("Cinematics")
do -- paths pass through their keys, without jumps, for splines and Bezier segments
	local V = roblox.Vector3.new
	local keys = {
		{ Time = 0, Position = V(0, 0, 0) }, { Time = 1, Position = V(5, 2, 0), Out = V(0, 3, 0) },
		{ Time = 1.5, Position = V(5, 2, 8), In = V(0, 3, 0) }, { Time = 4, Position = V(-3, 0, 9) },
	}
	for i, key in keys do
		check(`path key {i}`, (Cinematics.samplePath(keys, key.Time) - key.Position).Magnitude < 1e-3)
	end
	local last, jump = Cinematics.samplePath(keys, 0), 0
	for i = 1, 4000 do
		local now = Cinematics.samplePath(keys, i / 1000)
		jump = math.max(jump, (now - last).Magnitude)
		last = now
	end
	check("path continuous", jump < 0.05, jump)
end

do -- blending to the opposite side goes round the player, level, without flipping sides
	local V, C = roblox.Vector3.new, roblox.CFrame
	local function facing(x, y, z) -- lune's CFrame.lookAt is unreliable, so aim by angle
		return C.new(x, y, z) * C.fromOrientation(math.atan2(1 - y, math.sqrt(x * x + z * z)), math.atan2(x, z), 0)
	end
	local behind, front = facing(0.5, 2, 12), facing(-1, 0, -5)
	local last, turn, arc, closest, step, roll, aim = behind, nil, nil, 99, 0, 0, 0
	for i = 0, 200 do
		local now
		now, turn, arc = Cinematics.mix(behind, front, i / 200, V(0, 0, 0), turn, arc)
		local _, _, z = now:ToOrientation()
		closest = math.min(closest, V(now.Position.X, 0, now.Position.Z).Magnitude)
		step, roll, last = math.max(step, (now.Position - last.Position).Magnitude), math.max(roll, math.abs(z)), now
		local flat = V(-now.Position.X, 0, -now.Position.Z).Unit
		aim = math.max(aim, 1 - flat:Dot(V(now.LookVector.X, 0, now.LookVector.Z).Unit))
	end
	check("blend keeps its distance", closest > 4.5, closest)
	check("blend has no jump", step < 0.4, step)
	check("blend stays level", roll < 1e-4, roll)
	check("blend faces the player", aim < 0.06, aim)
	check("blend arrives", (last.Position - front.Position).Magnitude < 1e-3)
end

print(`{passed} passed, {failed} failed`)
if failed > 0 then
	error("camera tests failed")
end
