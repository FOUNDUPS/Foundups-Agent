import assert from 'node:assert/strict';
import test from 'node:test';
import { duelView, fitVehicle, JOB_REWARD, metrics, quoteBuild, reset, resetDuel, runPlan, step, stepDuel, verify } from '../frontend/fleet/sim.mjs';

test('chassis and equipment compose within the available slots', () => {
  const rover = fitVehicle('survey-rover', 'tracked', ['survey', 'cargo'], 'field');
  assert.deepEqual(rover.modules, ['survey', 'cargo']);
  assert.throws(() => fitVehicle('oversize', 'wheeled', ['bay'], 'depot'), /slots/);
  const state = reset();
  state.vehicles.rover = fitVehicle('rover', 'wheeled', ['cargo'], 'depot');
  assert.throws(() => step(state, { vehicle: 'rover', action: 'move', to: 'field' }), /chassis/);
});

test('a stowed vehicle travels with its carrier and can deploy once', () => {
  const start = reset();
  assert.throws(() => step(start, { vehicle: 'drone', action: 'survey' }), /unavailable/);
  const moved = step(start, { vehicle: 'carrier', action: 'move', to: 'field' });
  assert.equal(moved.vehicles.drone.site, 'field');
  assert.equal(start.vehicles.drone.site, 'depot');
  const release = { vehicle: 'carrier', action: 'deploy', child: 'drone' };
  const deployed = step(moved, release);
  assert.equal(deployed.vehicles.drone.carrier, null);
  assert.throws(() => step(deployed, release), /bay/);
  assert.equal(step(deployed, { vehicle: 'drone', action: 'survey' }).milestones.field, 3);
});

test('both dispatch plans conserve supplies and expose their timing tradeoff', () => {
  const baseline = runPlan('survey');
  const candidate = runPlan('clinic');
  for (const trace of [baseline, candidate]) {
    assert.ok(verify(trace));
    for (const frame of trace.frames) {
      const stock = Object.values(frame.supplies).reduce((sum, count) => sum + count, 0);
      const aboard = Object.values(frame.vehicles).reduce((sum, vehicle) => sum + vehicle.cargo, 0);
      const delivered = ['clinic', 'island'].filter(site => frame.milestones[site] !== null).length;
      assert.equal(stock + aboard + delivered, 2);
      assert.ok(Object.values(frame.vehicles).every(vehicle => vehicle.energy >= 0));
    }
  }
  assert.deepEqual(metrics(baseline), { clinic: 7, survey: 3, island: 10, turns: 10, completed: 3, energyUsed: 10 });
  assert.deepEqual(metrics(candidate), { clinic: 4, survey: 7, island: 10, turns: 10, completed: 3, energyUsed: 10 });
  assert.equal(verify({ ...candidate, priority: 'survey' }), false);
  candidate.frames[2].supplies.depot = 99;
  assert.equal(verify(candidate), false);
});

test('hotseat movement is limited to the active team and advances one turn', () => {
  const start = resetDuel();
  assert.throws(() => stepDuel(start, { action: 'move', vehicle: 'B-rover', to: 'field' }), /active team/);
  assert.throws(() => stepDuel(start, { action: 'move', vehicle: 'A-rover', to: 'clinic' }), /incompatible/);
  const result = stepDuel(start, { action: 'move', vehicle: 'A-rover', to: 'field' });
  assert.equal(result.active, 'B');
  assert.equal(result.board.turn, 1);
  assert.equal(result.board.vehicles['A-rover'].site, 'field');
  assert.equal(start.board.vehicles['A-rover'].site, 'depot');
});

test('workshop purchases validate slots and debit only the builder', () => {
  const build = { action: 'build', frame: 'medium', cells: 1, cargo: false, bay: true };
  assert.equal(quoteBuild(build).credits, 15);
  assert.throws(() => quoteBuild({ ...build, cells: 2, cargo: true }), /slots/);
  assert.throws(() => stepDuel(resetDuel(), build), /workshop/);
  let game = stepDuel(resetDuel(), { action: 'workshop' });
  game = stepDuel(game, { action: 'pass' });
  game = stepDuel(game, build);
  assert.equal(game.players.A.credits, 5);
  assert.equal(game.players.B.credits, 24);
  assert.equal(game.board.vehicles['A-air-1'].energy, 8);
  assert.equal(game.board.vehicles['A-air-1-scout'].carrier, 'A-air-1');
  game = stepDuel(game, { action: 'pass' });
  assert.throws(() => stepDuel(game, build), /credits/);
  assert.equal(game.board.turn, 4);
});

test('two completed jobs end the match', () => {
  let game = resetDuel();
  const actions = [
    { action: 'workshop' },
    { action: 'build', frame: 'light', cells: 0, cargo: false, bay: false },
    { action: 'move', vehicle: 'A-air-1', to: 'field' },
    { action: 'survey', vehicle: 'A-air-1' },
    { action: 'load', vehicle: 'A-skiff' },
    { action: 'move', vehicle: 'A-skiff', to: 'island' },
    { action: 'deliver', vehicle: 'A-skiff' },
  ];
  for (const action of actions) {
    game = stepDuel(game, action);
    if (!game.winner) game = stepDuel(game, { action: 'pass' });
  }
  assert.equal(game.players.A.score, 2);
  assert.equal(game.players.A.credits, 24 - 4 - 4 + 2 * JOB_REWARD);
  assert.equal(game.players.B.credits, 24);
  assert.equal(game.winner, 'A');
  assert.throws(() => stepDuel(game, { action: 'pass' }), /ended/);
});

