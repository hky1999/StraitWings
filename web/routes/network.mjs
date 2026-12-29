import { mapData } from '../assets/gaoqi.mjs';

// All three airports share the Gaoqi runway-local coordinate system in metres.
// OSM axes set orientation. Physical lengths are normalized in this scenery.
const D = Math.PI / 180;
export function project(lon, lat) {
  const [e, n] = [(lon - mapData.origin[0]) * 101325, (lat - mapData.origin[1]) * 110765];
  const a = mapData.azimuth * D;
  return [e * Math.cos(a) - n * Math.sin(a), e * Math.sin(a) + n * Math.cos(a) - 149];
}
function strip(id, name, ref, start, end, length) {
  const [x, s] = project(...start),
    [x1, s1] = project(...end);
  const a = Math.atan2(x1 - x, s1 - s);
  return { id, name, ref, length, x, s, yaw: a / D, sin: Math.sin(a), cos: Math.cos(a) };
}
export const strips = [
  strip('xiang', '厦门翔安', '07', [118.3377159, 24.5447096], [118.3695123, 24.562961], 3800),
  strip('south', '翔安南跑道', '06', [118.3460716, 24.5254367], [118.3754911, 24.5423979], 3600),
  strip('kinmen', '金门尚义', '06', [118.3456353, 24.4218611], [118.3721203, 24.4339991], 3004),
];
export const destinations = { xiang: strips[0], kinmen: strips[2] };
export function local(r, x, s) {
  const dx = x - r.x,
    ds = s - r.s;
  return { x: dx * r.cos - ds * r.sin, s: dx * r.sin + ds * r.cos };
}
export function world(r, x, s) {
  return { x: r.x + x * r.cos + s * r.sin, s: r.s - x * r.sin + s * r.cos };
}
export function airstrip(x, s) {
  if (x < 11000) return;
  for (const r of strips) {
    const t = local(r, x, s);
    if (Math.abs(t.x) < 22.5 && t.s >= 0 && t.s <= r.length) return { ...t, r };
  }
}
export function leg(id) {
  const dest = destinations[id];
  if (!dest) return null;
  const gate = world(dest, 0, -6500);
  return {
    dest,
    gate,
    stage: '滑跑',
    final: false,
    remaining: Math.hypot(gate.x, gate.s - 2400) + 8800,
    model: null,
    log: [],
    lock: false,
    used: 0,
    clock: 0,
    scale: 1,
  };
}
export function rectangle(r, x, s, w, l) {
  return [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
    [-1, -1],
  ].flatMap(([u, v]) => {
    const p = world(r, x + (u * w) / 2, s + (v * l) / 2);
    return [p.x, p.s];
  });
}
// Supplement incomplete terminal and pier footprints. Heights and roofs are artistic.
export const terminals = [
  [18, 1, rectangle(strips[2], -345, 2760, 70, 245)],
  [13, 2, rectangle(strips[2], -351, 2405, 66, 92)],
  [20, 1, rectangle(strips[0], 1145, 1880, 55, 690)],
  [19, 1, rectangle(strips[0], 835, 2105, 585, 51)],
  [19, 1, rectangle(strips[0], 1455, 2105, 585, 51)],
  [19, 1, rectangle(strips[0], 538, 1740, 48, 790)],
  [19, 1, rectangle(strips[0], 1753, 1740, 48, 790)],
];
