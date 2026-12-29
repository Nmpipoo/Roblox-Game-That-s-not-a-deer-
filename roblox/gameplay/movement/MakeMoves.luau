-- Makes FastWalk (from the team's Walk) and Run, and saves them in ReplicatedStorage > Movement > Animations.
-- Run it in the command bar (edit mode). Running it again REPLACES FastWalk and Run, also if they were edited by hand.
local folder = game:GetService("ReplicatedStorage").Movement.Animations
local ANG, GROUND = CFrame.Angles, -3

local FAST = { Speed = 8, LegSwing = 1.24, ArmSwing = 1.4, Lean = 4, Twist = 1.3, Drop = 0.06 }
local RUN = { Speed = 16, Length = 0.5, StepFront = -1.05, StepBack = 1.5, Lean = 12, Lift = 0.55, ArmSwing = 46, ArmForward = 8, ArmOut = 8, Twist = 8 }

-- The joints of every R6 character
local J = {
	Torso = { CFrame.new(0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0), CFrame.new(0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0) },
	Head = { CFrame.new(0, 1, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0), CFrame.new(0, -0.5, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0) },
	["Right Arm"] = { CFrame.new(1, 0.5, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0), CFrame.new(-0.5, 0.5, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0) },
	["Left Arm"] = { CFrame.new(-1, 0.5, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0), CFrame.new(0.5, 0.5, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0) },
	["Right Leg"] = { CFrame.new(1, -1, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0), CFrame.new(0.5, 1, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0) },
	["Left Leg"] = { CFrame.new(-1, -1, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0), CFrame.new(-0.5, 1, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0) },
}
local function place(part, transform)
	return J[part][1] * transform * J[part][2]:Inverse()
end
local function transform(part, at)
	return J[part][1]:Inverse() * at * J[part][2]
end
local function scale(cf, amount)
	local axis, angle = cf:ToAxisAngle()
	return CFrame.new(cf.Position) * (if angle * amount > 1e-5 then CFrame.fromAxisAngle(axis, angle * amount) else CFrame.identity)
end
local function sole(leg)
	return leg.Position.Y - math.abs(leg.UpVector.Y) - 0.5 * (math.abs(leg.RightVector.Y) + math.abs(leg.LookVector.Y))
end
local function ground(leg, height)
	return leg + Vector3.new(0, GROUND + height - sole(leg), 0)
end
local function levelHead(body, pose, amount)
	local steady = CFrame.identity:Lerp(body.Rotation:Inverse(), amount)
	return transform("Head", CFrame.new(0, 1, 0) * steady * CFrame.new(0, -1, 0) * pose)
end

local function save(name, length, frames)
	local sequence = Instance.new("KeyframeSequence")
	sequence.Name, sequence.Loop, sequence.Priority = name, true, Enum.AnimationPriority.Movement
	for _, frame in frames do
		local keyframe = Instance.new("Keyframe")
		keyframe.Time = frame.Phase * length
		local function pose(part, cf, parent)
			local p = Instance.new("Pose")
			p.Name, p.CFrame, p.EasingStyle, p.Weight = part, cf, Enum.PoseEasingStyle.Linear, if part == "HumanoidRootPart" then 0 else 1
			p.Parent = parent
			return p
		end
		local torso = pose("Torso", frame.Torso, pose("HumanoidRootPart", CFrame.identity, keyframe))
		for part, cf in frame do
			if part ~= "Torso" and part ~= "Phase" then
				pose(part, cf, torso)
			end
		end
		keyframe.Parent = sequence
	end
	if folder:FindFirstChild(name) then
		folder[name]:Destroy()
	end
	sequence.Parent = folder
end

-- FastWalk: the same walk, with longer and quicker steps, a little lean and more arms
local walk = folder.Walk:GetKeyframes()
table.sort(walk, function(a, b)
	return a.Time < b.Time
end)
local walkLength = walk[#walk].Time
local frames, travel, twistSign = {}, 0, 1
local last
for i, keyframe in walk do
	local from = {}
	for _, p in keyframe:GetDescendants() do
		if p:IsA("Pose") then
			from[p.Name] = p.CFrame
		end
	end
	local phase = keyframe.Time / walkLength
	local body = place("Torso", from.Torso)
	if i == 1 then
		twistSign = -math.sign(body.LookVector.X)
	end
	local lean = ANG(-math.rad(FAST.Lean), 0, 0)
	local newBody = CFrame.new(0, -FAST.Drop * (1 + math.cos(phase * math.pi * 4)) / 2, 0) * lean * scale(body, FAST.Twist)
	local frame = { Phase = phase, Torso = transform("Torso", newBody) }
	local feet = {}
	for part, side in { ["Right Leg"] = 1, ["Left Leg"] = -1 } do
		local socket = Vector3.new(side * 0.5, -1, 0)
		local swing = CFrame.new(-socket) * body * place(part, from[part]) * CFrame.new(0, 1, 0)
		local lift = math.max(sole(CFrame.new(socket) * swing * CFrame.new(0, -1, 0)) - GROUND, 0)
		local leg = ground(CFrame.new(socket + Vector3.new(0, 0, math.sin(math.rad(FAST.Lean)))) * scale(swing, FAST.LegSwing) * CFrame.new(0, -1, 0), lift * 1.1)
		frame[part] = transform(part, newBody:Inverse() * leg)
		feet[part] = { Z = (leg * Vector3.new(0, -1, 0)).Z, Lift = lift }
	end
	if last then
		local low = if feet["Right Leg"].Lift < feet["Left Leg"].Lift then "Right Leg" else "Left Leg"
		travel += feet[low].Z - last[low].Z
	end
	last = feet
	for _, part in { "Right Arm", "Left Arm" } do
		frame[part] = scale(from[part], FAST.ArmSwing)
	end
	frame.Head = levelHead(lean, place("Head", from.Head), 0.8)
	table.insert(frames, frame)
end
save("FastWalk", travel / FAST.Speed, frames)

-- Run: one foot at a time on the ground, and a short moment in the air between the steps
local stride = RUN.Speed * RUN.Length
local reach = RUN.StepBack - RUN.StepFront
local duty = reach / stride -- the part of the cycle a foot is on the ground
frames = {}
local COUNT = 30
for i = 0, COUNT do
	local phase = i / COUNT
	local wave = math.cos((phase - 0.02) * math.pi * 2)
	local bob = -0.08 - 0.12 * math.cos((phase - duty / 2) * math.pi * 4)
	local lean = ANG(-math.rad(RUN.Lean), 0, 0)
	local body = CFrame.new(0, bob, 0) * lean * ANG(0, twistSign * math.rad(RUN.Twist) * wave, 0)
	local frame = { Phase = phase, Torso = transform("Torso", body) }
	for part, side in { ["Right Leg"] = 1, ["Left Leg"] = -1 } do
		local p = (phase + (if side == 1 then 0 else 0.5)) % 1
		local z, height
		if p < duty then
			z, height = RUN.StepFront + reach * p / duty, 0
		else
			local t = (p - duty) / (1 - duty)
			local speed = stride * (1 - duty) * 0.5
			z = (2 * t ^ 3 - 3 * t ^ 2 + 1) * RUN.StepBack
				+ (t ^ 3 - 2 * t ^ 2 + t) * speed
				+ (3 * t ^ 2 - 2 * t ^ 3) * RUN.StepFront
				+ (t ^ 3 - t ^ 2) * speed
			height = RUN.Lift * math.sin(math.pi * t ^ 0.85)
		end
		local hip = Vector3.new(side * 0.5, -1, (lean * Vector3.new(0, -1, 0)).Z)
		local angle = math.asin(math.clamp((hip.Z - z) / 2, -0.95, 0.95))
		local leg = ground(CFrame.new(hip) * ANG(angle, 0, 0) * CFrame.new(0, -1, 0), height)
		frame[part] = transform(part, body:Inverse() * leg)
	end
	for part, side in { ["Right Arm"] = 1, ["Left Arm"] = -1 } do
		local angle = math.rad(RUN.ArmForward - RUN.ArmSwing * wave * side)
		frame[part] = transform(part, CFrame.new(side * 1.5, 0.5, 0) * ANG(angle, 0, side * math.rad(RUN.ArmOut)) * CFrame.new(0, -0.5, 0))
	end
	frame.Head = levelHead(body, CFrame.new(0, 1.5, 0), 0.8)
	table.insert(frames, frame)
end
save("Run", RUN.Length, frames)
game:GetService("ChangeHistoryService"):SetWaypoint("Make FastWalk and Run")
print(("FastWalk: %.2f studs a cycle, %.2f s. Run: %.2f studs a cycle, on the ground %.0f%%"):format(travel, travel / FAST.Speed, stride, duty * 100))
return true
