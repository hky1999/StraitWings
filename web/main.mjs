import * as T from 'three';
import { aircraft } from './aircraft.mjs';
import { airfield } from './airfield.mjs';
import { newFlight, step, clamp, D, FT, KT, STEP, guidance } from './flight.mjs';
import { heading, obstacle } from './terrain.mjs';
import * as routes from './routes/ui.mjs';
import { views } from './views.mjs';
import { fleet, selection } from './fleet.mjs';
let reg, plane;
let tour = -1;
function visit(index) {
  tour = index;
  $('tourInfo').hidden = tour < 0;
  $('title').hidden = tour >= 0;
  $('tour').lastElementChild.textContent = tour < 0 ? '机场巡览' : '返回飞机';
  if (tour < 0) {
    orbitDefault();
    return;
  }
  const [name, x, s, bearing, pitch, range] = views[tour];
  document.querySelector('#tourInfo .eyebrow').lastChild.textContent =
    index === 1 || index === 2 ? '翔安 / 大嶝岛' : index === 3 || index === 4 ? '金门 / 尚义' : 'XMN / ZSAM';
  $('location').textContent = name;
  $('count').textContent = String(index + 1).padStart(2, '0') + ' / ' + views.length;
  az = bearing;
  elev = pitch;
  distance = range;
}
const $ = (s) => document.getElementById(s);
const app = $('app'),
  canvas = $('view'),
  scene = new T.Scene(),
  camera = new T.PerspectiveCamera(48, 1, 0.18, 33000);
let renderer,
  jet,
  world,
  home = true,
  ready = false,
  modal = '',
  simulation,
  mode = 'departure',
  assist = false,
  view = 0;
let az = 0,
  elev = 0,
  distance = 62,
  drag = null,
  acc = 0,
  last = performance.now(),
  clock = 0;
const keys = new Set(),
  touch = { x: 0, y: 0 };
const display = [
  ['空速', 'KT'],
  ['高度', 'FT'],
  ['升降率', 'FPM'],
  ['俯仰', '°'],
  ['推力', '%'],
  ['襟翼', '°'],
  ['起落架', ''],
];
for (const [name, unit] of display) {
  const cell = document.createElement('div');
  cell.className = 'instrument';
  cell.innerHTML = '<small>' + name + '</small><b></b><em>' + unit + '</em>';
  $('deck').append(cell);
}
const indicators = [...$('deck').querySelectorAll('b')];
let audio = null,
  enabled = false,
  severe = false,
  landed = false;
function sound() {
  if (!audio) {
    const ac = new AudioContext(),
      master = ac.createGain();
    const buf = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const wind = ac.createBufferSource(),
      filter = ac.createBiquadFilter();
    wind.buffer = buf;
    wind.loop = true;
    filter.type = 'lowpass';
    filter.frequency.value = 350;
    wind.connect(filter).connect(master);
    wind.start();
    const whine = ac.createOscillator(),
      gain = ac.createGain();
    gain.gain.value = 0.049;
    whine.connect(gain).connect(master);
    whine.start();
    master.connect(ac.destination);
    master.gain.value = 0;
    audio = { ac, whine, master, filter, buf };
  }
  audio.ac.resume();
  enabled = !enabled;
  $('waves').style.display = enabled ? '' : 'none';
  $('muted').style.display = enabled ? 'none' : '';
  $('sound').setAttribute('aria-pressed', String(enabled));
}
function tickSound(f) {
  if (!audio) return;
  const { ac, master, whine, filter, buf } = audio;
  const audible = enabled && !modal && !home && !document.hidden;
  master.gain.setTargetAtTime(audible ? 0.06 + f.power * 0.32 + f.v * 0.0008 : 0, ac.currentTime, 0.08);
  whine.frequency.setTargetAtTime(75 + f.power * 365, ac.currentTime, 0.12);
  filter.frequency.setTargetAtTime(235 + f.power * 510 + f.v * 4, ac.currentTime, 0.09);
  if (audible && ((f.crash && !severe) || (f.landing && !landed))) {
    const source = ac.createBufferSource(),
      g = ac.createGain(),
      low = ac.createBiquadFilter();
    source.buffer = buf;
    low.frequency.value = f.crash?.catastrophic ? 190 : f.crash ? 880 : 390;
    if (f.crash?.catastrophic) {
      const boom = ac.createOscillator(),
        envelope = ac.createGain();
      boom.frequency.setValueAtTime(115, ac.currentTime);
      boom.frequency.exponentialRampToValueAtTime(29, ac.currentTime + 1.1);
      envelope.gain.setValueAtTime(0.47, ac.currentTime);
      envelope.gain.exponentialRampToValueAtTime(0.001, ac.currentTime + 1.4);
      boom.connect(envelope).connect(ac.destination);
      boom.start();
      boom.stop(ac.currentTime + 1.44);
    }
    source.connect(low).connect(g).connect(ac.destination);
    g.gain.value = f.crash ? 0.76 : 0.29;
    g.gain.exponentialRampToValueAtTime(0.001, ac.currentTime + (f.crash ? 1.75 : 0.48));
    source.start();
  }
  severe = !!f.crash;
  landed = !!f.landing;
}

