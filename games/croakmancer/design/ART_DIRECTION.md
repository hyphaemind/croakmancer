# Croakmancer — Art Direction

## 1. Visual Pillar & World Setting

**Gothic Illuminated Royal Spell Library.** Every surface feels hand-painted with warm candlelit brass, carved dark masonry, deep archival blues/greens, and arcane bioluminescence—never sterile vector UI and never cartoonish or childlike.

The visual anchor for character painting, rim lighting, and material density is `art/citadel/H1_wise.png` (superseding the earlier `art/_anchor/SF-*` checkpoints).

- **Base game (`base`):** King Croakus's candlelit royal spell library—vaulted stone arches, tall timber bookcases, stained lancet windows, and floating dust motes (`AMB1`). The board sits inside a carved brass-and-slate aperture (`F1`) so reels read immediately without fighting background detail.
- **Hex Hour Stages 0–2 (`free`):** An enchanted nocturnal sanctuary beyond the library—emerald moon, crooked spire, reeds, water lilies, fireflies (`AMB2`), and rising mist (`AMB5`). Stage 1 adds arcane jade backlight (`Backfire`); Stage 2 shifts toward molten amber as the board erupts to `6×6` (`Toadquake`).
- **Hex Hour Stage 3 (`storm`):** Storm-omen red sky (`BG2-red`), toad rain (`AMB6`), crimson-amber lighting, and a full `6×7` aperture (`Toadpocalypse`). Every stage must be readable within one second with audio muted.

## 2. Colour Palette & UI Accent Tokens

Theme seed palette (`game.yaml` `theme.palette`):

| Role | Hex | Usage |
| --- | --- | --- |
| Deep Library Ink | `#0e1a12` | Base backdrop shadows and archival ground |
| Sanctuary Canopy | `#1f3b25` | Secondary foliage, velvet trims, nocturnal depth |
| Arcane Moss / Toad Glow | `#6fbf4a` | Hex Toad energy, alchemy highlights |
| Royal Brass / Gold | `#d9b44a` | Carved frame borders, crests, primary accents |
| Hexbook Amethyst | `#7a3fa0` | Scatter runes, spell transmutation glows |
| Illuminated Parchment | `#f2ead3` | Primary typography and carved stone highlights |

Frontend runtime tokens (`CroakmancerGame.svelte` `.shell`):

- **Surfaces:** `--ink: #141b21`, `--forest: #1e2724`, `--court-cavity: #100f17`, `--court-panel: #191724`, `--court-panel-border: #5c492699`.
- **Text & chrome:** `--paper: #f4ebdc`, `--ui-text-dim: #ded6c3`, `--court-label: #c4bba9`, `--gold: #c6a768`, `--ui-accent-2: #ac874d`.
- **Semantic accents:** `--court-win: #27c481` / `--jade: #62f0b2` (net positive payouts and active Hex Hour energy), `--court-hoard: #ffca7a` (Royal Hoard vault and warm brass calls), `--court-spell: #7c4ce0` / `--amethyst: #c4a1ff` (Hexbook scatters and arcane bursts), `--court-cta: linear-gradient(#fff1a9, #ffcc55 46%, #e19b2f 52%, #fac653)` (primary Cast action).

## 3. Symbol Silhouettes & Readability (96–128 px)

All 12 symbols render inside `128×128 px` logical cells (`config.ts`), with `1x` (`_128.png`) and `2x` (`_256.png`) production masters plus dedicated additive glow overlays (`_glow_add_256.png`). Every icon must remain unmistakable by outer silhouette and dominant hue at mobile widths (`320–390 px` portrait).

