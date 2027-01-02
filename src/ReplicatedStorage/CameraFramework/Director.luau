--!strict
-- The only script that writes the camera. Everything else returns offsets, and they are combined here in one fixed order.
--
-- Each frame:
--   before input   hand the default camera scripts a clean view, without last frame's effects
--   default camera reads mouse, touch, gamepad and keys exactly as it always has
--   after camera   1 look input (sensitivity, invert, lock-on, assistance)   2 framing (mode, zoom, gait, surroundings)
--                  3 pivot with follow inertia   4 collision   5 first-person blend
--                  6 effects: bob, bank, kicks, then shake   7 lens guard   8 field of view   9 cinematic blend
--
-- Aim is never smoothed: inertia only moves and rolls the lens. See README.md for the public API.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local VRService = game:GetService("VRService")

local Cinematics = require(script.Parent.Cinematics)
local Collision = require(script.Parent.Collision)
local Combat = require(script.Parent.Combat)
local Config = require(script.Parent.Config)
local Controls = require(script.Parent.Controls)
local Effects = require(script.Parent.Effects)
local Kicks = require(script.Parent.Kicks)
local LockOn = require(script.Parent.LockOn)
local Movement = require(script.Parent.Movement)
local Settings = require(script.Parent.Settings)
local Shake = require(script.Parent.Shake)
local Spring = require(script.Parent.Spring)
local Targets = require(script.Parent.Targets)
local World = require(script.Parent.World)

local Director = {}
Director.Settings = Settings
Director.Config = Config

local PRE, POST = "CameraFrameworkPrepare", "CameraFrameworkCompose"
local DRIVEN = { [Enum.CameraType.Custom] = true, [Enum.CameraType.Follow] = true, [Enum.CameraType.Track] = true }
local View, Inertia, Modes = Config.View, Config.Inertia, Config.Modes
local TAU = math.pi * 2
local player = Players.LocalPlayer
local gameSettings = UserSettings():GetService("UserGameSettings")

-- Signals ------------------------------------------------------------------------------------------
local function signal(): (BindableEvent, RBXScriptSignal)
	local event = Instance.new("BindableEvent")
	return event, event.Event
end
local modeEvent, cinematicStarted, cinematicEnded, targetEvent, gateEvent, hitstopEvent, menuEvent
modeEvent, Director.ModeChanged = signal() -- (mode, previous)
cinematicStarted, Director.CinematicStarted = signal() -- (name)
cinematicEnded, Director.CinematicEnded = signal() -- (name, reason)
targetEvent, Director.TargetChanged = signal() -- (instance?, reason)
gateEvent, Director.GateStateChanged = signal() -- (part, state)
hitstopEvent, Director.Hitstop = signal() -- (seconds), for animation code that wants to pause its tracks with the camera
menuEvent, Director.MenuRequested = signal()

-- State --------------------------------------------------------------------------------------------
local shake = Shake.new()
local kicks = Kicks.new()
local collision = Collision.new()
local movement = Movement.new(kicks, shake)
local combat = Combat.new(kicks, shake)
local lockOn = LockOn.new(collision)
local cinematics = Cinematics.new(collision)
local world: World.World
local effects: Effects.Effects
local controls: Controls.Controls

local started = false
local connections: { RBXScriptConnection } = {}
local characterConnections: { RBXScriptConnection } = {}
local hand = 0 -- 0 the default camera is on screen, 1 this one is
local clean = CFrame.identity -- the view the default scripts should continue from
local yaw, pitch = 0, 0
local resync = true
local mode = "Explore"
local boss: Targets.Target? = nil
local presence: Shake.Source? = nil
local mouseLook, menuOpen = false, false
local mouseLocked = false -- the lock is in force this frame
local side = 1
local firstPerson = false
local held: string? = nil
local savedMin, savedMax = 0.5, 128
local lastRoot: Vector3? = nil
local anchor = Vector3.zero
local blendTurn: number?, blendArc: number? = nil, nil
local wroteView = View.FieldOfView
local stats = { frames = 0, total = 0, peak = 0 }

local zoom = Spring.new(Settings.get("Distance"), View.ZoomFrequency)
local height = Spring.new(0, Inertia.VerticalFrequency)
local fast = Spring.new(Vector3.zero, Inertia.VelocityFrequency)
local slow = Spring.new(Vector3.zero, Inertia.FollowFrequency)
local lead = Spring.new(Vector3.zero, Inertia.LeadFrequency)
local turn = Spring.new(0, Inertia.TurnFrequency)
local sideSpring = Spring.new(1, 1)
local eyeBlend = Spring.new(0, Config.FirstPerson.BlendFrequency)
local headSpring = Spring.new(Vector3.zero, Config.FirstPerson.HeadFrequency)
local frameDistance = Spring.new(1, 1)
local frameShoulder = Spring.new(Modes.Explore.Shoulder, 1)
local frameHeight = Spring.new(Modes.Explore.Height, 1)
local frameView = Spring.new(0, 1)
local lockDistance = Spring.new(0, 0.8)
local lift = Spring.new(0, Config.Boss.Frequency)
local lockView = Spring.new(0, 0.7)
local reach = Config.View.DefaultZoom -- lens distance actually used last frame

