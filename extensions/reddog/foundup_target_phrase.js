'use strict';

const QUANTIFIERS = new Set([
  'all', 'another', 'any', 'both', 'each', 'every', 'few', 'fewer', 'less',
  'many', 'more', 'multiple', 'no', 'one', 'other', 'several', 'some', 'two'
]);
const BEFORE_RELATIONS = new Set([
  'a', 'an', 'as', 'existing', 'is', 'new', 'our', 'registered', 'the', 'this',
  'which', ...QUANTIFIERS
]);
const BRIDGE_RELATIONS = new Set([',', 'as', 'is', 'which']);
const AFTER_SKIP = new Set(['as', 'called', 'known', 'named']);
const DETERMINERS = new Set(['a', 'an', 'the']);
const STOP_TOKENS = new Set([
  'about', 'after', 'against', 'and', 'at', 'audit', 'before', 'build', 'can',
  'check', 'compare', 'continue', 'could', 'create', 'differs', 'edit', 'explain',
  'fix', 'for', 'from', 'how', 'i', 'if', 'improve', 'in', 'inspect', 'into',
  'let', 'make', 'migrate', 'modify', 'must', 'need', 'of', 'on', 'onto', 'open',
  'or', 'patch', 'please', 'resume', 'review', 'should', 'that', 'then', 'they',
  'to', 'update', 'use', 'using', 'want', 'we', 'what', 'when', 'where', 'who',
  'why', 'will', 'with', 'work', 'working', 'would', 'you'
]);
const EXACT_RE = /[a-z0-9\u3040-\u30ff\u3400-\u9fff]+(?:[._-][a-z0-9\u3040-\u30ff\u3400-\u9fff]+)*/g;
const CLAUSE_TOKEN_RE = /,|[a-z0-9\u3040-\u30ff\u3400-\u9fff]+(?:[._-][a-z0-9\u3040-\u30ff\u3400-\u9fff]+)*/g;
const FOUNDUP_TOKEN_RE = /^found-?ups?$/;

function exactTokens(value) {
  return String(value || '').normalize('NFKC').toLowerCase().match(EXACT_RE) || [];
}

function exactKey(value) {
  return exactTokens(value).join(' ');
}

function normalizedReference(value) {
  return exactTokens(String(value || '').replace(/[_-]+/g, ' ')).join(' ');
}

function buildCandidate(spanTokens) {
  if (!spanTokens.length) return null;
  const raw = spanTokens.join(' ');
  const exact = exactKey(raw);
  if (!exact || DETERMINERS.has(exact)) return null;
  const spaced = normalizedReference(raw);
  const tail = spanTokens.slice();
  while (tail.length && DETERMINERS.has(tail[0])) tail.shift();
  const strippedRaw = tail.length ? tail.join(' ') : raw;
  return {
    exact,
    spaced,
    strippedExact: exactKey(strippedRaw),
    strippedSpaced: normalizedReference(strippedRaw)
  };
}

function backwardSpan(items, foundupIndex) {
  let end = foundupIndex;
  let k = foundupIndex - 1;
  while (k >= 0 && (BEFORE_RELATIONS.has(items[k]) || items[k] === ',')) k -= 1;
  if (
    k < foundupIndex - 1 &&
    k >= 0 &&
    !STOP_TOKENS.has(items[k]) &&
    items[k] !== ',' &&
    items.slice(k + 1, foundupIndex).some((token) => BRIDGE_RELATIONS.has(token))
  ) {
    end = k + 1;
  }
  const span = [];
  for (let idx = end - 1; idx >= 0; idx -= 1) {
    const token = items[idx];
    if (token === ',' || STOP_TOKENS.has(token)) break;
    span.unshift(token);
  }
  return buildCandidate(span);
}

function forwardSpan(items, foundupIndex) {
  let idx = foundupIndex + 1;
  while (idx < items.length && AFTER_SKIP.has(items[idx])) idx += 1;
  const span = [];
  for (; idx < items.length; idx += 1) {
    const token = items[idx];
    if (token === ',' || STOP_TOKENS.has(token) || FOUNDUP_TOKEN_RE.test(token)) break;
    span.push(token);
  }
  return buildCandidate(span);
}

function extractTargetPhrases(taskText) {
  const text = String(taskText || '').normalize('NFKC').toLowerCase();
  const clauses = text.split(/[!?;\n]+|\.(?=\s|$)/g);
  const candidates = [];
  const seen = new Set();
  for (const clause of clauses) {
    const items = clause.match(CLAUSE_TOKEN_RE) || [];
    for (let idx = 0; idx < items.length; idx += 1) {
      if (!FOUNDUP_TOKEN_RE.test(items[idx])) continue;
      for (const candidate of [backwardSpan(items, idx), forwardSpan(items, idx)]) {
        if (!candidate) continue;
        const key = candidate.exact + '\0' + candidate.strippedExact;
        if (!seen.has(key)) {
          seen.add(key);
          candidates.push(candidate);
        }
      }
    }
  }
  return candidates;
}

function referenceNearFoundup(taskText, reference) {
  const refExact = exactKey(reference);
  const refSpaced = normalizedReference(reference);
  if (!refExact && !refSpaced) return false;
  return extractTargetPhrases(taskText).some((target) => (
    target.exact === refExact ||
    target.spaced === refSpaced ||
    target.strippedExact === refExact ||
    target.strippedSpaced === refSpaced
  ));
}

module.exports = { exactKey, extractTargetPhrases, normalizedReference, referenceNearFoundup };
