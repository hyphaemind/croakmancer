# Math report: Croakmancer (croakmancer)

- Profile: `production`  |  Math version: `0.2.0`  |  Optimised: `True`
- Math SDK commit: `141b4e89065ac4400769709a919259a923430c4d`
- Target RTP (game.yaml): 96.20%  |  Wincap: 10,000x  |  Volatility target: high
- Publish files: VALID

Payouts in the lookup tables are integers in hundredths of the base bet (100 = 1x).
RTP and probabilities are weighted by the lookup-table weights (the distribution Stake serves).

## Modes

| Mode | Cost | Books | RTP | Hit rate | Win rate (> cost) | Avg win | Std | Max win | Max-win odds | Volatility |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 1x | 100,000 | 96.2000% | 1 in 3.46 | 3.83% | 3.33x | 8.77 | 10,000.00x | 1 in 5,000,002 | medium-high |
| bribe | 100x | 100,000 | 96.2000% | 1 in 1.00 | 29.22% | 96.20x | 1.28 | 10,000.00x | 1 in 50,000 | low |
| backfire | 300x | 100,000 | 96.2000% | 1 in 1.00 | 28.45% | 288.60x | 1.25 | 10,000.00x | 1 in 33,333 | low |

## Stake Engine checks

Critical tests: PASS

Failed non-critical risk classes: 0 (none)
Max exposure $50,000,000 / max bet cost $500,000 -> max base bet $1,000.0 (viable)

## Mode `base`

- Lookup rows: 100,000 (100,000 with non-zero weight); total weight 1,125,899,906,792,566
- Unique payouts: 2,867; unique event sequences: 100,000
- Median payout 0.00x; mean/median -
- Smallest win 0.4x; largest single-outcome weight share 0.0323%
- CVaR(99.9%) 163.38x absolute, 163.38 per stake
- ETL40 0.4064, ETL10k 0.0020; P(>=5,000x) 0.000020% (1 in 4,917,679)
- Books: 57,621,047 bytes compressed, 644,789,084 uncompressed; largest round 199,605 bytes
- Risk-limit failures: none

| Payout range | Probability | RTP contribution |
|---|---|---|
| 0x | 71.095218% | 0.0000% |
| [0x, 1x) | 21.221365% | 13.5679% |
| [1x, 2x) | 4.034030% | 4.1314% |
| [2x, 5x) | 0.573300% | 1.9691% |
| [5x, 10x) | 1.069523% | 7.8485% |
| [10x, 20x) | 1.221072% | 17.0170% |
| [20x, 50x) | 0.416323% | 11.3734% |
| [50x, 100x) | 0.157159% | 11.1046% |
| [100x, 250x) | 0.209902% | 28.3038% |
| [250x, 500x) | 0.001934% | 0.5553% |
| [500x, 1000x) | 0.000126% | 0.0850% |
| [1000x, 2500x) | 0.000024% | 0.0347% |
| [2500x, 5000x) | 0.000002% | 0.0067% |
| [5000x, 10000x) | 0.000000% | 0.0024% |
| [10000x, 25000x) | 0.000020% | 0.2000% |

Event types: finalWin (100,000), freeSpinEnd (10,100), freeSpinRetrigger (511), freeSpinTrigger (10,100), hexHourStart (10,100), meterCharge (38,131), reveal (233,200), setTotalWin (233,200), setWin (146,870), spellCast (138,439), stageUp (8,527), toadDrop (36,983), toadMultiply (25,476), toadToPond (11,505), tumbleBoard (316,991), updateFreeSpin (133,200), updateTumbleWin (285,264), winInfo (285,264), wincap (100)

## Mode `bribe`

- Lookup rows: 100,000 (100,000 with non-zero weight); total weight 1,125,899,906,792,458
- Unique payouts: 6,287; unique event sequences: 100,000
- Median payout 40.10x; mean/median 2.3990024937308916
- Smallest win 9.9x; largest single-outcome weight share 0.1805%
- CVaR(99.9%) 1,123.03x absolute, 11.23 per stake
- ETL40 0.0022, ETL10k 0.0020; P(>=5,000x) 0.002183% (1 in 45,816)
- Books: 391,801,924 bytes compressed, 4,459,833,421 uncompressed; largest round 247,609 bytes
- Risk-limit failures: none

