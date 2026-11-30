// Tema claro/oscuro, menú móvil y activación automática de las tarjetas de documentos.
(function () {
  const root = document.documentElement;

  // ---------------------------------------------------------- tema
  const themeBtn = document.getElementById('theme-btn');
  themeBtn.addEventListener('click', () => {
    const current = root.dataset.theme || (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
    const next = current === 'light' ? 'dark' : 'light';
    root.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch (e) {}
  });
  if (!root.dataset.theme && matchMedia('(prefers-color-scheme: light)').matches) root.dataset.theme = 'light';

  // ---------------------------------------------------------- menú móvil
  const links = document.getElementById('nav-links');
  document.getElementById('menu-btn').addEventListener('click', () => links.classList.toggle('open'));
  links.addEventListener('click', (e) => { if (e.target.tagName === 'A') links.classList.remove('open'); });

  // ---------------------------------------------------------- documentos
  // Comprueba si el archivo existe en el sitio; si existe, muestra «Ver» y «Descargar».
  async function exists(path) {
    try {
      const r = await fetch(path, { method: 'HEAD', cache: 'no-store' });
      return r.ok;
    } catch (e) {
      return false;
    }
  }

  function button(label, href, extra) {
    const a = document.createElement('a');
    a.className = 'btn';
    a.textContent = label;
    a.href = href;
    Object.assign(a, extra || {});
    if (extra && extra.target) a.rel = 'noopener';
    return a;
  }

  document.querySelectorAll('.doc[data-file]').forEach(async (card) => {
    const file = card.dataset.file;
    const status = card.querySelector('.status');
    const actions = card.querySelector('.doc-actions');
    const name = file.split('/').pop();
    if (await exists(file)) {
      card.classList.add('ready');
      status.textContent = 'disponible';
      if (card.dataset.view !== 'false') actions.append(button('Ver', file, { target: '_blank' }));
      const dl = button('Descargar', file);
      dl.setAttribute('download', name);
      actions.append(dl);
    } else {
      card.classList.add('pending');
      status.textContent = 'pendiente';
      const span = document.createElement('span');
      span.className = 'mono';
      span.style.cssText = 'font-size:.75rem;color:var(--muted)';
      span.textContent = file;
      actions.append(span);
    }
  });

  // botón RIS de la sección de referencias
  const ris = document.getElementById('ris-btn');
  exists(ris.getAttribute('href')).then((ok) => { if (ok) ris.removeAttribute('aria-disabled'); });
})();
