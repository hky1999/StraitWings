// Reproduce the dry, no-wind game runs without inference delays or rendering.
import { readFileSync, writeFileSync } from 'node:fs';
import { KT, newFlight, step } from '../web/flight.mjs';
import assert from 'node:assert/strict';
const fleet = JSON.parse(readFileSync(new URL('../web/assets/fleet/catalog.json', import.meta.url)));
const rows = ['registration,series,rig,destination,touchdown_kt,threshold_to_touchdown_m,rollout_m,rollout_s,peak_spoiler_pct,peak_reverser_travel_pct,peak_wheel_brake_pct,stowed'];
for (const [reg, type] of Object.entries(fleet)) {
  for (const route of ['xiang', 'kinmen']) {
    const f = newFlight(route, type);
    f.auto = true;
    while (!f.finished && f.t < 520) step(f);
    assert(f.success && f.landing.strip === route && f.reverse === 0,reg+' / '+route);
    const l = f.landing;
    rows.push([reg, type.series, type.rig.slice(0,-4),route, (l.speed*KT).toFixed(1),
      l.s.toFixed(1), (f.taxi-l.start).toFixed(1), f.groundTime.toFixed(1),
      ...[l.peakSpoilers,l.peakReverse,l.peakBrake].map(x=>Math.round(x*100)),f.reverse===0].join(','));
  }
}
const csv=rows.join('\n')+'\n';
const path = new URL('../docs/rollout-trials.csv',import.meta.url);
if (process.argv.includes('--check')) assert.equal(readFileSync(path,'utf8').replaceAll('\r\n','\n'),csv);
else writeFileSync(path,csv);
console.log('Completed',rows.length-1,'runway rollouts');
