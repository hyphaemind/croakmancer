# Iris | Croakmancer engineering handoff

**Start from `hyphaemind/croakmancer:Iris`, not a fresh copy of Eos.** This branch contains the source changes and regression tests already applied. Do not apply another patch on top of it. This is a review handoff, not a deployment. Check the live refs before resuming. The recorded `open-bonus` demo is the only target; `LEGAL_REVIEW_PENDING`, `real_money_approved: false`.

## First task for Codex: portrait receipt (open, blocks integration)

Independent review found no security issues but did **not** clear this snapshot for integration. The direct sound fix is in place. The remaining issue is vertical clearance, not truncated digits: after `base:98707` at 436x915, the dock measures 424 CSS px wide. The `.ledger` row has 50 px before the divider, `.payout` measures 54.05 px high, and a DOM Range over `.payout .summary` extends 2.53 px below the divider start. At 456x921 the Range crosses by 2.92 px. The numbers are readable, but the spacing is too tight. The earlier horizontal fit tests do not catch this.

Add a regression in `games/croakmancer/demo/browser_smoke.py` that measures both the credit and payout text ranges against the ledger interior after settlement. Test 320x568, 390x844, 436x915 and 456x921. Adjust the portrait row allocation or internal spacing in `CourtDock.svelte` without shrinking the 34 px targets or hiding the sound shortcut on desktop. Retest the legend, bonus rotation, large amounts and sound via Settings below the tight breakpoint. Run a fresh review on that change before any merge. This branch is for code transfer only.

## Recover the exact change