local function wrap(angle: number): number
	return (angle + math.pi) % TAU - math.pi
end

local function soft(value: number, limit: number): number
	return limit * math.tanh(value / limit)
end

local function softVector(value: Vector3, limit: number): Vector3
	local size = value.Magnitude
	return if size > 1e-4 then value * (limit * math.tanh(size / limit) / size) else Vector3.zero
end

local function headPoint(): Vector3
	return anchor + Vector3.yAxis * View.HeadHeight
end

-- Default camera hand-over -------------------------------------------------------------------------
-- Pinning the zoom range keeps the default scripts from zooming themselves. 0.5 switches on their own first person:
-- mouse lock and the character turning with the view.
local function hold(kind: string?)
	if kind == held then
		return
	end
	if held == nil then
		savedMin, savedMax = player.CameraMinZoomDistance, player.CameraMaxZoomDistance
	end
	held = kind
	local min, max = savedMin, savedMax
	if kind == "First" then
		min, max = 0.5, 0.5
	elseif kind == "Third" then
		min, max = View.DefaultZoom, View.DefaultZoom
	end
	if min > player.CameraMaxZoomDistance then -- the range may never be inverted, even for a moment
		player.CameraMaxZoomDistance = max
		player.CameraMinZoomDistance = min
	else
		player.CameraMinZoomDistance = min
		player.CameraMaxZoomDistance = max
	end
end

-- Cameras that belong to someone else are left alone: vehicles, spectating, scripted and VR cameras.
local function mine(camera: Camera): boolean
	local humanoid = movement.humanoid
	return DRIVEN[camera.CameraType] == true and humanoid ~= nil and camera.CameraSubject == humanoid and not VRService.VREnabled
end

-- Character visibility -----------------------------------------------------------------------------
local bodyParts: { BasePart } = {}
local headParts: { [BasePart]: boolean } = {}
local fadeApplied = false

local function indexBody(character: Model)
	table.clear(bodyParts)
	table.clear(headParts)
	for _, part in character:GetDescendants() do
		if part:IsA("BasePart") and not part:FindFirstAncestorOfClass("Tool") and part.Name ~= "HumanoidRootPart" then
			table.insert(bodyParts, part)
			local accessory = part:FindFirstAncestorOfClass("Accessory")
			if part.Name == "Head" then
				headParts[part] = true
			elseif accessory then
				local handle = accessory:FindFirstChild("Handle")
				local mount = handle and handle:FindFirstChildWhichIsA("Attachment")
				-- Hats, hair and face items go with the head. Anything else stays visible with the body.
				headParts[part] = mount ~= nil and (string.find(mount.Name, "Hat") or string.find(mount.Name, "Hair") or string.find(mount.Name, "Face")) ~= nil
			end
		end
	end
end

-- The default scripts hide the whole body using their own camera position, so the real value is put back while either applies.
local function showBody(eye: number, lens: Vector3, defaultReach: number)
	local fade = 0
	if eye < 0.5 then
		local away = (lens - headPoint()).Magnitude
		fade = 1 - math.clamp((away - Config.Collision.FadeEnd) / (Config.Collision.FadeStart - Config.Collision.FadeEnd), 0, 1)
	end
	local inside = eye >= 0.5
	if fade <= 0 and not inside and not fadeApplied and defaultReach > 2.2 then
		return
	end
	fadeApplied = fade > 0 or inside
	for _, part in bodyParts do
		local want = if inside then (if headParts[part] or part.Name == "Torso" then 1 else 0) else fade
		if part.LocalTransparencyModifier ~= want then
			part.LocalTransparencyModifier = want
		end
	end
end

-- Modes --------------------------------------------------------------------------------------------
local function chooseMode(): string
	if cinematics:playing() then
		return "Cinematic"
	elseif firstPerson then
		return "FirstPerson"
	elseif lockOn.target then
		return "LockOn"
	elseif combat.active then
		return "Combat"
	elseif mouseLook then
		return "MouseLock"
	end
	return "Explore"
end

local function updateMode()
	local chosen = chooseMode()
	if chosen ~= mode then
		local previous = mode
		mode = chosen
		local framing = Modes[chosen]
		for _, spring in { frameDistance, frameShoulder, frameHeight, frameView } do
			spring.frequency = framing.Frequency
		end
		frameDistance.target, frameShoulder.target = framing.Distance, framing.Shoulder
		frameHeight.target, frameView.target = framing.Height, framing.FieldOfView
		modeEvent:Fire(chosen, previous)
	end
