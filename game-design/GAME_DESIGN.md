# That's Not a Deer: game design context

Read this before making concept art, models, UI or code for this game.
This is the overall overview. Each system will be designed in detail later, so treat anything marked *(draft)* as a suggestion, not a final rule.

## The game in short

- **Platform:** Roblox
- **Type:** co-op hunting horror, 1 to 6 players
- **Idea:** players hunt deer in a dark forest, but some deer are secretly skinwalkers controlled by AI. Shoot the wrong one and it hunts you.
- **Key moment:** a player aims at a deer and has to decide, "Is that really a deer?"
- **Team:** 3 people, so everything must be simple to build

## Core loop

1. **Lobby:** choose a class, gun and gear, then create a party.
2. **Camp:** the party teleports to a camp in a procedurally generated forest.
3. **Hunt:** kill deer, collect their antlers and bring them to the cart at camp. More beautiful antlers are worth more money.
4. **Vote at camp:** go deeper for more reward and more risk, or turn back.
5. **Ending:** get home and keep the money, or everyone dies and keeps only 30%.
6. **Lobby:** buy better classes, guns and gear, then go again.

## Build order

**Current step (29 December 2026):** the lobby and the first playable stage are made at the same time. The lobby place gets its last models and its code. In the Gameplay place the forest, gun, camera and movement work, and deer are next. See `PROJECT_CONTEXT.md` for what exists.

1. **Lobby (now)**
2. **First playable stage (now)**
3. **Full run:** party teleport, voting, more stages, return trip, payout
4. **Release:** saving, shop, gamepasses, polish

Lobby models to make *(draft)*: building or ground with a spawn point, gun shop (outside and inside), a place to pick a class, a place to buy gear, a place to create or join a party, a cart station to choose and upgrade the cart, props and lights.

## Main rules

- Travel takes in-game time: leave at 7:00, arrive at the next stage at 9:00.
- Players cannot vote to travel in the middle of the night.
- Going home takes the same time per stage. From stage 10, leaving at 7:00, the party reaches stage 4 at 19:00 and must survive the night there.
- That stage loads as the party left it. Killed deer stay gone, and any skinwalker left alive hunts the party.
- A dead player respawns in the morning. Each death costs every player 10% of the money.

## Antler storage

A party cannot collect endless antlers. The limit is a shared cart.

- **The cart stays at camp.** Players do not push or pull it through the forest. It travels with the party between stages.
- Each player carries about 2 antlers on their back and walks slower with full hands, so they return to camp to unload. *(draft)*
- The party shares one cart with slots, 12 at the start. Plain, Branched and Silver take 1 slot, Crystal 2, Ancient 3. *(draft)*
- When the cart is full, players throw out a cheap antler to fit a better one. *(draft)*
- Skinwalkers can knock antlers off the cart, so the party has to guard it. *(draft)*
- Upgrades, bought with in-game money: hand cart (12 slots), wagon (18), trailer pulled by an ATV (26). *(draft)*
- **Players choose and upgrade their cart at a cart station in the lobby.**
- Sell cart skins for Robux, not extra slots, so it does not feel pay to win. *(draft)*

## Mood

- **Day:** calm and quiet, but slightly wrong. Players should feel watched.
- **Night:** dark and tense. Skinwalkers drop the disguise and hunt.
- **Deeper stages:** the forest gets darker, thicker and stranger. *(draft)*
- Fear comes from doubt, sound and shapes in the dark, not from blood or gore.

## Art direction

**The art style is not chosen yet.** We are comparing these four with concept art. Do not assume one unless the prompt names it.

1. **Low-poly:** flat colours, visible facets, no textures
2. **Smooth cartoon:** rounded shapes, soft shading, clean colours
3. **Hand-painted:** painted wood grain and edge highlights, storybook feel
4. **Retro horror:** PS1-era look, low-resolution pixel textures, muted colours

These rules apply to every style:

- Strong, simple silhouettes that read at a distance and in low light
- Large clean shapes with no tiny parts, so models are easy to build and run well on phones
- Stylized, never realistic
- Original designs only: no real brands, and nothing copied from other games

Colour ideas *(draft)*: dark blue-green forest, cold moonlight, and warm amber for safe things such as the campfire and lanterns.

## Things to design

### Deer
- Natural, calm and believable. Every deer has slightly different antlers.
- Antler types *(draft)*, from common to rare: Plain, Branched, Silver, Crystal, Ancient. Rarer means bigger, more beautiful and more glowing.

### Skinwalker
- **Disguised:** looks like a normal deer with something wrong. Clues are very obvious in early stages and subtle in deep ones.
- **Example clues** *(draft)*: neck bent the wrong way, standing on hind legs, limping walk, staring at players.
- **Revealed:** still clearly deer-like, but too tall, too thin and moving wrongly. Scary without gore. *(draft)*
- By day it attacks only when provoked. At night it hunts.

### Rifle
- A made-up hunting rifle, **not based on any real gun, brand or model**.
- Believable hunting rifle proportions, slightly simplified and exaggerated. Not toy-like, and not realistic.
- Each part is a clearly separate shape, because the gun system will move or swap it later:
  - **Grip:** where the hand holds it, part of the wooden stock
  - **Magazine:** removable box under the body. Guns loaded straight into the chamber have none.
  - **Scope:** optional, sits on top and can be removed
  - **Barrel:** long, with a clear muzzle end for the flash effect
  - **Bolt:** the part that moves back and forth when firing. On pistols this is the slide.
- Warm worn wood, dark blue-grey metal and faded red cloth around the grip. *(draft)*
- Small antler charm and a small glowing amber lantern. *(draft)*

### Camp
- Campfire, tents and a place to vote. It should feel like the only warm spot in the forest.

### Antler cart
- A wooden two-wheeled hand cart that stands parked at camp. The antlers in it must be easy to see and count from a distance.
- Each antler has its own notch on the side rails, so a full cart looks full.
- Separate parts: bed, side rails, two wheels, pull handle, support leg, lantern.
- The wagon and trailer upgrades use the same wood, metal and lantern, so they look like one family. *(draft)*

### Forest
- Biome: a cold northern forest in late autumn. Two forest types: the edge (birch and oak, warm and open) and the deep woods (dense pines, dark). No dead woods.
- The lobby uses birch trees to feel warm and safe.
- Built from reusable pieces (trees, rocks, bushes, logs) because it is procedurally generated.
- The generator gives each tree a different size and rotation, so every piece must look right from all sides and stand on its own.
- 5 tree types with 5 shapes each (25 trees), so exploring stays interesting. All made: tall pine, crooked pine, oak, birch, and a bare antler-shaped tree (`blender/trees/`).

## Always avoid

- Realistic or real-world firearms, gun logos, and cutaway or technical gun drawings
- Blood, gore, or graphic animal death
- Text, logos or watermarks inside concept art
- Characters or designs copied from other games, films or shows

## Rules for concept art images

- One subject per image, centred, on a plain light grey background, unless a scene is requested.
- When comparing styles, keep the design, angle and framing identical and change only the style.
- Use clear file names, such as `rifle_1_lowpoly.png`.
