--!strict
-- Builds the stage when the server starts, then lets players in.
-- Every server gets a new random forest. To see the deep woods in Studio, click
-- ServerScriptService > Map and set Stage to 4 or more (1-3 = edge forest).
-- To test on the flat baseplate instead, tick UseBaseplate on the same Map folder.
-- That tick only works in Studio: the real game always gets the forest.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local MapGenerator = require(script.Parent.MapGenerator)

Players.CharacterAutoLoads = false

local function letPlayersIn(spawnCFrame: CFrame)
	local spawnPoint = Workspace:FindFirstChildOfClass("SpawnLocation")
	if spawnPoint then
		spawnPoint:PivotTo(spawnCFrame * CFrame.new(0, spawnPoint.Size.Y / 2, 0))
	end
	Workspace:SetAttribute("MapReady", true)
	Players.CharacterAutoLoads = true
	for _, player in Players:GetPlayers() do
		if not player.Character then
			task.spawn(player.LoadCharacterAsync, player)
		end
	end
end

local settingsFolder = script.Parent
local testArea = Workspace:FindFirstChild("TestArea")

if testArea and RunService:IsStudio() and settingsFolder:GetAttribute("UseBaseplate") then
	print("[Map] Test baseplate. Untick UseBaseplate on ServerScriptService > Map to play in the forest.")
	letPlayersIn(CFrame.Angles(0, math.pi, 0)) -- facing the models
	return
end
if testArea then
	testArea:Destroy()
end

local stage = settingsFolder:GetAttribute("Stage") or 1
-- Random for every run. It is kept on Workspace so the same forest can be rebuilt on the way home.
local runSeed = Random.new():NextInteger(1, 2000000000)
Workspace:SetAttribute("RunSeed", runSeed)

local started = os.clock()
local map = MapGenerator.Generate(runSeed, stage)
print(("[Map] stage %d, %s, seed %d: %d trees, %d deer spots, %.1f s"):format(stage, map.Forest, runSeed, map.TreeCount, #map.DeerSpots, os.clock() - started))

letPlayersIn(map.CampCFrame)
