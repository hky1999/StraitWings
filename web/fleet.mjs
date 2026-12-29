export async function fleet() {
  const response = await fetch(new URL('./assets/fleet/catalog.json', import.meta.url));
  if (!response.ok) throw Error('机队数据加载失败');
  return response.json();
}
export function selection(records, search = location.search) {
  const key = new URLSearchParams(search).get('aircraft')?.toUpperCase();
  return Object.hasOwn(records, key) ? key : 'B-5487';
}
export function filterFleet(records, series, airline, query) {
  const clean = (s) => s.toUpperCase().replace(/[-\s]/g, '');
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
