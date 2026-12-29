--!strict
-- Crosshair, hit marker, ammo and the phone buttons
local WARM = Color3.fromRGB(244, 236, 220)
local ORANGE = Color3.fromRGB(226, 140, 52)
local DARK = Color3.fromRGB(35, 29, 26)

local GunHud = {}
GunHud.__index = GunHud

local function make(class: string, properties: { [string]: any }): any
	local instance = Instance.new(class) :: any
	for key, value in properties do
		if key ~= "Parent" then
			instance[key] = value
		end
	end
	instance.Parent = properties.Parent
	return instance
end

local function touchButton(parent: Instance, name: string, text: string, x: number, y: number, size: number): TextButton
	local button = make("TextButton", {
		Name = name,
		Text = text,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(1, x, 1, y),
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = DARK,
		BackgroundTransparency = 0.35,
		TextColor3 = WARM,
		Font = Enum.Font.GothamBold,
		TextSize = 14,
		AutoButtonColor = true,
		Parent = parent,
	})
	make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = button })
	make("UIStroke", { Color = WARM, Transparency = 0.5, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Parent = button })
	return button
end

function GunHud.New(playerGui: Instance)
	local self = setmetatable({}, GunHud) :: any
	local gui = make("ScreenGui", { Name = "GunHud", ResetOnSpawn = false, IgnoreGuiInset = true, Parent = playerGui })
	self.Gui = gui

	local cross = make("Frame", { Name = "Crosshair", BackgroundTransparency = 1, Position = UDim2.fromScale(0.5, 0.5), Parent = gui })
	self.Cross = cross
	self.Lines = {}
	for i, direction in { Vector2.new(0, -1), Vector2.new(0, 1), Vector2.new(-1, 0), Vector2.new(1, 0) } do
		local line = make("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Size = if direction.X == 0 then UDim2.fromOffset(2, 9) else UDim2.fromOffset(9, 2),
			BackgroundColor3 = WARM,
			BorderSizePixel = 0,
			Parent = cross,
		})
		local stroke = make("UIStroke", { Color = DARK, Transparency = 0.4, Thickness = 1, Parent = line })
		self.Lines[i] = { Line = line, Stroke = stroke, Direction = direction }
	end
	local dot = make("Frame", { AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(4, 4), BackgroundColor3 = ORANGE, BorderSizePixel = 0, Parent = cross })
	make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = dot })
	self.Dot = dot

	self.Marker = {}
	for i, angle in { 45, 135, 225, 315 } do
		local radians = math.rad(angle)
		self.Marker[i] = make("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromOffset(math.cos(radians) * 15, math.sin(radians) * 15),
			Size = UDim2.fromOffset(12, 3),
			Rotation = angle,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			Parent = cross,
		})
	end
	self.MarkerTime = 0

	local panel = make("Frame", {
		Name = "Ammo",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -24, 1, -24),
		Size = UDim2.fromOffset(190, 62),
		BackgroundColor3 = DARK,
		BackgroundTransparency = 0.3,
		BorderSizePixel = 0,
		Parent = gui,
	})
	make("UICorner", { CornerRadius = UDim.new(0, 10), Parent = panel })
	self.Panel = panel
	self.AmmoText = make("TextLabel", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(14, 5),
		Size = UDim2.new(1, -28, 0, 30),
		Font = Enum.Font.GothamBold,
		TextSize = 24,
		TextColor3 = WARM,
		TextXAlignment = Enum.TextXAlignment.Right,
		RichText = true,
		Parent = panel,
	})
	self.NameText = make("TextLabel", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(14, 34),
		Size = UDim2.new(1, -28, 0, 20),
		Font = Enum.Font.GothamMedium,
		TextSize = 13,
		TextColor3 = ORANGE,
		TextXAlignment = Enum.TextXAlignment.Right,
		Text = "Starter Rifle",
		Parent = panel,
	})
	self.Help = make("TextLabel", {
		Name = "Help",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -18),
		Size = UDim2.fromOffset(560, 20),
		BackgroundTransparency = 1,
		Font = Enum.Font.GothamMedium,
		TextSize = 14,
		TextColor3 = WARM,
		TextStrokeTransparency = 0.6,
		Text = "",
		Parent = gui,
	})
	self.Touch = make("Frame", { Name = "Touch", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false, Parent = gui })
	self.FireButton = touchButton(self.Touch, "Fire", "FIRE", -70, -210, 84)
	self.AimButton = touchButton(self.Touch, "Aim", "AIM", -160, -170, 64)
	self.ReloadButton = touchButton(self.Touch, "Reload", "RELOAD", -160, -245, 56)
	self.ReloadButton.TextSize = 11
	self.EquipButton = touchButton(self.Touch, "Equip", "RIFLE", -36, -300, 52)
	self.EquipButton.TextSize = 11
	self.RunButton = touchButton(self.Touch, "Run", "RUN", -100, -320, 52)
	self.RunButton.TextSize = 11
	return self