end

local function setFirstPerson(on: boolean)
	if on and not Settings.get("FirstPerson") then
		return
	end
	if on ~= firstPerson then
		firstPerson = on
		eyeBlend.target = if on then 1 else 0
		if on then
			lockOn:release()
		end
	end
end

-- Ctrl lock. Runs after the default camera, which puts its own mouse and turning rules back every frame.
local function applyMouseLock(on: boolean)
	if on then
		UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
		gameSettings.RotationType = Enum.RotationType.CameraRelative
	end
	if on ~= mouseLocked then
		mouseLocked = on
		controls:setMouseLocked(on)
		if not on then
			gameSettings.RotationType = Enum.RotationType.MovementRelative
		end
	end
end

-- Snaps every follower to the character. Used for spawns and teleports so nothing glides across the map.
local function settle(position: Vector3)
	anchor, lastRoot = position, position
	height:snap(position.Y)
	fast:snap(Vector3.zero)
	slow:snap(Vector3.zero)
	lead:snap(Vector3.zero)
	turn:snap(0)
	collision:reset()
end

-- Frame steps --------------------------------------------------------------------------------------
local function prepare()
	local camera = workspace.CurrentCamera
	if hand > 0 and camera and DRIVEN[camera.CameraType] then
		camera.CFrame = clean
	end
end

-- 1. Look input. Returns the player's own change this frame.
local function readLook(view: CFrame): (number, number)
	local look = view.LookVector
	local rawPitch = math.asin(math.clamp(look.Y, -1, 1))
	local rawYaw = if math.abs(look.Y) < 0.9999 then math.atan2(-look.X, -look.Z) else yaw
	local turned, nodded = wrap(rawYaw - yaw), rawPitch - pitch
	if resync or math.abs(turned) > 1.2 then -- a reset by the default scripts, not a hand on the mouse
		resync = false
		yaw, pitch = rawYaw, rawPitch
		return 0, 0
	end
	if cinematics:playing() then
		return 0, 0
	end
	local sensitivity = Settings.get("Sensitivity")
	turned *= sensitivity
	nodded *= sensitivity * (if Settings.get("InvertY") then -1 else 1)
	yaw = wrap(yaw + turned)
	pitch = math.clamp(pitch + nodded, math.rad(View.MinPitch), math.rad(View.MaxPitch))
	return turned, nodded
end

local function readZoom(dt: number)
	local delta = controls:zoomDelta(dt)
	if delta == 0 or menuOpen or cinematics:playing() then
		return
	end
	local target = zoom.target
	if delta > 0 then
		if firstPerson then
			setFirstPerson(false)
			target = View.MinZoom
		else
			target += delta * (1 + target * View.ZoomCurve)
		end
	else
		target = (target + delta) / (1 - delta * View.ZoomCurve)
		if target < View.MinZoom - 0.6 then
			setFirstPerson(true)
		end
	end
	zoom.target = math.clamp(target, View.MinZoom, View.MaxZoom)
end

-- Framing for a giant that is not locked on: only helps while the player is already looking its way.
local function passiveBoss(dt: number, head: Vector3, fieldOfView: number)
	local target = boss
	if target and not Targets.valid(target) then
		boss, target = nil, nil
	end
	local wantLift, wantDistance, wantView = lockOn.lift, lockOn.distance, lockOn.view
	if target and lockOn.target ~= target then
		local to = target.part.Position - head
		local flat = Vector2.new(to.X, to.Z).Magnitude
		local facing = math.deg(math.abs(wrap(math.atan2(-to.X, -to.Z) - yaw)))
		if flat - target.width / 2 < Config.Boss.Range and facing < Config.Boss.PassiveAngle then
			local weight = 1 - (facing / Config.Boss.PassiveAngle) ^ 2
			local _, up, extra = LockOn.frameBoss(head, target, fieldOfView)
			-- Looking down on purpose cancels the lift.
			local willing = math.clamp(1 + (math.deg(pitch) + 12) / 30, 0, 1)
			wantLift = math.max(wantLift, up * weight * willing)
			wantDistance = math.max(wantDistance, extra * weight)
			wantView = math.max(wantView, Config.Boss.FieldOfView * weight)
		end
	end
	local near = target or (if lockOn.target and lockOn.target.boss then lockOn.target else nil)
	local rumble = 0
	if near then
		local to = near.part.Position - head
		rumble = math.clamp(1 - (Vector2.new(to.X, to.Z).Magnitude - near.width / 2) / Config.Boss.PresenceRange, 0, 1)
	end
	if rumble > 0.05 then
		if not presence or presence.dead then
			presence = shake:play("BossPresence", { Intensity = 0 })
		end
		if presence then
			presence:setIntensity(rumble * rumble)
		end
	elseif presence then
		presence:stop(0.8)
		presence = nil
	end
	lift.target, lockDistance.target, lockView.target = wantLift, wantDistance, wantView
	lift:step(dt)
	lockDistance:step(dt)
	lockView:step(dt)
