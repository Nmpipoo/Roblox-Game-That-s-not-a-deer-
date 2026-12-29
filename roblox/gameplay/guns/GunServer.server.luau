--!strict
-- Gives every player the rifle and decides what each shot hits.
-- The client only says where it aimed. Ammo, fire speed, reload and damage are decided here.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Guns = ReplicatedStorage:WaitForChild("Guns")
local GunConfig = require(Guns:WaitForChild("GunConfig"))
local Damage = require(script.Parent:WaitForChild("Damage"))
local Remotes = Guns:WaitForChild("Remotes")

local GUN = GunConfig.StarterRifle
local HAND_JOINT = GunConfig.HandJoint
local BACK_JOINT = GunConfig.BackJoint
local LAG_ALLOWANCE = 0.15 -- seconds the server may be behind the player's own screen

local MAX_ORIGIN_DISTANCE = 8 -- studs between the player's head and where the shot starts
local MOVING_TARGET_ALLOWANCE = 5 -- studs a running deer may have moved because of lag

-- The Animation Editor saves into ServerStorage.RBX_ANIMSAVES. Hand the newest saves to the players' screens.
local ANIMATIONS = { "Idle", "Ready", "Aim", "Shoot", "Reload", "Equip", "Unequip" }
local animationFolder = Guns:WaitForChild("Animations")
local saves = ServerStorage:FindFirstChild("RBX_ANIMSAVES")
for _, name in ANIMATIONS do
	for _, rigSaves in if saves then saves:GetChildren() else {} do
		local save = rigSaves:FindFirstChild(name)
		if rigSaves.Name == "Rig_StarterRifle" and save and save:IsA("KeyframeSequence") then
			local old = animationFolder:FindFirstChild(name)
			if old then
				old:Destroy()
			end
			save:Clone().Parent = animationFolder
		end
	end
end
animationFolder:SetAttribute("Loaded", true)

type Held = {
	Rifle: Model,
	Joint: Motor6D,
	Character: Model,
	NextShot: number,
	ReloadId: number,
}
local held: { [Player]: Held } = {}

local function isAlive(gun: Held): boolean
	local humanoid = gun.Character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and gun.Character.Parent ~= nil
end

local function setEquipped(gun: Held, equipped: boolean)
	local character = gun.Character
	gun.ReloadId += 1
	gun.Rifle:SetAttribute("Reloading", false)
	gun.Rifle:SetAttribute("Aiming", false)
	gun.Joint.Part0 = character:FindFirstChild(if equipped then "Right Arm" else "Torso") :: BasePart
	gun.Joint.C0 = if equipped then HAND_JOINT else BACK_JOINT
	gun.Rifle:SetAttribute("Equipped", equipped)
	gun.NextShot = math.max(gun.NextShot, os.clock() + GUN.EquipTime) -- no shooting while taking it out
end

