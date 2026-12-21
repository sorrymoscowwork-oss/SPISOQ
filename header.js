/* One shared masthead source for the homepage and every generated article. */
(async () => {
  const mount = document.getElementById('site-header');
  if (!mount) return;
  try {
    const response = await fetch('/header.html', { cache: 'no-cache' });
    if (!response.ok) throw new Error(`header.html: ${response.status}`);
    mount.innerHTML = await response.text();
  } catch (error) {
    console.error('SPISOQ shared header could not be loaded.', error);
  }
})();
