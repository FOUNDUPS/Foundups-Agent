// Dimensionless vehicles and routes for a fictional relief exercise.
export const VERSION = 'layer-command-fleet-1';
export const CHASSIS = Object.freeze({
  tracked: Object.freeze({ slots: 2, energy: 8, label: 'Tracked rover' }),
  wheeled: Object.freeze({ slots: 1, energy: 6, label: 'Wheeled rover' }),
  aerial: Object.freeze({ slots: 2, energy: 6, label: 'Aerial vehicle' }),
  surface: Object.freeze({ slots: 1, energy: 5, label: 'Surface vehicle' }),
});
export const MODULES = Object.freeze({
  cargo: Object.freeze({ slots: 1, label: 'Supply bin' }),
  bay: Object.freeze({ slots: 2, label: 'Vehicle bay' }),
  survey: Object.freeze({ slots: 1, label: 'Survey kit' }),
});
export const SITES = Object.freeze({
  depot: [85, 110, 'Depot'],
  field: [290, 110, 'Survey field'],
  clinic: [495, 110, 'Clinic'],
  pier: [85, 240, 'Pier'],
  island: [495, 240, 'Island station'],
});
export const ROUTES = Object.freeze([
  ['depot', 'field', ['tracked', 'aerial']],
  ['field', 'clinic', ['tracked', 'wheeled', 'aerial']],
  ['pier', 'island', ['surface', 'aerial']],
]);

function requireRule(condition, message) {
  if (!condition) throw new Error(message);
}

export function fitVehicle(id, chassis, modules, site, carrier = null) {
  requireRule(Object.hasOwn(CHASSIS, chassis), 'Unknown chassis');
  requireRule(Object.hasOwn(SITES, site), 'Unknown site');
  requireRule(Array.isArray(modules) && new Set(modules).size === modules.length
    && modules.every(module => Object.hasOwn(MODULES, module)), 'Invalid modules');
  const used = modules.reduce((total, module) => total + MODULES[module].slots, 0);
  requireRule(used <= CHASSIS[chassis].slots, 'Module slots exceeded');
  return { id, chassis, modules: [...modules], site, carrier, energy: CHASSIS[chassis].energy, cargo: 0 };
}

export function reset() {
  return {
    version: VERSION,
    turn: 0,
    vehicles: {
      rover: fitVehicle('rover', 'tracked', ['cargo'], 'depot'),
      carrier: fitVehicle('carrier', 'aerial', ['bay'], 'depot'),
      drone: fitVehicle('drone', 'aerial', ['survey'], 'depot', 'carrier'),
      skiff: fitVehicle('skiff', 'surface', ['cargo'], 'pier'),
    },
    supplies: { depot: 1, pier: 1 },
    milestones: { field: null, clinic: null, island: null },
    event: 'Fleet ready at the depot and pier.',
  };
}

export function step(state, order) {
  requireRule(state.version === VERSION && state.turn < 24, 'Run limit reached');
  requireRule(order && Object.hasOwn(state.vehicles, order.vehicle), 'Unknown vehicle');
  const source = state.vehicles[order.vehicle];
  requireRule(source.carrier === null && source.energy > 0, 'Vehicle unavailable');
  const next = structuredClone(state);
  const vehicle = next.vehicles[order.vehicle];
  next.turn += 1;
  switch (order.action) {
    case 'move': {
      const permitted = ROUTES.some(([from, to, kinds]) => kinds.includes(vehicle.chassis)
        && ((from === vehicle.site && to === order.to) || (to === vehicle.site && from === order.to)));
      requireRule(permitted, 'Route incompatible with chassis');
      vehicle.site = order.to;
      for (const child of Object.values(next.vehicles)) {
        if (child.carrier === vehicle.id) child.site = vehicle.site;
      }
      next.event = `${vehicle.id} moved to ${SITES[vehicle.site][2]}.`;
      break;
    }
    case 'deploy': {
      const child = Object.hasOwn(next.vehicles, order.child) && next.vehicles[order.child];
      requireRule(vehicle.modules.includes('bay') && child && child.carrier === vehicle.id,
        'Vehicle is not in this bay');
      child.carrier = null;
      next.event = `${vehicle.id} released ${child.id} at ${SITES[vehicle.site][2]}.`;
      break;
    }
    case 'load':
      requireRule(vehicle.modules.includes('cargo') && vehicle.cargo === 0
        && next.supplies[vehicle.site] > 0, 'Supply unavailable');
      next.supplies[vehicle.site] -= 1;
      vehicle.cargo = 1;
      next.event = `${vehicle.id} loaded a supply pack.`;
      break;
    case 'deliver':
      requireRule(vehicle.cargo === 1 && ['clinic', 'island'].includes(vehicle.site)
        && next.milestones[vehicle.site] === null, 'Delivery unavailable');
      vehicle.cargo = 0;
      next.milestones[vehicle.site] = next.turn;
      next.event = `${vehicle.id} delivered supplies to ${SITES[vehicle.site][2]}.`;
      break;
    case 'survey':
      requireRule(vehicle.modules.includes('survey') && vehicle.site === 'field'
        && next.milestones.field === null, 'Survey unavailable');
      next.milestones.field = next.turn;
      next.event = `${vehicle.id} completed the field survey.`;
      break;
    default:
      throw new Error('Unknown action');
  }
  vehicle.energy -= 1;
  return next;
}

