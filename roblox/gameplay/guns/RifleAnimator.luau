--!strict
-- Plays the 7 rifle animations and decides which one shows.
--
--   Idle, Ready, Aim            how the rifle is held. They blend into each other.
--   Shoot                       added on top of Ready or Aim, so one animation works for both.
--   Reload, Equip, Unequip      take over the arms, then hand back to Idle, Ready or Aim.
--
-- To change an animation: open TestArea > Models > Rig_StarterRifle in the Animation Editor and save it with
-- the same name. The game uses the newest save on the next Play. The length does not matter: Shoot, Reload,
-- Equip and Unequip are stretched to the times in GunConfig.
-- Animation events (markers) play the sounds: "MagOut", "MagIn", "Bolt". "Grab" (in Equip) and "Holster"
-- (in Unequip) are the moments the rifle moves between the back and the hand.
-- Only the arms, head and rifle are used, so the legs keep walking.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Guns = ReplicatedStorage:WaitForChild("Guns")
local GunConfig = require(Guns:WaitForChild("GunConfig"))
local GUN = GunConfig.StarterRifle

type Key = { Time: number, CFrame: CFrame, Style: string, Direction: Enum.EasingDirection }
type Clip = { Length: number, Joints: { [string]: { Key } }, Markers: { { Name: string, At: number } } }

local EMPTY: Clip = { Length = 1, Joints = {}, Markers = {} }

local folder = Guns:WaitForChild("Animations")
while not folder:GetAttribute("Loaded") do -- the server copies the newest saves in first
	folder:GetAttributeChangedSignal("Loaded"):Wait()
end

