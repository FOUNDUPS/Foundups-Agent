/** Execute gotjunk-mall-adapter.js in Node VM against synthetic fixtures.
 * Controlled DOM/storage only: no network, live Firebase, or production cutover.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const memberDir = dirname(dirname(fileURLToPath(import.meta.url)));
const repoRoot = dirname(dirname(memberDir));
const plain = v => JSON.parse(JSON.stringify(v));
const adapterSource = readFileSync(join(memberDir, 'js/gotjunk-mall-adapter.js'), 'utf8');
const entryHtml = readFileSync(join(memberDir, 'foundup.html'), 'utf8');
const syntheticFixture = JSON.parse(
  readFileSync(
    join(repoRoot, 'modules/foundups/gotjunk/tests/fixtures/gotjunk2_synthetic_fixture.json'),
    'utf8'
  )
);

function createFakeDom(search) {
  const headChildren = [];
  const elementsById = Object.create(null);

  function makeElement(tagName) {
    const attrs = Object.create(null);
    const children = [];
    const listeners = Object.create(null);
    let innerHtmlValue = '';
    const el = {
      tagName: tagName.toUpperCase(),
      className: '',
      id: '',
      textContent: '',
      parentNode: null,
      children,
      setAttribute(k, v) {
        attrs[k] = String(v);
        if (k === 'id') elementsById[String(v)] = el;
      },
      getAttribute(k) {
        return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null;
      },
      appendChild(child) {
        child.parentNode = el;
        children.push(child);
        if (child.id) elementsById[child.id] = child;
        return child;
      },
      insertBefore(newChild, refChild) {
        newChild.parentNode = el;
        const idx = children.indexOf(refChild);
        if (idx >= 0) children.splice(idx, 0, newChild);
        else children.push(newChild);
        return newChild;
      },
      remove() {
        if (!el.parentNode) return;
        const idx = el.parentNode.children.indexOf(el);
        if (idx >= 0) el.parentNode.children.splice(idx, 1);
        el.parentNode = null;
      },
      addEventListener(type, fn) {
        if (!listeners[type]) listeners[type] = [];
        listeners[type].push(fn);
      },
      dispatchClick(target) {
        for (const fn of listeners.click || []) fn({ target });
      },
      querySelector(selector) {
        if (selector === '[data-gotjunk-adapter-root]') {
          return children.find(c => c.getAttribute('data-gotjunk-adapter-root') !== null) || null;
        }
        if (selector === '.entry-footer') {
          return children.find(c => c.className === 'entry-footer') || null;
        }
        return null;
      },
      get innerHTML() {
        return innerHtmlValue;
      },
      set innerHTML(val) {
        innerHtmlValue = String(val);
      },
      get styleSheetText() {
        return el.textContent;
      }
    };
    return el;
  }

  const head = makeElement('head');
  head.appendChild = function(child) {
    child.parentNode = head;
    headChildren.push(child);
    if (child.id) elementsById[child.id] = child;
    return child;
  };

  const doc = {
    head,
    createElement: makeElement,
    getElementById: id => elementsById[id] || null
  };

  const win = {
    location: { search: search || '' },
    document: doc
  };

  const ctx = vm.createContext({
    window: win,
    document: doc,
    URLSearchParams,
    Object,
    Array,
    String,
    Boolean,
    Error
  });
  vm.runInContext(adapterSource, ctx, { filename: 'gotjunk-mall-adapter.js' });
  return { adapter: win.gotJunkMallAdapter, doc, headChildren, makeElement };
}

// 1. Verify foundup.html wires script without hardcoded live /f/ hrefs
assert.ok(entryHtml.includes('js/gotjunk-mall-adapter.js'), 'foundup.html loads gotjunk-mall-adapter.js');
assert.ok(entryHtml.includes('window.gotJunkMallAdapter.maybeMount(container, item)'), 'foundup.html invokes maybeMount');
assert.ok(!entryHtml.includes('href="/f/'), 'foundup.html preserves route-truth assertion');

// 2. Default-OFF fallback mounts nothing on gotjunk_001
{
  const { adapter, makeElement } = createFakeDom('?id=gotjunk_001');
  const state = adapter.getState();
  assert.equal(state.mode, 'gotjunk1_fallback');
  assert.equal(state.enabled, false);
  assert.equal(state.foundupId, 'gotjunk_001');
  assert.equal(state.routingPrefix, '/f/gotjunk_001');
  assert.equal(state.legacyStorage.db, 'got-junk-pwa');
  assert.equal(state.legacyStorage.store, 'captured_items');

  const container = makeElement('div');
  const footer = makeElement('div');
  footer.className = 'entry-footer';
  container.appendChild(footer);

  const res = adapter.maybeMount(container, { foundup_id: 'gotjunk_001', name: 'GotJunk' });
  assert.deepEqual(plain(res), { mounted: false, reason: 'legacy_fallback' });
  assert.equal(container.querySelector('[data-gotjunk-adapter-root]'), null);
}

// 3. Opt-in (?adapter=gotjunk2) mounts ONLY on gotjunk_001, injects 44px touch CSS, filters categories, and supports UI rollback click
{
  const { adapter, headChildren, makeElement } = createFakeDom('?id=gotjunk_001&adapter=gotjunk2');
  assert.equal(adapter.isEnabled(), true);
  assert.equal(adapter.getState().mode, 'gotjunk2_adapter');

  const container = makeElement('div');
  const footer = makeElement('div');
  footer.className = 'entry-footer';
  container.appendChild(footer);

  // Refuses non-GotJunk tenant
  assert.deepEqual(
    plain(adapter.maybeMount(container, { foundup_id: 'move2japan', name: 'Move2Japan' })),
    { mounted: false, reason: 'not_gotjunk' }
  );

  // Mounts on gotjunk_001
  const mountRes = adapter.maybeMount(
    container,
    { foundup_id: 'gotjunk_001', name: 'GotJunk' },
    { fixtureData: syntheticFixture }
  );
  assert.deepEqual(plain(mountRes), { mounted: true, mode: 'gotjunk2_adapter', foundupId: 'gotjunk_001' });
  const panel = container.querySelector('[data-gotjunk-adapter-root]');
  assert.ok(panel, 'adapter panel mounted before footer');
  assert.equal(container.children[0], panel);
  assert.equal(container.children[1], footer);

  assert.ok(headChildren.some(el => el.textContent.includes('min-height:44px')), 'mobile 44px touch targets styled');
  assert.ok(panel.innerHTML.includes('Synthetic oak desk'));
  assert.ok(panel.innerHTML.includes('Synthetic cordless drill'));
  assert.ok(panel.innerHTML.includes('/f/gotjunk_001/listings/item-alice-desk'));
  assert.ok(panel.innerHTML.includes(adapter.LEGACY_ENTRY_URL));

  // Filter to 'share' via delegated click
  panel.dispatchClick({
    closest: sel => (sel === '[data-gotjunk-filter]' ? { getAttribute: () => 'share' } : null)
  });
  assert.ok(panel.innerHTML.includes('Synthetic cordless drill'));
  assert.ok(!panel.innerHTML.includes('Synthetic oak desk'));

  // Rollback button click reverts mode & unmounts panel cleanly even with ?adapter=gotjunk2 in search
  panel.dispatchClick({
    closest: sel => (sel === '[data-gotjunk-rollback]' ? { getAttribute: () => '' } : null)
  });
  assert.equal(adapter.isEnabled(), false);
  assert.equal(adapter.getState().mode, 'gotjunk1_fallback');
  assert.equal(container.querySelector('[data-gotjunk-adapter-root]'), null);
}

// 4. Owner isolation, cross-FoundUp denial, and sensitive-field redaction
{
  const { adapter } = createFakeDom('');
  const publicRows = adapter.projectListings(syntheticFixture, {});
  assert.deepEqual(
    plain(publicRows.map(r => r.source_item_id)),
    ['item-alice-desk', 'item-bob-drill']
  );
  for (const row of publicRows) {
    assert.deepEqual(
      plain(Object.keys(row).sort()),
      ['category', 'deep_link', 'foundup_id', 'source_collection', 'source_item_id', 'title']
    );
    const serialized = JSON.stringify(row);
    assert.ok(!serialized.includes('owner_alice') && !serialized.includes('owner_bob'));
    assert.ok(!serialized.includes('35.6') && !serialized.includes('synthetic://'));
  }

  const aliceRows = adapter.projectListings(syntheticFixture, { actorPrincipalId: 'owner_alice' });
  assert.deepEqual(
    plain(aliceRows.map(r => r.source_item_id)),
    ['item-alice-desk', 'item-alice-draft', 'item-alice-offline-1', 'item-alice-alert']
  );
  const bobRows = adapter.projectListings(syntheticFixture, { actorPrincipalId: 'owner_bob' });
  assert.deepEqual(plain(bobRows.map(r => r.source_item_id)), ['item-bob-drill', 'item-bob-private']);

  assert.throws(
    () => adapter.projectListings(syntheticFixture, { foundupId: 'getk_001' }),
    /Cross-FoundUp/
  );
}

// 5. Offline queue dedupe, conflict blocking, and rollback preservation
{
  const { adapter } = createFakeDom('');
  adapter.setOnlineStatus(false);
  const offlineRec = syntheticFixture.records[2];

  const first = adapter.enqueueOfflineCapture(offlineRec);
  assert.equal(first.action, 'enqueued');
  assert.equal(first.state, 'offline_queued');
  assert.equal(first.writes, 0);

  const retry = adapter.enqueueOfflineCapture(offlineRec);
  assert.equal(retry.action, 'deduped');
  assert.equal(retry.state, 'offline_queued');
  assert.equal(retry.retryCount, 1);
  assert.equal(adapter.getState().offlineQueueCount, 1);

  assert.throws(
    () => adapter.enqueueOfflineCapture(Object.assign({}, offlineRec, { owner_uid: 'owner_bob' })),
    /Conflicting/
  );
  assert.throws(
    () => adapter.enqueueOfflineCapture(syntheticFixture.records[6]),
    /Cross-FoundUp/
  );

  adapter.setMode('gotjunk2_adapter');
  const rb = adapter.rollbackToLegacy(null);
  assert.equal(rb.previousMode, 'gotjunk2_adapter');
  assert.equal(rb.currentMode, 'gotjunk1_fallback');
  assert.equal(rb.legacyStoragePreserved, 'got-junk-pwa/captured_items');
  assert.equal(rb.offlineQueueCount, 1);
}

console.log('gotjunk_mall_adapter_vm: all assertions passed');