Base: `0da5ada736c54242c745aaace84f2a4632db6f94` (Eos, PR #21). The initial handoff ends with a documentation-only commit. On a clean clone, before adding commits:

```sh
git fetch origin main Iris
git switch --track origin/Iris
git status -sb
git log --oneline origin/main..HEAD
git diff --stat origin/main...HEAD
```

If `Iris` already exists locally, inspect its worktree and compare against `origin/Iris` before switching or pulling. If someone has already integrated it, verify the PR, deployed SHA and remaining differences rather than resetting main. No files from the previous workstation are required. To export the original product delta without this checkpoint, use the first documentation commit for this file as the boundary:

```sh
base=0da5ada736c54242c745aaace84f2a4632db6f94
handoff=$(git log --diff-filter=A --format=%H -- docs/IRIS_CHECKPOINT.md | tail -1)
git diff --binary --abbrev=7 --output=../Iris-sound-fix.patch "$base" "${handoff}^" -- games/croakmancer
git diff --check "$base" "${handoff}^"
```

The original 17-file Git diff had SHA-256 `8a95e7fcaf77c07296481b9c3270a8203189995a924a3fb52103ef4e635167d4`. Git formatting and abbreviated object IDs can affect the patch bytes. The committed tree is authoritative. An earlier local patch starting with `6187706d` predates the sound fix; do not use it.

## Changes and invariants

- `frontend/src/game/handlers.ts`, `match-light.ts`, `MatchLight.svelte`, `croakus-motion.ts`: paid chains use their current confirmed depth to vary attention, stroke direction and timing. Preserve jade match, amber clear, Turbo, instant, skip and reduced motion. Never read future outcomes for acting.
- `rules.ts`, `CourtHud.svelte`, `throne.ts`: the stage-three Toad Storm card says 2 to 3, not the generic 1 to 3. A seven-row portrait bonus gives Croakus his own space beside the wheel and counters. Base remains centered.
- `CroakmancerGame.svelte`, `CourtDock.svelte`, `presentation.ts`: the accepted cost and signed net remain visible with last payout, independent of the next selected amount. Remove the stale summary on a new cast. Preserve the single accessible announcement, unsigned zero at break-even and neutral presentation at or below cost.
- `BonusMenu.svelte`, `CourtMenu.svelte`: typography and framing for the grimoire, without changing price, confirmation, focus or scrolling. Keep Petition intact. No new automatic motion on the entry screen.
- First review caught a regression: the direct audio control disappeared on non-stacked docks from 720 to under 790 CSS px. The corrected version separates compact spacing from hiding the control. `games/croakmancer/demo/browser_smoke.py` checks sound via Enter/Space, target size and distinct settlement fields. Keep the fix when resolving conflicts.
- No changes to math, captured books, settlement logic, audio files, imagery, dependencies or deployment configuration. Keep heavy review media and local credentials out of Git.

## Reproduce

Run from the repository root, with Git LFS, the pinned SDK, Python 3.12, Node 22, the pinned pnpm and Chrome. Follow `.github/workflows/ci.yml` for the complete environment and checks. Keep build and Svelte sync commands serial. The open-bonus build replaces the standard output.

```sh
git submodule update --init --recursive
git lfs pull --include="games/croakmancer/**"
pnpm install --frozen-lockfile
python -m pip install -e '.[dev]'
python -m studio_cli frontend croakmancer check
python -m studio_cli frontend croakmancer test
python -m pytest games/croakmancer/tests/test_demo.py
python games/croakmancer/demo/build.py --open-bonus
python games/croakmancer/demo/browser_smoke.py
python -m http.server 8000 --bind 127.0.0.1 --directory artifacts/croakmancer/demo
```

Open `http://127.0.0.1:8000/croakmancer/`. Enter the library. In a fresh demo session, match the ID to the zero-based cursor in `demo-rounds/index.json` before queueing. For example, `__studio.options.transport.queue('base', 206)` then press Cast. For `toadpocalypse`, use the matching bonus offer; for `ante`, enable Petition. Use a fresh $1,000 demo balance and $1 base amount for each row.

| Mode | Cursor | Book | Expected behavior | Cost / payout / net | Balance |
|---|---:|---:|---|---|---:|
| base | 206 | 98707 | Four paid cascades, 16 events | 1.00 / 3.40 / +2.40 | 1002.40 |
| base | 0 | 13529 | Break-even | 1.00 / 1.00 / 0.00 | 1000.00 |
| base | 35 | 2180 | Partial return, one spell | 1.00 / 0.60 / -0.40 | 999.60 |
| base | 16 | 22966 | Spell without payout | 1.00 / 0 / -1.00 | 999.00 |
| ante | 0 | 90806 | Petition without payout | 1.25 / 0 / -1.25 | 998.75 |
| toadpocalypse | 0 | 15098 | Stage 3, 126 events, eight spells | 835.00 / 409.40 / -425.60 | 574.40 |

Verify the active round against the complete event book, one terminal `finalWin`, and one `endRound` only for a positive payout in these demo fixtures. Confirm control recovery, receipt, balance and no false celebration. Rotate the active bonus between 390x844 and 844x390. Check the smallest 320x568 display and 1260x768 and 1300x768 desktop sound controls. Check large amounts with actual text bounds, not just button boxes.

## Evidence and remaining work

The corrected local candidate passed 215 frontend tests, Svelte check with zero warnings/errors and a demo build using the existing Eos recordings. The 346 protected asset and recording files matched Eos. Automated Edge smoke passed at 1440x900, 390x844 reduced motion and 844x390 Turbo. Ten compact-width keyboard checks passed. A 29-viewport size sweep plus intermediate widths reported no clipped synthetic large amounts. The corrected build replayed 98707, 13529 and 2180. The complete bonus, miss and Petition cases were also exercised before the final sound change; repeat them on the exact PR artifact. This is not physical phone, listening, 60 FPS or commercial certification evidence.

For integration, recheck current remote history and review state. Use a PR to `main`, inspect exact-head Actions, review the Pages artifact and browser captures, and rerun visual QA before merging. After an authorized merge, verify `https://hyphaemind.github.io/croakmancer/deployment.json` matches the merge SHA and `open-bonus`, compare the served files with the merge artifact and play the public demo before any branch cleanup. Keep this branch available during handoff.

Eos scored 8.4/10; Iris has no final score yet. Compare real-time video with audio using the same books and framing. Score art direction and animation at 15% each; typography, image quality, composition, VFX and sound at 10% each; interaction, mobile, performance and stability at 5% each. Aim for 9.5 without inflating the result. Prioritize readable, distinctive type and subtle character acting before adding effects. Preserve the static entrance, logo, throne and astrolabe. Report evidence and residual risks in Spanish.
