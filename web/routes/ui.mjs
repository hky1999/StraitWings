import { destinations, leg } from './network.mjs';
import { land } from '../terrain.mjs';
const $ = (id) => document.getElementById(id);
let local =
  location.hostname === '127.0.0.1' && new URLSearchParams(location.search).get('pilot') === 'local';
if (location.hostname === '127.0.0.1') {
  try {
    if (local) sessionStorage.setItem('routePilot', '1');
    else local = sessionStorage.getItem('routePilot') === '1';
  } catch {
    /* Restricted browser storage. The launcher URL still works. */
  }
}
let current,
  request,
  epoch = 0;
const position = (x, s) => [34 + 0.00525 * (x * 0.615 + s * 0.788), 57 + 0.00525 * (x * 0.788 - s * 0.615)];
function mapBase(canvas, route) {
  const ctx = canvas.getContext('2d');
  ctx.setTransform(2, 0, 0, 2, 0, 0);
  ctx.fillStyle = '#123951';
  ctx.fillRect(0, 0, 202, 148);
  ctx.fillStyle = '#31636c';
  for (const outline of land) {
    ctx.beginPath();
    for (const ring of outline) {
      for (let i = 0; i < ring.length; i += 2)
        ctx[i ? 'lineTo' : 'moveTo'](...position(ring[i], ring[i + 1]));
      ctx.closePath();
    }
    ctx.fill('evenodd');
  }
  ctx.lineWidth = 1.5;
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  for (const p of [{ x: 0, s: 0 }, { x: 0, s: 2400 }, route.gate, route.dest])
    ctx.lineTo(...position(p.x, p.s));
  ctx.strokeStyle = '#ffd269';
  ctx.stroke();
  ctx.setLineDash([]);
  for (const [d, label] of [
    [{ x: 0, s: 0 }, '高崎'],
    [destinations.xiang, '翔安'],
    [destinations.kinmen, '金门'],
  ]) {
    const [x, y] = position(d.x, d.s);
    ctx.fillStyle = d === route.dest ? '#ffce65' : 'white';
    ctx.beginPath();
    ctx.arc(x, y, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.font = '600 12px "Microsoft YaHei",sans-serif';
    ctx.fillText(label, x - 12, y - 8);
  }
  ctx.fillStyle = '#e4f7ff';
  ctx.font = '10px sans-serif';
  ctx.fillText('N ↑', 174, 19);
}
function setup() {
  const css = document.createElement('link');
  css.rel = 'stylesheet';
  css.href = new URL('./routes.css', import.meta.url);
  document.head.append(css);
  const choose = document.createElement('button');
  choose.id = 'routePick';
  choose.disabled = true;
  choose.innerHTML =
    '<svg viewBox="0 0 28 26"><path fill="none" stroke="currentColor" stroke-width="2" d="M6 17C-3-6 24 32 22 8 M5 17a3 3 0 1 0 .1 0 M22 2a3 3 0 1 0 .1 0"/></svg>跨海航线';
  document.querySelector('#launch .actions').append(choose);
  $('app').insertAdjacentHTML(
    'beforeend',
    '<dialog id="routes"><div class="route-top"><small>STRAIT WINGS　/　跨海航线</small><button id="closeRoute" aria-label="关闭">×</button></div><h2>从厦门高崎出发</h2><div id="legs"></div><p id="routeNote"></p><label><input id="routeAssist" type="checkbox" checked> 自动驾驶 · 随时按 I 接管</label></dialog><aside id="tracker" hidden><div class="route-top"><b id="routeTitle"></b><button id="pace" title="切换模拟倍速">1×</button></div><canvas id="movingMap" width="404" height="296"></canvas><div id="crew"></div></aside>',
  );
  for (const [id, d] of Object.entries(destinations)) {
    const el = document.createElement('button');
    el.id = 'to-' + id;
    el.innerHTML =
      '<canvas width="404" height="296"></canvas><strong>' +
      d.name +
      '　→</strong><small>RWY ' +
      d.ref +
      '　/　约 ' +
      (id === 'xiang' ? '5' : '6.5') +
      ' 分钟</small>';
    $('legs').append(el);
    mapBase(el.querySelector('canvas'), leg(id));
  }
  $('routeNote').textContent = local
    ? '本机 Game2Player 读取提示，实时控制器负责转向和着陆。推理超时会切换到规则控制。'
    : '网页使用规则自动驾驶。本机模型联飞请双击 browser-pilot.cmd。航线为游戏设计。';
  $('closeRoute').onclick = () => $('routes').close();
  $('pace').onclick = () => {
    const r = current?.route;
    if (!r || !current.auto) return;
    r.scale = r.scale >= 8 ? 1 : r.scale * 2;
    $('pace').blur();
  };
}
setup();
export function connect(start) {
  $('routePick').disabled = false;
  $('routePick').onclick = () => $('routes').showModal();
  for (const id of Object.keys(destinations)) {
    $('to-' + id).onclick = () => {
      $('routes').close();
      start(false, id);
    };
  }
}
export function invalidate() {
  epoch++;
  const q = current?.route?.order;
  if (q && !q.closed) current.route.order = null;
}
export function begin(f) {
  invalidate();
  current = f;
  const r = f.route;
  $('tracker').hidden = !r;
  if (!r) return;
  f.auto = $('routeAssist').checked;
  r.model = local;
  r.image = document.createElement('canvas');
  r.image.width = 404;
  r.image.height = 296;
  mapBase(r.image, r);
  $('routeTitle').textContent = '高崎 → ' + (r.dest.id === 'kinmen' ? '金门' : '翔安');
}
export function pace(f) {
  const r = f.route;
  if (!r || !f.auto || f.crash || f.finished) return 1;
  return r.model && r.order && !r.order.closed && !r.order.decision && !r.order.failed ? 1 : r.scale;
}
export async function dispatch(f) {
  const r = f.route,
    q = r?.order;
  if (request || !f.auto || !q || q.closed || q.sent || !r.model || f.finished || f.crash) return;
  q.sent = true;
  const ticket = epoch;
  request = new AbortController();
  const timer = setTimeout(() => request.abort(), 22000);
  try {
    const response = await fetch('/pilot/' + q.phase, {
      method: 'POST',
      headers: { 'X-Strait-Wings': 'route' },
      signal: request.signal,
    });
    if (!response.ok) throw Error('Unavailable');
    const answer = await response.json();
    if (
      ticket === epoch &&
      r.order === q &&
      !q.closed &&
      current === f &&
      f.auto &&
      !f.crash &&
      !f.finished
    ) {
      q.decision = answer.key;
      q.failed = q.decision !== q.key;
    }
  } catch {
    if (ticket === epoch && r.order === q) q.failed = true;
  } finally {
    clearTimeout(timer);
    request = null;
  }
}
export function routeHud(f) {
  const r = f.route;
  if (!r) return;
  if (!f.crash && !f.finished) $('phase').textContent = r.stage;
  const pending = r.order && !r.order.closed && !r.order.decision && !r.order.failed;
  $('pace').disabled = !f.auto;
  $('pace').textContent = pace(f) + '×';
  $('crew').textContent = f.finished
    ? '航程记录'
    : !f.auto
      ? '手动驾驶'
      : !r.model
        ? '规则自动驾驶'
        : pending
          ? '本机模型推理中…'
          : '模型采纳 ' +
            r.used +
            ' / ' +
            r.log.length +
            '　' +
            (r.log.at(-1)?.adopted ? r.log.at(-1).key : '规则辅助');
  const ctx = $('movingMap').getContext('2d');
  ctx.drawImage(r.image, 0, 0);
  ctx.save();
  ctx.scale(2, 2);
  ctx.translate(...position(f.x, f.s));
  ctx.rotate(((f.yaw + 52.037) * Math.PI) / 180);
  ctx.fillStyle = '#fff7cb';
  ctx.beginPath();
  ctx.moveTo(0, -8);
  ctx.lineTo(5, 6);
  ctx.lineTo(0, 3);
  ctx.lineTo(-5, 6);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}
export function routeLog(f, row) {
  const r = f.route;
  if (!r) return '';
  return (
    row('目标', r.dest.name + ' · ' + r.dest.ref) +
    row('模拟用时', Math.floor(f.t / 60) + ' 分 ' + Math.floor(f.t % 60) + ' 秒') +
    (r.model
      ? row('模型采纳', r.used + ' / ' + r.log.length) +
        '<p>' +
        r.log.map((x) => x.key + (x.adopted ? ' ✓' : ' 规则')).join('　') +
        '</p>'
      : '')
  );
}
