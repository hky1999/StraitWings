// Local coordinates in metres: x right, s along runway 05, h above pavement.
// Fixed-step entertainment model. These coefficients are not aircraft operating data.
export const STEP = 1 / 120,
  KT = 1.943844,
  FT = 3.28084,
  D = Math.PI / 180,
  FLAPS = [0, 1, 2, 5, 10, 15, 25, 30, 40];
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const slew = (v, b, a) => v + clamp(b - v, -a, a);
import { airstrip, leg } from './routes/network.mjs';
import { nav } from './routes/autopilot.mjs';
import { runway, onIsland, obstacle, SEA, END } from './terrain.mjs';
const rad = (v) => v * D;
import { handling } from './handling.mjs';
import { geometry, support } from './contact.mjs';
import { bend, response } from './structure.mjs';
import rollout from './assets/rollout.json' with {type: 'json'};
export function newFlight(mode = 'departure', spec) {
  const type = handling(spec);
  type.contact = geometry(spec);
  const detents = type.series === '747-8' ? [0, 1, 5, 10, 20, 25, 30]
    : type.series.startsWith('787-') ? [0, 1, 5, 15, 20, 25, 30] : FLAPS;
  let inbound = mode === 'approach';
  return {
    mode,
    route: leg(mode),
    type,
    t: 0,
    x: 0,
    s: inbound ? -1890 : 95,
    h: inbound ? 115 : 0,
    pitch: inbound ? 2.72 : 0,
    bank: 0,
    yaw: 0,
    v: inbound ? type.ref : 0,
    w: inbound ? (-3.75 * type.ref) / 72 : 0,
    power: inbound ? type.approachPower : 0,
    lever: inbound ? type.approachPower : 0,
    gear: 1,
    gearDown: true,
    detents,
    flapIndex: detents.indexOf(inbound ? 30 : 5),
    flaps: inbound ? 30 : 5,
    spoilers: 0,
    speedbrake: false,
    reverse: 0,
    reversePower: 0,
    reverseArmed: true,
    wheelBrake: 0,
    trim: 0,
    rudder: 0,
    elevator: 0,
    aileron: 0,
    flex: 0,
    flexRate: 0,
    rollRate: 0,
    pitchRate: 0,
    airborne: inbound,
    landing: null,
    crash: null,
    success: false,
    finished: '',
    auto: false,
    runTime: 0,
    spin: 0,
    taxi: 0,
    groundTime: 0,
    bounces: 0,
    departed: false,
  };
}
export function pilot(f) {
  const c = {};
  if (f.mode === 'departure' && f.success && f.airborne && !f.departed) {
    f.hold ??= f.h;
    const targetSpeed = f.type.ref * 1.35;
    const levelLift = (f.type.ref / Math.max(40, f.v)) ** 2 / .716;
    const alpha = (levelLift - .39 - .016 * f.flaps) / .092;
    const vertical = clamp((f.hold - f.h) * .14, -5, 5);
    const target = clamp(alpha + Math.atan2(vertical, Math.max(35, f.v)) / D + (vertical-f.w)*.22,-5,13);
    f.lever = clamp(.36 + (targetSpeed-f.v)*.05,0,1);
    c.stick = clamp((target-f.pitch)*.39-f.pitchRate*.13-f.trim*.039,-1,1);
    c.roll = clamp(-.17*f.bank-.09*f.rollRate,-1,1);
  } else if (f.mode === 'departure' && !f.departed) {
    f.lever = 1;
    if (f.v * KT >= f.type.rotation) c.stick = clamp((11 - f.pitch) * 0.37 - f.pitchRate * 0.1, -1, 1);
    if (f.airborne && f.h > 4 && f.w > 0) f.gearDown = false;
  } else if (f.airborne) {
    const flare = f.h < 10 / Math.sqrt(f.type.response) && f.s > -180;
    f.lever = flare ? 0 : clamp(f.type.approachPower + (f.type.ref - f.v) * 0.025, 0, 0.55);
    const aim = flare ? 5.75 : 2.72 + clamp((115 - (f.s + 1890) * 0.0521 - f.h) * 0.11, -1, 1);
    c.stick = clamp((aim - f.pitch) * 0.48 - f.pitchRate * 0.11, -1, 1);
  } else {
    f.lever = 0;
    c.autobrake = true;
  }
  return c;
}
function impact(f, cause, surface, normalSpeed, side = 0, zone = null, hit = null) {
  const frontal = surface === 'structure';
  const water = surface === 'water';
  const severity = clamp(
    normalSpeed * 0.042 + f.v * 0.0017 + Math.abs(f.bank) * 0.007 + (frontal ? 0.68 : 0),
    0.08,
    1,
  );
  // A hard touchdown can rebound on intact gear. Once the forward structure
  // collapses, the normal component is dissipated instead of returning as lift.
  const nose = frontal || cause === '机鼻撞地';
  const vertical = Math.max(0, -f.w);
  const crush = water ? 0 : clamp((vertical - 7) / 26 + (nose ? f.v / 123 : 0), 0, 1);
  const catastrophic = !water && f.v > 35 && (vertical > 17 || (nose && (frontal || vertical > 10)));
  // Resolve forward and lateral momentum independently after the initial impulse.
  const primary = side || Math.sign(f.bank || f.rudder || f.x || 0.1);
  let damage = null;
  if (frontal) {
    damage=response(f,'nose',[0,f.type.length*.5,f.type.noseHeight],f.v);
  } else if (!water && zone) {
    const [x,y,z]=hit;
    const pitch=f.pitch*D, bank=f.bank*D;
    const descent = -f.w - D*f.pitchRate*(y*Math.cos(pitch)+(x*Math.sin(bank)-z*Math.cos(bank))*Math.sin(pitch))
      + D*f.rollRate*Math.cos(pitch)*(x*Math.cos(bank)+z*Math.sin(bank));
    damage=response(f,zone,hit,descent);
  }
  f.crash = {
    damage,
    cause,
    surface,
    side: primary,
    severity,
    time: 0,
    crush,
    nose,
    catastrophic,
    slide: 0,
    atX: f.x,
    atS: f.s,
    atH: f.h,
    atYaw: f.yaw,
    atPitch: f.pitch,
    speed: f.v,
    rate: Math.abs(f.w),
    rollVelocity: -primary * (6 + severity * 25),
    pitchVelocity: clamp(-f.pitch * 0.9 + normalSpeed * 1.25, -16, 32),
    yawRate: primary * (1 + severity * 11),
    vx: f.v * Math.sin(f.yaw * D),
    vs: f.v * Math.cos(f.yaw * D),
    broken: catastrophic || (!water && severity > 0.61),
    fire: catastrophic || (!water && severity > 0.7 && f.v > 35),
  };
  // A strike at the nose or wing tip transfers much of the impulse to rotation.
  // The centre of mass is still descending until the belly meets the surface.
  f.w = water ? -Math.max(2, normalSpeed * 0.24) : f.h > 0.5 ? Math.min(-1, f.w * 0.56) : 0;
  f.airborne = false;
  f.auto = false;
  f.lever = 0;
  f.success = false;
}
function aftermath(f, dt) {
  const c = f.crash;
  c.time += dt;
  const water = c.surface === 'water',
    structure = c.surface === 'structure';
  const speed = Math.hypot(c.vx, c.vs);
  if (speed > 0.5) c.slide += dt;
  const drag = water
    ? 2.5 + speed * 0.35 + speed * speed * 0.005
    : 4.1 + 4.7 * c.severity + speed * speed * 0.0018;
  let next = Math.max(0, speed - drag * dt);
  if (structure && c.time < 0.28) next *= Math.exp(-6 * dt);
  if (c.catastrophic) next *= Math.exp(-dt * (c.time < 0.34 ? 2.7 : 0.62));
  if (!water && !structure && f.h < 12 && speed > 1) {
    const hit = obstacle(f.x + Math.sin(f.yaw * D) * 12, f.s + Math.cos(f.yaw * D) * 12, f.h + 1.8);
    if (hit) {
      next = 0;
      c.secondary = hit;
    }
  }
  const k = next / Math.max(0.001, speed);
  c.vs *= k;
  c.vx *= k;
  f.v = next;
  f.s += c.vs * dt;
  f.x += c.vx * dt;
  f.power = slew(f.power, 0, dt * 0.35);
  f.yaw += dt * c.yawRate;
  c.yawRate *= Math.exp(-dt * (water ? 0.64 : next < 2 ? 3 : 0.21));
  const settled = water ? SEA - 1.3 - Math.min(1.9, c.time * 0.26) : -f.type.clearance;
  f.h += f.w * dt;
  if (water) f.w += ((settled - f.h) * 3.8 - 2.15 * f.w) * dt;
  else {
    f.w -= 9.81 * dt;
    if (f.h < settled) {
      f.h = settled;
      f.w = 0;
    }
  }
  const rest = c.side * (c.broken ? 7 : 2.2);
  c.rollVelocity += ((rest - f.bank) * 11 - c.rollVelocity * 4.4) * dt;
  c.pitchVelocity +=
    (((water ? -3 : -0.45) - f.pitch) * (c.catastrophic ? 53 : 13) -
      (c.catastrophic ? 14 : 5.6) * c.pitchVelocity) *
    dt;
  f.bank += c.rollVelocity * dt;
  f.pitch += c.pitchVelocity * dt;
  f.gear = slew(f.gear, 0, dt * (water ? 0.5 : 1.45));
  if (!water) {
    const front = f.type.noseArm * (0.97 - 0.43 * c.crush * clamp(c.time / 0.28, 0, 1));
    const edge = Math.max(
      -Math.sin(f.pitch * D) * front - f.type.noseHeight - 0.3,
      Math.sin(f.pitch * D) * f.type.tailArm - f.type.tailHeight - 0.1,
      Math.abs(Math.sin(f.bank * D)) * f.type.halfSpan - f.type.wingHeight - 0.2,
    );
    f.h = Math.max(f.h, edge);
  }
  if ((next < 0.5 && c.time > (c.catastrophic ? 6.7 : 3.5)) || c.time > 16) f.finished = '事故模拟结束';
}
function groundContact(f) {
  if (f.h > f.type.halfSpan * 1.6) return;
  const strip = airstrip(f.x, f.s);
  const water = !strip && !runway(f.x, f.s) && !onIsland(f.x, f.s);

  const sink = Math.max(0, -f.w);
  const {body, wheel, point, pivot, axle} = support(f);
  const hit=[f.bank<0?-point[0]:point[0],point[1],point[2]];
  const tire = f.gear < .98 ? -Infinity : Math.abs(f.bank) > 7 || f.pitch < -3 ? wheel : pivot;
  const origin = f.h + pivot;
  if (origin > Math.max(body, tire) + (water ? SEA : 0)) return;
  if (water) {
    impact(f, '触水', 'water', sink);
    return;
  }
  const onRunway = !!strip || (f.s >= 0 && runway(f.x, f.s));
  const surface = onRunway ? 'pavement' : 'soil';
  if (body >= origin && point[0] > .56*f.type.halfSpan) {
    impact(f, f.bank > 0 ? '右翼触地' : '左翼触地', surface, sink + 5, Math.sign(f.bank), 'wing', hit);
    return;
  }
  if (body >= origin && (point[1] > .6*f.type.noseArm || point[1] < -.45*f.type.tailArm)) {
    impact(f, point[1] > 0 ? '机鼻撞地' : '尾部擦地', surface, sink + 3, 0, point[1]>0?'nose':'tail',hit);
    return;
  }
  if (f.gear < 0.98) {
    impact(f, '起落架未锁定 · 机腹擦地', surface, sink, 0, point[0]>.2*f.type.halfSpan?'engine':'belly',hit);
    return;
  }
  if (body >= origin) {
    impact(f, point[0] > .2*f.type.halfSpan ? '发动机触地' : '机身触地', surface, sink + 2, 0, point[0]>.2*f.type.halfSpan?'engine':'belly',hit);
    return;
  }
  if (!onRunway) {
    impact(f, f.s < 0 ? '接地过早' : '跑道外接地', surface, sink + 2, 0,'gear',axle);
    return;
  }
  if (sink > 4.5 || Math.abs(f.bank) > 7 || f.pitch < -3 || f.pitch > 11) {
    impact(f, sink > 4.5 ? '重着陆 · 起落架损坏' : '接地姿态超限', surface, sink, 0,'gear',axle);
    return;
  }
  f.h = 0;
  if (sink > 3.3 && f.bounces < 2 && f.pitch > 0) {
    f.bounces++;
    f.w = sink * 0.28;
    f.h = 0.002;
    return;
  }
  f.landing = { sink, s: strip?.s ?? f.s, x: strip?.x ?? f.x, strip: strip?.r.id ?? 'gaoqi',
    start: f.taxi, speed: f.v, deployed: false, peakReverse: 0, peakSpoilers: 0, peakBrake: 0 };
  f.w = 0;
  f.airborne = false;
  f.groundTime = 0;
  f.departed = true;
}
export function step(f, c = {}, dt = STEP) {
  if (f.finished) return;
  f.t += dt;
  if (f.crash) {
    aftermath(f, dt);
    return;
  }
  if (f.route) {
    const input = nav(f);
    if (f.auto) c = input;
  } else if (f.auto) c = pilot(f);
  else f.hold = undefined;
  f.lever = clamp(f.lever + (c.throttle || 0) * dt * 0.43, 0, 1);
  f.flaps = slew(f.flaps, f.detents[f.flapIndex], dt * 2.3 * Math.sqrt(f.type.response));
  f.trim = clamp(f.trim + (c.trim || 0) * dt, -4, 6);
  f.gear = slew(f.gear, +f.gearDown, dt / f.type.gearTime);
  const [target, spoilerTime, sleeveTime, strength, idleKt, delay] = f.type.military ? [2.6,.52,.8,0,0,.46] : rollout[f.type.series];
  const landed = !f.airborne && f.landing && f.gear > .99;
  const idle = landed && f.lever < .06;
  if (idle && !f.landing.deployed && f.v > 12 && f.groundTime >= .12) {
    f.speedbrake = f.landing.deployed = true;
  }
  if (landed && f.lever > .16) f.speedbrake = f.landing.deployed = false;
  f.spoilers = slew(f.spoilers, +f.speedbrake, dt / (landed ? spoilerTime : .90));
  const reverse = strength>0 && idle && f.reverseArmed && f.groundTime > .38 && f.v * KT > 32;
  f.reverse = slew(f.reverse, +!!reverse, dt / sleeveTime);
  const demand = reverse && f.reverse >= .96 ? clamp((f.v * KT - idleKt + 14) / 14, .08, 1) : 0;
  f.reversePower = slew(f.reversePower, demand, dt / (demand > f.reversePower ? 1.65 : .88));
  for (const [name, value] of [
    ['aileron', c.roll],
    ['elevator', c.stick],
    ['rudder', c.rudder],
  ]) {
    f[name] = slew(f[name], value || 0, dt * 3.8);
  }
  f.power += (f.lever - f.power) * (1 - Math.exp(-dt * f.type.spool));
  f.spin += dt * (4 + (f.power + .65 * f.reversePower) * 49);
  f.taxi += dt * f.v;
  const spd = f.v,
    v2 = (spd / f.type.ref) ** 2;
  const gamma = Math.atan2(f.w, Math.max(1, spd));
  const aoa = f.pitch - gamma / D;
  let lift = 0.39 + 0.016 * f.flaps + 0.092 * clamp(aoa, -11, 14);
  lift *= clamp(1 - Math.max(0, aoa - 14) * 0.052, 0.33, 1) * (1 - 0.63 * f.spoilers);
  bend(f,.716*v2*lift,dt);
  const accel = 9.81 * (0.716 * v2 * lift * Math.cos(rad(f.bank)) - 1);
  const drag =
    f.type.drag * v2 * (0.41 + 0.245 * lift * lift + 0.16 * f.gear + 0.009 * f.flaps + 1.05 * f.spoilers);
  let drive = f.type.thrust * f.power - drag - 9.81 * Math.sin(gamma);
  if (!f.airborne) {
    f.groundTime += dt;
    const control = clamp(((spd / f.type.ref) * 72 - 45) / 23, 0, 1);
    if (f.elevator > .1 && control > 0) f.rotation ??= spd * KT;
    if (f.pitch < .1 && f.elevator <= 0) f.rotation = undefined;
    const limit = f.type.contact.limit;
    const rate = f.rotation < f.type.rotation - 5 ? 6.5 : 3.6 * clamp((limit-f.pitch-1.05)/2.5,.035,1);
    f.pitchRate = control * rate * f.type.response * f.elevator - f.pitch * (1 - Math.abs(f.elevator)) * 1.05;
    f.pitch = clamp(f.pitch + dt * f.pitchRate, 0, limit);
    if (f.pitch >= limit) {
      impact(f, landed ? '滑跑擦尾' : '起飞擦尾', 'pavement', 3, 0, 'tail',f.type.contact.tail);
      return;
    }
    f.bank = slew(f.bank, 0, dt * 6);
    f.yaw += f.rudder * clamp(spd * 0.46 * f.type.response, 0, 8) * dt;
    // Autobrake modulates wheel pressure to reach a total deceleration.
    // Spoilers already change lift and drag above. Do not add their drag twice.
    const load = clamp(-accel / 9.81, .08, 1);
    const capacity = 4.16 * load;
    drive -= .155 + (idle ? strength * f.reversePower * f.reverse * clamp(spd / 48, 0, 1) : 0);
    const setpoint = target * clamp((f.groundTime - delay) / 1.15, 0, 1);
    const braking = c.brake ? 1 : c.autobrake && idle && f.groundTime > delay
      ? clamp((setpoint + drive) / capacity, 0, 1) : 0;
    f.wheelBrake = slew(f.wheelBrake, braking, dt * 1.8);
    drive -= capacity * f.wheelBrake;
    if (landed) {
      f.landing.peakReverse = Math.max(f.landing.peakReverse, f.reverse);
      f.landing.peakSpoilers = Math.max(f.landing.peakSpoilers, f.spoilers);
      f.landing.peakBrake = Math.max(f.landing.peakBrake, f.wheelBrake);
    }
    if (f.pitch > 4 && accel > 0 && spd > 50 && f.groundTime > 0.2) {
      f.airborne = true;
      f.h = 0.01;
      f.w = 0.1;
      f.landing = null;
      f.reverse = f.reversePower = f.wheelBrake = 0;
      f.reverseArmed = true;
    }
  } else {
    f.rollRate += (22 * f.type.response * f.aileron - 2.7 * f.rollRate) * dt * 1.95;
    f.bank = clamp(f.bank + dt * f.rollRate, -68, 68);
    if (f.h >= 2) f.rotation = undefined;
    const gain = f.rotation != null && f.elevator > 0 ? clamp(.13 + f.h*.45,.13,1) : 1;
    const pitchDemand = 6.9 * f.type.response * f.elevator * gain + 0.27 * f.trim - 0.22 * Math.max(0, aoa - 12);
    f.pitchRate += (pitchDemand - f.pitchRate) * dt * 4.6;
    f.pitch = clamp(f.pitch + f.pitchRate * dt, -39, 26);
    f.yaw += ((9.81 * Math.tan(rad(f.bank))) / Math.max(spd, 35) / D + 2.6 * f.type.response * f.rudder) * dt;
    f.w = clamp(f.w + clamp(accel, -17, 24) * dt, -85, 46);
    f.h += f.w * dt;
  }
  f.v = clamp(f.v + drive * dt, 0, 217);
  f.x += Math.sin(rad(f.yaw)) * f.v * dt;
  f.s += Math.cos(rad(f.yaw)) * f.v * dt;
  const hit =
    obstacle(f.x, f.s, f.h) ||
    obstacle(
      f.x + Math.sin(f.yaw * D) * f.type.noseArm * 0.89,
      f.s + Math.cos(f.yaw * D) * f.type.noseArm * 0.89,
      f.h + 2.2 + Math.sin(f.pitch * D) * f.type.noseArm * 0.89,
    );
  if (hit) {
    impact(f, hit, 'structure', Math.abs(f.w));
    return;
  }
  if (f.airborne) groundContact(f);
  else if (!runway(f.x, f.s) && !airstrip(f.x, f.s)) {
    if (f.v > 5) impact(f, f.s > END ? '冲出跑道末端' : '偏出跑道', 'soil', 0);
    else f.finished = '滑出跑道';
  }
  if (!f.crash && f.landing && !f.airborne && f.v < 0.35) {
    f.success = !f.route || f.route.dest.id === f.landing.strip;
    f.auto = false;
    f.v = 0;
    f.finished = f.route
      ? f.success
        ? f.route.dest.name + ' · 航程完成'
        : '备降 · 未抵达指定跑道'
      : '着陆完成';
  }
  if (f.mode === 'departure' && f.airborne && f.h * FT >= 500 && f.gear < 0.01) f.success = true;
  if (Math.max(Math.abs(f.x), Math.abs(f.s)) > 36800 || f.h > 5500) f.finished = '已离开训练空域';
}
export function guidance(f) {
  if (f.landing && !f.airborne && !f.crash && !f.finished) {
    if (f.lever >= .06) return 'S 收至慢车　·　空格刹车';
    const percent = x => Math.round(100*x)+'%';
    const rev = f.reverse < .01 ? (f.reverseArmed && f.v * KT > 32 ? '待命' : '收起')
      : f.reverse < .96 ? (f.reverseArmed && f.v * KT > 32 ? '展开 ' : '收回 ')+percent(f.reverse)
      : f.reversePower < .1 ? '慢车' : percent(f.reversePower);
    return '扰流板 '+percent(f.spoilers)+'　反推 '+rev+'　轮刹 '+percent(f.wheelBrake)
      + '　'+Math.round(f.taxi - f.landing.start)+' m'+(f.auto?'':'　空格刹车');
  }
  if (f.crash) return f.crash.cause;
  if (f.finished) return f.finished;
  if (!f.airborne && f.rotation < f.type.rotation-5 && f.type.contact.limit-f.pitch < 2)
    return '擦尾风险 · ↑ 推杆减小抬头角';
  if (f.route && !f.landing) {
    const r = f.route;
    if (!f.airborne)
      return f.v * KT >= (f.type?.rotation ?? 145)
        ? '按 ↓ 拉杆 · 离地后抬至 11°'
        : '按住 W 加油门 · ' + (f.type?.rotation ?? 145) + ' 节抬轮';
    if (r.final && f.h < 10) return '拉平至 5° · 收油门';
    return (
      '距入口 ' +
      (r.remaining / 1000).toFixed(1) +
      ' km · 目标 ' +
      Math.round((r.course + 52.037 + 360) % 360) +
      '° · ' +
      Math.round(r.target * FT) +
      ' ft'
    );
  }
  if (f.mode === 'departure' && !f.departed) {
    if (!f.airborne)
      return f.v * KT >= f.type.rotation
        ? '按 ↓ 拉杆，离地后抬至 11°'
        : `按住 W 加油门 · ${f.type.rotation} 节抬轮`;
    if (f.gearDown) return '按 G 收起起落架';
    if (f.success) return f.auto ? '规则辅助平飞 · 按 I 手动接管' : '已通过 500 英尺 · 自由飞行';
    return '保持爬升 · 目标 500 英尺';
  }
  if (f.gear < 0.98) return f.gearDown ? '起落架放下中' : '按 G 放下起落架';
  if (f.h * FT < 34) return '轻拉 ↓ 到 5° · 按 S 收油门';
  return `保持 ${Math.round(f.type.ref * KT)} 节 · ${Math.round(33 / Math.sqrt(f.type.response))} 英尺开始拉平`;
}
