// Local, opt-in QA recognizer. The host owns request identity and deliberate-action
// provenance. A touch, DOM focus change or provider event alone cannot establish them.
// Numeric QA defaults, not product policy: 15s per cycle, 60s between qualifying
// returns, 5min cooldown. Deadlines are inclusive, cooldown ends at equality.
const cycleMs = 15000, repeatMs = 60000, cooldownMs = 300000;
const gestures = new Set(['scroll-touch', 'scroll-wheel', 'scroll-key']);
const returnActions = new Set(['tap', 'click', 'keyboard']);

export function createOlderPageProbe(now, onFinding) {
  let active, previous, cooldownUntil, watermark, lastTime;

  function reset() {
    active = previous = null;
    cooldownUntil = watermark = 0;
    lastTime = -Infinity;
  }
  reset();

  function interrupt() {
    active = previous = null;
  }

  // Both handles must be opaque, session-local symbols. Never serialize them
  // or retain text, paths, identities, pointer coordinates, or event objects.
  function matches(episode, scope, target) {
    return episode && episode.scope === scope && episode.target === target;
  }

  function observe(event) {
    const time = now();
    if (!Number.isFinite(time) || time < lastTime) { reset(); return; }
    lastTime = time;
    if (active && time - active.start > cycleMs) interrupt();
    if (previous && time - previous.time > repeatMs) previous = null;

    const own = key => {
      const d = event && Object.getOwnPropertyDescriptor(event, key);
      return d && Object.prototype.hasOwnProperty.call(d, 'value') ? d.value : undefined;
    };
    const kind = own('kind');
    if (kind === 'interrupt') { interrupt(); return; }
    const scope = own('scope'), target = own('target'), serial = own('serial');
    if (typeof scope !== 'symbol' || typeof target !== 'symbol' || !Number.isSafeInteger(serial) || serial < 1) {
      interrupt(); return;
    }
    if (kind === 'request') {
      if (serial <= watermark) {
        if (active && serial === active.serial && (!matches(active, scope, target) || own('surface') !== 'older-page')) interrupt();
        return;
      }
      watermark = serial;
      if (time < cooldownUntil) return;
      if (active || !matches(previous, scope, target)) interrupt();
      if (own('surface') !== 'older-page') { interrupt(); return; }
      active = { serial, scope, target, start: time, loaded: false, gesture: null, departed: false };
      return;
    }
    if (!active || serial !== active.serial) return;
    if (!matches(active, scope, target)) { interrupt(); return; }
    if (kind === 'page-result' && !active.departed && own('surface') === 'older-page' && own('result') === 'loaded') {
      active.loaded = true; return;
    }
    if (kind === 'intent' && !active.departed && own('surface') === 'older-page' && gestures.has(own('gesture'))) {
      if (active.gesture && active.gesture !== own('gesture')) { interrupt(); return; }
      active.gesture = own('gesture'); return;
    }
    if (kind === 'departure' && active.loaded && active.gesture && own('from') === 'older-page' &&
        own('to') === 'caller' && own('cause') === 'owner-confirmed-no-action') {
      active.departed = true; return;
    }
    if (kind !== 'return' || !active.departed || own('from') !== 'caller' || own('to') !== 'older-page' ||
        !returnActions.has(own('action')) || own('explicit') !== true) {
      interrupt(); return;
    }

    const gesture = active.gesture, action = own('action');
    // WSP 102 gesture cost is a model, not an observed action count. Accept
    // only complete bounded fixture aggregates (local QA cap 100 per term).
    // Never request or store pointer trajectories or personal reach estimates.
    const n = own('n'), d = own('d'), z = own('z'), r = own('r');
    const count = value => Number.isSafeInteger(value) && value >= 0 && value <= 100;
    const cost = own('modeled') === true && count(n) && n > 0 && Number.isFinite(d) &&
      d >= 0 && d <= 100 && count(z) && count(r) ? n + 2*d + 2*z + r : null;
    active = null;
    if (matches(previous, scope, target)) {
      previous = null;
      cooldownUntil = time + cooldownMs;
      onFinding({ action: 'Possible repeated older-page exit', precedingGesture: gesture,
        transition: 'older-page → caller', returnAction: action, interactionCost: cost,
        provenance: 'synthetic', confidence: 'advisory' });
    } else previous = { scope, target, time };
  }
  return { observe, interrupt, reset };
}
