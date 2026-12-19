// Early boot decisions that must land before first paint. Loaded as a
// BLOCKING script in <head> (no defer — a deferred run would flash the
// wrong theme/sidebar state for one frame). Lived inline in index.html
// until the CSP dropped script-src 'unsafe-inline'; the file is tiny, so
// the extra request costs less than keeping the CSP escape hatch open.

// Versioned URL for an app file fetched at runtime (i18n bundles, the
// category sprite, CSV samples): the same ?v=<release> the script and style
// tags in index.html carry, read from <meta name="app-version">. A page then
// only ever loads files of its own release; the service worker precaches
// exactly these URLs. Defined here because this is the first script to run.
window.assetUrl = function (path) {
  var meta = document.querySelector('meta[name="app-version"]');
  return path + '?v=' + (meta ? meta.getAttribute('content') : '');
};

// Single early decision for the active theme. Three themes:
//   'light' (default), 'dark' (dark gray), 'black' (true black for OLED).
// Anything else (incl. the legacy 'system' value) resolves to 'light'.
// Sets two attributes on <html>:
//   data-theme  — the resolved theme: 'light' | 'dark' | 'black'
//   data-dark   — 'true' for both dark themes (shared dark styling)
// Light tokens live in :root, dark tokens in html[data-dark='true'], and the
// true-black overrides in html[data-theme='black']. Keep in sync with
// applyTheme() in settings.js.
(function () {
  var html = document.documentElement;
  var theme = null;
  try {
    theme = localStorage.getItem('pocketlog.theme');
  } catch (e) {}
  if (theme !== 'dark' && theme !== 'black') theme = 'light';
  html.setAttribute('data-theme', theme);
  html.setAttribute('data-dark', theme === 'light' ? 'false' : 'true');
  var bg = { light: '#f2f2f7', dark: '#1c1c1e', black: '#000000' }[theme];
  var metas = document.querySelectorAll('meta[name="theme-color"]');
  for (var i = 0; i < metas.length; i++) metas[i].setAttribute('content', bg);
})();

// Restore the sidebar-collapsed state before first paint so the
// tablet sidebar doesn't animate in on every page load. The class
// sits on <html> because <body> doesn't exist yet at head-parse
// time; CSS targets html.sidebar-collapsed for the same reason.
(function () {
  try {
    if (localStorage.getItem('pocketlog.sidebarCollapsed') === '1') {
      document.documentElement.classList.add('sidebar-collapsed');
    }
  } catch (e) {}
})();
