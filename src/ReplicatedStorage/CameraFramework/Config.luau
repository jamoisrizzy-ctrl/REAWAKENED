--!strict
-- Every tunable of the camera lives here. Distances are studs, angles degrees, frequencies Hz, times seconds.
-- "Peak" values are the displacement a kick actually reaches before it springs back.
local V = Vector3.new

local Config = {}

Config.Tags = {
	Target = "CameraTarget", -- models or parts the player may lock on to
	Ignore = "CameraIgnore", -- solid parts the camera may pass through, such as invisible gameplay barriers
	Gate = "DungeonGate", -- same tag and attributes GateVFX and the environment system use
}

Config.View = {
	MinPitch = -78,
	MaxPitch = 78,
	DefaultZoom = 11.5,
	MinZoom = 5, -- zooming in past this enters first person
	MaxZoom = 28,
	ZoomCurve = 0.05, -- wheel steps grow with distance
	ZoomFrequency = 2.4,
	HeadHeight = 1.5, -- R6 head centre above the root centre
	FieldOfView = 70,
	MinFieldOfView = 40,
	MaxFieldOfView = 96,
	TeleportDistance = 24, -- a jump this large in one frame cuts instead of gliding
}

-- Framing per mode. Distance multiplies the player's own zoom; the rest is added. Shoulder is scaled down when zoomed in.
export type Framing = { Priority: number, Distance: number, Shoulder: number, Height: number, FieldOfView: number, Frequency: number }
Config.Modes = {
	Explore = { Priority = 1, Distance = 1, Shoulder = 0.75, Height = 0.35, FieldOfView = 0, Frequency = 0.9 },
	MouseLock = { Priority = 1, Distance = 0.96, Shoulder = 1.75, Height = 0.45, FieldOfView = 0, Frequency = 1.3 },
	Combat = { Priority = 2, Distance = 0.94, Shoulder = 1.7, Height = 0.45, FieldOfView = -2, Frequency = 1.1 },
	LockOn = { Priority = 3, Distance = 0.98, Shoulder = 2, Height = 0.6, FieldOfView = -1, Frequency = 1.1 },
	FirstPerson = { Priority = 4, Distance = 1, Shoulder = 0, Height = 0, FieldOfView = 4, Frequency = 1.6 },
	Cinematic = { Priority = 5, Distance = 1, Shoulder = 0.75, Height = 0.35, FieldOfView = 0, Frequency = 0.9 },
} :: { [string]: Framing }

-- Inertia moves and rolls the camera. It never delays where the player is aiming.
Config.Inertia = {
	VelocityFrequency = 4,
	FollowFrequency = 0.75, -- how long the camera takes to accept a new speed
	FollowSeconds = 0.075, -- studs of trail per stud/s of unaccepted speed
	FollowMax = 1.5,
	LeadSeconds = 0.05, -- shifts toward sideways travel so there is room to look into
	LeadMax = 1.3,
	LeadFrequency = 0.8,
	VerticalFrequency = 3.6, -- swallows stairs and kerbs
	VerticalAirCarry = 0.9, -- below 1 the camera trails a jump slightly
	VerticalMax = 2.2,
	TurnFrequency = 2.6,
	TurnTrail = 0.022, -- seconds the orbit position trails a turn
	TurnTrailMax = 0.7, -- studs
	TurnBank = 0.0085, -- degrees of roll per degree/s of turning
	StrafeBank = 0.03, -- degrees of roll per stud/s of sideways travel
	BankMax = 2,
	PitchPerAcceleration = 0.055, -- degrees of nod per stud/s of unaccepted forward speed
}

Config.Idle = { BreathRate = 0.24, Height = 0.03, Pitch = 0.1, Sway = 0.02, FadeFrequency = 0.6 }

-- Bob follows the playing clip: feet land at stride phase 0 (right) and 0.5 (left).
export type Gait = { Distance: number, FieldOfView: number, Vertical: number, Sway: number, Pitch: number, Roll: number }
Config.Gaits = {
	Idle = { Distance = 0, FieldOfView = 0, Vertical = 0, Sway = 0, Pitch = 0, Roll = 0 },
	Walk = { Distance = 0.1, FieldOfView = 0, Vertical = 0.035, Sway = 0.03, Pitch = 0.06, Roll = 0.08 },
	Run = { Distance = 0.5, FieldOfView = 1.5, Vertical = 0.055, Sway = 0.045, Pitch = 0.1, Roll = 0.13 },
	Sprint = { Distance = 1.9, FieldOfView = 8, Vertical = 0.085, Sway = 0.065, Pitch = 0.16, Roll = 0.22 },
} :: { [string]: Gait }
Config.Bob = {
	Settle = 0.06, -- stride fraction between foot contact and the lowest point
	FadeFrequency = 1.6,
	FallbackStride = 7, -- studs per full stride when no movement clip is playing
	FirstPersonScale = 1.35,
}
Config.GaitFrequency = 0.85 -- how fast distance and field of view follow a gait change

