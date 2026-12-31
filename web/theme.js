/* Runs before the page is drawn, so dark mode does not flash. */
(function () {
  let saved = null;
  try { saved = localStorage.getItem('crossgrid-theme'); } catch (e) { /* private window */ }
  const dark = saved ? saved === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
})();
