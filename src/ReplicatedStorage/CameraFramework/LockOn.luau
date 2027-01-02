--!strict
-- Optional target tracking. It steers the same yaw and pitch the player controls, at a limited speed,
-- and always gives way to the player's own look input.
local Collision = require(script.Parent.Collision)
local Config = require(script.Parent.Config)
local Targets = require(script.Parent.Targets)
local Settings = Config.LockOn
local Boss = Config.Boss

type Target = Targets.Target

local function wrap(angle: number): number
	return (angle + math.pi) % (math.pi * 2) - math.pi
end

local LockOn = {}
LockOn.__index = LockOn
export type LockOn = typeof(setmetatable(
	{} :: {
		collision: Collision.Collision, target: Target?, grip: number, hidden: number, sightClock: number,
		freeYaw: number, freePitch: number, idle: number, flick: number, flickClock: number, cooldown: number,
		distance: number, lift: number, view: number,
		onChanged: ((target: Target?, reason: string) -> ())?,
	},
	LockOn
))

function LockOn.new(collision: Collision.Collision): LockOn
	return setmetatable({
		collision = collision, target = nil :: Target?, grip = 0, hidden = 0, sightClock = 0,
		freeYaw = 0, freePitch = 0, idle = 0, flick = 0, flickClock = 0, cooldown = 0,
		distance = 0, lift = 0, view = 0,
		onChanged = nil :: ((Target?, string) -> ())?,
	}, LockOn)
end

local function sees(self: LockOn, from: Vector3, target: Target): boolean
	local line = Targets.point(target) - from
	local hit = self.collision:cast(from, line, 0)
	return not hit or hit.Instance:IsDescendantOf(target.instance) or hit.Instance == target.instance
		or line.Magnitude - hit.Distance < target.width / 2
end

local function set(self: LockOn, target: Target?, reason: string)
	if target == self.target then
		return
	end
	self.target = target
	self.grip, self.hidden, self.freeYaw, self.freePitch, self.flick, self.cooldown = 0, 0, 0, 0, 0, Settings.SwitchCooldown
	if self.onChanged then
		self.onChanged(target, reason)
	end
end

-- Best candidate near the centre of view. side: -1 or 1 restricts the search to that side of the current target.
local function search(self: LockOn, head: Vector3, yaw: number, side: number?): Target?
	local best, bestScore = nil, math.huge
	local centre = yaw
	local current = self.target
	if side and current then
		local to = Targets.point(current) - head
		centre = math.atan2(-to.X, -to.Z)
	end
	for _, candidate in Targets.list do
		if candidate ~= current and Targets.valid(candidate) then
			local to = Targets.point(candidate) - head
			local away = math.max(Vector2.new(to.X, to.Z).Magnitude - candidate.width / 2, 0)
			local range = if candidate.boss then Boss.Range else Settings.Range
			local angle = math.deg(wrap(math.atan2(-to.X, -to.Z) - centre)) -- positive is to the left
			local allowed = if side then angle * side < -1 and math.abs(angle) < 150 else math.abs(angle) <= Settings.AcquireAngle
			if away <= range and allowed then
				local score = math.abs(angle) + away * 0.6
				if score < bestScore and sees(self, head, candidate) then
					best, bestScore = candidate, score
				end
			end
		end
	end
	return best
end

function LockOn.acquire(self: LockOn, head: Vector3, yaw: number): boolean
	local found = search(self, head, yaw)
	if found then
		set(self, found, "Acquired")
	end
	return found ~= nil
end

function LockOn.lock(self: LockOn, instance: Instance): boolean
	local target = Targets.list[instance] or Targets.add(instance)
	if target and Targets.valid(target) then
		set(self, target, "Acquired")
		return true
	end
	return false
end

function LockOn.release(self: LockOn, reason: string?)
	set(self, nil, reason or "Released")
end

-- side: -1 left, 1 right
function LockOn.switch(self: LockOn, head: Vector3, yaw: number, side: number): boolean
	if not self.target or self.cooldown > 0 then
		return false
	end
	local found = search(self, head, yaw, side)
	if found then
		set(self, found, "Switched")
	end
	return found ~= nil
end

local function stillValid(self: LockOn, dt: number, head: Vector3, target: Target): boolean
	if not Targets.valid(target) then
		self:release("TargetLost")
		return false
	end
	local to = target.part.Position - head
	if Vector2.new(to.X, to.Z).Magnitude - target.width / 2 > (if target.boss then Boss.BreakRange else Settings.BreakRange) then
		self:release("OutOfRange")
		return false
	end
	self.sightClock += dt
	if self.sightClock >= 1 / Settings.SightRate then
		self.hidden = if sees(self, head, target) then 0 else self.hidden + self.sightClock
		self.sightClock = 0
		if self.hidden > Settings.SightGrace then
			self:release("Hidden")
			return false
		end
	end
	return true
