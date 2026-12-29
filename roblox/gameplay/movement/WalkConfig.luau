--!strict
-- Every number of the walk and the head. The movement itself is in Movement > Animations. Change values here, then press Play.
return {
	-- Studs a second. The animations Walk (4.6), FastWalk (8) and Run (16) are mixed to fit any speed,
	-- and the feet always match the ground, so these can be changed freely.
	WalkSpeed = 8,
	RunSpeed = 16,
	AimWalkSpeed = 4.6, -- while aiming
	SpeedUp = 24, -- how quickly the speed changes between them, in studs a second every second

	FastestSteps = 2.6, -- never more cycles (two steps) than this in one second
	StartPhase = 0.25, -- where in the animation a walk starts (0 to 1)

	SideStep = 0.8, -- how big the steps are when walking sideways, compared to forward
	LegTurn = 0.45, -- how much the legs turn toward the walking direction (0 to 1)
	BodyTurn = 18, -- degrees the body turns with them when walking sideways
	StartLean = 5, -- extra lean for a moment when starting, stopping or changing direction

	TurnTime = 0.3, -- seconds the legs take to follow a new direction
	BlendTime = 0.2, -- seconds from standing to walking and back
	AlertTime = 0.6, -- seconds from Idle Relax to Idle Alert and back

	-- The head looks where the camera looks, while the rifle is down
	HeadTurn = 45, -- the most it turns left or right, in degrees
	HeadUp = 18, -- the most it looks up
	HeadDown = 14, -- the most it looks down
	HeadPitch = 0.6, -- how much of the camera's up and down it follows
	HeadGiveUp = 120, -- the camera is further around than this: the head looks ahead again
	HeadTime = 0.35, -- seconds the head takes to turn. Bigger is calmer
}
