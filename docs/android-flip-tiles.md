# Android flip tiles ("fidget" layout): spec

Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.

Requirement: **FR-97**. Figma: *DeezAI — product & prototype* → Phone page, components "Flip tile" (Front/Back) and "Agent bubble".

## Idea
The phone version of the function cube. Each function is a tile in a rectangular grid. A tap flips the tile **in** to show its live detail; a second tap flips it **out** again. It should feel like a fidget toy: quick, physical and satisfying, and never in the way.

## Layout
| Item | Phone (360–430 dp wide) | Tablet (600 dp+) |
|---|---|---|
| Grid | 2 columns, 3–4 rows visible, scrolls | 4 columns |
| Tile | 165 × 120 dp, 20 dp corner radius, 12 dp gap | 180 × 140 dp |
| Screen padding | 20 dp sides, 16 dp between sections | 32 dp |
| Order on home | Top bar → agent bubble → alert (if any) → tiles → agent dock | Same, tiles to the right of the bubble |

## Tile anatomy
- **Front:** teal (#16606B). Function name (18 sp, ExtraBold, white) and "Tap to flip" or a one-word status (13 sp, mint).
- **Back:** Swedish yellow (#FECC02) with navy text, or alert tint (#FBE3E7) with Norwegian red text when that function needs a look. Shows one headline number and one line of detail, e.g. "2 sleeping / Claude · Playwright".
- **Badge:** a red dot on the front when the back holds a "Needs a look" item, so nothing urgent hides behind a flip.

## Motion
| Gesture | Result |
|---|---|
| Tap | Flip 180° on the Y axis, 350 ms ease-in-out, with the face swapped at 90° |
| Second tap, or tap another tile | Flips back (only one tile open at a time) |
| Long press (500 ms) | Opens the full screen for that function, with a shared-element transition from the tile |
| Press and hold, then drag | Edit mode: tiles wiggle and can be reordered; order saved locally |
| Fast double tap | "Fidget spin": a 360° flip that ends on the front, haptic tick; no action |

- Haptics: a light tick on flip, a medium one on entering edit mode.
- Reduce motion (system setting): flips become a 150 ms cross-fade, and there is no spin.

## Tiles (default order)
1. AI agents: active / sleeping / in stasis counts
2. Holding area: number held
3. Who touched me: probes today
4. AI tracker: services not yet checked
5. Nearby: last scan (asks permission first)
6. AI hardware: NPU/GPU busy %
7. Usage meter: minutes today
8. Family audit (if set up)
9. Security lab (locked icon; opens behind the passcode)

## Accessibility
- Each tile is a button with a label such as "AI agents, 2 sleeping, double-tap to flip". TalkBack reads the back's content after a flip.
- Touch target at least 48 × 48 dp. Text contrast 4.5:1 on both faces.
- Colour is never the only signal: the "Needs a look" face also shows the words.
- Screen-reader users get a "List view" switch that shows every tile's back content as a plain list.

## Data and privacy
- Tiles read the same local data as the desktop app. Nothing extra leaves the phone.
- Android specifics (FR-09, FR-10, FR-15): AI apps and their special access (accessibility, screen capture, notification reading, overlays) appear on the AI agents tile back. The optional local VPN for naming AI traffic sends nothing elsewhere.

## Acceptance checks
- A tap flips within 400 ms at 60 fps on a mid-range phone.
- Only one tile is open at a time. Rotation keeps the open tile.
- Reduce motion is honoured. TalkBack can reach and read every tile and its back.
- Reordering persists after a restart.
