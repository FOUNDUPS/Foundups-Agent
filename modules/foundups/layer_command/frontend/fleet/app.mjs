import { CHASSIS, FRAMES, JOB_REWARD, MODULES, ROUTES, SITES, WORKSHOP_COST,
  duelView, metrics, quoteBuild, resetDuel, runPlan, stepDuel } from './sim.mjs';

const element = id => document.getElementById(id);
const plans = { survey: runPlan('survey'), clinic: runPlan('clinic') };
const names = { rover: 'Supply rover', carrier: 'Survey carrier', drone: 'Survey drone', skiff: 'Island skiff' };
let trace = plans.survey;
let index = 0;
let timer;
let duel = resetDuel();
let selected = null;
let handingOff = false;
const drafts = { A: { frame: 'light', fits: {} }, B: { frame: 'light', fits: {} } };
const defaultFit = { cells: 0, camera: true, cargo: false, bays: 0, endurance: false };
const silhouettes = {
  light: 'M86 34H114L137 16H166V38H145L122 54V66L145 82H166V104H137L114 86H86L63 104H34V82H55L78 66V54L55 38H34V16H63Z',
  medium: 'M89 30H111L140 14H168V34H143L121 50L148 50H184V70H148L121 70L143 86H168V106H140L111 90H89L60 106H32V86H57L79 70H16V50H79L57 34H32V14H60Z',
  heavy: 'M76 32H124L139 19H181V47H150L136 56V64L150 73H181V101H139L124 88H76L61 101H19V73H50L64 64V56L50 47H19V19H61Z',
  wing: 'M100 18L190 77L184 90L112 67L108 91L123 105H77L92 91L88 67L16 90L10 77Z',
  cargoWing: 'M100 13L118 29L124 47L192 63L186 87L119 70L114 94L134 108H66L86 94L81 70L14 87L8 63L76 47L82 29Z',
};
const teamName = { A: 'Blue', B: 'Orange', draw: 'Draw' };
const actionNames = { load: 'Load supplies', deliver: 'Deliver supplies', survey: 'Survey field', deploy: 'Release scout' };
const duelMode = () => element('mode').value === 'duel';
const designMode = () => location.hash === '#design';

function blueprint() {
  const { frame, fits } = drafts[duel.active];
  return { action: 'build', frame, ...(fits[frame] ?? defaultFit) };
}

function quoteText(quote) {
  return `${quote.credits} credits · ${quote.used}/${quote.slots} optional slots · ${quote.energy} energy`;
}

function paintDesign() {
  const order = blueprint();
  const spec = FRAMES[order.frame];
  const player = duel.players[duel.active];
  element('frame').value = order.frame;
  element('frame-role').textContent = spec.role;
  for (const id of ['cells', 'bays']) element(id).value = String(order[id]);
  for (const id of ['camera', 'cargo', 'endurance']) element(id).checked = order[id];
  element('cargo').disabled = order.frame === 'wing';
  element('bays').disabled = spec.bays === 0;
  for (const option of element('bays').options) option.disabled = Number(option.value) > spec.bays;
  element('airframe').setAttribute('aria-label', spec.label + ' silhouette');
  element('silhouette').setAttribute('d', silhouettes[order.frame]);
  element('design-title').textContent = spec.label + ' blueprint';
  element('design-wallet').textContent = teamName[duel.active] + ' · ' + player.credits + ' credits';
  const meter = element('slot-meter');
  const quote = quoteBuild(order);
  const mounted = [
    ...Array(order.cells).fill('Cell'),
    ...(order.endurance ? ['Endurance'] : []),
    ...(order.cargo ? ['Supply'] : []),
    ...Array(order.bays * 2).fill('Bay'),
  ];
  element('mounts').replaceChildren(...Array.from({ length: spec.slots }, (_, index) => {
    const slot = document.createElement('li');
    slot.textContent = mounted[index] ?? 'Open';
    slot.classList.toggle('installed', index < mounted.length);
    return slot;
  }));
  element('design-quote').textContent = quoteText(quote);
  meter.max = quote.slots;
  meter.value = quote.used;
  element('design-help').textContent = duel.winner ? 'This match has ended.'
    : !player.workshop ? 'Open a workshop in the industry yard to build.'
    : player.credits < quote.credits ? 'Earn credits by completing relief jobs.'
    : 'Ready to build in the industry yard.';
}

