// Shared ground model for the renderer and fixed-step collision tests.
import { mapData } from './assets/gaoqi.mjs';
import { region } from './assets/region.mjs';
import { terminals } from './routes/network.mjs';
export const land = [...mapData.land, ...region.land];
export const buildings = [...mapData.blocks, ...region.blocks, ...terminals];
export const roads = [...mapData.roads, ...region.roads.map(([width, h, p]) => [width, h, h ? 3 : 1, p])];
export const SEA = -6,
  BEGIN = -149,
  END = 3251,
  THRESHOLD23 = 3050;
export const runway = (x, s) => Math.abs(x) < 22.5 && s >= BEGIN && s <= END;
export const heading = mapData.azimuth;
export const inside = (x, s, line) => {
  let yes = false;
  for (let i = 0, j = line.length - 2; i < line.length; j = i, i += 2) {
    if (
      line[i + 1] > s !== line[j + 1] > s &&
      x < ((line[j] - line[i]) * (s - line[i + 1])) / (line[j + 1] - line[i + 1]) + line[i]
    )
      yes = !yes;
  }
  return yes;
};
export const onIsland = (x, s) =>
  land.some(([edge, ...holes]) => inside(x, s, edge) && !holes.some((p) => inside(x, s, p)));

// Keep only nearby segments in the physics hot path, including above water.
const cells = new Map();
function insert(item, x1, s1, x2, s2) {
  for (let i = Math.floor((x1 - 18) / 180); i <= Math.floor((x2 + 18) / 180); i++)
    for (let j = Math.floor((s1 - 18) / 180); j <= Math.floor((s2 + 18) / 180); j++) {
      const key = i * 10000 + j;
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push(item);
    }
}
for (const [h, kind, p] of buildings) {
  let xmin = Infinity,
    xmax = -Infinity,
    smin = Infinity,
    smax = -Infinity;
  for (let i = 0; i < p.length; i += 2) {
    xmin = Math.min(xmin, p[i]);
    xmax = Math.max(xmax, p[i]);
    smin = Math.min(smin, p[i + 1]);
    smax = Math.max(smax, p[i + 1]);
  }
  insert({ h, p, label: kind === 1 ? '撞击航站楼' : '撞击建筑' }, xmin, smin, xmax, smax);
}
for (const [width, h, kind, line] of roads) {
  if (h < 2) continue;
  for (let i = 2; i < line.length; i += 2) {
    let x = line[i - 2],
      s = line[i - 1],
      x2 = line[i],
      s2 = line[i + 1],
      dx = x2 - x,
      ds = s2 - s;
    insert(
      { x, s, h, dx, ds, r: width / 2 + 2, label: kind === 3 ? '撞击跨海桥' : '撞击高架路' },
      Math.min(x, x2),
      Math.min(s, s2),
      Math.max(x, x2),
      Math.max(s, s2),
    );
  }
}
export function obstacle(x, s, h) {
  const near = cells.get(Math.floor(x / 180) * 10000 + Math.floor(s / 180));
  if (near)
    for (const b of near) {
      if (h > b.h) continue;
      if (b.p) {
        if (inside(x, s, b.p)) return b.label;
      } else {
        const t = Math.max(
          0,
          Math.min(1, ((x - b.x) * b.dx + (s - b.s) * b.ds) / (b.dx * b.dx + b.ds * b.ds || 1)),
        );
        if ((x - b.x - t * b.dx) ** 2 + (s - b.s - t * b.ds) ** 2 < b.r * b.r) return b.label;
      }
    }
  return '';
}