end

-- 3. Follow. The character's exact position plus a smooth trail, so the two can never jitter against each other.
local function follow(dt: number, root: BasePart?)
	local position = if root and root.Parent then root.Position else lastRoot
	if not position then
		return
	end
	local velocity = movement.velocity
	if not lastRoot or (position - lastRoot).Magnitude > math.max(View.TeleportDistance, velocity.Magnitude * dt * 3) then
		settle(position)
	end
	lastRoot = position
	height.target = position.Y
	local y = height:step(dt, velocity.Y * (if movement.airborne then Inertia.VerticalAirCarry else 1))
	local gap = y - position.Y
	if math.abs(gap) > Inertia.VerticalMax then
		y = position.Y + math.clamp(gap, -Inertia.VerticalMax, Inertia.VerticalMax)
		height.position = y
	end
	anchor = Vector3.new(position.X, y, position.Z)
	fast.target = Vector3.new(velocity.X, 0, velocity.Z)
	slow.target = fast:step(dt)
	slow:step(dt)
end

local function compose(dt: number)
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	if not DRIVEN[camera.CameraType] then -- scripted or free camera: let go at once
		applyMouseLock(false)
		if hand > 0 then
			hand = 0
			hold(nil)
			if math.abs(camera.FieldOfView - wroteView) < 0.01 then -- keep a value the new owner already set
				camera.FieldOfView = View.FieldOfView
			end
		end
		resync = true
		return
	end
	local began = os.clock()
	dt = math.clamp(dt, 1 / 1000, 0.2)
	local default = camera.CFrame
	local owns = mine(camera)
	if not owns then
		applyMouseLock(false)
		resync = true
		clean = default
		hand = math.max(hand - dt / 0.4, 0)
		if hand <= 0 then
			if held then
				hold(nil)
				camera.FieldOfView = View.FieldOfView
			end
			return
		end
	elseif hand < 1 then
		hand = math.min(hand + dt / 0.4, 1)
	end
	local defaultReach = (default.Position - camera.Focus.Position).Magnitude

	-- 1. Look
	local head = headPoint()
	local turned, nodded = 0, 0
	local before = yaw
	if owns then
		turned, nodded = readLook(default)
		readZoom(dt)
	end
	local looked = math.abs(turned) + math.abs(nodded) > 1e-4
	local view = camera.FieldOfView
	yaw, pitch = lockOn:step(dt, head, yaw, pitch, turned, nodded, view)
	local spacing, assist = combat:step(dt, head, yaw, looked)
	if not lockOn.target and not firstPerson and not cinematics:playing() then
		yaw += assist
	end
	yaw = wrap(yaw)
	pitch = math.clamp(pitch, math.rad(View.MinPitch), math.rad(View.MaxPitch))

	-- 2. Framing
	updateMode()
	local scale = Settings.Scale
	local eye = math.clamp(eyeBlend:step(dt), 0, 1)
	local effectTime = dt
	if combat.hitstop > 0 then
		combat.hitstop -= dt
		effectTime = dt * 0.04
	end
	movement:step(effectTime, 1 + eye * (Config.Bob.FirstPersonScale - 1))
	follow(dt, movement.root)
	head = headPoint()
	passiveBoss(dt, head, view)
	local worldScale, worldView = world:step(dt, head, scale.Cinematic)
	local kickPosition, kickRotation, kickView, kickDistance = kicks:step(effectTime)
	local focus = combat.focus.position * math.min(scale.Cinematic, 1)
	local distance = zoom:step(dt) * frameDistance:step(dt) * worldScale * (1 + spacing + focus * Config.Focus.Distance)
		+ movement.distance + kickDistance + lockDistance.position
	distance = math.max(distance, 2)

	-- 3. Pivot
	local orbit = CFrame.fromOrientation(pitch, yaw, 0)
	local right = Vector3.new(math.cos(yaw), 0, -math.sin(yaw))
	local forward = Vector3.new(-math.sin(yaw), 0, -math.cos(yaw))
	local unaccepted = fast.position - slow.position
	local trail = softVector(unaccepted * -Inertia.FollowSeconds, Inertia.FollowMax) * scale.Inertia
	lead.target = right * soft(right:Dot(fast.position) * Inertia.LeadSeconds, Inertia.LeadMax)
	lead:step(dt)
	sideSpring.target = side
	local shoulder = sideSpring:step(dt) * (frameShoulder:step(dt) + focus * Config.Focus.Shoulder) * math.clamp(distance / View.DefaultZoom, 0.45, 1.3)
	local pivot = head + trail + lead.position * scale.Inertia + right * shoulder + Vector3.yAxis * frameHeight:step(dt)

	-- 4 and 5. Collision, then the slide into the eyes
	local lens
	local root = movement.root
	if eye > 0.001 and root and root.Parent then
		local part = movement.head
		local own = Vector3.new(0, View.HeadHeight, 0)
		if part and part.Parent then
			headSpring.target = (root.CFrame:PointToObjectSpace(part.Position) - own) * Config.FirstPerson.HeadFollow
		end
		local eyes = root.CFrame:PointToWorldSpace(own + headSpring:step(dt)) + Vector3.yAxis * Config.FirstPerson.EyeUp + forward * Config.FirstPerson.EyeForward
		pivot = pivot:Lerp(eyes, eye)
		distance = math.max(distance * (1 - eye), 0.02)
		if eye > 0.985 then
			lens, reach = eyes, 0
		end
	end
	if not lens then
		pivot, reach = collision:solve(head, pivot, -orbit.LookVector, right, distance, fast.position, turn.position, dt)
		lens = pivot - orbit.LookVector * reach
	end

	-- 6. Effects
	turn.target = wrap(yaw - before) / dt
	local spin = math.deg(turn:step(dt))
	local outside = 1 - eye
	local across = right:Dot(fast.position)
	local bank = soft(spin * Inertia.TurnBank - across * Inertia.StrafeBank, Inertia.BankMax) * scale.Inertia * (0.45 + 0.55 * outside)
	local nod = soft(forward:Dot(unaccepted) * Inertia.PitchPerAcceleration, 1.6) * scale.Inertia * outside
	local swing = -soft(math.rad(spin) * Inertia.TurnTrail * reach, Inertia.TurnTrailMax) * scale.Inertia * outside
	local shakePosition, shakeRotation = shake:step(effectTime, lens)
	local closeness = math.clamp(reach / 5, 0.35, 1)
	local kickScale = 1 - eye * (1 - Config.FirstPerson.KickScale)
	local offset = (movement.offset + (kickPosition * kickScale + shakePosition * scale.Shake)) * closeness + Vector3.new(swing, 0, 0)
	local rotation = movement.rotation + kickRotation * kickScale + shakeRotation * scale.Shake + Vector3.new(nod, 0, bank)
	local shot = CFrame.new(lens) * CFrame.fromOrientation(math.min(pitch + math.rad(lift.position * outside), math.rad(84)), yaw, 0)
	local target = shot:PointToWorldSpace(offset)

	-- 7. Guard
	if collision.blocked or eye > 0 then
		target = collision:guard(lens, target)
	end
	shot = (shot.Rotation + target) * CFrame.Angles(math.rad(rotation.X), math.rad(rotation.Y), math.rad(rotation.Z))

	-- 8. Field of view
	local width = View.FieldOfView + frameView:step(dt) + focus * Config.Focus.FieldOfView + lockView.position + kickView
	if Settings.get("DynamicFOV") then
		width += (movement.fieldOfView + worldView) * (if Settings.get("ReducedMotion") then 0.25 else 1)
	end

	-- 9. Cinematic
	cinematics.subject = head
	local weight = cinematics:step(dt)
	if weight > 0 then
		local tremor = shakeRotation * math.rad(scale.Shake)
		local scene = cinematics.cframe * CFrame.new(shakePosition * scale.Shake) * CFrame.Angles(tremor.X, tremor.Y, tremor.Z)
		shot, blendTurn, blendArc = Cinematics.mix(shot, scene, weight, head, blendTurn, blendArc)
		if weight < 1 and cinematics.current and cinematics.current.sequence.AvoidWalls then
			shot = shot.Rotation + collision:guard(head, shot.Position, 0.4)
		end
		width += (cinematics.view - width) * weight
	end
	if weight <= 0 or weight >= 1 then -- each blend picks its own short way round
		blendTurn, blendArc = nil, nil
	end
	local shotNow = cinematics:playing()
	local focusOn = if shotNow and weight > 0.6 then shotNow.Focus else nil
	effects:setFocus(if focusOn then cinematics.focusDistance else nil, focusOn and focusOn.Radius, focusOn and focusOn.Strength)

	-- Hand over
	if owns then
		clean = CFrame.new(default.Position) * CFrame.fromOrientation(pitch, yaw, 0)
		hold(if firstPerson and eye > Config.FirstPerson.LockAt then "First" else "Third")
	end
	if hand < 1 then
		local blend = hand * hand * (3 - 2 * hand)
		shot = default:Lerp(shot, blend)
		width = View.FieldOfView + (width - View.FieldOfView) * blend
	end
	camera.CFrame = shot
	-- On the aim line, because Roblox turns a camera-facing character toward this point.
	camera.Focus = CFrame.new(shot.Position + shot.LookVector * (if weight > 0.5 then 10 else math.max(reach, 2)))
	wroteView = math.clamp(width, View.MinFieldOfView, View.MaxFieldOfView)
	camera.FieldOfView = wroteView
	showBody(if weight > 0.3 then 0 else eye, shot.Position, defaultReach)
	effects:step(dt, camera)
	applyMouseLock(mouseLook and owns and not menuOpen and not firstPerson and not cinematics:playing())

	local spent = os.clock() - began
	stats.frames += 1
	stats.total += spent
	stats.peak = math.max(stats.peak, spent)
