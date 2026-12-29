import * as T from 'three';
import { strips, world } from './network.mjs';

export function arrivalFields(parent, box, plane, material, pave, texture) {
  const white = 0xfaf8ed,
    blue = 0x456b80;
  function build(r) {
    const a = (-r.yaw * Math.PI) / 180;
    const at = (x, s, y, w, h, l, color) => {
      const p = world(r, x, s);
      box(p.x, y, p.s, w, h, l, color, a);
    };
    const flat = (x, s, w, l, y, col, overlay = null, extra = 0) => {
      const p = world(r, x, s);
      let mat;
      if (overlay) mat = material(col, { map: overlay, transparent: true });
      else {
        const map = pave.clone();
        map.repeat.set(w / 25, l / 25);
        mat = material(col, { map });
      }
      return plane(p.x, p.s, y, w, l, mat, a + extra);
    };
    flat(0, r.length / 2, 58, r.length + 40, -0.03, 0x9ea1ab);
    flat(0, r.length / 2, 45, r.length, 0, 0xffffff);
    for (let s = 120; s < r.length - 100; s += 60) at(0, s, 0.012, 0.82, 0.015, 30, white);
    for (const k of [-1, 1]) {
      at(k * 22, r.length / 2, 0.012, 0.42, 0.014, r.length, white);
      for (let s = 0; s < r.length; s += 40) {
        at(24 * k, s, 0.16, 0.4, 0.3, 0.4, 0x51504e);
        at(24 * k, s, 0.44, 0.66, 0.29, 0.67, s > r.length - 615 ? 0xffbb4c : white);
      }
    }
    for (const end of [0, 1]) {
      const station = (t) => (end ? r.length - t : t);
      const tex = texture(512, 512, (g, w, h) => {
        g.fillStyle = '#fbfaf0';
        g.font = '900 396px Arial';
        g.textAlign = 'center';
        g.textBaseline = 'middle';
        g.fillText(end ? String(+r.ref + 18) : r.ref, w / 2, h * 0.55, 482);
      });
      flat(0, station(68), 18, 32, 0.014, white, tex, end ? Math.PI : 0);
      for (let j = -22; j <= 22; j += 2) at(j, station(0), 0.18, 0.68, 0.34, 0.6, end ? 0xff4036 : 0x51ff98);
      for (const k of [-1, 1]) {
        for (let j = 0; j < 6; j++) at(k * (2.9 + j * 3.04), station(22), 0.016, 1.7, 0.012, 32, white);
        at(k * 12, station(320), 0.016, 6.1, 0.012, 48, white);
        for (const s of [150, 470, 620, 770, 920])
          for (let j = 0; j < (s < 500 ? 3 : s < 700 ? 2 : 1); j++)
            at(k * (10 + j * 2.5), station(s), 0.012, 1.7, 0.014, 21, white);
      }
      for (let n = 1; n <= 16; n++)
        for (let i = -2; i <= 2; i++) at(i * 2, station(-24 * n), 0.75, 0.59, 0.46, 0.5, white);
    }
    const tower = (x, s, h) => {
      at(x, s, h * 0.5, 12, h, 12, 0xdcd8cf);
      at(x, s, h, 20, 4, 20, 0xa5a8a7);
      at(x, s, h + 4, 22, 6.5, 22, blue);
      at(x, s, h + 8, 24, 1.3, 24, white);
      at(x, s, h + 15, 0.64, 14, 0.64, white);
    };
    const parked = (x, s, k, n) => {
      at(x, s, 3.6, 37, 3.68, 3.4, white);
      at(x, s, 3.4, 6, 1.1, 34, 0xd3dbdf);
      at(x + k * 17, s, 7, 4, 9, 1, [0x1495c2, 0xca4739, 0x237c71][n % 3]);
      at(x + k * 14, s, 5, 5, 0.74, 12, 0xced2d5);
      for (const v of [-1, 1]) at(x - 4 * k, s + v * 7, 2, 5, 2.5, 2.3, 0xb6c0c5);
    };
    if (r.id === 'xiang') {
      flat(1145, 1795, 1590, 1100, -0.095, 0xffffff);
      // Taxi-in lines, gate markings, access roads and terminal frontage.
      for (const k of [-1, 1]) {
        for (const x of [328, 1930]) at(x + k * 7, 1835, -0.049, 0.6, 0.011, 1048, 0xf9c452);
        for (let j = 0; j < 11; j++) {
          const x = 1145 + k * (84 + 43 * j);
          at(x, 2185, -0.054, 0.45, 0.012, 83, 0xeeca49);
          at(x, 2155, -0.05, 18, 0.012, 0.65, 0xdddcce);
        }
        at(1145 + k * 74, 995, -0.11, 18, 0.016, 505, 0x676b68);
        for (let j = 0; j < 4; j++) {
          const x = 1145 + k * (166 + j * 66);
          at(x, 996, -0.11, 57, 0.015, 349, 0x767773);
          for (let v = 0; v < 19; v++) at(x, 830 + v * 18, -0.084, 55, 0.011, 0.6, 0xe4e4d0);
          for (let v = 0; v < 6; v++) at(x, 847 + v * 54, 2.4, 4, 4.8, 4, 0x41694a);
        }
        for (let j = 0; j < 3; j++) at(1145, 1219 - j * 24, 2.6 + j * 1.35, 304 + j * 20, 3.8, 20, 0x9a9ea3);
      }
      for (const k of [-1, 1])
        for (let j = 0; j < 10; j++) {
          const x = 1145 + k * 607,
            s = 1388 + 75 * j;
          at(x + k * 35, s, 7, 35, 4.3, 6, white);
          at(x + k * 49, s, 4, 6, 8, 7, 0xb2bdc1);
          at(x + k * 104, s, -0.039, 115, 0.02, 0.42, 0xffd25c);
          if (j % 3 !== 1) parked(x + k * 79, s, k, j);
        }
      // Triple stepped roofs with raised gable ends above the central hall.
      for (let layer = 0; layer < 3; layer++) {
        const span = 193 - layer * 39,
          depth = 246 - layer * 44;
        const g = new T.BufferGeometry(),
          coords = [],
          tri = [];
        for (let i = -20; i <= 20; i++) {
          const t = i / 20;
          for (let side = -1; side <= 1; side++) {
            const p = world(r, 1150 + span * t, 1421 + depth * side * 0.5);
            coords.push(p.x, 30 + layer * 7 + 6 * (1 - Math.abs(side)) + 10 * t ** 6, -p.s);
          }
          for (let j = 0; j < 2 && i < 20; j++) {
            const v = (i + 20) * 3 + j;
            tri.push(v, v + 1, v + 4, v, v + 4, v + 3);
          }
        }
        g.setAttribute('position', new T.Float32BufferAttribute(coords, 3));
        g.setIndex(tri);
        g.computeVertexNormals();
        parent.add(
          new T.Mesh(
            g,
            new T.MeshStandardMaterial({
              side: T.DoubleSide,
              color: layer === 1 ? 0xc4d1d6 : 0xeff0e9,
              roughness: 0.65,
            }),
          ),
        );
      }
      tower(770, 1040, 72);
    } else if (r.id === 'kinmen') {
      tower(-342, 2580, 27);
      for (let i = 0; i < 7; i++) {
        at(-215, 2605 + i * 42, -0.052, 27, 0.01, 0.47, 0xffd95a);
        at(-400, 2642 + i * 38, 2.6, 5, 5.2, 5, 0x446142);
      }
      for (let i = 0; i < 6; i++) {
        const s = 2655 + i * 41;
        at(-345, s, 18.6, 71, 1.25, 4, 0xe2ddd0);
        at(-301, s, 5.8, 24, 3.8, 4, 0xd7dbd7);
        if (i !== 2 && i !== 4) parked(-267, s, 1, i);
      }
      for (let i = 0; i < 3; i++) at(-342, 2694 + i * 66, 19, 72, 2.7, 56, 0x668b9a);
    }
  }
  for (const strip of strips) build(strip);
}
