/*
 * 캐릭터 — 밤비(아기사슴)·고양이·강아지·쥐양이 3D 모델과 애니메이션
 */
import * as THREE from './three.module.min.js';

/* ------------------------------------------------------------------ 캐릭터(밤비·고양이·강아지·쥐양이) */
export const SPECIES = ['deer', 'cat', 'dog', 'mouse'];
export const SPECIES_LABEL = { deer: '밤비', cat: '고양이', dog: '강아지', mouse: '쥐양이' };
export const SPECIES_EMOJI = { deer: '🦌', cat: '🐱', dog: '🐶', mouse: '🐭' };
export const SPECIES_SCALE = { deer: 0.82, cat: 0.78, dog: 0.86, mouse: 0.72 };

export const FUR_TONES = [
  { body: 0xbf8853, light: 0xf7e5cb, spot: 0xfff6e6, dark: 0xa06f41, name: '연갈색' },
  { body: 0x9d663a, light: 0xeed4b0, spot: 0xfff1dc, dark: 0x7d4d2a, name: '밤색' },
  { body: 0xe6d3b3, light: 0xfdf6e8, spot: 0xffffff, dark: 0xc9ae86, name: '크림' },
  { body: 0xc9c3bb, light: 0xf8f4ec, spot: 0xffffff, dark: 0xa9a29a, name: '회색' },
];
export const SCARF_COLORS = [0xc84a3e, 0x3d7c60, 0x40699e, 0xd98bb0, 0x8b6bb1, 0xd9a13f];
export const SCARF_NAMES = ['빨강', '초록', '파랑', '핑크', '보라', '노랑'];
export const HAT_TYPES = ['none', 'santa', 'beanie', 'earmuff', 'ribbon'];
export const HAT_NAMES = { none: '민머리', santa: '산타모자', beanie: '방울모자', earmuff: '귀마개', ribbon: '리본' };
export const HAT_NAMES_DEER = { none: '아기뿔', santa: '산타모자', beanie: '방울모자', earmuff: '귀마개', ribbon: '리본' };

export function randomStyle(species) {
  return {
    species: species || SPECIES[Math.floor(Math.random() * SPECIES.length)],
    fur: Math.floor(Math.random() * FUR_TONES.length),
    scarf: Math.floor(Math.random() * SCARF_COLORS.length),
    hat: Math.floor(Math.random() * HAT_TYPES.length),
  };
}
export function normalizeStyle(s) {
  s = s || {};
  const mod = (v, n, d) => (Number.isFinite(v) ? ((Math.round(v) % n) + n) % n : d);
  return {
    species: SPECIES.includes(s.species) ? s.species : 'deer',
    fur: mod(s.fur, FUR_TONES.length, 0),
    scarf: mod(s.scarf, SCARF_COLORS.length, 0),
    hat: mod(s.hat, HAT_TYPES.length, 0),
  };
}
export const styleKey = (s) => `${s.species}-${s.fur}-${s.scarf}-${s.hat}`;

export const PRESETS = [
  { species: 'deer', fur: 0, scarf: 0, hat: 0, label: '밤비' },
  { species: 'cat', fur: 2, scarf: 3, hat: 4, label: '고양이' },
  { species: 'dog', fur: 1, scarf: 2, hat: 1, label: '강아지' },
  { species: 'mouse', fur: 3, scarf: 4, hat: 2, label: '쥐양이' },
];

