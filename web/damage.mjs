import * as T from 'three';
import { clamp, D } from './flight.mjs';

// The GLB carries the pressure shell, both window bands and fixed details in
// the same local coordinates. A continuous displacement field keeps seams shut.
export function crumple(model, length = 39.47) {
  const scale = length / 39.47;
  const skins = [],
    hidden = [];
  let applied = 0;
  model.traverse((n) => {
    const part = n.userData.part;
    if (part === 'nose gear' || part === 'nose doors') hidden.push(n);
    if (!n.isMesh || !part || part === 'nose gear') return;
    const g = n.geometry;
    if (!g.boundingBox) g.computeBoundingBox();
    if (g.boundingBox.min.z < -8 * scale)
      skins.push({
        node: n,
        g,
        base: g.attributes.position.array.slice(),
        normals: g.attributes.normal.array.slice(),
        color: n.material.color.clone(),
      });
  });
  function apply(amount, side) {
    if (amount === applied) return;
    applied = amount;
    for (const n of hidden) n.visible = amount < 0.25;
    for (const { g, base, normals, node, color } of skins) {
      const pos = g.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const x = base[i * 3],
          y = base[i * 3 + 1],
          z = base[i * 3 + 2];
        const q = clamp((-z / scale - 7.7) / 12, 0, 1),
          a = q * amount;
        const fold = Math.sin(z * 5.8 + 0.48 * x) * 0.39 + Math.cos(z * 3.7 + y * 1.7) * 0.24;
        const offset = side * 2.5 * a * q;
        pos.setXYZ(
          i,
          x * (1 + 0.17 * a + fold * a) + offset,
          y + (1.18 - y) * a * 0.9 + a * (0.85 * fold + 0.3 * Math.sin(z * 2.1)),
          z + a * scale * (7.9 + 0.79 * fold),
        );
      }
      pos.needsUpdate = true;
      if (amount) g.computeVertexNormals();
      else {
        g.attributes.normal.array.set(normals);
        g.attributes.normal.needsUpdate = true;
      }
      g.computeBoundingSphere();
      if (node.userData.part === 'windscreen')
        node.material.color.copy(color).multiplyScalar(1 - 0.89 * amount);
    }
  }
  return {
    update(c) {
      if (c?.crush) apply(c.crush * (1 - Math.pow(1 - clamp(c.time / 0.33, 0, 1), 3)), c.side);
    },
    reset() {
      apply(0, 1);
    },
  };
}

export function fireball(scene, texture) {
  const plume = texture(192, 192, (g, w, h) => {
    // Bake multi-scale turbulence once. Particles expand independently.
    const field = Float32Array.from({ length: 65536 }, () => Math.random() - 0.5);
    const pic = g.createImageData(w, h),
      pixel = pic.data;
    const noise = (x, y) => {
      const i = Math.floor(x),
        j = Math.floor(y);
      const u = x - i,
        v = y - j;
      const fetch = (a, b) => field[(a & 255) + ((b & 255) << 8)];
      return (
        ((1 - u) * fetch(i, j) + u * fetch(i + 1, j)) * (1 - v) +
        ((1 - u) * fetch(i, j + 1) + u * fetch(i + 1, j + 1)) * v
      );
    };
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        let f = 0;
        for (let a = 3; a <= 192; a *= 2) f += noise((x * a) / w, (y * a) / h) * (0.8 / Math.sqrt(a));
        const d = Math.hypot(x / w - 0.5, y / h - 0.5) * 2;
        const v = clamp(1 - d + f * 1.28, 0, 1),
          i = 4 * (x + y * w);
        pixel[i] = 120 + v * 370;
        pixel[i + 1] = v * 309;
        pixel[i + 2] = Math.max(0, v - 0.54) * 368;
        pixel[i + 3] = 255 * clamp(v * 3.5, 0, 1) * clamp((1 - d) * 6, 0, 1);
      }
    g.putImageData(pic, 0, 0);
  });
  const burst = new T.Group(),
    flash = new T.PointLight(0xff8526, 0, 95, 2);
  scene.add(burst);
  burst.add(flash);
  const shards = new T.InstancedMesh(
    new T.BoxGeometry(),
    new T.MeshStandardMaterial({ roughness: 0.68 }),
    68,
  );
  const matrix = new T.Object3D();
  shards.frustumCulled = false;
  burst.add(shards);
  const fragments = [];
  for (let i = 0; i < shards.count; i++) {
    const a = i * 2.39996,
      r = 7 + Math.random() * 26;
    fragments.push({
      vx: r * Math.cos(a),
      vz: r * Math.sin(a),
      vy: 2 + Math.random() * 18,
      size: 0.12 + Math.random() ** 2 * 1.44,
    });
    shards.setColorAt(i, new T.Color([0x363636, 0x6d787a, 0xdddddb, 0x2c5167][i % 4]));
  }
  const lobes = Array.from({ length: 37 }, (_, i) => {
    const a = i * 2.39996,
      r = Math.random() ** 0.5 * 9;
    const obj = new T.Sprite(
      new T.SpriteMaterial({ map: plume, transparent: true, depthWrite: false, fog: false }),
    );
    obj.material.rotation = Math.random() * 6.28;
    burst.add(obj);
    return {
      obj,
      x: r * Math.cos(a),
      z: r * Math.sin(a),
      rise: Math.random() * 12,
      delay: i * 0.01,
      size: 5 + Math.random() * 7,
    };
  });
  burst.visible = false;
  return (c) => {
    burst.visible = !!c?.catastrophic;
    if (!burst.visible) return;
    const t = c.time,
      heading = c.atYaw * D;
    const along = c.nose ? 14 * Math.cos(c.atPitch * D) : 2;
    const h = Math.max(0.2, c.atH + 1.4 + Math.sin(c.atPitch * D) * along);
    burst.position.set(c.atX + along * Math.sin(heading), h, -c.atS - along * Math.cos(heading));
    flash.intensity = 9000 * Math.exp(-t * 3.9);
    for (const { obj, x, z, delay, rise, size } of lobes) {
      const age = t - delay;
      obj.visible = age >= 0 && age < 1.67;
      if (!obj.visible) continue;
      const spread = 1 - Math.exp(-age * 5);
      obj.position.set(x * spread, rise * spread + age * 4, z * spread);
      obj.scale.setScalar(size * spread * (1 + age * 0.4));
      obj.material.color.setRGB(1, Math.max(0.24, 1 - age * 0.82), Math.max(0.05, 1 - age));
      obj.material.opacity = clamp(1.45 - age * 0.9, 0, 1);
    }
    for (let i = 0; i < fragments.length; i++) {
      const { vx, vy, vz, size } = fragments[i];
      const contact = (vy + Math.sqrt(vy ** 2 + 19.62 * h)) / 9.81,
        air = Math.min(t, contact);
      const travel = 1.5 * (1 - Math.exp(-air * 0.67)) + Math.min(0.25, (t - air) * 0.4);
      matrix.position.set(vx * travel, Math.max(0.07 - h, air * vy - 4.905 * air * air), vz * travel);
      matrix.rotation.set(air * vx, air * vz, air * vy);
      matrix.scale.set(size, 0.09, size * 0.34);
      matrix.updateMatrix();
      shards.setMatrixAt(i, matrix.matrix);
    }
    shards.instanceMatrix.needsUpdate = true;
  };
}
