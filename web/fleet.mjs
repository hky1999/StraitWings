export async function fleet(search=location.search) {
  const p = new URLSearchParams(search);
  const key = p.get('aircraft')?.toUpperCase();
  const display = p.get('section')==='airshow';
  const response = await fetch(new URL(display?'./assets/airshow/catalog.json':'./assets/fleet/catalog.json', import.meta.url));
  if (!response.ok) throw Error('机队数据加载失败');
  const rows=await response.json();
  if (key && !p.has('section') && !Object.hasOwn(rows,key)) {
    const military = await fleet('?section=airshow');
    if (Object.hasOwn(military,key)) return military;
  }
  return rows;
}
export function selection(records, search = location.search) {
  const key = new URLSearchParams(search).get('aircraft')?.toUpperCase();
  return Object.hasOwn(records, key) ? key : Object.hasOwn(records,'054') ? '054' : 'B-5487';
}
export function filterFleet(records, series, airline, query) {
  const clean = (s) => s.toUpperCase().replace(/[-\s/]/g, '').replace('FA18','F18')
    .replace(/^歼轰/,'JH').replace(/^歼/,'J').replace(/^运/,'Y').replace(/^轰/,'H');
  const q = clean(query);
  return Object.entries(records).filter(([reg, a]) => {
    if ((series && a.series !== series) || (airline && a.operator !== airline)) return false;
    if (q === '7378') return a.series === '737 MAX 8';
    return [
      reg,
      a.series === 'A320' ? 'A320ceo' : a.series,
      a.type,
      a.operator,
      a.title,
      a.engine || '',
      a.manufacturer,
    ].some((s) => clean(s).includes(q));
  });
}