function changeFit(module, value) {
  if (handingOff || !designMode() || !Object.hasOwn(defaultFit, module)) return;
  const { frame, fits } = drafts[duel.active];
  const fit = { ...(fits[frame] ?? defaultFit), [module]: value };
  try {
    quoteBuild({ frame, ...fit });
    fits[frame] = fit;
    element('fit-error').textContent = '';
  } catch (error) {
    element('fit-error').textContent = error.message;
  }
  paintDesign();
}

function command(order) {
  if (handingOff) return;
  try {
    duel = stepDuel(duel, order);
    selected = null;
    handingOff = duel.winner === null;
    paint();
    if (handingOff) element('ready').focus();
  } catch (error) {
    element('event').textContent = error.message;
  }
}

function eligibleOrders() {
  if (!selected || duel.winner) return [];
  const choices = Object.keys(SITES).map(to => ({ action: 'move', vehicle: selected, to }));
  for (const action of ['load', 'deliver', 'survey']) choices.push({ action, vehicle: selected });
  for (const child of Object.values(duel.board.vehicles)) {
    if (child.carrier === selected) choices.push({ action: 'deploy', vehicle: selected, child: child.id });
  }
  return choices.filter(order => {
    try { stepDuel(duel, order); return true; } catch { return false; }
  });
}

function paintWorkshop() {
  const player = duel.players[duel.active];
  element('wallet').textContent = teamName[duel.active] + ' · ' + player.credits + ' credits';
  element('workshop').hidden = player.workshop;
  element('workshop').disabled = Boolean(duel.winner) || player.credits < WORKSHOP_COST;
  element('build').hidden = !player.workshop;
  const order = blueprint();
  try {
    const quote = quoteBuild(order);
    element('quote').textContent = FRAMES[order.frame].label + ' · ' + quoteText(quote);
    element('build').disabled = player.credits < quote.credits || Boolean(duel.winner);
  } catch (error) {
    element('quote').textContent = error.message;
    element('build').disabled = true;
  }
}

function svg(tag, attributes, text) {
  const item = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attributes)) item.setAttribute(key, value);
  if (text !== undefined) item.textContent = text;
  return item;
}

function activate(item, label, action) {
  item.setAttribute('role', 'button');
  item.setAttribute('tabindex', '0');
  item.setAttribute('aria-label', label);
  item.addEventListener('click', action);
  item.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      action();
    }
  });
}

function vehicleName(vehicle) {
  if (!vehicle.team) return names[vehicle.id];
  const label = vehicle.frame ? FRAMES[vehicle.frame].label : CHASSIS[vehicle.chassis].label;
  return teamName[vehicle.team] + ' ' + label + (vehicle.frame ? ' · ' + vehicle.id : '');
}