| Group | IDs | Silhouette & Readability Rules |
| --- | --- | --- |
| **Royal Court Highs** (`H1–H5`) | `H1` King Croakus, `H2` Ignatia Soot, `H3` Grimsby, `H4` Old Mossbeard, `H5` Gerald | Framed character portraits with distinct headgear/props (crown, ember hood, necromancer cowl, moss beard, spectacles), high face-to-background separation (`portraitContrast: 0.14` on `H1–H4`), warm `#fff3df` rim glow, and DragonBones `idle`/`win` rigs. |
| **Archive Lows** (`L1–L5`) | `L1` Red Potion, `L2` Blue Potion, `L3` Green Potion, `L4` Scroll, `L5` Rune Stone | Five distinct silhouettes—crimson flask, eye flask, skull bottle, wax-sealed scroll, and spiral tablet—never palette-swapped duplicates of the same bottle. Tuned `symbolScale` (`0.91–1.015`) preserves breathing room without stretching tall props. |
| **Hexbook Scatter** (`S`) | `S` Hexbook | Heavy clasp-bound grimoire with luminous violet sigil (`#c9aaff` glow), prominent corner silhouette so 3-book anticipation and 4+ triggers register immediately across tumbles. |
| **Hex Toad Multiplier** (`T`) | `T` Hex Toad | Placed exclusively by Toad Storm (never on strips); crowned jade/emerald amphibian (`#91dfc6` glow) paired with a high-contrast brass/parchment multiplier plate (`2x`–`100x`) rendered as one composite Pixi container (`presentation.ts`). |

## 4. Typography & UI Chrome

Font stack bundled locally in `assets/fonts/` (`config.ts`):

- **Display / Titles (`Cinzel Decorative`, Bold 700):** Royal headings, stage banners, and ornate callouts (`#ffe4a3` fill with `#21180c` stroke).
- **Court UI & Chrome (`Cinzel`, 400–900):** Dock labels, modal subtitles, ledger headers, and spell tags.
- **Marquee & Numerals (`Barlow Condensed`, Black 900):** High-impact celebration titles (`BIG HEX`, `MEGA HEX`, `EPIC HEX`, `CROAKMANCER`, `MAX WIN`) and large win roll-up amounts.
- **Body & Tabular Readouts (`Plus Jakarta Sans`, 400–800):** Rules copy, paytable descriptions, and crisp `tabular-nums` currency figures (`Credits`/`Balance`, `Last Payout`, `Cast Amount`) that never clip or wrap onto colliding lines.

The bottom dock (`CourtDock.svelte`) unifies demo and RGS builds with consistent label sizing (`#dec49b`), unified numeral weight (`#f6ebd7`), jade highlight strictly reserved for net-positive payouts, and responsive container queries (`@container`) so controls never overlap or truncate with ellipses across `320×568` portrait through `1536×730`+ desktop screens.

## 5. Motion Language & Accessibility

- **Reel feel & tumbles:** Snappy `600 ms` base spin (`250 ms` turbo), `80 ms` per-reel stop stagger with subtle `2 px` settle bounce, crisp match lift (`holdMatch`), and clean gravity cascades (`playTumble`) with progressive chain cadence.
- **Anticipation & near-miss:** 3-Hexbook anticipation slows remaining reels and rattles landed books (`hexbookTease`); a non-triggering 3-book finish holds a `500 ms` deflation beat (`deflateBooks`) paired with `250 ms` music ducking.
- **Celebrations & transitions:** Geometric win tiers (`2x` nice `snapSettle`, `10x` Big Hex bronze, `25x` Mega Hex silver, `50x` Epic Hex gold, `100x` Croakmancer rainbow, `10,000x` Max Win with `900 ms` pre-impact silence). Warm gold particle tints only (`#ffe4a3`, `#ffc46a`, `#fff3d0`) so coin/toad showers never turn muddy over the reels.
- **Reduced motion (`prefers-reduced-motion`):** Every spin, wheel cast, stage banner, Hoard transfer (`TreasuryFlight`), and modal transition checks `reducedMotion()`—replacing orbital sweeps, screen shakes, and rapid scales with clean instant settles or calm crossfades while preserving full numeric clarity.

## 6. Legal, IP & Compliance Boundaries

- **Original IP only:** Zero copyrighted third-party characters, zero Stake logos or platform branding inside game assets, and no juvenile/cartoon iconography.
- **Social vs. real-money terminology:** UI strings route through `i18n.ts` (`social` overrides and `demo` flag on `CourtDock`), cleanly separating play-money `Credits` / `Cast Amount` copy from real-money `Balance` / RGS two-step bonus confirmation.
- **Provenance & release gate:** All shipped assets are tracked in `games/croakmancer/assets/manifest.yaml` (validated by `packages/asset-pipeline/src/verify.mjs`) and raw generation evidence is retained in `art/_raw/` per `docs/LEGAL_REVIEW.md`. Provisional `status: "placeholder"` entries and vendor ElevenLabs audio (`__CROAK_DEV_AUDIO__`) are strictly blocked from release artifacts.
