--!strict
-- Studio-only panel for trying every camera feature by hand. Press ] in a playtest.
-- Everything here is a labelled test: the shots are examples for the hooks, not story content, and the targets are plain blocks.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Cinematics = require(script.Parent.Cinematics)
local Config = require(script.Parent.Config)
local Director = require(script.Parent.Director)

local TestBench = {}
local V = Vector3.new
local folder: Folder?

local function root(): BasePart?
	local character = Players.LocalPlayer.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function level(): CFrame
	local part = root()
	if not part then
		return CFrame.identity
	end
	local look = part.CFrame.LookVector
	return CFrame.lookAlong(part.Position, V(look.X, 0, look.Z).Unit)
end

-- Example shots in the character's space: -Z is ahead. Built fresh each time so the anchor is current.
TestBench.Sequences = {
	PlayerAwakening = function(): Cinematics.Sequence
		return {
			Name = "TEST PlayerAwakening", Priority = "Story", Anchor = level(), LookAt = V(0, 1.2, 0), Letterbox = true, Focus = { Radius = 8, Strength = 0.4 }, AvoidWalls = true,
			Keys = {
				{ Time = 0, Position = V(1.6, -1.6, -4.5), FieldOfView = 46 },
				{ Time = 2.4, Position = V(4.5, 0.8, -4), FieldOfView = 52 },
				{ Time = 4.6, Position = V(5.5, 3.5, 3.5), FieldOfView = 62 },
				{ Time = 6, Position = V(1.5, 3, 10), FieldOfView = 70 },
			},
			Events = { { Time = 2.2, Grade = "Awakening", Shake = "GateActivation", Intensity = 0.5 } },
		}
	end,
	FirstGateActivation = function(): Cinematics.Sequence
		return {
			Name = "TEST FirstGateActivation", Priority = "Gate", Anchor = level(), LookAt = V(0, 7, -45), Letterbox = true,
			Keys = {
				{ Time = 0, Position = V(5, 1, 6), FieldOfView = 64, LookAt = V(0, 2, 0) },
				{ Time = 2, Position = V(7, 2, -4), FieldOfView = 56 },
				{ Time = 4.5, Position = V(2, 5, -14), FieldOfView = 50 },
			},
			Events = { { Time = 1.8, Shake = "GateActivation" }, { Time = 2, Grade = "Tension" } },
		}
	end,
	DungeonEntrance = function(): Cinematics.Sequence
		return {
			Name = "TEST DungeonEntrance", Priority = "Gate", Anchor = level(), Letterbox = true, InterruptOnMove = true, AvoidWalls = true,
			Keys = {
				{ Time = 0, Position = V(0, 1, -9), LookAt = V(0, 1.5, 0), FieldOfView = 60 },
				{ Time = 1.8, Position = V(-6, 3, -2), LookAt = V(0, 1.5, 0), FieldOfView = 64, Out = V(-1, 1, 4) },
				{ Time = 3.6, Position = V(0, 4, 9), LookAt = V(0, 2, -20), FieldOfView = 72, In = V(-4, 0, 0) },
			},
		}
	end,
	BossIntroduction = function(): Cinematics.Sequence
		return {
			Name = "TEST BossIntroduction", Priority = "Boss", Anchor = level(), Letterbox = true, InterruptOnDamage = true,
			Keys = {
				{ Time = 0, Position = V(-5, 0, -22), LookAt = V(0, 2, -50), FieldOfView = 58 },
				{ Time = 2.2, Position = V(3, 2, -24), LookAt = V(0, 20, -50), FieldOfView = 66 },
				{ Time = 4, Position = V(9, 4, -16), LookAt = V(0, 34, -50), FieldOfView = 74, Roll = -3 },
				{ Time = 5.4, Position = V(3, 4, 11), LookAt = V(0, 16, -50), FieldOfView = 74 },
			},
			Events = { { Time = 0.7, Shake = "BossFootstep" }, { Time = 1.7, Shake = "BossFootstep", Intensity = 1.3 }, { Time = 3, Event = "BossRoar" } },
		}
	end,
	MajorSkill = function(): Cinematics.Sequence
		return {
			Name = "TEST MajorSkill", Priority = "Skill", Anchor = level(), LookAt = V(0, 1, 0), Skippable = false, BlendIn = 0.25, BlendOut = 0.5, AvoidWalls = true,
			Keys = {
				{ Time = 0, Position = V(4, 0, -5), FieldOfView = 58 },
				{ Time = 0.9, Position = V(3, 0.4, -4), FieldOfView = 48 },
				{ Time = 1.25, Position = V(6, 2, 7), FieldOfView = 82 },
			},
			Events = { { Time = 1.05, Event = "PowerImpact" }, { Time = 1.05, SpeedLines = 1 } },
		}
	end,
	BossDefeat = function(): Cinematics.Sequence
		return {
			Name = "TEST BossDefeat", Priority = "Boss", Anchor = level(), LookAt = V(0, 1, 0), Letterbox = true, Ease = "Out", AvoidWalls = true,
			Keys = {
				{ Time = 0, Position = V(7, 1, -7), FieldOfView = 52 },
				{ Time = 2.5, Position = V(10, 5, 2), FieldOfView = 58 },
				{ Time = 5, Position = V(4, 11, 13), FieldOfView = 66 },
			},
			Events = { { Time = 0.3, Shake = "Destruction", Intensity = 0.6 } },
		}
	end,
	QuestDiscovery = function(): Cinematics.Sequence
		return {
			Name = "TEST QuestDiscovery", Priority = "Discovery", Anchor = level(), InterruptOnMove = true,
			Keys = {
				{ Time = 0, Position = V(1.8, 2.4, 6), LookAt = V(0, 2, -30), FieldOfView = 66 },
				{ Time = 2.6, Position = V(1.2, 3.4, 1), LookAt = V(0, 4, -40), FieldOfView = 54 },
			},
		}
	end,
} :: { [string]: () -> Cinematics.Sequence }

