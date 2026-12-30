# QuantiCalc for Windows: Microsoft Store listing

Publisher (Store only): Jon Dougherty, the Partner Center account's publisher display name. The MSIX's PublisherDisplayName must match it exactly; CI fails otherwise. The app itself still says Allstate Services LLC.

## Product

- **Name:** QuantiCalc
- **Category:** Business (other choice: Productivity)
- **Price:** Free, no in-app purchases
- **Devices:** Windows 10 version 1809 or later, Windows 11. PC and tablet; touch, mouse and keyboard.
- **Packages:** `QuantiCalc-Windows-Store.msixbundle` (x64 and Arm64)
- **Website / support:** https://quantisuite.com/quanticalc/

## Short description (Store "short description", up to 270 characters)

Construction calculators that work offline: concrete, block, rebar, framing, roofing, drywall, stairs to the IRC or IBC, ADA ramps, egress, retaining walls and a feet-inch calculator. Built for Windows tablets and PCs. No account, no ads.

## Description (Store "description", up to 10,000 characters)

QuantiCalc puts the construction calculators from QuantiSheet on your Windows tablet or PC. Pick a calculator, type your numbers, and the answer appears as you type, with the steps that got there.

Built for the field and the office
- Touch-first: big buttons, and portrait or landscape on a Windows tablet.
- Works just as well with a mouse and keyboard on a desktop. Type straight into the calculator keypad.
- Wide screens show the inputs on the left and the answer, drawing and steps on the right.
- Works offline. No account, no ads, no tracking.
- Imperial or metric with one tap.

Calculators
- Calculator: basic, scientific and feet-inch-fraction (12' 6-1/2" + 3' 4").
- Construction calculator: feet-inch-fraction math with Rise, Run, Diag and Pitch keys that store and solve, hip/valley and jack rafters, stairs, circles, arcs, board feet, weight and studs.
- Concrete: slabs, footings, walls, columns, piers and steps, in cubic yards, trucks and bags.
- Brick & Block: bricks, CMU, mortar, sand and grout.
- Steel & Rebar: rebar grids and weights, plate and member weight, structural steel lists.
- Plaster & Stucco, Tiles & Flooring, Paint, Drywall, Roofing, Siding & Trim.
- Earthwork & Haul, Aggregate / Asphalt, Pavers & Parking (sealcoat, striping, crack fill).
- Framing & Lumber, Lumber & Cut List, Spacing & Balusters, Fence & Deck.
- Stairs: residential (IRC) or commercial (IBC), with landings, stringers, the stairwell opening and a drawing.
- Ramps (ADA): runs, landings and handrails to the 2010 ADA Standards and IBC 1012.
- Egress: occupant load, exits, stair and door widths and travel distance (IBC Chapter 10).
- Retaining Walls: segmental block, CMU or poured concrete, with base, drainage and geogrid.
- Structural: beam, column, footing size and metal studs. MEP: voltage drop and ductwork.
- Triangles & Rafters, Circles & Arcs, Unit Converter, Date & Time.

Show your work
Every calculator lists how the answer was worked out, step by step with your numbers, and the code section where there is one, so you can check it by hand.

Keep and share results
Copy Results, Print / PDF, and My List to collect results for a job.

Estimates only—not engineering, code-compliance, or construction drawings. Verify every result against local codes, plans, and field conditions before you build, order, or bid. Calculations can be wrong; use at your own risk.

## What's new in this version

First release on Windows: every QuantiCalc calculator, touch-first for tablets, with mouse and keyboard on PCs.

## Features (Store "product features", up to 20, 200 characters each)

1. Works offline: no account, no ads, no tracking
2. Touch-first for Windows tablets, portrait or landscape; mouse and keyboard on PCs
3. Feet-inch-fraction calculator with a keypad you can type into
4. Stairs to the IRC or IBC with landings and a drawing
5. ADA ramps, egress and retaining walls with code checks
6. Every answer shows how it was worked out
7. Imperial or metric with one tap
8. Copy, print or save results to a list

## Search terms (up to 7)

construction calculator, concrete calculator, feet inch calculator, stair calculator, rebar, retaining wall, ADA ramp

## Screenshots (in `screenshots/`)

| File | Size | Caption |
|---|---|---|
| 01-home.png | 1920 × 1080 | Every calculator on one screen |
| 02-stairs.png | 1920 × 1080 | Stairs to the IRC or IBC, with the code check and the steps |
| 03-ramp.png | 1920 × 1080 | ADA ramps: runs, landings, handrails and a drawing |
| 04-feet-inch.png | 1920 × 1080 | Feet-inch-fraction math on a big touch keypad |
| 05-retaining-portrait.png | 1080 × 1920 | Retaining walls in portrait on a tablet |
| 06-construction.png | 1920 × 1080 | The Construction calculator: hip rafter from the stored run and pitch |

## Store logos (this folder)

- `Store-logo-300.png`, `Store-logo-1080.png`, `Store-logo-2160.png`: square (1:1) box art
- `Store-poster-720x1080.png`: 2:3 poster art

The tile and taskbar images inside the package come from `tools/windows_package.py`. All of them use the red Quanti tile; none is blue.

## Age rating (IARC questionnaire)

Category: Reference, News or Educational (or "All other app types": a utility).

| Question | Answer |
|---|---|
| Violence, blood or gore | No |
| Sexual content or nudity | No |
| Crude humor or profanity | No |
| Drugs, alcohol or tobacco | No |
| Gambling, simulated gambling, loot boxes | No |
| Fear or horror | No |
| Can users talk to or share content with other users in the app? | No (Copy and Share only hand text to Windows) |
| Does the app share the user's location with others? | No |
| Digital purchases | No |
| Unrestricted internet access or a web browser | No (it works offline; links open in the person's own browser) |
| Collects or shares personal information | No |

Expected rating: Everyone / PEGI 3 / IARC 3+.

## Privacy

QuantiCalc collects no personal data. It sends nothing over the internet: calculations run on the device, and results, settings and My List stay in the app's own storage on that PC. Partner Center asks whether the app accesses, collects or transmits personal information: **No**.

## Package identity

Partner Center gives these when the name is reserved. CI reads them from repository variables:

- `MSIX_IDENTITY_NAME`: Package/Identity/Name (e.g. `12345AllstateServicesLLC.QuantiCalc`)
- `MSIX_PUBLISHER`: Package/Identity/Publisher (e.g. `CN=XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX`)

Until they are set, the builds use placeholders (`AllstateServicesLLC.QuantiCalc`, `CN=Allstate Services LLC`). That works for testing, but the Store rejects an upload whose identity doesn't match.
