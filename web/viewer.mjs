import * as T from 'three';
import { aircraft } from './aircraft.mjs';
import { newFlight, clamp } from './flight.mjs';

function release(group) {
  const resources = new Set();
  group.traverse((o) => {
    if (!o.isMesh) return;
    resources.add(o.geometry);
    resources.add(o.material);
    if (o.material.map) resources.add(o.material.map);
  });
  for (const resource of resources) resource.dispose();
  group.removeFromParent();
}

// This preview redraws only while dragging, changing gear or resizing.
export function viewer(canvas) {
  const renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true });
  const scene = new T.Scene(),
    camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 450);
  const sun = new T.DirectionalLight(0xfff3df, 2.22);
  sun.position.set(-6, 8, -4);
  const rim = new T.DirectionalLight(0xffdfc5, 1.6);
  rim.position.set(5, 3, 6);
  scene.add(new T.HemisphereLight(0xe2efff, 0xb3cbe4, 1.77), sun, rim);
  let active,
    serial = 0,
    az,
    elev,
    drag,
    frame,
    target = 0;
  const centre = new T.Vector3();
  function draw() {
    if (!active) return;
    const { spec, jet, state } = active;
    jet.update(state);
    const aspect = canvas.clientWidth / Math.max(1, canvas.clientHeight);
    const span = Math.max(spec.length, spec.span) * 1.045;
    const half = Math.max(span / 2, (span * aspect * (0.41 + Math.abs(Math.sin(elev)) * 0.58)) / 2);
    centre.set(0, state.h + spec.clearance + spec.width * 0.64, 0);
    camera.position
      .set(-Math.cos(az) * Math.cos(elev), Math.sin(elev), -Math.sin(az) * Math.cos(elev))
      .multiplyScalar(180)
      .add(centre);
    camera.lookAt(centre);
    Object.assign(camera, { left: -half, right: half, top: half / aspect, bottom: -half / aspect });
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }
  function reset() {
    az = 0.52;
    elev = 0.13;
    draw();
  }
  function resize() {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    draw();
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  canvas.onpointerdown = (e) => {
    if (!e.isPrimary) return;
    canvas.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, az, elev };
  };
  canvas.onpointermove = (e) => {
    if (!drag || !e.isPrimary) return;
    az = drag.az + (e.clientX - drag.x) * 0.008;
    elev = clamp(drag.elev + (e.clientY - drag.y) * 0.008, -1.35, 1.35);
    draw();
  };
  canvas.onlostpointercapture = () => {
    drag = null;
  };
  canvas.ondblclick = reset;
  canvas.onkeydown = (e) => {
    if (!e.key.startsWith('Arrow')) return;
    e.preventDefault();
    az += 0.15 * ((e.key === 'ArrowRight') - (e.key === 'ArrowLeft'));
    elev = clamp(elev + 0.1 * ((e.key === 'ArrowUp') - (e.key === 'ArrowDown')), -1.35, 1.35);
    draw();
  };
  function gear(down) {
    target = Number(down);
    cancelAnimationFrame(frame);
    let before = performance.now();
    const tick = (now) => {
      if (!active) return;
      const { state } = active;
      const distance = (now - before) / 1450;
      state.gear += clamp(target - state.gear, -distance, distance);
      before = now;
      draw();
      if (state.gear !== target) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
  }
  async function load(spec) {
    const token = ++serial;
    cancelAnimationFrame(frame);
    if (active) {
      release(active.group);
      active = null;
    }
    renderer.clear();
    const group = new T.Group();
    const jet = await aircraft(group, spec, { preview: true });
    if (token !== serial) {
      release(group);
      return;
    }
    const state = Object.assign(newFlight('departure', spec), {
      s: 0,
      h: 100,
      airborne: true,
      pitch: 7,
      bank: 2,
      flaps: 0,
      gear: target,
      gearDown: !!target,
    });
    active = { jet, state, spec, group };
    scene.add(group);
    reset();
  }
  return { load, gear, reset };
}
