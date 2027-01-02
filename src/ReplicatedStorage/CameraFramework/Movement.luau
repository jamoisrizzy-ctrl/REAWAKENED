--!strict
-- Reads the character's real motion and the clips MovementAnimator is playing, and turns them into camera motion.
-- Never changes movement or animation.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(script.Parent.Config)
local Kicks = require(script.Parent.Kicks)
local Settings = require(script.Parent.Settings)
local Shake = require(script.Parent.Shake)
local Spring = require(script.Parent.Spring)

local State = Enum.HumanoidStateType
local AIR = { [State.Freefall] = true, [State.Jumping] = true }
local TAU = math.pi * 2

-- Stride timing and landing speeds come from the animation system, so there is one source of truth.
local clips: { [string]: any } = {}
local tiers = { Light = Config.Landing.Light.Speed, Medium = Config.Landing.Medium.Speed, Heavy = Config.Landing.Heavy.Speed }
local walkMax, runMax = 10, 20
do
	local folder = ReplicatedStorage:FindFirstChild("MovementAnimations")
	local module = folder and folder:FindFirstChild("Config")
	if module and module:IsA("ModuleScript") then
		local animation = (require :: any)(module)
		clips = animation.Clips or clips
		for _, landing in animation.Air and animation.Air.Landings or {} do
			local tier = string.match(landing.Clip, "Land_(%a+)")
			if tier and (tiers :: any)[tier] then
				(tiers :: any)[tier] = landing.Speed
			end
		end
		if animation.Locomotion then
			walkMax, runMax = animation.Locomotion.WalkMax, animation.Locomotion.RunMax
		end
	end
end

local Movement = {}
Movement.__index = Movement
export type Movement = typeof(setmetatable(
	{} :: {
		kicks: Kicks.Kicks, shake: Shake.Shake,
		character: Model?, humanoid: Humanoid?, root: BasePart?, head: BasePart?, animator: Animator?,
		connections: { RBXScriptConnection },
		state: string, gait: string, clip: string?, track: AnimationTrack?, seek: number,
		velocity: Vector3, speed: number, airborne: boolean, airTime: number, fallTime: number, fallSpeed: number, lastLanding: string?,
		phase: number, breath: number, wind: Shake.Source?,
		bob: Spring.Spring<number>, sway: Spring.Spring<number>, nod: Spring.Spring<number>, tilt: Spring.Spring<number>,
		calm: Spring.Spring<number>, airPitch: Spring.Spring<number>,
		gaitDistance: Spring.Spring<number>, gaitView: Spring.Spring<number>, fall: Spring.Spring<number>,
		offset: Vector3, rotation: Vector3, distance: number, fieldOfView: number,
	},
	Movement
))

function Movement.new(kicks: Kicks.Kicks, shake: Shake.Shake): Movement
	local fade = Config.Bob.FadeFrequency
	return setmetatable({
		kicks = kicks, shake = shake,
		character = nil :: Model?, humanoid = nil :: Humanoid?, root = nil :: BasePart?, head = nil :: BasePart?, animator = nil :: Animator?,
		connections = {} :: { RBXScriptConnection },
		state = "Idle", gait = "Idle", clip = nil :: string?, track = nil :: AnimationTrack?, seek = 0,
		velocity = Vector3.zero, speed = 0, airborne = false, airTime = 0, fallTime = 0, fallSpeed = 0, lastLanding = nil :: string?,
		phase = 0, breath = 0, wind = nil :: Shake.Source?,
		bob = Spring.new(0, fade), sway = Spring.new(0, fade), nod = Spring.new(0, fade), tilt = Spring.new(0, fade),
		calm = Spring.new(1, Config.Idle.FadeFrequency), airPitch = Spring.new(0, Config.Air.PitchFrequency),
		gaitDistance = Spring.new(0, Config.GaitFrequency), gaitView = Spring.new(0, Config.GaitFrequency), fall = Spring.new(0, 1.4),
		offset = Vector3.zero, rotation = Vector3.zero, distance = 0, fieldOfView = 0,
	}, Movement)
end

local function stopWind(self: Movement)
	if self.wind then
		self.wind:stop(0.2)
		self.wind = nil
	end
end

