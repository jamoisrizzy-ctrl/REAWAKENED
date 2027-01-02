--!strict
-- Screen-side presentation: letterbox, speed lines, brief color grades and cutscene focus.
-- Everything is off at rest. Lighting and its effects belong to the environment system and are never written here.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Config = require(script.Parent.Config)
local Settings = require(script.Parent.Settings)
local Spring = require(script.Parent.Spring)
local Rules = Config.Effects

type Line = { frame: Frame, angle: number, reach: number, age: number, life: number }
type Grade = { Brightness: number, Contrast: number, Saturation: number, Attack: number, Decay: number }

local Effects = {}
Effects.__index = Effects
export type Effects = typeof(setmetatable(
	{} :: {
		gui: ScreenGui, top: Frame, bottom: Frame, skip: TextButton, lines: { Line }, lineFolder: Frame,
		letterbox: Spring.Spring<number>, speed: number, speedHold: number,
		correction: ColorCorrectionEffect?, grade: Grade?, gradeAge: number, gradeScale: number, focused: boolean, random: Random,
		onSkip: (() -> ())?,
	},
	Effects
))

local function bar(name: string, anchor: Vector2, position: UDim2, parent: Instance): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.AnchorPoint = anchor
	frame.Position = position
	frame.Size = UDim2.fromScale(1, 0)
	frame.BackgroundColor3 = Color3.new(0, 0, 0)
	frame.BorderSizePixel = 0
	frame.Visible = false
	frame.Parent = parent
	return frame
end

function Effects.new(playerGui: Instance): Effects
	local gui = Instance.new("ScreenGui")
	gui.Name = "CameraEffects"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = -5 -- under the HUD
	local lineFolder = Instance.new("Frame")
	lineFolder.Name = "SpeedLines"
	lineFolder.Size = UDim2.fromScale(1, 1)
	lineFolder.BackgroundTransparency = 1
	lineFolder.ClipsDescendants = true
	lineFolder.Visible = false
	lineFolder.Parent = gui

	local skip = Instance.new("TextButton")
	skip.Name = "Skip"
	skip.AnchorPoint = Vector2.new(1, 1)
	skip.Position = UDim2.new(1, -28, 1, -28)
	skip.Size = UDim2.fromOffset(132, 44)
	skip.BackgroundColor3 = Color3.fromRGB(8, 12, 20)
	skip.BackgroundTransparency = 0.35
	skip.TextColor3 = Color3.fromRGB(214, 232, 255)
	skip.FontFace = Font.fromName("Montserrat", Enum.FontWeight.SemiBold)
	skip.TextSize = 15
	skip.Text = "Skip"
	skip.Visible = false
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 4)
	corner.Parent = skip
	skip.Parent = gui

	local self = setmetatable({
		gui = gui,
		top = bar("LetterboxTop", Vector2.zero, UDim2.fromScale(0, 0), gui),
		bottom = bar("LetterboxBottom", Vector2.new(0, 1), UDim2.fromScale(0, 1), gui),
		skip = skip, lines = {} :: { Line }, lineFolder = lineFolder,
		letterbox = Spring.new(0, Rules.LetterboxFrequency), speed = 0, speedHold = 0,
		correction = nil :: ColorCorrectionEffect?, grade = nil :: Grade?, gradeAge = 0, gradeScale = 1, focused = false, random = Random.new(),
		onSkip = nil :: (() -> ())?,
	}, Effects)
	skip.ZIndex = 5
	skip.Activated:Connect(function()
		if self.onSkip then
			self.onSkip()
		end
	end)
	gui.Parent = playerGui
	return self
end

function Effects.setLetterbox(self: Effects, on: boolean)
	self.letterbox.target = if on then 1 else 0
end

-- label names the key or button for the player's current device. nil hides the prompt.
function Effects.setSkip(self: Effects, label: string?)
	self.skip.Visible = label ~= nil
	self.skip.Text = label or ""
end

local function place(self: Effects, line: Line)
	line.angle = self.random:NextNumber(0, math.pi * 2)
	line.reach = self.random:NextNumber(0.78, 1.02)
	line.age, line.life = 0, self.random:NextNumber(0.08, 0.2)
end

local function buildLines(self: Effects)
	for _ = 1, Rules.SpeedLines do
		local frame = Instance.new("Frame")
		frame.AnchorPoint = Vector2.new(0.5, 0.5)
		frame.BackgroundColor3 = Color3.fromRGB(226, 240, 255)
		frame.BackgroundTransparency = 1
		frame.BorderSizePixel = 0
		local gradient = Instance.new("UIGradient")
		gradient.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.75, 0.25), NumberSequenceKeypoint.new(1, 1),
		})
		gradient.Parent = frame
		frame.Parent = self.lineFolder
		local line = { frame = frame, angle = 0, reach = 1, age = 0, life = 1 }
		place(self, line)
		line.age = self.random:NextNumber(0, line.life)
		table.insert(self.lines, line)
	end