Config.Air = {
	TakeoffDip = -0.2, -- studs
	TakeoffPull = 0.55,
	TakeoffPitch = -0.5,
	RisePitch = 1.4, -- look up a little while climbing
	FallPitch = -3.2, -- look down toward the landing
	PitchFrequency = 1.1,
	FallStart = 45, -- downward studs/s where fall effects begin (a flat jump peaks near 53)
	FallFull = 150,
	FallFieldOfView = 11,
	FallDistance = 2.4,
	FallRumble = 0.55, -- intensity of the FallWind shake at full speed
	UnstableScale = 1.6, -- while Fall_Unstable plays
	ForwardPull = 0.8, -- extra distance while Fall_Forward plays
}

-- Tiers share the speeds of MovementAnimations.Config.Air.Landings, so the camera agrees with the animation.
Config.Landing = {
	MinSpeed = 14,
	Light = { Speed = 0, Dip = -0.16, Pitch = -0.35, Roll = 0, FieldOfView = 0, Shake = nil :: string? },
	Medium = { Speed = 68, Dip = -0.5, Pitch = -1.1, Roll = 0.25, FieldOfView = -1.5, Shake = "LandMedium" :: string? },
	Heavy = { Speed = 105, Dip = -0.95, Pitch = -2, Roll = 0.6, FieldOfView = -3.5, Shake = "LandHeavy" :: string? },
	GrowSpeed = 90, -- studs/s past a tier's start that adds up to GrowScale
	GrowScale = 0.35,
}

-- Springs that carry every one-off reaction back to rest.
Config.Kicks = {
	Position = { Frequency = 1.9, Damping = 0.62 },
	Rotation = { Frequency = 2.3, Damping = 0.6 },
	FieldOfView = { Frequency = 1.5, Damping = 0.85 },
	Distance = { Frequency = 1.2, Damping = 0.9 },
	MaxPosition = 1.6,
	MaxRotation = 5,
}

Config.Collision = {
	Radius = 0.55,
	PivotRadius = 0.6, -- a little over Radius, so the arm never starts inside a wall
	MinDistance = 0.9,
	HoldTime = 0.22, -- stays in this long after the way clears
	Recover = 3.2, -- per second
	ShoulderRecover = 5,
	SoftIn = 8,
	ForesightSeconds = 0.34, -- how far ahead it looks for walls
	ForesightTurn = 0.7, -- radians
	WhiskerSpread = 0.24, -- sideways reach as a share of distance
	WhiskerSlack = 0.55, -- 0 follows the side wall fully, 1 ignores it
	LargeLimb = 12,
	MaxIgnored = 96,
	ThinThickness = 2, -- posts and poles; street lamps are 1.2 studs square, so 1.7 corner to corner
	ThinClearance = 1.4,
	ThinSpread = 1.9,
	FadeStart = 3, -- the character fades out between these lens distances
	FadeEnd = 1.3,
}

-- Rooms and streets, sensed with one short ray at a time.
Config.World = {
	ProbeRate = 15,
	ProbeRange = 60,
	CeilingNear = 11,
	CeilingFar = 30,
	RoomNear = 12,
	RoomFar = 42,
	AlleyNear = 5,
	AlleyFar = 13,
	OpenNear = 32,
	OpenFar = 56,
	BlendFrequency = 0.35,
	EnclosedDistance = -0.34, -- share of distance
	EnclosedFieldOfView = 1.5,
	OpenDistance = 0.07,
	OpenFieldOfView = 2,
}

-- Driven only by parts tagged DungeonGate and their State attribute ("Stable" or "Unstable").
Config.Gate = {
	CheckRate = 5,
	NearRadii = 1.3,
	FarRadii = 5.5,
	StableWeight = 0.5,
	UnstableWeight = 1,
	Distance = -0.16,
	FieldOfView = -4,
	VibrationRadii = 4,
	Frequency = 0.5,
	ActivationPush = 1.3, -- studs the camera is pushed back when a gate turns Unstable
}

