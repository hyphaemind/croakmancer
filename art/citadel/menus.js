(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const root = document.documentElement;
  const backdrop = document.querySelector('.backdrop');
  backdrop.addEventListener('load', () => { backdrop.hidden = false; });
  if (backdrop.complete && backdrop.naturalWidth) backdrop.hidden = false;
  const crest = new Image();
  crest.alt = '';
  crest.onload = () => document.querySelectorAll('.seal').forEach((seal) => seal.replaceChildren(crest.cloneNode()));
  crest.src = 'crest.png';

  const menu = new URLSearchParams(location.search).get('menu') === 'settings' ? 'settings' : 'buy';
  for (const tab of ['buy', 'settings']) {
    $(tab).hidden = menu !== tab;
    if (menu === tab) $(`${tab}-tab`).setAttribute('aria-current', 'page');
  }
  document.title = `${menu === 'buy' ? 'Buy Bonus' : 'Settings'} | Croakmancer`;

  const preview = $('preview');
  const offers = {
    bribe: ['Bribe the King', '100x bet. 10 Hex Hour spins starting at stage 0.'],
    super: ['Royal Backfire', '300x bet. 10 Hex Hour spins starting at stage 1 with the Royal Hoard at 5x.'],
  };
  document.querySelectorAll('[data-offer]').forEach((button) => {
    button.addEventListener('click', () => {
      const [title, details] = offers[button.dataset.offer];
      $('preview-title').textContent = title;
      $('preview-details').textContent = details;
      preview.showModal();
    });
  });

  const osMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const osContrast = matchMedia('(prefers-contrast: more)');
  const key = 'croakmancer-citadel-preferences-v1';
  const defaults = { music: 70, effects: 80, motion: null, contrast: null };
  let prefs = { ...defaults };
  let canSave = true;
  try { Object.assign(prefs, JSON.parse(localStorage.getItem(key)) || {}); }
  catch { canSave = false; $('settings-status').textContent = 'Changes apply for this session.'; }
  for (const id of ['music', 'effects']) {
    if (!Number.isFinite(prefs[id]) || prefs[id] < 0 || prefs[id] > 100 || prefs[id] % 5) prefs[id] = defaults[id];
  }
  for (const id of ['motion', 'contrast']) if (typeof prefs[id] !== 'boolean') prefs[id] = null;

  function render() {
    $('motion').checked = prefs.motion ?? osMotion.matches;
    $('contrast').checked = prefs.contrast ?? osContrast.matches;
    root.dataset.motion = $('motion').checked ? 'reduce' : 'full';
    root.dataset.contrast = $('contrast').checked ? 'high' : 'normal';
    for (const id of ['music', 'effects']) {
      $(id).value = prefs[id];
      $(id).style.setProperty('--fill', `${prefs[id]}%`);
      $(`${id}-value`).value = `${prefs[id]}%`;
    }
  }
  function update(message) {
    render();
    try { localStorage.setItem(key, JSON.stringify(prefs)); canSave = true; } catch { canSave = false; }
    $('settings-status').textContent = canSave ? message : 'Changes apply for this session.';
    document.dispatchEvent(new CustomEvent('citadel:preferences', { detail: {
      music: prefs.music, effects: prefs.effects,
      reducedMotion: $('motion').checked, highContrast: $('contrast').checked,
    } }));
  }
  for (const id of ['music', 'effects']) {
    $(id).addEventListener('input', (event) => {
      prefs[id] = Number(event.currentTarget.value);
      update('Preferences saved on this device.');
    });
  }
  for (const id of ['motion', 'contrast']) {
    $(id).addEventListener('change', (event) => {
      prefs[id] = event.currentTarget.checked;
      update('Preferences saved on this device.');
    });
  }
  $('preferences').addEventListener('submit', (event) => event.preventDefault());
  $('reset').addEventListener('click', () => { prefs = { ...defaults }; update('Defaults restored.'); });
  osMotion.addEventListener('change', render);
  osContrast.addEventListener('change', render);
  render();
})();
