--!strict
-- Our own walk and standing for every player, made from the team's animations in Movement > Animations:
--   Walk, FastWalk, Run    mixed by how fast the character moves. They play forward; moving any other way,
--                          this script turns the swing of the legs that way.
--   IdleRelax              standing, rifle on the back
--   IdleAlert              standing, rifle in the hands but down
-- Jumping, falling, climbing and sitting are still Roblox's animations.
-- It only reads how fast a character moves, so every screen can do it for every player without any messages.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Movement = ReplicatedStorage:WaitForChild("Movement")
local CONFIG = require(Movement:WaitForChild("WalkConfig"))

type Frame = { Time: number, Joints: { [string]: CFrame } }
type Clip = { Length: number, Frames: { Frame } }
type Gait = {
	Clip: Clip,
	Speed: number, -- studs a second the feet move when the animation plays at its normal speed
	Stride: number, -- studs one cycle covers
	Contact: number, -- the part of the cycle a foot is on the ground
}
type Joints = { [string]: Motor6D }
type Pose = { [string]: CFrame } -- a Motor6D.Transform for every body part
type Walker = {
	Phase: number, -- 0 to 1 through the walk
	Clock: number, -- seconds through the standing animations
	Ground: number, -- 0: Roblox's animations (jumping...), 1: ours
	Amount: number, -- 0 standing, 1 walking
	Alert: number, -- 0 relaxed, 1 alert
	Direction: Vector3, -- where it walks, seen from the character (-Z is forward). Shorter than 1 while it changes
	DirectionSpeed: Vector3,
	Goal: Vector3,
	Last: Pose?, -- the walk of the frame before
	Offset: Pose?, -- what is left of the old pose after a sudden turn
	OffsetLeft: number, -- 1 to 0
	Backward: boolean,
	LegYaw: number,
	LegYawSpeed: number,
	SlowVelocity: Vector3,
	OnGround: boolean,
	GroundCheck: number,
}

local GROUND = -3 -- from the middle of the character, in studs (R6)
local PARTS = { "Torso", "Right Leg", "Left Leg", "Right Arm", "Left Arm", "Head" }

local function loadClip(name: string): Clip
	local sequence = Movement:WaitForChild("Animations"):WaitForChild(name) :: KeyframeSequence
	local clip: Clip = { Length = 0, Frames = {} }
	for _, keyframe in sequence:GetKeyframes() :: { Keyframe } do
		local frame: Frame = { Time = keyframe.Time, Joints = {} }
		for _, pose in keyframe:GetDescendants() do
			if pose:IsA("Pose") and pose.Weight > 0 then
				frame.Joints[pose.Name] = pose.CFrame
			end
		end
		table.insert(clip.Frames, frame)
		clip.Length = math.max(clip.Length, keyframe.Time)
	end
	table.sort(clip.Frames, function(a, b)
		return a.Time < b.Time
	end)
	return clip
end
local RELAX, ALERT = loadClip("IdleRelax"), loadClip("IdleAlert")

local function sample(clip: Clip, time: number): Pose
	time %= clip.Length
	local frames = clip.Frames
	local next = 2
	while next < #frames and frames[next].Time < time do
		next += 1
	end
	local a, b = frames[next - 1], frames[next]
	local alpha = math.clamp((time - a.Time) / (b.Time - a.Time), 0, 1)
	local pose: Pose = {}
	for _, part in PARTS do
		local from = a.Joints[part] or CFrame.identity
		pose[part] = from:Lerp(b.Joints[part] or from, alpha)
	end
	return pose
end

local function mix(a: Pose, b: Pose, amount: number): Pose
	local pose: Pose = {}
	for _, part in PARTS do
		pose[part] = a[part]:Lerp(b[part], amount)
	end
	return pose
end

-- The height of the lowest corner of a leg
local function sole(leg: CFrame): number
	return leg.Position.Y - math.abs(leg.UpVector.Y) - 0.5 * (math.abs(leg.RightVector.Y) + math.abs(leg.LookVector.Y))
end

