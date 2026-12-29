import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { gunzipSync } from 'node:zlib';
import { newFlight, step } from '../web/flight.mjs';
import { filterFleet, selection } from '../web/fleet.mjs';

const asset = (name) => readFileSync(new URL('../web/assets/fleet/' + name, import.meta.url));
const fleet = JSON.parse(asset('catalog.json'));
const keys = Object.keys(fleet);

test('Intersection of type, operator and registration, with ceo and MAX aliases', () => {
  assert.equal(keys.length, 80);
  assert.equal(new Set(Object.values(fleet).map((a) => a.series)).size, 17);
  assert.equal(new Set(Object.values(fleet).map((a) => a.operator)).size, 17);
  assert.equal(selection(fleet, '?aircraft=b-1395'), 'B-1395');
  assert.equal(selection(fleet, '?aircraft=__proto__'), 'B-5487');
  const find = (q, series = '', operator = '') => filterFleet(fleet, series, operator, q).map(([key]) => key);
  assert.deepEqual(find('B1395', '737 MAX 8', '中国国际航空'), ['B-1395']);
  assert.deepEqual(find('B1395', '737-800'), []);
  assert.deepEqual(find('737-8'), find('', '737 MAX 8'));
  assert.deepEqual(find('A320-ceo'), find('', 'A320'));
  assert.deepEqual(find('A320-neo'), find('', 'A320neo'));
  assert.deepEqual(find('737-800'), find('', '737-800'));
  for (const reg of keys) assert.deepEqual(find(reg), [reg]);
});
test('All shared geometry files have usable control curves and matching paint for each registration', () => {
  const cache = new Map();
  for (const [reg, plane] of Object.entries(fleet)) {
    if (!cache.has(plane.rig)) {
      const file = gunzipSync(asset(plane.rig));
      assert.equal(file.toString('ascii', 0, 4), 'glTF');
      assert.equal(file.readUInt32LE(8), file.length);
      const doc = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
      assert.equal(doc.images, undefined);
      const parts = doc.nodes.map((n) => n.extras?.part);
      // A moving sleeve or pivoting door shares the cowling paint slot.
      // Count each fan and each complete cowling/fan/pylon triplet separately.
      const fans = parts.filter((p) => p === 'fan' || p === 'CFM56 fan');
      assert.equal(fans.length, plane.engines, reg);
      const pods = doc.nodes.flatMap((n) => {
        const children = (n.children ?? []).map((i) => parts[i]);
        return children.filter((p, i) => p === 'CFM56-7B' ||
          (p === 'cowling' && children[i+1] === 'fan' && children[i+2] === 'nacelle'));
      });
      assert.equal(pods.length, plane.engines, reg);
      const reversers = plane.series === 'A380-800' ? 2 : plane.engines;
      assert.equal(parts.filter(p => p === 'reverser assembly').length, reversers, reg);
      const hinged = ['A319', 'A320'].includes(plane.series);
      assert.equal(parts.filter(p => p === 'reverse door').length, hinged ? reversers * 4 : 0, reg);
      assert.equal(parts.filter(p => p === 'reverse sleeve').length, hinged ? 0 : reversers, reg);
      if (['737-800', '737 MAX 8'].includes(plane.series)) {
        assert.ok(parts.includes('NG cabin glass') && parts.includes('NG window frames'));
      }
      const controls = doc.nodes.filter((n) => n.extras?.drive).map((n) => n.extras);
      for (const key of ['gear', 'elevator', 'rudder', 'flaps', 'aileron', 'spoilers', 'reverse', 'trim']) {
        assert.ok(
          controls.some((n) => n.drive === key && n.curve?.length >= 2),
          plane.rig + ' ' + key,
        );
      }
      cache.set(
        plane.rig,
        Array.from(new Set(doc.materials.map((m) => m.extras?.slot).filter(Boolean))).sort(),
      );
    }
    assert.deepEqual(cache.get(plane.rig), Object.keys(plane.slots).sort(), reg);
    for (const name of [reg + '.webp', ...Object.values(plane.slots)])
      assert.equal(asset(name).toString('ascii', 8, 12), 'WEBP', reg + ' ' + name);
  }
  assert.equal(cache.size, 22);
  assert.equal(fleet['B-5487'].rig, fleet['B-5699'].rig);
  assert.notEqual(fleet['B-5487'].slots['pressure hull1'], fleet['B-5699'].slots['pressure hull1']);
});
test('747-8 and 787 carry the correct tab, leading edge, detents and underwing markings', () => {
  for (const reg of ['B-2486', 'B-2760', 'B-1566']) {
    const spec = fleet[reg], jumbo = spec.series === '747-8';
    const f = newFlight('departure', spec);
    assert.deepEqual(f.detents, [0, 1, 5, jumbo ? 10 : 15, 20, 25, 30]);
    assert.equal(f.detents[f.flapIndex], 5);
    assert.equal(f.detents[newFlight('approach', spec).flapIndex], 30);
    const file = gunzipSync(asset(spec.rig));
    const doc = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
    const actuators = doc.nodes.map((node) => node.extras).filter((part) => part.drive === 'flaps');
    const count = (name) => actuators.filter((control) => control.part === name).length;
    assert.equal(count('aft flap'), jumbo ? 2 : 0);
    assert.equal(count('flaps'), jumbo ? 2 : 4);
    assert.ok(count(jumbo ? 'krueger' : 'slat') > 0);
    assert.ok(spec.slots['underwing titles-1'] && spec.slots['underwing titles1']);
  }
  assert.notEqual(fleet['B-2760'].slots['underwing titles-1'], fleet['B-2761'].slots['underwing titles-1']);
});
test('Type changes rotate speed, approach trim, control rate and ground contact geometry', () => {
  const max = newFlight('approach', fleet['B-1395']),
    heavy = newFlight('approach', fleet['B-6136']);
  for (const key of [
    'rotation',
    'ref',
    'gearTime',
    'halfSpan',
    'thrust',
    'response',
    'spool',
    'approachPower',
    'track',
  ])
    assert.notEqual(max.type[key], heavy.type[key], key);
  assert.notEqual(max.v, heavy.v);
  assert.notEqual(max.type.rotation, newFlight('departure', fleet['B-5487']).type.rotation);
});
for (const mode of ['departure', 'approach']) {
  test('All registrations complete ' + mode + ' on runway 05', () => {
    for (const [reg, plane] of Object.entries(fleet)) {
      const f = newFlight(mode, plane);
      f.auto = true;
      while (!f.success && !f.finished && f.t < 110) step(f);
      assert.ok(f.success && !f.crash, reg + ' ' + f.finished);
      if (mode === 'departure') assert.ok(f.airborne && f.gear < 0.01 && f.h >= 152.39, reg);
      else assert.ok(!f.airborne && f.v < 1, reg);
    }
  });
}
