/** Bounded replay DATA validation. Provenance fields are not cryptographic trust. */
export const VERSION = 'layer-command-replay-view-1';
export const MAX_BYTES = 2 * 1024 * 1024;
const teams = ['A', 'B'];
const kinds = ['armor', 'rover', 'scout', 'support'];
const check = (ok, message) => { if (!ok) throw new Error(message); };
const object = x => x !== null && typeof x === 'object' && !Array.isArray(x) && [Object.prototype, null].includes(Object.getPrototypeOf(x));
const keys = (x, names) => object(x) && Object.keys(x).sort().join('|') === [...names].sort().join('|');
const number = (x, low = 0, high = 1) => typeof x === 'number' && Number.isFinite(x) && x >= low && x <= high;
const integer = (x, low, high) => Number.isInteger(x) && number(x, low, high);
const pair = x => keys(x, teams) && teams.every(team => integer(x[team], 0, 1000000));
function freeze(x) { if (x && typeof x === 'object') { Object.values(x).forEach(freeze); Object.freeze(x); } return x; }

export function validateReplay(value) {
  check(keys(value, ['version', 'perspective', 'ruleset', 'horizon', 'objective', 'frames', 'provenance']), 'Unsupported replay fields. Export a single perspective again.');
  check(value.version === VERSION && value.ruleset === 'layer-command-arena-1', 'Unsupported replay version or ruleset.');
  check([...teams, 'referee'].includes(value.perspective), 'Invalid exported perspective.');
  check(integer(value.horizon, 1, 60), 'Invalid replay horizon.');
  check(keys(value.objective, ['x', 'y', 'radius']) && ['x', 'y', 'radius'].every(k => number(value.objective[k])) && value.objective.radius > 0, 'Invalid normalized objective.');
  check(keys(value.provenance, ['input_sha256', 'arena_sha256', 'exporter_sha256', 'verification']) && value.provenance.verification === 'OWNER_REPLAY_VERIFIED' && ['arena_sha256', 'exporter_sha256'].every(k => typeof value.provenance[k] === 'string' && /^[a-f0-9]{64}$/.test(value.provenance[k])) && (value.perspective === 'referee' ? typeof value.provenance.input_sha256 === 'string' && /^[a-f0-9]{64}$/.test(value.provenance.input_sha256) : value.provenance.input_sha256 === null), 'Invalid export provenance fields. Player exports must withhold the hidden-state fingerprint.');
  check(Array.isArray(value.frames) && value.frames.length >= 2 && value.frames.length <= value.horizon + 1, 'Expected 2–61 complete replay frames.');
  const identities = new Map();
  for (const [index, frame] of value.frames.entries()) {
    check(keys(frame, ['turn', 'ended', 'winner', 'scores', 'units', 'material', 'events']), 'Unexpected frame fields. Hidden referee data is not accepted.');
    check(frame.turn === index && typeof frame.ended === 'boolean' && pair(frame.scores), 'Invalid frame sequence or score.');
    check(index === value.frames.length - 1 ? frame.ended && [...teams, 'draw'].includes(frame.winner) : !frame.ended && frame.winner === null, 'Invalid terminal frame.');
    if (frame.ended) check(frame.winner === (frame.scores.A === frame.scores.B ? 'draw' : frame.scores.A > frame.scores.B ? 'A' : 'B'), 'Winner does not match the public score.');
    check(value.perspective === 'referee' ? pair(frame.material) : integer(frame.material, 0, 1000000), 'Material must match the exported perspective.');
    check(Array.isArray(frame.events) && frame.events.length <= 64 && frame.events.every(x => typeof x === 'string' && x.length <= 300), 'Invalid or oversized event list.');
    check(Array.isArray(frame.units) && frame.units.length <= 16, 'Too many units in frame.');
    const seen = new Set();
    for (const unit of frame.units) {
      check(keys(unit, ['id', 'team', 'kind', 'x', 'y', 'hp', 'max_hp']), 'Unexpected unit fields.');
      check(typeof unit.id === 'string' && /^[AB][0-9]{1,3}$/.test(unit.id) && teams.includes(unit.team) && unit.id.startsWith(unit.team) && kinds.includes(unit.kind) && !seen.has(unit.id), 'Invalid or duplicate unit identity.');
      check(number(unit.x) && number(unit.y) && number(unit.max_hp, 0.000001, 1000000) && number(unit.hp, 0, unit.max_hp), 'Invalid unit position or health.');
      check(value.perspective === 'referee' || unit.hp > 0, 'Player exports cannot contain destroyed units.');
      const identity = `${unit.team}:${unit.kind}:${unit.max_hp}`;
      check(!identities.has(unit.id) || identities.get(unit.id) === identity, 'Unit identity changed during replay.');
      identities.set(unit.id, identity); seen.add(unit.id);
    }
  }
  return freeze(structuredClone(value));
}

export function parseReplay(text) {
  check(typeof text === 'string' && new TextEncoder().encode(text).length <= MAX_BYTES, 'Replay file exceeds the 2 MiB limit.');
  let data;
  try { data = JSON.parse(text); } catch { throw new Error('Replay is not valid JSON.'); }
  return validateReplay(data);
}

export function frameIndex(index, delta, count) {
  check(Number.isInteger(index) && Number.isInteger(delta) && integer(count, 1, 61), 'Invalid playback position.');
  return Math.max(0, Math.min(count - 1, index + delta));
}
