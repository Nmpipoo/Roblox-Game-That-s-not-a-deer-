--!strict
-- All the numbers you may want to change for the forest live here.
local Config = {}

Config.Size = 560          -- playable area, studs on each side
Config.Border = 48         -- extra belt of trees behind the invisible wall, so the edge looks like more forest
Config.BorderGap = 13      -- space between trees in that belt (small = hides the edge better)
Config.CampRadius = 42     -- flat open space in the middle
Config.TrailWidth = 12
Config.HillHeight = 9      -- how high and low the ground goes, in studs
Config.TreeScale = NumberRange.new(0.8, 1.3)
Config.TreeTilt = 4        -- degrees
Config.CampSafeDistance = 90 -- deer never start closer to camp than this

-- MinStage: the forest is used from this stage on (until the next one starts).
-- Trees: chance of each kind (a kind that isn't listed never grows there).
-- Gap: studs between trees, from the thickest parts to the thinnest parts.
Config.Forests = {
	{
		Name = "Edge",
		MinStage = 1,
		Trees = { Birch = 45, Oak = 35, TallPine = 15, CrookedPine = 5 },
		Gap = NumberRange.new(18, 36),
		Meadows = 6,
		MeadowRadius = NumberRange.new(30, 46),
		RockGroups = 34,
		DeerSpots = 16,
		GrassTint = Color3.fromRGB(255, 255, 255),
		TrailTint = Color3.fromRGB(255, 255, 255),
	},
	{
		Name = "DeepWoods",
		MinStage = 4,
		Trees = { TallPine = 72, CrookedPine = 18, Birch = 10 },
		Gap = NumberRange.new(16, 34),
		Meadows = 4,
		MeadowRadius = NumberRange.new(24, 34),
		RockGroups = 46,
		DeerSpots = 16,
		GrassTint = Color3.fromRGB(190, 205, 195),
		TrailTint = Color3.fromRGB(205, 200, 200),
	},
}

function Config.ForStage(stage: number)
	local pick = Config.Forests[1]
	for _, forest in Config.Forests do
		if stage >= forest.MinStage then
			pick = forest
		end
	end
	return pick
end

return Config
