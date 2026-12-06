(() => {
  const slides = Array.from(document.querySelectorAll('.slide'));
  const controls = document.querySelector('.controls');
  const previous = document.getElementById('previous');
  const next = document.getElementById('next');
  const sources = document.querySelector('details.sources');
  const counter = document.getElementById('counter');
  let current = 0;

  function render(focusHeading = false) {
    const index = slides.findIndex(slide => '#' + slide.id === location.hash);
    current = Math.max(index, 0);
    slides.forEach((slide, i) => { slide.hidden = i !== current; });
    previous.disabled = current === 0;
    next.disabled = current === slides.length - 1;
    counter.textContent = (current + 1) + ' / ' + slides.length;
    controls.style.setProperty('--position', (100 * current / (slides.length - 1)) + '%');
    if (focusHeading) slides[current].querySelector('[tabindex]').focus({preventScroll: true});
    window.scrollTo(0, 0);
  }

  function go(index) {
    if (index < 0 || index >= slides.length || index === current) return;
    history.pushState(null, '', '#' + slides[index].id);
    render(true);
  }

  previous.addEventListener('click', () => go(current - 1));
  next.addEventListener('click', () => go(current + 1));
  window.addEventListener('popstate', () => render(true));
  window.addEventListener('hashchange', () => render());
  document.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.isComposing) return;
    if (sources.open) {
      if (event.key === 'Escape') {
        sources.open = false;
        sources.querySelector('summary').focus();
      }
      return;
    }
    if (event.target.closest('input, textarea, select, [contenteditable]')) return;
    const destinations = {ArrowRight: current + 1, ArrowLeft: current - 1, Home: 0, End: slides.length - 1};
    if (Object.prototype.hasOwnProperty.call(destinations, event.key)) {
      event.preventDefault();
      go(destinations[event.key]);
    }
  });

  const main = document.querySelector('main');
  let start;
  main.addEventListener('touchstart', event => {
    start = event.touches.length === 1 ? event.touches[0] : null;
  }, {passive: true});
  main.addEventListener('touchcancel', () => { start = null; });
  main.addEventListener('touchend', event => {
    if (!start || event.touches.length || sources.open) return;
    const finish = event.changedTouches[0];
    const dx = finish.clientX - start.clientX;
    const dy = finish.clientY - start.clientY;
    start = null;
    if (Math.abs(dx) >= 56 && Math.abs(dx) > 2 * Math.abs(dy)) go(current + (dx < 0 ? 1 : -1));
  }, {passive: true});

  document.body.classList.add('presenting');
  controls.hidden = false;
  render();
})();
