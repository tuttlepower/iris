// Applies the saved style and adds the settings cog to <header class="bar">.
// Load it in <head> without defer, so the page never flashes the wrong style.
(() => {
  'use strict';
  const STYLES = { nostromo: 'Nostromo', light: 'Light', dark: 'Dark', system: 'Match system' };
  const KEY = 'iris-style';
  const systemDark = matchMedia('(prefers-color-scheme: dark)');
  let style = 'nostromo';

  function apply() {
    document.documentElement.dataset.theme = style === 'system' ? (systemDark.matches ? 'dark' : 'light') : style;
    const radio = document.querySelector(`#settings [value=${style}]`);
    if (radio) radio.checked = true;
  }
  function load() {
    try {
      const saved = localStorage.getItem(KEY);
      style = Object.hasOwn(STYLES, saved) ? saved : 'nostromo';
    } catch { /* storage is blocked: the style lasts until the page closes */ }
    apply();
  }
  load();
  systemDark.addEventListener('change', apply);
  addEventListener('storage', load); // keep other open tabs in step

  addEventListener('DOMContentLoaded', () => {
    const bar = document.querySelector('header.bar');
    if (!bar) return;
    bar.insertAdjacentHTML('beforeend', `
      <button class="cog" type="button" popovertarget="settings" aria-label="Settings" title="Settings">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/></svg>
      </button>
      <form id="settings" class="card" popover><fieldset><legend class="label">Style</legend>${
        Object.entries(STYLES).map(([value, name]) => `<label><input type="radio" name="style" value="${value}"> ${name}</label>`).join('')
      }</fieldset></form>`);
    document.getElementById('settings').addEventListener('change', (e) => {
      style = e.target.value;
      try { localStorage.setItem(KEY, style); } catch { /* as above */ }
      apply();
    });
    apply();
  });
})();
