import { fleet, filterFleet, selection } from './fleet.mjs';
const el = (id) => document.getElementById(id);
const url = (reg) => (document.body.dataset.game || './') + '?aircraft=' + encodeURIComponent(reg);
async function init() {
  const records = await fleet();
  const current = selection(records);
  const military=!!records[current].military;
  if(military){
    el('heading').textContent='军机机库';
    document.title='军机机库 · 海峡之翼';
    el('section').textContent='民航机库　→';
    el('section').href='./hangar.html?section=civil';
    el('airline').setAttribute('aria-label','队伍');
    el('airline').options[0].textContent='全部队伍';
    el('query').placeholder='搜索机号、机型或队伍，如 歼-20';
  }
  el('back').href = el('return').href = url(current);
  el('back').textContent = '←　返回飞行首页　·　' + current;
  const series = el('series'),
    airline = el('airline'),
    query = el('query');
  const options = (select, key) => {
    const values = Array.from(new Set(Object.values(records).map((r) => r[key]))).sort((a, b) =>
      a.localeCompare(b, 'zh-CN', { numeric: true }),
    );
    for (const value of values) select.add(new Option(value === 'A320' ? 'A320ceo' : value, value));
    return values.length;
  };
  const types = options(series, 'series'),
    operators = options(airline, 'operator');
  el('summary').textContent = [
    types + ' 种机型',
    military ? operators + ' 支队伍' : operators + ' 家航司',
    Object.keys(records).length + ' 架可驾驶',
  ].join('　/　');
  const params = new URLSearchParams(location.search);
  for (const input of [series, airline, query]) {
    input.value = params.get(input.id) || '';
    if (input.selectedIndex === -1) input.selectedIndex = 0;
    input.addEventListener('input', render);
  }
  function render() {
    const state = new URLSearchParams({ aircraft: current, section:military?'airshow':'civil' });
    for (const input of [series, airline, query]) if (input.value) state.set(input.id, input.value);
    history.replaceState(null, '', '?' + state);
    const rows = filterFleet(records, series.value, airline.value, query.value);
    rows.sort(
      ([l, a], [r, b]) =>
        Number(r === current) - Number(l === current) ||
        a.series.localeCompare(b.series, 'en', { numeric: true }) ||
        l.localeCompare(r),
    );
    el('empty').hidden = rows.length > 0;
    el('count').textContent = rows.length + ' 架飞机';
    const list = document.createDocumentFragment();
    for (const [reg, plane] of rows) {
      const item = el('card').content.cloneNode(true);
      const get = (s) => item.querySelector(s);
      get('.choose').href = url(reg);
      get('img').src = (military?'./assets/airshow/':'./assets/fleet/') + reg + '.webp';
      get('.id b').textContent = military ? plane.number || '舰载型' : reg;
      get('.id span').textContent = plane.type;
      get('.caption span').textContent = plane.operator;
      if (reg === current) {
        get('article').classList.add('selected');
        get('.caption strong').textContent = '已选用 ✓';
      }
      for (const mode of ['departure', 'approach']) {
        const link = get('.' + mode);
        link.href = url(reg) + '&start=' + mode;
        link.setAttribute('aria-label', reg + ' ' + link.textContent);
      }
      list.append(item);
    }
    el('results').replaceChildren(list);
  }
  el('clear').onclick = () => {
    series.value = airline.value = query.value = '';
    render();
    query.focus();
  };
  document.addEventListener('keydown', (event) => {
    if (event.isComposing) return;
    if (event.key === 'Escape' && !(event.target === query && query.value)) el('back').click();
    if (event.key === 'Enter' && event.target === query && el('results').childElementCount === 1)
      document.querySelector('.choose').click();
  });
  render();
}
init().catch((error) => {
  el('summary').textContent = '机库加载失败，请刷新重试。';
  console.error(error);
});
