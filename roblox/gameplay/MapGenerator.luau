--!strict
-- Builds one stage of forest. The same run seed and stage always give the same forest,
-- so the party can come back to it on the way home.
--
--   local map = MapGenerator.Generate(runSeed, stage)
--   map.CampCFrame   where the camp goes
--   map.EntryCFrame  where the trail comes in, map.ExitCFrame where it goes deeper
--   map.DeerSpots    list of CFrames; spot 3 is always the same place for the same seed
--   map.Forest       "Edge" or "DeepWoods"
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Config = require(script.Parent.ForestConfig)

local MapGenerator = {}

local VOXEL = 4
local FLOOR = -64 -- terrain is kept 16+ voxels thick, thin terrain can vanish with streaming
local TOP = 32
local CHUNK = 96
local GRASS_SLOT, TRAIL_SLOT = 40, 41

export type Map = {
	Folder: Folder,
	Forest: string,
	Seed: number,
	Stage: number,
	CampCFrame: CFrame,
	EntryCFrame: CFrame,
	ExitCFrame: CFrame,
	DeerSpots: { CFrame },
	TreeCount: number,
}

local lastPause = os.clock()
local function breathe() -- lets the server do other work between steps
	if os.clock() - lastPause > 0.02 then
		task.wait()
		lastPause = os.clock()
	end
end

