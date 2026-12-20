# Croakmancer asset index

The repository is `hyphaemind/croakmancer`, renamed from `hyphaemind/toadally-miscast`. Paths below are relative to the repository root. This index maps the brief's section 8 to the actual layout without moving files. `qa/audit.json` enumerates exact paths, dimensions, presence, sources and QA findings for the 47 production IDs/groups.

## Section 8 path map

| Brief path | Actual path and deviation |
| --- | --- |
| `art/_anchor/` | `art/_anchor/SF-A.png`, `SF-B.png`, `SF-C.png`, their `_phone.png` variants and `approved_direction.md`. SF-A/SF-B/SF-C are historical checkpoint references, not shipped assets. The current approved style reference is `art/citadel/H1_wise.png`; it supersedes the historical SF-C styling. |
| `art/_archive/` | Pruned from `main` (preserved in Git history): previously held `art/_archive/v1_pixel/`, `art/_archive/v2_and_horror_tests/`, archived prompt/QA notes, and superseded intermediate production files in `art/_v2_rejected/`. These are not production references. |
| `art/symbols/` | Production H1 is in `art/citadel/` and `art/citadel/wise-production/`; H2-H5 in `art/citadel/premiums/`; L1-L5/S/T in `art/citadel/symbols/`. The original `art/symbols/H1_croakus*` is a legacy set. Production size suffixes use `_128` and `_256` instead of `_1x` and `_2x`. |
| `art/backgrounds/` | `art/backgrounds/` and `art/backgrounds/portrait/`; ID-only basenames (`BG1a_2x.png` rather than `BG1a_sky_2x.png`). Orientation PSDs in `art/backgrounds/psd/` and G3 PSDs in `art/branding/psd/` are regenerable, not versioned. |
| `art/ambient/` | Same directory. Native atlases use descriptive names without `_sheet`; `art/ambient/ambient.json` holds the frame grids, looping, seed and blend configuration. |
| `art/ui/` | Same directory except W1 components are in `art/ui/W1/`; 9-slice edges in `art/ui/slices.json`. |
| `art/buy_cards/` | Same directory and naming for both cards, PSD and glow. |
| `art/branding/` | Same directory; G1 is `G1_emblem`, G2 uses `G2_bigwin_<tier>_9slice`, G3 is `G3_loading` plus portrait. The approved logo is separate: `art/branding/wordmark/CROAKMANCER_C_carved_banner_stacked.png`. Its edit source is `art/branding/wordmark/build_wordmarks.mjs` and the selected SVG is under `art/branding/wordmark/out/`. See `art/branding/NAMES.md`. |
| `art/vfx/` | Same directory and texture/particle naming. Per-effect JSON maps color and additive atlases and frame rectangles; MP4s are review, not runtime. |
| `art/spine/` | Superseded by `art/dragonbones/` for H1-H5. Old Spine files remain in `art/spine/`, including `H1_croakus/` and `citadel-motion/`. Runtime handoff is the DragonBones 5.5 skeleton JSON, texture JSON and PNG; visual PSD source is in each production folder. |
| `art/_raw/` | Same directory, untouched in this audit. Job evidence for current image batches is in `art/_raw/v3b/` through `v8/` with `jobs.json`, prompt files where available and original takes. `art/_raw/v6/_upscaled/` is a local, regenerable cache. |
| `art/prompts.md` | Same file. The Phase 8 addendum resolves historical intermediate selections and covers procedural sources. |
| `art/qa_report.md` | Same file; see Phase 8 final QA. `art/qa/` holds the reproducible inventory audit, table, JSON and contact sheets. |

## Symbol and character files

For each row, the two size columns are PNGs. Production rig directories also hold `_hidden_plate.npy`, `_hidden_alpha.npy`, `_hidden_plate_meta.json` and `BUILD_RIG_QA.md`. Premium `*_idle` and `*_max_win` previews come as `.gif` and `.mp4` in each rig/PSD folder; the DragonBones clip names are `idle` and `win`.

