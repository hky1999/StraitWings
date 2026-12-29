import * as T from './vendor/three.module.min.js';
import {RATE, beam, displacement} from './structure.mjs';

// Work in the fully posed body frame, including the nested flap hinges.
// The lift target is evaluated by the GPU, impact vertices are edited only on contact.
export function skin(model, spec) {
  const patches = [], wings = [];
  const v = new T.Vector3(), body = new T.Matrix4(), inv = new T.Matrix4();
  const back = new T.Matrix3(), forward = new T.Matrix3();
  let crash, previous;

  function visit(fn) {
    model.updateMatrixWorld(true);
    inv.copy(model.matrixWorld).invert();
    model.traverse(node => {
      if (!node.isMesh) return;
      body.multiplyMatrices(inv,node.matrixWorld);
      forward.setFromMatrix4(body);
      back.copy(forward).invert();
      fn(node,node.geometry,node.geometry.attributes.position);
    });
  }

  visit((node,g,pos) => {
    const bend = new Float32Array(pos.count*3);
    let used=false;
    for(let i=0; i<pos.count; i++) {
      v.fromBufferAttribute(pos,i).applyMatrix4(body);
      const h = beam(v.x,-v.z,spec.span,spec.length);
      if (!h) continue;
      v.set(0,h,0).applyMatrix3(back).toArray(bend,3*i);
      used=true;
    }
    if (used) {
      g.morphTargetsRelative=true;
      g.morphAttributes.position=[new T.BufferAttribute(bend,3)];
      node.updateMorphTargets();
      wings.push(node);
    }
  });

  function bind(mode) {
    visit((node,g,pos) => {
      const delta = new Float32Array(pos.count*3), ids=[];
      for (let i=0; i<pos.count; i++) {
        v.fromBufferAttribute(pos,i).applyMatrix4(body);
        const [x,y,z] = displacement(mode,v.x,-v.z,v.y);
        if (!(x||y||z)) continue;
        v.set(x,z,-y).applyMatrix3(back).toArray(delta,3*i);
        ids.push(i);
      }
      if (ids.length) patches.push({node,g,pos,delta,ids,base:pos.array.slice(),
        normal:g.attributes.normal.array.slice()});
    });
  }

  function restore() {
    for (const {g,pos,base,normal} of patches) {
      pos.array.set(base);
      g.attributes.normal.array.set(normal);
      pos.needsUpdate=g.attributes.normal.needsUpdate=true;
      g.computeBoundingBox();
      g.computeBoundingSphere();
    }
    patches.length=0;
    for (const node of wings) node.morphTargetInfluences[0]=0;
    crash=previous=undefined;
  }

  function update(f) {
    const c=f.crash;
    if (crash && crash!==c) restore();
    for (const node of wings) node.morphTargetInfluences[0]=f.flex||0;
    if (!c?.damage) return;
    if (!crash) {
      crash=c;
      bind(c.damage);
    }
    const samples=c.damage.samples;
    const amount=samples[Math.min(samples.length-1,Math.round(c.time*RATE))];
    if (amount!==previous) {
      for (const {node,g,pos,base,delta,ids} of patches) {
        let group=node;
        while(group && group!==model) group=group.parent;
        if (!group) continue; // Detached components keep their shape at separation.
        for (const id of ids) {
          const i=id*3;
          pos.setXYZ(id,base[i]+amount*delta[i],base[i+1]+amount*delta[i+1],base[i+2]+amount*delta[i+2]);
        }
        pos.needsUpdate=true;
        g.computeVertexNormals();
        g.computeBoundingBox();
        g.computeBoundingSphere();
      }
      previous=amount;
    }
    // Once crushed, neither the old contact hull nor a world AABB is an
    // accurate support plane. Project the actual remaining vertices onto up.
    model.updateMatrixWorld(true);
    let low=Infinity;
    model.traverseVisible(node => {
      if (!node.isMesh) return;
      const m=node.matrixWorld.elements;
      const p=node.geometry.attributes.position.array;
      const bend=node.geometry.morphAttributes.position?.[0]?.array;
      const h=bend ? node.morphTargetInfluences[0] : 0;
      for(let i=0;i<p.length;i+=3) {
        let y=m[1]*p[i]+m[5]*p[i+1]+m[9]*p[i+2]+m[13];
        if (h) y+=h*(m[1]*bend[i]+m[5]*bend[i+1]+m[9]*bend[i+2]);
        if(y<low) low=y;
      }
    });
    if (Number.isFinite(low)) model.position.y=Math.max(f.h,model.position.y-low)+.018;
  }
  return {update,reset:restore};
}
