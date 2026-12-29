// Coordinates baked by tools.contact_bake, expressed in the native rig frame.
import contacts from './assets/contacts.json' with {type: 'json'};

import {beam} from "./structure.mjs";

const deg = Math.PI / 180;
export function geometry(spec = {}) {
  if (spec.military) return spec.contact;
  const mesh = spec.rig?.split('/').pop().replace(/\.bin$/, '');
  return contacts[mesh] ?? contacts[spec.series ?? '737-800'];
}

export function support(f) {
  const a = f.pitch * deg, b = f.bank * deg;
  const u = Math.abs(Math.sin(b)) * Math.cos(a);
  const v = -Math.sin(a), w = -Math.cos(a)*Math.cos(b);
  let body = -Infinity, wheel = -Infinity, pivot = -Infinity, point, axle;
  for (const p of f.type.contact.hull) {
    const flex = f.flex ? f.flex*beam(p[0],p[1],f.type.halfSpan*2,f.type.length) : 0;
    const h = p[0]*u + p[1]*v + (p[2]+flex)*w;
    if (h > body) {
      body = h;
      point = p;
    }
  }
  for (const [x,y,r] of f.type.contact.wheels) {
    const height = x*u + y*v + r*(1+w);
    if (height> wheel) {
      wheel = height;
      axle = [f.bank<0 ? -x : x,y,r];
    }
    pivot = Math.max(pivot, y*v + r*(1-Math.cos(a)));
  }
  pivot *= f.pitch <= 0 ? 0 : Math.max(0, 1-Math.max(0,f.h)/6)*Math.min(1,Math.max(0,(f.gear-.9)*10));
  return {body, wheel, point, pivot, axle};
}

export function displayHeight(f) {
  if (f.crash?.surface === 'water' || f.h > f.type.halfSpan * 1.6) return f.h;
  const {body, wheel, pivot} = support(f);
  return Math.max(body, f.gear >= .98 ? wheel : -Infinity, f.h+pivot);
}
