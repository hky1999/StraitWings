// Game tuning at a fixed training load, not real performance tables.
// rotation (kt), reference speed (m/s), thrust / mass (m/s²), control gain,
// spool response (1/s), gear time (s), drag scale. Lift varies with reference loading.
const profiles = {
  '737-700': [136, 68, 4.1, 1.09, 0.56, 5.8, 0.98],
  '737-800': [145, 72, 3.9, 1, 0.53, 6, 1],
  '737 MAX 8': [143, 71, 4.02, 0.99, 0.49, 6.2, 0.975],
  '747-8': [160, 79, 3.48, 0.69, 0.39, 10.8, 1.09],
  '777-300ER': [156, 77, 3.68, 0.74, 0.38, 9.3, 1.035],
  '787-8': [146, 72.3, 3.82, 0.87, 0.45, 8.6, 0.954],
  '787-9': [151, 74.5, 3.72, 0.83, 0.43, 8.8, 0.963],
  A319: [133, 66.8, 4.14, 1.12, 0.58, 6.4, 0.99],
  A320: [140, 69.4, 3.93, 1.04, 0.55, 6.6, 1],
  A320neo: [138, 68.9, 4.01, 1.02, 0.49, 6.6, 0.97],
  A321: [148, 73.5, 3.7, 0.94, 0.52, 6.9, 1.02],
  A321neo: [147, 72.8, 3.78, 0.93, 0.47, 7, 0.985],
  'A330-200': [146, 72.5, 3.64, 0.82, 0.42, 8.8, 1.02],
  'A330-300': [150, 74.4, 3.56, 0.78, 0.42, 8.9, 1.036],
  'A350-900': [152, 75.2, 3.83, 0.81, 0.43, 9.1, 0.955],
  'A380-800': [156, 76.5, 3.46, 0.65, 0.39, 12, 1.1],
  C919: [140, 69.6, 3.89, 1.03, 0.48, 6.8, 0.986],
};
export function handling(spec = {}) {
  const series = spec.series ?? '737-800';
  if (!spec.military && !Object.hasOwn(profiles, series)) throw Error('No flight profile: ' + series);
  const [rotation, ref, thrust, response, spool, gearTime, drag] = spec.military ? spec.profile : profiles[series];
  const length = spec.length ?? 39.47,
    span = spec.span ?? 35.79;
  const clearance = spec.clearance ?? 1.01;
  return {
    series,
    military:!!spec.military,
    rotation,
    ref,
    thrust,
    response,
    spool,
    gearTime,
    drag,
    approachPower: (1.315 * drag - 0.5155) / thrust,
    width: spec.width ?? 3.76,
    length,
    halfSpan: span / 2,
    noseArm: length * 0.456,
    tailArm: length * 0.405,
    wingHeight: clearance + span * 0.067,
    noseHeight: clearance + 0.54,
    tailHeight: Math.max(length * 0.076, clearance + 0.95),
    clearance,
    track: spec.track ?? 5.72,
    scale: Math.max(length / 39.47, span / 35.79),
  };
}
