import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { displayHeight, support } from '../web/contact.mjs';
import { newFlight, step, KT } from '../web/flight.mjs';

const fleet = JSON.parse(readFileSync(new URL('../web/assets/fleet/catalog.json', import.meta.url)));
const rigs = new Map(Object.values(fleet).map(s => [s.rig,s]));

test('All 22 rigs have distinct ground profiles and do not clip the rolled wing', () => {
  const profiles = new Set();
  for (const [rig,s] of rigs) {
    for (const bank of [68,-68]) {
      const f = Object.assign(newFlight('approach',s),{bank,s:530,h:5,pitch:-6,gear:0,gearDown:false});
      profiles.add(f.type.contact);
      step(f);
      assert.equal(f.crash?.cause,bank>0?'右翼触地':'左翼触地',rig);
      assert.ok(displayHeight(f)>=support(f).body);
    }
  }
  assert.equal(profiles.size,22);
});

test('Early rotation on the ground causes a tail strike for each rig', () => {
  for (const [rig,s] of rigs) {
    const f = newFlight('departure',s);
    f.v=f.type.rotation/KT-10;
    while (!f.crash && !f.airborne && f.t<15) step(f,{stick:1});
    assert.equal(f.crash?.cause,'起飞擦尾',rig);
    assert.equal(f.pitch,f.type.contact.limit);
    assert.ok(!f.success && !f.auto);
    assert.ok(displayHeight(f)>=support(f).body);
  }
});

test('Taking the controls releases the hold and re-engaging captures the new height', () => {
  for (const [rig,s] of rigs) {
    const f = newFlight('departure',s);
    f.auto = true;
    while (!f.finished && f.t < 100) step(f);
    assert.ok(f.success && !f.crash && f.auto,rig);
    assert.ok(Math.abs(f.w)<1,rig);
    f.auto = false;
    step(f,{stick:1});
    assert.equal(f.hold,undefined);
    f.auto = true;
    const height=f.h;
    step(f);
    assert.equal(f.hold,height);
  }
});