end

-- Character ----------------------------------------------------------------------------------------
local function releaseCharacter()
	for _, connection in characterConnections do
		connection:Disconnect()
	end
	table.clear(characterConnections)
	cinematics:stop("CharacterLost")
	lockOn:release("CharacterLost")
	combat.forced, combat.timer, combat.hitstop = false, 0, 0
	combat.focus.target = 0
end

local function bindCharacter(character: Model)
	releaseCharacter()
	local humanoid = character:WaitForChild("Humanoid", 15) :: Humanoid?
	local root = character:WaitForChild("HumanoidRootPart", 15) :: BasePart?
	if not humanoid or not root or player.Character ~= character or not started then
		return
	end
	kicks:clear()
	shake:clear()
	presence = nil
	movement:setCharacter(character)
	collision:setCharacter(character)
	settle(root.Position)
	resync = true
	indexBody(character)
	local queued = false
	local function reindex()
		if not queued then
			queued = true
			task.defer(function()
				queued = false
				if movement.character == character then
					indexBody(character)
				end
			end)
		end
	end
	table.insert(characterConnections, character.DescendantAdded:Connect(reindex))
	table.insert(characterConnections, character.DescendantRemoving:Connect(reindex))
	table.insert(characterConnections, humanoid.Died:Connect(function()
		cinematics:stop("CharacterLost")
		lockOn:release("CharacterLost")
		setFirstPerson(false)
	end))
	local health = humanoid.Health
	table.insert(characterConnections, humanoid.HealthChanged:Connect(function(now)
		local lost = (health - now) / math.max(humanoid.MaxHealth, 1)
		health = now
		if lost < Config.Combat.AutoDamageMin then
			return
		end
		local shot = cinematics:playing()
		if shot and shot.InterruptOnDamage then
			cinematics:stop("Interrupted")
		end
		-- Combat code that reports the hit itself also knows its direction, so it goes first.
		if Config.Combat.AutoDamage and os.clock() - combat.lastDamage > 0.15 and now > 0 then
			Director.combat("DamageTaken", { Intensity = math.clamp(lost / Config.Combat.AutoDamageFull, 0.25, 1.5) })
		end
	end))
