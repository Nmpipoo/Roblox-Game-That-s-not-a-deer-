# That's Not a Deer: where the project is now

For any AI agent or person joining the project. Updated 29 December 2026.

Read this first, then `GAME_DESIGN.md` (what the game is) and `plan.md` (details of what is built).
If files disagree, this file is the newest.

## The game in 5 lines

- Roblox co-op hunting horror for 1 to 6 players. Goal: a small game that earns Robux. Team: 3 people.
- Players hunt deer for antlers in a random forest. Some deer are AI skinwalkers in disguise.
- The party votes at camp: go deeper for more reward and risk, or turn back.
- Get home: keep 100%. Everyone dies: keep 30%. Each death costs every player 10%.
- By day skinwalkers attack only when provoked. At night they hunt.

## Two places

| Place | placeId | What it is | State |
| --- | --- | --- | --- |
| That's not a deer | 117004091674798 | Lobby: shops, classes, cart, create party | Models mostly there, no game code from this folder yet |
| Gameplay | 99153630584244 | The hunt | Random forest, gun, camera and movement work. Deer are next |

The two places are worked on at the same time. Lobby work stays in the lobby place, hunt work stays in Gameplay.

## This folder is not the whole game

There is no Rojo sync. The real game is in the two Studio places. This folder has concept art, Blender models, copies of the Gameplay scripts, and the plans. After changing a script in Studio, copy it here too. Lobby scripts and maps are not in this folder.

## Lobby: what is there

Up on the sketch (`concept-art/lobby-map/lobby_layout_sketch.png`) is +Z, right is -X. Land top is at Y 1, the lake at Y -8.5.

- `Workspace.LobbyMap`: land, rocky slope, lake, far mountains, rocks, collision boxes and an invisible wall. If the land changes shape, change `Collision` too.
- Gun shop, gear shop, paths (`LobbyPaths`), birch trees (`LobbyTrees`), forest behind the party area (`ForestEdge`).
- `LobbyMap.PartyArea`: gate, map shelter and 6 coloured rally lamps. Each lamp has a square in `PartySquares` where players will walk in to make a party. Every square has a touch part `Zone`, a `Sign` with the text "0/6", and the attributes `Slot` and `MaxPlayers`. **No code yet.**
- Light: warm and bright, like 8 in the morning. No fog, so the mountains show.
- A cart station (choose and upgrade the cart) is planned. Concept art and drafts: `concept-art/cart/`, `blender/cart/`.
- New props should match the two shops: plaster material with painted dark reddish wood, slate stone, forest green planks, teal roof, birch trim, iron lanterns with orange light.
- `Workspace.Baseplate` at Y -150 and `ModelShowroom` only show models. Remove them before release.

Still needed in the lobby: create party code, teleport to Gameplay, shops, class pick, cart station, saving.

## Gameplay: what works

| System | Where in Studio | Files here |
| --- | --- | --- |
| Random forest (2 types: edge, deep woods) | `ServerScriptService.Map` | `roblox/gameplay/*.luau` |
| Rifle: 7 animations, ammo, reload, damage | `ReplicatedStorage.Guns`, `ServerScriptService.Guns`, `StarterPlayerScripts.GunClient` | `roblox/gameplay/guns/` |
| Third person camera (like RDR2 or GTA) | `ReplicatedStorage.Camera` | `roblox/gameplay/camera/` |
| Walk, run, standing, head follows the camera | `ReplicatedStorage.Movement`, `ServerScriptService.Movement` | `roblox/gameplay/movement/` |

Controls: 1 takes the rifle, left click shoots, right click aims, R reloads, hold Shift to run, left Ctrl locks the camera.

The leg movement of the walk and run is being changed right now, so those files will change soon.

For testing there is a flat baseplate with all models. Tick `UseBaseplate` on `ServerScriptService.Map` for it, untick it for the forest.

**Next:** deer, then antlers, camp and cart. After that: day and night, skinwalker, death and respawn. Then voting, travel, ending and payout.

Not tested yet: two or more real players, controller, phone.

## Rules for code

- Characters are **R6**. Animations and code depend on it.
- The server decides ammo, fire rate, range and damage. Do the same for money, antlers and party size: never trust the player's screen.
- Things that can be shot are a Model with the tag `Shootable` and a number attribute `Health`. Use `Hurt` and `Died` in `ServerScriptService.Guns.Damage`.
- Numbers go in config modules (`GunConfig`, `CameraConfig`, `WalkConfig`, `ForestConfig`), not inside the code.
- Walking must never shake or move the camera.
- `MakeMoves.luau` and `MakeAnimations.luau` replace animations when run, including hand edits. Do not run them by accident.

## Rules for guns on Roblox

- The rifle is a made-up design. Do not make it look like a real gun or use real names.
- Upload only the 3D model. Never upload pictures of guns (decals, icons, thumbnails) to Roblox.
- Do not sell a gun as an avatar item.

## Not decided yet

- Which deer: blocky, mid or low-poly. All three are in the Gameplay place.
- Skinwalker with hooves (`blender/skinwalker_final/`, in the game now) or with claws (`blender/skinwalker/`, v2).
- Prices, reward numbers and everything marked *(draft)* in `GAME_DESIGN.md`.
- How the money is shared between the players.
