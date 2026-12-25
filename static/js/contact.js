// Builds the address in the browser so it isn't in the HTML for scrapers to collect
(() => {
  const email = document.getElementById('email');
  if (!email) return;
  const address = `${email.dataset.user}@${email.dataset.host}`;
  const link = document.createElement('a');
  link.href = `mailto:${address}`;
  link.textContent = address;
  email.replaceChildren(link);
})();
