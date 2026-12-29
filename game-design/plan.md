# Plan

Updated 29 December 2026.

## Decided by Nmpi

1. **Now: modelling.** Nmpi and their friend model things first.
2. **First goal: finish the lobby.**
3. **Later: coding.**
4. **Forest map: made by a generator.** The map is built randomly from reusable pieces, with trees at different sizes and rotations. 5 tree types with 5 shapes each (25 trees), so exploring doesn't get boring.
5. **Two places in the game.** The lobby is one place ("That's not a deer"). The hunt happens in the other place, "Gameplay".
6. **Biome: a cold northern forest in late autumn.** The lobby is decorated with birch trees to feel warm and safe.
7. **Lobby layout.** Gun shop on one side, gear shop across from it, and the create party / play area at the top. The lobby is high land with a very big lake around three sides (a part with a water texture). A rocky slope goes down to the water, and an invisible wall stops players from falling. The create party side joins a mainland, so it looks like the party walks into the forest. Fog hides the far edge of the map, so players see the whole lobby but nothing beyond it. Birch trees are few and spread out. Sketch: `concept-art/lobby-map/lobby_layout_sketch.png`.

This replaces the order in `documents/Thats-not-a-deer-design.pdf`, which puts the first playable hunt before the lobby.

## Lobby models

Only the gun shop has concept art so far. The other rows are suggestions taken from what the design says players do in the lobby. Change them freely.

| Model | Why the lobby needs it | Status |
| --- | --- | --- |
| Gun shop building | Buy guns and gear | Concept ready: `concept-art/gun_shop/empty_shop_v2/` |
| Gun shop furniture | Checkout, display cases, shelves, lanterns | Same concept and build brief |
| Starter rifle | Shown in the shop | Model made: `blender/rifle/` |
| Gear shop | Across from the gun shop | Plain box in the lobby for size. No concept yet |
| Class area *(suggested)* | Pick a class | No concept yet |
| Create party / play area | Create a party of 1 to 6 and leave for the hunt | Flat platform in the lobby for size. No concept yet |
| Ground, paths, trees, rocks *(suggested)* | Join the areas together | 25 trees made (5 types, 5 shapes each): `blender/trees/`. 3 grass textures made: `blender/ground-textures/` (the lobby uses the forest floor one). Birch trees are planted in the lobby. Land and lake: `blender/lobby-map/`. Paths and rocks: not started |

Deer models are in `blender/deer/` (normal and mid versions). The hunt needs them, the lobby does not.

## Suggested order

- [ ] Agree on the list above and who models what
- [ ] Block out the whole lobby with plain boxes and walk it with a Roblox avatar, to fix sizes before adding detail
- [ ] Model the gun shop building, then its furniture
- [ ] Make concept art for the class and party areas, then model them
- [ ] Add ground, paths, trees and rocks
- [ ] Put everything in the Roblox place and walk through it on a phone and a PC
- [ ] Lobby models finished: start coding

## Forest map generator (version 1 works, 2026-12-29)

It is in the Gameplay place: `ServerScriptService.Map`. Copies of the scripts: `roblox/gameplay/`.