end

-- Skipped on touch devices: they are decoration, and phones have the least to spare.
function Effects.speedLines(self: Effects, strength: number)
	if UserInputService.PreferredInput == Enum.PreferredInput.Touch or strength < 0.1 or Settings.get("ReducedMotion") then
		return
	end
	if #self.lines == 0 then
		buildLines(self)
	end
	self.speed = math.max(self.speed, math.min(strength, 1))
	self.speedHold = 0.12
end

function Effects.flash(self: Effects, name: string, scale: number)
	if Settings.get("ReducedMotion") or scale <= 0 then
		return
	end
	local grade = (Rules.Grades :: any)[name]
	assert(grade, `Unknown grade {name}`)
	self.grade, self.gradeAge, self.gradeScale = grade, 0, math.min(scale, 1.25)
end

local function environment(): any
	local folder = ReplicatedStorage:FindFirstChild("Environment")
	local controllers = folder and folder:FindFirstChild("Controllers")
	local module = controllers and controllers:FindFirstChild("EnvironmentController")
	return if module and module:IsA("ModuleScript") then (require :: any)(module) else nil
end

-- Depth of field and looks go through the environment system, which applies its own quality rules.
function Effects.setFocus(self: Effects, distance: number?, radius: number?, strength: number?)
	if not distance and not self.focused then
		return
	end
	self.focused = distance ~= nil
	local controller = environment()
	if controller then
		pcall(controller.setCinematicFocus, distance, radius, strength)
	end
end

function Effects.setLook(_self: Effects, look: any?, seconds: number?)
	local controller = environment()
	if controller then
		if look then
			pcall(controller.pushOverride, look, seconds)
		else
			pcall(controller.clearOverride, seconds)
		end
	end
end

local function stepLetterbox(self: Effects, dt: number, viewport: Vector2)
	local spring = self.letterbox
	if spring.target == 0 and spring.position < 0.002 then
		if self.top.Visible then
			self.top.Visible, self.bottom.Visible = false, false
			spring:snap(0)
		end
		return
	end
	local amount = math.clamp(spring:step(dt), 0, 1)
	local share = math.clamp((1 - viewport.X / Rules.LetterboxAspect / viewport.Y) / 2, 0.045, 0.14)
	local size = UDim2.fromScale(1, share * amount)
	self.top.Size, self.bottom.Size = size, size
	self.top.Visible, self.bottom.Visible = true, true
end

local function stepLines(self: Effects, dt: number, viewport: Vector2)
	if self.speed <= 0 then
		return
	end
	if self.speedHold > 0 then
		self.speedHold -= dt
	else
		self.speed = math.max(self.speed - dt * Rules.SpeedLineFade, 0)
	end
	self.lineFolder.Visible = self.speed > 0
	local half = viewport / 2
	for _, line in self.lines do
		line.age += dt
		if line.age >= line.life then
			place(self, line)
		end
		local t = line.age / line.life
		local direction = Vector2.new(math.cos(line.angle), math.sin(line.angle))
		local radius = (line.reach + t * 0.12) * half
		line.frame.Position = UDim2.fromOffset(half.X + direction.X * radius.X, half.Y + direction.Y * radius.Y)
		line.frame.Size = UDim2.fromOffset(half.Y * (0.28 + 0.2 * t), 2)
		line.frame.Rotation = math.deg(math.atan2(direction.Y * half.Y, direction.X * half.X))
		line.frame.BackgroundTransparency = 1 - 0.5 * self.speed * math.sin(t * math.pi)
	end
end

local function stepGrade(self: Effects, dt: number, camera: Camera)
	local grade = self.grade
	if not grade then
		return
	end
	local correction = self.correction
	if not correction or correction.Parent ~= camera then
		correction = Instance.new("ColorCorrectionEffect")
		correction.Name = "CameraGrade"
		correction.Parent = camera
		self.correction = correction
	end
	self.gradeAge += dt
	local age = self.gradeAge
	local level = if age < grade.Attack then age / grade.Attack else 1 - (age - grade.Attack) / grade.Decay
	if level <= 0 and age >= grade.Attack then
		self.grade = nil
		correction.Enabled = false
		return
	end
	level = level * level * self.gradeScale
	correction.Enabled = true
	correction.Brightness, correction.Contrast, correction.Saturation = grade.Brightness * level, grade.Contrast * level, grade.Saturation * level
end

function Effects.step(self: Effects, dt: number, camera: Camera)
	local viewport = camera.ViewportSize
	stepLetterbox(self, dt, viewport)
	stepLines(self, dt, viewport)
	stepGrade(self, dt, camera)
end

function Effects.destroy(self: Effects)
	self:setFocus(nil)
	if self.correction then
		self.correction:Destroy()
	end
	self.gui:Destroy()
end

return Effects
