--!strict
-- What a shot looks and sounds like. Runs on every player's own screen.
local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local GunConfig = require(ReplicatedStorage:WaitForChild("Guns"):WaitForChild("GunConfig"))

local GunEffects = {}

local function wire(from: Instance, to: Instance)
	local connection = Instance.new("Wire")
	connection.SourceInstance = from
	connection.TargetInstance = to
	connection.Parent = to
end

-- Sound that comes from the rifle, so friends far away sound far away
function GunEffects.Play(rifle: Model, soundName: string, volume: number?)
	local root = rifle:FindFirstChild("RifleRoot")
	if not root then
		return
	end
	local emitter = root:FindFirstChild("GunEmitter") :: AudioEmitter?
	if not emitter then
		local new = Instance.new("AudioEmitter")
		new.Name = "GunEmitter"
		new:SetDistanceAttenuation({ [0] = 1, [25] = 0.8, [120] = 0.4, [350] = 0.12, [700] = 0 })
		new.Parent = root
		emitter = new
	end
	assert(emitter)
	local player = emitter:FindFirstChild(soundName) :: AudioPlayer?
	if not player then
		local new = Instance.new("AudioPlayer")
		new.Name = soundName
		new.Asset = GunConfig.Sounds[soundName]
		new.Volume = volume or 1
		new.Parent = emitter
		wire(new, emitter)
		player = new
	end
	assert(player)
	player.TimePosition = 0
	player:Play()
end

local flatOutput: AudioDeviceOutput? = nil
function GunEffects.PlayFlat(soundName: string, volume: number, speed: number)
	local SoundService = game:GetService("SoundService")
	if not flatOutput then
		local new = Instance.new("AudioDeviceOutput")
		new.Name = "GunOutput"
		new.Parent = SoundService
		flatOutput = new
	end
	local player = Instance.new("AudioPlayer")
	player.Asset = GunConfig.Sounds[soundName]
	player.Volume = volume
	player.PlaybackSpeed = speed
	player.Parent = SoundService
	wire(player, flatOutput :: AudioDeviceOutput)
	player:Play()
	Debris:AddItem(player, 3)
end

local function effectPart(size: Vector3, cframe: CFrame, color: Color3, material: Enum.Material): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = material
	part.Parent = workspace
	return part
end

local function puff(position: Vector3, normal: Vector3, color: Color3, amount: number)
	local part = effectPart(Vector3.one * 0.1, CFrame.lookAlong(position, normal), color, Enum.Material.Plastic)
	part.Transparency = 1
	local emitter = Instance.new("ParticleEmitter")
	emitter.Enabled = false
	emitter.Texture = "rbxasset://textures/particles/smoke_main.dds"
	emitter.Color = ColorSequence.new(color)
	emitter.LightInfluence = 1
	emitter.Transparency = NumberSequence.new(0.35, 1)
	emitter.Size = NumberSequence.new(0.35, 1.7)
	emitter.Lifetime = NumberRange.new(0.35, 0.7)
	emitter.Speed = NumberRange.new(3, 8)
	emitter.SpreadAngle = Vector2.new(35, 35)
	emitter.Drag = 5
	emitter.EmissionDirection = Enum.NormalId.Front
	emitter.Parent = part
	emitter:Emit(amount)
	Debris:AddItem(part, 1)
end

function GunEffects.Shot(rifle: Model, endPoint: Vector3, normal: Vector3?, hitTarget: boolean)
	local root = rifle:FindFirstChild("RifleRoot")
	local muzzle = root and root:FindFirstChild("Muzzle") :: Attachment?
	if not muzzle then
		return
	end
	GunEffects.Play(rifle, "Shot")
	local start = muzzle.WorldPosition
	local offset = endPoint - start
	local forward = if offset.Magnitude > 0.1 then offset.Unit else muzzle.WorldCFrame.LookVector

	-- flash: two crossed low-poly shards and a short light
	for i = 1, 2 do
		local shard = effectPart(
			Vector3.new(0.35, 0.35, 1.1),
			CFrame.lookAlong(start + forward * 0.5, forward) * CFrame.Angles(0, 0, math.rad(45 * i + math.random(0, 40))),
			Color3.fromRGB(255, 190, 90),
			Enum.Material.Neon
		)
		TweenService:Create(shard, TweenInfo.new(0.07), { Size = Vector3.new(0.05, 0.05, 1.6), Transparency = 1 }):Play()
		if i == 1 then
			local light = Instance.new("PointLight")
			light.Color = Color3.fromRGB(255, 180, 100)
			light.Range = 22
			light.Brightness = 5
			light.Parent = shard
			TweenService:Create(light, TweenInfo.new(0.09), { Brightness = 0 }):Play()
		end
		Debris:AddItem(shard, 0.12)
	end
	puff(start + forward * 0.4, forward, Color3.fromRGB(190, 184, 176), 5)

	if offset.Magnitude > 4 then
		local trail = effectPart(
			Vector3.new(0.06, 0.06, offset.Magnitude),
			CFrame.lookAt(start + offset / 2, endPoint),
			Color3.fromRGB(255, 222, 170),
			Enum.Material.Neon
		)
		trail.Transparency = 0.45
		TweenService:Create(trail, TweenInfo.new(0.14), { Transparency = 1 }):Play()
		Debris:AddItem(trail, 0.2)
	end
	if normal then
		puff(endPoint, normal, if hitTarget then Color3.fromRGB(196, 132, 84) else Color3.fromRGB(140, 122, 100), if hitTarget then 10 else 7)
	end
end

return GunEffects
