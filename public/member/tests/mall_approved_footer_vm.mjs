/** Node VM tests for the approved-public-entries-only Mall footer component.
 * Exercises real public/member/js/mall-approved-footer.js against real
 * public/f/public_catalog.json and modules/foundups/foundup_registry.json.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '../../..');
const footerSource = fs.readFileSync(path.join(repoRoot, 'public/member/js/mall-approved-footer.js'), 'utf8');
const projectionSource = fs.readFileSync(path.join(repoRoot, 'public/member/js/mall-video-projection.js'), 'utf8');
const publicCatalog = JSON.parse(fs.readFileSync(path.join(repoRoot, 'public/f/public_catalog.json'), 'utf8'));
const registry = JSON.parse(fs.readFileSync(path.join(repoRoot, 'modules/foundups/foundup_registry.json'), 'utf8'));

class Element {
  constructor(tagName = 'div', doc = null) {
    this.tagName = tagName.toUpperCase();
    this.doc = doc;
    this.children = [];
    this.parentElement = null;
    this.attributes = {};
    this.dataset = {};
    this.style = {};
    this.className = '';
    this.id = '';
    this.textContent = '';
    this.href = '';
    this.target = '';
    this.rel = '';
    this.type = '';
    this.hidden = false;
    this.open = false;
    this.focused = false;
    this.listeners = new Map();
  }
  setAttribute(k, v) { this.attributes[k] = String(v); }
  getAttribute(k) { return this.attributes[k] ?? null; }
  append(...nodes) {
    for (const node of nodes) {
      if (!node) continue;
      node.parentElement = this;
      this.children.push(node);
    }
  }
  appendChild(node) { this.append(node); return node; }
  replaceChildren(...nodes) { this.children = []; this.append(...nodes); }
  remove() {
    if (this.parentElement) {
      this.parentElement.children = this.parentElement.children.filter(c => c !== this);
      this.parentElement = null;
    }
  }
  addEventListener(type, fn) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(fn);
  }
  async dispatch(type, event = {}) {
    const ev = { target: this, preventDefault() {}, ...event };
    for (const fn of this.listeners.get(type) || []) await fn(ev);
  }
  click() { return this.dispatch('click'); }
  focus() { this.focused = true; if (this.doc) this.doc.activeElement = this; }
  showModal() { this.open = true; this.hidden = false; }
  close() { this.open = false; }
  querySelectorAll(selector) {
    const matches = [];
    const walk = node => {
      for (const child of node.children) {
        if (selector.startsWith('.') && child.className.split(/\s+/).includes(selector.slice(1))) {
          matches.push(child);
        } else if (selector.startsWith('#') && child.id === selector.slice(1)) {
          matches.push(child);
        } else if (child.tagName.toLowerCase() === selector.toLowerCase()) {
          matches.push(child);
        }
        walk(child);
      }
    };
    walk(this);
    return matches;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}

function createHarness({ href = 'https://play.foundups.com/member/', scope = '' } = {}) {
  const doc = {
    documentElement: { dataset: scope ? { mallVideoScope: scope } : {} },
    activeElement: null,
    createElement(tag) { return new Element(tag, doc); },
  };
  doc.body = new Element('body', doc);
  const wrapper = new Element('div', doc);
  wrapper.className = 'mall-tile-field-wrapper';
  doc.body.appendChild(wrapper);

  doc.getElementById = id => {
    if (id === 'body') return doc.body;
    return doc.body.querySelector('#' + id);
  };
  doc.querySelector = sel => doc.body.querySelector(sel);
  doc.querySelectorAll = sel => doc.body.querySelectorAll(sel);

  const pageUrl = new URL(href);
  const win = {
    location: pageUrl,
    document: doc,
    URL,
    URLSearchParams,
    matchMedia: () => ({ matches: false, addEventListener() {} }),
    addEventListener() {},
  };

  const context = vm.createContext({
    window: win,
    document: doc,
    URL,
    URLSearchParams,
    console,
  });
  vm.runInContext(projectionSource, context);
  vm.runInContext(footerSource, context);
  return { win, doc, wrapper, api: win.mallApprovedFooter };
}

let passed = 0;
async function check(name, fn) {
  await fn();
  passed++;
  console.log('PASS', name);
}

await check('renders committed approved public catalog with Check out our FoundUps heading and Enter Play FoundUps pop-ups', async () => {
  const { doc, wrapper, api } = createHarness();
  const footer = await api.mount({
    fetch: async () => ({ ok: true, json: async () => publicCatalog }),
  });
  assert.ok(footer, 'footer should mount');
  assert.equal(footer.parentElement, wrapper);
  assert.equal(doc.getElementById('mallApprovedFooterTitle').textContent, 'Check out our FoundUps');

  const tiles = footer.querySelectorAll('.mall-approved-footer-tile');
  assert.equal(tiles.length, publicCatalog.entities.length);
  const renderedIds = tiles.map(t => t.dataset.approvedFoundupId);
  assert.deepEqual(renderedIds, publicCatalog.entities.map(e => e.foundup_id));

  for (const tile of tiles) {
    await tile.click();
    const dialog = doc.getElementById('mallApprovedFooterDialog');
    assert.equal(dialog.open, true);
    const enter = dialog.querySelector('.mall-approved-popup-enter');
    assert.equal(enter.textContent, 'Enter Play FoundUps');
    if (tile.dataset.approvedFoundupId === 'classaction') {
      assert.equal(enter.href, '/member/?foundup=classaction');
    } else {
      assert.ok(enter.href.startsWith('/member/?enter=') || enter.href.startsWith('https://'), enter.href);
    }
    dialog.querySelector('.mall-approved-popup-close').click();
    assert.equal(dialog.open, false);
    assert.equal(tile.focused, true);
  }
});

await check('excludes all hidden/blocked/unapproved registry entries including the_affair and hidden getk', () => {
  const { api } = createHarness();
  const approved = api.selectApprovedPublicEntries(registry);
  const ids = new Set(approved.map(e => e.foundup_id));
  for (const blocked of ['the_affair', 'getk', 'ride', 'shop', 'layer_command', 'labs', 'agent_market', 'memory_horizon', 'pfmall']) {
    assert.equal(ids.has(blocked), false, `${blocked} must be excluded`);
  }
  for (const expected of ['gotjunk_001', 'kosei', 'holoindex_prod_01', 'esingularity_001', 'move2japan', 'classaction', 'hpc']) {
    assert.equal(ids.has(expected), true, `${expected} should be included`);
  }
});

await check('getk is excluded when hidden and allowed only when explicitly public and approved; the_affair is always excluded', () => {
  const { api } = createHarness();
  const filtered = api.selectApprovedPublicEntries({
    entities: [
      { foundup_id: 'the_affair', display_name: 'The Huang Affair', portfolio_status: 'portfolio_candidate', public_surface_status: 'listed' },
      { foundup_id: 'getk', display_name: 'GetK', portfolio_status: 'portfolio_candidate', public_surface_status: 'hidden' },
      { foundup_id: 'blocked_item', display_name: 'Blocked', portfolio_status: 'portfolio_ready', blocked: true },
      { foundup_id: 'unapproved_item', display_name: 'Unapproved', portfolio_status: 'portfolio_ready', approved: false },
      { foundup_id: 'not_listed_item', display_name: 'Unlisted', portfolio_status: 'portfolio_ready', mall_entry_status: 'not_listed' },
      { foundup_id: '__proto__', display_name: 'Proto', portfolio_status: 'portfolio_ready' },
      {
        foundup_id: 'valid_item',
        display_name: 'Valid Public',
        portfolio_status: 'portfolio_ready',
        public_surface_status: 'listed',
        website_url: 'javascript:alert(1)',
        videos: ['private'],
        creator_id: 'secret_creator',
      },
    ],
  });
  assert.deepEqual(Array.from(filtered, e => e.foundup_id), ['valid_item']);
  assert.equal(filtered[0].website_url, null);
  assert.equal('videos' in filtered[0], false);
  assert.equal('creator_id' in filtered[0], false);

  const publicGetk = api.selectApprovedPublicEntries([
    { foundup_id: 'getk', display_name: 'GetK', portfolio_status: 'portfolio_ready', public_surface_status: 'listed' },
  ]);
  assert.deepEqual(Array.from(publicGetk, e => e.foundup_id), ['getk']);
});

await check('rejects non-play origin Enter Play FoundUps links cleanly to https://play.foundups.com', () => {
  const { doc, api } = createHarness({ href: 'https://foundups.com/member/' });
  const footer = api.renderApprovedFooter(doc.querySelector('.mall-tile-field-wrapper'), publicCatalog);
  const tile = footer.querySelector('.mall-approved-footer-tile');
  tile.click();
  const enter = doc.getElementById('mallApprovedFooterDialog').querySelector('.mall-approved-popup-enter');
  assert.equal(enter.textContent, 'Enter Play FoundUps');
  assert.ok(enter.href.startsWith('https://play.foundups.com/'), enter.href);
});

await check('preserves WikiTube scoped surfaces (hpc and voteballots) by refusing to mount', async () => {
  for (const scope of ['hpc', 'voteballots']) {
    const { doc, api } = createHarness({ scope });
    const mounted = await api.mount({ catalog: publicCatalog });
    assert.equal(mounted, null);
    assert.equal(doc.getElementById('mallApprovedFooter'), null);
  }
});

await check('fails closed when /f/public_catalog.json fetch fails or returns non-OK', async () => {
  const { doc, api } = createHarness();
  assert.equal(await api.mount({ fetch: async () => ({ ok: false, status: 503 }) }), null);
  assert.equal(await api.mount({ fetch: async () => { throw new Error('network'); } }), null);
  assert.equal(doc.getElementById('mallApprovedFooter'), null);
});

await check('Escape/cancel closes pop-up and restores focus to originating tile', async () => {
  const { doc, api } = createHarness();
  const footer = api.renderApprovedFooter(doc.querySelector('.mall-tile-field-wrapper'), publicCatalog);
  const tile = footer.querySelector('.mall-approved-footer-tile');
  await tile.click();
  const dialog = doc.getElementById('mallApprovedFooterDialog');
  assert.equal(dialog.open, true);
  tile.focused = false;
  await dialog.dispatch('cancel');
  assert.equal(dialog.open, false);
  assert.equal(tile.focused, true);
});

console.log(`Mall approved footer runtime: ${passed} passed.`);
