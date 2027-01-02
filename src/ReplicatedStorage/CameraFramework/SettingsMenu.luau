--!strict
-- Camera settings window. Built from Settings.Schema, so a new setting needs no UI work.
-- Works with mouse, touch and gamepad: every row has real buttons, and the slider can also be dragged.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Config = require(script.Parent.Config)
local Director = require(script.Parent.Director)
local Settings = require(script.Parent.Settings)

local INK = Color3.fromRGB(9, 13, 22)
local PANEL = Color3.fromRGB(17, 24, 38)
local LINE = Color3.fromRGB(44, 62, 92)
local TEXT = Color3.fromRGB(222, 234, 250)
local MUTED = Color3.fromRGB(139, 158, 186)
local GLOW = Color3.fromRGB(84, 170, 255)
local REGULAR = Font.fromName("Montserrat", Enum.FontWeight.Medium)
local BOLD = Font.fromName("Montserrat", Enum.FontWeight.Bold)

local Menu = {}
local gui: ScreenGui
local window: Frame
local opener: TextButton
local first: GuiObject
local refreshers: { () -> () } = {}

local function make(class: string, properties: { [string]: any }, parent: Instance?): any
	local instance = Instance.new(class) :: any
	for key, value in properties do
		instance[key] = value
	end
	instance.Parent = parent
	return instance
end

local function round(parent: Instance, radius: number)
	make("UICorner", { CornerRadius = UDim.new(0, radius) }, parent)
end

local function label(parent: Instance, text: string, properties: { [string]: any }): TextLabel
	local made = make("TextLabel", {
		BackgroundTransparency = 1, Text = text, FontFace = REGULAR, TextSize = 15, TextColor3 = TEXT, TextXAlignment = Enum.TextXAlignment.Left,
	})
	for key, value in properties do
		made[key] = value
	end
	made.Parent = parent
	return made
end

local function button(parent: Instance, text: string, properties: { [string]: any }, activated: () -> ()): TextButton
	local made = make("TextButton", {
		Text = text, FontFace = REGULAR, TextSize = 15, TextColor3 = TEXT, BackgroundColor3 = PANEL, AutoButtonColor = true, BorderSizePixel = 0,
	})
	for key, value in properties do
		made[key] = value
	end
	round(made, 4)
	made.Parent = parent
	made.Activated:Connect(activated)
	return made
end

local function format(entry: Settings.Entry, value: number): string
	return if entry.Percent then `{math.round(value * 100)}%` else string.format("%.1f", value)
end

local function numberRow(row: Frame, entry: Settings.Entry)
	local min, max, step = entry.Min or 0, entry.Max or 1, entry.Step or 0.1
	local value = label(row, "", { AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(1, 0.5), Size = UDim2.fromOffset(48, 20), TextXAlignment = Enum.TextXAlignment.Right, TextColor3 = MUTED, TextSize = 14 })
	local more = button(row, "+", { Name = "More", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -54, 0.5, 0), Size = UDim2.fromOffset(32, 32), TextSize = 18 }, function()
		Settings.set(entry.Key, Settings.get(entry.Key) + step)
	end)
	button(row, "−", { Name = "Less", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -214, 0.5, 0), Size = UDim2.fromOffset(32, 32), TextSize = 18 }, function()
		Settings.set(entry.Key, Settings.get(entry.Key) - step)
	end)
	local hit = make("TextButton", {
		Name = "Slider", Text = "", BackgroundTransparency = 1, AutoButtonColor = false, Selectable = false,
		AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -94, 0.5, 0), Size = UDim2.fromOffset(112, 32),
	}, row)
	local track = make("Frame", { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(0, 0.5), Size = UDim2.new(1, 0, 0, 4), BackgroundColor3 = LINE, BorderSizePixel = 0 }, hit)
	round(track, 2)
	local fill = make("Frame", { BackgroundColor3 = GLOW, BorderSizePixel = 0 }, track)
	round(fill, 2)
	local knob = make("Frame", { AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(14, 14), BackgroundColor3 = TEXT, BorderSizePixel = 0 }, track)
	round(knob, 7)
	local function setFrom(x: number)
		local share = math.clamp((x - track.AbsolutePosition.X) / math.max(track.AbsoluteSize.X, 1), 0, 1)
		Settings.set(entry.Key, min + (max - min) * share)
	end
	local dragging: InputObject? = nil
	hit.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			dragging = input
			setFrom(input.Position.X)
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if dragging and (input == dragging or (dragging.UserInputType == Enum.UserInputType.MouseButton1 and input.UserInputType == Enum.UserInputType.MouseMovement)) then
			setFrom(input.Position.X)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input == dragging or input.UserInputType == Enum.UserInputType.MouseButton1 then
			dragging = nil
		end
	end)
	table.insert(refreshers, function()
		local now = Settings.get(entry.Key)
		local share = (now - min) / (max - min)
		fill.Size = UDim2.fromScale(share, 1)
		knob.Position = UDim2.fromScale(share, 0.5)
		value.Text = format(entry, now)
	end)
	return more
end

local function toggleRow(row: Frame, entry: Settings.Entry)
	local made = button(row, "", { Name = "Toggle", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(1, 0.5), Size = UDim2.fromOffset(64, 32), TextSize = 14 }, function()
		Settings.set(entry.Key, not Settings.get(entry.Key))
	end)
	table.insert(refreshers, function()
		local on = Settings.get(entry.Key)
		made.Text = if on then "On" else "Off"
		made.BackgroundColor3 = if on then GLOW else PANEL
		made.TextColor3 = if on then INK else MUTED
	end)
