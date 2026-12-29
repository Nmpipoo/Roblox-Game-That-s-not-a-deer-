--!strict
-- Every number of every gun. Change values here, then press Play.
export type Gun = {
	Name: string,
	BodyDamage: number,
	HeadDamage: number,
	MagazineSize: number,
	ReserveAmmo: number, -- -1 means endless
	FireDelay: number,
	ReloadTime: number,
	Range: number,
	HipSpread: number,
	AimSpread: number,
	AimFieldOfView: number,
	AimZoom: number,
	RecoilDegrees: number,
	DrawTime: number,
	AimTime: number,
	ReadyTime: number,
	RelaxTime: number,
	EquipTime: number,
	UnequipTime: number,
}

local GunConfig = {}

GunConfig.StarterRifle = {
	Name = "Starter Rifle",
	-- A normal deer has 100 health: 1 shot to the head or 2 to the body
	BodyDamage = 50,
	HeadDamage = 100,

	MagazineSize = 5,
	ReserveAmmo = -1, -- endless until we decide how players get ammo
	FireDelay = 1.1, -- seconds between shots (time to work the bolt)
	ReloadTime = 2.4,
	Range = 700,

	HipSpread = 2.2, -- degrees
	AimSpread = 0.1,

	AimFieldOfView = 40,
	AimZoom = 6.5,
	RecoilDegrees = 2.2,

	-- How the rifle moves between its animations, in seconds
	DrawTime = 0.1, -- Idle to Ready. A click in Idle shoots right after this
	AimTime = 0.18, -- to and from Aim
	ReadyTime = 2.5, -- how long it stays in Ready when nothing happens
	RelaxTime = 0.4, -- Ready back to Idle
	EquipTime = 0.6,
	UnequipTime = 0.5,
} :: Gun

-- Where the rifle sits in the right hand and on the back
GunConfig.HandJoint = CFrame.new(-0.18, -0.884, -0.3) * CFrame.Angles(math.rad(-45), 0, 0)
GunConfig.BackJoint = CFrame.Angles(0, 0, math.rad(28))
	* CFrame.fromMatrix(Vector3.new(0, -0.35, 0.62), Vector3.zAxis, -Vector3.xAxis, -Vector3.yAxis)

-- Our own sounds (made for this game)
GunConfig.Sounds = {
	Shot = "rbxassetid://107065011019695",
	Bolt = "rbxassetid://99513127601954",
	MagOut = "rbxassetid://77900149474569",
	MagIn = "rbxassetid://131819650587494",
	Empty = "rbxassetid://132535477974356",
	Hit = "rbxassetid://71514816320777",
}

GunConfig.ShootableTag = "Shootable"

return GunConfig
