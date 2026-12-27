'use strict';

// The sample board and landing page share preferences, never local app data.
const paletteKey = 'decilatch.demo.theme';
const availableThemes = ['apple','celadon','ming','sage','linear','obsidian'];
try {
  const saved = localStorage.getItem(paletteKey);
  if (availableThemes.includes(saved)) document.documentElement.dataset.theme = saved;
} catch {}

document.addEventListener('DOMContentLoaded', () => {
  const page = document.documentElement;
  const demo = document.querySelector('#preview');
  const colors = document.querySelector('#colors');
  const search = document.querySelector('#find');
  let pendingSearch = false;

  function choose(theme) {
    if (!availableThemes.includes(theme)) return;
    page.dataset.theme = theme;
    colors.querySelector('input[value="' + theme + '"]').checked = true;
    document.querySelector('meta[name="theme-color"]').content = getComputedStyle(page).getPropertyValue('--bg-base').trim();
    try { localStorage.setItem(paletteKey, theme); } catch {}
  }
  function updateBoard() {
    const doc = demo.contentDocument;
    if (doc?.documentElement.dataset.theme !== page.dataset.theme)
      doc?.querySelector('[data-palette="' + page.dataset.theme + '"]')?.click();
  }
  function openSearch() {
    const doc = demo.contentDocument;
    const quick = doc?.getElementById('quick');
    demo.scrollIntoView({block:'center'});
    pendingSearch = !quick;
    if (quick && !doc.querySelector('dialog[open]')) quick.click();
  }
  function connect() {
    const swatches = demo.contentDocument?.getElementById('themes');
    if (!swatches) return;
    updateBoard();
    swatches.addEventListener('change', () => choose(swatches.value));
    if (pendingSearch) openSearch();
  }
  colors.onchange = e => { choose(e.target.value); updateBoard(); };
  choose(page.dataset.theme);
  demo.addEventListener('load', connect);
  if (demo.contentDocument?.readyState === 'complete') connect();
  search.onclick = openSearch;
  document.addEventListener('keydown', e => {
    if (!e.isComposing && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openSearch();
    }
  });
});
