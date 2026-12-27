// Applies saved settings and adds the settings cog to <header class="bar">.
// Load it in <head> without defer, so the page never flashes the wrong style.
(() => {
  'use strict';
  const root = document.documentElement;
  const systemDark = matchMedia('(prefers-color-scheme: dark)');

  // Each setting is a row in the dialog. The first option is the default.
  const SETTINGS = [
    {
      id: 'appearance',
      name: 'Appearance',
      options: { nostromo: 'Nostromo', tactical: 'Tactical', cyberpunk: 'Cyberpunk', explorer: 'Explorer', light: 'Light', dark: 'Dark', system: 'Match system' },
      apply(value) {
        root.dataset.theme = value === 'system' ? (systemDark.matches ? 'dark' : 'light') : value;
      },
    },
  ];

  const values = {};
  function applyAll() {
    for (const { id, apply } of SETTINGS) {
      apply(values[id]);
      const select = document.getElementById(`setting-${id}`);
      if (select) select.value = values[id];
    }
  }
  function load() {
    for (const { id, options } of SETTINGS) {
      let saved = null;
      try { saved = localStorage.getItem(`iris-${id}`); } catch { /* storage is blocked */ }
      values[id] = saved !== null && Object.hasOwn(options, saved) ? saved : values[id] ?? Object.keys(options)[0];
    }
    applyAll();
  }
  load();
  systemDark.addEventListener('change', applyAll);
  addEventListener('storage', load); // keep other open tabs in step

  // A military date-time group: 271448Z DEC 26
  window.dtg = (iso) => {
    const [, day, month, year, time] = new Date(iso).toUTCString().split(/[ ,]+/);
    return `${day}${time.slice(0, 5).replace(':', '')}Z ${month.toUpperCase()} ${year.slice(2)}`;
  };

  // Any <dialog> closes from a [data-close] button, or a press outside it (which lands on its backdrop)
  addEventListener('click', (e) => e.target.closest?.('[data-close]')?.closest('dialog').close());
  addEventListener('pointerdown', (e) => { if (e.target.matches?.('dialog')) e.target.close(); });

  addEventListener('DOMContentLoaded', () => {
    const bar = document.querySelector('header.bar');
    if (!bar) return;
    bar.querySelector('h1')?.insertAdjacentHTML('afterend', '<span class="clock" aria-hidden="true"></span>');
    const clock = bar.querySelector('.clock');
    const tick = () => { if (clock) clock.textContent = new Date().toISOString().slice(11, 19) + 'Z'; };
    tick();
    setInterval(tick, 1000);
    bar.insertAdjacentHTML('beforeend', `
      <button class="icon cog" type="button" aria-label="Settings" title="Settings" aria-haspopup="dialog">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/></svg>
      </button>`);
    document.body.insertAdjacentHTML('beforeend', `
      <dialog id="settings" aria-labelledby="settings-title">
        <div class="bar"><h2 id="settings-title">Settings</h2><button class="icon" type="button" data-close aria-label="Close" title="Close">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
        </button></div>
        ${SETTINGS.map(({ id, name, options }) => `<div class="setting"><label for="setting-${id}">${name}</label><select id="setting-${id}" data-setting="${id}">${
          Object.entries(options).map(([value, text]) => `<option value="${value}">${text}</option>`).join('')
        }</select></div>`).join('')}
      </dialog>`);
    const dialog = document.getElementById('settings');
    dialog.querySelector('select').autofocus = true;
    bar.querySelector('.cog').addEventListener('click', () => dialog.showModal());
    dialog.addEventListener('change', (e) => {
      const { setting } = e.target.dataset;
      values[setting] = e.target.value;
      try { localStorage.setItem(`iris-${setting}`, e.target.value); } catch { /* lasts until the page closes */ }
      applyAll();
    });
    applyAll();
  });
})();