end

-- Public API ---------------------------------------------------------------------------------------
-- Reports a combat moment by its name in Config.Events.
function Director.combat(name: string, options: Combat.Options?)
	combat:event(name, options, workspace.CurrentCamera.CFrame)
end

-- Plays a combat event whenever an AnimationTrack reaches a marker: { Hit = "HeavyAttack" }. Returns a function that unbinds.
function Director.bindTrack(track: AnimationTrack, markers: { [string]: string }, options: Combat.Options?): () -> ()
	local bound = {}
	for marker, name in markers do
		assert(Config.Events[name], `Unknown camera event {name}`)
		table.insert(bound, track:GetMarkerReachedSignal(marker):Connect(function()
			Director.combat(name, options)
		end))
	end
	return function()
		for _, connection in bound do
			connection:Disconnect()
		end
		table.clear(bound)
	end
end

-- Holds the combat framing on until told otherwise. Events also switch it on for a few seconds by themselves.
function Director.setCombat(on: boolean)
	combat.forced = on
	if not on then
		combat.timer = 0
	end
end

-- Pauses camera effects (never input, tracking or the game) and tells animation code through Director.Hitstop.
function Director.hitstop(seconds: number)
	combat:hold(seconds)
	hitstopEvent:Fire(seconds)
end

function Director.shake(preset: string | Shake.Preset, options: Shake.Options?): Shake.Source?
	return shake:play(preset, options)
end

function Director.addTarget(instance: Instance)
	Targets.add(instance)
end

function Director.removeTarget(instance: Instance)
	Targets.remove(instance)
end

-- With an instance, locks that target. Without one, picks the best target in view.
function Director.lockOn(instance: Instance?): boolean
	setFirstPerson(false)
	if instance then
		return lockOn:lock(instance)
	end
	return lockOn:acquire(headPoint(), yaw)
end

function Director.releaseLock()
	lockOn:release()
end

function Director.switchTarget(direction: number): boolean
	return lockOn:switch(headPoint(), yaw, if direction < 0 then -1 else 1)
end

-- Frames a giant without locking on. nil ends it.
function Director.setBoss(instance: Instance?)
	boss = if instance then Targets.list[instance] or Targets.add(instance) else nil
