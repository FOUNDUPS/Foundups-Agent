// Decorate existing authorized tiles only. No routing, search or access decisions.
(() => {
  let pending;
  function field(tag, name, value) {
    const element = document.createElement(tag);
    element.className = name;
    element.textContent = value;
    return element;
  }

  function metrics(row) {
    const day = Date.parse(row.as_of + 'T00:00:00Z');
    const age = Date.now() - day;
    const current = row.status === 'assessed' && age >= 0 &&
      Number.isInteger(row.ttl_days) && Math.floor(age / 86400000) <= row.ttl_days;
    const status = current ? 'Assessed' : row.status === 'unreviewed' ? 'Unreviewed' :
      ['stale', 'assessed'].includes(row.status) ? 'Stale' : 'Unknown';
    const priority = Number.isInteger(row.wsp15_mps) && row.wsp15_mps >= 0 ?
      row.wsp15_mps : 'Unknown';
    const cabr = row.cabr_score;
    return [
      ['WSP 15 · advisory priority', priority + ' · ' + status],
      ['CABR', current && Number.isFinite(cabr) && cabr >= 0 && cabr <= 1 ?
        String(cabr) : current ? 'Unknown' : status]
    ];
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
      const frame = field('div', 'fu-face', '');
      const mark = field('strong', '', name.slice(0, 2).toUpperCase());
      mark.setAttribute('aria-hidden', 'true');
      frame.append(mark, field('span', '', 'Artwork pending'));
      frame.style.setProperty('--tone', Array.from(id).reduce((n,c) =>
        (n * 31 + c.charCodeAt(0)) % 360, 0));
      card.prepend(frame);
      const stats = field('dl', 'fu-stats', '');
      links.before(stats);
      function show(row) {
        stats.replaceChildren();
        for (const [key, value] of metrics(row)) {
          const group = field('div', '', '');
          group.append(field('dt', '', key), field('dd', '', value));
          stats.append(group);
        }
      }
      show({});
      pending.then(data => {
        if (!card.isConnected || !data || !Object.hasOwn(data, id)) return;
        const row = data[id] || {};
        show(row);
        if (/^F\d+_[A-Z0-9_]+$/.test(row.f_stage)) {
          card.querySelector('.portfolio-card-badges').append(
            field('span', 'portfolio-badge', row.f_stage.replaceAll('_', ' ')));
        }
        illustrate(frame, row.art).catch(() => {}); // Retain the text fallback.
      });
    }
  };
})();