const _shadowTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 2, 32, 32, 31);
  gr.addColorStop(0, 'rgba(4,10,18,.62)');
  gr.addColorStop(0.55, 'rgba(4,10,18,.28)');
  gr.addColorStop(1, 'rgba(4,10,18,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

/* 얼굴 텍스처 (512×512) — 구체 UV 가로:세로 왜곡을 보정해 그린다 */
const _faceCache = new Map();
function faceTexture(species, furIdx) {
  const key = species + '|' + furIdx;
  if (_faceCache.has(key)) return _faceCache.get(key);
  const fur = FUR_TONES[furIdx];
  const hex = (n) => '#' + n.toString(16).padStart(6, '0');
  const W = 512, H = 512;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  g.fillStyle = hex(fur.body);
  g.fillRect(0, 0, W, H);

  const cx = W * 0.5;
  const cy = H * 0.5;
  const YS = 1.5;          // 구체 UV 보정 — 세로를 1.5배로 그려야 3D에서 동그랗게 보인다

  // 밝은 얼굴 패치
  const pg = g.createRadialGradient(cx, cy + 10, 20, cx, cy + 10, 126);
  pg.addColorStop(0, hex(fur.light));
  pg.addColorStop(0.7, hex(fur.light));
  pg.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = pg;
  g.beginPath();
  g.ellipse(cx, cy + 10, 126, 118 * YS * 0.62, 0, 0, Math.PI * 2);
  g.fill();

  // 볼터치 — 광대(바깥 볼)까지 넓고 도톰하게, 두 겹(보드라운 넓은 판 + 진한 중심)
  for (const s2 of [-1, 1]) {
    const bx = cx + s2 * 56;
    const by = cy + 42;
    // 넓게 번지는 은은한 판
    const bg2 = g.createRadialGradient(bx, by + 2, 4, bx, by + 2, 72);
    bg2.addColorStop(0, 'rgba(247,172,186,0.22)');
    bg2.addColorStop(0.55, 'rgba(247,172,186,0.12)');
    bg2.addColorStop(1, 'rgba(247,172,186,0)');
    g.fillStyle = bg2;
    g.beginPath();
    g.ellipse(bx, by + 2, 72, 54, 0, 0, Math.PI * 2);
    g.fill();
    // 중심 도톰한 볼터치
    const bg = g.createRadialGradient(bx, by, 2, bx, by, 50);
    bg.addColorStop(0, 'rgba(246,160,176,0.50)');
    bg.addColorStop(0.55, 'rgba(246,164,179,0.28)');
    bg.addColorStop(1, 'rgba(246,168,182,0)');
    g.fillStyle = bg;
    g.beginPath();
    g.ellipse(bx, by, 50, 38, 0, 0, Math.PI * 2);
    g.fill();
  }

  const eyeY = cy - 12;
  const gap = 46;
  const noseY = cy + 26;
  g.lineCap = 'round';

  // 입매 · 볼 · 점박이 · 수염만 텍스처로 (눈·코는 3D 구슬)
  if (species === 'deer') {
    g.strokeStyle = '#4a362a';
    g.lineWidth = 4;
    g.beginPath();
    g.arc(cx, noseY + 26, 15, 0.2 * Math.PI, 0.8 * Math.PI);
    g.stroke();
    g.fillStyle = 'rgba(255,250,240,0.95)';
    for (const [dx, dy, r] of [[0, -92, 10], [-26, -82, 8], [26, -82, 8]]) {
      g.beginPath();
      g.arc(cx + dx, eyeY + dy, r, 0, Math.PI * 2);
      g.fill();
    }
  } else if (species === 'cat') {
    g.strokeStyle = '#4a362a';
    g.lineWidth = 3.4;
    g.beginPath();
    g.arc(cx - 9, noseY + 26, 9, 0.05 * Math.PI, 0.95 * Math.PI);
    g.stroke();
    g.beginPath();
    g.arc(cx + 9, noseY + 26, 9, 0.05 * Math.PI, 0.95 * Math.PI);
    g.stroke();
    g.strokeStyle = 'rgba(255,252,244,0.96)';
    g.lineWidth = 3.0;
    for (const s2 of [-1, 1]) {
      for (let k = 0; k < 2; k++) {
        const y0 = noseY + 4 + k * 17;
        g.beginPath();
        g.moveTo(cx + s2 * 48, y0);
        g.quadraticCurveTo(cx + s2 * 98, y0 - 7 + k * 4, cx + s2 * 146, y0 - 12 + k * 9);
        g.stroke();
      }
    }
  } else if (species === 'dog') {
    g.strokeStyle = '#4a362a';
    g.lineWidth = 3.4;
    g.beginPath();
    g.arc(cx - 10, noseY + 28, 10, 0.05 * Math.PI, 0.95 * Math.PI);
    g.stroke();
    g.beginPath();
    g.arc(cx + 10, noseY + 28, 10, 0.05 * Math.PI, 0.95 * Math.PI);
    g.stroke();
    g.fillStyle = 'rgba(246,168,178,0.95)';
    g.beginPath();
    g.ellipse(cx, noseY + 46, 16, 13, 0, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = 'rgba(138,107,82,0.8)';
    for (const s2 of [-1, 1]) {
      g.beginPath();
      g.ellipse(cx + s2 * (gap + 2), eyeY - 36, 4.5, 6.5, 0, 0, Math.PI * 2);
      g.fill();
    }
  } else {
    g.strokeStyle = '#4a362a';
    g.lineWidth = 3.4;
    g.beginPath();
    g.arc(cx, noseY + 24, 10, 0.15 * Math.PI, 0.85 * Math.PI);
    g.stroke();
    g.strokeStyle = 'rgba(255,252,244,0.9)';
    g.lineWidth = 2.5;
    for (const s2 of [-1, 1]) {
      for (let k = 0; k < 2; k++) {
        const y0 = noseY + k * 16;
        g.beginPath();
        g.moveTo(cx + s2 * 46, y0);
        g.lineTo(cx + s2 * 120, y0 - 8 + k * 7);
        g.stroke();
      }
    }
  }

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  _faceCache.set(key, t);
  return t;
}

/* 스웨터 텍스처 (256×256) — 종마다 다른 심플한 겨울 니트 */
const _knitCache = new Map();
function sweaterTexture(species, scarfIdx) {
  const key = species + '|' + scarfIdx;
  if (_knitCache.has(key)) return _knitCache.get(key);
  const W = 256, H = 256;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  const scarfHex = '#' + SCARF_COLORS[scarfIdx].toString(16).padStart(6, '0');

  if (species === 'deer') {
    g.fillStyle = '#f8f1e2';
    g.fillRect(0, 0, W, H);
    g.fillStyle = '#c8403a';
    g.fillRect(0, 0, W, 22);
    g.fillRect(0, H - 24, W, 24);
    g.fillStyle = 'rgba(200,64,58,0.35)';
    g.fillRect(0, 40, W, 6);
    g.fillRect(0, H - 46, W, 6);
  } else if (species === 'cat') {
    g.fillStyle = '#fbe7ee';
    g.fillRect(0, 0, W, H);
    g.fillStyle = '#f3c3d5';
    for (let y = 0; y < H; y += 44) g.fillRect(0, y, W, 20);
  } else if (species === 'dog') {
    g.fillStyle = '#506d99';
    g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgba(247,240,224,0.9)';
    g.fillRect(0, 0, W, 16);
    g.fillRect(0, H - 18, W, 6);
    g.fillStyle = 'rgba(255,255,255,0.12)';
    for (let y = 30; y < H; y += 30) g.fillRect(0, y, W, 8);
  } else {
    g.fillStyle = '#efe8fa';
    g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgba(178,158,226,0.5)';
    for (let y = 18; y < H; y += 44) {
      for (let x = (Math.round(y / 44) % 2) * 22; x < W; x += 44) {
        g.beginPath(); g.arc(x, y, 6, 0, Math.PI * 2); g.fill();
      }
    }
    g.fillStyle = 'rgba(150,200,235,0.75)';
    g.fillRect(0, 0, W, 16);
    g.fillRect(0, H - 16, W, 16);
  }

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(2, 1);
  _knitCache.set(key, t);
  return t;
}

export function buildPet(style) {
  const st = normalizeStyle(style);
  const species = st.species;
  const fur = FUR_TONES[st.fur];
  const sweaterBase = SCARF_COLORS[st.scarf];
  const hatType = HAT_TYPES[st.hat];

  const root = new THREE.Group();
  const rig = new THREE.Group();
  root.add(rig);

  const soft = (color, rough = 0.94) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 });
  const matBody = soft(fur.body, 0.94);
  const matLight = soft(fur.light, 0.95);
  const matSpot = soft(fur.spot, 0.96);
  const matDark = soft(0x3a2a20, 0.62);
  const matPink = soft(0xf6bcc0, 0.9);
  const matNose = soft(0x9a6a51, 0.8);
  const matCream = soft(0xfdf6e7, 0.95);
  const matAntler = soft(0xece0c6, 0.92);
  const matKnit = new THREE.MeshStandardMaterial({ map: sweaterTexture(species, st.scarf), roughness: 0.95, metalness: 0 });
  const matScarf = soft(sweaterBase, 0.93);

  const add = (geo, mat, x, y, z, parent = rig) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    parent.add(m);
    return m;
  };
  const ball = (r, mat, x, y, z, parent = rig, seg = 18) => add(new THREE.SphereGeometry(r, seg, Math.max(10, seg - 4)), mat, x, y, z, parent);

  // 발밑 그림자
  const contact = new THREE.Mesh(
    new THREE.CircleGeometry(0.62, 26),
    new THREE.MeshBasicMaterial({ map: _shadowTex, transparent: true, opacity: 0.46, depthWrite: false })
  );
  contact.rotation.x = -Math.PI / 2;
  contact.position.y = 0.012;
  root.add(contact);

  // ---- 짧고 통통한 두 다리 ----
  const legs = {};
  for (const [key, sx] of [['L', -1], ['R', 1]]) {
    const pivot = new THREE.Group();
    pivot.position.set(sx * 0.175, 0.32, 0.02);
    rig.add(pivot);
    const thigh = new THREE.Mesh(new THREE.CapsuleGeometry(0.118, 0.12, 6, 14), matBody);
    thigh.position.set(0, -0.12, 0);
    pivot.add(thigh);
    const foot = ball(0.122, matLight, 0, -0.24, 0.05, pivot, 16);
    foot.scale.set(1.02, 0.6, 1.24);
    legs[key] = pivot;
  }

  // ---- 포근한 스웨터 몸통 ----
  const profile = [
    new THREE.Vector2(0.0, 0.24),
    new THREE.Vector2(0.24, 0.25),
    new THREE.Vector2(0.38, 0.27),
    new THREE.Vector2(0.465, 0.42),
    new THREE.Vector2(0.475, 0.56),
    new THREE.Vector2(0.44, 0.7),
    new THREE.Vector2(0.35, 0.84),
    new THREE.Vector2(0.24, 0.94),
    new THREE.Vector2(0.0, 0.97),
  ];
  const sweater = new THREE.Mesh(new THREE.LatheGeometry(profile, 26), matKnit);
  rig.add(sweater);
  const body = sweater;
  const collar = new THREE.Mesh(new THREE.TorusGeometry(0.25, 0.034, 8, 22), matCream);
  collar.position.set(0, 0.93, 0);
  collar.rotation.x = Math.PI / 2;
  rig.add(collar);
  for (let i = 0; i < 2; i++) {
    const btn = ball(0.028, matCream, 0, 0.56 + i * 0.13, 0.45 - i * 0.02, rig, 10);
    btn.scale.z = 0.6;
  }

  // ---- 짧은 팔 ----
  const arms = {};
  for (const [key, sx] of [['L', -1], ['R', 1]]) {
    const pivot = new THREE.Group();
    pivot.position.set(sx * 0.41, 0.72, 0.04);
    pivot.rotation.z = sx * 1.32;
    rig.add(pivot);
    const sleeve = new THREE.Mesh(new THREE.CapsuleGeometry(0.112, 0.16, 6, 14), matKnit);
    sleeve.position.set(0, -0.12, 0);
    pivot.add(sleeve);
    const paw = ball(0.104, matLight, 0, -0.26, 0.012, pivot, 16);
    arms[key] = pivot;
  }

  // ---- 큰 동글 머리 (얼굴은 텍스처) ----
  const head = new THREE.Group();
  head.position.set(0, 1.34, 0.02);
  rig.add(head);
  const headMesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.6, 32, 24),
    new THREE.MeshStandardMaterial({ map: faceTexture(species, st.fur), roughness: 0.95, metalness: 0 })
  );
  headMesh.scale.set(1.04, 0.93, 1.0);
  headMesh.rotation.y = -Math.PI / 2;   // 텍스처 가운데(u=0.5)가 정면(+z)을 보게
  head.add(headMesh);

  const ears = [];
  const spots = [];

  // 반질반질 3D 구슬 눈 + 작은 하이라이트 2개 (v7: 약 15% 크게, 간격 살짝 넓혀 광대 쪽을 채움)
  const matEye = new THREE.MeshStandardMaterial({ color: 0x1b1512, roughness: 0.18, metalness: 0.05 });
  const matGlint = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const eyeGap = 0.186;
  const eyeR = 0.121;
  for (const sx of [-1, 1]) {
    const eye = ball(eyeR, matEye, sx * eyeGap, 0.02, 0.552, head, 20);
    eye.scale.set(1.02, 1.12, 0.7);
    const g1 = ball(0.033, matGlint, sx * eyeGap - 0.031, 0.069, 0.618, head, 10);
    g1.castShadow = false;
    const g2 = ball(0.017, matGlint, sx * eyeGap + 0.033, -0.031, 0.618, head, 8);
    g2.castShadow = false;
  }
  // 도톰한 볼살 — 광대 볼터치와 한 덩어리로 보이도록 살짝 분홍기 섞은 털색
  const matCheek = soft(new THREE.Color(fur.body).lerp(new THREE.Color(0xf4a4b2), 0.38).getHex(), 0.95);
  for (const sx of [-1, 1]) {
    const cheek = ball(0.212, matCheek, sx * 0.305, -0.183, 0.27, head, 16);
    cheek.scale.set(1.03, 0.8, 0.72);
  }
  // 작은 주둥이
  const muzzle = ball(0.185, matLight, 0, -0.165, 0.41, head, 18);
  muzzle.scale.set(1.08, 0.62, 0.82);

  // 아주 조그만 3D 코 방울
  const noseSpec = species === 'deer'
    ? { r: 0.048, color: 0x8a5f49, y: -0.115, z: 0.61, sy: 0.8 }
    : species === 'cat'
      ? { r: 0.034, color: 0xf19aa8, y: -0.115, z: 0.62, sy: 0.85 }
      : species === 'dog'
        ? { r: 0.05, color: 0x3a2a20, y: -0.115, z: 0.61, sy: 0.8 }
        : { r: 0.032, color: 0xf19aa8, y: -0.115, z: 0.625, sy: 0.85 };
  const noseMat = new THREE.MeshStandardMaterial({ color: noseSpec.color, roughness: 0.35, metalness: 0.02 });
  const noseBall = ball(noseSpec.r, noseMat, 0, noseSpec.y, noseSpec.z, head, 14);
  noseBall.scale.set(1.25, noseSpec.sy, 0.7);

  let tailKind = 'deer';

  if (species === 'deer') {
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.5, 0.2, 0.06);
      ear.rotation.z = sx * 0.78;
      ear.rotation.x = -0.34;
      head.add(ear);
      const outer = ball(0.23, matBody, 0, 0.1, 0, ear, 16);
      outer.scale.set(0.6, 1.32, 0.38);
      const inner = ball(0.165, matPink, 0, 0.1, 0.05, ear, 14);
      inner.scale.set(0.52, 1.18, 0.26);
      ears.push(ear);
    }
    for (const sx of [-1, 1]) {
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.038, 0.22, 7), matAntler);
      base.position.set(sx * 0.25, 0.5, -0.08);
      base.rotation.z = sx * 0.28;
      head.add(base);
      const branch = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.026, 0.12, 6), matAntler);
      branch.position.set(sx * 0.32, 0.56, -0.08);
      branch.rotation.z = sx * 1.0;
      head.add(branch);
    }
    tailKind = 'deer';
  } else if (species === 'cat') {
    const earShape = new THREE.Shape();
    earShape.moveTo(-0.2, 0);
    earShape.quadraticCurveTo(-0.16, 0.26, 0.0, 0.38);
    earShape.quadraticCurveTo(0.16, 0.26, 0.2, 0);
    earShape.closePath();
    const earGeo = new THREE.ExtrudeGeometry(earShape, { depth: 0.08, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 1 });
    const innerShape = new THREE.Shape();
    innerShape.moveTo(-0.11, 0.03);
    innerShape.quadraticCurveTo(-0.08, 0.18, 0.0, 0.26);
    innerShape.quadraticCurveTo(0.08, 0.18, 0.11, 0.03);
    innerShape.closePath();
    const innerGeo = new THREE.ShapeGeometry(innerShape);
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.33, 0.42, -0.03);
      ear.rotation.z = sx * 0.26;
      ear.rotation.y = sx * 0.14;
      head.add(ear);
      ear.add(new THREE.Mesh(earGeo, matBody));
      const inner = new THREE.Mesh(innerGeo, matPink);
      inner.position.z = 0.085;
      ear.add(inner);
      ears.push(ear);
    }
    tailKind = 'cat';
  } else if (species === 'dog') {
    // 물방울형 축 늘어진 귀 — 위는 좁고 아래로 갈수록 통통하고 둥글게
    const earPts = [
      [0.0, 0.055], [0.048, 0.048], [0.082, 0.012], [0.106, -0.06], [0.130, -0.15],
      [0.148, -0.24], [0.157, -0.32], [0.150, -0.40], [0.126, -0.45], [0.082, -0.49], [0.0, -0.515],
    ].map(([r, y]) => new THREE.Vector2(r, y));
    const earGeo = new THREE.LatheGeometry(earPts, 20);
    const earMat = soft(fur.dark, 0.94);
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.42, 0.255, 0.235);
      ear.rotation.z = sx * 0.52;
      ear.rotation.x = -0.14;
      head.add(ear);
      const flap = new THREE.Mesh(earGeo, earMat);
      flap.scale.set(1.2, 1.22, 0.72);
      ear.add(flap);
      ears.push(ear);
    }
    tailKind = 'dog';
  } else {
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.47, 0.4, -0.1);
      ear.rotation.z = sx * 0.18;
      head.add(ear);
      const outer = ball(0.3, matBody, 0, 0, 0, ear, 18);
      outer.scale.set(1, 1, 0.3);
      const inner = ball(0.21, matPink, 0, 0, 0.03, ear, 14);
      inner.scale.set(1, 1, 0.24);
      ears.push(ear);
    }
    tailKind = 'mouse';
  }

  // ---- 모자 ----
  if (hatType !== 'none') {
    const hat = new THREE.Group();
    head.add(hat);
    if (hatType === 'santa') {
      const red = soft(0xd4554c, 0.92);
      const cone = new THREE.Mesh(new THREE.ConeGeometry(0.38, 0.5, 16), red);
      cone.position.set(0, 0.72, -0.05);
      cone.rotation.z = 0.1;
      hat.add(cone);
      const brim = new THREE.Mesh(new THREE.TorusGeometry(0.38, 0.075, 8, 22), matCream);
      brim.position.set(0, 0.55, -0.04);
      brim.rotation.x = Math.PI / 2;
      hat.add(brim);
      ball(0.105, matCream, 0.16, 0.95, -0.05, hat);
    } else if (hatType === 'beanie') {
      const dome = new THREE.Mesh(new THREE.SphereGeometry(0.5, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), matScarf);
      dome.position.set(0, 0.32, -0.02);
      hat.add(dome);
      const band = new THREE.Mesh(new THREE.TorusGeometry(0.475, 0.06, 8, 22), matCream);
      band.position.set(0, 0.34, -0.02);
      band.rotation.x = Math.PI / 2;
      hat.add(band);
      ball(0.115, matCream, 0, 0.84, -0.02, hat);
    } else if (hatType === 'earmuff') {
      const band = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.05, 8, 24, Math.PI), matScarf);
      band.position.set(0, 0.24, -0.02);
      hat.add(band);
      for (const sx of [-1, 1]) {
        const cup = ball(0.155, matCream, sx * 0.55, 0.1, -0.02, hat);
        cup.scale.set(0.82, 1, 0.72);
      }
    } else if (hatType === 'ribbon') {
      const bowMat = soft(0xe98aa8, 0.92);
      for (const sx of [-1, 1]) {
        const petal = ball(0.12, bowMat, sx * 0.14, 0.54, 0.12, hat, 12);
        petal.scale.set(1.25, 0.85, 0.5);
        petal.rotation.z = sx * 0.45;
      }
      ball(0.055, bowMat, 0, 0.54, 0.15, hat, 10);
    }
  }

  // ---- 목도리 ----
  const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.33, 0.125, 10, 26), matScarf);
  scarf.position.set(0, 0.86, 0.02);
  scarf.rotation.x = Math.PI / 2 - 0.04;
  scarf.scale.set(1, 1, 1.12);
  rig.add(scarf);
  const knot = ball(0.115, matScarf, 0.18, 0.83, 0.27, rig, 14);
  knot.scale.set(1.05, 0.95, 0.85);

  // ---- 꼬리 ----
  const tail = new THREE.Group();
  tail.position.set(0, 0.42, -0.3);
  rig.add(tail);
  if (tailKind === 'cat') {
    const seg = [[0, 0.04, -0.04, 0.07], [0, 0.22, -0.12, 0.066], [0.02, 0.4, -0.19, 0.06], [0.05, 0.54, -0.26, 0.052], [0.08, 0.64, -0.33, 0.044]];
    seg.forEach(([x, y, z, r]) => ball(r, matBody, x, y, z, tail, 12));
    ball(0.045, matLight, 0.1, 0.68, -0.37, tail, 10);
  } else if (tailKind === 'dog') {
    const t = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.08, 0.3, 8), matBody);
    t.position.set(0, 0.16, -0.1);
    t.rotation.x = -0.8;
    tail.add(t);
    ball(0.085, matLight, 0, 0.3, -0.2, tail, 12);
  } else if (tailKind === 'mouse') {
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, -0.04),
      new THREE.Vector3(0.06, -0.02, -0.24),
      new THREE.Vector3(0.22, -0.05, -0.42),
      new THREE.Vector3(0.4, -0.08, -0.5),
    ]);
    const t = new THREE.Mesh(new THREE.TubeGeometry(curve, 16, 0.026, 6, false), matPink);
    tail.add(t);
  } else {
    const b = ball(0.115, matLight, 0, 0.02, -0.02, tail, 12);
    b.scale.set(1, 1, 0.78);
  }

  // ---- 손 소품 ----
  const hand = new THREE.Group();
  hand.position.set(0, -0.23, 0.03);
  arms.R.add(hand);
  const snowInHand = ball(0.085, soft(0xfbfeff, 0.6), 0, -0.02, 0.06, hand, 10);
  snowInHand.visible = false;

  const skewer = new THREE.Group();
  hand.add(skewer);
  const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.016, 0.88, 6), soft(0x9a7049, 0.9));
  stick.position.set(0, 0.32, 0.1);
  stick.rotation.x = -0.5;
  skewer.add(stick);
  const marsh = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.1, 12), soft(0xfff4e2, 0.85));
  marsh.position.set(0, 0.64, 0.32);
  marsh.rotation.x = Math.PI / 2 - 0.5;
  skewer.add(marsh);
  skewer.visible = false;

  root.scale.setScalar(SPECIES_SCALE[species] || 0.82);
  root.traverse((o) => { if (o.isMesh) o.castShadow = false; });
  return {
    root, rig, body, head, ears, legs, arms, tail, tailKind, spots,
    antlers: null, hatGroup: null, scarf, snowInHand, skewer, marsh, hand,
    style: st, species,
  };
}


