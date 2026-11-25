/* Croakmancer motion timeline: the single source of event frames (60 fps, f0 = first frame).
 * Scenes read their beats from here and the audio cue sheet (audio/cues.json) refers to the same
 * event names, so a sound can only move when its visual beat moves. Nothing here decides outcomes:
 * the result boards are fixed review fixtures standing in for a math-book round.
 * Skills: slot-game-animations, slot-game-sound-design. */
(function (root) {
  'use strict';
  const range = (n, f) => Array.from({ length: n }, (_, i) => f(i));
  const T = {
    fps: 60,
    // 960x540 review space (base_A.png scaled by 0.5).
    layout: { grid: { x: 288, y: 129, w: 384, h: 320, cell: 64 }, cast: { x: 426, y: 483, w: 108.5, h: 38 } },

    reelSpin: {
      N: 138,
      press: 0, buttonBottom: 3, buttonOvershoot: 7, buttonSettle: 10,   // tactile bounce
      reelStart: range(6, c => 4 + 3 * c),          // 50 ms start stagger
      liftPx: 10, liftFrames: 8,                     // anticipation: 10 px up over 133 ms, ease-out
      accelFrames: 8,                                // ease-in to max velocity
      spinLoop: [20, 114],                           // constant velocity (the only linear motion)
      reelStop: range(6, c => 54 + 12 * c),          // 200 ms stop stagger, impact frame of each reel
      overshootPx: 9, springFrames: 13,              // overshoot then damped spring back, 217 ms
      stretchY: 1.15, stretchX: 0.9,                 // at peak spin speed
      landSquash: 0.2,                               // symbol squash on lock, volume kept
      settle: 127,
    },

    hexbookTease: {
      N: 222,
      press: 0, buttonBottom: 3, buttonOvershoot: 7, buttonSettle: 10,
      reelStart: range(6, c => 4 + 3 * c),
      liftPx: 10, liftFrames: 8, accelFrames: 8,
      // Reels 0-1 stop normally; after 2 Hexbooks the remaining reels spin 1.6x longer (Beat 2).
      teaseFactor: 1.6,
      reelStop: [54, 66, 119, 136, 154, 171],
      books: [[0, 1], [1, 3], [3, 0], [5, 2]],       // [reel, row]; the 4th book triggers Hex Hour
      bookLand: [54, 66, 136, 171],
      teaseStart: 66,                                // 2 showing; 3 showing from 136 (one short)
      activeReel: [[66, 119, 2], [119, 136, 3], [136, 154, 4], [154, 171, 5]],
      zoom: 1.03, zoomIn: [66, 90], zoomOut: [174, 204],
      riser: [66, 171],
      heartbeats: [70, 96, 118, 137, 153, 168],      // accelerate toward the last reel
      hitStop: [171, 173],                           // 50 ms freeze on the trigger contact
      payoff: 174,                                   // slam, teeth snap, board shockwave
      teethSnap: [174, 182], teethClose: 178, shockwave: [174, 200], croak: 196,
      overshootPx: 9, springFrames: 13, stretchY: 1.15, stretchX: 0.9, landSquash: 0.2,
      next: 'hexHour',
      missDeflate: 171,                              // option {miss:true}: no 4th book
    },

    hexHour: {
      N: 180,
      windup: 25, fly: 30, collide: 66, hitStop: [66, 68], payoff: 69,
      flash: [69, 77], swoop: [69, 127], title: 104,
    },

    kingWin: {
      N: 132,
      line: [[0, 1], [1, 2], [2, 2], [3, 2], [4, 1]],  // [reel, row] of the five King symbols
      pop: [6, 14, 22, 30, 38],                       // sequential payline highlight, scale to 1.15
      popFrames: 8,
      hitStop: [42, 44], payoff: 45,                  // line complete: freeze, then burst
      count: [48, 102], tickEvery: 3,                 // rolling counter, pitch rises per tick
      final: 102, punch: [102, 114],
      sparkle: 108, release: [108, 120], croak: 112,
      winX: 12.5,
    },

    tierUpgrade: {
      N: 252,
      cuts: [0, 58, 116, 174, 235],                   // Big Hex, Mega Hex, Epic Hex, CROAKMANCER, hold
      hitStop: [[58, 60], [116, 118], [174, 176]],
      tierIn: [0, 61, 119, 177],                       // stinger and banner shake land here
      count: [6, 235], tickEvery: 4,
      final: 235,                                      // on a fanfare bar line (3 + 4 x 58)
      musicStart: 3, bpm: 3600 / 29,                   // 2 beats per tier: tier stingers fall on beats
      winX: 1250,
    },
  };
  T.tickFrames = (a, b, every, skip = []) => {
    const out = [];
    for (let f = a; f < b; f += every) if (!skip.some(([s, e]) => f >= s && f <= e)) out.push(f);
    return out;
  };
  // Derived events shared by scenes and the cue sheet.
  T.hexbookTease.spinLoopTease = [20, T.hexbookTease.reelStop[5]];
  T.kingWin.countTicks = T.tickFrames(T.kingWin.count[0], T.kingWin.count[1], T.kingWin.tickEvery);
  T.tierUpgrade.countTicks = T.tickFrames(T.tierUpgrade.count[0], T.tierUpgrade.count[1], T.tierUpgrade.tickEvery, T.tierUpgrade.hitStop);
  T.kingWin.gateBlocked = [0]; T.tierUpgrade.gateBlocked = [0];
  root.CitadelTimeline = T;
  if (typeof module !== 'undefined') module.exports = T;
})(globalThis);