const survey = [
  { vehicle: 'carrier', action: 'move', to: 'field' },
  { vehicle: 'carrier', action: 'deploy', child: 'drone' },
  { vehicle: 'drone', action: 'survey' },
];
const clinic = [
  { vehicle: 'rover', action: 'load' },
  { vehicle: 'rover', action: 'move', to: 'field' },
  { vehicle: 'rover', action: 'move', to: 'clinic' },
  { vehicle: 'rover', action: 'deliver' },
];
const island = [
  { vehicle: 'skiff', action: 'load' },
  { vehicle: 'skiff', action: 'move', to: 'island' },
  { vehicle: 'skiff', action: 'deliver' },
];

function replay(orders) {
  const frames = [reset()];
  for (const order of orders) frames.push(step(frames.at(-1), order));
  return frames;
}

function planOrders(priority) {
  requireRule(['survey', 'clinic'].includes(priority), 'Unknown dispatch priority');
  return structuredClone(priority === 'clinic'
    ? [...clinic, ...survey, ...island]
    : [...survey, ...clinic, ...island]);
}

export function runPlan(priority) {
  const orders = planOrders(priority);
  return { version: VERSION, priority, orders, frames: replay(orders) };
}

export function verify(trace) {
  requireRule(trace.version === VERSION && Array.isArray(trace.orders)
    && trace.orders.length <= 24, 'Invalid fleet trace');
  return JSON.stringify(trace.orders) === JSON.stringify(planOrders(trace.priority))
    && JSON.stringify(replay(trace.orders)) === JSON.stringify(trace.frames);
}

export function metrics(trace) {
  const last = trace.frames.at(-1);
  return {
    clinic: last.milestones.clinic,
    survey: last.milestones.field,
    island: last.milestones.island,
    turns: last.turn,
    completed: Object.values(last.milestones).filter(turn => turn !== null).length,
    energyUsed: Object.values(last.vehicles).reduce(
      (total, vehicle) => total + CHASSIS[vehicle.chassis].energy - vehicle.energy, 0,
    ),
  };
}

export const FRAMES = Object.freeze({
  light: Object.freeze({ label: 'FPV-style quad', credits: 4, slots: 2, energy: 4, bays: 0, role: 'Low-cost field survey' }),
  medium: Object.freeze({ label: 'Utility multirotor', credits: 7, slots: 4, energy: 6, bays: 1, role: 'Four equipment slots for mixed relief jobs' }),
  heavy: Object.freeze({ label: 'Heavy hover', credits: 10, slots: 4, energy: 8, bays: 2, role: 'Heavy-lift frame with room for two scout bays' }),
  wing: Object.freeze({ label: 'Survey wing', credits: 8, slots: 2, energy: 9, bays: 0, role: 'Longer survey runs without cargo' }),
  cargoWing: Object.freeze({ label: 'Cargo wing', credits: 11, slots: 5, energy: 8, bays: 2, role: 'Carries relief supplies or up to two scouts' }),
});
export const WORKSHOP_COST = 4;
export const START_CREDITS = 24;
export const JOB_REWARD = 3;

