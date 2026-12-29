--!strict
-- Every number of the third person camera. Change values here, then press Play.
return {
	-- Where the camera sits when it is locked (right, up), in studs from the head
	Shoulder = Vector3.new(2.4, 0.9, 0),
	AimShoulder = Vector3.new(2.7, 1, 0),

	FieldOfView = 70, -- each gun has its own field of view for aiming (GunConfig)
	MinLockedZoom = 10,
	MaxLockedZoom = 18, -- how far the mouse wheel can zoom out while the camera is locked

	-- Glide times in seconds: about how long each change takes. Smaller is snappier
	ShoulderTime = 0.3, -- free camera to locked camera and back
	AimTime = 0.22, -- in and out of aim
	TurnTime = 0.12, -- the character turning to face the camera when the rifle comes up

	RecoilTime = 0.05, -- the kick up
	RecoilReturn = 0.7, -- this much of the kick comes back down by itself
	RecoilReturnTime = 0.35,

	WallGap = 0.6, -- the shoulder camera keeps this far from walls
}
