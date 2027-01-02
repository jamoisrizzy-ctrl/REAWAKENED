--!strict
-- Turns named combat events into camera reactions and decides when the combat framing is active.
-- It knows nothing about damage rules: combat code reports what happened, this decides how it looks.
local Config = require(script.Parent.Config)
local Kicks = require(script.Parent.Kicks)
local Settings = require(script.Parent.Settings)
local Shake = require(script.Parent.Shake)
local Spring = require(script.Parent.Spring)
local Targets = require(script.Parent.Targets)
local Rules = Config.Combat

export type Options = {
	Direction: (Vector3 | string)?, -- world direction the force travels, or "Left" / "Right"
	Intensity: number?, -- 1 is the configured strength
	Position: Vector3?, -- where it happened, for distance falloff
	Duration: number?, -- how long a charge may hold its focus
}

local Combat = {}
Combat.__index = Combat
export type Combat = typeof(setmetatable(
	{} :: {
		kicks: Kicks.Kicks, shake: Shake.Shake, active: boolean, forced: boolean, timer: number, lastDamage: number,
		focus: Spring.Spring<number>, focusTimer: number,
		threatClock: number, spacing: Spring.Spring<number>, behind: number?, quiet: number, hitstop: number,
		onEffect: ((event: Config.Event, intensity: number) -> ())?,
	},
	Combat
))

function Combat.new(kicks: Kicks.Kicks, shake: Shake.Shake): Combat
	return setmetatable({
		kicks = kicks, shake = shake, active = false, forced = false, timer = 0, lastDamage = -1,
		focus = Spring.new(0, Config.Focus.Frequency), focusTimer = 0,
		threatClock = 0, spacing = Spring.new(0, 0.7), behind = nil :: number?, quiet = 0, hitstop = 0,
		onEffect = nil :: ((Config.Event, number) -> ())?,
	}, Combat)
end

-- -1 when the force travels to the left of the screen, 1 to the right.
local function sideOf(direction: (Vector3 | string)?, view: CFrame): number
	if direction == "Left" then
		return -1
	elseif direction == "Right" then
		return 1
	elseif typeof(direction) == "Vector3" and direction.Magnitude > 1e-3 then
		local across = view.RightVector:Dot(direction.Unit)
		return if math.abs(across) < 0.15 then 0.35 else math.clamp(across * 1.4, -1, 1)
	end
	return 1
end

function Combat.event(self: Combat, name: string, options: Options?, view: CFrame)
	local event = Config.Events[name]
	assert(event, `Unknown camera event {name}`)
	local intensity = math.clamp(options and options.Intensity or 1, 0, 2.5)
	local strength = intensity * Settings.Scale.Cinematic
	local side = if event.Directional then sideOf(options and options.Direction, view) else 1
	if not event.Quiet then
		self.timer = Rules.Linger
	end
	if name == "DamageTaken" then
		self.lastDamage = os.clock()
	end
	if event.Rotation then
		local r = event.Rotation
		-- Positive yaw turns left and positive roll leans left, so a force to the right flips both.
		self.kicks.rotation:kick(Vector3.new(r.X, -r.Y * side, -r.Z * side) * strength)
	end
	if event.Push then
		self.kicks.position:kick(Vector3.new(event.Push.X * side, event.Push.Y, event.Push.Z) * strength)
	end
	if event.FieldOfView and Settings.get("DynamicFOV") then
		self.kicks.fieldOfView:kick(event.FieldOfView * strength)
	end
	if event.Distance then
		self.kicks.distance:kick(event.Distance * strength)
	end
	if event.Shake then
		self.shake:play(event.Shake, { Intensity = intensity * (event.Intensity or 1), Position = options and options.Position })
	end
	if event.Focus then
		self.focus.target = event.Focus
		self.focusTimer = options and options.Duration or event.Hold or 1
	elseif event.Release then
		self.focus.target, self.focusTimer = 0, 0
	end
	if event.Hitstop then
		self:hold(event.Hitstop)
	end
	if self.onEffect then
		self.onEffect(event, strength)
	end
end

-- Hitstop for camera effects only: kicks, shake and bob pause while tracking and input keep running.
function Combat.hold(self: Combat, seconds: number)
	self.hitstop = math.max(self.hitstop, math.clamp(seconds, 0, 0.35))
end

local function senseThreats(self: Combat, head: Vector3, yaw: number)
	local nearest, direction = math.huge, nil
	for _, target in Targets.list do
		if Targets.valid(target) then
			local to = target.part.Position - head
			local away = math.max(Vector2.new(to.X, to.Z).Magnitude - target.width / 2, 0)
			if away < nearest then
				nearest, direction = away, to
			end
		end
	end
	self.behind = nil
	if not direction or nearest > Rules.ThreatRange then
		self.spacing.target = 0
		return
	end
	local spread = math.clamp((nearest - Rules.CloseRange) / (Rules.FarRange - Rules.CloseRange), 0, 1)
	local spacing = Rules.CloseDistance + (Rules.FarDistance - Rules.CloseDistance) * spread
	local angle = (math.atan2(-direction.X, -direction.Z) - yaw + math.pi) % (math.pi * 2) - math.pi
	if math.abs(angle) > math.rad(Rules.BehindAngle) then
		spacing += Rules.BehindDistance
		self.behind = angle
	end
	self.spacing.target = spacing
end

-- Returns a distance share to add and the yaw (radians) assistance wants to turn this frame.
function Combat.step(self: Combat, dt: number, head: Vector3, yaw: number, looked: boolean): (number, number)
	self.timer = math.max(self.timer - dt, 0)
	self.active = self.forced or self.timer > 0
	if self.focusTimer > 0 then
		self.focusTimer -= dt
		if self.focusTimer <= 0 then
			self.focus.target = 0
		end
	end
	self.focus:step(dt)
	local assist = Settings.get("CombatAssist")
	self.threatClock += dt
	if not self.active then
		self.spacing.target, self.behind = 0, nil
	elseif self.threatClock >= 1 / Rules.ThreatRate then
		self.threatClock = 0
		senseThreats(self, head, yaw)
	end
	self.quiet = if looked then 0 else self.quiet + dt
	local turn = 0
	if self.behind and self.quiet > Rules.CorrectionDelay and assist > 0 then
		local ramp = math.min((self.quiet - Rules.CorrectionDelay) / 0.6, 1)
		turn = math.sign(self.behind) * math.rad(Rules.CorrectionRate) * assist * ramp * dt
	end
	return self.spacing:step(dt) * assist, turn
end

return Combat
