# Royal Court environments

Visual-only pass. Preserve all gameplay, existing character and symbol assets, the approved bronze gate, and the library-to-bonus geography. Original environments remain available until these candidates pass in-game review. No change to books, buys, controls, odds or outcomes.

- Base: the King's flooded spell archive. Monumental carved stone, vaulted shelves, bronze frog heraldry carved into the architecture, amber candlelight and green-black water. Architectural lighting frames the sides instead of competing with symbols; the lower left stays calm for the King.
- Hex Hour: the floodgate opens onto the submerged royal sanctuary. Moss-covered Gothic ruins sink into a blackwater cypress grove. Violet moonlight and old brass lamps show the same kingdom on the other side of the gate. Focus the view into depth, not onto a second object at board center.
- Toadpocalypse: the same sanctuary and camera, with an omen-red horizon and warmer reflected light. Preserve architecture and continuity; tint is not a flat red wash and there is no particle storm.
- Portrait: author a separate vertical view of each environment. Its readable landmarks live above and beside the center, not under the reels. No hard cuts on rotation.

Acceptance: see the three scenes inside the game at desktop and portrait, inspect the intro and approved gate hand-off, and compare with matched baseline. Keep the central board legible and the same scene geometry from Hex Hour to Toadpocalypse. Do not publish an unreviewed art pass.

## Candidate evidence

- Source: `art/backgrounds/royal-court/` in the source-art checkout. `task_map.json` records the generation IDs; `plates.json` records source and runtime hashes. `build_plates.py` repairs one lower-left matte in the archive and regrades the sanctuary without changing its geometry. Original background exports remain intact.
- Runtime: WebP per orientation (modern guidance `deliver-optimized-decorative-images`); warm the two offscreen bonus plates at low fetch priority (`optimize-image-priority`). Intro and base use the same asset. Omen lighting grades the existing sanctuary rather than relocating it. Reduced motion disables the grade transition.
- Review: `artifacts/croakmancer/royal-court/` compares the same replay states across the previous and candidate builds. Edge at 1920x1080, 390x844 and 844x390; verify the gate still swaps the destination under coverage and is decoded on reveal. This is not cross-browser certification or a publication.
