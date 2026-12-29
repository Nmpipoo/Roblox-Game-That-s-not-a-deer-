--!strict
-- The third person camera, in the style of Red Dead Redemption 2 and GTA. Roblox's own camera still does the
-- turning (mouse, touch, controller). This adds on top of it: the lock, the shoulder view, the aim view and
-- recoil. Changes glide (springs). Walking never moves the camera by itself.
--
--   Free       the normal Roblox camera with a free mouse.
--   Locked     over the right shoulder, the mouse turns the camera AROUND the character. The character keeps
--              turning where it walks, so you can look at its face.
--   Rifle up   locked, and the character also faces where the camera looks.
--   Aim        the same, closer and zoomed in.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local CONFIG = require(ReplicatedStorage:WaitForChild("Camera"):WaitForChild("CameraConfig"))
local player = Players.LocalPlayer
local defaultMinZoom, defaultMaxZoom = player.CameraMinZoomDistance, player.CameraMaxZoomDistance

-- A spring that never overshoots: smooth start, smooth stop, and it can change its mind halfway
type Spring = { Value: number, Speed: number }
local function glide(spring: Spring, goal: number, time: number, dt: number): number
	local omega = 4.8 / time -- arrives (99%) after about 1.4 x time
	local offset = spring.Value - goal
	local change = (spring.Speed + omega * offset) * dt
	local fade = math.exp(-omega * dt)
	spring.Value = goal + (offset + change) * fade
	spring.Speed = (spring.Speed - omega * change) * fade
	if math.abs(spring.Value - goal) < 1e-4 and math.abs(spring.Speed) < 1e-3 then
		spring.Value, spring.Speed = goal, 0
	end
	return spring.Value
end

local lock: Spring = { Value = 0, Speed = 0 } -- 0 Free, 1 Locked
local aim: Spring = { Value = 0, Speed = 0 } -- 1 Aim
local wall: Spring = { Value = 1, Speed = 0 } -- how much of the shoulder offset fits
local reach: Spring = { Value = 1, Speed = 0 } -- how much of the distance behind the shoulder fits
local facingFor = 0 -- seconds the character has been facing the camera
local kickLeft, returnLeft = 0, 0
local startZoom, lockedZoom = CONFIG.MinLockedZoom, CONFIG.MinLockedZoom

local ThirdPersonCamera = {
	LockOn = false, -- the player's own lock (Left Ctrl)
	Locked = false, -- locked right now, by the player or because the rifle is up
	Facing = false, -- the rifle is up: the character faces where the camera looks
	Aim = 0, -- 0 to 1, how far into the aim view
}

function ThirdPersonCamera.Recoil(degrees: number)
	kickLeft += degrees
	returnLeft += degrees * CONFIG.RecoilReturn
end

local function limitZoom(low: number, high: number)
	player.CameraMinZoomDistance = math.min(low, player.CameraMaxZoomDistance)
	player.CameraMaxZoomDistance = high
	player.CameraMinZoomDistance = low
end

-- How much of the way from a point is free of walls (0 to 1)
local function freeWay(from: Vector3, way: Vector3, character: Model): number
	local length = way.Magnitude
	if length < 0.05 then
		return 1
	end
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { character }
	params.RespectCanCollide = true
	local hit = workspace:Raycast(from, way.Unit * (length + CONFIG.WallGap), params)
	return if hit then math.clamp((hit.Distance - CONFIG.WallGap) / length, 0, 1) else 1
end

