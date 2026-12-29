import { local } from './network.mjs';

const D = Math.PI / 180;
const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
const turn = (yaw) => ((((yaw + 540) % 360) + 360) % 360) - 180;

// A model request is optional and may only advance its own phase. The physics
// loop never waits for HTTP. Each deadline is expressed in simulation time.
// A response may prepare a control, but its phase must still be eligible.
function prepare(f, phase, key) {
  const r = f.route;
  if (r.model && (!r.order || r.order.phase !== phase)) r.order = { phase, key, at: f.t, decision: null };
}
function clearance(f, phase, key, limit) {
  const r = f.route;
  if (!r.model) return true;
  prepare(f, phase, key);
  const q = r.order;
  if (q.closed) return true;
  if (q.decision === key || q.failed || f.t - q.at >= limit) {
    q.closed = true;
    const adopted = q.decision === key && f.t - q.at <= limit;
    if (adopted) r.used++;
    r.log.push({ phase, key, adopted, at: f.t, delay: f.t - q.at });
    return true;
  }
  return false;
}
export function nav(f) {
  const r = f.route,
    d = r.dest;
  const { ref = 72, rotation = 145, drag: dragScale = 1, thrust = 3.9, response = 1 } = f.type ?? {};
  const p = local(d, f.x, f.s);
  const toGate = Math.hypot(r.gate.x - f.x, r.gate.s - f.s);
  const gateCourse = Math.atan2(r.gate.x - f.x, r.gate.s - f.s) / D;
  const lead = Math.max(
    1300,
    2050 * Math.tan(Math.min(1.07, (Math.abs(turn(gateCourse - d.yaw)) * D) / 2)) + 480,
  );
  if (toGate < lead || (p.s > -6250 && Math.abs(p.x) < 2000)) r.final = true;
  r.cross = p.x;
  r.along = p.s;
  r.remaining = r.final ? Math.max(0, -p.s) : toGate + 6500;
  const hdg = r.final ? d.yaw - clamp(Math.atan2(p.x, 835) / D, -50, 50) : f.s < 2350 ? 0 : gateCourse;
  r.course = hdg;
  const diff = turn(hdg - f.yaw);
  const roll = clamp((clamp(diff * 1.74, -28, 28) - f.bank) * 0.24 - f.rollRate * 0.1, -1, 1);
  const target = Math.min(550, 16 + r.remaining * 0.0521);
  r.target = target;
  const flare = r.final && p.s > -210 && f.h < 10 / Math.sqrt(response);
  r.stage = f.landing
    ? '着陆滑跑'
    : !f.airborne
      ? '起飞滑跑'
      : flare
        ? '拉平'
        : r.final
          ? '最后进近'
          : r.remaining < 10500
            ? '下降'
            : f.h < 500
              ? '爬升'
              : '巡航';
  if (!f.auto || f.crash) return {};
  if (f.landing) {
    f.lever = 0;
    f.speedbrake = true;
    return { brake: true, rudder: clamp(-turn(f.yaw - d.yaw) * 0.35 - p.x * 0.09, -1, 1) };
  }
  if (!f.airborne) {
    f.lever = f.v > 14 || clearance(f, 'roll', 'W', 23) ? 1 : 0;
    if (f.v > 38) prepare(f, 'up', 'G');
    return {
      stick: f.v * 1.943844 >= rotation ? clamp((11 - f.pitch) * 0.37 - f.pitchRate * 0.1, -1, 1) : 0,
    };
  }
  if (r.remaining <= 13500 && r.remaining > 10500 && !r.slow) r.slow = clearance(f, 'slow', 'S', 21);
  if (r.remaining <= 11100 && r.remaining > 9800 && r.slow) prepare(f, 'flap', 'F');
  if (!r.final && r.remaining > 9800) {
    if (f.h > 4 && f.gearDown && f.w > 0 && (clearance(f, 'up', 'G', 23) || f.h > 182)) f.gearDown = false;
    f.flapIndex = f.h > 250 ? 0 : f.detents.indexOf(5);
  } else {
    if (r.remaining > 8200 && !r.flap) r.flap = clearance(f, 'flap', 'F', 23);
    if (r.flap || r.remaining <= 8200)
      f.flapIndex = f.detents.indexOf(r.remaining < 7600 ? 30 : f.type.series === '747-8' ? 20 : 15);
    if (!f.gearDown && r.remaining < 8100) prepare(f, 'down', 'G');
    if (!f.gearDown && r.remaining < 7200 && (clearance(f, 'down', 'G', 22) || r.remaining < 6000))
      f.gearDown = true;
  }
  f.speedbrake = false;
  if (f.h < 92 && !r.final && f.s < 3200) {
    f.lever = 1;
    return { stick: clamp((11 - f.pitch) * 0.37 - f.pitchRate * 0.1, -1, 1), roll };
  }
  // Track altitude and speed via the same elevator and throttle as manual flight.
  const speed =
    r.model && !r.slow && r.remaining > 10500
      ? 104
      : ref + clamp((r.remaining - 7200) / 5300, 0, 1) * (104 - ref);
  const w = clamp((target - f.h) * 0.15 - (target < 550 ? f.v * 0.0521 : 0), -7.4, 12);
  const v = Math.max(45, f.v),
    q = (v / ref) ** 2;
  const lift = 1 / (0.716 * q * Math.cos(f.bank * D));
  const alpha = (lift - 0.39 - 0.016 * f.flaps) / 0.092;
  const pitch = flare ? 5.7 : clamp(alpha + Math.atan2(w, v) / D + (w - f.w) * 0.24, -4, 12);
  const drag = dragScale * q * (0.41 + 0.245 * lift ** 2 + 0.16 * f.gear + 0.009 * f.flaps);
  f.lever = flare ? 0 : clamp((drag + (9.81 * w) / v) / thrust + (speed - f.v) * 0.063, 0, 1);
  return { roll, stick: clamp((pitch - f.pitch) * 0.44 - f.pitchRate * 0.12 - f.trim * 0.039, -1, 1) };
}
