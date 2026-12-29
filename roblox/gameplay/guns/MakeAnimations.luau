-- Tool, not game code. Run in the Studio command bar (Edit). Makes the first versions of the rifle animations.
-- The trigger always sits in the right hand. Everything is worked out from where the rifle is, then baked to keyframes.
local V, CF, rad = Vector3.new, CFrame.new, math.rad
local rig = workspace.TestArea.Models.Rig_StarterRifle
local torso = rig.Torso
local rs, ls = torso["Right Shoulder"], torso["Left Shoulder"]
local GunConfig = require(game.ReplicatedStorage.Guns.GunConfig:Clone())
local HAND, BACK = GunConfig.HandJoint, GunConfig.BackJoint
local TRIGGER = V(0, -0.05, -0.37)
local GRIP = V(-0.15, -1.02, -0.14) -- the spot on the right hand where the trigger sits
local MAG = V(0, -0.1225, -0.8143)
local BOLT_HANDLE = V(0.3, 0.12, -0.55)

local M = {}
local function armRotation(shoulder, hand)
	local up = (shoulder - hand).Unit
	local right = (Vector3.xAxis - up * up.X).Unit
	return CFrame.fromMatrix(Vector3.zero, right, up)
end
function M.rightArm(shoulder, target, grip)
	local r = armRotation(shoulder, target)
	return r + (target - r * (grip or GRIP))
end
function M.leftArm(shoulder, target)
	local r = armRotation(shoulder, target)
	return r + (target - r * V(0, -1, 0))
end
-- frame: Rifle, Right, Left (all from the torso), Head, Bolt, Magazine (offsets)
function M.poses(f)
	return {
		["Right Arm"] = rs.C0:Inverse() * f.Right * rs.C1,
		["Left Arm"] = ls.C0:Inverse() * f.Left * ls.C1,
		RifleRoot = HAND:Inverse() * f.Right:Inverse() * f.Rifle,
		Head = f.Head or CF(),
		Bolt = CF(f.Bolt or Vector3.zero),
		Magazine = CF(f.Magazine or Vector3.zero),
		Trigger = CF(f.Trigger or Vector3.zero),
	}
end
function M.fromPoses(P)
	local right = rs.C0 * P["Right Arm"] * rs.C1:Inverse()
	return { Right = right, Left = ls.C0 * P["Left Arm"] * ls.C1:Inverse(), Rifle = right * HAND * P.RifleRoot, Head = P.Head }
end
function M.read(sequence)
	local list = {}
	for _, k in sequence:GetKeyframes() do
		local P = {}
		for _, p in k:GetDescendants() do
			if p:IsA("Pose") then P[p.Name] = p.CFrame end
		end
		table.insert(list, { Time = k.Time, Frame = M.fromPoses(P) })
	end
	table.sort(list, function(a, b) return a.Time < b.Time end)
	return list
end
local template = game.ServerStorage.Models.Animations.Rig_StarterRifle__Rifle_IdleHold:GetKeyframes()[1]
function M.write(name, frames, loop, markers)
	local seq = Instance.new("KeyframeSequence")
	seq.Name, seq.Loop, seq.Priority = name, loop, Enum.AnimationPriority.Action
	for _, item in frames do
		local k = template:Clone()
		k.Time = item.Time
		local P = M.poses(item.Frame)
		for _, p in k:GetDescendants() do
			if p:IsA("Pose") then
				p.CFrame = P[p.Name] or CF()
				p.Weight = if P[p.Name] then 1 else 0
				p.EasingStyle = Enum.PoseEasingStyle.Linear
			end
		end
		for _, m in markers or {} do
			if math.abs(m[2] - item.Time) < 1e-3 then
				local marker = Instance.new("KeyframeMarker")
				marker.Name = m[1]
				marker.Parent = k
			end
		end
		k.Parent = seq
	end
	return seq