local function legFromRoot(joints: Joints, pose: Pose, part: string): CFrame
	local body, hip = joints.Torso, joints[part]
	return body.C0 * pose.Torso * body.C1:Inverse() * hip.C0 * pose[part] * hip.C1:Inverse()
end

-- Measures how fast the feet move over the ground in an animation, so a changed animation still fits by itself
local function measure(clip: Clip, joints: Joints): Gait
	local STEPS = 120
	local travel, onGround = 0, 0
	for _, part in { "Right Leg", "Left Leg" } do
		local before: CFrame? = nil
		for i = 0, STEPS do
			local leg = legFromRoot(joints, sample(clip, clip.Length * math.min(i / STEPS, 0.9999)), part)
			if before and math.max(sole(leg), sole(before)) < GROUND + 0.03 then
				travel += (leg * Vector3.new(0, -1, 0)).Z - (before * Vector3.new(0, -1, 0)).Z
				onGround += 1
			end
			before = leg
		end
	end
	local stride = travel / math.max(onGround, 1) * STEPS
	return { Clip = clip, Speed = stride / clip.Length, Stride = stride, Contact = onGround / STEPS / 2 }
end

local gaits: { Gait } = {}
local function loadGaits(joints: Joints)
	for _, name in { "Walk", "FastWalk", "Run" } do
		table.insert(gaits, measure(loadClip(name), joints))
	end
end