local function smooth(a: number, b: number, x: number): number
	local t = math.clamp((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end

function MapGenerator.StageSeed(runSeed: number, stage: number): number
	return (runSeed * 31 + stage * 7919) % 2147483647
end

function MapGenerator.Clear()
	local old = Workspace:FindFirstChild("Map")
	if old then
		old:Destroy()
	end
	Workspace.Terrain:Clear()
end

function MapGenerator.Generate(runSeed: number, stage: number): Map
	local forest = Config.ForStage(stage)
	local seed = MapGenerator.StageSeed(runSeed, stage)
	local rng = Random.new(seed)
	local half = Config.Size / 2
	local full = half + Config.Border
	lastPause = os.clock()

	MapGenerator.Clear()
	local folder = Instance.new("Folder")
	folder.Name = "Map"
	folder:SetAttribute("Stage", stage)
	folder:SetAttribute("RunSeed", runSeed)
	folder:SetAttribute("Forest", forest.Name)
	folder.Parent = Workspace

	-- noise(x, z) gives about -1 to 1; each layer gets its own random place in the noise
	local function layer(scale: number)
		local ox, oz, oy = rng:NextNumber(-4000, 4000), rng:NextNumber(-4000, 4000), rng:NextNumber(-4000, 4000)
		return function(x: number, z: number): number
			return math.clamp(math.noise(x / scale + ox, oy, z / scale + oz) * 1.6, -1, 1)
		end
	end
	local hills, bumps, thickness, trailEdge = layer(150), layer(46), layer(110), layer(14)
	local groves = {}
	local kinds = {}
	for kind in forest.Trees do
		table.insert(kinds, kind)
	end
	table.sort(kinds) -- dictionaries have no fixed order; sorting keeps the seed exact
	for _, kind in kinds do
		groves[kind] = layer(85)
	end

	-- Every map gets its own layout: camp place, trail sides, hill height, meadows, tree spacing
	local campX, campZ = rng:NextNumber(-0.42, 0.42) * half, rng:NextNumber(-0.42, 0.42) * half
	local campPos = Vector3.new(campX, 0, campZ)
	local hillHeight = Config.HillHeight * rng:NextNumber(0.4, 1.2)
	local meadowCount = math.max(1, forest.Meadows + rng:NextInteger(-2, 2))
	local spread = rng:NextNumber(1, 1.25)
	local function campDistance(x: number, z: number): number
		return math.sqrt((x - campX) ^ 2 + (z - campZ) ^ 2)
	end

	-- Trail: comes in from a random side, passes the camp, leaves on another side
	local sides = { Vector3.zAxis, Vector3.xAxis, -Vector3.zAxis, -Vector3.xAxis }
	local inSide = rng:NextInteger(1, 4)
	local outSide = (inSide - 1 + rng:NextInteger(1, 3)) % 4 + 1
	local function edgePoint(side: number): Vector3
		local out = sides[side]
		return out * full + Vector3.new(out.Z, 0, out.X) * rng:NextNumber(-0.6, 0.6) * half
	end
	local function bend(a: Vector3, b: Vector3): Vector3
		local along = b - a
		local across = Vector3.new(-along.Z, 0, along.X).Unit
		local p = a:Lerp(b, rng:NextNumber(0.4, 0.6)) + across * rng:NextNumber(-0.28, 0.28) * along.Magnitude
		return Vector3.new(math.clamp(p.X, -half + 20, half - 20), 0, math.clamp(p.Z, -half + 20, half - 20))
	end
	local entry, exit = edgePoint(inSide), edgePoint(outSide)
	local knots = { entry, bend(entry, campPos), campPos, bend(campPos, exit), exit }
	local trail: { Vector3 } = {}
	for i = 1, #knots - 1 do
		local p0, p1, p2 = knots[math.max(i - 1, 1)], knots[i], knots[i + 1]
		local p3 = knots[math.min(i + 2, #knots)]
		for s = 0, 59 do
			local t = s / 60
			table.insert(trail, 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
		end
	end
	table.insert(trail, exit)

	-- How far each ground square is from the trail (only near it, everything else is "far")
	local REACH = 16
	local near: { [number]: number } = {}
	local function key(cx: number, cz: number): number
		return (cx + 500) * 1000 + cz + 500
	end
	for _, p in trail do
		for cx = math.floor((p.X - REACH) / VOXEL), math.floor((p.X + REACH) / VOXEL) do
			for cz = math.floor((p.Z - REACH) / VOXEL), math.floor((p.Z + REACH) / VOXEL) do
				local dx, dz = (cx + 0.5) * VOXEL - p.X, (cz + 0.5) * VOXEL - p.Z
				local k = key(cx, cz)
				near[k] = math.min(near[k] or REACH, math.sqrt(dx * dx + dz * dz))
			end
		end
	end
	local function trailDistance(x: number, z: number): number
		return near[key(math.floor(x / VOXEL), math.floor(z / VOXEL))] or REACH
	end

	local function height(x: number, z: number): number
		local fromCamp = campDistance(x, z)
		local rough = hills(x, z) * hillHeight + bumps(x, z) * 1.6 * smooth(5, REACH, trailDistance(x, z))
		-- the land rises behind the invisible wall, so players can't see past the edge
		local rim = smooth(half - 6, full - 8, math.max(math.abs(x), math.abs(z))) * 15
		return rough * smooth(Config.CampRadius, Config.CampRadius + 70, fromCamp) + rim
	end

	-- Meadows: open places where deer like to stand
	local meadows: { { Pos: Vector3, Radius: number } } = {}
	for _ = 1, 400 do
		if #meadows >= meadowCount then
			break
		end
		local r = rng:NextNumber(forest.MeadowRadius.Min, forest.MeadowRadius.Max)
		local p = Vector3.new(rng:NextNumber(-1, 1) * (half - r), 0, rng:NextNumber(-1, 1) * (half - r))
		local ok = campDistance(p.X, p.Z) > Config.CampSafeDistance + r
		for _, m in meadows do
			ok = ok and (m.Pos - p).Magnitude > m.Radius + r + 40
		end
		if ok then
			table.insert(meadows, { Pos = p, Radius = r })
		end
	end
	-- 0 = open, 1 = full forest
	local function cover(x: number, z: number): number
		local open = smooth(Config.CampRadius - 4, Config.CampRadius + 14, campDistance(x, z))
		for _, m in meadows do
			local dx, dz = x - m.Pos.X, z - m.Pos.Z
			open = math.min(open, smooth(m.Radius * 0.75, m.Radius * 1.1, math.sqrt(dx * dx + dz * dz)))
		end
		return open
	end

	-- Ground
	local terrain = Workspace.Terrain
	terrain:SetMaterialSlot(GRASS_SLOT, Enum.Material.Grass, "GrassForestFloor", forest.GrassTint)
	terrain:SetMaterialSlot(TRAIL_SLOT, Enum.Material.Ground, "ForestDirt", forest.TrailTint)
	local ny = (TOP - FLOOR) / VOXEL
	local step = 32 * VOXEL
	local edge = math.ceil(full / VOXEL) * VOXEL
	for x0 = -edge, edge - VOXEL, step do
		for z0 = -edge, edge - VOXEL, step do
			local x1, z1 = math.min(x0 + step, edge), math.min(z0 + step, edge)
			local nx, nz = (x1 - x0) / VOXEL, (z1 - z0) / VOXEL
			local slots, solid = table.create(nx), table.create(nx)
			for ix = 1, nx do
				slots[ix], solid[ix] = table.create(ny), table.create(ny)
				for iy = 1, ny do
					slots[ix][iy], solid[ix][iy] = table.create(nz, GRASS_SLOT), table.create(nz, 0)
				end
				for iz = 1, nz do
					local x, z = x0 + (ix - 0.5) * VOXEL, z0 + (iz - 0.5) * VOXEL
					local h = height(x, z)
					local wobble = trailEdge(x, z)
					local isTrail = trailDistance(x, z) < Config.TrailWidth / 2 + wobble
						or campDistance(x, z) < 15 + wobble * 3
					for iy = 1, ny do
						local fill = math.clamp((h - (FLOOR + (iy - 1) * VOXEL)) / VOXEL, 0, 1)
						solid[ix][iy][iz] = fill
						if isTrail then
							slots[ix][iy][iz] = TRAIL_SLOT
						end
						if fill == 0 then
							slots[ix][iy][iz] = 0
						end
					end
				end
				breathe()
			end
			terrain:WriteVoxelChannels(Region3.new(Vector3.new(x0, FLOOR, z0), Vector3.new(x1, TOP, z1)), VOXEL, {
				SolidMaterialIndex = slots,
				SolidOccupancy = solid,
			})
			breathe()
		end
	end

	local ray = RaycastParams.new()
	ray.FilterType = Enum.RaycastFilterType.Include
	ray.FilterDescendantsInstances = { terrain }
	local function ground(x: number, z: number): Vector3
		local hit = Workspace:Raycast(Vector3.new(x, TOP + 20, z), Vector3.new(0, -140, 0), ray)
		local expected = height(x, z) + 2 -- terrain rounds up by about half a voxel
		-- fresh terrain can give a stale hit now and then; the formula keeps every rebuild the same
		if hit and math.abs(hit.Position.Y - expected) < 1.5 then
			return hit.Position
		end
		return Vector3.new(x, expected - 0.5, z)
	end

	-- Trees and rocks are grouped in square chunks
	local scenery = Instance.new("Folder")
	scenery.Name = "Forest"
	local chunks: { [string]: Model } = {}
	local function put(thing: PVInstance, p: Vector3)
		local name = ("Chunk_%d_%d"):format(math.floor(p.X / CHUNK), math.floor(p.Z / CHUNK))
		local chunk = chunks[name]
		if not chunk then
			chunk = Instance.new("Model")
			chunk.Name = name
			chunks[name] = chunk
		end
		thing.Parent = chunk
	end

	-- Trees: try random places and keep the ones that aren't too close to another tree
	local CELL = 16
	local grid: { [number]: { { X: number, Z: number, Gap: number } } } = {}
	local trees = ServerStorage.ForestTrees
	local treeCount = 0
	local tries = math.floor((2 * full) ^ 2 / 30)
	for _ = 1, tries do
		local x, z = rng:NextNumber(-full, full), rng:NextNumber(-full, full)
		local inBorder = math.max(math.abs(x), math.abs(z)) > half
		local density = if inBorder then 1 else cover(x, z)
		local gap = forest.Gap.Min + (forest.Gap.Max - forest.Gap.Min) * (0.5 - 0.5 * thickness(x, z))
		gap *= spread
		if inBorder then
			gap = Config.BorderGap -- the belt stays thick on every map
		end
		-- always draw the same amount of random numbers per try, so nothing shifts
		local keep, pickRoll, shapeRoll = rng:NextNumber(), rng:NextNumber(), rng:NextInteger(1, 5)
		local scale = rng:NextNumber(Config.TreeScale.Min, Config.TreeScale.Max)
		local turn = rng:NextNumber(0, 2 * math.pi)
		local tiltX, tiltZ = rng:NextNumber(-1, 1), rng:NextNumber(-1, 1)
		-- trees close the trail off at the very edge, so nobody sees where the land ends
		local onTrail = trailDistance(x, z) < Config.TrailWidth / 2 + 5 and math.max(math.abs(x), math.abs(z)) < half + 16
		if keep > density or onTrail then
			continue
		end
		local total, weights = 0, {}
		for _, kind in kinds do
			-- kinds bunch up into groves instead of being mixed evenly
			local w = forest.Trees[kind] * (0.25 + smooth(-0.5, 0.7, groves[kind](x, z)) * 1.6)
			weights[kind] = w
			total += w
		end
		local kind, left = kinds[#kinds], pickRoll * total
		for _, k in kinds do
			left -= weights[k]
			if left <= 0 then
				kind = k
				break
			end
		end
		if kind == "Oak" then
			gap *= 1.3 -- wide crowns need more room
		end
		local gx, gz = math.floor(x / CELL), math.floor(z / CELL)
		local free = true
		for ix = gx - 4, gx + 4 do
			for iz = gz - 4, gz + 4 do
				for _, t in grid[key(ix, iz)] or {} do
					local need = (gap + t.Gap) / 2
					if (t.X - x) ^ 2 + (t.Z - z) ^ 2 < need * need then
						free = false
					end
				end
			end
		end
		if not free then
			continue
		end
		local cell = grid[key(gx, gz)]
		if not cell then
			cell = {}
			grid[key(gx, gz)] = cell
		end
		table.insert(cell, { X = x, Z = z, Gap = gap })

		local tree = trees[kind][kind .. shapeRoll]:Clone()
		tree:ScaleTo(scale)
		local tilt = math.rad(Config.TreeTilt)
		local p = ground(x, z)
		tree:PivotTo(CFrame.new(p) * CFrame.Angles(tiltX * tilt, 0, tiltZ * tilt) * CFrame.Angles(0, turn, 0))
		put(tree, p)
		treeCount += 1
		breathe()
	end

	-- Rocks, in small groups: one big, then smaller ones beside it
	local rocks = ServerStorage.ForestRocks
	local big = { "RockBoulder", "RockBlock", "RockCluster", "RockSlabs", "RockSpire", "RockLow" }
	local small = { "RockSmall", "RockPebbles", "RockLow" }
	local rockPlaces: { Vector3 } = {}
	for _ = 1, forest.RockGroups do
		local cx, cz = rng:NextNumber(-half, half), rng:NextNumber(-half, half)
		for i = 1, rng:NextInteger(1, 4) do
			local away = if i == 1 then 0 else rng:NextNumber(4, 8)
			local a = rng:NextNumber(0, 2 * math.pi)
			local x, z = cx + math.cos(a) * away, cz + math.sin(a) * away
			local list = if i == 1 then big else small
			local rock = rocks[list[rng:NextInteger(1, #list)]]:Clone()
			local s = if i == 1 then rng:NextNumber(0.8, 1.7) else rng:NextNumber(0.6, 1.1)
			local turn = rng:NextNumber(0, 2 * math.pi)
			if trailDistance(x, z) > Config.TrailWidth / 2 + 5 and campDistance(x, z) > Config.CampRadius + 4 then
				rock.Size *= s
				local p = ground(x, z)
				rock.CFrame = CFrame.new(p + Vector3.new(0, rock.Size.Y * 0.5 - rock.Size.Y * 0.18, 0)) * CFrame.Angles(0, turn, 0)
				put(rock, p)
				table.insert(rockPlaces, p)
			end
		end
		breathe()
	end

	scenery.Parent = folder
	local names = {}
	for name in chunks do
		table.insert(names, name)
	end
	table.sort(names)
	for _, name in names do
		chunks[name].Parent = scenery
		breathe()
	end

	-- Deer spots: mostly in meadows, some between the trees, spread out and away from camp
	local spots: { CFrame } = {}
	for try = 1, 2000 do
		if #spots >= forest.DeerSpots then
			break
		end
		local x, z
		if #meadows > 0 and #spots < forest.DeerSpots * 0.65 then
			local m = meadows[#spots % #meadows + 1]
			local a, r = rng:NextNumber(0, 2 * math.pi), math.sqrt(rng:NextNumber()) * m.Radius * 0.8
			x, z = m.Pos.X + math.cos(a) * r, m.Pos.Z + math.sin(a) * r
		else
			x, z = rng:NextNumber(-half + 15, half - 15), rng:NextNumber(-half + 15, half - 15)
		end
		local turn = rng:NextNumber(0, 2 * math.pi)
		local p = ground(x, z)
		local ok = campDistance(x, z) > Config.CampSafeDistance
		for _, s in spots do
			ok = ok and (s.Position - p).Magnitude > 14
		end
		for ix = math.floor(x / CELL) - 1, math.floor(x / CELL) + 1 do
			for iz = math.floor(z / CELL) - 1, math.floor(z / CELL) + 1 do
				for _, t in grid[key(ix, iz)] or {} do
					ok = ok and (t.X - x) ^ 2 + (t.Z - z) ^ 2 > 36
				end
			end
		end
		for _, r in rockPlaces do
			ok = ok and (r - p).Magnitude > 13
		end
		if ok then
			table.insert(spots, CFrame.new(p) * CFrame.Angles(0, turn, 0))
		end
		if try % 50 == 0 then
			breathe()
		end
	end

	local points = Instance.new("Folder")
	points.Name = "Points"
	local function marker(name: string, cf: CFrame)
		local part = Instance.new("Part")
		part.Name = name
		part.Size = Vector3.one
		part.CFrame = cf
		part.Transparency = 1
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
		part.Parent = points
	end
	local camp = CFrame.new(ground(campX, campZ))
	-- first trail point inside the wall, counted from either end
	local function trailEnd(from: number, to: number, by: number): CFrame
		for i = from, to, by do
			local p = trail[i]
			if math.max(math.abs(p.X), math.abs(p.Z)) <= half - 12 then
				return CFrame.lookAt(ground(p.X, p.Z), ground(p.X, p.Z) + (Vector3.new(campX, 0, campZ) - p).Unit)
			end
		end
		return camp
	end
	local entryPoint, exitPoint = trailEnd(1, #trail, 1), trailEnd(#trail, 1, -1)
	marker("Camp", camp)
	marker("Entry", entryPoint)
	marker("Exit", exitPoint)
	for i, cf in spots do
		marker("Deer" .. i, cf)
	end
	points.Parent = folder

	local walls = Instance.new("Folder")
	walls.Name = "Walls"
	for _, side in { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis } do
		local wall = Instance.new("Part")
		wall.Name = "Wall"
		wall.Size = Vector3.new(Config.Size + 8, 200, 4)
		wall.CFrame = CFrame.lookAt(side * (half + 2) + Vector3.new(0, 60, 0), Vector3.new(0, 60, 0))
		wall.Transparency = 1
		wall.Anchored = true
		wall.CanQuery = false
		wall.CastShadow = false
		wall.Parent = walls
	end
	walls.Parent = folder

	return {
		Folder = folder,
		Forest = forest.Name,
		Seed = seed,
		Stage = stage,
		CampCFrame = camp,
		EntryCFrame = entryPoint,
		ExitCFrame = exitPoint,
		DeerSpots = spots,
		TreeCount = treeCount,
	}
end

return MapGenerator