end
function M.at(list, t)
	for i = 2, #list do
		if t <= list[i].Time then
			local a, b = list[i - 1], list[i]
			local x = (t - a.Time) / (b.Time - a.Time)
			x = if b.Linear then x else x * x * (3 - 2 * x)
			return a, b, x
		end
	end
	return list[#list], list[#list], 0
end
local function lerp(a, b, x) return if typeof(a) == "number" then a + (b - a) * x else a:Lerp(b, x) end
-- keys: Time, Rifle, SR/SL shoulders, RH/LH hand targets: "rifle space" V or a function(rifle) , OnTorso flags
function M.bake(keys, step, length)
	local out = {}
	for i = 0, math.floor(length / step + 0.5) do
		local t = i * step
		local a, b, x = M.at(keys, t)
		local rifle = a.Rifle:Lerp(b.Rifle, x)
		local function hand(field, default)
			local function point(key)
				local v = key[field] or default
				return if key[field .. "Torso"] then key[field .. "Torso"] else rifle * v
			end
			return point(a):Lerp(point(b), x)
		end
		local right = M.rightArm(lerp(a.SR, b.SR, x), hand("RH", TRIGGER))
		local left = M.leftArm(lerp(a.SL, b.SL, x), hand("LH", V(-0.36, -0.37, -1.35)))
		local zero = Vector3.zero
		local mag = lerp(a.Mag or zero, b.Mag or zero, x)
		if a.MagInHand and b.MagInHand then
			mag = rifle:PointToObjectSpace(left * V(0.2, -1.05, 0)) - MAG
		end
		table.insert(out, { Time = t, Frame = {
			Rifle = rifle, Right = right, Left = left,
			Head = lerp(a.Head or CF(), b.Head or CF(), x),
			Bolt = lerp(a.Bolt or zero, b.Bolt or zero, x),
			Magazine = mag,
			Trigger = lerp(a.Trigger or zero, b.Trigger or zero, x),
		} })
	end
	return out
end
M.TRIGGER, M.BOLT_HANDLE, M.BACK, M.MAG = TRIGGER, BOLT_HANDLE, BACK, MAG

-- Idle and Aim: same rifle and left hand as before, only the right arm moves so the hand is on the trigger
local models = game.ServerStorage.Models.Animations
local clips = {}
local function regrip(name)
	local source = models:FindFirstChild(name .. "_before_grip_fix")
	if not source then
		source = game.ServerStorage.RBX_ANIMSAVES.Rig_StarterRifle[name]:Clone()
		source.Name = name .. "_before_grip_fix"
		source.Parent = models
	end
	local list = M.read(source)
	for _, item in list do
		local f = item.Frame
		f.Right = M.rightArm(f.Right * V(0, 0.5, 0), f.Rifle * TRIGGER)
	end
	clips[name] = { list, true }
	return list[1].Frame
end
local idle, aim = regrip("Idle"), regrip("Aim")
local function shoulders(f) return f.Right * V(0, 0.5, 0), f.Left * V(0, 0.5, 0) end
local iR, iL = shoulders(idle)
local aR, aL = shoulders(aim)
local idleLH, aimLH = idle.Rifle:PointToObjectSpace(idle.Left * V(0, -1, 0)), aim.Rifle:PointToObjectSpace(aim.Left * V(0, -1, 0))

-- Ready: rifle up, looking over the scope
do
	local base = CF(0.42, 0.42, -1.15) * CFrame.Angles(rad(1), rad(3), 0)
	local keys = {}
	for i = 0, 4 do
		local w = math.sin(i / 4 * math.pi * 2)
		table.insert(keys, { Time = i * 0.9, Rifle = base * CF(0, 0.02 * w, 0) * CFrame.Angles(rad(0.6) * w, 0, 0), SR = aR + V(0, -0.1, 0.1), SL = aL + V(0, -0.1, 0), LH = aimLH })
	end
	clips.Ready = { M.bake(keys, 0.1, 3.6), true }
	M.ready = keys[1]
end
-- Shoot: recoil, then the right hand works the bolt
do
	local r = aim.Rifle
	local function k(t, back, up, extra)
		local key = { Time = t, Rifle = r * CF(0, 0, back) * CF(0, 0, 0.9) * CFrame.Angles(rad(up), 0, 0) * CF(0, 0, -0.9), SR = aR + V(0, 0, back * 0.8), SL = aL + V(0, 0, back * 0.8), LH = aimLH }
		for n, v in extra or {} do key[n] = v end
		return key
	end
	local pull = V(0, 0, 0.16)
	clips.Shoot = { M.bake({
		k(0, 0, 0), k(0.05, 0.28, 5, { Linear = true, Trigger = V(0, 0, 0.03) }), k(0.3, 0, 0),
		k(0.4, 0, 1, { RH = BOLT_HANDLE }), k(0.55, 0.06, 2, { RH = BOLT_HANDLE + pull, Bolt = pull }),
		k(0.65, 0.05, 2, { RH = BOLT_HANDLE + pull, Bolt = pull }), k(0.8, 0, 0, { RH = BOLT_HANDLE }), k(0.95, 0, 0), k(1.1, 0, 0),
	}, 0.05, 1.1), false, { { "Bolt", 0.45 } } }
end
-- Reload
do
	local tilt = CF(0.5, 0.2, -1.1) * CFrame.Angles(rad(14), rad(12), rad(-20))
	local dip = tilt * CFrame.Angles(rad(3), 0, rad(-4))
	local magHand = MAG + V(-0.2, -0.12, 0)
	local pocket = V(-0.9, -1.05, -0.45)
	local sr, sl = aR + V(0, -0.15, 0.2), aL + V(0, -0.1, 0.35)
	local pull = V(0, 0, 0.16)
	local function k(t, rifle, extra)
		local key = { Time = t, Rifle = rifle, SR = sr, SL = sl, LH = idleLH }
		for n, v in extra or {} do key[n] = v end
		return key
	end
	clips.Reload = { M.bake({
		k(0, M.ready.Rifle), k(0.3, tilt), k(0.5, tilt, { LH = magHand }),
		k(0.7, dip, { LH = magHand + V(0, -0.5, 0), Mag = V(0, -0.5, 0) }),
		k(1.0, tilt, { LHTorso = pocket, SL = V(-1.4, 0.45, -0.1), Mag = V(0, -2.2, 0.5) }),
		k(1.15, tilt, { LHTorso = pocket, SL = V(-1.4, 0.45, -0.1), Mag = V(0, -2.2, 0.5) }),
		k(1.45, tilt, { LH = magHand + V(0, -0.5, 0), Mag = V(0, -0.5, 0) }),
		k(1.6, dip, { LH = magHand }), k(1.75, tilt, { LH = idleLH }),
		k(1.85, tilt, { RH = BOLT_HANDLE }), k(2.0, dip, { RH = BOLT_HANDLE + pull, Bolt = pull }),
		k(2.15, tilt, { RH = BOLT_HANDLE }), k(2.4, M.ready.Rifle),
	}, 0.05, 2.4), false, { { "MagOut", 0.55 }, { "MagIn", 1.55 }, { "Bolt", 1.85 } } }
end
-- Equip and Unequip: the hand reaches behind, the rifle swings round the right side
do
	local side = CF(1.5, -0.35, -0.35) * CFrame.Angles(rad(48), rad(-8), 0)
	local rest = V(1.5, -1.0, 0)
	local lrest = V(-1.5, -1.0, 0)
	local R0, L0 = V(1.5, 0.5, 0), V(-1.5, 0.5, 0)
	local reach = V(0.55, -0.55, 0.95)
	local equip = {
		{ Time = 0, Rifle = BACK, RHTorso = rest, LHTorso = lrest, SR = R0, SL = L0 },
		{ Time = 0.2, Rifle = BACK, RHTorso = reach, LHTorso = lrest, SR = V(1.4, 0.45, 0.2), SL = L0 },
		{ Time = 0.25, Rifle = BACK, RHTorso = reach, LHTorso = lrest, SR = V(1.4, 0.45, 0.2), SL = L0 },
		{ Time = 0.42, Rifle = side, LHTorso = V(-1.1, -0.6, -1), SR = R0, SL = V(-1.3, 0.4, -0.3) },
		{ Time = 0.6, Rifle = idle.Rifle, LH = idleLH, SR = iR, SL = iL, Head = idle.Head },
	}
	clips.Equip = { M.bake(equip, 0.025, 0.6), false, { { "Grab", 0.225 } } }
	local unequip = {}
	for i = #equip, 1, -1 do
		local key = table.clone(equip[i])
		key.Time = (0.6 - key.Time) / 0.6 * 0.5
		table.insert(unequip, key)
	end
	clips.Unequip = { M.bake(unequip, 0.025, 0.5), false, { { "Holster", 0.3 } } }
end

local results = {}
for name, clip in clips do
	local seq = M.write(name, clip[1], clip[2], clip[3])
	for _, place in { { game.ServerStorage.RBX_ANIMSAVES.Rig_StarterRifle, name }, { game.ReplicatedStorage.Guns.Animations, name }, { models, "Rig_StarterRifle__" .. name } } do
		local old = place[1]:FindFirstChild(place[2])
		if old then old:Destroy() end
		local copy = seq:Clone()
		copy.Name = place[2]
		copy.Parent = place[1]
	end
	table.insert(results, name .. " " .. #clip[1])
end

-- Still previews: statues of the rig in a row (delete Workspace.PosePreview after looking)
if workspace:FindFirstChild("PosePreview") then workspace.PosePreview:Destroy() end
local holder = Instance.new("Folder")
holder.Name = "PosePreview"
holder.Parent = workspace
local function statue(frame, at)
	local copy = rig:Clone()
	local gun = copy.StarterRifle
	local offsets = {}
	for _, p in gun:GetDescendants() do
		if p:IsA("BasePart") then offsets[p] = gun.RifleRoot.CFrame:ToObjectSpace(p.CFrame) end
	end
	local old = copy.Torso.CFrame
	for _, d in copy:GetDescendants() do
		if d:IsA("BasePart") then d.Anchored = true end
	end
	local others = {}
	for _, p in copy:GetDescendants() do
		if p:IsA("BasePart") and not offsets[p] then others[p] = old:ToObjectSpace(p.CFrame) end
	end
	local headOld = others[copy.Head]
	for _, d in copy:GetDescendants() do
		if d:IsA("JointInstance") or d:IsA("WeldConstraint") or d:IsA("LuaSourceContainer") then d:Destroy() end
	end
	for p, o in others do p.CFrame = at * o end
	copy["Right Arm"].CFrame = at * frame.Right
	copy["Left Arm"].CFrame = at * frame.Left
	for p, o in offsets do
		local shift = if p.Name == "Bolt" then frame.Bolt elseif p.Name == "Magazine" then frame.Magazine else nil
		p.CFrame = at * frame.Rifle * CF(shift or Vector3.zero) * o
	end
	copy.Parent = holder
end
_G.PoseStatue = statue
local base = CF(0, 53, -60)
for i, s in _G.PoseShots or { { "Idle", 0 }, { "Ready", 0 }, { "Aim", 0 }, { "Shoot", 0.05 }, { "Shoot", 0.55 }, { "Reload", 0.7 }, { "Reload", 1.1 }, { "Equip", 0.225 }, { "Equip", 0.425 } } do
	for _, item in clips[s[1]][1] do
		if math.abs(item.Time - s[2]) < 0.02 then statue(item.Frame, base * CF((i - 5) * 6, 0, 0)) break end
	end
end
return table.concat(results, ", ")