-- The two animations around this speed, and how much of the second one
local function gaitsFor(speed: number): (Gait, Gait, number)
	for i = 2, #gaits do
		local a, b = gaits[i - 1], gaits[i]
		if speed < b.Speed then
			return a, b, math.clamp((speed - a.Speed) / (b.Speed - a.Speed), 0, 1)
		end
	end
	return gaits[#gaits], gaits[#gaits], 0
end

-- Turns a movement made for walking forward into any direction. In the middle of a change the direction is
-- shorter than 1, and the movement gets smaller with it, so nothing ever jumps to the other side.
local function steer(movement: CFrame, direction: Vector3): CFrame
	local c, s = -direction.Z, -direction.X
	local function turn(v: Vector3): Vector3
		return Vector3.new(c * v.X + s * v.Z, v.Y, c * v.Z - s * v.X)
	end
	local axis, angle = movement:ToAxisAngle()
	local spin = turn(axis * angle)
	local result = CFrame.new(turn(movement.Position))
	return if spin.Magnitude > 1e-4 then result * CFrame.fromAxisAngle(spin.Unit, spin.Magnitude) else result
end

-- The walk or run, turned to any direction. Straight forward it is exactly the animation.
local function movePose(joints: Joints, pose: Pose, direction: Vector3, legYaw: number, extraLean: Vector3): Pose
	local sideways = math.min(math.abs(direction.X), 1)
	local bodyTurn = CFrame.Angles(0, math.rad(CONFIG.BodyTurn) * legYaw / (math.pi / 2), 0)
	local rootJoint = joints.Torso
	local body = rootJoint.C0 * pose.Torso * rootJoint.C1:Inverse()
	local newBody = CFrame.Angles(extraLean.Z, 0, -extraLean.X) * steer(body, direction) * bodyTurn

	for part, side in { ["Right Leg"] = 1, ["Left Leg"] = -1 } do
		local hip = joints[part]
		local socket = Vector3.new(side * 0.5, -1, 0)
		local old = legFromRoot(joints, pose, part)
		-- Legs turned sideways are deeper than the body, so lift them less or they show through the shirt
		local lift = math.max(sole(old) - GROUND, 0) * (1 - 0.5 * sideways)
		-- How the leg moves around its hip, first walking forward, then in the direction we want
		local swing = CFrame.new(-socket) * old * CFrame.new(0, 1, 0)
		swing = CFrame.identity:Lerp(swing, 1 + (CONFIG.SideStep - 1) * sideways)
		local leg = CFrame.new(bodyTurn * socket)
			* steer(swing, direction)
			* CFrame.Angles(0, legYaw * CONFIG.LegTurn, 0)
			* CFrame.new(0, -1, 0)
		-- Smaller sideways steps reach less far down, so put the foot back at the right height
		leg += Vector3.new(0, GROUND + lift - sole(leg), 0)
		pose[part] = hip.C0:Inverse() * newBody:Inverse() * leg * hip.C1
	end
	pose.Torso = rootJoint.C0:Inverse() * newBody * rootJoint.C1
	for _, part in { "Right Arm", "Left Arm" } do
		pose[part] = CFrame.identity:Lerp(pose[part], 1 - 0.5 * sideways)
	end
	return pose
end

local function findJoints(root: Instance, torso: Instance): Joints?
	local joints: Joints = {}
	for part, name in {
		["Right Leg"] = "Right Hip",
		["Left Leg"] = "Left Hip",
		["Right Arm"] = "Right Shoulder",
		["Left Arm"] = "Left Shoulder",
		Head = "Neck",
		Torso = "RootJoint",
	} do
		local joint = (if part == "Torso" then root else torso):FindFirstChild(name)
		if not (joint and joint:IsA("Motor6D")) then
			return nil
		end
		joints[part] = joint
	end
	return joints
end

-- Alert: the rifle is in the hands, but not up
local function isAlert(character: Model): boolean
	local rifle = character:FindFirstChild("Rifle")
	if not rifle or not rifle:GetAttribute("Equipped") or rifle:GetAttribute("Aiming") then
		return false
	end
	local state = rifle:GetAttribute("State") -- only known for my own rifle
	return state == nil or state == "Idle"
end

local function smooth(x: number): number
	return x * x * (3 - 2 * x)
end

-- A soft spring that starts and stops gently and never overshoots
local function glide(value: any, speed: any, goal: any, time: number, dt: number): (any, any)
	local omega = 4.8 / time
	local offset = value - goal
	local change = (speed + offset * omega) * dt
	local fade = math.exp(-omega * dt)
	return goal + (offset + change) * fade, (speed - change * omega) * fade
end

local WalkAnimator = {}

local walkers: { [Model]: Walker } = {}

local rayParams = RaycastParams.new()
rayParams.RespectCanCollide = true

local function update(character: Model, dt: number)
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local torso = character:FindFirstChild("Torso")
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local joints = root and torso and findJoints(root, torso)
	if not (root and joints and humanoid) or humanoid.Health <= 0 then
		walkers[character] = nil
		return
	end
	if #gaits == 0 then
		loadGaits(joints)
	end
	local walker = walkers[character]
	if not walker then
		walker = {
			Phase = 0,
			Clock = math.random() * RELAX.Length, -- so a group does not breathe together
			Ground = 0,
			Amount = 0,
			Alert = 0,
			Direction = -Vector3.zAxis,
			DirectionSpeed = Vector3.zero,
			Goal = -Vector3.zAxis,
			OffsetLeft = 0,
			Backward = false,
			LegYaw = 0,
			LegYawSpeed = 0,
			SlowVelocity = Vector3.zero,
			OnGround = true,
			GroundCheck = 0,
		}
		walkers[character] = walker
	end

	walker.GroundCheck -= dt
	if walker.GroundCheck <= 0 then
		walker.GroundCheck = 0.05
		rayParams.FilterDescendantsInstances = { character }
		walker.OnGround = workspace:Raycast(root.Position, Vector3.new(0, -4.2, 0), rayParams) ~= nil
	end

	local velocity = root.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity) * Vector3.new(1, 0, 1)
	local speed = velocity.Magnitude
	local ours = walker.OnGround and not humanoid.Sit
	local walking = speed > 0.8 and ours
	local step = dt / CONFIG.BlendTime
	walker.Amount = math.clamp(walker.Amount + (if walking then step else -step), 0, 1)
	walker.Ground = math.clamp(walker.Ground + (if ours then dt else -dt) / 0.15, 0, 1)
	walker.Alert = math.clamp(walker.Alert + (if isAlert(character) then dt else -dt) / CONFIG.AlertTime, 0, 1)
	walker.Clock += dt
	walker.SlowVelocity = walker.SlowVelocity:Lerp(velocity, 1 - math.exp(-dt * 7))
	if walker.Amount <= 0 then
		walker.Phase = CONFIG.StartPhase -- the next walk starts with the feet close together
	end
	if walker.Ground <= 0 then
		return
	end

	local slower, faster, blend = gaitsFor(speed)
	local turnedAround = false
	if walking then
		if walker.Amount <= step then -- just starting
			walker.Goal = velocity / speed
			walker.Direction, walker.DirectionSpeed = walker.Goal, Vector3.zero
		elseif speed > 1.5 then
			walker.Goal = velocity / speed
		end
		local goal = walker.Goal
		if goal:Dot(walker.Direction) < -0.1 then
			-- Suddenly the other way. Walking left is the same as walking right with the time running backward, so we
			-- continue from the mirrored moment: both feet stay exactly where they are and just start going back.
			local contact = slower.Contact + (faster.Contact - slower.Contact) * blend
			walker.Direction, walker.DirectionSpeed = -walker.Direction, Vector3.zero
			walker.Phase = (contact - walker.Phase) % 1
			turnedAround = true
		end
		walker.Direction, walker.DirectionSpeed = glide(walker.Direction, walker.DirectionSpeed, goal, CONFIG.TurnTime, dt)
		-- The legs turn toward the walk. Walking back they turn the other way and step backward
		if goal.Z > 0.25 then
			walker.Backward = true
		elseif goal.Z < 0.1 then
			walker.Backward = false
		end
		local ahead = if walker.Backward then -goal else goal
		local yaw = math.clamp(math.atan2(-ahead.X, -ahead.Z), -math.pi / 2, math.pi / 2)
		walker.LegYaw, walker.LegYawSpeed = glide(walker.LegYaw, walker.LegYawSpeed, yaw, CONFIG.TurnTime, dt)
	end
	-- The steps are exactly as fast as the ground, so the feet do not slide
	local sideways = math.min(math.abs(walker.Direction.X), 1)
	local stride = (slower.Stride + (faster.Stride - slower.Stride) * blend) * (1 + (CONFIG.SideStep - 1) * sideways)
	walker.Phase = (walker.Phase + dt * math.min(speed / stride, CONFIG.FastestSteps)) % 1

	local pose: Pose
	if walker.Amount < 1 then
		pose = sample(RELAX, walker.Clock)
		if walker.Alert > 0 then
			pose = mix(pose, sample(ALERT, walker.Clock), smooth(walker.Alert))
		end
	end
	if walker.Amount > 0 then
		local change = (velocity - walker.SlowVelocity) / CONFIG.RunSpeed
		if change.Magnitude > 1 then
			change = change.Unit
		end
		local steps = sample(slower.Clip, walker.Phase * slower.Clip.Length)
		if blend > 0 then
			steps = mix(steps, sample(faster.Clip, walker.Phase * faster.Clip.Length), blend)
		end
		local walk = movePose(joints, steps, walker.Direction, walker.LegYaw, change * math.rad(CONFIG.StartLean))
		-- After a sudden turn, the small difference to the old pose fades away
		if turnedAround and walker.Last then
			local offset: Pose = {}
			for _, part in PARTS do
				offset[part] = walk[part]:Inverse() * walker.Last[part]
			end
			walker.Offset, walker.OffsetLeft = offset, 1
		end
		if walker.Offset and walker.OffsetLeft > 0 then
			for _, part in PARTS do
				walk[part] *= CFrame.identity:Lerp(walker.Offset[part], smooth(walker.OffsetLeft))
			end
			walker.OffsetLeft -= dt / CONFIG.TurnTime
		end
		walker.Last = walk
		pose = if walker.Amount < 1 then mix(pose, walk, smooth(walker.Amount)) else walk
	end
	local ground = smooth(walker.Ground)
	for part, joint in joints do
		joint.Transform = joint.Transform:Lerp(pose[part], ground)
	end
end

-- Every step of the game, before the rifle takes over the arms
function WalkAnimator.UpdateAll(dt: number)
	for character in walkers do
		if not character:IsDescendantOf(workspace) then
			walkers[character] = nil
		end
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			update(player.Character, dt)
		end
	end
end

return WalkAnimator
