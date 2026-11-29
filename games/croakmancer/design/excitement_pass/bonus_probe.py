"""Scratch GameHarness probe: natural (unweighted) Hex Hour value under candidate rule changes.

Runs the title's own math code (studio_math.testing.GameHarness) on the bribe `freegame` criteria (10 spins,
stage 0, same strips as a naturally triggered Hex Hour) with monkeypatched variants. Nothing in the repo is
modified. Usage: python bonus_probe.py <variant> <n_books>
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path("C:/Users/Garza/stake-slot-studio")
sys.path.insert(0, str(REPO / "packages/shared-math"))
from studio_math.testing import GameHarness  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
VARIANT, N = sys.argv[1], int(sys.argv[2])

h = GameHarness(REPO / "games/croakmancer")
GS = type(h.gamestate)
orig_start, orig_stage_up, orig_wheel = GS.start_hex_hour, GS.stage_up, GS.hex_wheel
orig_retrig, orig_end = GS.update_fs_retrigger_amt, GS.end_freespin

START = {"stage2": (2, 0), "stage2_h10": (2, 10), "stage3": (3, 0), "stage1_h5": (1, 5)}


def start_hex_hour(self):
    self._force_toad = False
    self._retrig = 0
    if VARIANT in START:
        st, hoard = START[VARIANT]
        from game_events import hex_hour_start_event  # noqa: PLC0415
        self.stage = st
        self.charges = self.thresholds[st]
        self.hoard = hoard
        hex_hour_start_event(self)
        return
    orig_start(self)


def stage_up(self, stage):
    orig_stage_up(self, stage)
    if VARIANT.startswith("stageup_toad") or VARIANT == "combo":
        self._force_toad = True


def hex_wheel(self):
    if getattr(self, "_force_toad", False):
        self._force_toad = False
        self.cast_spell("toadStorm", "hexWheel", self.mech_cfg("hex_wheel"))
        return
    orig_wheel(self)


def update_fs_retrigger_amt(self, *a, **k):
    orig_retrig(self, *a, **k)
    self._retrig = getattr(self, "_retrig", 0) + 1
    if VARIANT in ("retrig_ladder", "combo"):
        self.hoard += 5 * self._retrig


def end_freespin(self, *a, **k):
    self._final_hoard = self.hoard
    self._final_stage = self.stage
    return orig_end(self, *a, **k)


GS.start_hex_hour, GS.stage_up, GS.hex_wheel = start_hex_hour, stage_up, hex_wheel
if VARIANT.startswith("stageup_toad_c"):
    w = int(VARIANT.rsplit("c", 1)[1])
    hw = h.gamestate.mechanics["hex_wheel"]
    hw["spells"] = {"fireball": 22, "transmute": 22, "toadStorm": w, "dud": 56 - w}
    print("hex_wheel spells", hw["spells"], file=sys.stderr)
GS.update_fs_retrigger_amt, GS.end_freespin = update_fs_retrigger_amt, end_freespin

t0 = time.time()
rows = []
for i in range(N):
    b = h.play("bribe", 1 + i, "freegame")
    ev = b["events"]
    tm = [e for e in ev if e["type"] == "toadMultiply"]
    rows.append({
        "x": b["payoutMultiplier"] / 100,
        "stage": h.gamestate._final_stage,
        "hoard": h.gamestate._final_hoard,
        "retrig": h.gamestate._retrig,
        "toad_wins": len(tm),
        "spins": sum(1 for e in ev if e["type"] == "updateFreeSpin"),
    })
xs = sorted(r["x"] for r in rows)


def q(p):
    return xs[min(len(xs) - 1, int(p * len(xs)))]


n = len(rows)
res = {
    "variant": VARIANT, "books": n, "seconds": round(time.time() - t0, 1),
    "mean_x": sum(xs) / n,
    "quantiles_10_25_50_75_90_99": [q(p) for p in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)],
    "share_lt_20x": sum(x < 20 for x in xs) / n,
    "share_lt_120x": sum(x < 120 for x in xs) / n,
    "reach_1_2_3": [sum(r["stage"] >= s for r in rows) / n for s in (1, 2, 3)],
    "mean_end_hoard": sum(r["hoard"] for r in rows) / n,
    "retrigger_share": sum(r["retrig"] > 0 for r in rows) / n,
    "mean_toad_wins": sum(r["toad_wins"] for r in rows) / n,
    "share_no_toad_win": sum(r["toad_wins"] == 0 for r in rows) / n,
    "mean_spins": sum(r["spins"] for r in rows) / n,
}
(OUT / f"probe_{VARIANT}.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res))
