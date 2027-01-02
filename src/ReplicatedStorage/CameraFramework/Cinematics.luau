--!strict
-- Scripted shots. A sequence is data: camera keys, a look-at, timed events and rules for skipping.
-- It only produces a view and a weight; the director blends that over the gameplay camera, so control always returns cleanly.
local Collision = require(script.Parent.Collision)
local Config = require(script.Parent.Config)
local Rules = Config.Cinematic

export type Point = Vector3 | PVInstance
export type Key = {
	Time: number,
	Position: Vector3, -- in the anchor's space
	LookAt: Point?, -- a Vector3 is in the anchor's space; an instance is followed live
	FieldOfView: number?,
	Roll: number?, -- degrees
	In: Vector3?, -- Bezier handles as offsets from Position. Without any, the path is a smooth spline through the keys.
	Out: Vector3?,
}
export type Event = {
	Time: number, Shake: string?, Intensity: number?, Position: Vector3?, Grade: string?, SpeedLines: number?,
	Event: string?, -- any Config.Events name
	Call: (() -> ())?,
}
export type Sequence = {
	Name: string,
	Keys: { Key },
	Duration: number?, -- defaults to the last key
	Priority: (string | number)?, -- a Config.Cinematic.Priorities name or a number
	Anchor: (CFrame | PVInstance)?, -- defaults to the world
	FollowAnchor: boolean?, -- move with the anchor instead of sampling it once
	LookAt: Point?, -- used by keys without their own
	Ease: ("InOut" | "In" | "Out" | "Linear")?,
	BlendIn: number?,
	BlendOut: number?,
	Letterbox: boolean?,
	Focus: { Radius: number?, Strength: number? }?, -- depth of field on the look-at point
	Look: any?, -- environment preset name held during the shot
	Events: { Event }?,
	Skippable: boolean?, -- default true
	InterruptOnMove: boolean?,
	InterruptOnDamage: boolean?,
	AvoidWalls: boolean?, -- keep clear sight to the player or the look-at point, including while blending in and out
}
export type EndReason = "Finished" | "Skipped" | "Interrupted" | "Cancelled" | "Replaced" | "CharacterLost"
export type Handle = {
	name: string, priority: number, playing: boolean, ended: RBXScriptSignal<EndReason>, cancel: (self: Handle) -> (),
}

local Cinematics = {}
Cinematics.__index = Cinematics
type Playing = {
	sequence: Sequence, handle: any, signal: BindableEvent, priority: number, duration: number, time: number,
	events: { Event }, nextEvent: number, anchor: CFrame, ending: boolean,
	from: CFrame?, fromView: number, cross: number, turn: number?, arc: number?,
}
export type Cinematics = typeof(setmetatable(
	{} :: {
		collision: Collision.Collision, current: Playing?, weight: number, blend: number,
		cframe: CFrame, view: number, focusDistance: number?, subject: Vector3,
		onStart: ((sequence: Sequence) -> ())?, onEnd: ((sequence: Sequence, reason: EndReason) -> ())?, onEvent: ((event: Event) -> ())?,
	},
	Cinematics
))

function Cinematics.new(collision: Collision.Collision): Cinematics
	return setmetatable({
		collision = collision, current = nil :: Playing?, weight = 0, blend = 1,
		cframe = CFrame.identity, view = Config.View.FieldOfView, focusDistance = nil :: number?, subject = Vector3.zero,
		onStart = nil :: ((Sequence) -> ())?, onEnd = nil :: ((Sequence, EndReason) -> ())?, onEvent = nil :: ((Event) -> ())?,
	}, Cinematics)
end

local function priorityOf(sequence: Sequence): number
	local priority = sequence.Priority
	if type(priority) == "string" then
		return (Rules.Priorities :: any)[priority] or error(`Unknown cinematic priority {priority}`)
	end
	return priority or Rules.Priorities.Ambient
end

local function anchorOf(anchor: (CFrame | PVInstance)?): CFrame
	if typeof(anchor) == "CFrame" then
		return anchor
	elseif anchor then
		return (anchor :: PVInstance):GetPivot()
	end
	return CFrame.identity
end

local function resolve(point: Point, anchor: CFrame): Vector3
	return if typeof(point) == "Vector3" then anchor:PointToWorldSpace(point) else (point :: PVInstance):GetPivot().Position
end

local function finish(self: Cinematics, playing: Playing, reason: EndReason, blendOut: number)
	if playing.ending then
		return
	end
	playing.ending = true
	playing.handle.playing = false
	self.blend = math.max(blendOut, 1e-3)
	if self.onEnd then
		self.onEnd(playing.sequence, reason)
	end
	playing.signal:Fire(reason)
	playing.signal:Destroy()
end

