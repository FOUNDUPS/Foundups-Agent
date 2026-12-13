(() => {
  "use strict";
  const slides = Array.from(document.querySelectorAll('.slide'));
  const $ = id => document.getElementById(id);
  const stage = $('stage'), back = $('back'), next = $('next'), words = $('words-button');
  const play = $('play'), voice = $('voice'), audio = $('narrator'), status = $('playback-status');
  const durations = JSON.parse(audio.dataset.seconds);
  let index = 0, loaded = -1, playing = false, finished = false, silent = false;
  let timer, deadline = 0, remaining = 0, revision = 0;

  function fromHash() {
    const match = /^#slide-(\d+)$/.exec(location.hash);
    return match ? Math.max(0, Math.min(slides.length - 1, Number(match[1]) - 1)) : 0;
  }
  function controls() {
    const label = playing ? 'Pause' : finished ? 'Replay' : 'Play';
    play.textContent = label;
    play.setAttribute('aria-label', label + (silent ? ' slides' : ' narration'));
    voice.hidden = !silent;
  }
  function pause() {
    if (timer) remaining = Math.max(1, deadline - performance.now());
    clearTimeout(timer);
    timer = null;
    revision++;
    playing = false;
    audio.pause();
    controls();
  }
  function advance() {
    if (!playing) return;
    if (index + 1 < slides.length) {
      show(index + 1);
    } else {
      finished = true;
      pause();
      status.textContent = 'End of presentation.';
    }
  }
  function silentClock() {
    const token = ++revision;
    silent = true;
    audio.pause();
    clearTimeout(timer);
    const ms = remaining || durations[index] * 1000;
    deadline = performance.now() + ms;
    timer = setTimeout(() => {
      if (token !== revision) return;
      timer = null;
      advance();
    }, ms);
    controls();
  }
  function start() {
    playing = true;
    finished = false;
    status.textContent = '';
    controls();
    if (silent) { silentClock(); return; }
    const token = ++revision;
    function fallback(error) {
      if (token !== revision || !playing) return;
      if (error && error.name !== 'NotAllowedError') status.textContent = 'Narration unavailable. Slides will continue.';
      loaded = -1;
      silentClock();
    }
    try {
      if (loaded !== index) {
        audio.pause();
        audio.src = 'audio/' + String(index + 1).padStart(2, '0') + '.mp3';
        loaded = index;
      } else if (audio.ended) {
        audio.currentTime = 0;
      }
      Promise.resolve(audio.play()).catch(fallback);
    } catch (error) { fallback(error); }
  }
  function show(n, {focus = false, write = true} = {}) {
    const to = Math.min(Math.max(n, 0), slides.length - 1);
    const changed = index !== to;
    const resume = playing;
    if (changed) {
      pause();
      loaded = -1;
      remaining = 0;
      status.textContent = '';
      finished = false;
    }
    index = to;
    slides.forEach((slide, pos) => { slide.hidden = pos !== index; });
    back.disabled = index === 0;
    next.disabled = index === slides.length - 1;
    $('count').textContent = (index + 1) + ' / ' + slides.length;
    $('progress').value = index + 1;
    stage.scrollTop = 0;
    if (write) {
      try { history.replaceState(null, '', '#slide-' + (index + 1)); } catch {}
    }
    if (focus) slides[index].querySelector('h1,h2').focus({preventScroll:true});
    if (changed && resume) start();
    else controls();
  }
  function toggle() {
    if (playing) { pause(); return; }
    if (finished) show(0);
    start();
  }
  back.addEventListener('click', () => show(index - 1, {focus:index === 1}));
  next.addEventListener('click', () => show(index + 1, {focus:index === slides.length - 2}));
  play.addEventListener('click', toggle);
  voice.addEventListener('click', () => {
    pause();
    silent = false;
    remaining = 0;
    if (finished) show(0);
    loaded = -1;
    start();
    play.focus({preventScroll:true});
  });
  words.addEventListener('click', () => {
    const hidden = stage.classList.toggle('hide-words');
    words.setAttribute('aria-pressed', String(!hidden));
    stage.scrollTop = 0;
  });
  audio.addEventListener('ended', () => {
    if (playing && !silent && loaded === index && audio.ended) advance();
  });
  audio.addEventListener('error', () => {
    if (!playing || silent || loaded !== index || !audio.error) return;
    loaded = -1;
    status.textContent = 'Narration unavailable. Slides will continue.';
    silentClock();
  });
  addEventListener('hashchange', () => show(fromHash(), {focus:true, write:false}));
  addEventListener('pagehide', pause);
  document.addEventListener('visibilitychange', () => { if (document.hidden && playing) pause(); });
  addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing ||
        e.target.closest('a,input,textarea,select,summary,[contenteditable]')) return;
    if ((e.key === ' ' || e.code === 'Space') && !e.target.closest('button')) {
      e.preventDefault(); toggle(); return;
    }
    const move = {ArrowLeft:index-1, ArrowRight:index+1, Home:0, End:slides.length-1};
    if (!Object.hasOwn(move, e.key)) return;
    e.preventDefault();
    show(move[e.key], {focus:true});
  });
  // A link to a specific slide is a reading position, including a return from chapter 2.
  if (typeof window !== 'undefined' && window.foundupDeckScore && typeof window.foundupDeckScore.mount === 'function') {
    window.foundupDeckScore.mount({
      container: document.querySelector('.bar'),
      main: stage,
      document: document
    });
  }
  show(fromHash(), {write:false});
  if (!document.hidden && !/^#slide-\d+$/.test(location.hash)) start();
})();
