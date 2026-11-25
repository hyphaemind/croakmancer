(() => {
  'use strict';

  // Times below are normal-play, zero-based samples at 60 Hz. Rescale the whole
  // performance if the host supplies a different N; no scene retains frame state.
  const BASE = 'RBTRBSBHTRBTTBRSTHRBTBTRTRBHRB';
  const RESULT = 'TRBHRTBRTBHRRBTTRHBHRTRBTRHBBT';
  const STRIP = 'RBTHBRTBRTHST';
  const BRASS = '#dcb376', DUST = '#a78c67', VIOLET = '#c392de';
  const AMBER = '#ec9c59', MOSS = '#8eaa6e', TAU = 2 * Math.PI;
  const BOOK_A = 5, BOOK_B = 15;
  const RAIN = [8, 16, 19, 28], FLIP = [1, 6, 13, 21, 23, 28];
  const DIAL_X = 149.5, DIAL_Y = 294.5, FACE_R = 45, TICK_R = 51;
  // THE source of event frames (never edited here): button/reel beats for reelSpin
  // and hexbookTease come from timeline.js, loaded before this file in review.html
  // and injected onto `window` by the test harness in node.
  const TIMELINE = window.CitadelTimeline;

  const frame = (e, n) => e.N > 1 ? e.clamp(e.f / (e.N - 1)) * (n - 1) : 0;
  const unit = (e, t, start, end) => e.clamp((t - start) / (end - start));
  const out = (e, t, start, end) => e.ease(unit(e, t, start, end));
  const smooth = p => p * p * (3 - 2 * p);
  const mod = (n, m) => ((n % m) + m) % m;
  const cx = (g, i) => g.x + (i % 6 + .5) * g.cell;
  const cy = (g, i) => g.y + (Math.floor(i / 6) + .5) * g.cell;
  const sourceW = img => img.naturalWidth || img.width;
  const sourceH = img => img.naturalHeight || img.height;

  function fx(e, x, y, t, life, count, color, radius) {
    if (t >= 0 && t < life) e.particle(x, y, t / life, e.reduce ? Math.max(1, count >> 1) : count, color, radius);
  }

  function light(e, x, y, t, life, color, radius) {
    if (!e.reduce && t >= 0 && t < life) e.hit(x, y, t / life, color, radius);
  }

  function clip(c, x, y, w, h) {
    c.beginPath(); c.rect(x, y, w, h); c.clip();
  }

  // Opaque, alternating stone fills match the photographed cell geometry and
  // hide the baked symbol and shadow before the source-art symbol is moved.
  function plate(e, x, y, col, row) {
    const c = e.ctx, s = e.grid.cell;
    const warm = (col + row) & 1;
    const stone = c.createRadialGradient(x + s * .50, y + s * .30, 0,
      x + s * .46, y + s * .43, s * .78);
    stone.addColorStop(0, warm ? '#373a2f' : '#303d30');
    stone.addColorStop(.66, warm ? '#282c23' : '#222c23');
    stone.addColorStop(1, warm ? '#171c17' : '#17201a');
    c.fillStyle = stone; c.fillRect(x, y, s, s);
    c.fillStyle = '#a9885633'; c.fillRect(x + s - .65, y, .65, s);
    c.fillRect(x, y + s - .65, s, .65);
    c.fillStyle = '#0b110b'; c.fillRect(x + s - 1.25, y, .55, s);
    c.fillRect(x, y + s - 1.25, s, .55);
  }

  function cell(e, i) {
    const g = e.grid, col = i % 6, row = Math.floor(i / 6);
    plate(e, g.x + col * g.cell, g.y + row * g.cell, col, row);
  }

  function symbol(e, key, x, y, sx = 1, sy = 1, size = 1, turn = 0, snap = 0) {
    const img = e.art[key];
    if (!img) return;
    const sw = sourceW(img), sh = sourceH(img);
    const bound = (key === 'H' ? 55.5 : key === 'S' ? 52.5 : 49.5) * size;
    const fit = bound / Math.max(sw, sh), w = sw * fit, h = sh * fit;
    const c = e.ctx;
    c.save();
    c.translate(x, y);
    if (turn) c.rotate(turn);
    c.scale(sx, sy);
    c.shadowColor = '#040704b8'; c.shadowBlur = 4; c.shadowOffsetY = 3;
    if (snap > .01) {
      // Split the actual book artwork at its upper row of teeth. The upper
      // source strip lifts and snaps shut; no replacement teeth are drawn.
      const split = Math.round(sh * .12), seam = h * split / sh;
      c.drawImage(img, 0, split, sw, sh - split, -w / 2, -h / 2 + seam, w, h - seam);
      c.shadowBlur = 0; c.shadowOffsetY = 0;
      c.drawImage(img, 0, 0, sw, split, -w / 2, -h / 2 - snap, w, seam + .25);
    } else {
      e.draw(img, -w / 2, -h / 2, w, h);
    }
    c.restore();
  }

  function squash(e, t, depth = .30) {
    if (t < 0 || t >= 12) return 1;
    if (e.reduce) depth *= .2;
    if (t <= 3) return 1 - depth * (1 - e.ease(t / 3));
    return 1 + depth * .24 * Math.sin(Math.PI * (t - 3) / 9) * (12 - t) / 9;
  }

  // ---- Shared reel-spin mechanics (reelSpin + hexbookTease) -----------------
  // Every named beat below is read straight from timeline.js: reelStart/reelStop
  // stagger, lift/accel frame counts, overshoot/spring, peak stretch, button cue.

  const DECEL_FRAMES = 10, CRUISE_V = .4;    // internal tuning, not a timeline event

  // Tactile Cast-button press: crop the live art (sourceW/960 scaling, as
  // hexWheel does for its dial face) and redraw it scaled, three ease-out legs.
  function castScale(e, t, press, bottom, overshoot, settle) {
    if (t <= bottom) return 1 - .08 * e.ease(unit(e, t, press, bottom));
    if (t <= overshoot) return .92 + .12 * e.ease(unit(e, t, bottom, overshoot));
    if (t <= settle) return 1.04 - .04 * e.ease(unit(e, t, overshoot, settle));
    return 1;
  }

  function castButton(e, t, TL) {
    const img = e.art.base;
    if (!img || !TIMELINE.layout) return;
    const c = e.ctx, L = TIMELINE.layout.cast;
    const u = sourceW(img) / 960, v = sourceH(img) / 540;
    const scale = castScale(e, t, TL.press, TL.buttonBottom, TL.buttonOvershoot, TL.buttonSettle);
    const mx = L.x + L.w / 2, my = L.y + L.h / 2;
    c.save();
    c.translate(mx, my); c.scale(scale, scale); c.translate(-mx, -my);
    c.drawImage(img, L.x * u, L.y * v, L.w * u, L.h * v, L.x, L.y, L.w, L.h);
    c.restore();
    const dark = t >= TL.press && t <= TL.buttonSettle ? .22 * (1 - unit(e, t, TL.press, TL.buttonSettle)) : 0;
    if (dark > 0) { c.save(); c.fillStyle = '#000'; c.globalAlpha = dark; c.fillRect(L.x, L.y, L.w, L.h); c.restore(); }
  }

  // Damped follow-through spring: peaks at `amp` exactly on the stop frame
  // (dt=0), settles inside `frames` samples (217 ms at frames=13).
  function springPx(e, dt, amp, frames) {
    if (dt < 0 || dt >= frames || amp <= 0) return 0;
    const a = (e.reduce ? .35 : 1) * amp, decay = 1 - dt / frames;
    return a * decay * decay * Math.cos(1.5 * Math.PI * dt / frames);
  }

  // Per-column travel profile: lift (idle) -> ease-in accel -> constant-velocity
  // cruise (the only linear motion) -> ease-out decel, landing on an exact cell.
  function reelProfile(e, TL, col) {
    const S = TL.reelStart[col], P = TL.reelStop[col];
    const L = TL.liftFrames, A = TL.accelFrames, D = DECEL_FRAMES;
    const dur = P - S, cruiseFrames = Math.max(0, dur - L - A - D);
    const rawTotal = CRUISE_V * (A / 3 + cruiseFrames + D / 3);
    const distance = Math.max(1, Math.round(rawTotal));
    const V = rawTotal > 0 ? CRUISE_V * distance / rawTotal : CRUISE_V;
    return { S, P, L, A, D, cruiseFrames, distance, V };
  }

  function columnState(e, prof, t) {
    const { S, L, A, cruiseFrames, D, V, distance } = prof;
    const u = t - S, reduceK = e.reduce ? .4 : 1;
    let travel = 0, speed = 0, lift = 0;
    if (u < 0) {
      // idle: reel has not reached its staggered start yet
    } else if (u <= L) {
      lift = -prof._liftPx * reduceK * e.ease(u / L);
    } else if (u <= L + A) {
      const p2 = (u - L) / A;
      travel = V * A * p2 ** 3 / 3; speed = V * p2 * p2;
      lift = -prof._liftPx * reduceK * (1 - p2) ** 2;
    } else if (u <= L + A + cruiseFrames) {
      travel = V * A / 3 + V * (u - (L + A)); speed = V;
    } else if (u <= L + A + cruiseFrames + D) {
      const q = (u - (L + A + cruiseFrames)) / D;
      travel = V * A / 3 + V * cruiseFrames + V * D * (1 - (1 - q) ** 3) / 3;
      speed = V * (1 - q) ** 2;
    } else {
      travel = distance; speed = 0;
    }
    return { travel, speed, lift };
  }

  // Peak stretch is exactly stretchY/stretchX at max velocity, never more.
  function stretchFor(e, TL, V, speed) {
    const frac = V > 0 ? Math.min(1, speed / V) : 0, k = e.reduce ? .4 : 1;
    return { sy: 1 + (TL.stretchY - 1) * frac * k, sx: 1 - (1 - TL.stretchX) * frac * k };
  }

  // One landed (non-book) cell: squash on impact, positional overshoot/spring,
  // small dust puff. `dt` is samples since this column's own reelStop.
  function landedSymbol(e, TL, i, dt, key) {
    const g = e.grid, x = cx(g, i), y = cy(g, i);
    cell(e, i);
    const sy = squash(e, dt, TL.landSquash);
    const yOver = springPx(e, dt, TL.overshootPx, TL.springFrames);
    symbol(e, key, x, y + yOver + (1 - sy) * 18, 1 / sy, sy);
    fx(e, x, y + 18 + yOver, dt, 10, 4, DUST, 18);
  }

  // Renders one reel column for either scene: scrolling strip pre-stop,
  // squash+overshoot landed symbols post-stop. `bookRow` (hexbookTease only)
  // swaps one cell's landed render for a falling/snapping Hexbook.
  function renderColumn(e, TL, col, t, keyFor, bookRow) {
    const g = e.grid, c = e.ctx, s = g.cell;
    const lane = g.x + col * s, x = lane + s / 2;
    const prof = reelProfile(e, TL, col);
    prof._liftPx = TL.liftPx;
    c.save(); clip(c, lane, g.y, s, g.h);
    for (let row = 0; row < 5; row++) plate(e, lane, g.y + row * s, col, row);
    if (t >= prof.P) {
      for (let row = 0; row < 5; row++) {
        const i = row * 6 + col;
        if (bookRow && bookRow.row === row) { bookRow.render(i); continue; }
        landedSymbol(e, TL, i, t - prof.P - row * 2, keyFor(i));
      }
    } else {
      const st = columnState(e, prof, t);
      const { sy: stretchY, sx: stretchX } = stretchFor(e, TL, prof.V, st.speed);
      const frac = prof.V > 0 ? Math.min(1, st.speed / prof.V) : 0;
      const step = Math.floor(st.travel), offset = (st.travel - step) * s + st.lift;
      if (!e.reduce && frac > .25) {
        c.save(); c.globalAlpha = Math.min(.5, frac * .6);
        for (let k = 0; k < 3; k++) {
          const lx = lane + s * (.22 + .28 * k), streak = c.createLinearGradient(0, g.y, 0, g.y + g.h);
          streak.addColorStop(0, '#fff3c600'); streak.addColorStop(.5, '#fff3c6'); streak.addColorStop(1, '#fff3c600');
          c.fillStyle = streak; c.fillRect(lx, g.y, 1.4, g.h);
        }
        c.restore();
      }
      for (let row = -1; row <= 5; row++) {
        const idx = row - step, end = idx + prof.distance;
        const key = idx >= 0 && idx < 5 ? BASE[idx * 6 + col]
          : end >= 0 && end < 5 ? keyFor(end * 6 + col) : STRIP[mod(idx * 3 + col * 5, STRIP.length)];
        const y = g.y + (row + .5) * s + offset;
        if (!e.reduce && frac > .25) {
          c.save();
          c.globalAlpha = .16; symbol(e, key, x, y - st.speed * 6, stretchX, stretchY);
          c.globalAlpha = .32; symbol(e, key, x, y - st.speed * 3, stretchX, stretchY);
          c.restore();
        }
        symbol(e, key, x, y, stretchX, stretchY);
      }
    }
    c.restore();
  }

  function reelSpin(e) {
    const TL = TIMELINE.reelSpin, t = frame(e, TL.N);
    if (t <= TL.buttonSettle) castButton(e, t, TL);
    for (let col = 0; col < 6; col++) renderColumn(e, TL, col, t, i => RESULT[i], null);
  }

  // Hexbook falling into its cell pre-contact, and resting-glow once landed
  // (the first three books: no hit-stop, no payoff, just land + rattle).
  function normalBookRender(e, i, te, stopF) {
    const g = e.grid;
    book(e, i, te - stopF, 2);
    light(e, cx(g, i), cy(g, i), te - stopF - 2, 10, VIOLET, 36);
    fx(e, cx(g, i), cy(g, i) + 19, te - stopF - 2, 16, 10, VIOLET, 50);
  }

  // The 4th (trigger) Hexbook: contact at reelStop[5], 3-frame hit-stop, then
  // payoff slam + explicit teeth-close snap peaking exactly at teethClose.
  function finalBookRender(e, TL, i, te) {
    const g = e.grid, x = cx(g, i), y = cy(g, i);
    const stop = TL.reelStop[5];
    cell(e, i);
    if (te < stop) { book(e, i, te - stop, 3); return; }
    if (te < TL.payoff) {
      const sy = squash(e, 0, TL.landSquash);
      symbol(e, 'S', x, y + (1 - sy) * 18, 1 / sy, sy, .85);
      return;
    }
    const dtP = te - TL.payoff;
    const sy = squash(e, dtP, e.reduce ? .18 : .45);
    const snap = te <= TL.teethSnap[1] && !e.reduce
      ? 2.8 * Math.sin(Math.PI * unit(e, te, TL.payoff, TL.teethSnap[1])) : 0;
    symbol(e, 'S', x, y + (1 - sy) * 18, 1 / sy, sy, .9, 0, Math.max(0, snap));
    fx(e, x, y + 19, dtP, 24, e.reduce ? 10 : 22, VIOLET, 110);
  }

  function hexbookTease(e) {
    const TL = TIMELINE.hexbookTease, g = e.grid, c = e.ctx;
    const miss = !!e.miss, raw = frame(e, TL.N);
    // Hit-stop freezes every time-driven visual on the contact pose for 3
    // identical frames; a miss has no trigger contact, so no freeze either.
    const te = !miss && raw > TL.hitStop[0] && raw <= TL.hitStop[1] ? TL.hitStop[0] : raw;

    const bookCells = TL.books.map(([col, row]) => row * 6 + col);
    const lastBook = TL.books[TL.books.length - 1];
    const resultKey = i => {
      const bi = bookCells.indexOf(i);
      return bi === -1 || (bi === bookCells.length - 1 && miss) ? RESULT[i] : 'S';
    };

    if (raw <= TL.buttonSettle) castButton(e, raw, TL);

    // Tension builds continuously across the riser window, released at the
    // payoff (or, on a miss, at the deflate point instead).
    const riserP = e.reduce ? 0 : smooth(unit(e, te, TL.riser[0], TL.riser[1]));
    const releaseP = miss ? smooth(unit(e, te, TL.missDeflate, TL.missDeflate + 40))
      : smooth(unit(e, te, TL.payoff, TL.payoff + 30));
    const pressure = riserP * (1 - releaseP);
    let heartbeatPulse = 0;
    if (!e.reduce) for (const hb of TL.heartbeats) {
      if (te <= hb - 7 || te >= hb + 7) continue;
      heartbeatPulse = Math.max(heartbeatPulse, Math.sin(Math.PI * unit(e, te, hb - 7, hb + 7)) ** 2);
    }

    let zoom = 1;
    if (!e.reduce) {
      if (te < TL.zoomIn[0]) zoom = 1;
      else if (te < TL.zoomIn[1]) zoom = 1 + (TL.zoom - 1) * e.ease(unit(e, te, TL.zoomIn[0], TL.zoomIn[1]));
      else if (!miss && te < TL.zoomOut[0]) zoom = TL.zoom;
      else if (!miss && te < TL.zoomOut[1]) zoom = TL.zoom - (TL.zoom - 1) * e.ease(unit(e, te, TL.zoomOut[0], TL.zoomOut[1]));
      else if (miss && te < TL.missDeflate + 30) zoom = TL.zoom - (TL.zoom - 1) * e.ease(unit(e, te, TL.missDeflate, TL.missDeflate + 30));
      else zoom = 1;
    }
    const [dx, dy] = miss ? [0, 0] : shake(e, te, TL.payoff, 16, 6);

    c.save();
    if (e.art.base && (zoom !== 1 || dx || dy)) {
      c.translate(480 + dx, 270 + dy); c.scale(zoom, zoom); c.translate(-480, -270);
      e.draw(e.art.base, 0, 0, 960, 540);
    }
    if (pressure > 0) {
      c.fillStyle = '#0b0812'; c.globalAlpha = pressure * (.4 + heartbeatPulse * .15);
      c.fillRect(-48, -27, 1056, 594); c.globalAlpha = 1;
    }

    // Spotlight/glow pulse on whichever reel is currently the tense one.
    const activeCol = TL.activeReel.find(([a, b]) => te >= a && te < b);
    if (activeCol && !e.reduce) {
      const lane = g.x + activeCol[2] * g.cell;
      const glow = c.createLinearGradient(lane, 0, lane + g.cell, 0);
      glow.addColorStop(0, 'rgba(230,190,255,0)');
      glow.addColorStop(.5, `rgba(230,190,255,${.12 + heartbeatPulse * .12})`);
      glow.addColorStop(1, 'rgba(230,190,255,0)');
      c.fillStyle = glow; c.fillRect(lane, g.y - 10, g.cell, g.h + 20);
    }

    for (let col = 0; col < 6; col++) {
      const entry = TL.books.find(([bc]) => bc === col);
      const isFinal = entry && entry[0] === lastBook[0] && entry[1] === lastBook[1];
      const bookRow = entry && !(isFinal && miss)
        ? { row: entry[1], render: isFinal ? i => finalBookRender(e, TL, i, te) : i => normalBookRender(e, i, te, TL.reelStop[col]) }
        : null;
      renderColumn(e, TL, col, te, resultKey, bookRow);
    }

    // Persistent glow under every landed book until N (fading/drooping on a miss).
    for (let bi = 0; bi < TL.bookLand.length; bi++) {
      if (bi === bookCells.length - 1 && miss) continue;
      if (te < TL.bookLand[bi] || e.reduce) continue;
      const x = cx(g, bookCells[bi]), y = cy(g, bookCells[bi]);
      const alpha = miss && bi < 3 ? .5 * (1 - smooth(unit(e, te, TL.missDeflate, TL.missDeflate + 50))) : .5;
      if (alpha <= 0) continue;
      const r = 40 + 10 * heartbeatPulse;
      const aura = c.createRadialGradient(x, y, 8, x, y, r);
      aura.addColorStop(0, `rgba(200,140,255,${alpha})`); aura.addColorStop(1, 'rgba(200,140,255,0)');
      c.fillStyle = aura; c.fillRect(x - r, y - r, r * 2, r * 2);
    }

    // Board-wide violet shockwave off the trigger contact.
    const q = unit(e, te, TL.shockwave[0], TL.shockwave[1]);
    if (!miss && q > 0 && q < 1) {
      const finalCell = bookCells[bookCells.length - 1];
      c.save(); clip(c, g.x, g.y, g.w, g.h);
      for (let k = 0; k < 2; k++) {
        const r = (q - k * .15) * 460; if (r <= 0) continue;
        c.globalAlpha = (1 - q) * (k ? .45 : .8); c.strokeStyle = k ? '#b98cff' : '#efd9ff';
        c.lineWidth = 10 * (1 - q) + 2;
        c.beginPath(); c.arc(cx(g, finalCell), cy(g, finalCell), e.reduce ? r * .3 : r, 0, TAU); c.stroke();
      }
      c.restore();
    }
    if (!miss) light(e, cx(g, bookCells[bookCells.length - 1]), cy(g, bookCells[bookCells.length - 1]), te - TL.payoff, 16, VIOLET, 70);
    c.restore();
  }

  function symbolLand(e) {
    const t = frame(e, 15), g = e.grid;
    // Three contacts, separated by two samples. Width is the inverse of height.
    for (let j = 0; j < 3; j++) {
      const i = 13 + j, x = cx(g, i), y = cy(g, i), dt = t - (2 + j * 2);
      cell(e, i);
      const fall = dt < 0 ? (e.reduce ? 2 : 8) * (1 - out(e, dt, -6, 0)) : 0;
      const sy = squash(e, dt);
      symbol(e, BASE[i], x, y - fall + (1 - sy) * 18, 1 / sy, sy, .88);
      fx(e, x, y + 18, dt, 8, 7, DUST, 22);
    }
  }

  function book(e, i, dt, hold = 2) {
    const g = e.grid, x = cx(g, i), y = cy(g, i);
    cell(e, i);
    if (dt < -15) return;
    const p = unit(e, dt, -15, 0), travel = 1 - p * p;
    const posed = dt <= 0 ? dt : Math.max(0, dt - hold);
    const sy = squash(e, posed);
    const snap = e.reduce ? 0 : 2.8 * Math.sin(Math.PI * unit(e, posed, 4, 12));
    const turn = e.reduce ? 0 : -.31 * travel + Math.sin(posed * .52) * .07 * (1 - unit(e, posed, 0, 17)) * p;
    symbol(e, 'S', x, y - (e.reduce ? 5 : 50) * travel + 19 * (1 - sy),
      1 / sy, sy, .75 + .23 * p, turn, snap);
    fx(e, x, y + 19, dt - hold, 19, 15, VIOLET, 29);
  }

  function hexbookLand(e) {
    const t = frame(e, 42), g = e.grid;
    book(e, BOOK_B, t - 15, 3);
    light(e, cx(g, BOOK_B), cy(g, BOOK_B), t - 15, 10, VIOLET, 38);
  }

  function scatter(e) {
    // 0-24 normal | 25-50 tension: board darkens, 5% camera push, heartbeat at 29 and 37,
    // first book glows and shakes | 50 trigger book slams (4-frame hit-stop), 54 magic shockwave
    // ripples across the board with a 6 px shake | 96-137 release.
    const t = frame(e, 138), g = e.grid, c = e.ctx;
    const trigger = t - 50;
    const pressure = smooth(unit(e, t, 25, 50)) * (1 - smooth(unit(e, t, 96, 137)));
    const beat = (a, b) => Math.sin(Math.PI * unit(e, t, a, b)) ** 2;
    const pulse = e.reduce ? 0 : .35 * beat(29, 37) + .42 * beat(37, 47) + .3 * beat(60, 70) + .3 * beat(76, 86);
    const zoom = e.reduce ? 1 : 1 + .05 * pressure + .006 * pulse;
    const [dx, dy] = shake(e, t, 54, 16, 6);
    c.save();
    if (e.art.base && (zoom !== 1 || dx || dy)) {
      c.translate(480 + dx, 270 + dy); c.scale(zoom, zoom); c.translate(-480, -270);
      e.draw(e.art.base, 0, 0, 960, 540);
    }
    if (pressure > 0) {
      c.fillStyle = '#0b0812';
      c.globalAlpha = pressure * (.42 + pulse * .2);
      c.fillRect(-48, -27, 1056, 594); c.globalAlpha = 1;
    }
    // Glow auras behind each landed book, beating with the heart.
    for (const [i, at] of [[BOOK_A, 19], [BOOK_B, 50]]) {
      if (t < at || e.reduce) continue;
      const x = cx(g, i), y = cy(g, i), r = 40 + 14 * pulse;
      const aura = c.createRadialGradient(x, y, 8, x, y, r);
      aura.addColorStop(0, `rgba(200,140,255,${.55 * pressure + .2})`); aura.addColorStop(1, 'rgba(200,140,255,0)');
      c.fillStyle = aura; c.fillRect(x - r, y - r, r * 2, r * 2);
    }
    // Books rattle while the remaining reels slow.
    const rattle = e.reduce ? 0 : 2.2 * pressure * Math.sin(t * 2.1);
    c.save(); c.translate(rattle, 0); book(e, BOOK_A, t - 19); c.restore();
    book(e, BOOK_B, trigger, 4);
    // Magic shockwave across the whole board after the slam.
    const q = unit(e, t, 54, 80);
    if (q > 0 && q < 1) {
      c.save(); c.beginPath(); c.rect(g.x, g.y, g.w, g.h); c.clip();
      for (let k = 0; k < 2; k++) {
        const r = (q - k * .15) * 460; if (r <= 0) continue;
        c.globalAlpha = (1 - q) * (k ? .45 : .8); c.strokeStyle = k ? '#b98cff' : '#efd9ff'; c.lineWidth = 10 * (1 - q) + 2;
        c.beginPath(); c.arc(cx(g, BOOK_B), cy(g, BOOK_B), e.reduce ? r * .3 : r, 0, TAU); c.stroke();
      }
      c.restore();
    }
    light(e, cx(g, BOOK_A), cy(g, BOOK_A), t - 19, 9, VIOLET, 34);
    light(e, cx(g, BOOK_B), cy(g, BOOK_B), trigger, 13, VIOLET, 60);
    fx(e, cx(g, BOOK_B), cy(g, BOOK_B), trigger - 4, 26, 24, VIOLET, 120);
    fx(e, cx(g, BOOK_A), cy(g, BOOK_A), trigger - 4, 25, 12, BRASS, 38);
    c.restore();
  }

  function wheelAngle(e, t) {
    const chosen = TAU * 2 + TAU / 12 * 3;
    if (t < 16) return -.12 * Math.sin(Math.PI * unit(e, t, 0, 16));
    if (t < 106) return (chosen + .22) * smooth(unit(e, t, 16, 106));
    return chosen + .22 * (1 - out(e, t, 106, 119)) * Math.cos((t - 106) * .38);
  }

  function hexWheel(e) {
    // 0-15 wind back | 16-105 spin (smoothstep: fast middle, ticks slow toward the end) |
    // 106-119 overshoot and click back (damped) | 119-123 hit-stop pop | 120-143 chosen spell bursts out.
    const t = frame(e, 144), c = e.ctx, img = e.art.base;
    const a = wheelAngle(e, t), speed = Math.abs(wheelAngle(e, t + 1) - a);
    const pop = t >= 119 && !e.reduce ? 1 + .16 * Math.sin(Math.PI * unit(e, t, 119, 127)) * (1 - unit(e, t, 119, 131)) : 1;
    const face = (angle, alpha) => {
      const u = sourceW(img) / 960, v = sourceH(img) / 540;
      c.save(); c.globalAlpha = alpha; c.translate(DIAL_X, DIAL_Y); c.scale(pop, pop);
      c.beginPath(); c.arc(0, 0, FACE_R, 0, TAU); c.clip(); c.rotate(angle);
      c.drawImage(img, (DIAL_X - FACE_R) * u, (DIAL_Y - FACE_R) * v,
        FACE_R * 2 * u, FACE_R * 2 * v, -FACE_R, -FACE_R, FACE_R * 2, FACE_R * 2);
      c.restore();
    };
    if (img && !e.reduce) {
      face(a, 1);
      if (speed > .04) for (let k = 1; k <= 3; k++) face(a - speed * k * .55, .28 / k);
      if (speed > .08) {
        // Rotational smear: bright arcs sweeping with the spin.
        c.save(); c.translate(DIAL_X, DIAL_Y); c.globalAlpha = Math.min(.7, speed * 2.2);
        c.strokeStyle = '#ffe3a0'; c.lineWidth = 2.5; c.lineCap = 'round';
        for (let k = 0; k < 3; k++) { c.beginPath(); c.arc(0, 0, FACE_R * (.45 + .2 * k), a + k * 2.1, a + k * 2.1 + Math.min(2.4, speed * 9)); c.stroke(); }
        c.restore();
      }
    }
    c.save(); c.translate(DIAL_X, DIAL_Y);
    const tick = Math.round(a * 72 / TAU);
    if (t >= 12 && t < 120 && !e.reduce) {
      c.rotate(tick * TAU / 72);
      c.strokeStyle = '#ffd98a'; c.lineWidth = 3;
      c.beginPath(); c.moveTo(0, -TICK_R + 6); c.lineTo(0, -TICK_R - 3); c.stroke();
      // Each indexed contact throws a small spark once the wheel slows enough to hear it.
      if (speed < .09 && speed > .004) { c.fillStyle = '#fff2c4'; c.fillRect(-2, -TICK_R - 7, 4, 4); }
    }
    c.restore();
    // Tension: a warm glow tightens around the wheel as it slows.
    const tension = unit(e, t, 70, 118) * (1 - unit(e, t, 118, 126));
    if (tension > 0 && !e.reduce) {
      const g = c.createRadialGradient(DIAL_X, DIAL_Y, FACE_R * .8, DIAL_X, DIAL_Y, FACE_R * 1.9);
      g.addColorStop(0, `rgba(255,200,110,${.35 * tension})`); g.addColorStop(1, 'rgba(255,200,110,0)');
      c.fillStyle = g; c.fillRect(DIAL_X - 90, DIAL_Y - 90, 180, 180);
    }
    if (t >= 119) {
      const dt = t - 119, p = out(e, t, 120, 136);
      // Rays and a ring off the dial, then the chosen spell flies out and grows (overshoot to 1.25, settle 1).
      if (!e.reduce) {
        c.save(); c.translate(DIAL_X, DIAL_Y); c.globalAlpha = .55 * (1 - unit(e, t, 119, 143));
        c.fillStyle = '#ffd98a';
        for (let k = 0; k < 12; k++) { c.rotate(TAU / 12); c.beginPath(); c.moveTo(-5, FACE_R); c.lineTo(5, FACE_R); c.lineTo(0, FACE_R + 30 + 70 * p); c.fill(); }
        c.restore();
        const q = unit(e, t, 119, 137);
        if (q < 1) { c.save(); c.globalAlpha = 1 - q; c.strokeStyle = '#fff1c8'; c.lineWidth = 6 * (1 - q) + 1; c.beginPath(); c.arc(DIAL_X, DIAL_Y, FACE_R + q * 110, 0, TAU); c.stroke(); c.restore(); }
      }
      const fly = e.reduce ? 1 : p, over = e.reduce ? 1 : 1 + .25 * Math.sin(Math.PI * unit(e, t, 124, 136)) * (1 - unit(e, t, 130, 143));
      const sx = DIAL_X + 92 * fly, sy = DIAL_Y - 70 * fly;
      orb(c, sx, sy, (9 + 17 * fly) * over, dt < 3 && !e.reduce ? 1.9 : 1, -.6, t * .7);
      fx(e, DIAL_X, DIAL_Y, dt, 22, 22, BRASS, 95);
      c.save(); c.globalAlpha = out(e, t, 121, 129);
      const lw = 104 * over;
      c.fillStyle = '#191b15'; c.strokeStyle = '#d6a45c'; c.lineWidth = 1.5;
      c.fillRect(DIAL_X - lw / 2, DIAL_Y + 72, lw, 30); c.strokeRect(DIAL_X - lw / 2, DIAL_Y + 72, lw, 30);
      c.fillStyle = '#ffe2a8'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.font = `${Math.round(16 * over)}px Georgia, serif`; c.fillText('Fireball', DIAL_X, DIAL_Y + 87);
      c.restore();
      light(e, DIAL_X, DIAL_Y, dt, 14, BRASS, 70);
    }
  }

  // Shared camera shake: decays fast, never runs under reduced motion.
  function shake(e, t, start, life, amp) {
    if (e.reduce || t < start || t >= start + life) return [0, 0];
    const k = 1 - (t - start) / life, a = amp * k * k;
    return [a * Math.sin((t - start) * 2.7), a * Math.cos((t - start) * 3.9)];
  }

  function rebase(e, dx, dy, zoom = 1) {
    const c = e.ctx;
    if (!e.art.base || (!dx && !dy && zoom === 1)) return;
    c.save(); c.translate(480 + dx, 270 + dy); c.scale(zoom * 1.02, zoom * 1.02); c.translate(-480, -270);
    e.draw(e.art.base, 0, 0, 960, 540); c.restore();
  }

  function orb(c, x, y, r, stretch, angle, heat) {
    // Fireball: hot core, orange body, dark-red rim, licking tongues; stretch = smear.
    c.save(); c.translate(x, y); c.rotate(angle); c.scale(stretch, 1 / Math.sqrt(stretch));
    const glow = c.createRadialGradient(0, 0, 0, 0, 0, r * 2.2);
    glow.addColorStop(0, '#ffb45ccc'); glow.addColorStop(.5, '#ff6a2a44'); glow.addColorStop(1, '#ff4a1a00');
    c.fillStyle = glow; c.beginPath(); c.arc(0, 0, r * 2.2, 0, TAU); c.fill();
    for (let i = 0; i < 7; i++) {
      const a = i * TAU / 7 + heat * .9, l = r * (1.15 + .35 * Math.sin(heat * 2.3 + i * 1.7));
      c.fillStyle = i & 1 ? '#ff7a2ee0' : '#ffb347e0';
      c.beginPath(); c.moveTo(Math.cos(a - .4) * r * .7, Math.sin(a - .4) * r * .7);
      c.quadraticCurveTo(Math.cos(a) * l * 1.2, Math.sin(a) * l * 1.2, Math.cos(a + .4) * r * .7, Math.sin(a + .4) * r * .7); c.fill();
    }
    const body = c.createRadialGradient(-r * .25, -r * .25, r * .1, 0, 0, r);
    body.addColorStop(0, '#fff6d0'); body.addColorStop(.35, '#ffcf6a'); body.addColorStop(.75, '#f2702c'); body.addColorStop(1, '#a8301c');
    c.fillStyle = body; c.beginPath(); c.arc(0, 0, r, 0, TAU); c.fill();
    c.restore();
  }

  const LOW = 'RBT';
  function fireball(e) {
    // 0-20 charge (inhale, pull back 14-20) | 21-22 smear launch | 23-30 flight |
    // 31-33 hit-stop | 34 impact: flash, 3 rings, shake, embers, light | 36-55 lows burn | 56-77 refill tumble.
    const t = frame(e, 78), g = e.grid, c = e.ctx;
    const ox = g.x + g.w * .5, oy = g.y - 34, tx = g.x + g.w * .5, ty = g.y + g.h * .5;
    const hit = 31, boom = 34;
    const [dx, dy] = shake(e, t, boom, 22, 10);
    rebase(e, dx, dy);
    c.save(); c.translate(dx, dy);
    // Board: lows char and crumble after impact, gaps refill from above (clipped to the reels).
    c.save(); clip(c, g.x, g.y, g.w, g.h);
    for (let i = 0; i < 30; i++) {
      const k = BASE[i], x = cx(g, i), y = cy(g, i), low = LOW.includes(k);
      const burn = low ? unit(e, t, 36 + (i % 6), 52 + (i % 6)) : 0;
      const refill = low ? t - (58 + (i % 6) * 2 + Math.floor(i / 6)) : -1;
      if (t < boom) continue;
      cell(e, i);
      if (refill >= -10 && low) {
        const fall = refill < 0 ? 70 * (1 - out(e, refill, -10, 0)) : 0, sy = squash(e, refill, .3);
        symbol(e, RESULT[i], x, y - fall + 18 * (1 - sy), 1 / sy, sy);
        fx(e, x, y + 18, refill, 9, 3, DUST, 18);
      } else if (burn < 1) {
        const sc = 1 - .65 * burn;
        c.save(); c.globalAlpha = 1 - burn;
        symbol(e, k, x, y + 10 * burn, sc, sc * (1 - .3 * burn));
        if (low && burn > 0) { c.globalCompositeOperation = 'source-atop'; c.fillStyle = `rgba(40,12,4,${.75 * burn})`; c.fillRect(x - 32, y - 32, 64, 64); }
        c.restore();
        if (low && burn > 0 && burn < 1) { c.fillStyle = `rgba(255,140,60,${.6 * (1 - burn)})`; c.fillRect(x - 18, y + 14, 36, 3); }
      }
    }
    c.restore();
    if (t < hit) {
      const charge = out(e, t, 0, 20), back = e.reduce ? 0 : 10 * Math.sin(Math.PI * unit(e, t, 14, 21));
      const flight = unit(e, t, 21, hit), f2 = flight * flight * (3 - 2 * flight);
      const x = ox + (tx - ox) * f2, y = oy - back + (ty - oy) * f2;
      const r = (e.reduce ? 18 : 10 + 34 * charge) * (1 - .25 * flight);
      const smear = t >= 21 && t < 25 && !e.reduce ? 2.4 - (t - 21) * .35 : 1 + .4 * flight;
      if (t < 21 && !e.reduce) for (let i = 0; i < 10; i++) {
        const a = i * TAU / 10 + t * .21, d = 90 * (1 - charge) + 20 + 25 * ((i * 37 + t * 7) % 10) / 10;
        c.fillStyle = '#ffb45c'; c.fillRect(ox + Math.cos(a) * d, oy + Math.sin(a) * d * .6 - back, 3, 3);
      }
      if (flight > 0 && !e.reduce) {
        const tail = c.createLinearGradient(ox, oy, x, y);
        tail.addColorStop(0, '#ff6a2a00'); tail.addColorStop(1, '#ffb45caa');
        c.strokeStyle = tail; c.lineWidth = r * 1.4; c.lineCap = 'round';
        c.beginPath(); c.moveTo(ox + (x - ox) * .35, oy + (y - oy) * .35); c.lineTo(x, y); c.stroke();
      }
      orb(c, x, y, r, smear, Math.PI / 2, t * .7);
    } else if (t < boom) {
      // Hit-stop: three identical frames, the orb squashed flat on the board.
      orb(c, tx, ty, 34, .62, Math.PI / 2, hit * .7);
    } else {
      const p = unit(e, t, boom, boom + 26);
      if (!e.reduce && t < boom + 7) { c.save(); c.globalAlpha = .55 * (1 - (t - boom) / 7); c.fillStyle = '#fff1c8'; c.fillRect(-20, -20, 1000, 580); c.restore(); }
      const burst = c.createRadialGradient(tx, ty, 0, tx, ty, 320 * e.ease(p));
      burst.addColorStop(0, `rgba(255,214,140,${.75 * (1 - p)})`); burst.addColorStop(.45, `rgba(255,110,40,${.45 * (1 - p)})`); burst.addColorStop(1, 'rgba(255,80,20,0)');
      c.fillStyle = burst; c.fillRect(tx - 330, ty - 330, 660, 660);
      for (let k = 0; k < 3; k++) {
        const q = unit(e, t, boom + k * 4, boom + 22 + k * 4);
        if (q <= 0 || q >= 1) continue;
        c.save(); c.globalAlpha = (1 - q) * .85; c.strokeStyle = k ? '#ffd38a' : '#fff4d6'; c.lineWidth = 9 * (1 - q) + 1;
        c.beginPath(); c.ellipse(tx, ty, 30 + q * (e.reduce ? 80 : 300), 20 + q * (e.reduce ? 50 : 190), 0, 0, TAU); c.stroke(); c.restore();
      }
      fx(e, tx, ty, t - boom, 34, 40, AMBER, 230);
      fx(e, tx, ty, t - boom - 3, 30, 14, '#ffe2a0', 160);
      fx(e, tx, ty + 30, t - boom - 8, 34, 10, DUST, 120);
      light(e, tx, ty, t - boom, 16, AMBER, 78);
    }
    c.restore();
  }

  const PLATES = ['5x', '2x', '25x', '10x'];
  function toadStorm(e) {
    // Per toad j (start 32 + 9j): 24-frame plummet with 20% pre-impact stretch, splat squash 36%
    // (overshoot, settled in 12), then its plate spins up (8 frames, 2.5 turns) and slams (3-frame hold).
    // Stand-in: the Hex Toad symbol (T) is not painted yet, so the crest frog plays the toad.
    const t = frame(e, 96), g = e.grid, c = e.ctx, toad = e.art.toad ? 'toad' : 'crest';
    for (let j = 0; j < RAIN.length; j++) {
      const i = RAIN[j], x = cx(g, i), y = cy(g, i), dt = t - (32 + j * 9);
      if (dt < -24) continue;
      const p = unit(e, dt, -24, 0), fall = 1 - p ** 2;
      const sy = dt < 0 ? 1 + (e.reduce ? .03 : .20) * p : squash(e, dt, .36);
      if (dt >= 0) {
        cell(e, i);
        if (dt < 26) {
          const splat = out(e, dt, 0, 26);
          c.save(); c.globalAlpha = (1 - splat) * .69; c.fillStyle = '#72895b';
          c.beginPath(); c.ellipse(x, y + 19, 11 + splat * (e.reduce ? 7 : 21), 3 + splat * 5, 0, 0, TAU);
          c.ellipse(x - 13 - splat * 9, y + 16, 4, 2, -.48, 0, TAU);
          c.ellipse(x + 11 + splat * 10, y + 21, 5, 2, .44, 0, TAU);
          c.fill(); c.restore();
        }
      }
      symbol(e, toad, x + (e.reduce ? 0 : (j % 2 ? -1 : 1) * 22 * fall),
        y - (e.reduce ? 5 : 131 + j * 8) * fall + (1 - sy) * 17,
        1 / sy, sy, .78, e.reduce ? 0 : (j % 2 ? -.45 : .45) * fall);
      fx(e, x, y + 18, dt, 23, 16, MOSS, 30);
      // Multiplier plate: spins in above the toad, overshoots its seat, slams down.
      const pt = dt - 6;
      if (pt >= 0) {
        const spin = e.reduce ? 1 : Math.cos(Math.min(1, pt / 8) * Math.PI * 5);
        const drop = pt < 8 ? -14 * (1 - pt / 8) : pt < 11 ? 3 : 3 * (1 - out(e, pt, 11, 17));
        const ps = pt < 11 || e.reduce ? 1 : squash(e, pt - 11, .25);
        c.save(); c.translate(x, y + 22 + drop); c.scale(Math.max(.08, Math.abs(spin)) / ps, ps);
        c.fillStyle = '#2a1a0c'; c.fillRect(-17, -9, 34, 18);
        c.fillStyle = spin < 0 ? '#b58233' : '#f2c65e'; c.fillRect(-15, -7.5, 30, 15);
        if (spin > .3) { c.fillStyle = '#2a1a0c'; c.font = 'bold 11px Georgia, serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(PLATES[j], 0, .5); }
        c.restore();
        if (pt >= 11) fx(e, x, y + 24, pt - 11, 12, 8, BRASS, 26);
      }
    }
  }

  function transmute(e) {
    const t = frame(e, 84), g = e.grid, c = e.ctx;
    c.save(); clip(c, g.x, g.y, g.w, g.h);
    if (!e.reduce && t >= 12 && t < 61) {
      const x = g.x - 45 + (g.w + 90) * unit(e, t, 12, 61);
      c.save(); c.globalAlpha = .32; c.strokeStyle = '#8b77a6'; c.lineWidth = 18;
      c.beginPath(); c.moveTo(x + 24, g.y); c.lineTo(x - 24, g.y + g.h); c.stroke(); c.restore();
    }
    for (let j = 0; j < FLIP.length; j++) {
      const i = FLIP[j], x = cx(g, i), y = cy(g, i);
      const mid = 12 + 49 * (x - g.x + 45 - 24 + 48 * (y - g.y) / g.h) / (g.w + 90);
      const dt = t - mid;
      if (dt < -7) continue;
      cell(e, i);
      const p = unit(e, dt, -7, 7), face = Math.max(e.reduce ? .93 : .045, Math.abs(Math.cos(p * Math.PI)));
      symbol(e, dt < 0 ? BASE[i] : 'H', x, y, face, 1 + (1 - face) * .08, .91);
      fx(e, x, y, dt, 18, 10, VIOLET, 25);
    }
    c.restore();
  }

  function dud(e) {
    // Comedy timing: 0-28 the spell charges big (orb grows to r 30, inhale sparks), 28-40 pull back,
    // 40-66 long trembling hold, 66-72 it deflates (smear down to r 3), 72 a tiny grey puff and
    // a smoke ring drift up, 72-95 nothing else. No flash, no shake: the joke is the anticlimax.
    const t = frame(e, 96), g = e.grid, c = e.ctx;
    const x = g.x + g.w * .5, y = g.y + g.h * .45;
    const grow = out(e, t, 0, 28), back = e.reduce ? 0 : 8 * smooth(unit(e, t, 28, 40));
    const tremble = e.reduce || t < 40 || t >= 66 ? 0 : 1.6 * Math.sin(t * 2.9);
    const deflate = unit(e, t, 66, 72);
    if (t < 72) {
      const r = (6 + 24 * grow) * (1 - .9 * deflate * deflate);
      if (t < 28 && !e.reduce) for (let i = 0; i < 8; i++) {
        const a = i * TAU / 8 + t * .2, d = 70 * (1 - grow) + 22;
        c.fillStyle = '#ffb45c'; c.fillRect(x + Math.cos(a) * d, y + Math.sin(a) * d * .6, 3, 3);
      }
      orb(c, x + tremble, y - back, r, deflate > 0 && !e.reduce ? 1 + 1.2 * deflate : 1, Math.PI / 2, t * .5);
    } else {
      const q = unit(e, t, 72, 95);
      c.save(); c.globalAlpha = (1 - q) * .75; c.fillStyle = '#8d8a7c';
      c.beginPath(); c.arc(x, y - back - 14 * q, 4 + 3 * q, 0, TAU); c.fill();
      c.strokeStyle = '#a7a493'; c.lineWidth = 2; c.beginPath(); c.ellipse(x + 3, y - back - 10 - 26 * q, 6 + 10 * q, 3 + 4 * q, 0, 0, TAU); c.stroke();
      c.restore();
      fx(e, x, y - back, t - 72, 20, 3, '#7e806e', 16);
    }
  }

  // Standalone scenes are expected to return the caller's drawing state intact.
  function isolated(scene) {
    return e => {
      e.ctx.save();
      try { scene(e); } finally { e.ctx.restore(); }
    };
  }

  window.CitadelScenes = Object.assign(window.CitadelScenes || {}, {
    reelSpin: isolated(reelSpin), hexbookTease: isolated(hexbookTease), symbolLand: isolated(symbolLand), scatter: isolated(scatter),
    hexbookLand: isolated(hexbookLand), hexWheel: isolated(hexWheel), fireball: isolated(fireball),
    toadStorm: isolated(toadStorm), transmute: isolated(transmute), dud: isolated(dud)
  });
  // Pure timing helpers, exposed for node tests only (no effect in the browser,
  // same dual-export pattern as timeline.js/motion-core.js).
  if (typeof module !== 'undefined') {
    module.exports = { TIMELINE, reelProfile, columnState, stretchFor, springPx, castScale, squash };
  }
})();
