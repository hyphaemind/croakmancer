# Releases

`studio package croakmancer` writes `artifacts/croakmancer/release/<version>/`. Approved versions are
frozen: record them here (version, math hash, date, approval reference) and never modify their math
or gameplay without a new version and the owner's explicit authorization.

| Version | Math payout hash | Status | Date | Notes |
|---|---|---|---|---|

## Commercial review

The [Pages demo](https://hyphaemind.github.io/croakmancer/) uses recorded rounds and the open-board variant. Hex Hour starts at 6×7 there. The standard build retains the staged board. The play-money tour demonstrates the presentation. Its fixed order and sample payouts cannot measure RTP.

Before submitting a build, collect the following evidence against one immutable revision.

- **Artwork and rights.** Clear or replace the provisional royal-court plates, wordmark, monogram and C1 control exports in the [manifest](../assets/manifest.yaml). Keep the [rights review](../../../docs/LEGAL_REVIEW.md) and original supplier records together. Exclude the development voice, music and effects bank. Run the release asset check with zero exceptions.
- **Math.** Produce the optimized publish files and the ante lookup tables. Re-run the two production checks in [test_math.py](../tests/test_math.py) without skips. Audit the published distribution, recorded event replay, cost display and reported return for each offered mode. Freeze the verified math hash with the release.
- **Platform.** Verify the non-demo build against the target's authorized test session. Check social-mode copy, currency precision, disabled features, purchase review, interrupted rounds, reconnect, replay and final balance. Confirm the approved variant, territory and distribution terms with the platform before enabling a release.
- **User experience.** Review the browser screenshots from GitHub Actions. Test a physical phone with sound off and on, reduced motion, turbo, rotated screens and backgrounding. Compare a base match, a losing round, a full bonus and a return to the library. Confirm that interrupted animations never change settlement.

The release table above is reserved for approvals. A successful Pages deployment is a demo milestone.
