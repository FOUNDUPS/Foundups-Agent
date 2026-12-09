/* Present a welcome before the existing Mall boot. Admission remains in the shell. */
(() => {
  const projects = {
    hpc: ['HPC', 'Watch the coalition in action', 'Explore video tiles on WikiTube TV, follow a topic and find your representative.'],
    voteballots: ['Vote', 'Find your representative', 'Search congressional cards and see how to contact the people who represent you.'],
    classaction: ['ClassAction', 'Follow the evidence', 'Read public case materials, explore the timeline and compare the original sources.'],
    mall: ['Play FoundUps', 'Find something to build', 'Explore projects, search the Mall and open a tile to meet the people and ideas behind it.']
  };
  function addPlayStories(panel) {
    const stories = [
      ['foundups', 'What is FoundUps?', 'From an idea to a playable game'],
      ['twin', 'Meet your digital twin', 'A friend who remembers where you left off'],
      ['chickens', 'Chuck Chuck Chickens', 'Can one coop feed four households?'],
      ['mall', 'The Fractal Mall', 'Follow a sound game from tile to ticket'],
      ['kitchen', 'Inside the Kitchen', 'How a request becomes working software']
    ];
    panel.classList.add('play-stories');
    const section = panel.querySelector('section');
    section.querySelector('small').textContent = 'PLAY FOUNDUPS';
    section.querySelector('h1').textContent = 'What would you build?';
    section.querySelector('p').textContent = 'Take a short tour or jump straight into the Mall.';
    const grid = document.createElement('div');
    grid.className = 'story-grid';
    const viewer = document.createElement('dialog');
    viewer.id = 'storyPlayer';
    viewer.setAttribute('aria-labelledby', 'storyName');
    viewer.innerHTML = `
      <header><h2 id="storyName"></h2><button type="button">Close</button></header>
      <video controls playsinline preload="none"></video>
      <div class="private-access" hidden>
        <p>Prospectus access is by individual review. A Mall invitation does not unlock these materials.</p>
        <a href="https://www.linkedin.com/in/openstartup/" target="_blank" rel="noopener noreferrer">Request access on LinkedIn ↗</a>
        <a href="mailto:info@foundups.com?subject=Private%20access%20request&amp;body=Please%20review%20my%20request%20for%20investor%20portal%20access.%0AName%3A%20%0ALinkedIn%20profile%3A%20">Request access by email ↗</a>
        <p>Code redemption is unavailable in this preview. Please do not send financial documents.</p>
      </div>`;
    document.body.append(viewer);
    const video = viewer.querySelector('video');
    const close = () => viewer.close();
    viewer.querySelector('button').onclick = close;
    viewer.onclose = () => {
      clearTimeout(viewer.fadeTimer);
      viewer.classList.remove('ending');
      video.pause();
      video.removeAttribute('src');
      video.replaceChildren();
      video.load();
    };
    video.onended = () => {
      viewer.classList.add('ending');
      viewer.fadeTimer = setTimeout(close, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 450);
    };
    function show(title, slug) {
      viewer.querySelector('h2').textContent = title;
      video.hidden = !slug;
      viewer.querySelector('.private-access').hidden = !!slug;
      viewer.showModal();
      if (!slug) return;
      const track = document.createElement('track');
      track.kind = 'captions';
      track.label = 'English';
      track.srclang = 'en';
      track.src = '/media/mall-intro/' + slug + '.vtt';
      video.append(track);
      video.src = '/media/mall-intro/' + slug + '.mp4';
      video.play().catch(() => { if (viewer.open) video.focus(); });
    }
    stories.forEach(([slug, title, description], i) => {
      const tile = document.createElement('button');
      tile.type = 'button';
      tile.innerHTML = '<span></span><strong></strong><small></small>';
      tile.querySelector('span').textContent = '0' + (i + 1) + '   ▶';
      tile.querySelector('strong').textContent = title;
      tile.querySelector('small').textContent = description;
      tile.onclick = () => show(title, slug);
      grid.append(tile);
    });
    const access = document.createElement('button');
    access.type = 'button';
    access.className = 'investor';
    access.textContent = 'Investor portal';
    access.onclick = () => show('Investor portal');
    grid.append(access);
    section.querySelector('.enter').before(grid);
  }

  window.mallWelcome = (scope, memberId) => {
    if (!Object.hasOwn(projects, scope) || document.getElementById('mallWelcome')) return Promise.resolve();
    const [name, heading, summary] = projects[scope];
    const key = memberId && JSON.stringify(['mall-intro-v1', memberId, scope]);
    const panel = document.createElement('dialog');
    panel.id = 'mallWelcome';
    panel.setAttribute('aria-labelledby','welcomeTitle');
    panel.innerHTML = `
      <header><a href="https://foundups.com/"><img src="/logo-dog.png" alt="">Enter Play FoundUps</a>
      <button type="button" aria-label="Close introduction">Close</button></header>
      <section><small></small><h1 id="welcomeTitle"></h1><p></p>
      <button type="button" class="enter">Enter Mall ↗</button>
      <label><input type="checkbox"> Auto-enter Mall</label></section>
      <form role="search"><input type="search" aria-label="Search this Mall" maxlength="100" required>
      <button>Search</button><button type="button" class="talk" aria-label="Engage 0102"><img alt="" src="/logo-dog.png"></button></form>`;
    const find = s => panel.querySelector(s);
    find('small').textContent = name + '  /  A FoundUp of FoundUps';
    find('h1').textContent = heading;
    find('p').textContent = summary;
    find('input[type=search]').placeholder = 'Search ' + name;
    if (scope === 'mall') addPlayStories(panel);
    const toggle = find('input[type=checkbox]');
    find('label').hidden = !key;
    try { toggle.checked = !!key && localStorage.getItem(key) === 'on'; }
    catch { find('label').hidden = true; }
    toggle.onchange = () => {
      try { localStorage.setItem(key, toggle.checked ? 'on' : 'off'); }
      catch { toggle.checked = false; toggle.disabled = true; }
    };
    const about = document.createElement('button');
    about.id = 'mallWelcomeAbout';
    about.textContent = 'About';
    about.onclick = () => panel.showModal();
    document.body.append(panel);
    document.querySelector('.mall-header')?.append(about);
    find('header button').onclick = find('.enter').onclick = () => panel.close();
    let ready;
    const entered = new Promise(resolve => { ready = resolve; });
    panel.onclose = () => ready();
    const run = async (action) => {
      panel.close();
      await entered;
      await window.mallWelcomeMounted;
      action();
    };
    find('.talk').onclick = () => run(() => window.redDog?.openConversation?.() ?? undefined);
    find('form').onsubmit = event => {
      event.preventDefault();
      const query = find('input[type=search]').value.trim();
      if (!query) return;
      run(() => {
        const field = window.mallTileField;
        if (scope === 'hpc' || scope === 'voteballots') field.setScopedPhoneQuery(query);
        else field.searchCatalog(query);
        window.mallStateRestore?.save();
      });
    };
    if (toggle.checked) ready();
    else panel.showModal();
    return entered;
  };
})();
