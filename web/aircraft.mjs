import * as T from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { D, clamp } from './flight.mjs';
import { crumple, fireball } from './damage.mjs';
import { drawTexture } from './airfield.mjs';

export async function aircraft(scene) {
  const { scene: model } = await new GLTFLoader().loadAsync(
    new URL('./assets/B-5487.glb', import.meta.url).href,
  );
  scene.add(model);
  const controls = [],
    fans = [],
    wheels = [],
    engines = [],
    tips = [];
  model.traverse((n) => {
    if (n.isMesh) {
      n.castShadow = true;
      n.receiveShadow = true;
    }
    if (n.material?.map) n.material.map.anisotropy = 8;
    const { part, drive } = n.userData;
    if (drive) controls.push(n);
    if (part === 'rolling axle') wheels.push(n);
    if (part === 'CFM56 fan') fans.push(n);
    if (part === 'CFM56-7B') engines.push(n);
    if (part === 'winglet') tips.push(n);
    if (part === 'windscreen') {
      n.material.color.setRGB(0.62, 0.81, 0.96);
      n.material.emissive.setHex(0x142738);
    }
  });
  const temp = new T.Quaternion(),
    a = new T.Vector3(),
    b = new T.Vector3();
  function animate(f) {
    model.position.set(f.x, f.h + 0.018, -f.s);
    model.rotation.set(f.pitch * D, -f.yaw * D, -f.bank * D, 'YXZ');
    for (const node of controls) {
      const { drive, curve, part } = node.userData;
      const val =
        part === 'flight spoiler'
          ? Math.max(f.spoilers, clamp((f.aileron * Math.sign(node.position.x) - 0.13) * 0.77, 0, 1))
          : f[drive];
      let j = 1;
      while (j < curve.length - 1 && curve[j][0] < val) j++;
      const [x, l] = curve[j - 1],
        [y, r] = curve[j],
        t = clamp((val - x) / (y - x), 0, 1);
      node.position.lerpVectors(a.fromArray(l), b.fromArray(r), t);
      node.quaternion.fromArray(l, 3).slerp(temp.fromArray(r, 3), t);
    }
    for (const n of fans) n.rotation.z = -f.spin;
    for (const n of wheels) n.rotation.x = -f.taxi / (n.parent.userData.part === 'main gear' ? 0.56 : 0.365);
  }
  const particles = effects(scene),
    deform = crumple(model),
    blast = fireball(scene, drawTexture);
  const chunks = [];
  function detach(node, f) {
    const home = node.parent,
      pose = node.matrix.clone(),
      center = new T.Box3().setFromObject(node).getCenter(new T.Vector3());
    const g = new T.Group();
    scene.add(g);
    g.position.copy(center);
    g.attach(node);
    const v = new T.Vector3(f.crash.vx * 0.73 + f.crash.side * 4, 3.7, f.crash.vs * -0.73);
    chunks.push({
      g,
      node,
      home,
      pose,
      v,
      side: f.crash.side,
      r: node.userData.part === 'winglet' ? 0.38 : 1.21,
    });
  }
  function update(f, dt) {
    animate(f);
    const c = f.crash;
    deform.update(c);
    blast(c);
    if (c?.broken && !chunks.length && (f.h < 2.5 || c.time > 0.4)) {
      model.updateMatrixWorld(true);
      detach(engines[c.side < 0 ? 0 : 1], f);
      detach(tips[c.side < 0 ? 0 : 1], f);
    }
    for (const o of chunks) {
      o.v.y -= 9.81 * dt;
      o.g.position.addScaledVector(o.v, dt);
      if (o.g.position.y < o.r) {
        o.g.position.y = o.r;
        o.v.y = o.v.y < -0.92 ? -o.v.y * 0.27 : 0;
        const drag = Math.max(0, 1 - (6.7 * dt) / Math.max(0.001, o.v.length()));
        o.v.x *= drag;
        o.v.z *= drag;
      }
      o.g.rotation.z += dt * Math.min(3, o.v.length() * 0.19) * o.side;
      o.g.rotation.x += dt * Math.min(1.9, o.v.length() * 0.12);
    }
    particles.update(f, dt);
  }
  function reset() {
    for (const { g, node, home, pose } of chunks) {
      home.add(node);
      pose.decompose(node.position, node.quaternion, node.scale);
      scene.remove(g);
    }
    chunks.length = 0;
    deform.reset();
    blast(null);
    particles.reset();
  }
  return { model, update, reset };
}

