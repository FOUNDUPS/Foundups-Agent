'use strict';

const assert = require('assert');
const Module = require('module');
const path = require('path');
const root = path.resolve(__dirname, '../../..');
const load = Module._load;
let extension;
try {
  Module._load = function(request, ...args) {
    return request === 'vscode' ? {
      workspace: { workspaceFolders: [{ uri: { fsPath: root } }] }, window: {}
    } : load.call(this, request, ...args);
  };
  extension = require('../extension');
} finally {
  Module._load = load;
}

function firstMatch(request) {
  return extension.skillzWardrobeRolodexContext(root, request, 12000)
    .split('\n').find(line => line.startsWith('- '));
}

for (const [request, skill] of [
  ['check the Kitchen', 'foundups-kitchen'],
  ['check the kitchen for rules update', 'foundups-kitchen'],
  ['update Kitchen rules', 'foundups-kitchen'],
  ['00A closeout archive', 'foundups-kitchen'],
  ['claim a Mosh Pit ticket', 'foundups-kitchen'],
  ['reconcile the Kitchen Menu', 'foundups-kitchen'],
  ['resume FoundUps work', 'foundups-work'],
  ['prepare a FoundUp pitch deck', 'foundup-pitch-package'],
  ['resolve a contact by alias', 'contact_memory']
]) {
  assert(firstMatch(request).startsWith('- .claude/skills/' + skill + '/SKILL.md '), request);
}
for (const request of ['process YouTube comments', 'open the kitchen window']) {
  assert(!firstMatch(request).includes('foundups-kitchen'), request);
}

const fixture = { holoResult: { output: 'Offline fixture', quality: 'fixture' } };
const pointer = 'Advisory work skill: .claude/skills/foundups-kitchen/SKILL.md';
assert(extension.buildBoundedRepoContext('wsp_holo', 'check the Kitchen', fixture).text.includes(pointer));
assert(!extension.buildBoundedRepoContext('none', 'check the Kitchen', fixture).text.includes(pointer));

for (const [request, ceiling] of [['check Kitchen', 'READ_ONLY'], ['claim a Mosh Pit ticket', 'PROPOSAL']]) {
  const classification = extension.classifyTaskForRedDog(request, 'auto', 'default');
  assert.strictEqual(classification.conversationPlane.effect_ceiling, ceiling);
  const mode = extension.resolveAutoContextMode(classification, 'auto');
  assert(extension.buildBoundedRepoContext(mode, request, fixture).text.includes('foundups-kitchen/SKILL.md'), request);
}