| ID | 1x | 2x | Layered and additive source |
| --- | --- | --- | --- |
| H1 | `art/citadel/H1_wise_128.png` | `art/citadel/wise-production/H1_wise_256.png` | `art/citadel/wise-production/H1_wise_rig_1024.psd`, `H1_wise_glow_add_256.png` in that folder; `art/dragonbones/H1_croakus/` |
| H2 | `art/citadel/premiums/H2_ignatia_128.png` | `art/citadel/premiums/H2-production/H2_ignatia_256.png` | `art/citadel/premiums/H2-production/H2_ignatia_rig_1024.psd`, `H2_ignatia_glow_add_256.png` in that folder; `art/dragonbones/H2_ignatia/` |
| H3 | `art/citadel/premiums/H3_grimsby_128.png` | `art/citadel/premiums/H3-production/H3_grimsby_256.png` | `art/citadel/premiums/H3-production/H3_grimsby_rig_1024.psd`, `H3_grimsby_glow_add_256.png` in that folder; `art/dragonbones/H3_grimsby/` |
| H4 | `art/citadel/premiums/H4_mossbeard_128.png` | `art/citadel/premiums/H4-production/H4_mossbeard_256.png` | `art/citadel/premiums/H4-production/H4_mossbeard_rig_1024.psd`, `H4_mossbeard_glow_add_256.png` in that folder; `art/dragonbones/H4_mossbeard/` |
| H5 | `art/citadel/premiums/H5_gerald_128.png` | `art/citadel/premiums/H5-production/H5_gerald_256.png` | `art/citadel/premiums/H5-production/H5_gerald_rig_1024.psd`, `H5_gerald_glow_add_256.png` in that folder; `art/dragonbones/H5_gerald/` |

The following stems are all in `art/citadel/symbols/`. Each has `.png` (flattened 1024 px master), `_128.png`, `_256.png`, `<ID>_glow_add_256.png`, and `<stem>_win.gif`/`.mp4`. L1 and S also have `<stem>_land.gif`/`.mp4`. The cutout and motion builder is `art/citadel/symbols/finish_symbols.py`; no layered PSDs are shipped for these seven IDs.

| ID | Stem |
| --- | --- |
| L1 | `L1_crimson_flask` |
| L2 | `L2_eye_flask` |
| L3 | `L3_skull_bottle` |
| L4 | `L4_sealed_scroll` |
| L5 | `L5_spiral_tablet` |
| S | `S_hexbook` |
| T | `T_hex_toad` |

## Background, loading and ambient files

Each BG link pattern is `art/backgrounds/<ID>.png` (landscape) and `art/backgrounds/portrait/<ID>.png` (portrait), with adjacent `<ID>_2x.png`. Add `_glow.png` and `_glow_2x.png` to the same stem except for BG2e, which is nonemissive. PSD names below take `_L.psd` and `_P.psd`; these live in `art/backgrounds/psd/`. The bonus stage-3 PSDs reuse BG2b-e. The landscape and portrait `compose_base.png`, `compose_bonus.png` and `compose_bonus_stage3.png`, and landscape `parallax_preview.mp4`, are context proofs instead of layer masters.

| ID | Layer | PSD stem |
| --- | --- | --- |
| BG1a | Single-camera hall backing with windows | `BG1_base` |
| BG1b | Arch and banner wall plane | `BG1_base` |
| BG1c | Mid-hall bookshelves and hangings | `BG1_base` |
| BG1d | Judges' table and cauldron plane | `BG1_base` |
| BG1e | Edge candle plane | `BG1_base` |
| BG2a | Moon sky | `BG2_bonus` |
| BG2b | Far crooked tower | `BG2_bonus`, `BG2_bonus_stage3` |
| BG2c | Trees | `BG2_bonus`, `BG2_bonus_stage3` |
| BG2d | Pond lilies | `BG2_bonus`, `BG2_bonus_stage3` |
| BG2e | Edge reeds | `BG2_bonus`, `BG2_bonus_stage3` |
| BG2-red | Stage-3 red sky, replaces BG2a | `BG2_bonus_stage3` |
| G3 | `art/branding/G3_loading.png` and `G3_loading_portrait.png`, with `_2x`, `_glow` and `_glow_2x` adjacent | `art/branding/psd/G3_loading.psd` and `G3_loading_portrait.psd` |

