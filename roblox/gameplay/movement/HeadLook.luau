--!strict
-- The head looks where the camera looks, but never turns further than a neck can. When the camera goes round
-- to the front, the head calmly looks ahead again. With the rifle up, the rifle animations hold the head.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Movement = ReplicatedStorage:WaitForChild("Movement")
local CONFIG = require(Movement:WaitForChild("WalkConfig"))
local LookRemote = Movement:WaitForChild("Look") :: UnreliableRemoteEvent
local player = Players.LocalPlayer

type Look = { Yaw: number, Pitch: number, YawSpeed: number, PitchSpeed: number, Before: CFrame, After: CFrame }
local looks: { [Model]: Look } = {}
local gaveUp = false
local sendClock, sentYaw, sentPitch = 0, 0, 0

local HeadLook = {}

-- Where my own head wants to look, in radians
local function myGoal(root: BasePart, rifleUp: boolean): (number, number)
	if rifleUp then
		return 0, 0
	end
	local look = root.CFrame:VectorToObjectSpace(workspace.CurrentCamera.CFrame.LookVector)
	local yaw = math.deg(math.atan2(-look.X, -look.Z))
	gaveUp = math.abs(yaw) > (if gaveUp then CONFIG.HeadGiveUp - 20 else CONFIG.HeadGiveUp)
	if gaveUp then
		return 0, 0
	end
	local pitch = math.deg(math.asin(math.clamp(look.Y, -1, 1))) * CONFIG.HeadPitch
	return math.rad(math.clamp(yaw, -CONFIG.HeadTurn, CONFIG.HeadTurn)), math.rad(math.clamp(pitch, -CONFIG.HeadDown, CONFIG.HeadUp))
end

-- A soft spring that never overshoots
local function glide(value: number, speed: number, goal: number, dt: number): (number, number)
	local omega = 4.8 / CONFIG.HeadTime
	local offset = value - goal
	local change = (speed + omega * offset) * dt
	local fade = math.exp(-omega * dt)
	return goal + (offset + change) * fade, (speed - omega * change) * fade
end

-- Every step of the game, after the walk and the rifle. rifleUp: my own rifle is up
function HeadLook.UpdateAll(dt: number, rifleUp: boolean)
	for character in looks do
		if not character:IsDescendantOf(workspace) then
			looks[character] = nil
		end
	end
	for _, other in Players:GetPlayers() do
		local character = other.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local torso = character and character:FindFirstChild("Torso")
		local neck = torso and torso:FindFirstChild("Neck")
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local rootJoint = root and root:FindFirstChild("RootJoint")
		if not (character and root and neck and neck:IsA("Motor6D") and rootJoint and rootJoint:IsA("Motor6D") and humanoid) or humanoid.Health <= 0 then
			continue
		end
		local yaw, pitch
		if other == player then
			yaw, pitch = myGoal(root, rifleUp)
			sendClock += dt
			if sendClock > 0.1 and math.abs(yaw - sentYaw) + math.abs(pitch - sentPitch) > 0.03 then
				sendClock, sentYaw, sentPitch = 0, yaw, pitch
				LookRemote:FireServer(yaw, pitch)
			end
		else
			yaw, pitch = (character:GetAttribute("LookYaw") or 0) :: number, (character:GetAttribute("LookPitch") or 0) :: number
		end
		local look = looks[character] or { Yaw = 0, Pitch = 0, YawSpeed = 0, PitchSpeed = 0, Before = CFrame.identity, After = CFrame.identity }
		looks[character] = look
		look.Yaw, look.YawSpeed = glide(look.Yaw, look.YawSpeed, yaw, dt)
		look.Pitch, look.PitchSpeed = glide(look.Pitch, look.PitchSpeed, pitch, dt)
		if math.abs(look.Yaw) + math.abs(look.Pitch) > 0.001 then
			-- If no animation moved the neck since our last turn, start from before that turn, so it never adds up
			look.Before = if neck.Transform == look.After then look.Before else neck.Transform
			-- The animation may turn the head too (Idle Alert looks around). Following the camera wins over that,
			-- and both together never turn further than HeadTurn.
			local body = (rootJoint.C0 * rootJoint.Transform * rootJoint.C1:Inverse()).Rotation
			local facing = (body * neck.C0 * look.Before * neck.C1:Inverse()).LookVector
			local own = math.atan2(-facing.X, -facing.Z)
			local limit = math.rad(CONFIG.HeadTurn)
			local wanted = math.clamp(own * (1 - math.min(math.abs(look.Yaw) / math.rad(20), 1)) + look.Yaw, -limit, limit)
			local turn = CFrame.new(0, 1, 0) * CFrame.Angles(0, wanted - own, 0) * CFrame.Angles(look.Pitch, 0, 0) * CFrame.new(0, -1, 0)
			neck.Transform = neck.C0:Inverse() * turn * neck.C0 * look.Before
			look.After = neck.Transform
		end
	end
end

return HeadLook