test('the survey wing has a dedicated camera mount and rejects incompatible equipment', () => {
  const wing = { action: 'build', frame: 'wing', cells: 2, camera: false, cargo: false, bay: false };
  assert.deepEqual(quoteBuild(wing), { credits: 11, used: 2, slots: 2, energy: 13, bays: 0, modules: [] });
  assert.throws(() => quoteBuild({ ...wing, cargo: true }), /supply bin/);
  assert.throws(() => quoteBuild({ ...wing, bay: true }), /scout bays/);
  let game = stepDuel(resetDuel(), { action: 'workshop' });
  game = stepDuel(game, { action: 'pass' });
  game = stepDuel(game, wing);
  game = stepDuel(game, { action: 'pass' });
  game = stepDuel(game, { action: 'move', vehicle: 'A-air-1', to: 'field' });
  game = stepDuel(game, { action: 'pass' });
  assert.throws(() => stepDuel(game, { action: 'survey', vehicle: 'A-air-1' }), /unavailable/);
  assert.equal(game.players.A.credits, 9);
});

test('a completed job pays once and can fund the next purchase', () => {
  const compact = { action: 'build', frame: 'light', cells: 0, cargo: false, bay: false };
  const orders = [
    { action: 'workshop' },
    { action: 'build', frame: 'heavy', cells: 1, cargo: true, bay: true },
    { action: 'move', vehicle: 'A-air-1', to: 'field' },
  ];
  let game = resetDuel();
  for (const order of orders) {
    game = stepDuel(stepDuel(game, order), { action: 'pass' });
  }
  assert.throws(() => stepDuel(game, compact), /credits/);
  const survey = { action: 'survey', vehicle: 'A-air-1' };
  game = stepDuel(stepDuel(game, survey), { action: 'pass' });
  assert.equal(game.players.A.credits, JOB_REWARD);
  assert.throws(() => stepDuel(game, survey), /unavailable/);
  game = stepDuel(game, { ...compact, camera: false });
  assert.equal(game.players.A.credits, 0);
  assert.equal(game.players.B.credits, 24);
});

test('the next player view excludes the acting fleet and private event', () => {
  const start = resetDuel();
  const game = stepDuel(start, { action: 'move', vehicle: 'A-rover', to: 'field' });
  const orange = duelView(game);
  assert.deepEqual(Object.keys(orange.vehicles), ['B-rover', 'B-skiff']);
  assert.equal(orange.event, 'Complete two jobs to win.');
  const other = stepDuel(start, { action: 'workshop' });
  assert.deepEqual(duelView(other), orange);
  orange.vehicles['B-rover'].site = 'island';
  assert.equal(game.board.vehicles['B-rover'].site, 'depot');
  const blue = duelView(stepDuel(game, { action: 'pass' }));
  assert.match(blue.event, /A-rover moved/);
  assert.deepEqual(Object.keys(blue.vehicles), ['A-rover', 'A-skiff']);
});

test('cargo wing carries two individually released scouts and pays for each bay', () => {
  const build = { action: 'build', frame: 'cargoWing', cells: 0, cargo: false, bays: 2, endurance: true };
  assert.equal(quoteBuild(build).used, 5);
  assert.equal(quoteBuild(build).energy, 12);
  assert.equal(quoteBuild(build).credits, 26);
  assert.throws(() => quoteBuild({ ...build, cargo: true }), /slots/);
  assert.throws(() => quoteBuild({ ...build, bays: 3 }), /scout bays/);
  let game = resetDuel();
  const orders = [
    { action: 'load', vehicle: 'A-rover' },
    { action: 'move', vehicle: 'A-rover', to: 'field' },
    { action: 'move', vehicle: 'A-rover', to: 'clinic' },
    { action: 'deliver', vehicle: 'A-rover' },
    { action: 'workshop' },
  ];
  for (const order of orders) game = stepDuel(stepDuel(game, order), { action: 'pass' });
  assert.throws(() => stepDuel(game, build), /credits/);
  game = stepDuel(stepDuel(game, { ...build, endurance: false }), { action: 'pass' });
  assert.equal(game.players.A.credits, 0);
  game = stepDuel(stepDuel(game, { action: 'move', vehicle: 'A-air-1', to: 'field' }), { action: 'pass' });
  assert.equal(game.board.vehicles['A-air-1-scout-2'].site, 'field');
  const release = { action: 'deploy', vehicle: 'A-air-1', child: 'A-air-1-scout' };
  game = stepDuel(stepDuel(game, release), { action: 'pass' });
  assert.throws(() => stepDuel(game, release), /bay/);
  game = stepDuel(game, { ...release, child: 'A-air-1-scout-2' });
  assert.equal(game.board.vehicles['A-air-1-scout'].carrier, null);
  assert.equal(game.board.vehicles['A-air-1-scout-2'].carrier, null);
});
