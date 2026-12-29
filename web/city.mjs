import * as T from 'three';
import { mapData as map } from './assets/gaoqi.mjs';
import { region } from './assets/region.mjs';
import { SEA, land, buildings, roads as routesMap } from './terrain.mjs';

// Static batches share one index buffer per material. World station s maps to -Z.
const tint = new T.Color();
class Batch {
  xyz = [];
  rgb = [];
  uv = [];
  index = [];
  vert(x, s, y, color, scale = 1, u = x / 46, v = s / 46) {
    this.xyz.push(x, y, -s);
    this.uv.push(u, v);
    tint.setHex(color);
    this.rgb.push(tint.r * scale, tint.g * scale, tint.b * scale);
  }
  quad(a, b, c, d, col, k = 1) {
    const n = this.xyz.length / 3;
    for (const [x, s, y] of [a, b, c, d]) this.vert(x, s, y, col, k);
    this.index.push(n, n + 1, n + 2, n, n + 2, n + 3);
  }
  face(p, y, col, holes = []) {
    const points = (arr) => {
      const out = [];
      for (let i = 0; i < arr.length; i += 2) out.push(new T.Vector2(arr[i], arr[i + 1]));
      return out;
    };
    const shape = points(p),
      cuts = holes.map(points);
    const n = this.xyz.length / 3;
    for (const f of T.ShapeUtils.triangulateShape(shape, cuts)) this.index.push(n + f[0], n + f[1], n + f[2]);
    for (const v of [shape, ...cuts]) for (const pt of v) this.vert(pt.x, pt.y, y, col);
  }
  side(p, lo, hi, col, glazing = false) {
    for (let i = 2; i < p.length; i += 2) {
      const a = p[i - 2],
        b = p[i - 1],
        x = p[i],
        s = p[i + 1];
      const k = 0.83 + 0.17 * Math.sin(Math.atan2(s - b, x - a) * 2);
      const n = this.xyz.length / 3,
        w = Math.hypot(x - a, s - b) / 12,
        z = (hi - lo) / 7;
      for (const [u, v, y, t] of [
        [0, 0, lo, 0.58],
        [w, 0, lo, 0.58],
        [w, z, hi, 1],
        [0, z, hi, 1],
      ])
        this.vert(u ? x : a, u ? s : b, y, col, k * t, glazing ? u : 0, glazing ? v : 0);
      this.index.push(n, n + 1, n + 2, n, n + 2, n + 3);
    }
  }
  // The same strip primitive is used by roads, parapets, ramps and taxi lines.
  strip(x, s, a, b, y, y2, w, thickness, col, shift = 0) {
    const len = Math.hypot(a - x, b - s);
    if (len < 0.05) return;
    const dx = (b - s) / len,
      ds = (x - a) / len,
      r = w / 2;
    const v = (x, s, y, o) => [x + dx * (o + shift), s + ds * (o + shift), y];
    let p = v(x, s, y, r),
      q = v(a, b, y2, r),
      m = v(a, b, y2, -r),
      n = v(x, s, y, -r);
    this.quad(p, q, m, n, col);
    if (thickness) {
      const down = (pt) => [pt[0], pt[1], pt[2] - thickness];
      this.quad(p, q, down(q), down(p), 0xb9b4a0, 0.79);
      this.quad(m, n, down(n), down(m), 0xb9b4a0, 0.68);
    }
  }
  draw(parent, mat, shadows = false) {
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(this.xyz, 3));
    g.setAttribute('color', new T.Float32BufferAttribute(this.rgb, 3));
    g.setAttribute('uv', new T.Float32BufferAttribute(this.uv, 2));
    g.setIndex(this.index);
    const obj = new T.Mesh(g, new T.MeshBasicMaterial({ vertexColors: true, side: T.DoubleSide, ...mat }));
    obj.receiveShadow = shadows;
    parent.add(obj);
  }
}
function each(p, fn) {
  for (let i = 2; i < p.length; i += 2) fn(p[i - 2], p[i - 1], p[i], p[i + 1], i);
}
export function city(parent, grass, box, random, texture) {
  const coast = new Batch(),
    surfaces = new Batch(),
    walls = new Batch(),
    detail = new Batch(),
    roads = new Batch();
  for (const [outline, ...lakes] of land) {
    coast.face(outline, -0.18, 0xffffff, lakes);
    for (const edge of [outline, ...lakes]) surfaces.side(edge, SEA - 0.4, -0.19, 0xc7bb99);
  }
  coast.draw(parent, { map: grass });
  for (const [kind, p] of region.fields) {
    const color = [0x436b4c, 0x99917c, 0x79945d, 0xdec691, 0xabb06d, 0x336d7c][kind];
    surfaces.face(p, -0.135 + kind * 0.004, color);
  }
  for (const [type, p] of map.districts) surfaces.face(p, -0.14, [0x4b704f, 0x939687, 0x848e77][type]);
  for (const p of [...map.aprons, ...region.apron]) surfaces.face(p, -0.089, 0x969795);
  for (const p of [...map.taxi, ...region.taxi])
    each(p, (x, s, a, b) => {
      const line = (w, y, col) => surfaces.strip(x, s, a, b, y, y, w, 0, col);
      line(30, -0.072, 0x797971);
      line(23, -0.06, 0x676863);
      line(0.4, -0.041, 0xf1c358);
    });
  for (const p of map.stands)
    each(p, (x, s, a, b) => surfaces.strip(x, s, a, b, -0.048, -0.048, 0.31, 0, 0xf6cf73));
  for (const p of [...map.jetways, ...region.bridges]) {
    each(p, (x, s, a, b) => detail.strip(x, s, a, b, 7.2, 7.2, 4, 3.4, 0xdde3e4));
    box(p.at(-2), 3.7, p.at(-1), 4.4, 7.4, 4.4, 0x7e8588);
  }

  const windows = texture(128, 96, (g, w, h) => {
    g.fillStyle = 'white';
    g.fillRect(0, 0, w, h);
    for (let j = 0; j < 2; j++)
      for (let k = 0; k < 5; k++) {
        g.fillStyle = random() < 0.43 ? '#7f98a6' : '#91adbf';
        g.fillRect(k * 25.6 + 3, j * 48 + 11, 20, 26);
        g.fillStyle = '#526573';
        g.fillRect(k * 25.6 + 3, j * 48 + 11, 20, 5);
      }
  });
  const shades = [0xcbd0c8, 0xbfb7a7, 0xd1cec5, 0xb5c1c8, 0xccc8b9, 0xb4c3c4];
  for (const [h, kind, p] of buildings) {
    const c = shades[Math.floor(random() * shades.length)];
    const shadow = p.map((x, i) => x - h * (i % 2 ? 0.5 : 0.62));
    surfaces.face(shadow, -0.105, 0x61685c);
    each(p, (x, s, a, b, i) =>
      surfaces.quad(
        [x, s, -0.105],
        [a, b, -0.105],
        [shadow[i], shadow[i + 1], -0.105],
        [shadow[i - 2], shadow[i - 1], -0.105],
        0x61685c,
      ),
    );
    if (kind === 3) continue;
    walls.side(p, -0.2, h, kind === 1 ? 0x6292a5 : c, true);
    detail.face(p, h, kind === 1 ? 0xe0e9eb : kind === 2 ? 0xb3c5ca : c);
    if (kind === 1) {
      for (const level of [6, 13, 22]) detail.side(p, level, level + 1.48, 0xe9e7df);
      each(p, (x, s, a, b) => {
        const n = Math.floor(Math.hypot(a - x, b - s) / 9);
        for (let j = 0; j < n; j++)
          box(x + ((a - x) * j) / n, 11.5, s + ((b - s) * j) / n, 1.1, 23, 1.1, 0xe7e4d7);
        detail.strip(x, s, a, b, h + 0.55, h + 0.55, 3, 1.1, 0xf3f7fa);
      });
    }
  }
  // A control tower and ribbed roofs supplement the mapped terminal outlines.
  box(494, 22, 1438, 11, 44, 12, 0xe6e1d7);
  for (const [w, h, y, c] of [
    [16, 5, 44, 0xb8c0c2],
    [21, 2, 47, 0x475562],
    [19, 7, 51, 0x285169],
    [22, 1.5, 55, 0xeeeae8],
    [8, 2, 57, 0x82868c],
    [0.6, 11, 62, 0xcbd6da],
  ])
    box(494, y, 1438, w, h, w, c);
  for (let s = 603; s < 1332; s += 14) box(501, 24.4, s, 24, 1.3, 1.2, 0xf0eee7);
  for (let s = 878; s < 1110; s += 13) box(552, 24.4, s, 82, 1.3, 1.2, 0xf0eee7);
  for (let s = 2740; s < 3115; s += 14) box(702, 24.4, s, 104, 1.2, 1.5, 0xe1e6e4);
  for (let x = 354; x < 604; x += 14) box(x, 24.35, 2767, 1.2, 1, 54, 0xd8dddd);
  const routes = [];
  const heights = new Map();
  const vertex = (x, s) => x * 100000 + s;
  for (const [, h, , p] of routesMap)
    if (h > 0)
      for (const i of [0, p.length - 2]) {
        const key = vertex(p[i], p[i + 1]);
        heights.set(key, Math.max(heights.get(key) || 0, h));
      }
  for (const [w, h, kind, p] of routesMap) {
    let len = 0;
    each(p, (x, s, a, b) => (len += Math.hypot(a - x, b - s)));
    const start = heights.get(vertex(p[0], p[1])) || 0,
      end = heights.get(vertex(p.at(-2), p.at(-1))) || 0;
    const top = (t) => 0.04 + kind * 0.012 + Math.max(h, start - t * 0.072, end - (len - t) * 0.072);
    if (kind === 3 || (h > 0 && len > 100 && Math.abs(p[0]) < 2200 && Math.abs(p[1]) < 4000)) {
      const path = [],
        lengths = [0];
      each(p, (x, s, a, b) => lengths.push(lengths.at(-1) + Math.hypot(a - x, b - s)));
      for (let i = 0; i < p.length; i += 2) path.push(new T.Vector3(p[i], h + 0.79, -p[i + 1]));
      for (let m = random() * 68; m < lengths.at(-1); m += 62 + random() * 111)
        routes.push({ path, lengths, m, speed: 15 + random() * 10 });
    }
    let dist = 0,
      post = kind === 3 ? 9 : 17;
    each(p, (x, s, a, b) => {
      const length = Math.hypot(a - x, b - s),
        n = Math.max(1, Math.ceil(length / 50));
      if (length < 0.01) return;
      for (let j = 0; j < n; j++) {
        const u = j / n,
          v = (j + 1) / n,
          y = top(dist + length * u),
          z = top(dist + length * v);
        const deck = y > 0.6 || z > 0.6;
        const draw = (width, dy, thick, c, offset = 0) =>
          roads.strip(
            x + (a - x) * u,
            s + (b - s) * u,
            x + (a - x) * v,
            s + (b - s) * v,
            y + dy,
            z + dy,
            width,
            thick,
            c,
            offset,
          );
        draw(w, 0, deck ? 1.85 : 0, deck ? 0x707473 : 0x606366);
        if (deck || kind) {
          for (const k of [-1, 1])
            draw(
              deck ? 0.58 : 0.33,
              deck ? 0.86 : 0.035,
              deck ? 1 : 0,
              deck ? 0xe3dfd2 : 0xbcb8a3,
              k * (w / 2 - 0.46),
            );
          if (w > 8) draw(0.19, 0.05, 0, 0xe8e4da);
        }
      }
      for (; post < dist + length; post += kind === 3 ? 49 : 33) {
        const u = (post - dist) / length,
          h = top(post);
        if (h < 3) continue;
        const px = x + u * (a - x),
          ps = s + u * (b - s);
        box(px, (h + SEA) / 2 - 0.93, ps, 3.2, h - SEA - 1.7, 3.2, 0xa3a292);
        box(px, h - 2.5, ps, 6.4, 2, 6.4, 0xbfbbac);
        if (kind === 3) {
          const t = (w * 0.39) / length,
            xx = px + t * (b - s),
            ss = ps - t * (a - x);
          box(xx, h + 4, ss, 0.33, 8, 0.33, 0xe3e5e4);
          box(xx, h + 8, ss, 0.82, 0.36, 0.8, 0xffffcf);
        }
      }
      dist += length;
    });
  }
  // Wuyuan Bay's arch and vertical hangers span the two mapped decks.
  const arch = (d, k) => [
    2995 + 0.884 * d - 7 * k,
    4845 + 0.468 * d + 13 * k,
    13.9 + 48 * (1 - (d / 130) ** 2),
  ];
  for (const k of [-1, 1])
    for (let j = -130; j < 130; j += 5) {
      const [x, s, y] = arch(j, k),
        [a, b, z] = arch(j + 5, k);
      detail.strip(x, s, a, b, y, z, 3.3, 3.2, 0xf4f2e8);
      if (j % 10 === 0 && y > 18) box(x, (y + 13) / 2, s, 0.56, y - 13, 0.56, 0xdadcde);
    }
  surfaces.draw(parent);
  walls.draw(parent, { map: windows });
  detail.draw(parent);
  roads.draw(parent);
  const cars = new T.InstancedMesh(
    new T.BoxGeometry(2, 1.45, 4.6),
    new T.MeshLambertMaterial(),
    routes.length,
  );
  const marker = new T.Object3D();
  routes.forEach((route, i) =>
    cars.setColorAt(i, tint.set([0xf4f7fc, 0xc23e26, 0xfef6e7, 0x25333c, 0x3b7a95][i % 5])),
  );
  cars.frustumCulled = false;
  parent.add(cars);
  let previous = -1;
  return (time) => {
    if (time - previous < 0.05) return;
    previous = time;
    routes.forEach(({ path, lengths, m, speed }, i) => {
      const travel = (m + time * speed) % lengths.at(-1);
      let n = 1;
      while (n < path.length - 1 && travel >= lengths[n]) n++;
      const a = path[n - 1],
        b = path[n];
      marker.position.lerpVectors(a, b, (travel - lengths[n - 1]) / (lengths[n] - lengths[n - 1] || 1));
      marker.rotation.y = Math.atan2(b.x - a.x, b.z - a.z);
      marker.updateMatrix();
      cars.setMatrixAt(i, marker.matrix);
    });
    cars.instanceMatrix.needsUpdate = true;
  };
}