end

local function build()
	gui = make("ScreenGui", { Name = "CameraSettings", ResetOnSpawn = false, DisplayOrder = 20, ZIndexBehavior = Enum.ZIndexBehavior.Sibling })
	opener = button(gui, "Camera", {
		Name = "Open", AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -12, 0, 8), Size = UDim2.fromOffset(84, 36), BackgroundColor3 = INK, BackgroundTransparency = 0.35, TextSize = 14,
	}, function()
		Menu.toggle()
	end)

	window = make("Frame", {
		Name = "Window", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(0.94, 0, 0.92, 0),
		BackgroundColor3 = INK, BackgroundTransparency = 0.06, BorderSizePixel = 0, Visible = false, Active = true,
	}, gui)
	round(window, 6)
	make("UISizeConstraint", { MaxSize = Vector2.new(480, 660) }, window)
	make("UIStroke", { Color = GLOW, Transparency = 0.55, Thickness = 1 }, window)
	make("UIPadding", { PaddingTop = UDim.new(0, 16), PaddingBottom = UDim.new(0, 16), PaddingLeft = UDim.new(0, 20), PaddingRight = UDim.new(0, 20) }, window)

	label(window, "Camera", { Size = UDim2.new(1, -90, 0, 32), FontFace = BOLD, TextSize = 22 })
	button(window, "Close", { Name = "Close", AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0), Size = UDim2.fromOffset(72, 32), TextSize = 14 }, function()
		Menu.setOpen(false)
	end)

	local list = make("ScrollingFrame", {
		Name = "List", Position = UDim2.fromOffset(0, 44), Size = UDim2.new(1, 8, 1, -44), BackgroundTransparency = 1, BorderSizePixel = 0, ScrollBarThickness = 4, ScrollBarImageColor3 = LINE,
		CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y, ScrollingDirection = Enum.ScrollingDirection.Y,
	}, window)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }, list)
	make("UIPadding", { PaddingRight = UDim.new(0, 12) }, list)

	label(list, "Effect level", { LayoutOrder = 1, Size = UDim2.new(1, 0, 0, 24), TextColor3 = MUTED, TextSize = 14 })
	local presets = make("Frame", { Name = "Presets", LayoutOrder = 2, Size = UDim2.new(1, 0, 0, 40), BackgroundTransparency = 1 }, list)
	make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 6), HorizontalFlex = Enum.UIFlexAlignment.Fill }, presets)
	for i, name in Config.PresetOrder do
		local chip = button(presets, name, { Name = name, LayoutOrder = i, Size = UDim2.new(0, 60, 1, -4), TextSize = 14 }, function()
			Settings.applyPreset(name)
		end)
		first = first or chip
		table.insert(refreshers, function()
			local on = Settings.currentPreset() == name
			chip.BackgroundColor3 = if on then GLOW else PANEL
			chip.TextColor3 = if on then INK else TEXT
		end)
	end
	for i, entry in Settings.Schema do
		local row = make("Frame", { Name = entry.Key, LayoutOrder = 10 + i, Size = UDim2.new(1, 0, 0, 42), BackgroundTransparency = 1 }, list)
		make("Frame", { AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, 1), BackgroundColor3 = LINE, BackgroundTransparency = 0.6, BorderSizePixel = 0 }, row)
		local inset = if entry.Kind == "number" then 250 else 72
		label(row, entry.Label, { Size = UDim2.new(1, -inset, 1, 0), TextWrapped = true, TextSize = 14 })
		if entry.Kind == "number" then
			numberRow(row, entry)
		else
			toggleRow(row, entry)
		end
	end
	local keys = label(list, "", { LayoutOrder = 90, Size = UDim2.new(1, 0, 0, 44), TextColor3 = MUTED, TextSize = 13, TextWrapped = true })
	table.insert(refreshers, function()
		local input = UserInputService.PreferredInput
		keys.Visible = input ~= Enum.PreferredInput.Touch
		keys.Text = if input == Enum.PreferredInput.Gamepad
			then "R3 lock on · D-pad: up first person, left and right switch target or shoulder, down this menu"
			else "Ctrl mouse lock · V first person · T lock on · Z and X switch target · X swap shoulder · K this menu"
	end)
	button(list, "Reset to defaults", { LayoutOrder = 100, Size = UDim2.new(1, 0, 0, 38), TextColor3 = MUTED, TextSize = 14 }, Settings.reset)
end

local function refresh()
	for _, update in refreshers do
		update()
	end
end

function Menu.setOpen(open: boolean)
	window.Visible = open
	opener.Visible = not open
	Director.setMenuOpen(open)
	if open then
		refresh()
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			GuiService.SelectedObject = first
		end
	elseif GuiService.SelectedObject and GuiService.SelectedObject:IsDescendantOf(gui) then
		GuiService.SelectedObject = nil
	end
end

function Menu.toggle()
	Menu.setOpen(not window.Visible)
end

function Menu.start()
	assert(RunService:IsClient(), "The camera menu runs on the client")
	build()
	Settings.Changed:Connect(function()
		if window.Visible then
			refresh()
		end
	end)
	Director.MenuRequested:Connect(Menu.toggle)
	Director.CinematicStarted:Connect(function()
		if window.Visible then
			Menu.setOpen(false)
		end
		gui.Enabled = false
	end)
	Director.CinematicEnded:Connect(function()
		gui.Enabled = true
	end)
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

return Menu