function resize() {
  const w = innerWidth,
    h = innerHeight;
  camera.aspect = w / h;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75, Math.sqrt(3200000 / (w * h))));
  renderer.setSize(w, h, false);
  camera.updateProjectionMatrix();
}
function orbitDefault() {
  az = home ? 133 : 0;
  elev = home ? 6.6 : 12;
  distance = home ? 53 : 62;
}
function reset(isHome, which = mode) {
  if (!ready) return;
  home = isHome;
  mode = which;
  simulation = newFlight(home ? 'departure' : mode, plane);
  simulation.auto = !home && assist;
  routes.begin(simulation);
  if (home) simulation.flaps = 0;
  jet.reset();
  view = 0;
  acc = 0;
  severe = false;
  landed = false;
  closeDialog();
  visit(-1);
  app.dataset.mode = home ? 'home' : 'flight';
  $('cam').textContent = '视角 C';
}
function goHome() {
  if (window.frameElement?.id === 'game') {
    parent.document.getElementById('home').click();
    return;
  }
  reset(true);
}
function closeDialog() {
  modal = '';
  $('overlay').hidden = true;
  keys.clear();
  touch.x = touch.y = 0;
  last = performance.now();
  acc = 0;
}
function showDialog(kind) {
  if (!ready) return;
  routes.invalidate();
  modal = kind;
  keys.clear();
  drag = null;
  touch.x = touch.y = 0;
  $('overlay').hidden = false;
  $('overlay').dataset.kind = kind;
  const f = simulation,
    c = f.crash;
  const buttons = $('dialogButtons');
  buttons.replaceChildren();
  function action(label, fn, primary = false) {
    const btn = document.createElement('button');
    btn.textContent = label;
    if (primary) btn.className = 'primary';
    btn.onclick = fn;
    buttons.append(btn);
  }
  const row = (a, b) => '<div class="keyrow"><span>' + a + '</span><b>' + b + '</b></div>';
  let info = '';
  if (kind === 'help') {
    $('kicker').textContent = reg + '   /   QUICK GUIDE';
    $('dialogTitle').textContent = '操作指南';
    info =
      '<p>厦门高崎国际机场 · ZSAM · 05 跑道</p><p>起飞时按住 W 加至满推力，' +
      simulation.type.rotation +
      ' 节拉杆至约 11°，离地后按 G 收轮，爬升至 500 英尺。</p><p>进近时保持约 ' +
      Math.round(simulation.type.ref * KT) +
      ' 节，' +
      Math.round(33 / Math.sqrt(simulation.type.response)) +
      ' 英尺轻拉到 5° 并收油门。接地后按住空格刹停。</p>' +
      [
        ['W / S', '增加 / 减少推力'],
        ['↓ / ↑', '拉杆 / 推杆'],
        ['A / D 或 ← / →', '左 / 右滚转'],
        ['Q / E', '方向舵 · 地面转向'],
        ['F / V · G', '放 / 收襟翼 · 收放起落架'],
        ['J / K · B · Z', '配平 · 扰流板 · 地面反推'],
        ['空格 · I', '刹车 · 示范 / 接管'],
        ['C · 鼠标拖动 · 滚轮', '换视角 · 环绕 · 缩放'],
        ['L · F4', '当前机库 · 军机机库'],
        ['Esc · R · M', '暂停 · 重试 · 主菜单'],
      ]
        .map((r) => row(...r))
        .join('') +
      '<p>主菜单点「跨海航线」飞往翔安或金门，点航线图旁的倍速可加速巡航。按 X 巡览三个机场。左右键切换观景点，鼠标拖动环绕，滚轮缩放。</p><p>触屏左侧操纵杆向下拉起，右侧控制推力和刹车。操作飞行控制会接管示范。游戏数据仅供娱乐。</p><p>地图 © OpenStreetMap contributors。<a style="color:#bfe4ff" href="./assets/gaoqi.mjs" download>高崎地图</a> · <a style="color:#bfe4ff" href="./assets/region.mjs" download>翔安和金门地图</a>（ODbL 1.0）。部分楼房、桥梁高度和地形为示意。</p>';
    action(home ? '返回' : '继续飞行', closeDialog, true);
  } else if (kind === 'pause') {
    $('kicker').textContent = 'PAUSED   /   RWY 05';
    $('dialogTitle').textContent = '飞行暂停';
    info =
      row('当前任务', f.route ? f.route.dest.name : mode === 'departure' ? '起飞训练' : '五边进近') +
      row('飞行时间', Math.floor(f.t) + ' 秒');
    action('继续飞行', closeDialog, true);
    action('重新开始', () => reset(false));
    action('主菜单', goHome);
  } else {
    $('kicker').textContent = (c ? 'INCIDENT   /   ' : 'FLIGHT LOG   /   ') + reg;
    $('dialogTitle').textContent = c ? c.cause : f.finished;
    if (c)
      info =
        row('撞击速度', Math.round(c.speed * KT) + ' KT') +
        row('垂直速度', Math.round(c.rate * FT * 60) + ' FPM') +
        row('滑移时间', c.slide.toFixed(1) + ' 秒') +
        row('撞后位移', Math.round(Math.hypot(f.x - c.atX, f.s - c.atS)) + ' 米') +
        (c.secondary ? row('二次碰撞', c.secondary) : '') +
        '<p>' +
        (c.catastrophic
          ? '机身前段压溃，发生爆燃，发动机与翼尖部件分离。'
          : c.surface === 'water'
            ? '飞机在海面迫降。'
            : c.broken
              ? '机体受损，发动机与翼尖部件分离。'
              : c.cause.includes('擦尾') ? '机尾接触跑道。请等到提示速度再开始抬轮。'
              : '起落架受损，机腹与地面摩擦。') +
        '</p>';
    else if (f.landing)
      info =
        row('接地率', Math.round(f.landing.sink * FT * 60) + ' FPM') +
        row('接地点', Math.round(f.landing.s) + ' 米') +
        row('距中线', Math.abs(f.landing.x).toFixed(1) + ' 米') +
        row('接地速度', Math.round(f.landing.speed * KT) + ' KT') +
        row('接地至停稳', Math.round(f.taxi - f.landing.start) + ' 米') +
        row('扰流板 / 反推行程', [f.landing.peakSpoilers, f.landing.peakReverse].map(v => Math.round(100*v)+'%').join(' / '));
    info += routes.routeLog(f, row);
    action('再飞一次', () => reset(false), true);
    action('主菜单', goHome);
  }
  $('info').innerHTML = info;
}
function pause() {
  if (home) return;
  if (modal === 'end') return;
  if (modal) closeDialog();
  else showDialog('pause');
}
function toggleAssist() {
  routes.invalidate();
  if (home) {
    assist = !assist;
    $('assist').setAttribute('aria-pressed', String(assist));
  } else if (!simulation.crash) simulation.auto = !simulation.auto;
}
function nextCam() {
  if (home) return;
  view = (view + 1) % 4;
  $('cam').textContent = ['追尾 C', '机长视点 C', '机翼 C', '环绕 C'][view];
  if (view === 3) {
    orbitDefault();
    az = 57;
    elev = 7;
    distance = 52;
  }
}
const flyKeys = [
  'KeyA',
  'KeyD',
  'KeyW',
  'KeyS',
  'KeyE',
  'KeyQ',
  'KeyJ',
  'KeyK',
  'KeyG',
  'KeyB',
  'KeyZ',
  'KeyF',
  'KeyV',
  'Space',
  'ArrowUp',
  'ArrowDown',
  'ArrowLeft',
  'ArrowRight',
];
function act(code) {
  if ($('routes').open) return;
  if (!modal && code === 'KeyL') return $(plane?.military ? 'airshow' : 'hangar').click();
  if (!modal && code === 'F4') return $('airshow').click();
  if (!ready) return;
  if (modal) {
    if (code === 'Escape' || code === 'Enter' || code === 'KeyP' || code === 'KeyH') {
      if (modal === 'end') reset(false);
      else closeDialog();
    } else if (!home && code === 'KeyM') goHome();
    else if (!home && code === 'KeyR') reset(false);
    return;
  }
  if (code === 'KeyH') return showDialog('help');
  if (code === 'KeyN') return sound();
  if (code === 'KeyI') return toggleAssist();
  if (home) {
    if (code === 'KeyX' || code === 'Escape') visit(tour < 0 && code === 'KeyX' ? 0 : -1);
    if (tour >= 0 && ['ArrowRight', 'ArrowLeft'].includes(code))
      visit((tour + (code === 'ArrowRight' ? 1 : -1) + views.length) % views.length);
    if (code === 'Enter' || code === 'KeyT') reset(false, code === 'KeyT' ? 'approach' : 'departure');
    return;
  }
  const f = simulation;
  if (flyKeys.includes(code)) {
    routes.invalidate();
    f.auto = false;
    keys.add(code);
  }
  if (code === 'Escape' || code === 'KeyP') pause();
  if (code === 'KeyM') goHome();
  if (code === 'KeyR') reset(false);
  if (code === 'KeyC') nextCam();
  if (f.crash) return;
  if (code === 'KeyG' && f.airborne) f.gearDown = !f.gearDown;
  if (code === 'KeyB') f.speedbrake = !f.speedbrake;
  if (code === 'KeyZ' && f.landing && !f.airborne) f.reverseArmed = !f.reverseArmed;
  if (code === 'KeyF' || code === 'KeyV')
    f.flapIndex = clamp(f.flapIndex + (code === 'KeyF' ? 1 : -1), 0, f.detents.length - 1);
}
const pressed = (code) => Number(keys.has(code));
function readInput() {
  return {
    throttle: pressed('KeyW') - pressed('KeyS'),
    stick: touch.y || pressed('ArrowDown') - pressed('ArrowUp'),
    roll:
      touch.x ||
      Math.max(pressed('KeyD'), pressed('ArrowRight')) - Math.max(pressed('KeyA'), pressed('ArrowLeft')),
    rudder: pressed('KeyE') - pressed('KeyQ'),
    brake: keys.has('Space'),
    trim: pressed('KeyK') - pressed('KeyJ'),
  };
}
window.addEventListener('keydown', (e) => {
  if (e.altKey || e.metaKey || e.ctrlKey) return;
  if (
    ['Enter', 'Space'].includes(e.code) &&
    ['BUTTON', 'A'].includes(document.activeElement.tagName) &&
    document.activeElement.matches(':focus-visible')
  )
    return;
  if (flyKeys.includes(e.code) || ['Enter', 'F4'].includes(e.code)) e.preventDefault();
  if (!e.repeat) act(e.code);
});
window.addEventListener('keyup', (e) => keys.delete(e.code));
window.addEventListener('resize', resize);
function blur() {
  keys.clear();
  drag = null;
  touch.x = touch.y = 0;
  if (!home && !modal && ready) showDialog('pause');
  if (simulation) tickSound(simulation);
}
window.addEventListener('blur', blur);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) blur();
});
for (const [id, code] of Object.entries({
  tour: 'KeyX',
  prev: 'ArrowLeft',
  next: 'ArrowRight',
  takeoff: 'Enter',
  land: 'KeyT',
  guide: 'KeyH',
  help: 'KeyH',
  menuButton: 'KeyM',
  selectButton: 'KeyL',
  pause: 'KeyP',
  assist: 'KeyI',
  auto: 'KeyI',
  cam: 'KeyC',
  gear: 'KeyG',
  flaps: 'KeyF',
    spoilers: 'KeyB',
    reverse: 'KeyZ',
  sound: 'KeyN',
})) {
  $(id).onclick = () => {
    if (id === 'flaps' && simulation.flapIndex === simulation.detents.length - 1) simulation.flapIndex = -1;
    act(code);
    keys.delete(code);
    $(id).blur();
  };
}
$('full').onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await app.requestFullscreen();
  } catch {
    $('full').hidden = true;
  }
};
if (!document.fullscreenEnabled) $('full').hidden = true;
$('waves').style.display = 'none';
for (const btn of document.querySelectorAll('[data-key]')) {
  btn.onpointerdown = (e) => {
    btn.setPointerCapture(e.pointerId);
    act(btn.dataset.key);
  };
  btn.onlostpointercapture = () => keys.delete(btn.dataset.key);
}
const stick = $('stick');
stick.onpointerdown = (e) => {
  stick.setPointerCapture(e.pointerId);
  routes.invalidate();
  simulation.auto = false;
  stick.onpointermove(e);
};
stick.onpointermove = (e) => {
  if (!stick.hasPointerCapture(e.pointerId)) return;
  const rect = stick.getBoundingClientRect(),
    d = rect.width * 0.35;
  touch.x = clamp((e.clientX - rect.x - rect.width / 2) / d, -1, 1);
  touch.y = clamp((e.clientY - rect.y - rect.height / 2) / d, -1, 1);
  stick.firstElementChild.style.transform = 'translate(' + touch.x * d + 'px,' + touch.y * d + 'px)';
};
stick.onlostpointercapture = () => {
  touch.x = touch.y = 0;
  stick.firstElementChild.style.transform = '';
};
canvas.onpointerdown = (e) => {
  if (modal || !ready) return;
  if (!home && view !== 3) {
    view = 3;
    orbitDefault();
    $('cam').textContent = '环绕 C';
  }
  canvas.setPointerCapture(e.pointerId);
  drag = { x: e.clientX, y: e.clientY };
};
canvas.onpointermove = (e) => {
  if (!drag) return;
  az -= (e.clientX - drag.x) * 0.25;
  elev = clamp(elev + (e.clientY - drag.y) * 0.19, -78, 86);
  drag.x = e.clientX;
  drag.y = e.clientY;
};
canvas.onlostpointercapture = () => (drag = null);
canvas.onwheel = (e) => {
  if (modal || !ready) return;
  if (!home && view !== 3) {
    view = 3;
    orbitDefault();
    $('cam').textContent = '环绕 C';
  }
  distance = clamp(distance * Math.exp(e.deltaY * 0.001), tour < 0 ? 18 : 130, tour < 0 ? 154 : 4500);
};
const point = new T.Vector3(),
  offset = new T.Vector3();