local function giveRifle(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	local arm = character:WaitForChild("Right Arm", 10)
	local torso = character:WaitForChild("Torso", 10)
	if not (humanoid and arm and torso) then
		warn("[Guns] The rifle needs R6 avatars. Set Avatar Type to R6 in Avatar Settings.")
		return
	end

	local rifle = ServerStorage:WaitForChild("Models"):WaitForChild("StarterRifle"):Clone() :: Model
	rifle.Name = "Rifle"
	rifle:SetAttribute("Gun", "StarterRifle")
	rifle:SetAttribute("Ammo", GUN.MagazineSize)
	rifle:SetAttribute("Reserve", GUN.ReserveAmmo)
	rifle:SetAttribute("Pitch", 0)
	for _, part in rifle:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = false
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			part.Massless = true
		end
	end

	local joint = Instance.new("Motor6D")
	joint.Name = "RifleJoint"
	joint.Part1 = rifle:FindFirstChild("RifleRoot") :: BasePart
	joint.Parent = rifle

	local gun: Held = { Rifle = rifle, Joint = joint, Character = character, NextShot = 0, ReloadId = 0 }
	held[player] = gun
	setEquipped(gun, true)
	rifle.Parent = character
end

local function characterFilter(extra: Instance?): RaycastParams
	-- Bullets go through players: no friendly fire
	local ignore: { Instance } = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	if extra then
		table.insert(ignore, extra)
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	return params
end

local function isGoodVector(value: any): boolean
	return typeof(value) == "Vector3" and value == value and value.Magnitude < 1e5
end

-- A running deer is a little further along on the server than on the player's screen.
-- If the player says they hit it, accept that when it is close enough and nothing is in the way.
local function checkClaim(origin: Vector3, direction: Vector3, part: any, localPoint: any): (Model?, Vector3?)
	if typeof(part) ~= "Instance" or not part:IsA("BasePart") or not isGoodVector(localPoint) then
		return nil, nil
	end
	local target = Damage.FindTarget(part)
	if not target or localPoint.Magnitude > part.Size.Magnitude then
		return nil, nil
	end
	local point = part.CFrame:PointToWorldSpace(localPoint)
	local offset = point - origin
	local along = offset:Dot(direction)
	if along <= 0 or along > GUN.Range or (offset - direction * along).Magnitude > MOVING_TARGET_ALLOWANCE then
		return nil, nil
	end
	if workspace:Raycast(origin, offset, characterFilter(target)) then
		return nil, nil
	end
	return target, point
end

local function onFire(player: Player, origin: any, direction: any, claimedPart: any, claimedPoint: any)
	local gun = held[player]
	if not gun or not isAlive(gun) or not isGoodVector(origin) or not isGoodVector(direction) then
		return
	end
	if direction.Magnitude < 0.5 or not gun.Rifle:GetAttribute("Equipped") or gun.Rifle:GetAttribute("Reloading") then
		return
	end
	local head = gun.Character:FindFirstChild("Head") :: BasePart?
	if not head or (head.Position - origin).Magnitude > MAX_ORIGIN_DISTANCE then
		return
	end
	local now = os.clock()
	local ammo = gun.Rifle:GetAttribute("Ammo") :: number
	if ammo <= 0 or now < gun.NextShot - LAG_ALLOWANCE then
		return
	end
	gun.NextShot = math.max(now, gun.NextShot) + GUN.FireDelay
	gun.Rifle:SetAttribute("Ammo", ammo - 1)

	direction = direction.Unit
	local result = workspace:Raycast(origin, direction * GUN.Range, characterFilter())
	local hitPart: BasePart? = nil
	local endPoint: Vector3 = origin + direction * GUN.Range
	local normal: Vector3? = nil
	local target: Model? = nil
	if result then
		endPoint, normal = result.Position, result.Normal
		target = Damage.FindTarget(result.Instance)
		hitPart = result.Instance :: BasePart
	end
	if not target then
		local claimedTarget, point = checkClaim(origin, direction, claimedPart, claimedPoint)
		if claimedTarget and point then
			target, endPoint, hitPart, normal = claimedTarget, point, claimedPart, -direction
		end
	end

	if target and hitPart then
		local isHead = Damage.IsHead(hitPart)
		local alive = (target:GetAttribute("Health") or 0) > 0
		local killed = Damage.Deal(target, if isHead then GUN.HeadDamage else GUN.BodyDamage, isHead, player)
		if alive then
			Remotes.HitConfirm:FireClient(player, isHead, killed)
		end
	end
	for _, other in Players:GetPlayers() do
		if other ~= player then
			Remotes.ShotEffect:FireClient(other, gun.Rifle, endPoint, normal, target ~= nil)
		end
	end
end

local function onReload(player: Player)
	local gun = held[player]
	if not gun or not isAlive(gun) then
		return
	end
	local rifle = gun.Rifle
	local ammo, reserve = rifle:GetAttribute("Ammo") :: number, rifle:GetAttribute("Reserve") :: number
	if not rifle:GetAttribute("Equipped") or rifle:GetAttribute("Reloading") or ammo >= GUN.MagazineSize or reserve == 0 then
		return
	end
	gun.ReloadId += 1
	local id = gun.ReloadId
	rifle:SetAttribute("Reloading", true)
	task.delay(GUN.ReloadTime - LAG_ALLOWANCE, function()
		if gun.ReloadId ~= id or held[player] ~= gun or not isAlive(gun) then
			return
		end
		local current = rifle:GetAttribute("Ammo") :: number
		local needed = GUN.MagazineSize - current
		if reserve >= 0 then
			needed = math.min(needed, reserve)
			rifle:SetAttribute("Reserve", reserve - needed)
		end
		rifle:SetAttribute("Ammo", current + needed)
		rifle:SetAttribute("Reloading", false)
	end)
end

Remotes.Fire.OnServerEvent:Connect(onFire)
Remotes.Reload.OnServerEvent:Connect(onReload)

Remotes.SetAiming.OnServerEvent:Connect(function(player, aiming)
	local gun = held[player]
	if gun and type(aiming) == "boolean" then
		gun.Rifle:SetAttribute("Aiming", aiming and gun.Rifle:GetAttribute("Equipped") == true)
	end
end)

Remotes.SetEquipped.OnServerEvent:Connect(function(player, equipped)
	local gun = held[player]
	if gun and isAlive(gun) and type(equipped) == "boolean" and gun.Rifle:GetAttribute("Equipped") ~= equipped then
		setEquipped(gun, equipped)
	end
end)

-- How far up or down the player looks, so friends see the rifle point the right way
Remotes.Pitch.OnServerEvent:Connect(function(player, pitch)
	local gun = held[player]
	if gun and type(pitch) == "number" and pitch == pitch then
		gun.Rifle:SetAttribute("Pitch", math.clamp(pitch, -1.2, 1.2))
	end
end)

local function onPlayer(player: Player)
	player.CharacterAdded:Connect(function(character)
		giveRifle(player, character)
	end)
	if player.Character then
		giveRifle(player, player.Character)
	end
end
Players.PlayerAdded:Connect(onPlayer)
Players.PlayerRemoving:Connect(function(player)
	held[player] = nil
end)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayer, player)
end
