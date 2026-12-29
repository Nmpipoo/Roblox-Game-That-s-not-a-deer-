--!strict
-- Tells the other players where each player's head looks. Only for show, nothing in the game depends on it.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local LookRemote = ReplicatedStorage:WaitForChild("Movement"):WaitForChild("Look") :: UnreliableRemoteEvent

local function clean(value: unknown): number?
	if typeof(value) ~= "number" or value ~= value then
		return nil
	end
	return math.clamp(value, -1.2, 1.2)
end

LookRemote.OnServerEvent:Connect(function(player, yaw: unknown, pitch: unknown)
	local cleanYaw, cleanPitch = clean(yaw), clean(pitch)
	if player.Character and cleanYaw and cleanPitch then
		player.Character:SetAttribute("LookYaw", cleanYaw)
		player.Character:SetAttribute("LookPitch", cleanPitch)
	end
end)