function effects(scene) {
  const grad = drawTexture(96, 96, (g) => {
    const glow = g.createRadialGradient(48, 48, 0, 48, 48, 48);
    for (const [t, a] of [
      [0, 1],
      [0.42, 0.66],
      [0.78, 0.19],
      [1, 0],
    ])
      glow.addColorStop(t, 'rgba(255,255,255,' + a + ')');
    g.fillStyle = glow;
    g.fillRect(0, 0, 96, 96);
  });
  const pool = Array.from({ length: 180 }, () => {
    const mesh = new T.Sprite(new T.SpriteMaterial({ map: grad, transparent: true, depthWrite: false }));
    mesh.visible = false;
    scene.add(mesh);
    return { mesh, v: new T.Vector3(), life: 0 };
  });
  const tread = new T.InstancedMesh(
    new T.PlaneGeometry(),
    new T.MeshBasicMaterial({ color: 0x231f1e, transparent: true, opacity: 0.45, depthWrite: false }),
    1600,
  );
  tread.count = 0;
  scene.add(tread);
  const m = new T.Matrix4(),
    q = new T.Quaternion(),
    p = new T.Vector3(),
    scale = new T.Vector3();
  let cursor = 0,
    debt = 0,
    last = null;
  function reset() {
    for (const o of pool) {
      o.mesh.visible = false;
      o.life = 0;
    }
    tread.count = 0;
    debt = 0;
    last = null;
  }
  function emit(f, kind, offset) {
    const o = pool[cursor++ % pool.length],
      s = o.mesh,
      c = f.crash;
    const flame = kind === 'flame',
      spark = kind === 'spark',
      water = kind === 'water',
      smoke = kind === 'smoke';
    const dx = Math.cos(f.yaw * D) * offset,
      ds = Math.sin(f.yaw * D) * offset;
    o.kind = kind;
    o.life = o.initial = spark
      ? 0.25 + Math.random() * 0.35
      : flame
        ? 0.35 + Math.random() * 0.44
        : smoke
          ? 2.9
          : 1.15;
    o.size = spark ? 0.2 : water ? 2.4 : flame ? 1.7 : smoke ? 3.4 : 1.1;
    if (c?.catastrophic && (smoke || flame)) {
      o.size *= smoke ? 2.4 : 2.1;
      o.initial *= smoke ? 1.5 : 2;
      o.life = o.initial;
    }
    s.visible = true;
    s.position.set(f.x + dx, f.h + (water ? 0.8 : c ? 1.45 : 0.15), -f.s + ds);
    o.v.set(
      (Math.random() - 0.5) * (water ? 16 : 6),
      water ? Math.random() * 14 : smoke ? 6 : spark ? Math.random() * 6 : flame ? 5 : 1.7,
      (Math.random() - 0.5) * 3,
    );
    if (c?.catastrophic && (smoke || flame)) {
      s.position.x += Math.sin(f.yaw * D) * 6;
      s.position.z -= Math.cos(f.yaw * D) * 6;
      o.v.y *= 1.6;
      o.v.x += 1.8;
    }
    if (c) {
      o.v.x += c.vx * 0.32;
      o.v.z -= c.vs * 0.32;
    }
    s.material.color.setHex(
      spark
        ? 0xffb037
        : flame
          ? 0xff6010
          : water
            ? 0xe8fcff
            : smoke
              ? 0x252b32
              : kind === 'soil'
                ? 0xbba079
                : 0xd9dce0,
    );
    s.material.rotation = Math.random() * 6.28;
    s.material.blending = flame || spark ? T.AdditiveBlending : T.NormalBlending;
  }
  function update(f, dt) {
    if (!dt) return;
    const c = f.crash;
    const landing = f.landing && f.groundTime < 0.42;
    if (c || landing) {
      const water = c?.surface === 'water';
      debt += dt * (c ? 92 : 46);
      while (debt >= 1) {
        debt--;
        if (landing) emit(f, 'rubber', Math.random() < 0.5 ? -2.86 : 2.86);
        else if (water && c.time < 3.8) emit(f, 'water', (Math.random() - 0.5) * 8);
        else if (c.fire && Math.random() < 0.63)
          emit(f, Math.random() > 0.48 ? 'smoke' : 'flame', 3 * c.side);
        else if (f.v > 3 && !water && f.h < 0.32)
          emit(
            f,
            c.surface === 'soil' ? 'soil' : Math.random() < 0.66 ? 'spark' : 'smoke',
            c.side * (Math.random() * 3 + 0.6),
          );
      }
    }
    if ((f.landing || c) && f.v > 1 && f.h > -1.9 && f.h < 0.24) {
      let z = -f.s;
      if (last) {
        const length = Math.hypot(f.x - last.x, z - last.z);
        if (length > 1.2) {
          const angle = Math.atan2(f.x - last.x, z - last.z);
          q.setFromEuler(new T.Euler(-Math.PI / 2, angle, 0, 'YXZ'));
          scale.set(c ? 1.25 : 0.36, length + 0.15, 1);
          for (const k of [-1, 1]) {
            if (tread.count >= 1600) break;
            p.set(
              (last.x + f.x) / 2 + 2.86 * k * Math.cos(angle),
              0.038,
              (z + last.z) / 2 - 2.86 * k * Math.sin(angle),
            );
            tread.setMatrixAt(tread.count++, m.compose(p, q, scale));
          }
          last = { x: f.x, z };
          tread.instanceMatrix.needsUpdate = true;
          tread.frustumCulled = false;
        }
      } else last = { x: f.x, z };
    }
    for (const o of pool) {
      if (o.life <= 0) continue;
      o.life -= dt;
      if (o.life <= 0) {
        o.mesh.visible = false;
        continue;
      }
      const t = 1 - o.life / o.initial;
      o.mesh.position.addScaledVector(o.v, dt);
      if (o.kind === 'water' || o.kind === 'spark') o.v.y -= 12 * dt;
      const sz = o.size * (0.6 + 2.7 * t);
      o.mesh.scale.set(sz, o.kind === 'spark' ? 0.12 : sz, 1);
      o.mesh.material.opacity = (1 - t) * (o.kind === 'smoke' ? 0.54 : 0.92);
    }
  }
  return { reset, update };
}
