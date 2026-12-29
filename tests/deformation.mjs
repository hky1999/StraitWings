import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from '../web/vendor/three.module.min.js';
import {newFlight,step} from '../web/flight.mjs';
import {response,displacement,bend} from '../web/structure.mjs';
import {skin} from '../web/skin.mjs';
import catalogue from '../web/assets/fleet/catalog.json' with {type:'json'};

test('All civil rigs yield locally and preserve the opposite wing',()=>{
  for(const spec of new Map(Object.values(catalogue).map(s=>[s.rig,s])).values()) {
    const f=newFlight('approach',spec);
    Object.assign(f,{v:0,bank:70});
    const hit=[f.type.halfSpan,-4,3];
    const light=response(f,'wing',hit,.25), heavy=response(f,'wing',hit,17);
    assert.equal(light.samples.at(-1),0);
    assert(heavy.samples.at(-1)>0 && heavy.samples.at(-1)<Math.max(...heavy.samples));
    assert(displacement(heavy,...hit)[2]>.5);
    assert(!displacement(heavy,-hit[0],-4,3).some(Boolean));
    for(let i=0;i<360;i++) bend(f,1,1/120);
    assert(f.flex>.4);
  }
});

test('Three mesh deforms about the posed hinge and resets exactly',()=>{
  const spec=catalogue["B-1395"];
  const f=Object.assign(newFlight('approach',spec),{h:5,bank:68,pitch:-6,s:500});
  step(f);
  assert.equal(f.crash.damage.zone,'wing');
  const model=new T.Group(),hinge=new T.Group();
  const mesh=new T.Mesh(new T.BoxGeometry(2,1,1));
  model.add(hinge);hinge.add(mesh);
  hinge.position.set(16,3,4);hinge.rotation.y=.26;
  const deform=skin(model,spec), pos=mesh.geometry.attributes.position.array;
  const pristine=pos.slice();
  f.crash.time=.2;
  deform.update(f);
  assert.notDeepEqual(pos,pristine);
  assert(new T.Box3().setFromObject(model,true).min.y>0);
  deform.reset();
  assert.deepEqual(pos,pristine);
});

test('Real touchdown and airborne impact select different modes',()=>{
  for(const [pitch,zone] of [[-28,'nose'],[0,'gear'],[20,'tail']]){
    const f=Object.assign(newFlight('approach'),{h:.001,w:-11,s:500,pitch});
    step(f);
    assert.equal(f.crash.damage.zone,zone);
  }
});
