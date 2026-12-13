(() => {
  const slides = Array.from(document.querySelectorAll('.slide'));
  const controls = document.querySelector('.controls');
  const previous = document.getElementById('previous');
  const next = document.getElementById('next');
  const sources = document.querySelector('details.sources');
  const counter = document.getElementById('counter');
  const steps = slides.flatMap((slide, index) => {
    const pair = slide.querySelector('.pair');
    const front = {slide, index, hash: '#' + slide.id, back: false};
    if (!pair) return [front];
    return [front, {...front, back: true, hash: front.hash + '-solution'}];
  });
  const hint = document.createElement('button');
  hint.className = 'advance';
  document.querySelector('main').after(hint);
  hint.addEventListener('click', () => go(current + 1));
  let current = 0;

  function render(focusHeading = false) {
    current = Math.max(0, steps.findIndex(step => step.hash === location.hash));
    const {index, slide, back} = steps[current];
    slides.forEach(item => { item.hidden = item !== slide; });
    const pair = slide.querySelector('.pair');
    if (pair) {
      pair.classList.toggle('flipped', back);
      pair.children[0].inert = back;
      pair.children[1].inert = !back;
    }
    previous.disabled = current === 0;
    next.disabled = hint.hidden = current === steps.length - 1;
    hint.textContent = pair && !back ? 'Flip for the solution ↻' : 'Next slide →';
    next.setAttribute('aria-label', hint.textContent);
    previous.setAttribute('aria-label', back ? 'Show the problem' : 'Previous slide');
    counter.textContent = (index + 1) + ' / ' + slides.length;
    controls.style.setProperty('--position', (100 * index / (slides.length - 1)) + '%');
    slide.setAttribute('aria-label', 'Slide ' + (index + 1) + '. ' +
      (pair ? pair.children[Number(back)].innerText : slide.querySelector('.hero').innerText));
    if (focusHeading) slide.focus({preventScroll: true});
    window.scrollTo(0, 0);
  }

  function go(index) {
    if (index < 0 || index >= steps.length || index === current) return;
    history.pushState(null, '', steps[index].hash);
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
    if ((event.key === ' ' || event.key === 'Enter') && !event.target.closest('button, a, summary')) {
      event.preventDefault();
      if (!event.repeat) go(current + 1);
      return;
    }
    const destinations = {ArrowRight: current + 1, ArrowLeft: current - 1, Home: 0, End: steps.length - 1};
    if (Object.prototype.hasOwnProperty.call(destinations, event.key)) {
      event.preventDefault();
      go(destinations[event.key]);
    }
  });

  const main = document.querySelector('main');
  let start;
  let lastSwipe = -Infinity;
  main.addEventListener('click', event => {
    if (sources.open || event.target.closest('a,button') || performance.now() - lastSwipe < 350) return;
    if (!window.getSelection()?.isCollapsed) return;
    go(current + 1);
  });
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
    if (Math.abs(dx) >= 56 && Math.abs(dx) > 2 * Math.abs(dy)) { lastSwipe = performance.now(); go(current + (dx < 0 ? 1 : -1)); }
  }, {passive: true});

  if (typeof window !== 'undefined' && window.foundupDeckScore && typeof window.foundupDeckScore.mount === 'function') {
    window.foundupDeckScore.mount({
      container: document.querySelector('.mast'),
      main: document.querySelector('main[data-foundup-id]'),
      insertBefore: sources,
      document: document
    });
  }
  document.body.classList.add('presenting');
  controls.hidden = false;
  render();
})();
