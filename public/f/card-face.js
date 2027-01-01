// Decorate existing authorized tiles only. Use the existing member portal for score access.
(() => {
  let pending;
  function field(tag, name, value) {
    const element = document.createElement(tag);
    element.className = name;
    element.textContent = value;
    return element;
  }

  async function illustrate(frame, art) {
    if (!art || !/^[a-f0-9]{64}$/.test(art.sha256) || !art.alt) return;
    const response = await fetch('/f/art/' + art.sha256 + '.webp', {
      credentials: 'omit', redirect: 'error'
    });
    if (!response.ok) return;
    const bytes = await response.arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    if (Array.from(digest, b => b.toString(16).padStart(2, '0')).join('') !== art.sha256) return;
    const image = new Image();
    image.alt = art.alt;
    const reader = new FileReader();
    reader.onload = () => {
      image.onload = () => {
        if (frame.isConnected) frame.replaceChildren(image);
      };
      image.src = reader.result;
    };
    reader.readAsDataURL(new Blob([bytes], {type: 'image/webp'}));
  }

  window.decorateFoundupCards = function (grid) {
    pending ||= fetch('/f/card-details.json', {credentials:'omit', redirect:'error'})
      .then(r => r.ok ? r.json() : {}).catch(() => ({}));
    for (const links of grid.querySelectorAll('.portfolio-card-links')) {
      const card = links.closest('.portfolio-card');
      if (!card || card.querySelector('.fu-face')) continue;
      const id = links.dataset.foundupId;
      const name = card.querySelector('.portfolio-card-name').textContent;
      const frame = field('button', 'fu-face', '');
      frame.type = 'button';
      frame.setAttribute('aria-label', 'Open details for ' + name);
      frame.setAttribute('aria-haspopup', 'dialog');
      const art = field('span', 'fu-art', 'Artwork pending');
      const title = field('span', 'fu-domain', '');
      const tip = field('span', 'fu-tip', 'View details');
      tip.setAttribute('aria-hidden', 'true');
      frame.append(art, title, tip);
      frame.style.setProperty('--tone', Array.from(id).reduce((n,c) =>
        (n * 31 + c.charCodeAt(0)) % 360, 0));
      card.prepend(frame);
      const summary = card.querySelector('.portfolio-card-summary');
      const description = summary.textContent;
      const gate = field('a', 'fu-gate', 'Score: Members only');
      gate.href = window.mallVideoProjection.memberPortalUrl();
      links.before(gate);
      const panel = document.createElement('dialog');
      panel.className = 'fu-detail';
      panel.setAttribute('aria-label', name);
      const close = field('button', 'fu-close', 'Back to cards');
      close.type = 'button';
      close.onclick = () => panel.close();
      const capability = field('p', 'fu-capability', '');
      panel.append(close, field('h2', '', name), capability,
        field('p', '', description), gate.cloneNode(true));
      card.append(panel);
      frame.onclick = () => panel.showModal();
      panel.onclose = () => frame.focus({preventScroll:true});
      frame.onkeydown = e => {
        if (e.key === 'Escape') tip.hidden = true;
      };
      frame.onblur = frame.onmouseleave = () => { tip.hidden = false; };
      pending.then(data => {
        if (!card.isConnected || !data || !Object.hasOwn(data, id)) return;
        const row = data[id] || {};
        if (row.domain) title.textContent = row.domain;
        if (row.capability) {
          capability.textContent = row.capability;
          tip.textContent = row.capability;
        }
        illustrate(art, row.art).catch(() => {});
      });
    }
  };
})();