- **Two forests** (Nmpi's choice, no dead woods):
  - Edge: birch and oak, some pines, more open. Stages 1 to 3 *(stage numbers are a guess)*.
  - Deep woods: mostly tall pines, some crooked pines and birch, dense. Stage 4 and up.
- Every tree gets its own size (80% to 130%), turn and small tilt.
- Every map is random (Nmpi, 2026-12-29). The camp is an open flat place in a different spot each time. A trail comes in from a random side and leaves by another. Hills, meadows and tree spacing change too.
- Meadows for deer, rocks, hills, and an invisible wall around it.
- A new random number (the seed) for every run: the same seed and stage always give the same forest, for the return trip.
- To change numbers: `ForestConfig`. To see the deep woods: set the `Stage` attribute on the `Map` folder to 4 or more. The edit view stays empty; the map is built on Play.
- Antler trees are not used now, because they are dead trees.

## Gameplay systems, in build order (Claude's suggestion, 2026-12-29, waiting for Nmpi's OK)

Full page with status and open questions: https://claude.ai/artifact/AvsZJ3Sr3zRxiL9Zio9YjX

1. **Hunt:** gun, deer, antlers, camp and cart.
2. **Fear:** day and night clock, skinwalker, death and respawn.
3. **Full run:** vote, travel between stages, ending and payout.
4. **Lobby link:** party teleport and saving.

**Gun and third person camera, version 2 (2026-12-29).** Script copies: `roblox/gameplay/guns/` and `roblox/gameplay/camera/`.

The gun is built on 7 animations (Nmpi's design): Idle, Ready, Aim, Shoot, Reload, Equip, Unequip.

| From | What the player does | What happens |
| --- | --- | --- |
| Idle | Clicks shoot | Rifle comes up in 0.1 s, shoots, stays in Ready, back to Idle after 2.5 s |
| Idle or Ready | Holds aim | Aim. Letting go: Ready, then Idle |
| Idle | Reloads | Reload, back to Idle |
| Ready | Reloads | Reload, back to Ready, then Idle |
| Aim | Reloads | Reload, back to Aim if aim is still held |
| On the back | Equips, clicks shoot during it | Equip, then the shot comes right after |

- To change an animation: edit it on `Rig_StarterRifle` in the Animation Editor and save it with the same name. The next Play uses it. Codex can do this too.
- The trigger sits in the right hand in every pose. The older Idle and Aim are kept as `Idle_before_grip_fix` and `Aim_before_grip_fix` in `ServerStorage.Models.Animations`.
- Shoot is added on top of Ready or Aim, so it is one animation for both.
- Camera (Nmpi: like Red Dead Redemption 2 or GTA): Left Ctrl locks the mouse and puts the camera over the shoulder. The mouse turns the camera around the character, and the character only turns where it walks. Without Ctrl the mouse is free. Shooting or aiming also locks the camera, and only then the character faces where the camera looks. Walking never moves the camera by itself. The old Left Shift lock is off.
- Rifle look (Nmpi, 2026-12-29): darker, less drawn. Dark walnut with grain, dark grey metal. Files: `blender/rifle/rifle_dark.*`. The old colours are kept as `ServerStorage.Models.StarterRifle_old_colors`.
- Numbers: `ReplicatedStorage.Guns.GunConfig` and `ReplicatedStorage.Camera.CameraConfig`. Keys: `ReplicatedStorage.Inputs.GunContext`.
- Anything can be shot if it is a Model with the tag `Shootable` and a number attribute `Health`. The deer system should listen to `Hurt` and `Died` in `ServerScriptService.Guns.Damage`.
- Needs R6 avatars.

**Walking and running, version 4 (2026-12-29).** `ReplicatedStorage.Movement`, copies in `roblox/gameplay/movement/`.

- Uses the team's own animations: Walk (105128733714169), Idle Relax (73175335820032) with the rifle on the back, Idle Alert (107383860377125) with the rifle in the hands but down. The game plays the copies in `ReplicatedStorage.Movement.Animations`.
- FastWalk (made from the team's Walk) is the default walk. Run is new, in the same style. Both were made by `MakeMoves.luau` and can be edited in `ReplicatedStorage.Movement.Animations`; the game measures the steps again by itself.
- Speeds in studs a second: walk 8, run 16, aiming 4.6. All in `WalkConfig`.
- Run: hold Shift (L3 on a controller, RUN button on a phone). Aiming and shooting win over running. No stamina yet.
- The animations are played forward. For any other direction, code turns the swing of the legs that way while the body faces the camera. When the player suddenly goes the other way, the steps continue from the mirrored moment, so the legs do not jump.
- With the rifle up, the arms cancel the walk's movement, so the barrel stays on target.
- Jumping, falling and climbing are still Roblox's animations.
- The head looks where the camera looks while the rifle is down, at most 45 degrees to a side. If the camera goes to the front of the player, the head looks ahead again. Other players see it too.

Test baseplate: in the Gameplay place, `Workspace.TestArea` has a flat baseplate with all models. Tick `UseBaseplate` on `ServerScriptService.Map` to start there on Play, untick it for the forest. It only works in Studio. Clean model copies: `ServerStorage.Models`.

## Still to decide

- Who models what
- Final deer style: normal, mid or the friend's blocky version
