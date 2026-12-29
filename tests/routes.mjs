import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newFlight, step, STEP } from '../web/flight.mjs';
import { onIsland } from '../web/terrain.mjs';
import { strips, world, airstrip, local } from '../web/routes/network.mjs';

test('Both Xiang’an runways and Kinmen are on the correct land masses', () => {
  for (const r of strips) {
    for (let s = 10; s < r.length; s += 50) {
      const p = world(r, 0, s),
        q = local(r, p.x, p.s);
      assert.equal(airstrip(p.x, p.s)?.r.id, r.id);
      assert(onIsland(p.x, p.s), r.id + ' at ' + s);
      assert(Math.abs(q.x) < 0.001 && Math.abs(q.s - s) < 0.001);
    }
    const p = world(r, 24, 200);
    assert.equal(airstrip(p.x, p.s), undefined);
  }
  assert(!onIsland(16117, 8580));
});
function simulate(mode, model, spec) {
  const f = newFlight(mode, spec);
  f.auto = true;
  const r = f.route,
    stages = new Set();
  r.model = model !== 'off';
  while (!f.finished && f.t < 520) {
    const q = r.order;
    if (q && !q.closed && model === 'accept' && f.t - q.at >= 6) q.decision = q.key;
    if (q && !q.closed && model === 'wrong') {
      q.decision = 'WAIT';
      q.failed = true;
    }
    const { x, s } = f;
    step(f);
    stages.add(r.stage);
    assert(Math.hypot(f.x - x, f.s - s) <= STEP * 218, 'Motion cannot teleport');
  }
  assert(f.success && !f.crash, f.finished + ' ' + f.crash?.cause);
  assert.equal(f.landing.strip, mode);
  assert.equal(f.v, 0);
  assert(Math.abs(f.landing.x) < 6);
  assert(f.landing.s > 80 && f.landing.s < 1100);
  assert(f.gear > 0.99);
  assert.equal(f.landing.peakReverse, spec?.military ? 0 : 1);
  assert.equal(f.landing.peakSpoilers, 1);
  assert(f.landing.peakBrake > .15 && f.landing.peakBrake < .95);
  assert.equal(f.reverse, 0);
  assert(f.taxi - f.landing.start > 750 && f.taxi - f.landing.start < 2000);
  for (const phase of ['起飞滑跑', '爬升', '巡航', '下降', '最后进近', '拉平', '着陆滑跑'])
    assert(stages.has(phase), phase);
  if (model === 'accept') {
    assert.equal(r.used, 5);
    assert.deepEqual(
      r.log.map((x) => x.key),
      ['W', 'G', 'S', 'F', 'G'],
    );
  } else assert.equal(r.used, 0);
}
for (const mode of ['xiang', 'kinmen']) {
  for (const policy of ['off', 'accept', 'wrong', 'timeout'])
    test(mode + ' / ' + policy, () => simulate(mode, policy));
}
test('Manual override during inference leaves throttle and gear with the player', () => {
  const f = newFlight('kinmen');
  f.auto = true;
  f.route.model = true;
  step(f);
  f.auto = false;
  f.route.order.decision = 'W';
  for (let i = 0; i < 600; i++) step(f);
  assert.equal(f.lever, 0);
  assert.equal(f.route.used, 0);
  assert.equal(f.gear, 1);
});
test('Landing on another runway is not a completed route', () => {
  const f = newFlight('kinmen');
  f.landing = { strip: 'gaoqi', s: 95, x: 0, sink: 2, start: 0 };
  step(f);
  assert(!f.success);
  assert.match(f.finished, /备降/);
});
test('Every registered airframe completes both routes on its own handling profile', () => {
  const fleet = JSON.parse(
    readFileSync(new URL('../web/assets/fleet/catalog.json', import.meta.url), 'utf8'),
  );
  assert(Object.keys(fleet).length >= 80);
  Object.assign(fleet,JSON.parse(readFileSync(new URL('../web/assets/airshow/catalog.json',import.meta.url),'utf8')));
  for (const [registration, spec] of Object.entries(fleet)) {
    for (const route of ['xiang', 'kinmen']) {
      try {
        simulate(route, 'off', spec);
      } catch (err) {
        throw new Error(registration + ' / ' + route + ' / ' + err.message, { cause: err });
      }
    }
  }
});
