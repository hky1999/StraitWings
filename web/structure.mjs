// Body frame is shared with the Panda3D contact bake: right, forward, up.
import modes from './assets/elasticity.json' with {type: 'json'};

const D = Math.PI/180;
const sat = x => Math.min(1, Math.max(0, x));
export const RATE = 240;

export function bend(f, load, dt) {
  const half = f.type.halfSpan;
  const omega = 10.4 * Math.sqrt(17.9 / half);
  const soft = /^(787|A350)/.test(f.type.series);
  const target = half * (f.type.military && f.type.length<30 ? .016 : soft ? .071 : .042) * Math.max(-.55, Math.min(2.2, load));
  f.flexRate += dt*(omega**2*(target-f.flex) - 1.1*omega*f.flexRate);
  f.flex += dt*f.flexRate;
}

export function beam(x, y, span, length) {
  const t = sat((Math.abs(x)/span-.072)/.428);
  return y > -.29*length ? .5*t*t*(3-t) : 0;
}

export function response(f, zone, point, closing) {
  const {length, width, halfSpan, contact} = f.type;
  const {massKg:m, pitchRadius:r} = contact;
  const span = halfSpan*2;
  const p = modes[zone];
  const [x,y,h] = point, z = h-.78*width;
  const ca = Math.cos(f.pitch*D), nz = ca*Math.cos(f.bank*D);
  const nx = -Math.sin(f.bank*D)*ca, ny = Math.sin(f.pitch*D);
  const ix = m*(span*.152)**2, iy = m*(length*r)**2, iz = .931*(ix+iy);
  const inv = 1/m + (y*nz-z*ny)**2/iy + (z*nx-x*nz)**2/ix + (x*ny-y*nx)**2/iz;
  const scale = width/3.76;
  const omega = p.omega * Math.sqrt(Math.max(.25,Math.min(2.25,p.refKg*scale*inv)));
  const limit = p.limitM*(zone==='wing' ? span/35.79 : scale);
  let v = Math.hypot(Math.max(0,closing),p.shear*f.v), pos = 0, plastic = 0;
  const samples = [0];
  for (let i=0; i<RATE; i++) {
    v -= (omega**2*(pos-plastic)+.54*omega*v)/RATE;
    pos += v/RATE;
    if (pos>=limit) { pos=limit; v=0; }
    plastic = Math.max(plastic,(pos-p.yieldM*scale)/(1+p.hardening));
    samples.push(Math.max(0,pos));
    if (v<=0 && pos<=plastic) break;
  }
  samples[samples.length-1]=plastic;
  return {zone,point,span,length,width,bank:f.bank,nx,ny,nz,samples};
}

const radii = {engine:[.50,.94,.62],tail:[.51,1.18,.45],belly:[.67,1.15,.51]};
export function displacement(mode,x,y,z) {
  const {zone,point:[a,b,c],span,length,width,bank,nx,ny,nz} = mode;
  let dx=(x-a)/width;
  const dy=(y-b)/width, dz=(z-c)/width;
  if (zone==='wing') {
    const side = a>=0 ? 1 : -1;
    const u=sat((side*x-.095*span)/(.405*span));
    const q=y>-.29*length ? .5*u*u*(3-u) : 0;
    const buckle=Math.max(0,u-.66)**2*8;
    return [q*nx*.78-side*buckle*.16, q*(ny*.36-.54), q*(.66+.28*nz)+.36*buckle];
  }
  if (zone==='nose') {
    const q=sat((y/length-.255)/.245)**3;
    const fold=.216*Math.sin(18*dy+2.9*dx+1.3*dz)*q;
    return [q*.18*nx+fold*x/width*2.35, -q*.94, q*(.66-.78*dz)+fold*(z/width-.70)*2.35];
  }
  if (zone==='gear') {
    if (Math.abs(bank)<2 && Math.abs(a)>.01) dx=(Math.abs(x)-Math.abs(a))/width;
    const q=sat(1-(dx/.46)**2-(dy/.75)**2)**2*sat(1.52-2.4*z/width);
    return [q*nx*.55,-q*.32,q];
  }
  const [sx,sy,sz]=radii[zone];
  const q=sat(1-(dx/sx)**2-(dy/sy)**2-(dz/sz)**2)**2;
  const pleat=.105*Math.sin(14*dy+5*dx);
  return [q*(nx+.44*dx),q*(ny-.29+pleat),q*(nz+pleat)];
}
