import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { newFlight, step, STEP, FT, KT } from '../web/flight.mjs';
import { onIsland, runway, obstacle, BEGIN, END, THRESHOLD23, SEA } from '../web/terrain.mjs';
import { mapData } from '../web/assets/gaoqi.mjs';

function run(f, until, control = () => ({}), limit = 64) {
  while (!until(f) && !f.finished && f.t < limit) step(f, control(f));
  assert(until(f), [f.t, f.finished, f.crash?.cause].join(' '));
}
test('Serialized GLB includes the cockpit glass, animated controls, and detachable meshes', () => {
  const file = readFileSync(new URL('../web/assets/B-5487.glb', import.meta.url));
  assert.equal(file.toString('ascii', 0, 4), 'glTF');
  assert.equal(file.readUInt32LE(8), file.length);
  const glb = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
  for (const tag of ['CFM56-7B', 'winglet'])
    assert.equal(glb.nodes.filter((n) => n.extras.part === tag).length, 2);
  assert(glb.nodes.some((n) => n.extras.part === 'windscreen'));
  for (const drive of ['gear', 'flaps', 'aileron', 'rudder', 'elevator', 'spoilers', 'reverse', 'trim']) {
    assert(
      glb.nodes.some((n) => n.extras.drive === drive && n.extras.curve.length > 1),
      drive,
    );
  }
});
test('ZSAM footprint, displaced thresholds, terminals and bridge deck', () => {
  assert.equal(END - BEGIN, 3400);
  assert.equal(END - THRESHOLD23, 201);
  assert.equal(BEGIN, -149);
  assert(runway(22.4, 205));
  assert(!runway(22.6, 205));
  for (let s = BEGIN; s <= END; s += 35) {
    assert(onIsland(0, s));
    assert.equal(obstacle(0, s, 0), '');
  }
  assert(!onIsland(0, 4110));
  assert.equal(obstacle(498, 880, 12), '撞击航站楼');
  assert.equal(obstacle(715, 2830, 12), '撞击航站楼');
  assert.equal(obstacle(-2719, 3266, 4), '撞击跨海桥');
  assert.equal(obstacle(-2719, 3266, 35), '');
  assert(mapData.roads.some(([w, h, k]) => k === 2 && h > 0));
});
for (const mode of ['departure', 'approach'])
  test('Instructor ' + mode, () => {
    const f = newFlight(mode);
    f.auto = true;
    run(f, (f) => f.success, () => ({}), mode === 'approach' ? 90 : 64);
    if (mode === 'departure') {
      assert(f.h * FT >= 500);
      assert(f.gear < 0.01);
    } else {
      assert(f.landing.s > 150 && f.landing.s < 550);
      assert(f.landing.sink < 2.1);
      assert.equal(f.v, 0);
    }
  });
test('Rollout is phased, with no in-flight reverse and no reverse at rest', () => {
  const f = newFlight('approach');
  f.auto = true;
  run(f, f => !!f.landing);
  assert.equal(f.reverse, 0);
  assert.equal(f.spoilers, 0);
  run(f, f => f.groundTime > .32);
  assert(f.spoilers > 0 && f.spoilers < 1);
  assert.equal(f.reverse, 0);
  run(f, f => f.groundTime > 1.25);
  assert.equal(f.spoilers, 1);
  assert(f.reverse > 0 && f.reverse < 1);
  assert.equal(f.reversePower, 0);
  run(f, f => f.groundTime > 5);
  assert.equal(f.reversePower, 1);
  run(f, f => f.v * KT <= 26);
  assert(f.reverse < 1 && f.reversePower === 0);
  run(f, f => f.success, () => ({}), 90);
  assert.equal(f.reverse, 0);
  assert(f.taxi - f.landing.start > 850 && f.taxi - f.landing.start < 1800);
});
test('Idle and ground locks prevent reverse on go-around and taxi', () => {
  const f = newFlight();
  f.v = 25;
  step(f);
  assert.equal(f.reverse, 0);
  Object.assign(f, { landing: {deployed: true}, groundTime: 4, lever: .5, speedbrake: true });
  step(f);
  assert.equal(f.reverse, 0);
  assert(!f.speedbrake);
});
test('Manual throttle, rotation and retraction', () => {
  const f = newFlight();
  run(
    f,
    (f) => f.success,
    (f) => {
      if (f.airborne && f.h > 4) f.gearDown = false;
      return { throttle: 1, stick: f.v * KT >= 145 && f.pitch < 9.8 ? 1 : 0 };
    },
  );
  assert.equal(f.auto, false);
  assert(f.s < END);
  assert(f.h * FT >= 500);
});
test('Manual flare, power reduction and braking', () => {
  const f = newFlight('approach');
  let time = 0;
  run(
    f,
    (f) => f.success,
    (f) => {
      if (f.h < 9) time += STEP;
      return { throttle: time ? -1 : 0, stick: time && time < 0.4 ? 1 : 0, brake: !!f.landing };
    },
  );
  assert(f.landing.sink < 2.2);
  assert(f.s > f.landing.s + 100 && f.s < THRESHOLD23);
});
for (const [name, init, cause, surface] of [
  ['Hard landing', { w: -8 }, '重着陆', 'pavement'],
  ['Gear up', { gear: 0, gearDown: false, h: -0.9 }, '机腹擦地', 'pavement'],
  ['Right wing first', { bank: 17 }, '右翼触地', 'pavement'],
  ['Left wing first', { bank: -17 }, '左翼触地', 'pavement'],
  ['Ditching', { s: 4120, h: SEA, w: -6 }, '触水', 'water'],
  ['Overrun', { s: END - 0.1, airborne: false, w: 0 }, '冲出跑道', 'soil'],
  ['Short landing', { s: -50 }, '接地过早', 'soil'],
  ['Jimei bridge', { x: -2719, s: 3266, h: 11 }, '跨海桥', 'structure'],
])
  test(name, () => {
    const f = Object.assign(newFlight('approach'), { s: 480, h: 0.004, w: -2.6 }, init);
    run(f, (f) => !!f.crash);
    assert(f.crash.cause.includes(cause), f.crash.cause);
    assert.equal(f.crash.surface, surface);
    const start = f.s;
    run(f, (f) => !!f.finished);
    assert(f.s > start);
    assert(f.v < 0.5);
    assert(!f.success);
    assert(Number.isFinite(f.pitch + f.bank + f.h));
    if (surface === 'water') {
      assert(!f.crash.fire && !f.crash.catastrophic);
      assert(f.h < SEA);
    }
  });
test('A severe nose impact drives the centre of mass down, then debris separates', () => {
  const f = newFlight('approach');
  run(
    f,
    (f) => !!f.crash,
    () => ({ stick: -1 }),
  );
  assert(f.crash.broken && f.crash.catastrophic && f.crash.crush > 0.92 && f.crash.fire);
  assert(f.w < 0);
  while (!f.finished) {
    const before = f.h;
    step(f);
    assert(f.h <= before + 0.001, 'severe impact must dissipate the normal impulse');
  }
  assert(f.h < 0.5);
});
test('Firm arrival rebounds before settling', () => {
  const f = Object.assign(newFlight('approach'), { s: 300, h: 0.006, w: -3.75 });
  step(f);
  assert.equal(f.bounces, 1);
  assert(f.w > 0 && !f.crash);
});