export function quoteBuild({ frame, cells, cargo, bay = false, bays = Number(bay), camera = true, endurance = false }) {
  requireRule(Object.hasOwn(FRAMES, frame), 'Choose a frame');
  requireRule(Number.isInteger(cells) && cells >= 0 && cells <= 2
    && typeof cargo === 'boolean' && typeof bay === 'boolean' && Number.isInteger(bays) && bays >= 0
    && typeof camera === 'boolean' && typeof endurance === 'boolean', 'Choose valid equipment');
  const spec = FRAMES[frame];
  requireRule(bays <= spec.bays, 'Too many scout bays for this frame');
  requireRule(!cargo || frame !== 'wing', 'The survey wing cannot carry a supply bin');
  const used = cells + Number(cargo) + 2 * bays + Number(endurance);
  requireRule(used <= spec.slots, 'Equipment exceeds the frame slots');
  return {
    credits: spec.credits - Number(!camera) + 2 * cells + 2 * Number(cargo) + 6 * bays + 3 * Number(endurance),
    used, slots: spec.slots, energy: spec.energy + 2 * cells + 4 * Number(endurance), bays,
    modules: [...(camera ? ['survey'] : []), ...(cargo ? ['cargo'] : []), ...(bays ? ['bay'] : [])],
  };
}

export function resetDuel() {
  const board = reset();
  board.vehicles = {};
  const players = {};
  for (const team of ['A', 'B']) {
    players[team] = { credits: START_CREDITS, workshop: false, score: 0, built: 0, lastEvent: 'Complete two jobs to win.' };
    for (const [kind, chassis, site] of [['rover', 'tracked', 'depot'], ['skiff', 'surface', 'pier']]) {
      const id = team + '-' + kind;
      board.vehicles[id] = { ...fitVehicle(id, chassis, ['cargo'], site), team };
    }
  }
  board.event = 'Blue goes first. Complete two jobs to win.';
  return { board, players, active: 'A', winner: null };
}

export function duelView({ active, board, players }) {
  const vehicles = Object.fromEntries(Object.entries(board.vehicles).filter(([, vehicle]) => vehicle.team === active));
  return structuredClone({ turn: board.turn, vehicles, event: players[active].lastEvent });
}

export function stepDuel(state, order) {
  requireRule(state.winner === null && state.board.turn < 24, 'This match has ended');
  const next = structuredClone(state);
  const team = state.active;
  const player = next.players[team];
  if (order.action === 'workshop') {
    requireRule(!player.workshop && player.credits >= WORKSHOP_COST, 'Workshop unavailable');
    player.credits -= WORKSHOP_COST;
    player.workshop = true;
    next.board.event = 'Workshop opened in the depot industry yard.';
  } else if (order.action === 'build') {
    requireRule(player.workshop, 'Open a workshop first');
    const quote = quoteBuild(order);
    requireRule(player.credits >= quote.credits, 'Not enough credits');
    const id = team + '-air-' + (player.built + 1);
    next.board.vehicles[id] = {
      ...fitVehicle(id, 'aerial', ['survey'], 'depot'), team,
      frame: order.frame, cells: order.cells, endurance: Boolean(order.endurance),
      bays: quote.bays, energy: quote.energy, modules: quote.modules,
    };
    for (let slot = 0; slot < quote.bays; slot += 1) {
      const child = id + '-scout' + (slot ? '-' + (slot + 1) : '');
      next.board.vehicles[child] = {
        ...fitVehicle(child, 'aerial', ['survey'], 'depot', id), team, frame: 'light', energy: FRAMES.light.energy,
      };
    }
    player.credits -= quote.credits;
    player.built += 1;
    next.board.event = FRAMES[order.frame].label + ' frame finished in the industry yard.';
  } else if (order.action === 'pass') {
    next.board.event = 'Turn passed.';
  } else {
    const vehicle = state.board.vehicles[order.vehicle];
    requireRule(vehicle?.team === team, 'Select a vehicle from the active team');
    next.board = step(state.board, order);
    if (order.action === 'deliver' || order.action === 'survey') {
      player.score += 1;
      player.credits += JOB_REWARD;
      next.board.event += ` Earned ${JOB_REWARD} credits.`;
    }
  }
  player.lastEvent = next.board.event;
  if (['workshop', 'build', 'pass'].includes(order.action)) next.board.turn += 1;
  if (player.score >= 2 || next.board.turn === 24) {
    const { A, B } = next.players;
    next.winner = A.score === B.score ? 'draw' : A.score > B.score ? 'A' : 'B';
  } else {
    next.active = team === 'A' ? 'B' : 'A';
  }
  return next;
}
