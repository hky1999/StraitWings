import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import records from '../web/assets/airshow/catalog.json' with {type:'json'};
import {newFlight,step} from '../web/flight.mjs';
import {selection,filterFleet} from '../web/fleet.mjs';

const asset = name=>readFileSync(new URL('../web/assets/airshow/'+name,import.meta.url));
test('Airshow roster, operator filters and equipment are independent',()=>{
  assert.equal(new Set(Object.values(records).map(x=>x.rig)).size,16);
  assert.equal(selection(records,'?section=airshow'),'054');
  assert.equal(filterFleet(records,'','俄罗斯勇士','').length,2);
  assert.equal(filterFleet(records,'','','F18').length,1);
  assert.deepEqual(filterFleet(records,'','','歼-20').map(([id])=>id),['61223']);
  assert.deepEqual(filterFleet(records,'','','歼35').map(([id])=>id).sort(),['64061','J35-N']);
  assert.deepEqual(filterFleet(records,'','','歼轰-7').map(([id])=>id),['73177']);
  assert.equal(records['RF-81706'].series,'Su-30SM');
  assert.equal(records['SG-18'],undefined);
  assert.equal(records['677'].series,'F-16D');
  assert.equal(records['677'].operator,'新加坡空军');
  assert.equal(records['M45-07'].operator,'马来西亚空军');
  for(const [key,s] of Object.entries(records)){
    assert(s.military);
    assert(s.contact.massKg>10000);
    const b=gunzipSync(asset(s.rig));
    const doc=JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));
    const count=part=>doc.nodes.filter(node=>node.extras?.part===part).length;
    if (!['20247','11097'].includes(key)) {
      assert.equal(count('canopy'),1,key);
      const glass=doc.materials.find(m=>m.name==='canopy');
      assert.equal(glass?.alphaMode,'BLEND',key);
      const opacity=glass.pbrMetallicRoughness.baseColorFactor[3];
      assert(opacity>0 && opacity<1,key);
      assert.equal(count('seat and instrument hood'),1,key);
      assert.equal(count('cockpit tub'),1,key);
      assert.equal(count('ejection seat'),['8325','677','M45-07','RF-81706','71001','73177'].includes(key)?2:1,key);
      assert.equal(count('inlet lips'),['677','74822'].includes(key)?1:2,key);
      assert.equal(count('conformal fairing'),key==='8325'?2:0,key);
      assert.equal(count('nozzle petals'),['677','74822'].includes(key)?1:2,key);
    }
    if (['61223','J35-N','64061'].includes(key)) {
      assert.equal(count('inlet lips'),2,key);
      assert.equal(count('chin glazing'),1,key);
      assert.equal(count('all moving stabilizer'),key==='61223'?0:2,key);
    }
    const slots=doc.materials.flatMap(m=>m.extras?.slot?[m.extras.slot]:[]).sort();
    assert.deepEqual(slots,Object.keys(s.slots).sort());
    for(const t of [key+'.webp',...Object.values(s.slots)]) assert(asset(t).length>30);
    for(const control of ['gear','flaps','aileron','rudder','elevator']){
      assert(doc.nodes.some(n=>n.extras.drive===control||n.extras.mix?.[control]),key+control);
    }
  }
});

for (const mode of ['departure','approach']) test('Each airshow aircraft completes '+mode,()=>{
  const failed=[];
  for(const [id,aircraft] of Object.entries(records)){
    const f=newFlight(mode,aircraft);
    f.auto=true;
    while (!f.success && !f.finished && f.t<115) step(f);
    if (!f.success || f.crash) failed.push([id,f.crash?.cause,f.finished]);
    assert.equal(f.reverse,0);
  }
  assert.deepEqual(failed,[]);
});