Config.Shake = {
	MaxSources = 10,
	MaxPosition = 0.85,
	MaxRotation = 3.2,
	Ducking = 0.55,
	Presets = {
		LightImpact = { Position = V(0.05, 0.06, 0.03), Rotation = V(0.3, 0.3, 0.25), Frequency = 13, Attack = 0.01, Hold = 0, Decay = 0.16, Priority = 2 },
		HeavyImpact = { Position = V(0.16, 0.2, 0.1), Rotation = V(0.9, 0.8, 0.8), Frequency = 11, Attack = 0.012, Hold = 0.03, Decay = 0.34, Priority = 4 },
		CriticalHit = { Position = V(0.2, 0.22, 0.14), Rotation = V(1.1, 1, 1.3), Frequency = 14, Attack = 0.01, Hold = 0.04, Decay = 0.38, Priority = 5 },
		SwordClash = { Position = V(0.09, 0.07, 0.04), Rotation = V(0.5, 0.7, 0.7), Frequency = 19, Attack = 0.006, Hold = 0.02, Decay = 0.2, Priority = 3 },
		GroundSlam = { Position = V(0.2, 0.5, 0.14), Rotation = V(1.5, 0.7, 1), Frequency = 8, Attack = 0.02, Hold = 0.06, Decay = 0.6, Priority = 6, Radius = 90, FullRadius = 14 },
		Explosion = { Position = V(0.4, 0.45, 0.3), Rotation = V(1.8, 1.4, 1.7), Frequency = 10, Attack = 0.015, Hold = 0.08, Decay = 0.75, Priority = 7, Radius = 130, FullRadius = 18 },
		GateActivation = { Position = V(0.16, 0.22, 0.12), Rotation = V(0.7, 0.6, 0.8), Frequency = 5.5, Attack = 0.5, Hold = 0.9, Decay = 1.5, Priority = 5, Radius = 150, FullRadius = 25 },
		GateUnstable = { Position = V(0.02, 0.025, 0.015), Rotation = V(0.1, 0.1, 0.13), Frequency = 7, Attack = 0.6, Hold = math.huge, Decay = 0.5, Priority = 1 },
		BossFootstep = { Position = V(0.05, 0.28, 0.04), Rotation = V(0.7, 0.15, 0.35), Frequency = 6, Attack = 0.02, Hold = 0.02, Decay = 0.42, Priority = 3, Radius = 140, FullRadius = 20 },
		BossRoar = { Position = V(0.18, 0.18, 0.12), Rotation = V(0.8, 0.8, 1.1), Frequency = 16, Attack = 0.25, Hold = 1.1, Decay = 0.9, Priority = 6, Radius = 180, FullRadius = 30 },
		BossPresence = { Position = V(0.03, 0.04, 0.02), Rotation = V(0.12, 0.1, 0.14), Frequency = 2.6, Attack = 0.8, Hold = math.huge, Decay = 0.8, Priority = 1 },
		Destruction = { Position = V(0.34, 0.5, 0.3), Rotation = V(1.5, 1, 1.5), Frequency = 7, Attack = 0.1, Hold = 1.2, Decay = 1.8, Priority = 7, Radius = 240, FullRadius = 40 },
		LandMedium = { Position = V(0.05, 0.1, 0.03), Rotation = V(0.4, 0.2, 0.35), Frequency = 10, Attack = 0.01, Hold = 0, Decay = 0.24, Priority = 2 },
		LandHeavy = { Position = V(0.14, 0.3, 0.1), Rotation = V(1, 0.5, 0.9), Frequency = 9, Attack = 0.01, Hold = 0.05, Decay = 0.45, Priority = 4 },
		FallWind = { Position = V(0.07, 0.07, 0.03), Rotation = V(0.3, 0.25, 0.45), Frequency = 5, Attack = 0.3, Hold = math.huge, Decay = 0.3, Priority = 1 },
	},
}

Config.Combat = {
	Linger = 5, -- seconds without combat events before the framing relaxes
	ThreatRange = 45,
	ThreatRate = 5,
	CloseRange = 7,
	FarRange = 26,
	CloseDistance = -0.05, -- share of distance with an enemy on top of the player
	FarDistance = 0.16,
	BehindAngle = 105, -- an enemy past this angle from the view counts as behind
	BehindDistance = 0.14,
	CorrectionDelay = 0.9, -- seconds of no camera input before assistance may turn the view
	CorrectionRate = 55, -- degrees/s at full assistance
	AutoDamage = true, -- react to real health loss when combat code sends no DamageTaken event
	AutoDamageMin = 0.02, -- share of max health
	AutoDamageFull = 0.35,
}

