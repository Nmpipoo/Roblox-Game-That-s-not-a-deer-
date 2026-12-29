--!strict
-- The player's own gun controls: camera, aiming, shooting, reload and the screen display.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Guns = ReplicatedStorage:WaitForChild("Guns")
local GunConfig = require(Guns:WaitForChild("GunConfig"))
local RifleAnimator = require(Guns:WaitForChild("RifleAnimator"))
local camera3p = require(ReplicatedStorage:WaitForChild("Camera"):WaitForChild("ThirdPersonCamera"))
local WalkAnimator = require(ReplicatedStorage:WaitForChild("Movement"):WaitForChild("WalkAnimator"))
local WalkConfig = require(ReplicatedStorage:WaitForChild("Movement"):WaitForChild("WalkConfig"))
local HeadLook = require(ReplicatedStorage:WaitForChild("Movement"):WaitForChild("HeadLook"))
local GunEffects = require(Guns:WaitForChild("GunEffects"))
local GunHud = require(Guns:WaitForChild("GunHud"))
local Remotes = Guns:WaitForChild("Remotes")
local Inputs = ReplicatedStorage:WaitForChild("Inputs"):WaitForChild("GunContext")

local player = Players.LocalPlayer
local GUN = GunConfig.StarterRifle

local AIM_VIEW = { Zoom = GUN.AimZoom, FieldOfView = GUN.AimFieldOfView }
local CLICK_MEMORY = 0.3 -- a click this early still counts, so quick clicks are never lost

local animators: { [Model]: RifleAnimator.Animator } = {}
local myRifle: Model? = nil
local mine: RifleAnimator.Animator? = nil
local aimHeld = false
local running = false -- the player wants to run
local shootUntil = 0 -- a click is waiting to become a shot until this time
local nextShot = 0
local ammo = 0
local checkServerAt = 0 -- when to compare our ammo and equip state with the server
local clickTarget: Vector3? = nil -- with a free mouse, the first shot goes where the player clicked
local clickTime = 0
local clickedUi = false
local hud = GunHud.New(player:WaitForChild("PlayerGui"))

local function humanoidOf(rifle: Model?): Humanoid?
	local character = rifle and rifle.Parent
	return character and character:FindFirstChildOfClass("Humanoid")
end

local function isAlive(): boolean
	local humanoid = humanoidOf(myRifle)
	return humanoid ~= nil and humanoid.Health > 0
end

local function isHolding(): boolean
	return mine ~= nil and mine.Equipped and isAlive()
end

local function showAmmo()
	if myRifle and mine then
		hud:SetAmmo(ammo, GUN.MagazineSize, myRifle:GetAttribute("Reserve") :: number, mine.Action == "Reload")
	end
end

local function updateAiming()
	if not mine then
		return
	end
	local aiming = aimHeld and isHolding() and not mine:IsBusy()
	if mine.Action == "Reload" then
		return -- keep it: aiming comes back by itself after the reload
	end
	if aiming ~= mine.Aiming then
		mine:SetAiming(aiming)
		Remotes.SetAiming:FireServer(aiming)
	end
end

local function reload()
	if mine and isHolding() and not mine:IsBusy() and os.clock() >= nextShot and ammo < GUN.MagazineSize then
		if myRifle and myRifle:GetAttribute("Reserve") == 0 then
			return
		end
		shootUntil = 0
		mine:Reload()
		Remotes.Reload:FireServer()
		checkServerAt = os.clock() + GUN.ReloadTime + 0.4
		showAmmo()
	end
end

local function rayParams(): RaycastParams
	local ignore: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = ignore
	return params
end

-- Where the middle of the screen (or a mouse direction) points, starting level with the player so nothing behind them counts
local function aimPoint(spread: number, params: RaycastParams, headPosition: Vector3, mouse: Vector3?): Vector3
	local camera = workspace.CurrentCamera
	local turn = CFrame.Angles(0, 0, math.random() * math.pi * 2) * CFrame.Angles(math.rad(spread) * math.sqrt(math.random()), 0, 0)
	local facing = if mouse then CFrame.lookAlong(camera.CFrame.Position, mouse) else camera.CFrame
	local direction = (facing * turn).LookVector
	local start = camera.CFrame.Position
	start += direction * math.max(0, (headPosition - start):Dot(direction))
	local result = workspace:Raycast(start, direction * GUN.Range, params)
	return if result then result.Position + direction * 0.05 else start + direction * GUN.Range
end