end

-- Angles that keep a giant's upper body and the player in frame together.
-- Returns the orbit pitch for the camera arm and how far the lens tilts up beyond it.
function LockOn.frameBoss(head: Vector3, target: Target, fieldOfView: number): (number, number, number)
	local to = target.part.Position - head
	local flat = math.max(Vector2.new(to.X, to.Z).Magnitude, 4)
	local aim = math.deg(math.atan2(to.Y + target.aim, flat))
	local orbit = math.clamp(aim * Boss.OrbitShare + Settings.PitchBias * 0.5, Boss.MinOrbitPitch, Boss.MaxOrbitPitch)
	-- The player hangs near the middle of the orbit, so a lift beyond this would push them out of the bottom of the frame.
	local lift = math.clamp(aim - orbit - fieldOfView * Boss.Composition, 0, math.min(Boss.MaxLift, fieldOfView * 0.36))
	local closeness = 1 - math.clamp((flat - target.width) / Boss.PresenceRange, 0, 1)
	return orbit, lift, math.min(target.height * Boss.DistancePerHeight, Boss.MaxDistance) * closeness
end

-- Takes this frame's player look input and returns the yaw and pitch (radians) to use.
function LockOn.step(self: LockOn, dt: number, head: Vector3, yaw: number, pitch: number, inputYaw: number, inputPitch: number, fieldOfView: number): (number, number)
	self.cooldown = math.max(self.cooldown - dt, 0)
	self.distance, self.lift, self.view = 0, 0, 0
	local target = self.target
	if not target or not stillValid(self, dt, head, target) then
		return yaw, pitch
	end

	-- A quick flick changes target. Slower input looks around and eases back.
	self.flickClock += dt
	self.flick += math.deg(inputYaw)
	if self.flickClock > Settings.FlickWindow then
		self.flickClock, self.flick = 0, 0
	elseif math.abs(self.flick) > Settings.FlickAngle and self.cooldown <= 0 then
		local side = if self.flick > 0 then -1 else 1
		self.flick = 0
		if self:switch(head, yaw, side) then
			return yaw, pitch
		end
	end
	local moved = math.abs(inputYaw) + math.abs(inputPitch) > 1e-4
	self.idle = if moved then 0 else self.idle + dt
	local free = math.rad(Settings.FreeLook)
	self.freeYaw = math.clamp(self.freeYaw + inputYaw, -free, free)
	self.freePitch = math.clamp(self.freePitch + inputPitch, -free * 0.6, free * 0.6)
	if self.idle > Settings.FreeReturnDelay then
		local keep = math.exp(-dt * Settings.FreeReturn)
		self.freeYaw *= keep
		self.freePitch *= keep
	end

	local to = Targets.point(target) - head
	local flat = math.max(Vector2.new(to.X, to.Z).Magnitude, 0.5)
	local wantPitch
	if target.boss then
		local orbit, lift, extra = LockOn.frameBoss(head, target, fieldOfView)
		wantPitch, self.lift, self.distance, self.view = orbit, lift, extra, Boss.FieldOfView
	else
		local closeUp = math.clamp(flat / 8, 0.35, 1) -- height differences mean little at arm's length
		wantPitch = math.clamp(math.deg(math.atan2(to.Y, flat)) * closeUp + Settings.PitchBias, Settings.MinPitch, Settings.MaxPitch)
		self.distance = math.clamp((flat - Settings.SeparationStart) * Settings.SeparationScale + math.abs(to.Y) * Settings.HeightScale, 0, Settings.SeparationMax)
	end

	self.grip = math.min(self.grip + dt / Settings.GripSeconds, 1)
	local ease = self.grip * self.grip * (3 - 2 * self.grip)
	local pull = (1 - math.exp(-dt * Settings.Stiffness)) * ease
	local most = math.rad(Settings.MaxTurn) * dt
	-- Input has already turned the view, so only the remaining error is steered.
	local yawError = if flat > 1 then wrap(math.atan2(-to.X, -to.Z) + self.freeYaw - yaw) else 0
	local pitchError = math.rad(wantPitch) + self.freePitch - pitch
	return yaw + math.clamp(yawError * pull, -most, most), pitch + math.clamp(pitchError * pull, -most, most)
end

return LockOn