function paint() {
  element('handoff').hidden = !handingOff;
  element('views').hidden = handingOff;
  if (handingOff) {
    element('title').textContent = 'Pass the board';
    element('intro').textContent = '';
    element('handoff-title').textContent = teamName[duel.active] + ' to move';
    for (const id of ['match-controls', 'demo-controls', 'layout', 'design', 'comparison-panel']) element(id).hidden = true;
    for (const id of ['map', 'vehicles', 'actions', 'event', 'wallet', 'quote', 'mounts',
      'design-title', 'design-wallet', 'design-quote', 'design-help', 'fit-error']) element(id).replaceChildren();
    return;
  }
  const designing = designMode();
  element('design').hidden = !designing;
  element('layout').hidden = designing;
  element('match-controls').hidden = designing;
  element('lab-tab').setAttribute('aria-current', designing ? 'page' : 'false');
  element('play-tab').setAttribute('aria-current', designing ? 'false' : 'page');
  element('title').textContent = designing ? 'Drone Design Lab' : 'Fleet Lab';
  if (designing) {
    element('demo-controls').hidden = true;
    element('comparison-panel').hidden = true;
    element('intro').textContent = 'Fit a drone for this turn. Your team’s drafts stay with you when you return to the board.';
    paintDesign();
    return;
  }
  const playing = duelMode();
  const frame = playing ? duelView(duel) : trace.frames[index];
  const options = playing ? eligibleOrders() : [];
  element('demo-controls').hidden = playing;
  element('comparison-panel').hidden = playing;
  element('industry').hidden = !playing;
  element('restart').hidden = !playing;
  element('pass').hidden = !playing;
  element('pass').disabled = Boolean(duel.winner);
  element('roster-title').textContent = playing ? teamName[duel.active] + ' fleet' : 'Vehicles';
  element('layout').classList.toggle('duel', playing);
  element('intro').textContent = playing
    ? `The map shows only your fleet. Select a vehicle and a connected destination. Complete two shared relief jobs to win and earn ${JOB_REWARD} credits per job.`
    : 'Compare two dispatch plans using the same fleet, supplies, and rules.';
  if (playing) {
    const status = duel.winner === 'draw' ? 'Draw' : duel.winner
      ? teamName[duel.winner] + ' wins' : teamName[duel.active] + ' to move';
    element('turn').textContent = `${status} · ${duel.players.A.score}–${duel.players.B.score} · Turn ${frame.turn}/24`;
    paintWorkshop();
  } else {
    element('turn').textContent = `Turn ${frame.turn} / ${trace.orders.length}`;
  }
  element('event').textContent = frame.event;
  element('back').disabled = index === 0;
  element('next').disabled = index === trace.orders.length;
  const map = element('map');
  map.setAttribute('role', playing ? 'group' : 'img');
  map.replaceChildren();
  for (const [from, to, kinds] of ROUTES) {
    const [x1, y1] = SITES[from];
    const [x2, y2] = SITES[to];
    map.append(svg('line', { x1, y1, x2, y2, class: kinds.includes('surface') ? 'water' : 'land' }));
  }
  for (const [site, [x, y, name]] of Object.entries(SITES)) {
    const pin = svg('g', {});
    pin.append(svg('circle', { cx: x, cy: y, r: 9 }), svg('text', { x, y: y + 29 }, name));
    const move = options.find(order => order.action === 'move' && order.to === site);
    if (move) {
      pin.prepend(svg('rect', { x: x - 62, y: y - 13, width: 124, height: 46, fill: 'transparent' }));
      pin.setAttribute('class', 'destination');
      activate(pin, 'Move to ' + name, () => command(move));
    }
    map.append(pin);
    const present = Object.values(frame.vehicles).filter(vehicle => vehicle.site === site && vehicle.carrier === null);
    if (!playing) {
      map.append(svg('text', { x, y: y - 20, class: 'fleet-marker' }, present.map(vehicle => vehicle.id).join(' · ')));
    } else {
      present.forEach((vehicle, slot) => {
        const marker = svg('text', { x: x + (slot % 2 ? 40 : -40),
          y: y - 14 - Math.floor(slot / 2) * 15, class: 'fleet-marker' }, vehicle.id);
        if (!duel.winner && vehicle.team === duel.active) {
          activate(marker, 'Select ' + vehicle.id, () => { selected = vehicle.id; paint(); });
        }
        map.append(marker);
      });
    }
  }
  element('actions').replaceChildren(...options.filter(order => order.action !== 'move').map(order => {
    const button = document.createElement('button');
    button.textContent = order.child ? 'Release ' + order.child : actionNames[order.action];
    button.addEventListener('click', () => command(order));
    return button;
  }));
  element('vehicles').replaceChildren(...Object.values(frame.vehicles).map(vehicle => {
    const row = document.createElement('div');
    row.className = 'vehicle';
    const canSelect = playing && !duel.winner && vehicle.team === duel.active && vehicle.carrier === null && vehicle.energy > 0;
    const title = document.createElement(canSelect ? 'button' : 'strong');
    title.textContent = vehicleName(vehicle);
    if (canSelect) {
      title.setAttribute('aria-pressed', String(selected === vehicle.id));
      title.addEventListener('click', () => { selected = vehicle.id; paint(); });
    }
    const configuration = document.createElement('p');
    configuration.textContent = [CHASSIS[vehicle.chassis].label,
      ...vehicle.modules.map(module => MODULES[module].label),
      ...(vehicle.endurance ? ['Endurance pack'] : []),
      ...(vehicle.cells ? [vehicle.cells + ' extra cells'] : [])].join(' · ');
    const location = document.createElement('p');
    location.textContent = vehicle.carrier
      ? `In ${vehicleName(frame.vehicles[vehicle.carrier])}'s bay`
      : `${SITES[vehicle.site][2]} · ${vehicle.energy} energy${vehicle.cargo ? ' · Carrying supplies' : ''}`;
    row.append(title, configuration, location);
    return row;
  }));
}

