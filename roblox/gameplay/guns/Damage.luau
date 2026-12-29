--!strict
-- Anything players can shoot: a Model with the tag "Shootable" and a number attribute "Health".
-- The deer and skinwalker systems should listen to Damage.Hurt and Damage.Died.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GunConfig = require(ReplicatedStorage:WaitForChild("Guns"):WaitForChild("GunConfig"))

local HEAD_NAMES = { "Head", "Neck", "Antler", "Ear", "Jaw", "EyeGlow" }

local hurt = Instance.new("BindableEvent")
local died = Instance.new("BindableEvent")

local Damage = {
	Hurt = hurt.Event, -- (target: Model, shooter: Player?, amount: number, isHead: boolean)
	Died = died.Event, -- (target: Model, shooter: Player?, isHead: boolean)
}

function Damage.FindTarget(part: Instance?): Model?
	local current = part
	while current and current ~= workspace do
		if current:IsA("Model") and CollectionService:HasTag(current, GunConfig.ShootableTag) then
			return current
		end
		current = current.Parent
	end
	return nil
end

function Damage.IsHead(part: BasePart): boolean
	for _, name in HEAD_NAMES do
		if string.sub(part.Name, 1, #name) == name then
			return true
		end
	end
	return false
end

-- Returns true if this killed the target
function Damage.Deal(target: Model, amount: number, isHead: boolean, shooter: Player?): boolean
	local health = target:GetAttribute("Health")
	if type(health) ~= "number" or health <= 0 then
		return false
	end
	local left = math.max(0, health - amount)
	target:SetAttribute("Health", left)
	hurt:Fire(target, shooter, amount, isHead)
	if left <= 0 then
		died:Fire(target, shooter, isHead)
		return true
	end
	return false
end

return Damage
