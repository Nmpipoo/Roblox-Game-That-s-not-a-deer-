# Gear shop V3 | Roblox Studio build brief

Model the empty gear shop in the existing lobby. Use the V2 design with the two shelves behind checkout. Keep the shop unstocked. This handoff covers the building and fixtures only. Leave class selection, checkout logic, prompts and scripts for later.

## Read the views

Start with **01_layout.png** for placement. The entrance is at the bottom. Left and right always mean as you enter. **02_exterior.png** fixes the facade and roof slope. **03_rear.png** fills in the previously unseen rear. **04_interior.png** and **05_reverse.png** show the walk in and the walk out. **06_checkout.png**, **07_shelving.png**, **08_rails.png** and **09_classes.png** show individual fixtures.

The renders are perspective studies. Use the counts below where framing hides a bay or gives a different impression. Keep glazing on the front only. The sliver of outdoor light in 07 belongs to the storefront. Keep each island parallel to the left wall. Use the lobby's existing environment outside the windows.

## Place the model

Fit the 53 × 53 stud footprint of `Workspace.LobbyMap.Placeholders.GearShop`. Match its orientation with the glass entrance facing the plaza across from the gun shop. Use the finished floor center as the local origin. Positive X points right as you enter, positive Y up, positive Z toward the entrance. Front and rear edges are Z +26.5 and −26.5. Rotate the whole model to match the site.

The fixture measurements below are suggested starting values in studs, estimated from the art. Centers are in plan. Sizes are X × Y × Z. The base of a floor fixture is at Y 0. Leave half a stud around the inside perimeter for the walls.

| Fixture | Center X, Z | Size | Construction |
| --- | --- | --- | --- |
| Left wall shelving | −25, 0 | 2 × 8 × 44 | Five equal bays, four open spaces per bay. Share the charcoal dividers. |
| Island near wall | −17.5, 9 | 5 × 3.5 × 20 | Long double-sided unit. Four birch boards including base and top, one dark spine. |
| Island near aisle | −7.5, 9 | 5 × 3.5 × 20 | Duplicate the first. Keep the five-stud gap clear. |
| Checkout | −12, −16 | 16 × 3.5 × 3.5 | Pale top, vertical slats, recessed charcoal base and orange right end. |
| Rear shelves | −12, −25.25 | 13.5 × 0.25 × 1.5 each | Two boards on two slim vertical rails. Center heights Y 5 and 7. |
| Class booths | 12, −22.5 | 24 × 10 × 7 | Divide into three equal bays under one orange frame. Open toward +Z. |
| Fitting bench | 11, −13.5 | 10 × 1.6 × 2.5 | Pale slab, two dark legs. Keep both ends open. |
| Clothing wall | 24.5, 0 | 3 × 8 × 30 | Two equal bays. Each gets one bare hanging rod, low shoe shelf and birch header. |
| Standalone mirror | 25.6, 18 | 0.8 × 8 × 5 | Face inward toward −X, at the entrance end of the clothing wall. |

## Shell and finishes

- Center the glass double doors on X 0. Allow about 10 studs of clear passage and 8.5 studs of height. Flank them with broad glass panes, birch sills and charcoal framing. Repeat the clipped orange corners inside and outside. The stylized backpack over the door is a fixed facade relief.
- Keep both side walls and the back solid. Use vertical teal panels, dark corner posts and a shallow grey base. The single-plane roof is high on the left from the front and high on the right from the back. A suggested roof height is 16 studs at X −26.5 and 13 at X +26.5. Keep the ceiling level near Y 11 with five slim front-to-back warm strips.
- Use simple flat mountain layers and one orange sun disk above the checkout. Keep the highest peaks visible above the shelves. Each booth gets one cream curtain gathered on the left and a dark mirror with a warm lit perimeter. Include four mirrors total with the one on the clothing wall.
- Inlay a narrow orange floor stripe. Suggested X,Z points go from (0,26) to (0,−3), (6,−9), (19,−9) and (19,−19). Keep it flush and walkable. It passes around the right end of the bench.
- Suggested base colors before lighting are petrol teal `#203D3C`, charcoal `#302E30`, pale birch `#E1B787`, orange `#E96211`, warm stone `#B6A394` and curtain ivory `#EAD9BD`.

## Walkthrough check

From the entrance, confirm both low islands are on the left, the orange booths are visible on the right and the route to them is unobstructed. Walk behind the desk, between the islands, past both ends of the bench and into each booth. Looking back at the doors should place both islands on the right. Keep every surface bare, including the two wall shelves. Omit merchandise, clothing, hangers, registers, tools, loose props, signs, labels and characters.
