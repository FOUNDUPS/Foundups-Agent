/* Present a welcome before the existing Mall boot. Admission remains in the shell. */
(() => {
  const projects = {
    hpc: ['HPC', 'Watch the coalition in action', 'Explore video tiles on WikiTube TV, follow a topic and find your representative.'],
    voteballots: ['Vote', 'Find your representative', 'Search congressional cards and see how to contact the people who represent you.'],
    classaction: ['ClassAction', 'Follow the evidence', 'Read public case materials, explore the timeline and compare the original sources.'],
    mall: ['Play FoundUps', 'Find something to build', 'Explore projects, search the Mall and open a tile to meet the people and ideas behind it.']
  };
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