local function fire()
	local rifle, animator = myRifle, mine
	if not rifle or not animator then
		return
	end
	shootUntil = 0
	if ammo <= 0 then
		nextShot = os.clock() + 0.25
		GunEffects.Play(rifle, "Empty")
		task.delay(0.26, reload)
		return
	end
	local head = (rifle.Parent :: Instance):FindFirstChild("Head") :: BasePart?
	if not head then
		return
	end
	nextShot = os.clock() + GUN.FireDelay
	checkServerAt = os.clock() + 1
	ammo -= 1
	showAmmo()

	local params = rayParams()
	local origin = head.Position
	local goal = if clickTarget and os.clock() - clickTime < 0.3
		then clickTarget
		else aimPoint(if camera3p.Aim > 0.7 then GUN.AimSpread else GUN.HipSpread, params, origin)
	clickTarget = nil
	local direction = (goal - origin).Unit
	local result = workspace:Raycast(origin, direction * GUN.Range, params)
	local hitPart = result and result.Instance
	local localPoint = result and result.Instance.CFrame:PointToObjectSpace(result.Position)
	Remotes.Fire:FireServer(origin, direction, hitPart, localPoint)

	local endPoint = if result then result.Position else origin + direction * GUN.Range
	local model = hitPart and hitPart:FindFirstAncestorOfClass("Model")
	GunEffects.Shot(rifle, endPoint, if result then result.Normal else nil, model ~= nil and model:HasTag(GunConfig.ShootableTag))
	animator:Shoot()
	camera3p.Recoil(GUN.RecoilDegrees)
end

-- A click: bring the rifle up if it is down, and shoot the moment it is up
local function clickShoot()
	if not mine or not isHolding() then
		return
	end
	local left = mine:TimeLeft()
	if mine.Action == "Reload" and left > CLICK_MEMORY then
		return -- too early, the reload is not nearly done
	end
	local head = myRifle and myRifle.Parent and myRifle.Parent:FindFirstChild("Head") :: BasePart?
	if not camera3p.Locked and head and UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse then
		local mouse = UserInputService:GetMouseLocation()
		local ray = workspace.CurrentCamera:ViewportPointToRay(mouse.X, mouse.Y)
		clickTarget, clickTime = aimPoint(GUN.HipSpread, rayParams(), head.Position, ray.Direction), os.clock()
	end
	mine:GetReady()
	shootUntil = os.clock() + left + CLICK_MEMORY
end

local function watchRifle(rifle: Model)
	if animators[rifle] then
		return
	end
	local animator = RifleAnimator.New(rifle, function(marker)
		if GunConfig.Sounds[marker] then
			GunEffects.Play(rifle, marker)
		end
	end)
	animators[rifle] = animator
	rifle.AncestryChanged:Connect(function()
		if not rifle:IsDescendantOf(workspace) then
			animators[rifle] = nil
			if myRifle == rifle then
				myRifle, mine = nil, nil
			end
		end
	end)

	if rifle.Parent == player.Character then
		myRifle, mine = rifle, animator
		shootUntil, nextShot = 0, 0
		ammo = rifle:GetAttribute("Ammo") :: number
		rifle:GetAttributeChangedSignal("Ammo"):Connect(function()
			ammo = rifle:GetAttribute("Ammo") :: number
			showAmmo()
		end)
		showAmmo()
		return
	end
	-- Friends: follow what the server says they do
	rifle:GetAttributeChangedSignal("Equipped"):Connect(function()
		animator:SetEquipped(rifle:GetAttribute("Equipped") == true)
	end)
	rifle:GetAttributeChangedSignal("Aiming"):Connect(function()
		animator:SetAiming(rifle:GetAttribute("Aiming") == true)
	end)
	rifle:GetAttributeChangedSignal("Reloading"):Connect(function()
		if rifle:GetAttribute("Reloading") then
			animator:Reload()
		end
	end)
end

local function watchCharacter(character: Model)
	character.ChildAdded:Connect(function(child)
		if child.Name == "Rifle" and child:IsA("Model") then
			watchRifle(child)
		end
	end)
	local rifle = character:FindFirstChild("Rifle")
	if rifle then
		watchRifle(rifle :: Model)
	end
end

local function watchPlayer(other: Player)
	other.CharacterAdded:Connect(watchCharacter)
	if other.Character then
		watchCharacter(other.Character)
	end
end
Players.PlayerAdded:Connect(watchPlayer)
for _, other in Players:GetPlayers() do
	watchPlayer(other)
end