| Payout range | Probability | RTP contribution |
|---|---|---|
| 0x | 0.000000% | 0.0000% |
| [5x, 10x) | 0.177377% | 0.0176% |
| [10x, 20x) | 13.646901% | 2.1621% |
| [20x, 50x) | 50.733106% | 17.3018% |
| [50x, 100x) | 6.203592% | 4.7227% |
| [100x, 250x) | 17.446640% | 28.4687% |
| [250x, 500x) | 10.582208% | 36.0427% |
| [500x, 1000x) | 1.192455% | 7.0201% |
| [1000x, 2500x) | 0.013704% | 0.1931% |
| [2500x, 5000x) | 0.001834% | 0.0580% |
| [5000x, 10000x) | 0.000183% | 0.0134% |
| [10000x, 25000x) | 0.002000% | 0.2000% |

Event types: finalWin (100,000), freeSpinEnd (100,000), freeSpinRetrigger (4,128), freeSpinTrigger (100,000), hexHourStart (100,000), meterCharge (364,575), reveal (1,357,742), setTotalWin (1,357,742), setWin (913,730), spellCast (1,257,742), stageUp (79,400), toadDrop (352,459), toadMultiply (242,459), toadToPond (109,998), tumbleBoard (2,284,307), updateFreeSpin (1,257,742), updateTumbleWin (2,007,638), winInfo (2,007,638), wincap (101)

## Mode `backfire`

- Lookup rows: 100,000 (100,000 with non-zero weight); total weight 1,125,899,906,793,643
- Unique payouts: 13,589; unique event sequences: 100,000
- Median payout 121.40x; mean/median 2.377265238862074
- Smallest win 8.9x; largest single-outcome weight share 0.0428%
- CVaR(99.9%) 3,131.53x absolute, 10.44 per stake
- ETL40 0.0000, ETL10k 0.0010; P(>=5,000x) 0.004097% (1 in 24,406)
- Books: 452,345,502 bytes compressed, 4,898,208,497 uncompressed; largest round 228,244 bytes
- Risk-limit failures: none

| Payout range | Probability | RTP contribution |
|---|---|---|
| 0x | 0.000000% | 0.0000% |
| [5x, 10x) | 0.037318% | 0.0011% |
| [10x, 20x) | 2.574947% | 0.1397% |
| [20x, 50x) | 12.715120% | 1.4907% |
| [50x, 100x) | 23.622879% | 5.9440% |
| [100x, 250x) | 29.774687% | 13.7394% |
| [250x, 500x) | 11.804878% | 14.3726% |
| [500x, 1000x) | 12.975743% | 30.9374% |
| [1000x, 2500x) | 6.394310% | 28.5301% |
| [2500x, 5000x) | 0.096022% | 0.9229% |
| [5000x, 10000x) | 0.001097% | 0.0222% |
| [10000x, 25000x) | 0.003000% | 0.1000% |

Event types: finalWin (100,000), freeSpinEnd (100,000), freeSpinRetrigger (7,048), freeSpinTrigger (100,000), hexHourStart (100,000), meterCharge (462,913), reveal (1,512,004), setTotalWin (1,512,004), setWin (929,860), spellCast (1,412,004), stageUp (126,309), toadDrop (395,881), toadMultiply (218,668), toadToPond (177,211), tumbleBoard (2,421,292), updateFreeSpin (1,412,004), updateTumbleWin (2,110,297), winInfo (2,110,297), wincap (204)

## Reproducibility

```json
{
  "game.yaml": "c6217c27e3c7b3d9df83051a0908e4f38838d6ab2baff87ee1321ebf772695cd",
  "reels.lock.json": "26ad2f7cfe43c68e6768f932ba000db68078495f4dfb8af2caad5fff9bed4776",
  "reels/BR0.csv": "b462629b3a8087b7b7029009ea36469b912011397b69a457507ffc2b3669923d",
  "reels/FB5.csv": "ab1a554b514e951501d6c01ba655a4da0910a2069aea616af60f450c3a5c6f03",
  "reels/FB6.csv": "13d8d3ba513c5660653317a98086d72dca4ca96e4f941ab93d46efc1d5ec6788",
  "reels/FB7.csv": "b1d4829722aa7571cbbfeb7067f2f0571ca12b4e94d772384289d65f9358ab34",
  "reels/FR5.csv": "17b62ed1a679a3ffa790a401435903bb599962c2a5fba9468f8a0a7712c79a61",
  "reels/FR6.csv": "a56ff9812e5ce1a9ee72bf10cb6322809e373369e11e322a957c58106c012e0f",
  "reels/FR7.csv": "d58b6f9dbe428457e9fef362838bd6ebf04ad5e44f71191e0ccb91d683725eeb",
  "reels/WCAP.csv": "1235bda68b6005f79a3e42406b6e468dd7176c8c7a0a50847b24d827aeecafde"
}
```