function stop() {
  clearInterval(timer);
  timer = undefined;
  element('play').textContent = 'Play run';
}

element('mode').addEventListener('change', () => { stop(); selected = null; paint(); });
element('restart').addEventListener('click', () => { duel = resetDuel(); selected = null; paint(); });
element('ready').addEventListener('click', () => { handingOff = false; paint(); element('pass').focus(); });
element('pass').addEventListener('click', () => command({ action: 'pass' }));
element('workshop').addEventListener('click', () => command({ action: 'workshop' }));
element('build').addEventListener('click', () => command(blueprint()));
for (const [frame, spec] of Object.entries(FRAMES)) {
  const option = document.createElement('option');
  option.value = frame;
  option.textContent = `${spec.label} · ${spec.credits} credits`;
  element('frame').append(option);
}
element('frame').addEventListener('change', event => {
  drafts[duel.active].frame = event.target.value;
  element('fit-error').textContent = '';
  paintDesign();
});
for (const card of document.querySelectorAll('[data-module]')) {
  const module = card.dataset.module;
  const control = element(module);
  control.addEventListener('change', () => {
    changeFit(module, control.type === 'checkbox' ? control.checked : Number(control.value));
  });
  const grip = card.querySelector('.grip');
  const workbench = element('workbench');
  grip.addEventListener('pointerdown', event => {
    if (control.disabled || event.button !== 0) return;
    event.preventDefault();
    grip.setPointerCapture(event.pointerId);
    card.classList.add('dragging');
    workbench.classList.add('receiving');
  });
  grip.addEventListener('pointerup', event => {
    if (!grip.hasPointerCapture(event.pointerId)) return;
    if (workbench.contains(document.elementFromPoint(event.clientX, event.clientY))) {
      changeFit(module, typeof defaultFit[module] === 'boolean' ? true : blueprint()[module] + 1);
    }
  });
  grip.addEventListener('lostpointercapture', () => {
    card.classList.remove('dragging');
    workbench.classList.remove('receiving');
  });
  grip.addEventListener('click', event => event.preventDefault());
}
window.addEventListener('hashchange', () => {
  stop();
  if (designMode()) element('mode').value = 'duel';
  paint();
});

element('priority').addEventListener('change', event => {
  stop();
  trace = plans[event.target.value];
  index = 0;
  paint();
});
element('back').addEventListener('click', () => { stop(); index -= 1; paint(); });
element('next').addEventListener('click', () => { stop(); index += 1; paint(); });
element('play').addEventListener('click', () => {
  if (timer !== undefined) { stop(); return; }
  if (index === trace.orders.length) index = 0;
  paint();
  element('play').textContent = 'Pause';
  timer = setInterval(() => {
    index += 1;
    paint();
    if (index === trace.orders.length) stop();
  }, 650);
});

for (const [name, plan] of Object.entries(plans)) {
  const values = metrics(plan);
  const row = document.createElement('tr');
  for (const [position, value] of [name === 'survey' ? 'Survey first' : 'Clinic first',
    values.clinic, values.survey, values.island, values.energyUsed].entries()) {
    const cell = document.createElement(position === 0 ? 'th' : 'td');
    if (position === 0) cell.scope = 'row';
    cell.textContent = value;
    row.append(cell);
  }
  element('comparison').append(row);
}
paint();