-- One row per combat hook. Every field is optional.
-- Rotation: kick in degrees (pitch, yaw, roll). Push: kick in studs (right, up, back). Side flips yaw and roll with the direction.
-- Focus: eased tightening held until the Release event or Hold seconds. Quiet rows do not count as being in combat.
export type Event = {
	Rotation: Vector3?, Push: Vector3?, FieldOfView: number?, Distance: number?, Shake: string?, Intensity: number?,
	Focus: number?, Hold: number?, Release: boolean?, SpeedLines: number?, Grade: string?, Directional: boolean?, Quiet: boolean?, Hitstop: number?,
}
Config.Events = {
	LightAttack = { Rotation = V(-0.35, 0.45, 0.35), Push = V(0, 0, -0.1), Directional = true },
	HeavyAttack = { Rotation = V(-0.9, 1, 1), Push = V(0, -0.06, -0.32), FieldOfView = 2.5, Directional = true },
	SwordSwing = { Rotation = V(-0.25, 0.8, 0.9), Push = V(0.06, 0, -0.1), Directional = true },
	FastAttack = { Rotation = V(-0.2, 0.35, 0.3), FieldOfView = 3.5, Directional = true },
	LightHit = { Rotation = V(0.3, 0, 0), Shake = "LightImpact" },
	HeavyHit = { Rotation = V(0.9, 0, 0.4), Push = V(0, -0.1, 0.16), FieldOfView = -3, Shake = "HeavyImpact" },
	CriticalHit = { Rotation = V(1.1, 0, 0.9), Push = V(0, -0.08, -0.3), FieldOfView = -6, Shake = "CriticalHit", Grade = "Impact" },
	SwordClash = { Rotation = V(0.3, 0.4, 0.5), Push = V(0, 0, 0.2), Shake = "SwordClash", Directional = true },
	SkillCharge = { Focus = 1, Hold = 3 },
	SkillRelease = { Release = true, Rotation = V(0.8, 0, 0), Push = V(0, 0, 0.4), FieldOfView = 7, Shake = "HeavyImpact" },
	MagicCharge = { Focus = 0.7, Hold = 3 },
	MagicRelease = { Release = true, Rotation = V(0.6, 0, 0), Push = V(0, 0.05, 0.35), FieldOfView = 4, Shake = "LightImpact" },
	EnemyAttack = { Rotation = V(0.2, 0.2, 0.2), Directional = true },
	DamageTaken = { Rotation = V(0.9, 1.1, 1.4), Push = V(0.16, -0.05, 0.1), Shake = "LightImpact", Directional = true },
	BossAttack = { Rotation = V(0.5, 0, 0.3), Push = V(0, 0, 0.3), Shake = "HeavyImpact" },
	BossFootstep = { Shake = "BossFootstep", Quiet = true },
	BossRoar = { Shake = "BossRoar", FieldOfView = 5, Push = V(0, 0, 0.5) },
	GroundSlam = { Shake = "GroundSlam", Push = V(0, -0.3, 0), Rotation = V(-0.9, 0, 0) },
	Explosion = { Shake = "Explosion", Quiet = true },
	Destruction = { Shake = "Destruction", Quiet = true },
	PowerImpact = { Rotation = V(-1.8, 0, 1.3), Push = V(0, -0.35, -0.5), FieldOfView = -8, Shake = "CriticalHit", Grade = "Impact", Hitstop = 0.07 },
	Dodge = { Rotation = V(0, 0, 1.6), FieldOfView = 5, Distance = 0.9, Directional = true },
	PerfectDodge = { Rotation = V(-0.6, 0, 2.2), FieldOfView = -9, Distance = -1.6, Grade = "PerfectDodge", SpeedLines = 0.8, Directional = true, Hitstop = 0.12 },
	SpeedBurst = { FieldOfView = 9, Distance = 1.8, SpeedLines = 1, Quiet = true },
} :: { [string]: Event }

-- Movement dashes announced by MovementGameplay.Signals.
Config.Dash = { FieldOfView = 7, Distance = 1.5, SideRoll = 1.7, BackPull = 0.7, SpeedLines = 0.75 }

Config.Focus = { Distance = -0.24, FieldOfView = -9, Shoulder = 0.3, Frequency = 0.9 }