local function spawnBlock(name: string, offset: Vector3, size: Vector3, attributes: { [string]: any }, tag: string): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.Size = size
	part.Color = Color3.fromRGB(64, 82, 120)
	part.Material = Enum.Material.SmoothPlastic
	part.CFrame = level() * CFrame.new(offset.X, size.Y / 2 - 3, offset.Z)
	for key, value in attributes do
		part:SetAttribute(key, value)
	end
	if not folder or not folder.Parent then
		local made = Instance.new("Folder")
		made.Name = "CameraTestTargets"
		made.Parent = workspace
		folder = made
	end
	part.Parent = folder
	CollectionService:AddTag(part, tag)
	return part
end

function TestBench.clear()
	if folder then
		folder:Destroy()
		folder = nil
	end
	Director.setBoss(nil)
	Director.setCombat(false)
end

-- Named actions, so automated playtests and the panel run the same code.
TestBench.Actions = {
	{ "Spawn 3 targets", function()
		spawnBlock("TestTargetA", V(0, 0, -16), V(2, 5, 2), {}, Config.Tags.Target)
		spawnBlock("TestTargetB", V(-14, 0, -18), V(2, 5, 2), {}, Config.Tags.Target)
		spawnBlock("TestTargetC", V(14, 0, -18), V(2, 5, 2), {}, Config.Tags.Target)
	end },
	{ "Spawn 46-stud boss", function()
		Director.setBoss(spawnBlock("TestBoss", V(0, 0, -48), V(18, 46, 12), { CameraBoss = true }, Config.Tags.Target))
	end },
	{ "Spawn test gate", function()
		spawnBlock("TestGate", V(0, 0, -30), V(12, 14, 1), { State = "Stable", Radius = 7, Palette = "Blue" }, Config.Tags.Gate).Transparency = 0.5
	end },
	{ "Toggle test gate", function()
		local gate = folder and folder:FindFirstChild("TestGate")
		if gate then
			gate:SetAttribute("State", if gate:GetAttribute("State") == "Stable" then "Unstable" else "Stable")
		end
	end },
	{ "Clear test objects", TestBench.clear },
	{ "Toggle combat", function()
		Director.setCombat(Director.inspect().mode ~= "Combat")
	end },
} :: { { any } }

function TestBench.playSequence(name: string): Cinematics.Handle?
	return Director.play(TestBench.Sequences[name]())
end

local function build(): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = "CameraTestBench"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 15
	gui.Enabled = false
	local list = Instance.new("ScrollingFrame")
	list.AnchorPoint = Vector2.new(0, 0.5)
	list.Position = UDim2.new(0, 12, 0.5, 0)
	list.Size = UDim2.new(0, 210, 0.8, 0)
	list.BackgroundColor3 = Color3.fromRGB(9, 13, 22)
	list.BackgroundTransparency = 0.15
	list.BorderSizePixel = 0
	list.ScrollBarThickness = 4
	list.CanvasSize = UDim2.new()
	list.AutomaticCanvasSize = Enum.AutomaticSize.Y
	list.Parent = gui
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, 2)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = list
	local order = 0
	local function add(text: string, run: (() -> ())?)
		order += 1
		local item = Instance.new(if run then "TextButton" else "TextLabel") :: any
		item.LayoutOrder = order
		item.Size = UDim2.new(1, -6, 0, if run then 28 else 24)
		item.Text = text
		item.TextSize = 14
		item.Font = if run then Enum.Font.Gotham else Enum.Font.GothamBold
		item.TextColor3 = Color3.fromRGB(222, 234, 250)
		item.BackgroundColor3 = Color3.fromRGB(28, 38, 58)
		item.BackgroundTransparency = if run then 0 else 1
		item.BorderSizePixel = 0
		item.Parent = list
		if run then
			item.Activated:Connect(run)
		end
	end
	add("CAMERA TESTS  ( ] )")
	for _, action in TestBench.Actions do
		add(action[1], action[2])
	end
	add("Test shots")
	for _, hook in Director.Hooks do
		add(hook, function()
			TestBench.playSequence(hook)
		end)
	end
	add("Combat events")
	local names = {}
	for name in Config.Events do
		table.insert(names, name)
	end
	table.sort(names)
	for _, name in names do
		add(name, function()
			local part = root()
			Director.combat(name, { Direction = "Right", Position = part and part.Position + part.CFrame.LookVector * 12 })
		end)
	end
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	return gui
end

function TestBench.start()
	assert(RunService:IsStudio(), "The camera test bench is for Studio only")
	-- Lets command-bar and automated checks reach the running camera: bridge:Invoke("Director", "inspect")
	local bridge = Instance.new("BindableFunction")
	bridge.Name = "CameraTestBridge"
	bridge.OnInvoke = function(target: string, method: string, ...: any): ...any
		if target == "Sequence" then
			return TestBench.playSequence(method) ~= nil
		elseif target == "Action" then
			for _, action in TestBench.Actions do
				if action[1] == method then
					action[2]()
					return true
				end
			end
			return false
		end
		return (require :: any)(script.Parent:FindFirstChild(target))[method](...)
	end
	bridge.Parent = script

	local gui: ScreenGui?
	UserInputService.InputBegan:Connect(function(input, processed)
		if input.KeyCode == Enum.KeyCode.RightBracket and not processed then
			gui = gui or build();
			(gui :: ScreenGui).Enabled = not (gui :: ScreenGui).Enabled
		end
	end)
end

return TestBench