end

-- Points the view at once, in degrees. For spawns, teleports and doors; yaw 0 looks along -Z.
function Director.look(newYaw: number, newPitch: number?)
	yaw = wrap(math.rad(newYaw))
	pitch = math.clamp(math.rad(newPitch or -12), math.rad(View.MinPitch), math.rad(View.MaxPitch))
	clean = CFrame.new(clean.Position) * CFrame.fromOrientation(pitch, yaw, 0)
	turn:snap(0)
end

-- The same lock the Ctrl key toggles.
function Director.setMouseLock(on: boolean)
	mouseLook = on and Config.MouseLook.Enabled
end

function Director.setShoulder(direction: number)
	side = if direction < 0 then -1 else 1
end

Director.setFirstPerson = setFirstPerson

function Director.play(sequence: Cinematics.Sequence): Cinematics.Handle?
	if hand <= 0 then
		return nil
	end
	return cinematics:play(sequence)
end

function Director.stopCinematic()
	cinematics:stop("Cancelled")
end

function Director.skipCinematic()
	cinematics:skip()
end

-- Story hooks. They start empty: nothing plays until game code registers a shot for one.
Director.Hooks = { "PlayerAwakening", "FirstGateActivation", "DungeonEntrance", "BossIntroduction", "MajorSkill", "BossDefeat", "QuestDiscovery" }
local hooks: { [string]: (context: any) -> Cinematics.Sequence? } = {}

function Director.registerCinematic(hook: string, build: ((context: any) -> Cinematics.Sequence?)?)
	assert(table.find(Director.Hooks, hook), `Unknown cinematic hook {hook}`)
	hooks[hook] = build :: any
end

function Director.trigger(hook: string, context: any?): Cinematics.Handle?
	assert(table.find(Director.Hooks, hook), `Unknown cinematic hook {hook}`)
	local build = hooks[hook]
	local sequence = build and build(context)
	return if sequence then Director.play(sequence) else nil
end

-- The menu reports itself here so the wheel scrolls it and the mouse is free.
function Director.setMenuOpen(open: boolean)
	menuOpen = open
end

-- Live numbers for tests and debugging.
function Director.inspect(): { [string]: any }
	return {
		mode = mode, hand = hand, yaw = math.deg(yaw), pitch = math.deg(pitch), zoom = zoom.position, reach = reach,
		firstPerson = firstPerson, eye = eyeBlend.position, state = movement.state, gait = movement.gait, phase = movement.phase,
		landing = movement.lastLanding, synced = movement.track ~= nil, shakes = shake:count(), blocked = collision.blocked,
		enclosed = world.enclosed.position, open = world.open.position, tension = world.tension.position,
		target = lockOn.target and lockOn.target.instance, lift = lift.position, weight = cinematics.weight,
		mouseLocked = mouseLocked,
		kick = kicks.position.position.Magnitude + kicks.rotation.position.Magnitude, held = held,
		averageMs = if stats.frames > 0 then stats.total / stats.frames * 1000 else 0, peakMs = stats.peak * 1000, frames = stats.frames,
	}
end

function Director.resetStats()
	stats.frames, stats.total, stats.peak = 0, 0, 0
end

-- Lifecycle ----------------------------------------------------------------------------------------
local function onAction(action: Controls.Action)
	if action == "Skip" then
		cinematics:skip()
	elseif action == "Menu" then
		menuEvent:Fire()
	elseif cinematics:playing() or hand <= 0 then
		return
	elseif action == "LockOn" then
		if lockOn.target then
			lockOn:release()
		else
			Director.lockOn()
		end
	elseif action == "NextTarget" and lockOn.target then
		Director.switchTarget(1)
	elseif action == "PreviousTarget" then
		Director.switchTarget(-1)
	elseif action == "NextTarget" or action == "Shoulder" then
		side = -side
	elseif action == "View" then
		setFirstPerson(not firstPerson)
	elseif action == "MouseLook" and Config.MouseLook.Enabled then
		mouseLook = not mouseLook
	end
end

local function onDash(direction: string)
	local dash, strength = Config.Dash, Settings.Scale.Cinematic
	if Settings.get("DynamicFOV") then
		kicks.fieldOfView:kick(dash.FieldOfView * strength)
	end
	if direction == "Left" or direction == "Right" then
		kicks.rotation:kick(Vector3.new(0, 0, dash.SideRoll * (if direction == "Left" then 1 else -1) * strength))
		kicks.distance:kick(dash.Distance * 0.5 * strength)
	else
		kicks.distance:kick(dash.Distance * (if direction == "Back" then dash.BackPull else 1) * strength)
	end
	effects:speedLines(dash.SpeedLines * strength)
end

