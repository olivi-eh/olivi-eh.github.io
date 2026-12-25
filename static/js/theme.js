// Follows the system theme unless the reader picks the other one; a choice that matches the system isn't saved
(() => {
  const root = document.documentElement;
  const toggle = document.getElementById('theme-toggle');
  if (!toggle) return;
  const icon = toggle.querySelector('i');
  const systemDark = matchMedia('(prefers-color-scheme: dark)');
  const isDark = () => (root.dataset.colorScheme ?? (systemDark.matches ? 'dark' : 'light')) === 'dark';

  const update = () => {
    const dark = isDark();
    if (icon) {
      icon.className = dark ? 'fa-regular fa-sun-bright' : 'fa-regular fa-moon';
    }
    toggle.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
  };

  toggle.addEventListener('click', () => {
    const scheme = isDark() ? 'light' : 'dark';
    const matchesSystem = (scheme === 'dark') === systemDark.matches;
    if (matchesSystem) {
      delete root.dataset.colorScheme;
    } else {
      root.dataset.colorScheme = scheme;
    }
    try {
      if (matchesSystem) {
        localStorage.removeItem('color-scheme');
      } else {
        localStorage.setItem('color-scheme', scheme);
      }
    } catch { }
    update();
  });

  systemDark.addEventListener('change', update);
  update();
  toggle.hidden = false;
})();
