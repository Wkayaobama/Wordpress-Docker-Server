(() => {
  const menu = document.querySelector('#h2v-navigation.h2v-cms');
  if (!menu) return;
  const toggle = menu.previousElementSibling;
  const groups = menu.querySelectorAll('details.h2v-children');
  const closeOutside = target => {
    for (const group of groups) {
      if (group.open && !group.contains(target)) group.open = false;
    }
    if (toggle?.open && !menu.contains(target) && !toggle.contains(target)) toggle.open = false;
  };
  document.addEventListener('click', event => closeOutside(event.target));
  document.addEventListener('focusin', event => closeOutside(event.target));
  menu.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    const opened = menu.querySelector('details[open]') || (toggle?.open && toggle);
    if (opened) {
      opened.open = false;
      opened.querySelector('summary').focus();
      event.preventDefault();
    }
  });
})();