local function takeoff(self: Movement)
	local air, strength = Config.Air, Settings.Scale.Inertia
	self.kicks.position:kick(Vector3.new(0, air.TakeoffDip, 0) * strength)
	self.kicks.rotation:kick(Vector3.new(air.TakeoffPitch, 0, 0) * strength)
	self.kicks.distance:kick(air.TakeoffPull * strength)
end

local function land(self: Movement)
	local speed = self.fallSpeed
	if self.fallTime < 0.08 or speed < Config.Landing.MinSpeed then
		return
	end
	local name = if speed >= tiers.Heavy then "Heavy" elseif speed >= tiers.Medium then "Medium" else "Light"
	local tier = (Config.Landing :: any)[name]
	local start = (tiers :: any)[name]
	local scale = Settings.Scale.Inertia
	if name == "Light" then
		scale *= math.clamp(speed / tiers.Medium, 0.2, 1)
	else
		scale *= 1 + math.min((speed - start) / Config.Landing.GrowSpeed, 1) * Config.Landing.GrowScale
	end
	local side = if self.phase < 0.5 then 1 else -1
	self.kicks.position:kick(Vector3.new(0, tier.Dip, 0) * scale)
	self.kicks.rotation:kick(Vector3.new(tier.Pitch, 0, tier.Roll * side) * scale)
	if tier.FieldOfView ~= 0 and Settings.get("DynamicFOV") then
		self.kicks.fieldOfView:kick(tier.FieldOfView * scale)
	end
	if tier.Shake then
		self.shake:play(tier.Shake, { Intensity = scale })
	end
	self.lastLanding = name
end

function Movement.setCharacter(self: Movement, character: Model?)
	for _, connection in self.connections do
		connection:Disconnect()
	end
	table.clear(self.connections)
	stopWind(self)
	self.character, self.humanoid, self.root, self.head, self.animator, self.track, self.clip = character, nil, nil, nil, nil, nil, nil
	self.state, self.gait, self.airborne, self.fallSpeed, self.airTime, self.fallTime = "Idle", "Idle", false, 0, 0, 0
	self.velocity, self.speed = Vector3.zero, 0
	if not character then
		return
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid") :: Humanoid
	self.humanoid = humanoid
	self.root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	self.head = character:FindFirstChild("Head") :: BasePart?
	table.insert(self.connections, humanoid.StateChanged:Connect(function(_, new)
		if new == State.Jumping then
			takeoff(self)
		end
	end))
	local function readClip()
		self.clip = character:GetAttribute("MovementClip") :: string?
		self.track, self.seek = nil, 6
	end
	table.insert(self.connections, character:GetAttributeChangedSignal("MovementClip"):Connect(readClip))
	readClip()
end

-- The animator announces a clip by name; its track is looked up once per change.
local function findTrack(self: Movement): AnimationTrack?
	if self.track or self.seek <= 0 or not self.clip or not clips[self.clip] then
		return self.track
	end
	self.seek -= 1
	local humanoid = self.humanoid
	local animator = self.animator or (humanoid and humanoid:FindFirstChildOfClass("Animator"))
	self.animator = animator
	if animator then
		for _, track in animator:GetPlayingAnimationTracks() do
			if track.Name == self.clip then
				self.track = track
				break
			end
		end
	end
	return self.track
end

-- Stride phase measured from the right foot's strike, exactly as LocomotionController counts it.
local function advanceStride(self: Movement, dt: number)
	local track = findTrack(self)
	local clip = self.clip and clips[self.clip]
	if track and clip and clip.Strike and track.Length > 0 then
		self.phase = (track.TimePosition / track.Length - clip.Strike) % 1
	elseif not (clip and clip.Strike) then
		self.phase = (self.phase + self.speed * dt / Config.Bob.FallbackStride) % 1
	end
end

local function gaitOf(self: Movement): string
	local clip = self.clip
	if clip then
		local family = string.match(clip, "^(%a+)")
		if family == "Walk" or family == "Run" or family == "Sprint" or family == "Idle" then
			return family
		elseif family == "Dash" or family == "Land" then
			return if self.speed < 1 then "Idle" else self.gait
		end
	end
	local speed = self.speed
	return if speed < 0.75 then "Idle" elseif speed <= walkMax then "Walk" elseif speed <= runMax then "Run" else "Sprint"