-- Controls. Keys can be changed in ReplicatedStorage > Inputs > GunContext
UserInputService.InputBegan:Connect(function(input, usedByUi)
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		clickedUi = usedByUi
	end
end)
Inputs.Fire.Pressed:Connect(function()
	task.defer(function() -- now we know if the click was on a menu button
		if camera3p.Locked or not clickedUi or UserInputService.PreferredInput ~= Enum.PreferredInput.KeyboardAndMouse then
			clickShoot()
		end
	end)
end)
Inputs.LockCamera.Pressed:Connect(function()
	camera3p.LockOn = not camera3p.LockOn
end)
Inputs.Reload.Pressed:Connect(reload)
Inputs.Aim.Pressed:Connect(function()
	if UserInputService.PreferredInput == Enum.PreferredInput.Touch then
		aimHeld = not aimHeld -- on a phone: tap to aim, tap again to stop
	else
		aimHeld = true
	end
end)
Inputs.Aim.Released:Connect(function()
	if UserInputService.PreferredInput ~= Enum.PreferredInput.Touch then
		aimHeld = false
	end
end)
Inputs.Equip.Pressed:Connect(function()
	if mine and isAlive() then
		shootUntil = 0
		mine:SetEquipped(not mine.Equipped)
		nextShot = math.max(nextShot, os.clock())
		Remotes.SetEquipped:FireServer(mine.Equipped)
		checkServerAt = os.clock() + 1
		if UserInputService.PreferredInput == Enum.PreferredInput.Touch then
			aimHeld = false
		end
	end
end)
-- Hold Shift to run. On a controller or phone one press starts it, and stopping or a second press ends it.
-- Aiming and shooting win over running.
Inputs.Run.Pressed:Connect(function()
	local hold = UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse
	running = hold or not running
	if running and mine then
		mine:LowerRifle()
	end
end)
Inputs.Run.Released:Connect(function()
	if UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse then
		running = false
	end
end)
UserInputService.WindowFocusReleased:Connect(function()
	running = false
end)

-- The walking speed glides between walking, running and aiming
local function updateSpeed(dt: number)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return
	end
	local moving = humanoid.MoveDirection.Magnitude > 0.1
	if not moving and UserInputService.PreferredInput ~= Enum.PreferredInput.KeyboardAndMouse then
		running = false
	end
	local goal = WalkConfig.WalkSpeed
	if mine and mine.Aiming then
		goal = WalkConfig.AimWalkSpeed
	elseif running and moving and not camera3p.Facing then
		goal = WalkConfig.RunSpeed
	end
	local step = WalkConfig.SpeedUp * dt
	humanoid.WalkSpeed += math.clamp(goal - humanoid.WalkSpeed, -step, step)
end

hud:BindTouchButtons(Inputs)

Remotes.ShotEffect.OnClientEvent:Connect(function(rifle, endPoint, normal, hitTarget)
	local animator = rifle and animators[rifle]
	if animator then
		animator:Shoot()
		GunEffects.Shot(rifle, endPoint, normal, hitTarget)
	end
end)
Remotes.HitConfirm.OnClientEvent:Connect(function(isHead, killed)
	hud:Hit(isHead, killed)
	GunEffects.PlayFlat("Hit", if killed then 0.9 else 0.6, if isHead then 1.35 else 1)
end)

-- Nearly always we already agree with the server. If a message was refused, take the server's side.
local function checkServer()
	if checkServerAt > 0 and os.clock() > checkServerAt and myRifle and mine and not mine:IsBusy() then
		checkServerAt = 0
		mine:SetEquipped(myRifle:GetAttribute("Equipped") == true)
		ammo = myRifle:GetAttribute("Ammo") :: number
		showAmmo()
	end
end

RunService:BindToRenderStep("GunCamera", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local holding = isHolding()
	updateAiming()
	checkServer()
	-- The camera moves first, so the shot goes exactly where the crosshair is
	camera3p.Update(dt, mine ~= nil and holding and mine:WantsUp(), AIM_VIEW, mine ~= nil and holding and mine:GetState() == "Aim")
	if mine and holding then
		local now = os.clock()
		if now < shootUntil and now >= nextShot and not mine:IsBusy() and mine:IsUp() then
			fire()
		end
		showAmmo()
	end
	local state = if mine and holding then mine:GetState() else "Away"
	hud:Update(dt, holding, camera3p.Locked, camera3p.Aim, state, UserInputService.PreferredInput)
	if myRifle then
		myRifle:SetAttribute("State", state)
	end
end)

local pitchClock, lastPitch = 0, 0
RunService.PreSimulation:Connect(function(dt)
	-- With the rifle down the character looks straight ahead
	local cameraPitch = if camera3p.Facing then math.asin(math.clamp(workspace.CurrentCamera.CFrame.LookVector.Y, -1, 1)) else 0
	updateSpeed(dt)
	WalkAnimator.UpdateAll(dt) -- first the walk, then the rifle takes the arms
	for rifle, animator in animators do
		animator:Update(dt, if animator == mine then cameraPitch else (rifle:GetAttribute("Pitch") or 0) :: number)
	end
	HeadLook.UpdateAll(dt, camera3p.Facing)
	pitchClock += dt
	if pitchClock > 0.1 and math.abs(cameraPitch - lastPitch) > 0.02 and isHolding() then
		pitchClock, lastPitch = 0, cameraPitch
		Remotes.Pitch:FireServer(cameraPitch)
	end
end)