end

function GunHud:BindTouchButtons(context: Instance)
	for action, button in { Fire = self.FireButton, Aim = self.AimButton, Reload = self.ReloadButton, Equip = self.EquipButton, Run = self.RunButton } do
		(context :: any)[action].Touch.UIButton = button
	end
end

function GunHud:SetAmmo(ammo: number, size: number, reserve: number, reloading: boolean)
	local rest = if reserve < 0 then "∞" else tostring(reserve)
	self.AmmoText.Text = ("%d<font size='16' color='#B9AE9C'> / %s</font>"):format(ammo, rest)
	self.AmmoText.TextColor3 = if ammo == 0 then ORANGE else WARM
	self.NameText.Text = if reloading then "Reloading..." elseif ammo == 0 then "Empty" else "Starter Rifle"
end

function GunHud:Hit(isHead: boolean, killed: boolean)
	self.MarkerTime = if killed then 0.45 else 0.25
	for _, line in self.Marker do
		line.BackgroundColor3 = if killed then Color3.fromRGB(235, 80, 60) elseif isHead then ORANGE else Color3.new(1, 1, 1)
	end
end

function GunHud:Update(dt: number, holding: boolean, locked: boolean, aim: number, state: string, input: Enum.PreferredInput)
	self.Cross.Visible = locked or (holding and input == Enum.PreferredInput.Touch)
	self.Panel.Visible = holding
	local touch = input == Enum.PreferredInput.Touch
	self.Touch.Visible = touch
	self.FireButton.Visible = holding
	self.AimButton.Visible = holding
	self.ReloadButton.Visible = holding
	self.Panel.Position = if touch then UDim2.new(1, -24, 0, 70) else UDim2.new(1, -24, 1, -24)
	if touch then
		self.Help.Text = ""
	elseif input == Enum.PreferredInput.Gamepad then
		self.Help.Text = if holding then "RT shoot   LT aim   X reload   Y put away" else "Y take rifle"
	else
		self.Help.Text = if holding then "Left click: shoot   Right click: aim   R: reload   1: put away   Shift: run   Ctrl: lock camera" else "1: take rifle   Shift: run   Ctrl: lock camera"
	end
	-- Lines show when the rifle is up. With the rifle down there is only the dot
	local up = state == "Ready" or state == "Aim"
	self.LineFade = math.clamp((self.LineFade or 0) + (if up then dt / 0.1 else -dt / 0.3), 0, 1)
	local gap = 16 - 9 * aim + 6 * (1 - self.LineFade)
	for _, item in self.Lines do
		item.Line.BackgroundTransparency = 1 - self.LineFade
		item.Stroke.Transparency = 1 - 0.6 * self.LineFade
		item.Line.Position = UDim2.fromOffset(item.Direction.X * gap, item.Direction.Y * gap)
	end
	self.MarkerTime = math.max(0, self.MarkerTime - dt)
	for _, line in self.Marker do
		line.BackgroundTransparency = 1 - math.clamp(self.MarkerTime / 0.15, 0, 1)
	end
end

return GunHud