end

function Movement.step(self: Movement, dt: number, strength: number)
	local humanoid, root = self.humanoid, self.root
	local velocity, state = Vector3.zero, State.None
	if humanoid and root and root.Parent and humanoid.Health > 0 then
		velocity, state = root.AssemblyLinearVelocity, humanoid:GetState()
	end
	self.velocity = velocity
	self.speed = Vector2.new(velocity.X, velocity.Z).Magnitude

	local air = Config.Air
	local airborne = AIR[state] == true
	if airborne then
		self.airTime += dt
		if velocity.Y < 0 then
			self.fallTime += dt
		end
		self.fallSpeed = math.max(-velocity.Y, self.fallSpeed - 400 * dt) -- recent speed, so a slowed fall lands softly
	elseif self.airborne then
		land(self)
		self.airTime, self.fallTime, self.fallSpeed = 0, 0, 0
	end
	self.airborne = airborne

	if not airborne then
		self.gait = gaitOf(self)
	end
	local gait = Config.Gaits[self.gait]
	self.state = if airborne then (if velocity.Y > 2 then "Jump" else "Fall") else self.gait

	-- Footfalls
	local grounded = not airborne and (state == State.Running or state == State.RunningNoPhysics or state == State.Landed)
	if grounded and self.gait ~= "Idle" then
		advanceStride(self, dt)
	end
	self.bob.target = if grounded then gait.Vertical else 0
	self.sway.target = if grounded then gait.Sway else 0
	self.nod.target = if grounded then gait.Pitch else 0
	self.tilt.target = if grounded then gait.Roll else 0
	local bob, sway, nod, tilt = self.bob:step(dt), self.sway:step(dt), self.nod:step(dt), self.tilt:step(dt)
	local step = (self.phase - Config.Bob.Settle) * TAU
	local amount = Settings.Scale.HeadBob * strength
	local dip, side = -math.cos(step * 2), math.cos(step)

	-- Breathing
	self.calm.target = if grounded and self.gait == "Idle" then 1 else 0
	local calm = self.calm:step(dt) * math.min(Settings.Scale.HeadBob, 1)
	self.breath = (self.breath + dt * Config.Idle.BreathRate) % 2 -- two cycles, so the half-rate sway stays continuous
	local inhale, drift = math.sin(self.breath * TAU), math.sin(self.breath * math.pi)

	-- Airborne attitude
	local severity = 0
	if airborne and velocity.Y < 0 then
		severity = math.clamp((-velocity.Y - air.FallStart) / (air.FallFull - air.FallStart), 0, 1)
		severity = severity * severity * (3 - 2 * severity)
	end
	self.fall.target = severity
	local falling = math.max(self.fall:step(dt), 0)
	if airborne then
		self.airPitch.target = if velocity.Y > 0
			then air.RisePitch * math.min(velocity.Y / 50, 1)
			else air.FallPitch * math.min(-velocity.Y / 110, 1)
	else
		self.airPitch.target = 0
	end
	local pitch = self.airPitch:step(dt) * Settings.Scale.Inertia
	if severity > 0.02 then
		if not self.wind then
			self.wind = self.shake:play("FallWind", { Intensity = 0 })
		end
		if self.wind then
			self.wind:setIntensity(severity * air.FallRumble * (if self.clip == "Fall_Unstable" then air.UnstableScale else 1))
		end
	else
		stopWind(self)
	end

	self.gaitDistance.target = gait.Distance + (if airborne and self.clip == "Fall_Forward" then air.ForwardPull else 0)
	self.gaitView.target = gait.FieldOfView
	self.distance = self.gaitDistance:step(dt) + falling * air.FallDistance * Settings.Scale.Cinematic
	self.fieldOfView = self.gaitView:step(dt) + falling * air.FallFieldOfView * Settings.Scale.Cinematic

	self.offset = Vector3.new(
		side * sway * amount + drift * Config.Idle.Sway * calm,
		dip * bob * amount + inhale * Config.Idle.Height * calm,
		0
	)
	self.rotation = Vector3.new(
		-dip * nod * amount + inhale * Config.Idle.Pitch * calm + pitch,
		0,
		-side * tilt * amount
	)
end

return Movement