Config.LockOn = {
	Range = 70,
	BreakRange = 95,
	AcquireAngle = 75, -- targets further than this from the view are never picked
	SightGrace = 2.5, -- seconds a target may stay hidden
	SightRate = 5,
	GripSeconds = 0.45, -- acquisition eases in over this time
	Stiffness = 6.5,
	MaxTurn = 230, -- degrees/s, so a target behind the player swings round instead of snapping
	PitchBias = -9, -- looks down slightly at equal height
	MinPitch = -48,
	MaxPitch = 26,
	FreeLook = 65, -- the player can always look this far away from the target
	FreeReturnDelay = 0.45,
	FreeReturn = 2.2,
	FlickAngle = 24, -- degrees within FlickWindow that switches target
	FlickWindow = 0.14,
	SwitchCooldown = 0.4,
	SeparationStart = 9,
	SeparationScale = 0.13,
	SeparationMax = 5,
	HeightScale = 0.18,
}

-- Framing for giants. Lift tilts the lens without lowering the camera into the ground.
Config.Boss = {
	MinHeight = 16, -- taller targets use this framing, as does any target with a true CameraBoss attribute
	AimHeight = 0.64, -- share of the boss's height (override with a CameraAimHeight attribute)
	MaxLift = 19,
	Composition = 0.16, -- share of the view the aim point sits above the centre, which keeps the player's feet in frame
	OrbitShare = 0.25,
	MaxOrbitPitch = 9,
	MinOrbitPitch = -24,
	DistancePerHeight = 0.1,
	MaxDistance = 9,
	FieldOfView = 8,
	Range = 190,
	BreakRange = 240,
	Frequency = 0.55,
	PresenceRange = 90,
	PassiveAngle = 65, -- without lock-on, framing helps only while the player looks this close to the boss
}

Config.FirstPerson = {
	BlendFrequency = 1.7,
	EyeForward = 0.28,
	EyeUp = 0.12,
	HeadFollow = 0.55, -- share of the animated head motion the eyes inherit
	HeadFrequency = 6,
	LockAt = 0.8, -- blend at which the default camera's own first-person controls take over
	KickScale = 0.6,
}

-- Ctrl lock: the mouse turns the view without holding a button and the character faces where the camera looks.
Config.MouseLook = { Enabled = true }

Config.Effects = {
	LetterboxAspect = 2.35,
	LetterboxFrequency = 1.1,
	SpeedLines = 16,
	SpeedLineFade = 2.6,
	Grades = {
		Impact = { Brightness = 0.06, Contrast = 0.16, Saturation = -0.3, Attack = 0.02, Decay = 0.22 },
		PerfectDodge = { Brightness = -0.03, Contrast = 0.12, Saturation = -0.55, Attack = 0.05, Decay = 0.6 },
		Awakening = { Brightness = 0.1, Contrast = 0.1, Saturation = -0.15, Attack = 0.25, Decay = 1.2 },
		Tension = { Brightness = -0.03, Contrast = 0.1, Saturation = -0.2, Attack = 0.6, Decay = 1.4 },
	},
}

Config.Cinematic = {
	BlendIn = 0.9,
	BlendOut = 1.1,
	CancelBlend = 0.45,
	DeathBlend = 0.25,
	InterruptGrace = 0.35,
	ArcNear = 30, -- shots this close to the player blend round them; past ArcFar they blend in a straight line
	ArcFar = 60,
	Priorities = { Ambient = 10, Skill = 40, Discovery = 50, Gate = 60, Boss = 80, Story = 100 },
}

-- Multipliers chosen by the effect presets in the settings menu.
Config.Presets = {
	Low = { Shake = 0.35, HeadBob = 0.3, Inertia = 0.5, Cinematic = 0.4 },
	Medium = { Shake = 0.7, HeadBob = 0.7, Inertia = 0.8, Cinematic = 0.75 },
	High = { Shake = 1, HeadBob = 1, Inertia = 1, Cinematic = 1 },
	Cinematic = { Shake = 1.25, HeadBob = 1.25, Inertia = 1.25, Cinematic = 1.25 },
}
Config.PresetOrder = { "Low", "Medium", "High", "Cinematic" }
Config.DefaultPreset = "Medium"
-- Applied on top of everything while Motion reduction is on.
Config.ReducedMotion = { Shake = 0, HeadBob = 0, Inertia = 0.2, Cinematic = 0.15 }

return Config
