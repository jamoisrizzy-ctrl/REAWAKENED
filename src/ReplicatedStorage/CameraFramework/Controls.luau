--!strict
-- Camera-only controls. Looking around still belongs to the default camera scripts; this adds zoom and the extra buttons.
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

export type Action = "LockOn" | "Shoulder" | "NextTarget" | "PreviousTarget" | "View" | "MouseLook" | "Menu" | "Skip"
type Buttons = { [string]: TextButton }

-- X / Z and the D-pad switch target while locked on; X and D-pad right swap shoulders otherwise.
local KEYS: { [Action]: { Enum.KeyCode } } = {
	LockOn = { Enum.KeyCode.MouseMiddleButton, Enum.KeyCode.T, Enum.KeyCode.ButtonR3 },
	NextTarget = { Enum.KeyCode.X, Enum.KeyCode.DPadRight },
	PreviousTarget = { Enum.KeyCode.Z, Enum.KeyCode.DPadLeft },
	View = { Enum.KeyCode.V, Enum.KeyCode.DPadUp },
	MouseLook = { Enum.KeyCode.LeftControl }, -- not Alt, or Alt+Tab would grab the mouse
	Menu = { Enum.KeyCode.K, Enum.KeyCode.DPadDown },
	Shoulder = {},
	Skip = { Enum.KeyCode.Return, Enum.KeyCode.ButtonY },
}

local Controls = {}
Controls.__index = Controls
export type Controls = typeof(setmetatable(
	{} :: {
		context: InputContext, skipContext: InputContext, zoom: InputAction, gui: ScreenGui, dot: ScreenGui, buttons: Buttons,
		connections: { RBXScriptConnection }, actions: { [string]: InputAction },
	},
	Controls
))

local function bind(action: InputAction, name: string, properties: { [string]: any })
	local binding = Instance.new("InputBinding")
	binding.Name = name
	for key, value in properties do
		(binding :: any)[key] = value
	end
	binding.Parent = action
end

local function context(name: string, priority: number, parent: Instance): InputContext
	local made = Instance.new("InputContext")
	made.Name = name
	made.Priority = priority
	made.Parent = parent
	return made
end

function Controls.new(parent: Instance, onAction: (Action) -> ()): Controls
	local main = context("CameraFrameworkControls", 110, parent)
	local skipContext = context("CameraFrameworkSkip", 3000, parent)
	skipContext.Sink = true -- only these two keys, and only while a skippable shot plays
	skipContext.Enabled = false

	local zoom = Instance.new("InputAction")
	zoom.Name = "Zoom"
	zoom.Type = Enum.InputActionType.Direction1D
	-- Same devices and scales as Roblox's own CameraZoomAction.
	bind(zoom, "Mouse", { KeyCode = Enum.KeyCode.MouseWheel, Scale = -1 })
	bind(zoom, "Trackpad", { KeyCode = Enum.KeyCode.TrackpadPinch, Scale = -1 })
	bind(zoom, "Touch", { KeyCode = Enum.KeyCode.TouchPinch, Scale = -0.04 })
	bind(zoom, "Keyboard", { Up = Enum.KeyCode.O, Down = Enum.KeyCode.I, Scale = 6 })
	zoom.Parent = main

	local self = setmetatable({
		context = main, skipContext = skipContext, zoom = zoom, gui = Instance.new("ScreenGui"), dot = Instance.new("ScreenGui"), buttons = {} :: Buttons,
		connections = {} :: { RBXScriptConnection }, actions = {} :: { [string]: InputAction },
	}, Controls)
	for name, keys in KEYS do
		local action = Instance.new("InputAction")
		action.Name = name
		action.Type = Enum.InputActionType.Bool
		for _, key in keys do
			bind(action, key.Name, { KeyCode = key })
		end
		action.Parent = if name == "Skip" then skipContext else main
		self.actions[name] = action
		table.insert(self.connections, action.Pressed:Connect(function()
			onAction(name)
		end))
	end

	local gui = self.gui
	gui.Name = "CameraTouchControls"
	gui.ResetOnSpawn = false
	-- Beside the Dash and Sprint buttons, clear of the jump button.
	local function button(name: Action, text: string, position: UDim2)
		local made = Instance.new("TextButton")
		made.Name = name
		made.Text = text
		made.AnchorPoint = Vector2.new(1, 1)
		made.Position = position
		made.Size = UDim2.fromOffset(64, 64)
		made.BackgroundColor3 = Color3.new(0, 0, 0)
		made.BackgroundTransparency = 0.5
		made.TextColor3 = Color3.new(1, 1, 1)
		made.TextSize = 16
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(1, 0)
		corner.Parent = made
		made.Parent = gui
		self.buttons[name] = made
		bind(self.actions[name], "TouchButton", { UIButton = made })
	end
	button("LockOn", "Lock", UDim2.new(1, -185, 1, -114))
	button("Shoulder", "Side", UDim2.new(1, -110, 1, -184))

	local dot = self.dot -- marks the centre while Ctrl lock hides the cursor
	dot.Name = "CameraLockDot"
	dot.ResetOnSpawn = false
	dot.IgnoreGuiInset = true
	dot.Enabled = false
	local mark = Instance.new("Frame")
	mark.AnchorPoint = Vector2.new(0.5, 0.5)
	mark.Position = UDim2.fromScale(0.5, 0.5)
	mark.Size = UDim2.fromOffset(5, 5)
	mark.BackgroundColor3 = Color3.new(1, 1, 1)
	mark.BackgroundTransparency = 0.25
	mark.BorderSizePixel = 0
	local round = Instance.new("UICorner")
	round.CornerRadius = UDim.new(1, 0)
	round.Parent = mark
	local outline = Instance.new("UIStroke")
	outline.Color = Color3.new(0, 0, 0)
	outline.Transparency = 0.5
	outline.Parent = mark
	mark.Parent = dot

	local function refresh()
		gui.Enabled = UserInputService.PreferredInput == Enum.PreferredInput.Touch
	end
	table.insert(self.connections, UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refresh))
	refresh()
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	dot.Parent = gui.Parent
	return self
end

-- Wheel steps, pinch or I/O since the last frame. Positive zooms out.
function Controls.zoomDelta(self: Controls, dt: number): number
	local state = self.zoom:GetState()
	return if type(state) == "number" then state * dt else 0
end

function Controls.setSkippable(self: Controls, on: boolean)
	self.skipContext.Enabled = on
end

function Controls.setMouseLocked(self: Controls, on: boolean)
	self.dot.Enabled = on
	UserInputService.MouseIconEnabled = not on
	UserInputService.MouseBehavior = if on then Enum.MouseBehavior.LockCenter else Enum.MouseBehavior.Default
end

function Controls.setLockLabel(self: Controls, locked: boolean)
	self.buttons.LockOn.Text = if locked then "Free" else "Lock"
end

-- "Enter", "Y" and so on for the device in use.
function Controls.keyName(_self: Controls, action: Action): string
	local input = UserInputService.PreferredInput
	local keys = KEYS[action]
	if input == Enum.PreferredInput.Touch or #keys == 0 then
		return "Tap"
	end
	local key = if input == Enum.PreferredInput.Gamepad then keys[#keys] else keys[1]
	if key == Enum.KeyCode.Return then
		return "Enter"
	end
	return (string.gsub(key.Name, "^Button", ""))
end

function Controls.destroy(self: Controls)
	for _, connection in self.connections do
		connection:Disconnect()
	end
	table.clear(self.connections)
	self.context:Destroy()
	self.skipContext:Destroy()
	self.gui:Destroy()
	self.dot:Destroy()
end

return Controls
