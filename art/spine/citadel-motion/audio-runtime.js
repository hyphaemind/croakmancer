/* Croakmancer audio runtime for the motion review player.
 * Plays the cue sheet (art/audio/cues.json) against the same timeline events the scenes draw
 * (timeline.js), so sound and picture share one clock. Rules: slot-game-sound-design.
 * - Buses: music, sfx, ui, voice -> master. Music and effects volumes and mute persist in the
 *   same localStorage record as the Settings menu (croakmancer-citadel-preferences-v1).
 * - Unlocks on the first user gesture; reduced motion never mutes; Turbo halves timing and cuts
 *   SFX tails; a blocked celebration (win <= bet) plays only the neutral tone; skip cuts to a
 *   short resolving end sting.
 */
(function (root) {
  'use strict';
  const T = root.CitadelTimeline;
  const BASE = '../../audio/';
  const KEY = 'croakmancer-citadel-preferences-v1';
  const dB = x => Math.pow(10, x / 20);
  let ac = null, master, hit, buses = {}, stats = { scheduled: 0, dropped: 0 }, sheet, manifest = {}, sprite = null, spriteMap = {}, buffers = {};
  let live = [], musicLive = [], loadPromise = null, ext = 'ogg';

  function prefs() {
    let p = {};
    try { p = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
    return { music: Number.isFinite(p.music) ? p.music : 70, effects: Number.isFinite(p.effects) ? p.effects : 80, muted: !!p.muted };
  }
  function savePrefs(update) {
    let p = {};
    try { p = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
    Object.assign(p, update);
    try { localStorage.setItem(KEY, JSON.stringify(p)); } catch {}
    applyVolumes();
  }
  function applyVolumes() {
    if (!ac) return;
    const p = prefs(), t = ac.currentTime;
    master.gain.setTargetAtTime(p.muted ? 0 : 1, t, .02);
    const m = (p.music / 100) ** 2, e = (p.effects / 100) ** 2;
    buses.music.gain.setTargetAtTime(m * dB(sheet.buses.music), t, .02);
    buses.sfx.gain.setTargetAtTime(e * dB(sheet.buses.sfx), t, .02);
    buses.ui.gain.setTargetAtTime(e * dB(sheet.buses.ui), t, .02);
    buses.voice.gain.setTargetAtTime(e * dB(sheet.buses.voice), t, .02);
  }

  async function load() {
    if (loadPromise) return loadPromise;
    loadPromise = (async () => {
      const probe = document.createElement('audio');
      ext = probe.canPlayType('audio/ogg; codecs="vorbis"') ? 'ogg' : 'm4a';
      const get = p => fetch(BASE + p).then(r => { if (!r.ok) throw Error(p + ' ' + r.status); return r; });
      sheet = await (await get('cues.json')).json();
      const man = await (await get('manifest.json')).json();
      for (const f of man.files) manifest[f.name] = f;
      spriteMap = await (await get('sprite/sfx_sprite.json')).json();
      if (spriteMap.files) spriteMap = spriteMap.files;
      return true;
    })();
    return loadPromise;
  }

  // Create and resume the context on the first gesture (mobile browsers require it).
  function unlock() {
    if (!ac) {
      ac = new (root.AudioContext || root.webkitAudioContext)();
      master = ac.createGain(); master.connect(ac.destination);
      hit = ac.createGain(); hit.connect(master);   // hit-stop silence dips live here, not on the mute gain
      for (const b of ['music', 'sfx', 'ui', 'voice']) { buses[b] = ac.createGain(); buses[b].connect(hit); }
      buses.musicDuck = ac.createGain(); buses.musicDuck.connect(buses.music);
    }
    if (ac.state !== 'running') ac.resume().catch(() => {});
    load().then(applyVolumes).catch(() => {});
    return ac;
  }
  ['pointerdown', 'keydown', 'touchstart'].forEach(ev => root.addEventListener(ev, unlock, { once: true, passive: true }));

  async function buffer(name) {
    if (buffers[name]) return buffers[name];
    const fromSprite = spriteMap[name];
    if (fromSprite) {
      if (!sprite) sprite = fetch(BASE + 'sprite/sfx_sprite.' + ext).then(r => r.arrayBuffer()).then(b => ac.decodeAudioData(b));
      const sb = await sprite;
      const s0 = Math.round(fromSprite.start * sb.sampleRate), len = Math.round(fromSprite.duration * sb.sampleRate);
      const out = ac.createBuffer(sb.numberOfChannels, len, sb.sampleRate);
      for (let c = 0; c < sb.numberOfChannels; c++) out.copyToChannel(sb.getChannelData(c).subarray(s0, s0 + len), c);
      return (buffers[name] = out);
    }
    const data = await fetch(BASE + ext + '/' + name + '.' + ext).then(r => r.arrayBuffer());
    return (buffers[name] = await ac.decodeAudioData(data));
  }

  function occurrences(stl, cue, o) {
    const ev = stl[cue.event];
    if (ev == null) return [];
    if (cue.onlyWith && !o[cue.onlyWith]) return [];
    if (cue.unlessWith && o[cue.unlessWith]) return [];
    if (cue.event === 'gateBlocked') return o.gateBlocked ? [[0, 0]] : [];
    if (o.gateBlocked) return [];
    let frames = Array.isArray(ev) ? ev : [ev];
    if (cue.loop || cue.stretchToEvent) frames = [frames[0]];
    let out = frames.map((f, k) => [k, f]);
    if ('index' in cue) out = [out[cue.index]];
    else if (cue.indexes) out = cue.indexes.map(i => out[i]);
    return out.map(([k, f]) => [k, f + (cue.offset || 0)]);
  }

  function track(src, when, until) { live.push({ src, until }); src.onended = () => { live = live.filter(l => l.src !== src); }; }

  // Schedule every cue of one scene. `t0` is the audio-clock time of the scene's frame 0.
  async function scene(id, o, t0) {
    if (!ac || !sheet) return;
    const stl = T[id];
    if (!stl) return;
    const speed = (o.turbo ? 2 : 1) * (o.reduce ? 2.5 : 1);
    const at = f => t0 + f / 60 / speed;
    for (const cue of sheet.cues) {
      if (!(cue.scenes || []).includes(id)) continue;
      if (cue.type === 'silence') {
        if (cue.unlessWith && o[cue.unlessWith]) continue;
        const ev = stl[cue.event], wins = Array.isArray(ev[0]) ? ev : [ev];
        for (const [s, e] of wins) dip(hit, at(s), at(e + 1), dB(cue.depthDb), .003, .003);
        continue;
      }
      if (cue.type === 'duck') {
        if (!o.gateBlocked) dip(buses.musicDuck, at(stl[cue.from]), at(stl[cue.to]), dB(cue.db), cue.attackMs / 1000, cue.releaseMs / 1000);
        continue;
      }
      let prevRate = 0, prevVar = 0;
      const occ = occurrences(stl, cue, o);
      for (const [k, f] of occ) {
        const base = cue.soundSequence ? cue.soundSequence[k] : cue.sound;
        let name = base;
        if ((cue.variants || 1) > 1) {
          let v; do { v = 1 + Math.floor(Math.random() * cue.variants); } while (v === prevVar);
          prevVar = v; name = base + '_v' + v;
        }
        let semis = 0;
        if (cue.pitchSemis) semis = cue.pitchSemis[Math.min(k, cue.pitchSemis.length - 1)];
        else if (cue.pitchRampSemis) semis = cue.pitchRampSemis[0] + (cue.pitchRampSemis[1] - cue.pitchRampSemis[0]) * k / Math.max(1, occ.length - 1);
        const pct = (cue.pitchRandomPct || 0) / 100, esc = !!(cue.pitchSemis || cue.pitchRampSemis);
        let rate = 2 ** (semis / 12);
        for (let i = 0; i < 50; i++) {
          rate = 2 ** (semis / 12) * (1 + (Math.random() * 2 - 1) * pct);
          if (!esc || k === 0 || rate > prevRate * 1.004) break;
        }
        prevRate = rate;
        let vol = Array.isArray(cue.volumeDb) ? cue.volumeDb[k] : cue.volumeDb;
        if (cue.volRandomDb) vol += (Math.random() * 2 - 1) * cue.volRandomDb;
        const when = at(f);
        const buf = await buffer(name).catch(() => null);
        if (!buf || when < ac.currentTime - .05) { stats.dropped++; continue; }
        stats.scheduled++;
        const src = ac.createBufferSource(), g = ac.createGain();
        src.buffer = buf; g.gain.value = dB(vol);
        src.connect(g); g.connect(buses[cue.bus]);
        if (cue.loop) {
          const m = manifest[name] || {};
          src.loop = true; src.loopStart = m.loopStart || 0; src.loopEnd = m.loopEnd || buf.duration;
          const endF = cue.until === 'end' ? stl.N : stl[cue.event][1];
          const stop = at(endF), fo = (cue.fadeOutMs || 60) / 1000;
          if (cue.fadeInMs) { g.gain.setValueAtTime(0, when); g.gain.linearRampToValueAtTime(dB(vol), when + cue.fadeInMs / 1000); }
          g.gain.setValueAtTime(dB(vol), Math.max(when, stop - fo)); g.gain.linearRampToValueAtTime(0, stop);
          src.start(when); src.stop(stop + .01);
        } else {
          src.playbackRate.value = rate;
          src.start(when);
          if (o.turbo && cue.turboTailMs) {   // Turbo: shorten the tail, never the transient
            const cut = when + cue.turboTailMs / 1000;
            g.gain.setValueAtTime(dB(vol), cut); g.gain.linearRampToValueAtTime(0, cut + .03); src.stop(cut + .04);
          }
        }
        if (cue.duck) dip(buses.musicDuck, when, when + Math.min(buf.duration, .35), dB(cue.duck.db), .015, cue.duck.releaseMs / 1000);
        track(src, when);
      }
    }
  }

  function dip(node, s, e, depth, attack, release) {
    const p = node.gain;
    p.setTargetAtTime(depth, Math.max(ac.currentTime, s - attack), attack / 3);
    p.setTargetAtTime(1, Math.max(ac.currentTime, e), release / 3);
  }

  // Music for a sequence, aligned to bar lines exactly as the offline mixer does.
  async function music(seqName, t0, o) {
    const seq = sheet.sequences[seqName];
    if (!seq) return;
    const speed = (o.turbo ? 2 : 1) * (o.reduce ? 2.5 : 1);
    for (const tr of seq.music || []) {
      if (o.gateBlocked && tr.track.includes('bigwin')) continue;
      const buf = await buffer(tr.track).catch(() => null);
      if (!buf) continue;
      const align = tr.barStart ? tr.from : (tr.alignBar ?? tr.from);
      const fadeIn = (tr.fadeInMs || 0) / 1000;
      const when = Math.max(ac.currentTime, t0 + tr.from / 60 / speed - fadeIn / 2);
      const offset = ((((when - t0) * speed - align / 60) % buf.duration) + buf.duration) % buf.duration;
      const src = ac.createBufferSource(), g = ac.createGain();
      src.buffer = buf; src.loop = true; src.connect(g); g.connect(buses.musicDuck);
      g.gain.setValueAtTime(fadeIn ? 0 : 1, when);
      if (fadeIn) g.gain.linearRampToValueAtTime(1, when + fadeIn);
      src.start(when, offset);
      // Fade exactly as the offline mixer does: fadeOutAt is centred on its frame, stopAt and
      // musicStopAll start on theirs; the earliest one wins.
      const fades = [];
      if (tr.fadeOutAt != null) fades.push([t0 + tr.fadeOutAt / 60 / speed - tr.fadeMs / 2000, tr.fadeMs / 1000]);
      if (tr.stopAt != null) fades.push([t0 + tr.stopAt / 60 / speed, tr.fadeMs / 1000]);
      if (seq.musicStopAll) fades.push([t0 + seq.musicStopAll.at / 60 / speed, seq.musicStopAll.fadeMs / 1000]);
      if (fades.length) {
        fades.sort((x, y) => x[0] - y[0]);
        const s = Math.max(when + (fadeIn || 0), fades[0][0]), fade = fades[0][1];
        g.gain.setValueAtTime(1, s); g.gain.linearRampToValueAtTime(0, s + fade);
        src.stop(s + fade + .02);
      }
      musicLive.push({ src, g });
    }
  }

  function stopAll(fade = .06) {
    if (!ac) return;
    const t = ac.currentTime;
    for (const l of [...live, ...musicLive]) {
      try { const g = l.g || null; if (g) g.gain.setTargetAtTime(0, t, fade / 3); l.src.stop(t + fade + .02); } catch {}
    }
    live = []; musicLive = [];
    for (const n of [hit, buses.musicDuck]) { n.gain.cancelScheduledValues(t); n.gain.setValueAtTime(n.gain.value, t); n.gain.linearRampToValueAtTime(1, t + fade); }
  }

  // Tap-to-skip: cut everything with a short fade and land on a resolving end sting.
  async function skip(id) {
    if (!ac) return;
    stopAll(.06);
    const sting = id === 'kingWin' ? 'sting_win_resolve' : 'sting_bigwin_resolve';
    const buf = await buffer(sting).catch(() => null);
    if (!buf) return;
    const src = ac.createBufferSource(), g = ac.createGain();
    src.buffer = buf; g.gain.value = dB(-4); src.connect(g); g.connect(buses.music);
    src.start(ac.currentTime + .05); track(src);
  }

  // Decode everything the cue sheet can play (sprite slices, loops, stings, music) before the
  // first scheduled scene, so no cue is dropped while a buffer is still decoding.
  let preloadPromise = null;
  function preload() {
    if (preloadPromise) return preloadPromise;
    preloadPromise = load().then(async () => {
      const names = new Set();
      for (const cue of sheet.cues) {
        const base = cue.soundSequence || (cue.sound ? [cue.sound] : []);
        for (const b of base) {
          if ((cue.variants || 1) > 1) for (let v = 1; v <= cue.variants; v++) names.add(b + '_v' + v);
          else names.add(b);
        }
      }
      for (const s of Object.values(sheet.sequences)) for (const tr of s.music || []) names.add(tr.track);
      names.add('sting_bigwin_resolve'); names.add('sting_win_resolve');
      await Promise.all([...names].map(n => buffer(n).catch(() => null)));
      return names.size;
    });
    return preloadPromise;
  }

  root.CroakAudio = {
    unlock, load, preload, scene, music, stopAll, skip, savePrefs, prefs, applyVolumes,
    get context() { return ac; },
    stats,
  };
})(globalThis);
