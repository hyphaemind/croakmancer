# Phase 8 automated audit

47 rows; 20 with strict failures. Manual checks are in `../qa_report.md`. Missing exports are not covered by the alpha verdict. A note on a nonemissive asset means not applicable.

| ID | Size/source | RGBA/alpha | Glow | Provenance | Evidence to review |
| --- | --- | --- | --- | --- | --- |
| H1 | Pass | Pass with note | Pass with note | Pass | matte heuristic: H1_wise_128.png |
| H2 | Pass | Pass with note | Pass with note | Pass | matte heuristic: H2_ignatia_128.png |
| H3 | Pass | Pass with note | Pass with note | Pass | matte heuristic: H3_grimsby_128.png |
| H4 | Pass | Pass with note | Pass with note | Pass | matte heuristic: H4_mossbeard_128.png |
| H5 | Pass | Pass with note | Pass with note | Pass | matte heuristic: H5_gerald_128.png |
| L1 | Fail | Pass | Pass with note | Pass | L1_crimson_flask.psd: missing source |
| L2 | Fail | Pass with note | Pass with note | Pass | L2_eye_flask.psd: missing source; matte heuristic: L2_eye_flask_128.png, L2_eye_flask_256.png |
| L3 | Fail | Pass | Pass with note | Pass | L3_skull_bottle.psd: missing source |
| L4 | Fail | Pass | Pass with note | Pass | L4_sealed_scroll.psd: missing source |
| L5 | Fail | Pass | Pass with note | Pass | L5_spiral_tablet.psd: missing source |
| S | Fail | Pass | Pass with note | Pass | S_hexbook.psd: missing source |
| T | Fail | Pass | Pass with note | Pass | T_hex_toad.psd: missing source |
| BG1a | Pass with note | Pass | Pass | Pass | None |
| BG1b | Pass with note | Pass | Pass | Pass | None |
| BG1c | Pass with note | Pass | Pass | Pass | None |
| BG1d | Pass with note | Pass | Pass | Pass | None |
| BG1e | Pass with note | Pass | Pass | Pass | None |
| BG2a | Pass with note | Pass | Pass | Pass | None |
| BG2b | Pass with note | Pass | Pass | Pass | None |
| BG2c | Pass with note | Pass | Pass | Pass | None |
| BG2d | Pass with note | Pass with note | Pass | Pass | matte heuristic: BG2d.png, BG2d.png |
| BG2e | Pass with note | Pass with note | Pass with note | Pass | matte heuristic: BG2e.png, BG2e.png |
| BG2-red | Pass with note | Pass | Pass | Pass | None |
| AMB1 | Fail | Pass with note | Pass with note | Pass | AMB1_dust_2x.png: missing |
| AMB2 | Fail | Pass with note | Pass | Pass | AMB2_fireflies_2x.png: missing |
| AMB3 | Fail | Pass with note | Pass | Pass | AMB3_flame_2x.png: missing |
| AMB4 | Fail | Pass with note | Pass with note | Pass | AMB4_shafts_2x.png: missing |
| AMB5 | Fail | Pass with note | Pass with note | Pass | AMB5_fog_strip_2x.png: missing |
| AMB6 | Fail | Pass with note | Pass with note | Pass | AMB6_toad_rain_2x.png: missing |
| F1 | Pass with note | Pass with note | Pass | Pass | matte heuristic: F1_reel_frame_9slice.png, F1_reel_frame_9slice_2x.png |
| W1 | Pass with note | Pass with note | Pass | Pass | matte heuristic: W1_spell_wheel_2x.png, pointer.png, pointer_2x.png, rim_spokes_hub.png, rim_spokes_hub_2x.png, icon_fireball.png, icon_fireball_2x.png |
| P1 | Pass with note | Pass with note | Pass with note | Pass | matte heuristic: P1_royal_hoard_9slice_2x.png |
| M1 | Pass with note | Pass with note | Pass | Pass | matte heuristic: M1_candle_frame_9slice.png |
| U1 | Pass with note | Pass with note | Pass with note | Pass | matte heuristic: U1_panel_9slice.png, U1_panel_9slice_2x.png |
| U2 | Pass with note | Pass | Pass | Pass | None |
| B1 | Pass | Pass with note | Pass | Pass | matte heuristic: B1_bribe_the_king_2x.png |
| B2 | Pass | Pass with note | Pass | Pass | matte heuristic: B2_royal_backfire_2x.png |
| G1 | Pass | Pass with note | Pass | Pass | matte heuristic: G1_emblem.png, G1_emblem_2x.png |
| G2 | Pass | Pass with note | Pass | Pass | matte heuristic: G2_bigwin_gold_9slice.png |
| G3 | Pass with note | Pass | Pass | Pass | None |
| X1 | Fail | Pass with note | Pass | Pass | X1_fireball_flipbook_2x.png: missing |
| X2 | Fail | Pass with note | Pass | Pass | X2_transmute_wave_flipbook_2x.png: missing |
| X3 | Fail | Pass with note | Pass | Pass | X3_smoke_ring_flipbook_2x.png: missing; matte heuristic: X3_smoke_ring_flipbook.png |
| X4 | Fail | Pass with note | Pass | Pass | X4_lightning_bolt_flipbook_2x.png: missing |
| X5 | Fail | Pass with note | Pass | Pass | X5_splash_flipbook_2x.png: missing |
| X6 | Fail | Pass with note | Pass | Pass | X6_win_sparkle_burst_flipbook_2x.png: missing |
| particles | Fail | Pass with note | Pass | Pass | sparks_2x.png: missing; embers_2x.png: missing; droplets_2x.png: missing; stars_2x.png: missing |
