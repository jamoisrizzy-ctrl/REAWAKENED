--!strict
-- StarterPlayerScripts run once per session, so the camera survives respawning without rebinding anything.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Framework = ReplicatedStorage:WaitForChild("CameraFramework")
require(Framework:WaitForChild("Director")).start()
require(Framework:WaitForChild("SettingsMenu")).start()
if RunService:IsStudio() then
	require(Framework:WaitForChild("TestBench")).start() -- press ] in a Studio playtest
end
