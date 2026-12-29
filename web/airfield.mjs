import { arrivalFields } from './routes/scenery.mjs';
import * as T from 'three';
import { city } from './city.mjs';
import { BEGIN, END, THRESHOLD23, SEA } from './terrain.mjs';

function noiseSeed(seed) {
  return () => {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}
const random = noiseSeed(5487);
const material = (color, extra = {}) => new T.MeshStandardMaterial({ color, roughness: 0.91, ...extra });
export function drawTexture(w, h, paint) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const g = canvas.getContext('2d');
  paint(g, w, h);
  const tex = new T.CanvasTexture(canvas);
  tex.colorSpace = T.SRGBColorSpace;
  tex.wrapS = tex.wrapT = T.RepeatWrapping;
  tex.anisotropy = 8;
  return tex;
}
function groundTexture(grass) {
  return drawTexture(1024, 1024, (g, w, h) => {
    g.fillStyle = grass ? '#838858' : '#61636a';
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 7400; i++) {
      const n = random(),
        sz = random() ** 3 * 104 + 2;
      g.fillStyle = n < 0.5 ? '#2e301f0c' : '#fff3e208';
      g.fillRect(random() * w, random() * h, sz, sz * (grass ? 0.4 : 0.07));
    }
    if (!grass) {
      g.strokeStyle = '#23242b9a';
      g.lineWidth = 1.35;
      for (let y = 0; y <= h; y += 256)
        for (let x = 0; x <= w; x += 256) {
          g.strokeRect(x, y, 256, 256);
          if (random() > 0.54) {
            g.beginPath();
            g.moveTo(x, y + 160);
            for (let j = 0; j < 10; j++) g.lineTo(x + j * 8, y + 160 - j * 12 + random() * 20);
            g.strokeStyle = '#181d233a';
            g.stroke();
          }
        }
    }
    const pic = g.getImageData(0, 0, w, h);
    for (let n = 0; n < pic.data.length; n += 4) {
      let a = (random() - 0.5) * (grass ? 44 : 32);
      for (let c = 0; c < 3; c++) pic.data[n + c] += a;
    }
    g.putImageData(pic, 0, 0);
  });
}
const skyVertex = `
varying vec3 dir;
void main(){dir=position;vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position=p.xyww;}`;
const skyFrag = `
varying vec3 dir;
uniform sampler2D detail;
uniform float uTime;
float n(vec2 p){return texture2D(detail,p/256.).r;}
float cloud(vec2 p){return .52*n(p)+.26*n(2.14*p)+.135*n(4.74*p)+.064*n(10.71*p)+.025*n(22.1*p);}
void main(){
  vec3 v=normalize(dir);
  float h=max(0.,v.y);
  float glow=max(0.,dot(v,normalize(vec3(-.49,.24,.78))));
  vec3 sky=mix(vec3(.83,.88,.86),vec3(.12,.42,.68),smoothstep(0.,.42,pow(h,.78)));
  sky=mix(sky,vec3(.028,.15,.39),smoothstep(.22,.94,h));
  sky+=vec3(.58,.34,.16)*pow(glow,14.)+vec3(.72,.62,.41)*pow(glow,430.);
  vec2 uv=v.xz/(h+.018)*1.95+vec2(uTime*.01,48.);
  float d=cloud(uv);
  vec3 white=mix(vec3(.56,.67,.75),vec3(1.,.99,.94),smoothstep(.42,.68,d+.2*(d-cloud(uv+.35))));
  sky=mix(sky,white,smoothstep(.522,.681,d)*smoothstep(.018,.105,h)*.96);
  gl_FragColor=vec4(sky,1.);
  #include <colorspace_fragment>
}`;

