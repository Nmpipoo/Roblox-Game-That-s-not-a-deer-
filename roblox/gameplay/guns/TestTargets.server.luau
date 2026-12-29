--!strict
-- Only on the test baseplate: deer and a skinwalker to shoot at. They stand up again after 3 seconds.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local TweenService = game:GetService("TweenService")

local GunConfig = require(game:GetService("ReplicatedStorage"):WaitForChild("Guns"):WaitForChild("GunConfig"))
local Damage = require(script.Parent:WaitForChild("Damage"))

while not workspace:GetAttribute("MapReady") do
	task.wait()
end
local testArea = workspace:FindFirstChild("TestArea")
if not testArea then
	return
end

local folder = Instance.new("Folder")
folder.Name = "Targets"
folder.Parent = testArea

type Target = { Model: Model, Root: BasePart, Home: CFrame, Walk: number, Bar: Frame, Label: TextLabel, Name: string }
local targets: { [Model]: Target } = {}

local function addTarget(modelName: string, x: number, distance: number, health: number, walk: number)
	local model = ServerStorage.Models[modelName]:Clone() :: Model
	local pivotHeight = model:GetPivot().Position.Y
	local box, size = model:GetBoundingBox()
	local ground = box.Position.Y - size.Y / 2
	local root = model.PrimaryPart :: BasePart
	root.Anchored = true
	-- side on, so both the head and the body are easy to see
	local home = CFrame.new(x, pivotHeight - ground, -distance) * CFrame.Angles(0, math.rad(90), 0)
	model:PivotTo(home)
	model:SetAttribute("MaxHealth", health)
	model:SetAttribute("Health", health)
	CollectionService:AddTag(model, GunConfig.ShootableTag)

	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(150, 34)
	gui.StudsOffsetWorldSpace = Vector3.new(0, size.Y * 0.8, 0)
	gui.LightInfluence = 0
	gui.Adornee = root
	local label = Instance.new("TextLabel")
	label.Size = UDim2.new(1, 0, 0, 20)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamBold
	label.TextSize = 14
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.5
	label.Parent = gui
	local back = Instance.new("Frame")
	back.Position = UDim2.fromOffset(25, 23)
	back.Size = UDim2.fromOffset(100, 6)
	back.BackgroundColor3 = Color3.fromRGB(35, 30, 28)
	back.BorderSizePixel = 0
	back.Parent = gui
	local bar = Instance.new("Frame")
	bar.Size = UDim2.fromScale(1, 1)
	bar.BackgroundColor3 = Color3.fromRGB(226, 140, 52)
	bar.BorderSizePixel = 0
	bar.Parent = back
	gui.Parent = model

	model.Parent = folder
	local text = ("%s, %d studs"):format(modelName, distance)
	label.Text = text
	targets[model] = { Model = model, Root = root, Home = home, Walk = walk, Bar = bar, Label = label, Name = text }
end

addTarget("DeerMid", -18, 40, 100, 0)
addTarget("DeerMid", 0, 90, 100, 14) -- this one walks left and right
addTarget("DeerMid", 22, 160, 100, 0)
addTarget("Skinwalker", 30, 70, 400, 0)

Damage.Hurt:Connect(function(model)
	local target = targets[model]
	if target then
		target.Bar.Size = UDim2.fromScale(model:GetAttribute("Health") / model:GetAttribute("MaxHealth"), 1)
	end
end)

Damage.Died:Connect(function(model, _, isHead)
	local target = targets[model]
	if not target then
		return
	end
	target.Label.Text = if isHead then "Headshot!" else "Down!"
	local start = target.Root.CFrame
	TweenService:Create(target.Root, TweenInfo.new(0.5, Enum.EasingStyle.Bounce), {
		CFrame = CFrame.new(0, -target.Home.Position.Y + 0.6, 0) * start * CFrame.Angles(0, 0, math.rad(88)),
	}):Play()
	task.wait(3)
	target.Root.CFrame = start
	target.Bar.Size = UDim2.fromScale(1, 1)
	target.Label.Text = target.Name
	model:SetAttribute("Health", model:GetAttribute("MaxHealth"))
end)

local clock = 0
RunService.Heartbeat:Connect(function(dt)
	clock += dt
	for model, target in targets do
		if target.Walk > 0 and model:GetAttribute("Health") > 0 then
			local phase = clock * 0.6
			local facing = if math.cos(phase) >= 0 then -90 else 90
			target.Root.CFrame = CFrame.new(target.Home.Position + Vector3.xAxis * math.sin(phase) * target.Walk)
				* CFrame.Angles(0, math.rad(facing), 0)
		end
	end
end)