Ambient outputs are native-resolution. `art/backgrounds/build_backgrounds.py` is the procedural source and no 2x ambient sheets are shipped.

| ID | Texture | Emission |
| --- | --- | --- |
| AMB1 | `art/ambient/AMB1_dust.png` | None |
| AMB2 | `art/ambient/AMB2_fireflies.png` | `art/ambient/AMB2_fireflies_glow.png` |
| AMB3 | `art/ambient/AMB3_flame.png` | `art/ambient/AMB3_flame_glow.png` |
| AMB4 | `art/ambient/AMB4_shafts.png` | Native texture is additive |
| AMB5 | `art/ambient/AMB5_fog_strip.png` | None |
| AMB6 | `art/ambient/AMB6_toad_rain.png` | None |

## UI, buy cards and branding files

`+ 2x` means the adjacent `_2x.png`; glow pairs are `_glow.png` and `_glow_2x.png` unless noted. The procedural UI source includes `art/ui/build_ui.py` and `art/ui/phase6_painted.py`.

| ID | Actual file(s) |
| --- | --- |
| F1 | `art/ui/F1_reel_frame_9slice.png` + 2x and glow pair |
| W1 | `art/ui/W1/W1_spell_wheel.png`, `enamel_fields.png`, `pointer.png`, `segment_disc.png`, `rim_spokes_hub.png`, `icon_fireball.png`, `icon_swirl.png`, `icon_toad.png`, `icon_smoke.png` + 2x. Glow on wheel, segment disc, rim/spokes/hub, three spell icons and `flare_<icon>_glow.png` for all four slots; matching 2x glow. Three spell icon PSDs sit next to the PNGs; `spin.json`, `spin.gif`, `spin.mp4` are the rig timing and proofs. |
| P1 | `art/ui/P1_royal_hoard_9slice.png` + 2x |
| M1 | `art/ui/M1_candle_frame_9slice.png` and `M1_pip_empty.png`, `M1_pip_charged.png`, `M1_pip_charged_glow.png` + 2x. Pips and glow also have `_large` and `_large_2x`. |
| U1 | `art/ui/U1_panel_9slice.png` + 2x |
| U2 | `art/ui/U2_normal.png`, `U2_hover.png`, `U2_pressed.png` and their `_9slice` variants + 2x. Both hover stems have glow pairs. |
| B1 | `art/buy_cards/B1_bribe_the_king.png` + 2x, glow pair and same-stem PSD |
| B2 | `art/buy_cards/B2_royal_backfire.png` + 2x, glow pair and same-stem PSD |
| G1 | `art/branding/G1_emblem.png` + 2x, glow pair and same-stem PSD; this is not the selected wordmark |
| G2 | `art/branding/G2_bigwin_bronze_9slice.png`, `G2_bigwin_silver_9slice.png`, `G2_bigwin_gold_9slice.png`, `G2_bigwin_rainbow_9slice.png` + 2x, glow and same-stem PSDs; `G2_bigwin_burst.json`, `.gif`, `.mp4`; `G2_bigwin_particle_coin.png` and `G2_bigwin_particle_toad.png` + 2x |
| G3 | See backgrounds/loading above. The selected wordmark should not be baked into G3. |

## VFX and particles

All X1-X6 stems below are in `art/vfx/`; append `_flipbook.png`, `_glow_add.png`, `.json` or `_preview.mp4`. The effects ship at a single density, with procedural source `art/vfx/build_vfx.py`. Particle textures live in `art/vfx/particles/`, also at one density. G2's two particle sprites are separate.

| ID | Stem or files |
| --- | --- |
| X1 | `X1_fireball` |
| X2 | `X2_transmute_wave` |
| X3 | `X3_smoke_ring` |
| X4 | `X4_lightning_bolt` |
| X5 | `X5_splash` |
| X6 | `X6_win_sparkle_burst` |
| particles | `sparks.png`, `embers.png`, `droplets.png`, `stars.png`, and each matching `_glow_add.png` |