export function airfield(scene, renderer) {
  const staticWorld = new T.Group();
  scene.add(staticWorld);
  const noise = drawTexture(256, 256, (g, w, h) => {
    const img = g.createImageData(w, h);
    for (let i = 0; i < w * h; i++) {
      img.data[i * 4] = random() * 255;
      img.data[4 * i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  });
  noise.colorSpace = T.NoColorSpace;
  noise.magFilter = T.LinearFilter;
  noise.anisotropy = 1;
  const uniforms = { detail: { value: noise }, uTime: { value: 0 } };
  const sky = new T.Mesh(
    new T.SphereGeometry(20000, 24, 12),
    new T.ShaderMaterial({
      uniforms,
      vertexShader: skyVertex,
      fragmentShader: skyFrag,
      side: T.BackSide,
      depthWrite: false,
    }),
  );
  sky.renderOrder = -2;
  sky.frustumCulled = false;
  scene.add(sky);
  scene.fog = new T.FogExp2(0xc3d6dc, 0.000153);
  const hemi = new T.HemisphereLight(0xdcefff, 0xe6c7a5, 1.77);
  scene.add(hemi);
  const key = new T.DirectionalLight(0xffefd6, 2.32);
  scene.add(key, key.target);
  key.castShadow = true;
  key.shadow.mapSize.set(1536, 1536);
  Object.assign(key.shadow.camera, { left: -30, right: 30, top: 30, bottom: -30, near: 4, far: 160 });
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.normalBias = 0.024;
  key.shadow.bias = -0.00018;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;

  const boxProto = new T.BoxGeometry(),
    matrix = new T.Matrix4(),
    scale = new T.Vector3(),
    tone = new T.Color(),
    batch = [];
  const box = (x, y, s, w, h, l, col, turn = 0) => batch.push([x, y, s, w, h, l, col, turn]);
  function flush(unlit = false) {
    if (!batch.length) return;
    const obj = new T.InstancedMesh(
      boxProto,
      unlit ? new T.MeshBasicMaterial() : material(0xffffff),
      batch.length,
    );
    batch.forEach(([x, y, s, w, h, l, col, turn], i) => {
      matrix.makeRotationY(turn).scale(scale.set(w, h, l));
      matrix.setPosition(x, y, -s);
      obj.setMatrixAt(i, matrix);
      obj.setColorAt(i, tone.set(col));
    });
    obj.receiveShadow = !unlit;
    staticWorld.add(obj);
    batch.length = 0;
  }
  function plane(x, s, y, w, l, mat, turn = 0) {
    const m = new T.Mesh(new T.PlaneGeometry(w, l), mat);
    m.position.set(x, y, -s);
    m.rotation.order = 'YXZ';
    m.rotation.x = -Math.PI / 2;
    m.rotation.y = turn;
    m.receiveShadow = true;
    staticWorld.add(m);
    return m;
  }
  const waterMat = new T.ShaderMaterial({
    uniforms,
    vertexShader: `
    #include <common>
    #include <logdepthbuf_pars_vertex>
    varying vec3 wp;
    void main(){wp=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
    #include <logdepthbuf_vertex>
    }
  `,
    fragmentShader: `
    #include <logdepthbuf_pars_fragment>
    uniform sampler2D detail;uniform float uTime;varying vec3 wp;
    void main(){
      #include <logdepthbuf_fragment>
      vec3 p=wp-cameraPosition;
      float a=texture2D(detail,wp.xz*vec2(.002,.011)+uTime*.003).r;
      float b=texture2D(detail,wp.xz*vec2(.0006,.003)-uTime*.00086).r;
      float sun=smoothstep(.82,1.,dot(normalize(p.xz),normalize(vec2(-.49,.78))));
      vec3 col=mix(vec3(.009,.096,.15),vec3(.057,.35,.372),a*b+.15);
      col+=vec3(.55,.66,.7)*pow(a*b,6.)*(.5+4.*sun);
      col=mix(col,vec3(.465,.633,.70),1.-exp(-.000136*length(p)));
      gl_FragColor=vec4(col,1.);
      #include <colorspace_fragment>
    }`,
  });
  plane(0, 0, SEA, 115000, 115000, waterMat);
  const traffic = city(staticWorld, groundTexture(true), box, random, drawTexture);
  const pave = groundTexture(false);
  function pavement(x, s, w, l, col, y) {
    const map = pave.clone();
    map.repeat.set(w / 25, l / 25);
    plane(x, s, y, w, l, material(col, { map }));
  }
  arrivalFields(staticWorld, box, plane, material, pave, drawTexture);
  const mid = (END + BEGIN) / 2;
  pavement(0, mid, 57, 3420, 0x9196a1, -0.027);
  pavement(0, mid, 45, 3400, 0xf4f3f5, 0);
  const cream = 0xf6f6ed;
  for (let s = 135; s < THRESHOLD23 - 90; s += 60) box(0, 0.009, s, 0.89, 0.014, 30, cream);
  for (let k of [-1, 1]) {
    box(22 * k, 0.009, mid, 0.37, 0.014, 3400, cream);
    for (let i = 0; i < 2; i++) {
      const loc = (s) => (i ? THRESHOLD23 - s : s);
      for (let n = 0; n < 6; n++) box(k * (2.9 + n * 3.05), 0.012, loc(22), 1.7, 0.013, 32, cream);
      box(k * 12, 0.011, loc(320), 6.1, 0.015, 48, cream);
      for (let n of [150, 470, 620, 770, 920])
        for (let j = 0; j < (n < 500 ? 3 : n < 700 ? 2 : 1); j++)
          box(k * (10 + j * 2.5), 0.011, loc(n), 1.7, 0.014, 21, cream);
    }
  }
  for (const [s, num] of [
    [70, '05'],
    [THRESHOLD23 - 70, '23'],
  ]) {
    const tex = drawTexture(512, 512, (g, w, h) => {
      g.fillStyle = '#f9f9f5';
      g.textBaseline = 'middle';
      g.textAlign = 'center';
      g.font = '900 396px Arial';
      g.fillText(num, w / 2, h * 0.56, 480);
    });
    plane(0, s, 0.016, 18, 34, material(0xffffff, { map: tex, transparent: true }), s === 70 ? 0 : Math.PI);
  }
  const skid = drawTexture(512, 2048, (g, w, h) => {
    for (let i = 0; i < 300; i++) {
      g.strokeStyle = 'rgba(22,22,26,.069)';
      g.lineWidth = 1 + random() * 8;
      g.beginPath();
      let x = w * 0.5 + (random() + random() - 1) * 126 + (i % 2 ? 77 : -77);
      let y = h * (0.18 + random() * 0.72);
      g.moveTo(x, y);
      g.lineTo(x + random() * 22 - 11, y - 28 - random() * 490);
      g.stroke();
    }
  });
  for (const s of [525, THRESHOLD23 - 525])
    plane(
      0,
      s,
      0.022,
      21,
      785,
      material(0xffffff, { map: skid, opacity: 0.47, transparent: true, depthWrite: false }),
      s < 1600 ? 0 : Math.PI,
    );
  for (const [start, sign, n] of [
    [0, -1, 3],
    [THRESHOLD23, 1, 4],
  ]) {
    box(0, 0.012, start, 44, 0.014, 1.7, cream);
    for (let i = 0; i < n; i++) {
      const s = start + sign * (i * 47 + 26);
      box(0, 0.01, s, 0.85, 0.016, 21, cream);
      for (const k of [-1, 1]) {
        plane(k * 1.46, s - sign * 10, 0.016, 0.75, 7, material(cream), k * sign * 0.46);
      }
    }
  }
  // Low-poly airport traffic, merged in a single draw call.
  for (let j = 0; j < 9; j++) {
    let x = 424,
      s = 665 + 76 * j;
    box(x, 3.7, s, 38, 3.9, 3.7, 0xf4f7f5);
    box(x - 18, 7, s, 4, 9, 1, [0x1a708e, 0xb94430, 0x087db0][j % 3]);
    box(x, 3, s, 6, 0.9, 35, 0xd2d7d9);
    box(x - 15, 5, s, 4, 0.6, 12, 0xc7c8cd);
    for (let k of [-1, 1]) {
      box(x - 3, 2, s + 7 * k, 5, 2.4, 2.4, 0xc3c9d2);
      box(x + 14, 1.3, s + k, 1, 2.8, 0.6, 0x484d55);
    }
  }
  for (let s = BEGIN; s <= END; s += 42)
    for (let k of [-1, 1]) box(k * 24, 0.14, s, 0.33, 0.3, 0.33, 0x434752);
  flush();
  for (let s = BEGIN; s <= END; s += 42)
    for (let k of [-1, 1]) box(k * 24, 0.39, s, 0.48, 0.25, 0.48, s > 2600 ? 0xffbc39 : 0xfff8d2);
  for (let k of [0, THRESHOLD23])
    for (let x = -22; x <= 22; x += 2) box(x, 0.15, k, 0.54, 0.28, 0.48, k ? 0xf24840 : 0x61ffc0);
  for (let s = BEGIN - 28; s > BEGIN - 415; s -= 25)
    for (let x = -4; x <= 4; x += 2) box(x, 0.52, s, 0.53, 0.46, 0.49, 0xfffadb);
  flush(true);
  // Hazy, illustrative mountain ridges beyond the mapped area.
  for (let ring = 0; ring < 3; ring++) {
    const v = [],
      ix = [],
      color = [];
    for (let j = 0; j <= 210; j++) {
      let a = (j / 210) * Math.PI * 2,
        dist =
          9800 +
          26000 * Math.min(1, Math.max(0, 0.46 + Math.sin(a) - Math.cos(a) * 0.55) * 3) +
          ring * 1900 +
          600 * Math.sin(8 * a) +
          110 * random();
      let peak =
        (435 + ring * 175 + 185 * Math.sin(a * 9 + ring) + 103 * Math.cos(a * 21) + random() * 121) *
        Math.min(1, Math.abs(Math.sin(a)) * 2.55);
      for (let r = 0; r < 5; r++) {
        let q = r / 4;
        let radius = dist + 650 * q;
        v.push(radius * Math.sin(a), -15 + q * peak + random() * q * 29, radius * Math.cos(a) - 1630);
        let col = new T.Color().setHSL(0.49 + q * 0.05, 0.18, 0.13 + ring * 0.022 + q * 0.07);
        color.push(col.r, col.g, col.b);
        let i = j * 5 + r;
        if (r && j) ix.push(i - 6, i - 5, i, i - 6, i, i - 1);
      }
    }
    const geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.Float32BufferAttribute(v, 3));
    geo.setAttribute('color', new T.Float32BufferAttribute(color, 3));
    geo.setIndex(ix);
    geo.computeVertexNormals();
    staticWorld.add(
      new T.Mesh(
        geo,
        new T.MeshLambertMaterial({ vertexColors: true, flatShading: true, side: T.DoubleSide }),
      ),
    );
  }
  return (camera, airplane, time) => {
    traffic(time);
    uniforms.uTime.value = time;
    sky.position.copy(camera.position);
    key.position.copy(airplane.position).add(new T.Vector3(36, 54, -29));
    key.target.position.copy(airplane.position);
    key.castShadow = airplane.position.y < 46;
  };
}