local function wire()
	combat.onEffect = function(event, strength)
		if event.SpeedLines then
			effects:speedLines(event.SpeedLines * strength)
		end
		if event.Grade then
			effects:flash(event.Grade, strength)
		end
		if event.Hitstop then
			hitstopEvent:Fire(event.Hitstop)
		end
	end
	lockOn.onChanged = function(target, reason)
		controls:setLockLabel(target ~= nil)
		targetEvent:Fire(target and target.instance, reason)
	end
	cinematics.onStart = function(sequence)
		effects:setLetterbox(sequence.Letterbox == true)
		local skippable = sequence.Skippable ~= false
		controls:setSkippable(skippable)
		effects:setSkip(if skippable then `Skip  [{controls:keyName("Skip")}]` else nil)
		if sequence.Look then
			effects:setLook(sequence.Look, sequence.BlendIn)
		end
		cinematicStarted:Fire(sequence.Name)
	end
	cinematics.onEnd = function(sequence, reason)
		effects:setLetterbox(false)
		controls:setSkippable(false)
		effects:setSkip(nil)
		if sequence.Look then
			effects:setLook(nil, sequence.BlendOut)
		end
		cinematicEnded:Fire(sequence.Name, reason)
	end
	cinematics.onEvent = function(event)
		if event.Shake then
			shake:play(event.Shake, { Intensity = event.Intensity, Position = event.Position })
		end
		if event.Grade then
			effects:flash(event.Grade, Settings.Scale.Cinematic)
		end
		if event.SpeedLines then
			effects:speedLines(event.SpeedLines * Settings.Scale.Cinematic)
		end
		if event.Event then
			Director.combat(event.Event, { Intensity = event.Intensity, Position = event.Position })
		end
		if event.Call then
			task.spawn(event.Call)
		end
	end
	world.onGate = function(part, state)
		gateEvent:Fire(part, state)
		if state ~= "Unstable" then
			return
		end
		local size = part:GetAttribute("Radius")
		local range = (if type(size) == "number" then size else 10) * 9
		local away = (part.Position - headPoint()).Magnitude
		if away < range then
			local strength = (1 - away / range) * Settings.Scale.Cinematic
			shake:play("GateActivation", { Position = part.Position, Radius = range })
			kicks.distance:kick(Config.Gate.ActivationPush * strength)
			effects:flash("Tension", strength)
		end
	end
	effects.onSkip = function()
		cinematics:skip()
	end
end

function Director.start()
	if started then
		return
	end
	started = true
	Targets.start()
	world = World.new(collision, shake)
	effects = Effects.new(player:WaitForChild("PlayerGui"))
	controls = Controls.new(script, onAction)
	wire()

	table.insert(connections, player.CharacterAdded:Connect(bindCharacter))
	table.insert(connections, player.CharacterRemoving:Connect(function()
		releaseCharacter()
		movement:setCharacter(nil)
	end))
	table.insert(connections, Settings.Changed:Connect(function(key, value)
		if key == "Distance" then
			zoom.target = value
		elseif key == "FirstPerson" and not value then
			setFirstPerson(false)
		end
	end))
	table.insert(connections, RunService.Heartbeat:Connect(function()
		local shot = cinematics:playing()
		local humanoid = movement.humanoid
		if shot and shot.InterruptOnMove and humanoid and cinematics:elapsed() > Config.Cinematic.InterruptGrace and humanoid.MoveDirection.Magnitude > 0.1 then
			cinematics:stop("Interrupted")
		end
	end))
	local gameplay = ReplicatedStorage:FindFirstChild("MovementGameplay")
	local signals = gameplay and gameplay:FindFirstChild("Signals")
	if signals and signals:IsA("ModuleScript") then
		table.insert(connections, (require :: any)(signals).Dashed:Connect(onDash))
	end
	RunService:BindToRenderStep(PRE, Enum.RenderPriority.Input.Value - 1, prepare)
	RunService:BindToRenderStep(POST, Enum.RenderPriority.Camera.Value + 1, compose)
	if player.Character then
		task.spawn(bindCharacter, player.Character)
	end
end

-- Hands the camera back to Roblox and removes every binding and instance.
function Director.stop()
	if not started then
		return
	end
	started = false
	RunService:UnbindFromRenderStep(PRE)
	RunService:UnbindFromRenderStep(POST)
	applyMouseLock(false)
	releaseCharacter()
	movement:setCharacter(nil)
	for _, connection in connections do
		connection:Disconnect()
	end
	table.clear(connections)
	world:destroy()
	Targets.stop()
	shake:clear()
	kicks:clear()
	cinematics.current, cinematics.weight = nil, 0
	effects:destroy()
	controls:destroy()
	hold(nil)
	hand, mouseLook, firstPerson, boss, presence = 0, false, false, nil, nil
	eyeBlend:snap(0)
	local camera = workspace.CurrentCamera
	if camera then
		camera.FieldOfView = View.FieldOfView
	end
end

return Director