function placeCamera(f) {
  const obj = jet.model;
  const aspect = camera.aspect;
  const zoom = f.type.scale;
  const c = f.crash;
  const inside = !home && view === 1 && !c;
  obj.visible = !inside;
  if (tour >= 0) {
    const [, x, s] = views[tour],
      a = az * D,
      b = clamp(elev, 5, 89) * D;
    point.set(x, 5, -s);
    offset.set(Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)).multiplyScalar(distance);
    camera.position.copy(point).add(offset);
    camera.lookAt(point);
    camera.fov = aspect < 1 ? 72 : 54;
  } else if (inside) {
    camera.position
      .set(
        -0.51,
        plane.series === '747-8' ? 8.3 : plane.clearance + 0.76 * plane.width,
        -(plane.length / 2 - plane.nose * 0.87),
      )
      .applyQuaternion(obj.quaternion)
      .add(obj.position);
    camera.quaternion.copy(obj.quaternion);
    camera.rotateX(-4 * D);
    camera.fov = 66;
  } else if (view === 2 && !home && !c) {
    camera.position
      .set(plane.width * 0.575, plane.clearance + plane.width * 0.74, plane.length * 0.16)
      .applyQuaternion(obj.quaternion)
      .add(obj.position);
    point
      .set(plane.span * 0.3, plane.clearance + plane.width * 0.5, plane.length * 0.04)
      .applyQuaternion(obj.quaternion)
      .add(obj.position);
    camera.lookAt(point);
    camera.fov = 66;
  } else {
    const orbit = home || view === 3;
    const bearing =
      (c
        ? c.catastrophic
          ? c.side * (63 + clamp(c.time * 9, 0, 46))
          : clamp(c.time * 31, 0, 93)
        : orbit
          ? az
          : 0) *
        D -
      f.yaw * D;
    const angle = (c ? (c.catastrophic ? 19 : 12) : orbit ? elev : 11) * D;
    const r = zoom * (c ? 55 : orbit ? distance : 62) * Math.max(1, (home ? 1.47 : 1.12) / aspect);
    camera.fov = home ? 34 : view === 3 ? 39 : 50;
    const height = ((home ? 4.98 : c ? 3.75 : 6) * plane.height) / 12.55;
    point.set(f.x, f.h + height, -f.s);
    offset
      .set(Math.sin(bearing) * Math.cos(angle), Math.sin(angle), Math.cos(bearing) * Math.cos(angle))
      .multiplyScalar(r);
    if (c) {
      // Raise the observer to keep a nearby building out of the sight line.
      for (let i = 1; i < 9; i++) {
        let blocked = false;
        for (let d = 0.13; d <= 1.01; d += 0.08) {
          if (obstacle(point.x + offset.x * d, -point.z - offset.z * d, point.y + offset.y * d - 2)) {
            blocked = true;
            break;
          }
        }
        if (!blocked) break;
        const a = angle + i * 7 * D;
        offset
          .set(Math.sin(bearing) * Math.cos(a), Math.sin(a), Math.cos(bearing) * Math.cos(a))
          .multiplyScalar(r);
      }
    }
    camera.position.copy(point).add(offset);
    camera.position.y = Math.max(1.25, camera.position.y);
    if (home) point.y += r * (aspect < 1 ? 0.01 : 0.055);
    else if (!c && view === 0) point.y += 1.05;
    if (c && c.time < 1.1) camera.position.y += 0.27 * c.severity * Math.sin(c.time * 79) * (1.1 - c.time);
    camera.lookAt(point);
    if (modal === 'end' && aspect > 1.2) camera.rotateY(-0.137);
  }
  camera.updateProjectionMatrix();
}
function hud(f) {
  $('vehicle').textContent = reg + ' · ' + (f.auto ? 'AUTO' : 'RWY 05');
  $('phase').textContent = f.crash
    ? '事故模拟'
    : f.landing
      ? '着陆滑跑'
      : f.mode === 'approach'
        ? '五边进近'
        : f.airborne
          ? f.success
            ? '自由飞行'
            : '初始爬升'
          : '起飞滑跑';
  let hdg = (heading + f.yaw + 3600) % 360;
  $('hdg').textContent = String(Math.round(hdg) % 360).padStart(3, '0') + '°';
  $('rose').style.backgroundPositionX = 112 - hdg * 2.4 + 'px';
  $('hint').textContent = (f.auto && !f.route ? '自动示范　·　' : '') + guidance(f);
  const val = [
    Math.round(f.v * KT),
    Math.round(Math.max(0, f.h) * FT),
    Math.round(f.w * FT * 6) * 10,
    f.pitch.toFixed(1),
    Math.round(100 * f.lever),
    Math.round(f.flaps),
    f.gear > 0.99 ? '放下' : f.gear < 0.01 ? '收起' : Math.round(f.gear * 100) + '%',
  ];
  indicators.forEach((el, i) => (el.textContent = val[i]));
  routes.routeHud(f);
  $('auto').classList.toggle('active', f.auto);
  $('auto').textContent = f.auto ? '手动接管 I' : 'AI 接管 I';
  $('auto').setAttribute('aria-pressed',String(f.auto));
  $('auto').disabled = !!f.crash;
  $('spoilers').classList.toggle('active', f.speedbrake);
  $('reverse').hidden = !f.landing;
  $('reverse').classList.toggle('active', f.reverse > .01);
  $('reverse').textContent = f.reverseArmed ? '反推 Z' : '反推关 Z';
}
let lastHUD = 0;
function frame(now) {
  const dt = modal ? 0 : clamp((now - last) / 1000, 0, 0.16);
  last = now;
  clock += dt;
  if (!home && !modal) {
    acc += dt * routes.pace(simulation);
    const inputs = readInput();
    while (acc >= STEP) {
      step(simulation, inputs);
      acc -= STEP;
    }
    routes.dispatch(simulation);
    if (simulation.finished) showDialog('end');
  }
  if (home && !drag) simulation.spin += dt * 0.31;
  jet.update(simulation, dt);
  placeCamera(simulation);
  world(camera, jet.model, clock);
  renderer.render(scene, camera);
  if (now - lastHUD > 60) {
    lastHUD = now;
    if (!home) hud(simulation);
    tickSound(simulation);
  }
  requestAnimationFrame(frame);
}
async function start() {
  try {
    const catalog = await fleet();
    reg = selection(catalog);
    plane = catalog[reg];
    $('logbook').href = './logbook.html?show=' + encodeURIComponent(reg);
    $(plane.military ? 'airshow' : 'hangar').href += '&aircraft=' + encodeURIComponent(reg);
    $('registration').textContent = reg;
    $('operator').textContent = plane.operator;
    $('model').textContent = (plane.manufacturer === 'BOEING' ? 'Boeing ' : '') + plane.type;
    $('loading').textContent = '正在装载 ' + reg + '…';
    renderer = new T.WebGLRenderer({
      canvas,
      antialias: true,
      powerPreference: 'high-performance',
      logarithmicDepthBuffer: true,
    });
    resize();
    world = airfield(scene, renderer);
    jet = await aircraft(scene, plane);
    ready = true;
    routes.connect(reset);
    const startMode = new URLSearchParams(location.search).get('start');
    if (['departure', 'approach'].includes(startMode)) {
      history.replaceState(null, '', '?aircraft=' + encodeURIComponent(reg));
      reset(false, startMode);
    } else reset(true);
    $('loading').hidden = true;
    $('tour').disabled = $('takeoff').disabled = $('land').disabled = false;
    if (startMode === 'routes') {
      const dest = new URLSearchParams(location.search).get('destination');
      if (dest === 'xiang' || dest === 'kinmen') {
        $('routeAssist').checked = true;
        reset(false, dest);
      } else $('routePick').click();
    }
    requestAnimationFrame(frame);
  } catch (err) {
    console.error(err);
    const loading = $('loading');
    loading.hidden = false;
    loading.dataset.error = String(err?.message || err);
    loading.textContent = '机体或场景加载失败。';
    const retry = document.createElement('button');
    retry.textContent = '重新加载';
    retry.onclick = () => location.reload();
    loading.append(retry);
  }
}
start();