-- Every frame, right after Roblox's camera. wantLock: the rifle is up. aimView: the gun's aim numbers while aiming
function ThirdPersonCamera.Update(dt: number, wantLock: boolean, aimView: { Zoom: number, FieldOfView: number }, aiming: boolean)
	dt = math.min(dt, 0.1)
	local self = ThirdPersonCamera
	local camera = workspace.CurrentCamera
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = humanoid and humanoid.RootPart
	local head = character and character:FindFirstChild("Head") :: BasePart?
	local alive = humanoid ~= nil and humanoid.Health > 0 and root ~= nil and head ~= nil

	-- Roblox's camera has just placed itself behind the character. All we add starts from there
	local pivot = camera.Focus.Position
	local zoomNow = (camera.CFrame.Position - pivot).Magnitude

	-- Lock and unlock
	local wasLocked = self.Locked
	self.Facing = alive and (wantLock or aiming)
	self.Locked = alive and (self.LockOn or self.Facing)
	if self.Locked and not wasLocked then
		startZoom = zoomNow
		lockedZoom = math.clamp(startZoom, CONFIG.MinLockedZoom, CONFIG.MaxLockedZoom)
	elseif wasLocked and not self.Locked then
		limitZoom(defaultMinZoom, defaultMaxZoom)
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
		UserInputService.MouseIconEnabled = true
	end
	local lockAmount = glide(lock, if self.Locked then 1 else 0, CONFIG.ShoulderTime, dt)
	local aimAmount = glide(aim, if self.Locked and aiming then 1 else 0, CONFIG.AimTime, dt)
	self.Aim = aimAmount

	if not (character and humanoid and root and head and alive) then
		kickLeft, returnLeft, facingFor = 0, 0, 0
		return
	end

	-- Zoom
	if self.Locked then
		if aimAmount < 0.001 and lockAmount > 0.999 then
			lockedZoom = math.clamp(zoomNow, CONFIG.MinLockedZoom, CONFIG.MaxLockedZoom)
			limitZoom(CONFIG.MinLockedZoom, CONFIG.MaxLockedZoom) -- the mouse wheel still works
		else
			local zoom = startZoom + (lockedZoom - startZoom) * math.min(lockAmount, 1)
			zoom += (aimView.Zoom - zoom) * aimAmount
			limitZoom(zoom, zoom)
		end
	end

	-- Field of view
	camera.FieldOfView = CONFIG.FieldOfView + (aimView.FieldOfView - CONFIG.FieldOfView) * aimAmount

	-- Recoil: a quick kick up, then most of it settles back down
	if kickLeft > 0.001 or returnLeft > 0.001 then
		local up = kickLeft * (1 - math.exp(-dt / CONFIG.RecoilTime * 2))
		kickLeft -= up
		local down = if kickLeft < 0.3 then returnLeft * (1 - math.exp(-dt / CONFIG.RecoilReturnTime * 3)) else 0
		returnLeft -= down
		camera.CFrame *= CFrame.Angles(math.rad(up - down), 0, 0)
	end

	-- Move to the shoulder. The offset turns with the camera, not with the character
	if lockAmount > 0.0001 then
		local turn = camera.CFrame.Rotation
		local side = turn * (CONFIG.Shoulder:Lerp(CONFIG.AimShoulder, aimAmount) * lockAmount)
		local sideRoom = freeWay(pivot, side, character)
		side *= glide(wall, sideRoom, if sideRoom < wall.Value then 0.08 else 0.35, dt)
		local back = camera.CFrame.Position - pivot
		local backRoom = freeWay(pivot + side, back, character)
		back *= glide(reach, backRoom, if backRoom < reach.Value then 0.08 else 0.35, dt)
		camera.CFrame = turn + pivot + side + back
	end

	-- Rifle up: the character faces where the camera looks. Otherwise it turns where it walks
	local look = camera.CFrame.LookVector * Vector3.new(1, 0, 1)
	if self.Facing and look.Magnitude > 0.01 and not humanoid.Sit then
		humanoid.AutoRotate = false
		facingFor += dt
		local goal = CFrame.lookAlong(root.Position, look.Unit)
		root.CFrame = if facingFor > CONFIG.TurnTime * 2
			then goal
			else root.CFrame:Lerp(goal, 1 - math.exp(-dt / CONFIG.TurnTime * 4))
	elseif facingFor > 0 then
		facingFor = 0
		humanoid.AutoRotate = true
	end

	if not self.Locked then
		return
	end
	if UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse and not GuiService.MenuIsOpen then
		UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
		UserInputService.MouseIconEnabled = false
	else
		UserInputService.MouseIconEnabled = true
	end
end

return ThirdPersonCamera