export function animateDeer(deer, dt, t, opts) {
  const moving = !!opts.moving;
  const speed = opts.speed || 0;
  const riding = !!opts.riding;
  const roasting = !!opts.roasting;
  const throwing = opts.throwing || 0;
  if (!deer._phase) deer._phase = 0;
  deer._phase += dt * (3.2 + speed * 1.6) * (moving ? 1 : 0.35);
  const ph = deer._phase;
  const sw = moving ? Math.sin(ph) : 0;
  const sw2 = moving ? Math.sin(ph + Math.PI) : 0;

  // 아장아장 두 발 걷기
  if (riding) {
    deer.legs.L.rotation.x = -0.85;
    deer.legs.R.rotation.x = -0.85;
    deer.legs.L.rotation.z = 0.2;
    deer.legs.R.rotation.z = -0.2;
  } else {
    deer.legs.L.rotation.x = sw * 0.55;
    deer.legs.R.rotation.x = sw2 * 0.55;
    deer.legs.L.rotation.z = 0;
    deer.legs.R.rotation.z = 0;
  }
  deer.arms.L.rotation.x = riding ? -0.5 : sw2 * 0.38;
  deer.arms.R.rotation.x = riding ? -0.5 : sw * 0.38;
  deer.arms.L.rotation.z = -0.22;
  deer.arms.R.rotation.z = 0.22;

  if (roasting) {
    deer.arms.R.rotation.x = -1.5 + Math.sin(t * 1.7) * 0.06;
    deer.arms.R.rotation.z = 0.32;
    deer.skewer.rotation.x = 0.05;
  } else if (throwing > 0) {
    const k = 1 - throwing / 0.34;
    deer.arms.R.rotation.x = -2.1 + k * 2.5;
    deer.arms.R.rotation.z = 0.4;
  }

  const bob = moving ? Math.abs(Math.sin(ph)) * 0.065 : Math.sin(t * 1.9 + (deer.style ? deer.style.fur : 0)) * 0.014;
  deer.rig.position.y = bob;
  deer.rig.rotation.z = moving ? Math.sin(ph) * 0.05 : 0;
  deer.rig.rotation.x = moving ? 0.03 : 0;
  deer.head.rotation.z = Math.sin(t * 1.15 + 0.4) * 0.045;
  deer.head.rotation.x = roasting ? 0.18 : Math.sin(t * 1.4) * 0.03;
  deer.head.rotation.y = moving ? Math.sin(ph * 0.5) * 0.06 : 0;

  const kind = deer.tailKind || 'deer';
  if (kind === 'cat') {
    deer.tail.rotation.y = Math.sin(t * 2.2 + ph * 0.5) * 0.3;
    deer.tail.rotation.x = -0.1 + Math.sin(t * 1.7) * 0.08;
  } else if (kind === 'dog') {
    deer.tail.rotation.y = Math.sin(t * 9 + ph) * (moving ? 0.6 : 0.38);
    deer.tail.rotation.x = -0.06 + Math.sin(t * 3.1) * 0.08;
  } else if (kind === 'mouse') {
    deer.tail.rotation.y = Math.sin(t * 2.0) * 0.22;
    deer.tail.rotation.x = Math.sin(t * 1.4) * 0.08;
  } else {
    deer.tail.rotation.y = Math.sin(t * 4.4 + ph * 0.6) * 0.5 * (moving ? 1.3 : 1);
    deer.tail.rotation.x = Math.sin(t * 2.6) * 0.14 - 0.06;
  }

  // 귀 쫑긋
  if (!deer._earT) deer._earT = 2.4 + Math.random() * 3;
  deer._earT -= dt;
  let twitch = 0;
  if (deer._earT < 0.25) twitch = Math.sin((0.25 - deer._earT) * 30) * 0.1;
  if (deer._earT < 0) deer._earT = 2.4 + Math.random() * 3.5;
  if (deer.ears && deer.ears.length === 2) {
    const base = deer.species === 'deer' ? 0.62 : deer.species === 'cat' ? 0.28 : deer.species === 'dog' ? 0.52 : 0.2;
    const sgn = deer.species === 'dog' ? -1 : 1;   // 강아지는 귀가 아래로 늘어져 있어 바깥으로 벌어지는 부호가 반대
    deer.ears[0].rotation.z = sgn * (base + twitch);
    deer.ears[1].rotation.z = -sgn * (base + twitch);
  }
}
