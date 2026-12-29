import { fleet, filterFleet } from './fleet.mjs';

const $ = (id) => document.getElementById(id);
const game = (reg, mode = '') =>
  (document.body.dataset.game || './') +
  '?aircraft=' +
  encodeURIComponent(reg) +
  (mode ? '&start=' + mode : '');
const maker = { BOEING: 'Boeing', AIRBUS: 'Airbus', COMAC: 'COMAC' };
const clean = (reg) => reg.toUpperCase().replace(/[-\s]/g, '');
let preview,
  selected,
  catalog,
  visible,
  all,
  serial = 0;

async function exhibit(reg, scroll = false) {
  selected = reg;
  const plane = catalog[reg];
  const token = ++serial;
  const label = maker[plane.manufacturer] + ' ' + plane.type;
  $('reg').textContent = reg;
  $('operator').textContent = plane.operator + ' · ' + label;
  $('depart').href = game(reg, 'departure');
  $('route').href = game(reg, 'routes');
  $('home').href = game(reg);
  document.title = reg + ' · ' + plane.operator + ' | 我坐过的飞机';
  for (const card of $('fleet').children) {
    const current = card.dataset.reg === reg;
    card.classList.toggle('selected', current);
    card.querySelector('.show').setAttribute('aria-pressed', current);
  }
  saveState();
  if (scroll)
    $('sky').scrollIntoView({
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    });
  $('poster').src = './assets/fleet/' + reg + '.webp';
  $('poster').alt = reg + ' ' + plane.operator + ' ' + label;
  $('poster').hidden = false;
  $('gesture').hidden = true;
  document.querySelector('canvas').style.visibility = 'hidden';
  $('gear').disabled = $('reset').disabled = true;
  $('loading').hidden = false;
  $('loading').textContent = '正在装载 ' + reg + '…';
  try {
    const { viewer } = await import('./viewer.mjs');
    if (token !== serial) return;
    preview ??= viewer(document.querySelector('canvas'));
    await preview.load(plane);
    if (token !== serial) return;
    $('poster').hidden = true;
    document.querySelector('canvas').style.visibility = 'visible';
    $('loading').hidden = true;
    $('gesture').hidden = false;
    $('gear').disabled = $('reset').disabled = false;
  } catch (error) {
    if (token !== serial) return;
    console.warn('3D preview unavailable', error);
    $('loading').textContent = '静态预览 · 请检查网络连接和 WebGL 2 支持';
  }
}

function saveState() {
  const u = new URL(location.href);
  for (const id of ['series', 'airline', 'query']) {
    if ($(id).value) u.searchParams.set(id, $(id).value);
    else u.searchParams.delete(id);
  }
  if (selected) u.searchParams.set('show', selected);
  history.replaceState(null, '', u);
}
function display() {
  const rows = filterFleet(catalog, $('series').value, $('airline').value, $('query').value.trim());
  visible = rows.map(([reg]) => reg);
  $('empty').hidden = !!rows.length;
  $('count').textContent =
    rows.length === all.length ? rows.length + ' 架' : rows.length + ' / ' + all.length + ' 架';
  $('next').disabled = $('prev').disabled = visible.length < 2;
  const frag = document.createDocumentFragment();
  for (const [reg, plane] of rows) {
    const node = $('entry').content.cloneNode(true);
    const card = node.querySelector('article');
    const button = card.querySelector('.show');
    card.dataset.reg = reg;
    card.classList.toggle('selected', reg === selected);
    button.setAttribute('aria-pressed', reg === selected);
    button.setAttribute('aria-label', '展示 ' + reg + ' ' + plane.operator + ' ' + plane.type);
    button.onclick = () => exhibit(reg, true);
    card.querySelector('img').src = './assets/fleet/' + reg + '.webp';
    card.querySelector('.caption strong').textContent = reg;
    card.querySelector('.caption span').textContent = plane.type;
    card.querySelector('.carrier').textContent = plane.operator;
    const direct = card.querySelector('.direct');
    direct.href = game(reg, 'departure');
    direct.setAttribute('aria-label', '驾驶 ' + reg + ' 起飞');
    frag.append(node);
  }
  $('fleet').replaceChildren(frag);
  saveState();
}
function cycle(delta) {
  if (!visible.length) return;
  const index = visible.indexOf(selected);
  exhibit(
    visible[
      index < 0 ? (delta < 0 ? visible.length - 1 : 0) : (index + visible.length + delta) % visible.length
    ],
  );
}
async function init() {
  const [data, ids] = await Promise.all([
    fleet('?section=civil'),
    fetch(new URL('./assets/logbook.json', import.meta.url)).then((r) => r.json()),
  ]);
  // Newly added game aircraft must not become a passenger record automatically.
  all = ids.filter((id) => Object.hasOwn(data, id));
  if (all.length !== ids.length || !all.length || new Set(all).size !== all.length)
    throw Error('Invalid registrations');
  catalog = Object.fromEntries(all.map((reg) => [reg, data[reg]]));
  const fields = [
    ['airline', 'operator'],
    ['series', 'series'],
  ];
  const params = new URLSearchParams(location.search);
  const counts = [all.length];
  for (const [id, key] of fields) {
    const choices = [...new Set(Object.values(catalog).map((item) => item[key]))].sort((a, b) =>
      a.localeCompare(b, 'zh-CN', { numeric: true }),
    );
    for (const name of choices) $(id).add(new Option(name === 'A320' ? 'A320ceo' : name, name));
    if (choices.includes(params.get(id))) $(id).value = params.get(id);
    counts.push(choices.length);
    $(id).onchange = display;
  }
  $('totals').replaceChildren(
    ...counts.map((n, i) => {
      const item = document.createElement('span'),
        num = document.createElement('b');
      num.textContent = n;
      item.append(num, ['架飞机', '家航司', '个机型系列'][i]);
      return item;
    }),
  );
  $('query').value = params.get('query') || '';
  $('query').oninput = display;
  $('query').onkeydown = (e) => {
    if (!e.isComposing && e.key === 'Enter' && visible.length === 1) exhibit(visible[0], true);
  };
  $('clear').onclick = () => {
    $('series').value = $('airline').value = $('query').value = '';
    display();
    $('query').focus();
  };
  $('prev').onclick = () => cycle(-1);
  $('next').onclick = () => cycle(1);
  $('reset').onclick = () => preview.reset();
  $('gear').onclick = () => {
    const down = $('gear').getAttribute('aria-pressed') !== 'true';
    $('gear').setAttribute('aria-pressed', down);
    $('gear').textContent = down ? '收起起落架' : '放下起落架';
    preview.gear(down);
  };
  display();
  const choice = clean(params.get('show') || '');
  await exhibit(all.find((reg) => clean(reg) === choice) ?? visible[0] ?? all[0]);
}
init().catch((err) => {
  $('totals').textContent = '乘机册加载失败，请刷新重试。';
  $('loading').hidden = true;
  console.error(err);
});
