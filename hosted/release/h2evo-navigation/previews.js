(() => {
  const cards = document.querySelectorAll('.h2v-product .h2v-enlarge');
  if (!cards.length || document.querySelector('dialog.h2v-preview')) return;
  const dialog = document.createElement('dialog');
  dialog.className = 'h2v-preview';
  dialog.setAttribute('aria-labelledby', 'h2v-machine-title');
  dialog.innerHTML = '<div class="h2v-preview-head"><span id="h2v-machine-title"></span>' +
    '<button type="button" class="h2v-dismiss" aria-label="Fermer la photo" autofocus>×</button></div>' +
    '<div class="h2v-viewport"><button type="button" class="h2v-magnify" aria-pressed="false" ' +
    'aria-label="Zoom sur la photo"><img alt=""></button></div>';
  document.body.append(dialog);
  const viewport = dialog.querySelector('.h2v-viewport');
  const zoom = dialog.querySelector('.h2v-magnify');
  const photo = dialog.querySelector('img');
  let trigger;
  let origin;
  for (const card of cards) {
    card.addEventListener('click', () => {
      const source = card.querySelector('.h2v-photo img');
      if (!source || dialog.open) return;
      origin = {left: window.scrollX, top: window.scrollY, behavior: 'instant'};
      trigger = card;
      dialog.querySelector('#h2v-machine-title').textContent = card.querySelector('.h2v-code').textContent;
      photo.alt = source.alt;
      photo.src = source.src;
      zoom.setAttribute('aria-pressed', 'false');
      dialog.showModal();
      viewport.scrollTo(0, 0);
    });
  }
  zoom.addEventListener('click', () => {
    const magnified = zoom.getAttribute('aria-pressed') !== 'true';
    zoom.setAttribute('aria-pressed', String(magnified));
    viewport.scrollTo((viewport.scrollWidth - viewport.clientWidth) / 2,
                      (viewport.scrollHeight - viewport.clientHeight) / 2);
  });
  dialog.querySelector('.h2v-dismiss').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener('close', () => {
    if (trigger) trigger.focus({preventScroll:true});
    if (origin) window.scrollTo(origin);
  });
})();