-- Plays a sequence, or returns nil when something more important is on screen. Equal priority takes over.
function Cinematics.play(self: Cinematics, sequence: Sequence): Handle?
	assert(#sequence.Keys > 0, "A cinematic needs at least one key")
	local priority = priorityOf(sequence)
	local current = self.current
	if current and not current.ending and current.priority > priority then
		return nil
	end
	local from, fromView = nil, self.view
	if current then
		finish(self, current, "Replaced", 1)
		from = self.cframe
	end
	local events = table.clone(sequence.Events or {})
	table.sort(events, function(a, b)
		return a.Time < b.Time
	end)
	local signal = Instance.new("BindableEvent")
	local playing: Playing = {
		sequence = sequence, handle = nil, signal = signal, priority = priority,
		duration = math.max(sequence.Duration or sequence.Keys[#sequence.Keys].Time, 0.05), time = 0,
		events = events, nextEvent = 1, anchor = anchorOf(sequence.Anchor), ending = false,
		from = from, fromView = fromView, cross = if from then 0 else 1, turn = nil, arc = nil,
	}
	playing.handle = {
		name = sequence.Name, priority = priority, playing = true, ended = signal.Event,
		cancel = function()
			if self.current == playing then
				self:stop("Cancelled")
			end
		end,
	}
	self.current = playing
	self.blend = math.max(sequence.BlendIn or Rules.BlendIn, 1e-3)
	if self.onStart then
		self.onStart(sequence)
	end
	return playing.handle
end

function Cinematics.stop(self: Cinematics, reason: EndReason)
	local playing = self.current
	if playing and not playing.ending then
		local sequence = playing.sequence
		finish(self, playing, reason, if reason == "Finished" then sequence.BlendOut or Rules.BlendOut
			elseif reason == "CharacterLost" then Rules.DeathBlend
			else Rules.CancelBlend)
	end
end

function Cinematics.playing(self: Cinematics): Sequence?
	local playing = self.current
	return if playing and not playing.ending then playing.sequence else nil
end

function Cinematics.skip(self: Cinematics)
	local sequence = self:playing()
	if sequence and sequence.Skippable ~= false then
		self:stop("Skipped")
	end
end

function Cinematics.elapsed(self: Cinematics): number
	return if self.current then self.current.time else 0
end

local EASE = {
	InOut = function(x: number) return x * x * (3 - 2 * x) end,
	In = function(x: number) return x * x end,
	Out = function(x: number) return 1 - (1 - x) * (1 - x) end,
	Linear = function(x: number) return x end,
}

local function shotClock(playing: Playing): number
	return EASE[playing.sequence.Ease or "InOut"](math.clamp(playing.time / playing.duration, 0, 1)) * playing.duration
end

local function hermite(a: number, b: number, c: number, d: number, keys: { Key }, value: (Key) -> Vector3, i: number, t: number): Vector3
	-- a..d are key times around segment i. Tangents follow the neighbours, so speed stays even through uneven timing.
	local p1, p2 = value(keys[i]), value(keys[i + 1])
	local p0 = if keys[i - 1] then value(keys[i - 1]) else p1
	local p3 = if keys[i + 2] then value(keys[i + 2]) else p2
	local span = c - b
	local m1 = (p2 - p0) * (span / math.max(c - a, 1e-4))
	local m2 = (p3 - p1) * (span / math.max(d - b, 1e-4))
	local t2, t3 = t * t, t * t * t
	return p1 * (2 * t3 - 3 * t2 + 1) + m1 * (t3 - 2 * t2 + t) + p2 * (3 * t2 - 2 * t3) + m2 * (t3 - t2)
end

local function keyPosition(key: Key): Vector3
	return key.Position
end

local function near(angle: number, reference: number): number
	return reference + (angle - reference + math.pi) % (math.pi * 2) - math.pi
end

-- Blends two views with a level horizon. When both sit close to the subject the lens travels round it, never through it.
-- turn and arc are the angles returned last frame: passing them back keeps a near-180 degree blend from changing its mind.
function Cinematics.mix(a: CFrame, b: CFrame, w: number, subject: Vector3, turn: number?, arc: number?): (CFrame, number, number)
	local ax, ay, az = a:ToOrientation()
	local bx, by, bz = b:ToOrientation()
	local offsetA, offsetB = a.Position - subject, b.Position - subject
	local flatA, flatB = Vector2.new(offsetA.X, offsetA.Z), Vector2.new(offsetB.X, offsetB.Z)
	local angleA = math.atan2(flatA.X, flatA.Y)
	local around = near(math.atan2(flatB.X, flatB.Y) - angleA, arc or 0)
	-- The view turns the same way round as the lens, so the subject stays in frame.
	local yaw = near(by - ay, turn or (if math.abs(around) > 1.5 then around else 0))
	local rotation = CFrame.fromOrientation(ax + (bx - ax) * w, ay + yaw * w, az + near(bz - az, 0) * w)

	local straight = a.Position:Lerp(b.Position, w)
	local far = math.max(offsetA.Magnitude, offsetB.Magnitude)
	local share = math.clamp((Rules.ArcFar - far) / (Rules.ArcFar - Rules.ArcNear), 0, 1)
	if share > 0 then
		local angle = angleA + around * w
		local radius = flatA.Magnitude + (flatB.Magnitude - flatA.Magnitude) * w
		local curved = Vector3.new(subject.X + math.sin(angle) * radius, straight.Y, subject.Z + math.cos(angle) * radius)
		straight = straight:Lerp(curved, share)
	end
	return rotation + straight, yaw, around
end

-- Path position in anchor space. Kept free of services so it can be tested alone.
function Cinematics.samplePath(keys: { Key }, time: number): (Vector3, number, number)
	local count = #keys
	if count == 1 or time <= keys[1].Time then
		return keys[1].Position, 1, 0
	elseif time >= keys[count].Time then
		return keys[count].Position, math.max(count - 1, 1), 1
	end
	local i = 1
	while keys[i + 1].Time < time do
		i += 1
	end
	local a, b = keys[i], keys[i + 1]
	local t = (time - a.Time) / math.max(b.Time - a.Time, 1e-4)
	if a.Out or b.In then
		local c1, c2 = a.Position + (a.Out or Vector3.zero), b.Position + (b.In or Vector3.zero)
		local u = 1 - t
		return a.Position * (u * u * u) + c1 * (3 * u * u * t) + c2 * (3 * u * t * t) + b.Position * (t * t * t), i, t
	end
	local before = if keys[i - 1] then keys[i - 1].Time else a.Time
	local after = if keys[i + 2] then keys[i + 2].Time else b.Time
	return hermite(before, a.Time, b.Time, after, keys, keyPosition, i, t), i, t
end

local function evaluate(self: Cinematics, playing: Playing)
	local sequence, keys = playing.sequence, playing.sequence.Keys
	if sequence.FollowAnchor and sequence.Anchor then
		playing.anchor = anchorOf(sequence.Anchor)
	end
	local anchor = playing.anchor
	local time = shotClock(playing)
	local localPosition, i, t = Cinematics.samplePath(keys, time)
	local position = anchor:PointToWorldSpace(localPosition)
	local a, b = keys[i], keys[math.min(i + 1, #keys)]
	local blend = t * t * (3 - 2 * t)

	local ahead = Vector3.new(0, 0, -20)
	local function lookOf(key: Key): Vector3
		local point = key.LookAt or sequence.LookAt
		return if point then resolve(point, anchor) else anchor:PointToWorldSpace(key.Position + ahead)
	end
	local look = lookOf(a):Lerp(lookOf(b), blend)
	if sequence.AvoidWalls then
		-- Measured from the player or the look-at point, whichever is nearer: the longer line crosses more of the room.
		local from = if (position - self.subject).Magnitude < (position - look).Magnitude then self.subject else look
		position = self.collision:guard(from, position, 0.4)
	end
	local direction = look - position
	local up = if math.abs(direction.Unit.Y) > 0.999 then anchor.LookVector else Vector3.yAxis
	local roll = (a.Roll or 0) + ((b.Roll or 0) - (a.Roll or 0)) * blend
	local cframe = if direction.Magnitude > 1e-3 then CFrame.lookAt(position, look, up) else CFrame.new(position)
	cframe *= CFrame.Angles(0, 0, math.rad(roll))
	local base = Config.View.FieldOfView
	local view = (a.FieldOfView or base) + ((b.FieldOfView or base) - (a.FieldOfView or base)) * blend

	if playing.from and playing.cross < 1 then -- cross-fade out of the shot this one replaced
		local x = EASE.InOut(playing.cross)
		cframe, playing.turn, playing.arc = Cinematics.mix(playing.from, cframe, x, self.subject, playing.turn, playing.arc)
		view = playing.fromView + (view - playing.fromView) * x
	end
	self.cframe, self.view = cframe, view
	self.focusDistance = if sequence.Focus then direction.Magnitude else nil
end

-- Returns the blend weight. cframe and view hold the shot while it is above zero.
function Cinematics.step(self: Cinematics, dt: number): number
	local playing = self.current
	if not playing then
		return 0
	end
	if playing.ending then
		self.weight = math.max(self.weight - dt / self.blend, 0)
		if self.weight <= 0 then
			self.current, self.focusDistance = nil, nil
			return 0
		end
	else
		playing.time += dt
		self.weight = math.min(self.weight + dt / self.blend, 1)
		playing.cross = math.min(playing.cross + dt / self.blend, 1)
		local clock = shotClock(playing) -- the same eased clock the keys use, so an event stays on its key
		local due = playing.events[playing.nextEvent]
		while due and due.Time <= clock do
			playing.nextEvent += 1
			if self.onEvent then
				self.onEvent(due)
			end
			due = playing.events[playing.nextEvent]
		end
		if playing.time >= playing.duration then
			self:stop("Finished")
		end
	end
	evaluate(self, playing)
	local w = self.weight
	return w * w * w * (w * (w * 6 - 15) + 10)
end

return Cinematics