local function loadClip(name: string): Clip
	local sequence = folder:WaitForChild(name, 10) :: KeyframeSequence?
	if not sequence then
		warn(`[Guns] The animation "{name}" is missing`)
		return EMPTY
	end
	local frames = sequence:GetKeyframes() :: { Keyframe }
	table.sort(frames, function(a, b)
		return a.Time < b.Time
	end)
	local clip: Clip = { Length = math.max(frames[#frames].Time, 0.01), Joints = {}, Markers = {} }
	for _, frame in frames do
		for _, pose in frame:GetDescendants() do
			if pose:IsA("Pose") and pose.Weight > 0 then
				clip.Joints[pose.Name] = clip.Joints[pose.Name] or {}
				table.insert(clip.Joints[pose.Name], {
					Time = frame.Time,
					CFrame = pose.CFrame,
					Style = pose.EasingStyle.Name,
					Direction = (Enum.EasingDirection :: any)[pose.EasingDirection.Name],
				})
			end
		end
		for _, marker in frame:GetMarkers() do
			table.insert(clip.Markers, { Name = marker.Name, At = frame.Time / clip.Length })
		end
	end
	return clip
end

local clips: { [string]: Clip } = {}
for _, name in { "Idle", "Ready", "Aim", "Shoot", "Reload", "Equip", "Unequip" } do
	clips[name] = loadClip(name)
end

local function ease(key: Key, alpha: number): number
	if key.Style == "Linear" then
		return alpha
	elseif key.Style == "Constant" then
		return 0
	end
	local style = if key.Style == "CubicV2" then "Cubic" else key.Style
	return TweenService:GetValue(alpha, (Enum.EasingStyle :: any)[style], key.Direction)
end

local function sample(clip: Clip, joint: string, time: number): CFrame
	local keys = clip.Joints[joint]
	if not keys then
		return CFrame.identity
	end
	if time <= keys[1].Time then
		return keys[1].CFrame
	end
	for i = 2, #keys do
		local a, b = keys[i - 1], keys[i]
		if time <= b.Time then
			return a.CFrame:Lerp(b.CFrame, ease(a, (time - a.Time) / math.max(b.Time - a.Time, 1e-4)))
		end
	end
	return keys[#keys].CFrame
end

local function markerAt(clip: Clip, name: string, default: number): number
	for _, marker in clip.Markers do
		if marker.Name == name then
			return marker.At
		end
	end
	return default
end
local GRAB, HOLSTER = markerAt(clips.Equip, "Grab", 0.4), markerAt(clips.Unequip, "Holster", 0.6)

local function smooth(x: number): number
	return x * x * (3 - 2 * x)
end

local function approach(value: number, goal: number, step: number): number
	return if value < goal then math.min(goal, value + step) else math.max(goal, value - step)
end

local HAND = GunConfig.HandJoint
local BACK = GunConfig.BackJoint

local RifleAnimator = {}
RifleAnimator.__index = RifleAnimator

function RifleAnimator.New(rifle: Model, onMarker: (string) -> ())
	local equipped = rifle:GetAttribute("Equipped") == true
	local self = {
		Rifle = rifle,
		OnMarker = onMarker,
		Equipped = equipped,
		Aiming = false,
		ReadyUntil = 0,
		Raise = 0, -- 0 Idle, 1 Ready
		Aim = 0, -- 1 Aim
		Arms = if equipped then 1 else 0, -- how much the rifle poses replace normal walking arms
		InHand = if equipped then 1 else 0,
		Action = nil :: string?,
		LastAction = "Reload",
		ActionStart = 0,
		ActionTime = 1,
		ActionPhase = 0,
		ActionWeight = 0,
		ReadyAfterReload = false,
		ShotStart = -100,
		ShotPhase = 1,
		Pitch = 0,
	}
	return setmetatable(self, RifleAnimator)
end

export type Animator = typeof(RifleAnimator.New(nil :: any, nil :: any))

local function start(self: Animator, action: string, time: number, from: number)
	self.Action = action
	self.LastAction = action
	self.ActionTime = time
	self.ActionStart = os.clock() - time * from
	self.ActionPhase = from
end

-- Bring the rifle up (and keep it up for a while)
function RifleAnimator.GetReady(self: Animator)
	self.ReadyUntil = math.max(self.ReadyUntil, os.clock() + GUN.ReadyTime)
end

-- Put the rifle down right away (to run), unless the player is aiming
function RifleAnimator.LowerRifle(self: Animator)
	self.ReadyUntil = 0
	self.ReadyAfterReload = self.Aiming
end

function RifleAnimator.SetAiming(self: Animator, aiming: boolean)
	if self.Aiming and not aiming then
		self:GetReady() -- stop aiming: first Ready, then Idle
	end
	self.Aiming = aiming
end

function RifleAnimator.Shoot(self: Animator)
	self:GetReady()
	self.ShotStart = os.clock()
	self.ShotPhase = 0
end

function RifleAnimator.Reload(self: Animator)
	self.ReadyAfterReload = self.Aiming or os.clock() < self.ReadyUntil
	start(self, "Reload", GUN.ReloadTime, 0)
end

function RifleAnimator.SetEquipped(self: Animator, equipped: boolean)
	if self.Equipped == equipped then
		return
	end
	-- Changing your mind halfway plays the other one from the same point
	local from = if self.Action == "Equip" or self.Action == "Unequip" then 1 - self.ActionPhase else 0
	self.Equipped = equipped
	self.Aiming = false
	self.ReadyUntil = 0
	if equipped then
		self.ActionWeight = 1
	end
	start(self, if equipped then "Equip" else "Unequip", if equipped then GUN.EquipTime else GUN.UnequipTime, from)
end

function RifleAnimator.IsBusy(self: Animator): boolean
	return self.Action ~= nil
end

function RifleAnimator.IsUp(self: Animator): boolean
	return self.Raise >= 0.95 or self.Aim >= 0.95
end

-- The rifle is up or on its way up (this is also when the camera locks)
function RifleAnimator.WantsUp(self: Animator): boolean
	return self.Aiming or os.clock() < self.ReadyUntil or (self.Action == "Reload" and self.ReadyAfterReload)
end

function RifleAnimator.TimeLeft(self: Animator): number
	return if self.Action then self.ActionStart + self.ActionTime - os.clock() else 0
end

-- The name of what is showing now (for the screen display and for testing)
function RifleAnimator.GetState(self: Animator): string
	if self.Action then
		return self.Action
	elseif not self.Equipped then
		return "Away"
	elseif self.Aiming then
		return "Aim"
	end
	return if os.clock() < self.ReadyUntil then "Ready" else "Idle"
end

local function playMarkers(self: Animator, clip: Clip, from: number, to: number)
	for _, marker in clip.Markers do
		if marker.At > from and marker.At <= to then
			self.OnMarker(marker.Name)
		end
	end
end

local function turnAround(height: number, angle: number): CFrame
	return CFrame.new(0, height, 0) * CFrame.Angles(angle, 0, 0) * CFrame.new(0, -height, 0)
end

function RifleAnimator.Update(self: Animator, dt: number, pitch: number)
	local now = os.clock()
	local rifle = self.Rifle
	local torso = rifle.Parent and rifle.Parent:FindFirstChild("Torso")
	local joint = rifle:FindFirstChild("RifleJoint") :: Motor6D?
	local root = rifle:FindFirstChild("RifleRoot")
	local right = torso and torso:FindFirstChild("Right Shoulder") :: Motor6D?
	local left = torso and torso:FindFirstChild("Left Shoulder") :: Motor6D?
	local neck = torso and torso:FindFirstChild("Neck") :: Motor6D?
	if not (joint and root and right and left and neck) then
		return
	end

	-- 1. Where are we in the current action?
	if self.Action then
		local phase = math.min((now - self.ActionStart) / self.ActionTime, 1)
		playMarkers(self, clips[self.Action], self.ActionPhase, phase)
		self.ActionPhase = phase
		if phase >= 1 then
			if self.Action == "Reload" and self.ReadyAfterReload then
				self:GetReady()
			end
			self.Action = nil
		end
	end
	local action = self.Action
	if self.ShotPhase < 1 then
		local phase = math.min((now - self.ShotStart) / GUN.FireDelay, 1)
		playMarkers(self, clips.Shoot, self.ShotPhase, phase)
		self.ShotPhase = phase
	end

	-- 2. Blend amounts
	local reloading = action == "Reload"
	local up = self:WantsUp()
	self.Raise = approach(self.Raise, if up then 1 else 0, dt / (if up then GUN.DrawTime else GUN.RelaxTime))
	self.Aim = approach(self.Aim, if self.Aiming and not reloading then 1 else 0, dt / GUN.AimTime)
	self.ActionWeight = approach(self.ActionWeight, if action then 1 else 0, dt / 0.14)
	self.Arms = approach(self.Arms, if self.Equipped or action == "Unequip" then 1 else 0, dt / 0.12)
	local held = if action == "Equip"
		then self.ActionPhase >= GRAB
		elseif action == "Unequip" then self.ActionPhase < HOLSTER
		else self.Equipped
	self.InHand = approach(self.InHand, if held then 1 else 0, dt / 0.1)
	self.Pitch += (pitch - self.Pitch) * (1 - math.exp(-dt * 25))

	if self.Arms <= 0 and self.InHand <= 0 then
		joint.Transform = CFrame.identity -- resting on the back
		return
	end

	-- 3. Mix the animations
	local raise, aim, actionWeight = smooth(self.Raise), smooth(self.Aim), smooth(self.ActionWeight)
	local idleClip, readyClip, aimClip, shootClip = clips.Idle, clips.Ready, clips.Aim, clips.Shoot
	local actionClip = clips[self.LastAction]
	local actionTime = self.ActionPhase * actionClip.Length
	local shootTime = self.ShotPhase * shootClip.Length
	local shooting = self.ShotPhase < 1
	local function pose(name: string): CFrame
		local result = sample(idleClip, name, now % idleClip.Length)
			:Lerp(sample(readyClip, name, now % readyClip.Length), raise)
			:Lerp(sample(aimClip, name, now % aimClip.Length), aim)
		if shooting then
			-- only what changes from the first frame of Shoot
			result *= sample(shootClip, name, 0):Inverse() * sample(shootClip, name, shootTime)
		end
		if actionWeight > 0 then
			result = result:Lerp(sample(actionClip, name, actionTime), actionWeight)
		end
		return result
	end

	-- 4. Look up and down with the camera. Both arms turn around the line between the shoulders,
	--    so both hands stay on the rifle.
	local follow = (0.45 + 0.4 * raise) + (1 - (0.45 + 0.4 * raise)) * aim
	follow *= 1 - 0.6 * actionWeight
	local look = math.clamp(self.Pitch, -1.1, 1.1)
	-- With the rifle up, the arms cancel the leaning and turning of the walk, so the barrel stays on target
	local steady = CFrame.identity
	local rootJoint = torso.Parent and torso.Parent:FindFirstChild("RootJoint", true) :: Motor6D?
	if rootJoint then
		local body = (rootJoint.C0 * rootJoint.Transform * rootJoint.C1:Inverse()).Rotation
		local amount = math.max(raise, aim) * (1 - 0.6 * actionWeight)
		steady = CFrame.new(0, 0.5, 0) * CFrame.identity:Lerp(body:Inverse(), amount) * CFrame.new(0, -0.5, 0)
	end
	local swing = steady * turnAround(0.5, look * follow)
	local arms = self.Arms
	right.Transform = right.Transform:Lerp(right.C0:Inverse() * swing * right.C0 * pose("Right Arm"), arms)
	left.Transform = left.Transform:Lerp(left.C0:Inverse() * swing * left.C0 * pose("Left Arm"), arms)
	neck.Transform = neck.Transform:Lerp(
		neck.C0:Inverse() * steady * turnAround(1, math.clamp(look, -0.7, 0.7) * 0.7) * neck.C0 * pose("Head"),
		arms * math.max(raise, aim, actionWeight) -- rifle down: the head belongs to the standing and walking animations
	)

	-- 5. The rifle: in the hand, on the back, or moving between them
	local armFromTorso = right.C0 * right.Transform * right.C1:Inverse()
	local place = BACK:Lerp(armFromTorso * HAND * pose("RifleRoot"), smooth(self.InHand))
	if joint.Part0 == torso then
		joint.Transform = joint.C0:Inverse() * place
	else
		joint.Transform = joint.C0:Inverse() * armFromTorso:Inverse() * place
	end

	-- 6. Moving parts
	for _, name in { "Bolt", "Magazine", "Trigger" } do
		local part = root:FindFirstChild(name)
		if part and part:IsA("Motor6D") then
			part.Transform = pose(name)
		end
	end
	local magazine = rifle:FindFirstChild("Magazine") :: BasePart?
	local magazineJoint = root:FindFirstChild("Magazine") :: Motor6D?
	if magazine and magazineJoint then
		-- far from the rifle means it is in the pocket
		magazine.LocalTransparencyModifier = if magazineJoint.Transform.Position.Magnitude > 1 then 1 else 0
	end
end

return RifleAnimator
