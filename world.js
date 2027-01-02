/*
 * 한음의 크리스마스 트리 — 3D 월드 빌더
 * 광장 한가운데의 큰 크리스마스 트리 · 오두막 · 모닥불 · 눈사람 · 썰매 언덕 · 축음기 · 메모 목록 나무판
 */
import * as THREE from './three.module.min.js';

/* ♨️ am55 — 2층 다락방 '편백 미니 찜질방 코너' 임시 비노출(OFF) 단일 플래그.
   윤승 님 "찜질방 위치바꿔야갯는데 일단 오프해줄래" → false 면 am53 상태 그대로(닫힌 남쪽 벽 · 기존 z 경계 · 상황버튼/상호작용 없음).
   코드는 지우지 않았으니 새 위치로 옮길 때 이 한 줄만 true 로 켜면 am54 찜질방이 다시 살아난다.
   · world.js:  남쪽 벽 개구부 대신 닫힌 벽 1장 + 찜질방 코너 건설/충돌 박스 전부 건너뜀
   · main.js:   같은 플래그를 import 해서 탭·상황버튼·수건/계란 상호작용·눕기 포즈를 막는다 */
export const JJIM_ENABLED = true;   // am56 — 웰컴드링크(보리차 냉장고) 옆 서쪽 벽 자리로 옮겨 다시 ON
try { if (typeof window !== 'undefined') window.__JJIM_ENABLED = JJIM_ENABLED; } catch (e) {}

/* ── am51 #5 (최종) — ESN 사무실 '균일 보광' 셰이더 ────────────────────────────────
   윤승 님 "사무실 조명은 지금보다 살짝 더 밝게 · 약간 핀 조명이 있는 것 같아":
   PointLight 3개(거리·감쇠로 인한 미세한 원형 핫스팟)를 완전히 없애고,
   사무실 영역(다락방 높이 y 220~239 · z>0)의 조각에만 **거리와 무관한 상수 확산광**을 더한다.
   → 광원 위치·거리 개념이 없어 핫스팟/얼룩 0%, 플레이어 위치와 무관(전환·블렌드 없음), 쉼터(z<0)/다른 층은 영향 0.
   (albedo(diffuseColor) 곱으로 더하므로 밝은 벽·바닥은 더 밝게, 어두운 나무는 차분하게 — 빛의 감쇠 없이 균일) */
export const OFFICE_FILL_RGB = [0.42, 0.382, 0.318];   // am51 #5 균일 사무실 보광 세기(선형) — AMBIENT_FILL
(function patchOfficeFillShader() {
  try {
    const SC = THREE.ShaderChunk;
    if (!SC || SC.__am51OfficeFill) return;
    SC.__am51OfficeFill = true;
    SC.common += '\n#ifdef STANDARD\nvarying vec3 vWorldPosOF;\n#endif\n';
    SC.worldpos_vertex += '\n#ifdef STANDARD\nvWorldPosOF = (modelMatrix * vec4(transformed, 1.0)).xyz;\n#endif\n';
    const [fr, fg2, fb] = OFFICE_FILL_RGB;
    SC.lights_fragment_end += '\n#ifdef STANDARD\n{\n  vec3 _ofw = vWorldPosOF;\n  float _ofk = smoothstep(-0.15, 0.15, _ofw.z) * smoothstep(218.5, 220.5, _ofw.y) * (1.0 - smoothstep(238.5, 240.5, _ofw.y));\n  reflectedLight.directDiffuse += diffuseColor.rgb * vec3(' + fr.toFixed(3) + ', ' + fg2.toFixed(3) + ', ' + fb.toFixed(3) + ') * _ofk;\n}\n#endif\n';
  } catch (e) {}
})();

/* ------------------------------------------------------------------ 수학 */
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export function smoothstep(e0, e1, x) {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}
function mulberry32(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* --------------------------------------------------------------- 지형 높이 */
// 광장(트리) · 모닥불 자리는 평평하게
/* 캠프파이어 자리 — 2026-12-11 윤승 님 지시 "소파 조금만 더 길게, 모닥불은 안 겹치게 옮겨줘"로
   (10, 35) → (13, 32) 로 옮겼다. 새 자리도 아래 평지(10,35·r12) 안이라 바닥은 그대로 평평하다. */
const CAMP_FIRE_X = 13, CAMP_FIRE_Z = 32;
const FLATS = [
  { x: 0, z: -4, r: 23, y: -0.18 },
  { x: 10.6, z: 1.6, r: 5.2, y: 0.02 },
  { x: -16.5, z: -17, r: 9.5, y: 0.10 },
  { x: 28, z: -12, r: 17, y: 0.05 },
  { x: 16.5, z: 14.5, r: 9, y: -0.05 },
  { x: -2, z: -32, r: 12.5, y: 0.05 },
  { x: 34, z: 24, r: 13.0, y: 0.05 },
  { x: 10, z: 35, r: 12, y: 0.02 },
  { x: 20, z: 53, r: 10, y: 0.02 },
  /* 틱톡 전광판 자리 — 투표판(18,45) 옆·모닥불(13,32) 뒤쪽 평지. */
  { x: -2, z: 44, r: 9, y: 0.02 },
  /* 12/19 팬콘 떼창 연습 콘서트장 자리 (2026-12-14) — 광장에서 떨어진 빈 설원을 평평하게 */
  { x: 58, z: 30, r: 25, y: 0.02 },
];

/* --------------------------------------------------------------- 스케이트장 빙판 타원
   2026-12-16 pm2 — 윤승 님 지시로 북쪽(뒷부분)을 8~10m 더 깊게: 남쪽 경계 z≈-27.5 그대로,
   북쪽 경계 z≈-61.5 (예전 -52.4). 서쪽·동쪽 출입구가 그대로 이어지도록 rx 는 27 그대로 둔다.
   2026-12-16 pm5 — 윤승 님(IMG_5519 빨간 동그라미) "더 키워주구" → 사방으로 한 번 더 크게.
   rx 27 → 33 (+6m), rz 17 → 21 (+4m). 남쪽 경계 z≈-23.5 · 북쪽 경계 z≈-65.5.
   테두리·눈더미·가로등·iceAt 은 모두 이 값 하나에서 나오므로 함께 따라온다. */
const SKATE_RINK = { cx: -3.0, cz: -44.5, rx: 33.0, rz: 21.0 };
/* 타원 중심에서 (x,z)까지의 정규화 반지름 — 1.0 이 빙판 테두리 */
const rinkNorm = (x, z) => Math.hypot((x - SKATE_RINK.cx) / SKATE_RINK.rx, (z - SKATE_RINK.cz) / SKATE_RINK.rz);
/* 타원 가장자리에서 (x,z)까지의 대략의 거리(m) — 빙판 밖이면 양수 */
const rinkEdgeGap = (x, z) => {
  const dx = x - SKATE_RINK.cx, dz = z - SKATE_RINK.cz;
  const L = Math.hypot(dx, dz) || 1e-4;
  const rr = Math.hypot(dx / SKATE_RINK.rx, dz / SKATE_RINK.rz) || 1e-4;
  return L - L / rr;        // 이 방향으로의 가장자리까지 거리(L/rr)를 뺀 값
};

export function groundHeight(x, z) {
  let h = 0;
  // 왼쪽 뒤편의 썰매 언덕
  const dx = x + 30, dz = z - 6;
  h += 8.0 * Math.exp(-(dx * dx / 500 + dz * dz / 380));
  // 작은 둔덕들
  h += 1.1 * Math.exp(-(((x - 19) ** 2) / 120 + ((z + 26) ** 2) / 100));
  h += 0.85 * Math.exp(-(((x + 5) ** 2) / 90 + ((z - 20) ** 2) / 90));
  // 잔물결
  h += 0.20 * Math.sin(x * 0.17) * Math.cos(z * 0.15)
     + 0.13 * Math.sin(x * 0.31 + 1.7) * Math.sin(z * 0.27 - 0.4);
  for (const f of FLATS) {
    const d = Math.hypot(x - f.x, z - f.z);
    const w = 1 - smoothstep(f.r * 0.45, f.r, d);
    h = lerp(h, f.y, w * 0.96);
  }
  return h;
}

/* --------------------------------------------------------------- 오너먼트 정의 */
export const ORNAMENT_SHAPES = ['ball', 'star', 'ribbon', 'candy', 'snow', 'bell'];
export const ORNAMENT_SHAPE_LABEL = {
  ball: '방울볼', star: '별', ribbon: '리본하트', candy: '지팡이사탕', snow: '눈송이', bell: '종',
};
export const ORNAMENT_COLORS = {
  red: '#d93a34', gold: '#e9b64b', sky: '#7fc8ea', pink: '#f18fba', mint: '#7fd8b6', silver: '#d3dcec',
};
export const ORNAMENT_COLOR_LABEL = {
  red: '레드', gold: '골드', sky: '하늘색', pink: '핑크', mint: '민트', silver: '실버',
};
export const ORNAMENT_PATTERNS = ['plain', 'stripe', 'glitter'];
export const ORNAMENT_PATTERN_LABEL = { plain: '단색', stripe: '줄무늬', glitter: '반짝이' };
export const ORNAMENT_SHAPE_ORDER = ORNAMENT_SHAPES;

/* --------------------------------------------------------------- 캔버스 텍스처 */
function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}
function tex(canvas, repeat) {
  const t = new THREE.CanvasTexture(canvas);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  if (repeat) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat[0], repeat[1]);
  }
  return t;
}

function woodTexture() {
  const c = makeCanvas(256, 256), g = c.getContext('2d');
  g.fillStyle = '#7b4d2d'; g.fillRect(0, 0, 256, 256);
  const R = mulberry32(7);
  for (let y = 0; y < 256; y += 26) {
    g.fillStyle = `hsl(${24 + R() * 6}, ${34 + R() * 8}%, ${30 + R() * 8}%)`;
    g.fillRect(0, y, 256, 24);
    g.fillStyle = 'rgba(255,225,190,.20)';
    g.fillRect(0, y + 1, 256, 2);
    g.fillStyle = 'rgba(40,20,8,.42)';
    g.fillRect(0, y + 22, 256, 4);
    g.strokeStyle = 'rgba(70,38,16,.22)'; g.lineWidth = 1;
    for (let k = 0; k < 5; k++) {
      const yy = y + 4 + R() * 16;
      g.beginPath(); g.moveTo(0, yy);
      g.bezierCurveTo(80, yy + R() * 3 - 1.5, 170, yy + R() * 3 - 1.5, 256, yy);
      g.stroke();
    }
  }
  return tex(c, [2, 2]);
}

function plankTexture() {
  const c = makeCanvas(256, 256), g = c.getContext('2d');
  g.fillStyle = '#5d3b24'; g.fillRect(0, 0, 256, 256);
  const R = mulberry32(11);
  for (let x = 0; x < 256; x += 34) {
    g.fillStyle = `hsl(${22 + R() * 5}, ${30 + R() * 8}%, ${26 + R() * 7}%)`;
    g.fillRect(x, 0, 31, 256);
    g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(x + 30, 0, 4, 256);
    g.strokeStyle = 'rgba(30,16,8,.25)';
    for (let k = 0; k < 4; k++) {
      const xx = x + 4 + R() * 24;
      g.beginPath(); g.moveTo(xx, 0);
      g.bezierCurveTo(xx + R() * 3 - 1.5, 80, xx + R() * 3 - 1.5, 170, xx, 256);
      g.stroke();
    }
  }
  return tex(c, [1, 1]);
}

function signTexture(title, sub) {
  const c = makeCanvas(320, 160), g = c.getContext('2d');
  g.fillStyle = '#8a5a34'; g.fillRect(0, 0, 512, 256);
  const R = mulberry32(23);
  for (let y = 0; y < 160; y += 40) {
    g.fillStyle = `hsl(${26 + R() * 5}, ${36 + R() * 6}%, ${36 + R() * 6}%)`;
    g.fillRect(0, y, 320, 37);
    g.fillStyle = 'rgba(40,22,10,.35)'; g.fillRect(0, y + 37, 320, 4);
    g.strokeStyle = 'rgba(70,40,18,.25)';
    for (let k = 0; k < 6; k++) {
      const yy = y + 8 + R() * 44;
      g.beginPath(); g.moveTo(0, yy);
      g.bezierCurveTo(140, yy + R() * 4 - 2, 360, yy + R() * 4 - 2, 512, yy);
      g.stroke();
    }
  }
  g.strokeStyle = 'rgba(48,26,12,.85)'; g.lineWidth = 10; g.strokeRect(4, 4, 312, 152);
  g.strokeStyle = 'rgba(255,226,186,.22)'; g.lineWidth = 3; g.strokeRect(10, 10, 300, 140);
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = '400 46px Jua, Gaegu, sans-serif';
  g.fillStyle = 'rgba(36,18,8,.62)';
  g.fillText(title, 162, 75);
  g.fillStyle = '#3a2312';
  g.fillText(title, 160, 72);
  g.font = '17px Jua, Gaegu, sans-serif';
  g.fillStyle = 'rgba(58,35,18,.85)';
  g.fillText(sub || 'tap  ·  다녀가세요', 160, 124);
  g.fillStyle = '#2b1a0c';
  [[18, 18], [302, 18], [18, 142], [302, 142]].forEach(([x, y]) => {
    g.beginPath(); g.arc(x, y, 6, 0, 7); g.fill();
  });
  return tex(c);
}

function stoneTexture() {
  const c = makeCanvas(128, 128), g = c.getContext('2d');
  g.fillStyle = '#6c6a68'; g.fillRect(0, 0, 128, 128);
  const R = mulberry32(5);
  for (let i = 0; i < 46; i++) {
    const x = R() * 128, y = R() * 128, w = 14 + R() * 22, h = 10 + R() * 14;
    const v = 86 + R() * 44;
    g.fillStyle = `rgb(${v},${v + 2},${v + 6})`;
    g.beginPath();
    g.roundRect(x, y, w, h, 4);
    g.fill();
    g.strokeStyle = 'rgba(40,42,48,.35)'; g.stroke();
  }
  return tex(c, [2, 2]);
}

function glowTexture() {
  const c = makeCanvas(128, 128), g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.22, 'rgba(255,255,255,.85)');
  gr.addColorStop(0.5, 'rgba(255,255,255,.28)');
  gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  return tex(c);
}

function ringTexture() {
  const c = makeCanvas(160, 160), g = c.getContext('2d');
  g.strokeStyle = 'rgba(255,255,255,.28)';
  g.lineWidth = 20;
  g.beginPath(); g.arc(80, 80, 58, 0, Math.PI * 2); g.stroke();
  g.strokeStyle = 'rgba(255,255,255,.85)';
  g.lineWidth = 8;
  g.beginPath(); g.arc(80, 80, 58, 0, Math.PI * 2); g.stroke();
  g.strokeStyle = 'rgba(255,255,255,.55)';
  g.lineWidth = 3;
  g.beginPath(); g.arc(80, 80, 44, 0, Math.PI * 2); g.stroke();
  return tex(c);
}

function sparkTexture() {
  const c = makeCanvas(64, 64), g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.3, 'rgba(255,240,205,.85)');
  gr.addColorStop(1, 'rgba(255,225,170,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  g.strokeStyle = 'rgba(255,252,235,.95)';
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(32, 3); g.lineTo(32, 61); g.moveTo(3, 32); g.lineTo(61, 32);
  g.stroke();
  return tex(c);
}

function flakeTexture() {
  const c = makeCanvas(64, 64), g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.45, 'rgba(255,255,255,.85)');
  gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  return tex(c);
}

function smokeTexture() {
  const c = makeCanvas(128, 128), g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 4, 64, 64, 62);
  gr.addColorStop(0, 'rgba(226,235,248,.62)');
  gr.addColorStop(0.45, 'rgba(214,226,244,.26)');
  gr.addColorStop(1, 'rgba(210,224,244,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  return tex(c);
}

function snowTexture() {
  const c = makeCanvas(256, 256), g = c.getContext('2d');
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, 256, 256);
  const R = mulberry32(66);
  for (let i = 0; i < 120; i++) {
    const x = R() * 256, y = R() * 256, r = 6 + R() * 30;
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    const a = 0.025 + R() * 0.045;
    gr.addColorStop(0, `rgba(140,165,205,${a})`);
    gr.addColorStop(1, 'rgba(140,165,205,0)');
    g.fillStyle = gr;
    g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
  }
  for (let i = 0; i < 260; i++) {
    g.fillStyle = `rgba(255,255,255,${0.25 + R() * 0.5})`;
    g.beginPath(); g.arc(R() * 256, R() * 256, 0.5 + R() * 0.9, 0, 7); g.fill();
  }
  return tex(c, [11, 11]);
}

function flameTexture() {
  const c = makeCanvas(128, 256), g = c.getContext('2d');
  g.clearRect(0, 0, 128, 256);
  const gr = g.createLinearGradient(0, 10, 0, 250);
  gr.addColorStop(0.00, 'rgba(255,120,20,0)');
  gr.addColorStop(0.30, 'rgba(255,130,25,0.45)');
  gr.addColorStop(0.62, 'rgba(255,165,55,0.80)');
  gr.addColorStop(0.86, 'rgba(255,215,120,0.95)');
  gr.addColorStop(1.00, 'rgba(255,240,190,0.98)');
  g.fillStyle = gr;
  g.beginPath();
  g.moveTo(64, 8);
  g.bezierCurveTo(104, 96, 116, 196, 64, 248);
  g.bezierCurveTo(12, 196, 24, 96, 64, 8);
  g.closePath();
  g.fill();
  g.globalCompositeOperation = 'destination-out';
  const edge = g.createLinearGradient(0, 0, 128, 0);
  edge.addColorStop(0, 'rgba(0,0,0,1)');
  edge.addColorStop(0.16, 'rgba(0,0,0,0)');
  edge.addColorStop(0.84, 'rgba(0,0,0,0)');
  edge.addColorStop(1, 'rgba(0,0,0,1)');
  g.fillStyle = edge;
  g.fillRect(0, 0, 128, 256);
  return tex(c);
}

function auroraTexture() {
  const c = makeCanvas(512, 256), g = c.getContext('2d');
  g.clearRect(0, 0, 512, 256);
  const R = mulberry32(31);
  const bands = [
    { y: 120, h: 70, col: ['rgba(90,255,190,0)', 'rgba(90,255,190,.55)', 'rgba(90,255,190,0)'] },
    { y: 95, h: 90, col: ['rgba(120,200,255,0)', 'rgba(120,200,255,.35)', 'rgba(120,200,255,0)'] },
    { y: 145, h: 60, col: ['rgba(180,140,255,0)', 'rgba(180,140,255,.28)', 'rgba(180,140,255,0)'] },
  ];
  for (const b of bands) {
    const gr = g.createLinearGradient(0, b.y - b.h / 2, 0, b.y + b.h / 2);
    gr.addColorStop(0, b.col[0]); gr.addColorStop(0.5, b.col[1]); gr.addColorStop(1, b.col[2]);
    g.fillStyle = gr;
    g.beginPath();
    g.moveTo(0, b.y + Math.sin(0) * 12);
    for (let x = 0; x <= 512; x += 16) {
      g.lineTo(x, b.y + Math.sin(x * 0.018 + R() * 0.01) * 16);
    }
    for (let x = 512; x >= 0; x -= 16) {
      g.lineTo(x, b.y + b.h + Math.sin(x * 0.014 + 1) * 10);
    }
    g.closePath(); g.fill();
  }
  g.globalCompositeOperation = 'destination-out';
  g.fillStyle = 'rgba(0,0,0,.5)';
  g.fillRect(0, 0, 512, 40);
  g.fillRect(0, 214, 512, 42);
  return tex(c);
}

/* 🎆 2026-12-24 am7 — "약간 오로라빛 하늘": 정각 1분(핑크빛 하늘) 동안 또렷하게 번지는 오로라 띠.
   연핑크 · 라벤더 · 민트 · 시안 4가닥이 물결치고, 그 아래로 커튼처럼 빛줄기가 내려온다.
   (am6 의 어두운 밤 밝기·더스티 로즈 바탕은 그대로 두고 오로라 결만 더한다) */
function auroraPinkTexture() {
  const W = 1024, H = 320;
  const c = makeCanvas(W, H), g = c.getContext('2d');
  g.clearRect(0, 0, W, H);
  const R = mulberry32(4242);
  const bands = [
    { y: 150, h: 74, amp: 20, ph: 0.0, col: '255,150,205', a: 0.56 },   // 연핑크
    { y: 118, h: 88, amp: 26, ph: 1.3, col: '196,160,255', a: 0.46 },   // 라벤더
    { y: 168, h: 66, amp: 18, ph: 2.4, col: '130,247,208', a: 0.44 },   // 민트
    { y: 132, h: 78, amp: 22, ph: 3.6, col: '140,220,255', a: 0.42 },   // 시안
  ];
  for (const b of bands) {
    const gr = g.createLinearGradient(0, b.y - b.h / 2, 0, b.y + b.h / 2);
    gr.addColorStop(0, `rgba(${b.col},0)`);
    gr.addColorStop(0.42, `rgba(${b.col},${b.a})`);
    gr.addColorStop(0.62, `rgba(${b.col},${b.a * 0.8})`);
    gr.addColorStop(1, `rgba(${b.col},0)`);
    g.fillStyle = gr;
    g.beginPath();
    for (let x = 0; x <= W; x += 8) {
      const y = b.y - b.h * 0.5 + Math.sin(x * 0.008 + b.ph) * b.amp + Math.sin(x * 0.021 + b.ph * 2) * b.amp * 0.35;
      if (x === 0) g.moveTo(x, y); else g.lineTo(x, y);
    }
    for (let x = W; x >= 0; x -= 8) {
      const y = b.y + b.h * 0.5 + Math.sin(x * 0.007 + b.ph + 0.8) * b.amp * 0.9 + Math.sin(x * 0.019 + b.ph) * b.amp * 0.3;
      g.lineTo(x, y);
    }
    g.closePath(); g.fill();
  }
  /* 커튼 빛줄기 — 위에서 아래로 가늘게 떨어지는 오로라 사광 */
  for (let i = 0; i < 120; i++) {
    const b = bands[Math.floor(R() * bands.length)];
    const x = R() * W, w = 2.5 + R() * 5.5;
    const top = b.y - b.h * 0.42 + Math.sin(x * 0.008 + b.ph) * b.amp;
    const len = 40 + R() * 74;
    const gr = g.createLinearGradient(0, top, 0, top + len);
    gr.addColorStop(0, `rgba(${b.col},0)`);
    gr.addColorStop(0.25, `rgba(${b.col},${0.26 + R() * 0.18})`);
    gr.addColorStop(1, `rgba(${b.col},0)`);
    g.fillStyle = gr;
    g.fillRect(x, top, w, len);
  }
  g.globalCompositeOperation = 'destination-out';
  const fade = g.createLinearGradient(0, 0, 0, H);
  fade.addColorStop(0, 'rgba(0,0,0,1)');
  fade.addColorStop(0.12, 'rgba(0,0,0,0)');
  fade.addColorStop(0.86, 'rgba(0,0,0,0)');
  fade.addColorStop(1, 'rgba(0,0,0,1)');
  g.fillStyle = fade;
  g.fillRect(0, 0, W, H);
  const t = tex(c);
  t.wrapS = THREE.RepeatWrapping;
  t.wrapT = THREE.ClampToEdgeWrapping;
  return t;
}

/* --------------------------------------------------------------- 오너먼트 3D */
const ornTexCache = new Map();
function ornamentTexture(hex, pattern) {
  if (pattern === 'plain') return null;
  const key = hex + '|' + pattern;
  if (ornTexCache.has(key)) return ornTexCache.get(key);
  const c = makeCanvas(128, 128), g = c.getContext('2d');
  g.fillStyle = hex; g.fillRect(0, 0, 128, 128);
  if (pattern === 'stripe') {
    g.save();
    g.translate(64, 64); g.rotate(-Math.PI / 4); g.translate(-64, -64);
    g.fillStyle = '#fff7ea';
    for (let x = -180; x < 320; x += 40) g.fillRect(x, -60, 18, 260);
    g.restore();
  } else {
    const R = mulberry32(41);
    for (let i = 0; i < 80; i++) {
      g.fillStyle = `rgba(255,252,240,${(0.45 + R() * 0.55).toFixed(2)})`;
      g.beginPath(); g.arc(R() * 128, R() * 128, 1.2 + R() * 2.4, 0, 7); g.fill();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  ornTexCache.set(key, t);
  return t;
}

function starShape(outer = 0.5, inner = 0.22) {
  const s = new THREE.Shape();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i / 10) * Math.PI * 2;
    const r = i % 2 === 0 ? outer : inner;
    const x = Math.cos(a) * r, y = Math.sin(a) * r;
    if (i === 0) s.moveTo(x, y); else s.lineTo(x, y);
  }
  s.closePath();
  return s;
}

/* 같은 모양·색 오너먼트는 지오메트리와 재질을 하나만 만들어 나눠 쓴다
   (오너먼트가 300개 가까이 되므로 매번 새로 만들면 메모리와 GPU 상태 변경이 크다) */
const _ornGeoCache = new Map();
function ornGeo(key, make) {
  let g = _ornGeoCache.get(key);
  if (!g) { g = make(); _ornGeoCache.set(key, g); }
  return g;
}
const _ornGeoMatCache = new Map();
function ornGeoMat(key, make) {
  let m = _ornGeoMatCache.get(key);
  if (!m) { m = make(); _ornGeoMatCache.set(key, m); }
  return m;
}
const _ornMatCache = new Map();
function ornMat(hex, pattern) {
  const key = hex + '|' + pattern;
  let m = _ornMatCache.get(key);
  if (m) return m;
  const map = ornamentTexture(hex, pattern);
  m = new THREE.MeshStandardMaterial({
    color: map ? 0xffffff : new THREE.Color(hex),
    map: map || null,
    roughness: pattern === 'glitter' ? 0.34 : 0.26,
    metalness: 0.46,
    emissive: new THREE.Color(hex),
    emissiveIntensity: 0.34,
    flatShading: false,
  });
  _ornMatCache.set(key, m);
  return m;
}
const _ornSnowMatCache = new Map();
function ornSnowMat(hex) {
  let m = _ornSnowMatCache.get(hex);
  if (m) return m;
  m = new THREE.MeshStandardMaterial({
    color: new THREE.Color(hex),
    roughness: 0.26, metalness: 0.4,
    emissive: new THREE.Color(hex), emissiveIntensity: 0.38,
  });
  _ornSnowMatCache.set(hex, m);
  return m;
}
let _ornGoldMat = null;
function ornGoldMat() {
  if (!_ornGoldMat) {
    _ornGoldMat = new THREE.MeshStandardMaterial({
      color: 0xe8c481, roughness: 0.22, metalness: 0.92,
      emissive: new THREE.Color(0x6a4a18), emissiveIntensity: 0.35,
    });
  }
  return _ornGoldMat;
}

function buildOrnamentMesh(shape, hex, pattern) {
  const map = ornamentTexture(hex, pattern);
  const mat = ornMat(hex, pattern);
  const gold = ornGoldMat();
  const g = new THREE.Group();

  if (shape === 'ball') {
    const ball = new THREE.Mesh(ornGeo('ball', () => new THREE.SphereGeometry(0.5, 18, 14)), mat);
    g.add(ball);
    const cap = new THREE.Mesh(ornGeo('capCyl', () => new THREE.CylinderGeometry(0.1, 0.12, 0.12, 10)), gold);
    cap.position.y = 0.51; g.add(cap);
  } else if (shape === 'star') {
    const geo = ornGeo('star', () => {
      const gg = new THREE.ExtrudeGeometry(starShape(0.58, 0.25), { depth: 0.14, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 1 });
      gg.center();
      return gg;
    });
    const m = new THREE.Mesh(geo, mat);
    g.add(m);
    const cap = new THREE.Mesh(ornGeo('capTorus', () => new THREE.TorusGeometry(0.07, 0.02, 6, 12)), gold);
    cap.position.y = 0.62; g.add(cap);
  } else if (shape === 'ribbon') {
    const geo = ornGeo('ribbon', () => {
      const s = new THREE.Shape();
      s.moveTo(0, -0.45);
      s.bezierCurveTo(-0.66, -0.06, -0.4, 0.46, 0, 0.2);
      s.bezierCurveTo(0.4, 0.46, 0.66, -0.06, 0, -0.45);
      const gg = new THREE.ExtrudeGeometry(s, { depth: 0.14, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 1 });
      gg.center();
      return gg;
    });
    g.add(new THREE.Mesh(geo, mat));
    const cap = new THREE.Mesh(ornGeo('capTorus', () => new THREE.TorusGeometry(0.07, 0.02, 6, 12)), gold);
    cap.position.y = 0.42; g.add(cap);
  } else if (shape === 'candy') {
    const geo = ornGeo('candy', () => {
      const pts = [new THREE.Vector3(0, -0.62, 0), new THREE.Vector3(0, -0.3, 0), new THREE.Vector3(0, 0.12, 0)];
      for (let i = 0; i <= 14; i++) {
        const t = i / 14;
        pts.push(new THREE.Vector3(0.2 - 0.2 * Math.cos(t * Math.PI), 0.12 + 0.2 * Math.sin(t * Math.PI), 0));
      }
      const curve = new THREE.CatmullRomCurve3(pts);
      return new THREE.TubeGeometry(curve, 40, 0.085, 8, false);
    });
    if (map) { map.repeat.set(9, 1); map.needsUpdate = true; }
    g.add(new THREE.Mesh(geo, mat));
    const cap = new THREE.Mesh(ornGeo('capTorus', () => new THREE.TorusGeometry(0.07, 0.02, 6, 12)), gold);
    cap.position.set(0.36, 0.2, 0); cap.rotation.y = Math.PI / 2; g.add(cap);
  } else if (shape === 'snow') {
    const m = ornSnowMat(hex);
    const armGeo = ornGeo('snowArm', () => new THREE.BoxGeometry(0.13, 0.62, 0.1));
    for (let i = 0; i < 3; i++) {
      const arm = new THREE.Mesh(armGeo, m);
      arm.rotation.z = (i / 3) * Math.PI;
      g.add(arm);
    }
    const stubGeo = ornGeo('snowStub', () => new THREE.BoxGeometry(0.1, 0.2, 0.09));
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      for (const sgn of [-1, 1]) {
        const st = new THREE.Mesh(stubGeo, m);
        st.position.set(Math.cos(a) * 0.2, Math.sin(a) * 0.2, 0);
        st.rotation.z = a + sgn * 0.9;
        g.add(st);
      }
    }
    const core = new THREE.Mesh(ornGeo('snowCore', () => new THREE.SphereGeometry(0.075, 10, 8)), m);
    g.add(core);
    const cap = new THREE.Mesh(ornGeo('capTorusSmall', () => new THREE.TorusGeometry(0.06, 0.018, 6, 12)), gold);
    cap.position.y = 0.5; g.add(cap);
  } else {
    // bell
    const geo = ornGeo('bell', () => {
      const profile = [
        [0.05, 0.44], [0.11, 0.42], [0.13, 0.36], [0.17, 0.24],
        [0.25, 0.04], [0.31, -0.12], [0.35, -0.19], [0.34, -0.22],
        [0.2, -0.22], [0.17, -0.26], [0.06, -0.26],
      ].map(([x, y]) => new THREE.Vector2(x, y));
      return new THREE.LatheGeometry(profile, 18);
    });
    g.add(new THREE.Mesh(geo, mat));
    const clap = new THREE.Mesh(ornGeo('bellClap', () => new THREE.SphereGeometry(0.09, 10, 8)), gold);
    clap.position.y = -0.3; g.add(clap);
    const cap = new THREE.Mesh(ornGeo('capTorus', () => new THREE.TorusGeometry(0.07, 0.02, 6, 12)), gold);
    cap.position.y = 0.45; g.add(cap);
  }
  return g;
}

/**
 * 오너먼트 3D 그룹. 매달린 줄까지 포함한다.
 * data = { id, shape, color, pattern, nickname, message, created_at }
 */
const ORN_SCALE = 1.16;      // 트리에 달렸을 때의 기본 크기 (110칸 확장 맞춤)
export const ORNAMENT_SCALE = ORN_SCALE;

/* 오너먼트 위에 작게 띄우는 이름표 — 같은 이름은 텍스처를 한 번만 만든다 */
const _ornLabelCache = new Map();
function ornamentLabelTexture(text) {
  const name = String(text || '').trim().slice(0, 12);
  if (_ornLabelCache.has(name)) return _ornLabelCache.get(name);
  const c = makeCanvas(280, 84);
  const g = c.getContext('2d');
  g.clearRect(0, 0, 280, 84);
  const label = name || '밤비';
  g.font = '600 34px "Jua", "Apple SD Gothic Neo", system-ui, sans-serif';
  const tw = Math.ceil(g.measureText(label).width);
  const w = Math.min(262, tw + 34);
  const h = 54;
  const x = (280 - w) / 2;
  const y = (84 - h) / 2;
  g.fillStyle = 'rgba(8,14,26,.72)';
  g.beginPath();
  g.roundRect(x, y, w, h, h / 2);
  g.fill();
  g.strokeStyle = 'rgba(255,222,158,.62)';
  g.lineWidth = 2.4;
  g.stroke();
  g.fillStyle = '#fff4d8';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(label, 140, y + h / 2 + 1, w - 16);
  const t = tex(c);
  _ornLabelCache.set(name, t);
  return t;
}

/* 투명 히트박스용 공유 머티리얼 (렌더되지 않고 레이캐스트에만 걸린다) */
const _ornHitMat = new THREE.MeshBasicMaterial({ visible: false });

function ornamentLabelSprite(nick) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: ornamentLabelTexture(nick),
    transparent: true, depthWrite: false, opacity: 0.96,
  }));
  sp.scale.set(1.16, 0.348, 1);
  sp.position.y = 0.62;
  sp.renderOrder = 6;
  sp.userData.ornLabel = true;
  return sp;
}

export function createOrnament(data, glowTex) {
  const group = new THREE.Group();
  const colorHex = ORNAMENT_COLORS[data.color] || data.color || '#d93a34';
  const shape = ORNAMENT_SHAPES.includes(data.shape) ? data.shape : 'ball';
  const pattern = ORNAMENT_PATTERNS.includes(data.pattern) ? data.pattern : 'plain';

  const holder = buildOrnamentMesh(shape, colorHex, pattern);
  holder.position.y = -0.02;
  holder.castShadow = false;
  holder.traverse((o) => { if (o.isMesh) o.castShadow = false; });
  group.add(holder);

  // 매다는 줄
  const string = new THREE.Mesh(
    ornGeo('ornString', () => new THREE.CylinderGeometry(0.012, 0.012, 0.3, 5)),
    ornGeoMat('ornStringMat', () => new THREE.MeshStandardMaterial({ color: 0xd8c08a, roughness: 0.7 }))
  );
  string.position.y = 0.62;
  group.add(string);

  /* 반짝임(후광)은 여기서 만들지 않는다 — 2026-12-17 경량화로 트리별 THREE.Points
     한 콜(buildWorld 의 ornHalo)이 오너먼트 색·깜빡임을 버텍스 컬러로 그린다.
     (예전에는 오너먼트마다 스프라이트 1개 = 드로우콜 318개였다) */

  group.userData.ornament = {
    id: data.id,
    shape, pattern,
    color: data.color,
    colorHex,
    nickname: data.nickname || '',
    message: data.message || '',
    created_at: data.created_at || new Date().toISOString(),
    slot: typeof data.slot_index === 'number' ? data.slot_index : 0,
  };

  /* 쓴 사람 이름을 오너먼트 바로 위에 아담하게 */
  const nameTag = ornamentLabelSprite(data.nickname);
  group.add(nameTag);
  group.userData.nameTag = nameTag;

  /* 손가락으로도 잘 눌리도록 넉넉한 투명 히트박스 */
  const hit = new THREE.Mesh(new THREE.SphereGeometry(0.62, 8, 6), _ornHitMat);
  hit.position.y = 0.0;
  hit.visible = false;
  hit.userData.ornament = group.userData.ornament;
  group.add(hit);
  group.userData.hit = hit;
  group.userData.phase = Math.random() * Math.PI * 2;
  group.scale.setScalar(ORN_SCALE);
  return group;
}

/**
 * 꾸미기 모달의 3D 미리보기용 오너먼트 (줄·매다는 고리 포함, 조명 아래서 회전)
 * shape: ORNAMENT_SHAPES · colorKey: ORNAMENT_COLORS 키 · pattern: ORNAMENT_PATTERNS
 */
export function createOrnamentPreview(shape, colorKey, pattern) {
  const hex = ORNAMENT_COLORS[colorKey] || colorKey || '#d93a34';
  const sh = ORNAMENT_SHAPES.includes(shape) ? shape : 'ball';
  const pt = ORNAMENT_PATTERNS.includes(pattern) ? pattern : 'plain';
  const group = new THREE.Group();
  const holder = buildOrnamentMesh(sh, hex, pt);
  group.add(holder);
  // 매다는 줄 + 반짝임
  const string = new THREE.Mesh(
    new THREE.CylinderGeometry(0.012, 0.012, 0.34, 5),
    new THREE.MeshStandardMaterial({ color: 0xd8c08a, roughness: 0.6, metalness: 0.5 })
  );
  string.position.y = 0.72;
  group.add(string);
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(0.055, 0.014, 6, 14),
    new THREE.MeshStandardMaterial({ color: 0xf0d597, roughness: 0.2, metalness: 0.95 })
  );
  ring.position.y = 0.9;
  group.add(ring);
  group.userData.preview = { shape: sh, color: colorKey, pattern: pt };
  return group;
}

/* ------------------------------------------------------------------ 눈사람
   밤비·고양이·강아지·쥐양이·아기돼지를 눈으로 그대로 빚은 2등신 눈사람.
   characters.js 의 캐릭터 비율(큰 머리 + 아담한 몸통)과 얼굴(까만 조약돌 눈 +
   좁은 미간 + 작은 코·미소 + 분홍 볼터치)을 눈 질감으로 옮겼다. */
export const SNOWMAN_HEAD_Y = 1.20;

/* 황금 눈사람·황금 눈오리 몸 둘레에 띄우는 반짝이 스프라이트 텍스처 (한 번만 만든다) */
let _goldSparkTex = null;
function goldSparkTex() {
  if (_goldSparkTex) return _goldSparkTex;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g2 = c.getContext('2d');
  const gr = g2.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.32, 'rgba(255,238,180,.9)');
  gr.addColorStop(1, 'rgba(255,200,90,0)');
  g2.fillStyle = gr;
  g2.beginPath(); g2.arc(32, 32, 30, 0, Math.PI * 2); g2.fill();
  g2.strokeStyle = 'rgba(255,252,230,.95)';
  g2.lineWidth = 2.4;
  g2.beginPath();
  g2.moveTo(32, 6); g2.lineTo(32, 58); g2.moveTo(6, 32); g2.lineTo(58, 32);
  g2.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  _goldSparkTex = t;
  return t;
}

/* 금빛 메탈릭 머티리얼 3종 — 눈사람·눈오리가 같은 것을 나눠 쓴다 */
const _goldSnowMats = (() => {
  let cache = null;
  return () => {
    if (cache) return cache;
    cache = {
      goldA: ornGeoMat('goldSnowA', () => new THREE.MeshStandardMaterial({
        color: 0xffd45e, roughness: 0.24, metalness: 0.86,
        emissive: new THREE.Color(0xffb020), emissiveIntensity: 0.38,
      })),
      goldB: ornGeoMat('goldSnowB', () => new THREE.MeshStandardMaterial({
        color: 0xffc23f, roughness: 0.3, metalness: 0.9,
        emissive: new THREE.Color(0xd98a00), emissiveIntensity: 0.32,
      })),
      goldDrift: ornGeoMat('goldSnowDrift', () => new THREE.MeshStandardMaterial({
        color: 0xf7d98a, roughness: 0.5, metalness: 0.55,
        emissive: new THREE.Color(0x8a5c00), emissiveIntensity: 0.22,
      })),
    };
    return cache;
  };
})();

const _smRes = (() => {
  let cache = null;
  return () => {
    if (cache) return cache;
    const snow = new THREE.MeshStandardMaterial({
      color: 0xf0f6ff, roughness: 0.6, metalness: 0.03,
      emissive: new THREE.Color(0x33587e), emissiveIntensity: 0.17,
    });
    const snowCool = new THREE.MeshStandardMaterial({
      color: 0xe7f1ff, roughness: 0.66, metalness: 0.02,
      emissive: new THREE.Color(0x33587e), emissiveIntensity: 0.17,
    });
    const snowBright = new THREE.MeshStandardMaterial({
      color: 0xffffff, roughness: 0.52, metalness: 0.02,
      emissive: new THREE.Color(0x4a6d92), emissiveIntensity: 0.22,
    });
    const pebble = new THREE.MeshStandardMaterial({ color: 0x1b1512, roughness: 0.18, metalness: 0.08 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x2b201a, roughness: 0.42, metalness: 0.02 });
    const glint = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const pink = new THREE.MeshStandardMaterial({ color: 0xf6b6c4, roughness: 0.9, metalness: 0 });
    const wood = new THREE.MeshStandardMaterial({ color: 0x6b4527, roughness: 0.9, metalness: 0 });
    const antlerMat = new THREE.MeshStandardMaterial({ color: 0x8d6647, roughness: 0.86, metalness: 0 });

    const c = document.createElement('canvas');
    c.width = c.height = 64;
    const g2 = c.getContext('2d');
    const gr = g2.createRadialGradient(32, 32, 1, 32, 32, 31);
    gr.addColorStop(0, 'rgba(247,152,172,.72)');
    gr.addColorStop(0.55, 'rgba(247,152,172,.34)');
    gr.addColorStop(1, 'rgba(247,152,172,0)');
    g2.fillStyle = gr;
    g2.fillRect(0, 0, 64, 64);
    const blushTex = new THREE.CanvasTexture(c);
    blushTex.colorSpace = THREE.SRGBColorSpace;
    const blush = new THREE.MeshBasicMaterial({
      map: blushTex, transparent: true, depthWrite: false, opacity: 0.92,
    });
    const sparkle = new THREE.MeshBasicMaterial({
      map: blushTex, color: 0xffffff, transparent: true, depthWrite: false,
      opacity: 0.55, blending: THREE.AdditiveBlending,
    });

    const beak = new THREE.MeshStandardMaterial({ color: 0xf0a04c, roughness: 0.55, metalness: 0, emissive: new THREE.Color(0x6b3a12), emissiveIntensity: 0.16 });
    cache = { snow, snowCool, snowBright, pebble, dark, glint, pink, wood, antlerMat, blush, sparkle, beak };
    return cache;
  };
})();


/* 눈사람·눈오리는 서로 다른 개체가 여러 개 생기므로 지오메트리를 하나만 만들어 나눠 쓴다.
   (개체마다 새로 만들면 수백 개의 지오메트리가 GPU에 쌓인다) */
const _geoMemo = new Map();
function memoGeo(key, make) {
  let g = _geoMemo.get(key);
  if (!g) { g = make(); _geoMemo.set(key, g); }
  return g;
}
const C_GEO = {
  sphere: (r, w = 8, h = 6) => memoGeo('s|' + r + '|' + w + '|' + h, () => new THREE.SphereGeometry(r, w, h)),
  cone: (r, h, sg = 8) => memoGeo('c|' + r + '|' + h + '|' + sg, () => new THREE.ConeGeometry(r, h, sg)),
  cyl: (rt, rb, h, sg = 8) => memoGeo('y|' + rt + '|' + rb + '|' + h + '|' + sg, () => new THREE.CylinderGeometry(rt, rb, h, sg)),
  torus: (r, t, rs = 8, ts = 6, arc = Math.PI * 2) => memoGeo('t|' + r + '|' + t + '|' + rs + '|' + ts + '|' + arc, () => new THREE.TorusGeometry(r, t, rs, ts, arc)),
  box: (w, h, d) => memoGeo('b|' + w + '|' + h + '|' + d, () => new THREE.BoxGeometry(w, h, d)),
  circle: (r, sg = 16) => memoGeo('o|' + r + '|' + sg, () => new THREE.CircleGeometry(r, sg)),
  capsule: (r, l, cs = 4, rs = 8) => memoGeo('p|' + r + '|' + l + '|' + cs + '|' + rs, () => new THREE.CapsuleGeometry(r, l, cs, rs)),
};

/* ⛄ am102 #23 — 색동 저고리 (윤승 님 "눈사람 모자 이상하다 그냥 다 빼주ㅜ" → "색동저고리같은거로 ㄱㄱ")
   · 몸통을 두르는 알록달록 색동 띠 1장(캔버스 텍스처) — 공유 Geometry·Material, 눈사람당 드로우콜 +1 */
let _saekJacketMat = null, _saekJacketGeo = null;
function _saekJacketMaterial() {
  if (_saekJacketMat) return _saekJacketMat;
  try {
    const cv = document.createElement('canvas'); cv.width = 256; cv.height = 64;
    const c = cv.getContext('2d');
    const cols = ['#e5484d', '#ffd24a', '#3f8cff', '#3fbf7f', '#ff8ec2', '#ffa94d', '#8e6bff', '#fff3d6'];
    const w = 32;
    for (let i = 0; i < 8; i++) { c.fillStyle = cols[i % cols.length]; c.fillRect(i * w, 0, w, 64); }
    c.fillStyle = '#fdfdfd'; c.fillRect(0, 0, 256, 8); c.fillRect(0, 56, 256, 8);
    c.fillStyle = 'rgba(0,0,0,.12)'; c.fillRect(0, 8, 256, 3); c.fillRect(0, 53, 256, 3);
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace;
    _saekJacketMat = new THREE.MeshStandardMaterial({ map: tx, roughness: 0.84, metalness: 0 });
  } catch (e) { _saekJacketMat = new THREE.MeshStandardMaterial({ color: 0xe5484d, roughness: 0.85 }); }
  return _saekJacketMat;
}
function _saekJacketGeometry() {
  if (_saekJacketGeo) return _saekJacketGeo;
  _saekJacketGeo = new THREE.SphereGeometry(0.465, 26, 5, 0, Math.PI * 2, Math.PI * 0.36, Math.PI * 0.24);
  return _saekJacketGeo;
}
/* ⛄ am103 #13 — 색동 목도리 텍스처 (빨간 목도리 대신 알록달록 색동 줄무늬 — 공유 캔버스 1장 · Geometry 공유) */
let _saekScarfMat = null;
function _saekDongScarfMaterial() {
  if (_saekScarfMat) return _saekScarfMat;
  try {
    const cv = document.createElement('canvas'); cv.width = 256; cv.height = 64;
    const c = cv.getContext('2d');
    const cols = ['#e5484d', '#ffd24a', '#3fbf7f', '#3f8cff', '#ff8ec2', '#ffa94d', '#8e6bff', '#2fc4c9'];   // ⛄ am104 #75 — 흰색 칸 제거(정면 흰 칸 방지)
    const w = 32;
    for (let i = 0; i < 8; i++) { c.fillStyle = cols[i % cols.length]; c.fillRect(i * w, 0, w, 64); }
    c.fillStyle = 'rgba(255,255,255,.75)'; c.fillRect(0, 0, 256, 7); c.fillRect(0, 57, 256, 7);
    c.fillStyle = 'rgba(0,0,0,.14)'; c.fillRect(0, 7, 256, 3); c.fillRect(0, 54, 256, 3);
    c.fillStyle = 'rgba(255,255,255,.22)';
    for (let i = 0; i < 9; i++) c.fillRect(i * 32, 10, 2, 44);
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
    tx.offset.x = 0.125;   // ⛄ am104 #75 — 정면(+z)에 분홍·노랑·초록 색동이 오도록 살짝 회전
    _saekScarfMat = new THREE.MeshStandardMaterial({ map: tx, roughness: 0.9, metalness: 0 });
  } catch (e) { _saekScarfMat = new THREE.MeshStandardMaterial({ color: 0xe5484d, roughness: 0.9 }); }
  return _saekScarfMat;
}
export function buildSnowman(opt = {}) {
  const sp = ['deer', 'cat', 'dog', 'mouse', 'pig'].includes(opt.species) ? opt.species : 'deer';
  const s = opt.scale || 1;
  const scarfHex = opt.scarf != null ? opt.scarf : 0xc2463c;
  const M = _smRes();

  const out = new THREE.Group();
  const g = new THREE.Group();          // 눈사람 몸 전체 (배율은 여기에)
  g.scale.setScalar(s);
  out.add(g);

  const HEAD_R = 0.58;
  const HEAD_Y = SNOWMAN_HEAD_Y;
  const BODY_R = 0.45;
  const BODY_Y = 0.48;

  const put = (geo, mat, x, y, z, parent = g) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.castShadow = false;
    parent.add(m);
    return m;
  };
  const ball = (r, mat, x, y, z, sx2 = 1, sy2 = 1, sz2 = 1, seg = 20, parent = g) => {
    const m = put(C_GEO.sphere(r, seg, Math.max(10, seg - 4)), mat, x, y, z, parent);
    m.scale.set(sx2, sy2, sz2);
    return m;
  };

  // ---- 발밑 눈더미 ----
  const drift = put(
    C_GEO.sphere(0.86, 18, 10),
    ornGeoMat('snowmanDriftMat', () => new THREE.MeshStandardMaterial({ color: 0xe4effc, roughness: 0.92, metalness: 0 })),
    0, -0.035, 0
  );
  drift.scale.set(1, 0.1, 1);

  // ---- 2등신: 아담하고 통통한 몸통 + 커다란 눈 머리 ----
  const body = ball(BODY_R, M.snow, 0, BODY_Y, 0, 1.02, 0.99, 0.96, 26);
  const head = ball(HEAD_R, M.snow, 0, HEAD_Y, 0, 1.02, 0.98, 1.0, 30);
  body.name = 'snowBody';
  /* ⛄ am103 #13 — 윤승 님 "색동 저고리 → 색동 목도리로": 몸통 색동 저고리 띠는 뺀다 (기존 빨간 목도리를 알록달록 색동으로) */
  head.name = 'snowHead';

  // ---- 얼굴: 초롱초롱한 조약돌 눈 + 흰 빛 반사 ----
  const EYE_X = 0.16;
  const EYE_Y = HEAD_Y + 0.03;
  const EYE_R = 0.077;          // 조금 작고 앙증맞게
  for (const sx of [-1, 1]) {
    const eye = ball(EYE_R, M.pebble, sx * EYE_X, EYE_Y, 0.535, 1.0, 1.14, 0.72, 20);
    eye.rotation.z = sx * -0.06;
    const g1 = ball(0.0225, M.glint, sx * EYE_X - 0.0225, EYE_Y + 0.047, 0.588, 1, 1, 1, 10);
    g1.castShadow = false;
    const g2 = ball(0.0112, M.glint, sx * EYE_X + 0.024, EYE_Y - 0.022, 0.590, 1, 1, 1, 8);
    g2.castShadow = false;
  }

  // ---- 작은 까만 코 + 소곤한 미소 (아기돼지는 돼지코로 대신한다) ----
  const showMuzzle = sp !== 'pig';
  const nose = showMuzzle ? ball(0.041, M.dark, 0, HEAD_Y - 0.052, 0.576, 1.2, 0.82, 0.68, 14) : null;
  if (nose) nose.rotation.x = 0.1;
  const smile = showMuzzle ? put(
    C_GEO.torus(0.05, 0.0095, 6, 18, Math.PI - 0.5),
    M.dark, 0, HEAD_Y - 0.083, 0.552
  ) : null;
  if (smile) smile.rotation.set(-0.16, 0, Math.PI + 0.25);

  // ---- 연한 분홍 볼터치 (살짝 얹은 눈 위 물감) ----
  for (const sx of [-1, 1]) {
    const bx = sx * 0.285;
    const by = HEAD_Y - 0.088;
    const bz = Math.sqrt(Math.max(0.0001, HEAD_R * HEAD_R - bx * bx - (by - HEAD_Y) ** 2));
    const blush = put(C_GEO.circle(0.105, 20), M.blush, bx, by, bz + 0.006);
    blush.lookAt(new THREE.Vector3(bx * 2, HEAD_Y + (by - HEAD_Y) * 2, bz * 2));
    blush.castShadow = false;
    blush.renderOrder = 2;
  }

  // ---- 종별 눈 귀 / 뿔 ----
  if (sp === 'deer') {
    // 눈으로 빚은 사슴 귀 + 작은 나뭇가지 뿔 + 이마의 흰 점
    for (const sx of [-1, 1]) {
      const earG = new THREE.Group();
      earG.position.set(sx * 0.455, HEAD_Y + 0.33, 0.04);
      earG.rotation.set(-0.22, 0, sx * 0.82);
      g.add(earG);
      ball(0.26, M.snow, 0, 0, 0, 0.56, 1.42, 0.36, 18, earG);
      ball(0.175, M.pink, 0, 0.008, 0.085, 0.44, 1.24, 0.14, 14, earG);

      const antler = put(C_GEO.capsule(0.021, 0.20, 4, 8), M.antlerMat, sx * 0.175, HEAD_Y + 0.545, 0.04);
      antler.rotation.z = sx * 0.36;
      const fork = put(C_GEO.capsule(0.0145, 0.075, 4, 7), M.antlerMat, sx * 0.252, HEAD_Y + 0.605, 0.04);
      fork.rotation.z = sx * 1.02;
    }
    for (const [dx, dy, r] of [[0, 0.185, 0.028], [-0.088, 0.143, 0.021], [0.088, 0.143, 0.021]]) {
      const px = dx, py = HEAD_Y + dy;
      const pz = Math.sqrt(Math.max(0.0001, HEAD_R * HEAD_R - px * px - dy * dy));
      const dot = put(C_GEO.circle(r, 14), M.sparkle, px, py, pz + 0.005);
      dot.lookAt(new THREE.Vector3(px * 2, HEAD_Y + (py - HEAD_Y) * 2, pz * 2));
      dot.renderOrder = 2;
    }
  } else if (opt.heartEars) {
    // 왕눈사람 전용 하트 모양 귀
    const hShape = new THREE.Shape();
    hShape.moveTo(0, 0);
    hShape.bezierCurveTo(-0.04, 0.08, -0.22, 0.14, -0.22, 0.28);
    hShape.bezierCurveTo(-0.22, 0.40, -0.07, 0.43, 0, 0.33);
    hShape.bezierCurveTo(0.07, 0.43, 0.22, 0.40, 0.22, 0.28);
    hShape.bezierCurveTo(0.22, 0.14, 0.04, 0.08, 0, 0);
    const hGeo = new THREE.ExtrudeGeometry(hShape, {
      depth: 0.085, bevelEnabled: true, bevelSize: 0.016, bevelThickness: 0.016, bevelSegments: 2,
    });
    const ihShape = new THREE.Shape();
    ihShape.moveTo(0, 0.06);
    ihShape.bezierCurveTo(-0.02, 0.11, -0.13, 0.15, -0.13, 0.25);
    ihShape.bezierCurveTo(-0.13, 0.33, -0.04, 0.35, 0, 0.28);
    ihShape.bezierCurveTo(0.04, 0.35, 0.13, 0.33, 0.13, 0.25);
    ihShape.bezierCurveTo(0.13, 0.15, 0.02, 0.11, 0, 0.06);
    const ihGeo = new THREE.ExtrudeGeometry(ihShape, {
      depth: 0.022, bevelEnabled: true, bevelSize: 0.005, bevelThickness: 0.005, bevelSegments: 1,
    });
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.name = 'snowEar';   // 🎩 am103 #21 — 작은 갓을 씌우면 숨긴다
      ear.position.set(sx * 0.27, HEAD_Y + 0.36, 0.0);
      ear.rotation.z = sx * -0.28;
      ear.rotation.y = sx * 0.10;
      const outer = new THREE.Mesh(hGeo, M.snow);
      outer.position.z = -0.042;
      outer.castShadow = true;
      ear.add(outer);
      const inner = new THREE.Mesh(ihGeo, M.pink);
      inner.position.set(0, 0, 0.038);
      ear.add(inner);
      g.add(ear);
    }
  } else if (sp === 'cat') {
    // 눈으로 빚은 뾰족 고양이 귀
    const earShape = new THREE.Shape();
    earShape.moveTo(-0.165, 0);
    earShape.lineTo(-0.018, 0.40);
    earShape.quadraticCurveTo(0.0, 0.425, 0.018, 0.40);
    earShape.lineTo(0.165, 0);
    earShape.closePath();
    const earGeo = new THREE.ExtrudeGeometry(earShape, {
      depth: 0.08, bevelEnabled: true, bevelSize: 0.014, bevelThickness: 0.014, bevelSegments: 1,
    });
    const innerShape = new THREE.Shape();
    innerShape.moveTo(-0.09, 0.03);
    innerShape.lineTo(0.0, 0.27);
    innerShape.lineTo(0.09, 0.03);
    innerShape.closePath();
    const innerGeo = new THREE.ShapeGeometry(innerShape);
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.315, HEAD_Y + 0.40, -0.05);
      ear.rotation.z = sx * 0.26;
      ear.rotation.y = sx * 0.14;
      g.add(ear);
      const m = new THREE.Mesh(earGeo, M.snow);
      ear.add(m);
      const inn = new THREE.Mesh(innerGeo, M.pink);
      inn.position.z = 0.148;
      ear.add(inn);
    }
  } else if (sp === 'dog') {
    // 물방울 모양으로 축 처진 통통한 눈 귀
    const earPts = [
      [0.0, 0.055], [0.048, 0.048], [0.082, 0.012], [0.106, -0.06], [0.130, -0.15],
      [0.148, -0.24], [0.157, -0.32], [0.150, -0.40], [0.126, -0.45], [0.082, -0.49], [0.0, -0.515],
    ].map(([r, y]) => new THREE.Vector2(r, y));
    const earGeo = new THREE.LatheGeometry(earPts, 20);
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.375, HEAD_Y + 0.305, 0.18);
      ear.rotation.z = sx * 0.40;
      ear.rotation.x = -0.06;
      g.add(ear);
      const flap = new THREE.Mesh(earGeo, M.snowCool);
      flap.scale.set(1.08, 1.22, 0.52);
      ear.add(flap);
    }
  } else if (sp === 'pig') {
    // 눈으로 빚은 아기돼지 — 앞으로 살짝 접힌 넓은 눈 귀 + 동글 납작 돼지코
    for (const sx of [-1, 1]) {
      const earG = new THREE.Group();
      earG.position.set(sx * 0.40, HEAD_Y + 0.325, 0.02);
      earG.rotation.set(0, sx * -0.18, sx * 0.46);
      g.add(earG);
      ball(0.25, M.snow, 0, 0.075, 0, 0.95, 1.05, 0.30, 18, earG);
      const flap = ball(0.185, M.snowCool, 0, 0.155, 0.10, 0.92, 0.72, 0.28, 16, earG);
      flap.rotation.x = 0.85;
      ball(0.14, M.pink, 0, 0.075, 0.048, 0.85, 0.7, 0.16, 14, earG);
    }
    // 동글 납작 돼지코 + 세로 콧구멍 2개
    ball(0.155, M.snowBright, 0, HEAD_Y - 0.098, 0.525, 1.24, 0.84, 0.56, 22);
    for (const sx of [-1, 1]) {
      ball(0.026, M.dark, sx * 0.055, HEAD_Y - 0.096, 0.596, 0.75, 1.25, 0.6, 12);
    }
  } else {
    // 동글동글 크고 둥근 눈 귀
    for (const sx of [-1, 1]) {
      const ear = ball(0.295, M.snow, sx * 0.455, HEAD_Y + 0.385, -0.055, 1, 1, 0.32, 20);
      ear.rotation.y = sx * -0.12;
    }
  }

  // ---- 양옆 통통한 눈 팔 ----
  for (const sx of [-1, 1]) {
    const arm = ball(0.145, M.snow, sx * 0.43, BODY_Y + 0.12, 0.02, 0.8, 1.42, 0.74, 16);
    arm.rotation.z = sx * 0.52;
    ball(0.118, M.snow, sx * 0.555, BODY_Y - 0.075, 0.035, 1, 1, 0.94, 14);
  }

  // ---- 목도리 (⛄ am103 #13 — 알록달록 '색동 목도리' 텍스처) ----
  const scarfMat = ornGeoMat('scarfMat_saekdong_v2', () => _saekDongScarfMaterial());   // am104 #75 — v2(흰 칸 제거)
  const scarf = put(C_GEO.torus(0.44, 0.125, 10, 26), scarfMat, 0, 0.845, 0);
  scarf.rotation.x = Math.PI / 2 - 0.03;
  scarf.scale.set(1, 1, 1.06);
  const knot = ball(0.115, scarfMat, 0.235, 0.80, 0.315, 1.05, 0.95, 0.9, 14);
  const tail = put(C_GEO.box(0.165, 0.42, 0.085), scarfMat, 0.265, 0.615, 0.335);
  tail.rotation.z = 0.16;
  tail.rotation.x = -0.1;

  /* ---------- 황금 눈사람 (정각 선물찾기 당첨 버프) ----------
     눈 질감 머티리얼만 금빛으로 갈아 끼우고, 몸 둘레에 반짝이 스프라이트를 몇 개 띄운다.
     조약돌 눈·코·목도리는 그대로 두어 눈사람 실루엣이 유지된다. */
  if (opt.gold) {
    const gm = _goldSnowMats();
    const goldA = gm.goldA, goldB = gm.goldB, goldDrift = gm.goldDrift;
    out.traverse((o) => {
      if (!o.isMesh || !o.material) return;
      if (o.material === M.snow || o.material === M.snowBright) o.material = goldA;
      else if (o.material === M.snowCool) o.material = goldB;
      else if (o === drift) o.material = goldDrift;
    });

    const sparkTex = goldSparkTex();
    const sparks = [];
    const spots = [
      [0.42, 1.02, 0.34], [-0.44, 0.86, 0.22], [0.38, 1.52, 0.16],
      [-0.34, 1.44, -0.24], [0.12, 1.82, 0.30], [-0.16, 0.55, -0.40], [0.30, 0.34, -0.36],
    ];
    for (const [sx2, sy2, sz2] of spots) {
      const spr = new THREE.Sprite(new THREE.SpriteMaterial({
        map: sparkTex, color: 0xfff2c8, transparent: true, opacity: 0.85,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      spr.position.set(sx2, sy2, sz2);
      const sc = 0.16 + Math.random() * 0.12;
      spr.scale.set(sc, sc, 1);
      g.add(spr);
      sparks.push({ spr, base: sc, phase: Math.random() * Math.PI * 2 });
    }
    out.userData.goldSparkles = sparks;
  }

  out.userData.snowman = { species: sp, headY: HEAD_Y, scale: s, gold: !!opt.gold };
  void knot;
  return out;
}

/* ------------------------------------------------------------------ 눈오리 (snow duck)
   눈송이를 모으지 않고 빈 눈밭을 톡 누르면 뿅 하고 앉는 작은 눈오리.
   동글 몸통 + 동글 머리 + 앙증맞은 주황 부리 · 꼬리 · 콕콕 까만 눈. */
export const SNOWDUCK_MAX = 24;

/* ============================================================ ❄️ ➜ 💗 눈하트 (2026-12-14)
   윤승 님 — "19-22일 이벤트기간동안에는 눈오리가 하트로 나오게할까" / "핑크랑 흰색 다양하게"
   빈 눈밭을 톡 누를 때 눈오리 대신 뿅 나오는 3D 입체 눈하트.
   색은 파스텔 핑크 · 진핑크 · 하얀색 세 가지이고(황금 버프면 금빛 하트),
   모양은 똑같이 둥글둥글한 하트라 어느 화면에서나 같은 것으로 보인다. */
const HEART_TONES = {
  heart_pink: { color: 0xffc3da, emissive: 0x8a3a5c, ei: 0.20, rough: 0.62 },
  heart_rose: { color: 0xef6f9e, emissive: 0x7a1f45, ei: 0.24, rough: 0.55 },
  heart_white: { color: 0xfdf7ff, emissive: 0x6a5f86, ei: 0.16, rough: 0.70 },
};
const _heartGeoCache = (() => {
  let cache = null;
  return () => {
    if (cache) return cache;
    const sh = new THREE.Shape();
    /* 눈오리집게로 바닥에 콩 찍어 놓은 크기 · 도톰한 둥글 하트 */
    sh.moveTo(0, 0.16);
    sh.bezierCurveTo(0.02, 0.28, 0.12, 0.36, 0.23, 0.36);
    sh.bezierCurveTo(0.42, 0.36, 0.46, 0.17, 0.46, 0.08);
    sh.bezierCurveTo(0.46, -0.10, 0.27, -0.26, 0, -0.44);
    sh.bezierCurveTo(-0.27, -0.26, -0.46, -0.10, -0.46, 0.08);
    sh.bezierCurveTo(-0.46, 0.17, -0.42, 0.36, -0.23, 0.36);
    sh.bezierCurveTo(-0.12, 0.36, -0.02, 0.28, 0, 0.16);
    cache = new THREE.ExtrudeGeometry(sh, {
      depth: 0.14, bevelEnabled: true, bevelSize: 0.075, bevelThickness: 0.075, bevelSegments: 3, curveSegments: 16,
    });
    cache.center();
    return cache;
  };
})();

export function buildSnowHeart(opt = {}) {
  const M = _smRes();
  const s = opt.scale || 1;
  const out = new THREE.Group();
  const g = new THREE.Group();
  g.scale.setScalar(s);
  out.add(g);

  /* 2026-12-14 윤승 님 — "하트 눈오리는 좀 더 눈처럼 생기게 더 작게 / 그냥 눈오리에 모양만 하트느낌으로"
     눈오리(buildSnowDuck)와 같은 보송한 하얀 눈 질감(M.snow) + 눈오리 크기(0.52)로 줄여 바닥에 눕힌다 */
  const gm = opt.gold ? _goldSnowMats() : null;
  const mat = gm ? gm.goldA : M.snow;
  const heart = new THREE.Mesh(_heartGeoCache(), mat);
  heart.scale.set(0.52, 0.52, 0.52);
  heart.rotation.x = -Math.PI / 2;
  heart.position.y = 0.088;
  heart.castShadow = false;
  g.add(heart);

  /* 발밑 눈더미 — 눈오리와 같은 아담한 발밑 눈 */
  const drift = new THREE.Mesh(C_GEO.sphere(0.24, 14, 8), gm ? gm.goldDrift : M.snowCool);
  drift.scale.set(1.0, 0.10, 1.0);
  drift.position.y = 0.004;
  g.add(drift);

  out.userData.heart = true;
  return out;
}

export function buildSnowDuck(opt = {}) {
  const M = _smRes();
  const out = new THREE.Group();
  const g = new THREE.Group();
  const s = opt.scale || 1;
  g.scale.setScalar(s);
  out.add(g);

  const put = (geo, mat, x, y, z, parent = g) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.castShadow = false;
    parent.add(m);
    return m;
  };
  const ball = (r, mat, x, y, z, sx2 = 1, sy2 = 1, sz2 = 1, seg = 18) => {
    const m = put(C_GEO.sphere(r, seg, Math.max(10, seg - 4)), mat, x, y, z);
    m.scale.set(sx2, sy2, sz2);
    return m;
  };

  // 발밑 눈더미 (아주 납작하게)
  const drift = put(C_GEO.sphere(0.27, 14, 8), M.snowCool, 0, -0.005, -0.02);
  drift.scale.set(1, 0.11, 1.08);

  // 동글 몸통 — 뒤로 길게, 엉덩이가 살짝 솟은 오리 몸
  const body = ball(0.235, M.snow, 0, 0.195, -0.03, 1.0, 0.84, 1.3, 22);
  body.rotation.x = -0.06;
  // 동글 머리
  ball(0.158, M.snow, 0, 0.415, 0.145, 1.0, 0.98, 1.0, 20);

  // 꼬리 — 뒤로 총총 솟은 오리 꼬리 (끝은 동글)
  const tail = put(C_GEO.cone(0.098, 0.19, 12), M.snow, 0, 0.305, -0.315);
  tail.rotation.x = -1.0;
  tail.scale.set(1, 1, 0.74);
  ball(0.026, M.snow, 0, 0.355, -0.393, 1, 1, 1, 10);

  // 날개 — 몸에 살짝 얹힌 동그란 눈 뭉치
  for (const sx of [-1, 1]) {
    const wing = ball(0.10, M.snowCool, sx * 0.17, 0.19, -0.02, 0.46, 0.74, 0.92, 14);
    wing.rotation.z = sx * 0.2;
  }

  // 부리 — 앙증맞은 주황
  const beak = put(C_GEO.sphere(0.066, 14, 10), M.beak, 0, 0.398, 0.268);
  beak.scale.set(1.02, 0.58, 1.3);
  beak.rotation.x = 0.1;

  // 콕콕 까만 눈
  for (const sx of [-1, 1]) {
    ball(0.028, M.pebble, sx * 0.075, 0.458, 0.262, 1, 1.05, 0.85, 10);
    ball(0.010, M.glint, sx * 0.075 + 0.008, 0.470, 0.283, 1, 1, 1, 6);
  }

  /* ---------- 황금 눈오리 (정각 선물찾기 당첨 버프) ----------
     황금 눈사람과 같은 금빛 메탈릭 머티리얼로 눈 질감만 갈아 끼우고(부리·까만 눈은 그대로),
     몸 둘레에 작은 반짝이 스프라이트를 몇 개 띄운다. */
  if (opt.gold) {
    const gm = _goldSnowMats();
    out.traverse((o) => {
      if (!o.isMesh || !o.material) return;
      if (o.material === M.snow) o.material = gm.goldA;
      else if (o.material === M.snowCool) o.material = gm.goldB;
      else if (o === drift) o.material = gm.goldDrift;
    });
    const sparkTex = goldSparkTex();
    const sparks = [];
    const spots = [
      [0.20, 0.30, 0.14], [-0.22, 0.24, -0.06], [0.06, 0.52, -0.02],
      [-0.16, 0.46, 0.16], [0.24, 0.10, -0.16], [-0.10, 0.14, 0.22],
    ];
    for (const [sx2, sy2, sz2] of spots) {
      const spr = new THREE.Sprite(new THREE.SpriteMaterial({
        map: sparkTex, color: 0xfff2c8, transparent: true, opacity: 0.85,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      spr.position.set(sx2, sy2, sz2);
      const sc = 0.075 + Math.random() * 0.05;
      spr.scale.set(sc, sc, 1);
      g.add(spr);
      sparks.push({ spr, base: sc, phase: Math.random() * Math.PI * 2 });
    }
    out.userData.goldSparkles = sparks;
  }

  out.userData.snowduck = true;
  out.userData.duckGold = !!opt.gold;
  return out;
}

/* --------------------------------------------------------------- 월드 */
export function buildWorld(scene, renderer, opts = {}) {
  /* ⛸️ 스케이트장을 만들지 — 관리자 모드이거나 본섭 공개(SKATE_PUBLIC → opts.skatePublic)일 때.
     2026-12-16 본섭 공개: 이 값 하나로 빙판·얼음길 생성과 북쪽 숲 전나무 이동이 함께 움직인다. */
  const SKATE_BUILD = !!(opts.admin || opts.skatePublic);
  const world = {
    interactives: {},
    snowmen: [],
    ducks: [],
    giftBoxes: [],
    giftBoxesHidden: false,
    colliders: [],
    fireLight: null,
    cabinLight: null,
    update: () => {},
    setMusicPlaying: () => {},
  };

  const woodTex = woodTexture();
  const plankTex = plankTexture();
  const signTex = signTexture('트리 편지함', 'tap · 오너먼트 메모');
  const stoneTex = stoneTexture();
  const glowTex = glowTexture();
  const flakeTex = flakeTexture();
  const smokeTex = smokeTexture();
  const snowTex = snowTexture();
  const auroraTex = auroraTexture();
  const flameTex = flameTexture();

  const matFir = new THREE.MeshStandardMaterial({ color: 0x24503f, roughness: 0.92, flatShading: true });
  const matFirDark = new THREE.MeshStandardMaterial({ color: 0x153229, roughness: 0.95, flatShading: true });
  /* 2026-12-18 윤승 님 "아직도 하늘검정색이 보임" — 생일·한음시의 밝은 연보라 하늘에서는
     숲 전나무(matFir #24503f)와 바깥 숲 테두리 전나무(matFirDark #153229)가 하늘에 뚫린
     검은 삼각형처럼 보였다. 하늘을 파스텔로 물들일 때는 나무도 같은 계열의 파스텔
     페리윙클·라벤더로 함께 물들이고, 일반 하늘에서는 원래 짙은 초록으로 되돌린다. */
  const FIR_BASE = { fir: '#24503f', firDark: '#153229' };
  const FIR_PASTEL = { fir: '#5f86a8', firDark: '#8f86c4' };
  const matSnow = new THREE.MeshStandardMaterial({ color: 0xf1f7ff, roughness: 0.88, flatShading: true });
  const matSnowFlat = new THREE.MeshStandardMaterial({ color: 0xeaf2ff, roughness: 0.95 });
  const matWood = new THREE.MeshStandardMaterial({ map: woodTex, color: 0xfff1e0, roughness: 0.85 });
  const matWoodDark = new THREE.MeshStandardMaterial({ map: plankTex, color: 0xe8d0b8, roughness: 0.86 });
  const matLog = new THREE.MeshStandardMaterial({ color: 0x6d4728, roughness: 0.88 });
  const matStoneTex = new THREE.MeshStandardMaterial({ map: stoneTex, color: 0xb5b2ae, roughness: 0.95 });

  /* ---------------------------------------------------- 하늘 (실시간 낮/밤) */
  const skyCanvas = makeCanvas(4, 256);
  const skyTex = tex(skyCanvas);
  skyTex.wrapS = THREE.ClampToEdgeWrapping;
  scene.add(new THREE.Mesh(
    new THREE.SphereGeometry(400, 24, 16),
    new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, depthWrite: false, fog: false })
  ));

  // 별
  let starsMat = null;
  {
    const N = 300, pos = new Float32Array(N * 3), col = new Float32Array(N * 3);
    const R = mulberry32(99);
    for (let i = 0; i < N; i++) {
      const th = R() * Math.PI * 2;
      const ph = Math.acos(0.02 + R() * 0.98);
      const r = 240;
      pos[i * 3] = Math.sin(ph) * Math.cos(th) * r;
      pos[i * 3 + 1] = Math.cos(ph) * r;
      pos[i * 3 + 2] = Math.sin(ph) * Math.sin(th) * r;
      const b = 0.55 + R() * 0.45;
      col[i * 3] = b; col[i * 3 + 1] = b * 0.98; col[i * 3 + 2] = b;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    starsMat = new THREE.PointsMaterial({
      size: 1.7, sizeAttenuation: false, vertexColors: true,
      transparent: true, opacity: 0.9, depthWrite: false, fog: false,
      map: flakeTex, blending: THREE.AdditiveBlending,
    });
    scene.add(new THREE.Points(g, starsMat));
  }

  // 달
  let moonHalo = null, moonDisc = null;
  /* 2026-12-18 — 먼 산 재질. 생일·한음시 하늘(밝은 연보라)과 한낮 하늘에서는
     짙은 남색(#18263f) 산이 검은 다각형처럼 보여 하늘에 구멍이 난 것같았다 →
     하늘 밝기에 맞춰 파스텔 라벤더·연하늘빛으로 함께 물들인다. */
  let mMountMat = null, mMountSnowMat = null;
  {
    const dir = new THREE.Vector3(0.46, 0.6, -0.66).normalize();
    const p = dir.clone().multiplyScalar(230);
    moonHalo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xfff3cf, transparent: true, opacity: 0.55,
      blending: THREE.AdditiveBlending, depthWrite: false, fog: false,
    }));
    moonHalo.scale.set(78, 78, 1); moonHalo.position.copy(p);
    scene.add(moonHalo);
    moonDisc = new THREE.Mesh(
      new THREE.CircleGeometry(7.5, 32),
      new THREE.MeshBasicMaterial({ color: 0xfdf6e0, transparent: true, opacity: 1.0, fog: false })
    );
    moonDisc.position.copy(p); moonDisc.lookAt(0, 0, 0);
    scene.add(moonDisc);
  }

  // 오로라
  {
    const m = new THREE.MeshBasicMaterial({
      map: auroraTex, transparent: true, opacity: 0.32, depthWrite: false,
      blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    });
    const a = new THREE.Mesh(new THREE.PlaneGeometry(200, 48), m);
    a.position.set(-14, 50, -142);
    a.rotation.z = -0.04;
    scene.add(a);
    world.aurora = a;
  }
  /* am7 — 정각 1분(핑크빛 하늘) 전용 오로라 띠: 연핑크·라벤더·민트·시안이 은은하게 번진다 */
  {
    const pm = new THREE.MeshBasicMaterial({
      map: auroraPinkTexture(), transparent: true, opacity: 0, depthWrite: false,
      blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false, color: 0xffffff,
    });
    const pa = new THREE.Mesh(new THREE.PlaneGeometry(240, 74), pm);
    pa.position.set(-8, 55, -139);
    pa.rotation.z = 0.025;
    pa.visible = false;
    pa.name = 'pinkAurora';
    scene.add(pa);
    world.pinkAurora = pa;
  }

  // 먼 산
  /* 2026-12-16 pm6 — 콘서트장 바깥 일주 순환길이 동쪽 93m 까지 나가므로 먼 산을 96~130m →
     130~176m 로 더 바깥으로 밀어냈다(길·눈밭을 산이 덮지 않게). */
  {
    const R = mulberry32(404);
    const N = 12;
    const geoCone = new THREE.ConeGeometry(1, 1, 7);
    const geoCap = new THREE.ConeGeometry(1, 1, 7);
    mMountMat = new THREE.MeshStandardMaterial({ color: 0x18263f, roughness: 1, flatShading: true });
    mMountSnowMat = new THREE.MeshStandardMaterial({ color: 0xcddcf2, roughness: 1, flatShading: true });
    const mts = new THREE.InstancedMesh(geoCone, mMountMat, N);
    const caps = new THREE.InstancedMesh(geoCap, mMountSnowMat, N);
    const d = new THREE.Object3D();
    for (let i = 0; i < N; i++) {
      const a = (i / N) * Math.PI * 2 + R() * 0.24;
      const r = 130 + R() * 46;
      const h = 16 + R() * 22;
      const w = 20 + R() * 18;
      d.position.set(Math.cos(a) * r, h / 2 - 8, Math.sin(a) * r);
      d.scale.set(w, h, w);
      d.rotation.set(0, R() * 3, 0);
      d.updateMatrix(); mts.setMatrixAt(i, d.matrix);
      d.position.y = h - 8 - h * 0.14;
      d.scale.set(w * 0.42, h * 0.3, w * 0.42);
      d.updateMatrix(); caps.setMatrixAt(i, d.matrix);
    }
    mts.frustumCulled = false; caps.frustumCulled = false;
    scene.add(mts, caps);
  }

  // 먼 숲 테두리
  /* 2026-12-16 pm6 — 바깥 전나무 테두리를 68~80m → 100~116m 로 밀어내고(설원·이동 경계 92m 바깥),
     콘서트장 바깥 일주 순환길(중심 61,27 · 바깥 37m)이 숲에 가로막히지 않게 그 둘레는 비운다.
     2026-12-17 — 이 테두리 전나무 좌표를 숲 장식(배경 소나무 별) 쪽에서도 쓰려고 밖으로 넘긴다. */
  world.rimFirPts = [];
  {
    const R = mulberry32(77);
    const N = 30;
    const geo = new THREE.ConeGeometry(1, 1, 6);
    const im = new THREE.InstancedMesh(geo, matFirDark, N);
    const imSnow = new THREE.InstancedMesh(geo, matSnow, N);
    const d = new THREE.Object3D();
    for (let i = 0; i < N; i++) {
      let a = (i / N) * Math.PI * 2 + R() * 0.1;
      let r = 100 + R() * 16;
      let x = Math.cos(a) * r, z = Math.sin(a) * r - 4;
      /* 콘서트장(61,27) 자리와 그 바깥 일주 순환길(반경 38m)에는 큰 전나무가 서지 않게 반대편으로 넘긴다 */
      if (Math.hypot(x - 61, z - 27) < 52) {
        a += Math.PI;
        x = Math.cos(a) * r; z = Math.sin(a) * r - 4;
      }
      const h = 9 + R() * 9;
      const y = groundHeight(x, z);
      d.position.set(x, y + h / 2 - 0.4, z);
      d.scale.set(h * 0.34, h, h * 0.34);
      d.updateMatrix(); im.setMatrixAt(i, d.matrix);
      world.rimFirPts.push({ x, z, y, h });
      d.position.y = y + h * 0.78;
      d.scale.set(h * 0.20, h * 0.36, h * 0.20);
      d.updateMatrix(); imSnow.setMatrixAt(i, d.matrix);
    }
    im.frustumCulled = false; imSnow.frustumCulled = false;
    scene.add(im, imSnow);
  }

  /* ---------------------------------------------------- 눈밭 */
  /* 2026-12-16 pm6 — 170m(±85) → 250m(±125). 콘서트장 바깥 일주 순환길 동쪽 끝(x≈93)과
     넓어진 이동 경계(92m)까지 눈 바닥이 끊기지 않게 지면 메시도 함께 키웠다. */
  {
    const g = new THREE.PlaneGeometry(250, 250, 88, 88);
    g.rotateX(-Math.PI / 2);
    const pos = g.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const R = mulberry32(13);
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      const y = groundHeight(x, z);
      pos.setY(i, y);
      const v = 0.93 + R() * 0.05 + clamp(y, 0, 7) * 0.004;
      colors[i * 3] = v * 0.965;
      colors[i * 3 + 1] = v * 0.985;
      colors[i * 3 + 2] = v;
    }
    g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({
      color: 0xdbe8fb, map: snowTex, vertexColors: true, roughness: 0.93, metalness: 0,
    }));
    mesh.receiveShadow = true;
    scene.add(mesh);
    world.snowField = mesh;

    const far = new THREE.Mesh(
      new THREE.CircleGeometry(270, 48),
      new THREE.MeshStandardMaterial({ color: 0xc9d9f0, roughness: 1 })
    );
    far.rotation.x = -Math.PI / 2;
    far.position.y = -1.4;
    scene.add(far);
  }

  // 눈 반짝이
  {
    const N = 220, pos = new Float32Array(N * 3);
    const R = mulberry32(55);
    for (let i = 0; i < N; i++) {
      const a = R() * Math.PI * 2, r = Math.sqrt(R()) * 44;
      const x = Math.cos(a) * r, z = Math.sin(a) * r - 4;
      pos[i * 3] = x; pos[i * 3 + 1] = groundHeight(x, z) + 0.06; pos[i * 3 + 2] = z;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const m = new THREE.PointsMaterial({
      size: 0.075, map: flakeTex, transparent: true, opacity: 0.75,
      depthWrite: false, blending: THREE.AdditiveBlending, color: 0xdbeaff,
    });
    scene.add(new THREE.Points(g, m));
  }

  /* ---------------------------------------------------- 빛 */
  const hemi = new THREE.HemisphereLight(0x8fb0e0, 0xd6e6f6, 0.72);
  scene.add(hemi);
  const moonLight = new THREE.DirectionalLight(0xd2e4ff, 1.18);
  moonLight.position.set(26, 40, 20);
  moonLight.castShadow = true;
  moonLight.shadow.mapSize.set(1024, 1024);
  moonLight.shadow.camera.left = -36;
  moonLight.shadow.camera.right = 36;
  moonLight.shadow.camera.top = 36;
  moonLight.shadow.camera.bottom = -36;
  moonLight.shadow.camera.near = 1;
  moonLight.shadow.camera.far = 130;
  moonLight.shadow.bias = -0.0006;
  moonLight.shadow.normalBias = 0.03;
  scene.add(moonLight);
  scene.add(moonLight.target);
  moonLight.target.position.set(0, 0, -4);

  /* ---------------------------------------------------- 실시간 시간대별 하늘/조명 */
  const SKY_KEYS = [
    // [시각(0~24), top, mid1, mid2, hor1, hor2, bot, fogColor, fogDensity, hemiTop, hemiBot, hemiInt, dirColor, dirInt, nightFactor]
    /* 2026-12-16 저녁 윤승 님 "왜케 어두워진 거 같지 / 연말장식으로 좀 더 밝게" —
       밤 키프레임(하늘·안개)을 한 단계 환하게 올렸다. 아래 updateSkyByTime 에서 노출·반구광을
       밤에만 조금 더 더한다(한음시·생일 하늘은 그대로).
       2026-12-17 pm5 윤승 님 "밤하늘도 기본적으로 좀만 더 밝혀줘" — 밤 키프레임을 한 단계 더
       (하늘 위쪽·중간·지평선·안개 모두 약 1.15~1.2배, 안개 밀도는 0.0084→0.0080 으로 살짝 옅게). */
    /* am51 #16 — 윤승 님 "광장 밖에 너무 어두운 것 같아": 밤 키프레임 반구광·달빛 소폭 상향 (1.30→1.40 · 1.72→1.88) · 안개 0.0030→0.0027 */
    /* am53 #1 — 윤승 님 "광장너무밝음" / "원래톤도다는 살짝 높게만": am51 상향을 되돌려 원래 톤보다 살짝만 높게
       (반구광 1.40→1.33 · 달빛 1.88→1.78 · 안개 0.0027→0.0029 · 원래 am51 이전 = 1.30/1.72/0.0030) */
    [0.0,  '#14243f', '#21355c', '#365379', '#527698', '#6d8daf', '#42597a', '#2e4a6c', 0.0029, '#c0d6f6', '#ebf4ff', 1.33, '#e8f2ff', 1.78, 1.0],
    [5.5,  '#14243f', '#21355c', '#365379', '#527698', '#6d8daf', '#42597a', '#2e4a6c', 0.0029, '#c0d6f6', '#ebf4ff', 1.33, '#e8f2ff', 1.78, 1.0],
    [7.0,  '#4c78b8', '#7ba7dc', '#b4d1f0', '#ebc8cf', '#f7dcd2', '#dbe6f5', '#c8d6eb', 0.0031, '#d9e8ff', '#eef4fc', 1.12, '#ffe6cc', 1.48, 0.18],
    [9.0,  '#4a8fe7', '#73b8f6', '#a8d8ff', '#d6eeff', '#eaf6ff', '#d9ecfb', '#cde3f7', 0.0026, '#e8f4ff', '#f5f9ff', 1.38, '#fff7e8', 1.75, 0.0],
    [15.8, '#4a8fe7', '#73b8f6', '#a8d8ff', '#d6eeff', '#eaf6ff', '#d9ecfb', '#cde3f7', 0.0026, '#e8f4ff', '#f5f9ff', 1.38, '#fff7e8', 1.72, 0.0],
    [17.3, '#1f3266', '#564d8c', '#a86588', '#df8078', '#f5b084', '#856585', '#7d5f7d', 0.0033, '#e3b2bd', '#e4d5e3', 1.05, '#ffbe8a', 1.36, 0.35],
    [18.8, '#14243f', '#21355c', '#365379', '#527698', '#6d8daf', '#42597a', '#2e4a6c', 0.0029, '#c0d6f6', '#ebf4ff', 1.33, '#e8f2ff', 1.78, 1.0],
    [24.0, '#14243f', '#21355c', '#365379', '#527698', '#6d8daf', '#42597a', '#2e4a6c', 0.0029, '#c0d6f6', '#ebf4ff', 1.33, '#e8f2ff', 1.78, 1.0],
  ];
  const _cA = new THREE.Color(), _cB = new THREE.Color();
  const lerpHex = (a, b, t) => '#' + _cA.set(a).lerp(_cB.set(b), t).getHexString();
  let lastSkyMinute = -1;
  let haneumSiSky = false;
  let bdaySkyOn = false;
  let bdaySnowHeavy = false;
  /* 🎆 2026-12-24 am5 — 정각 1분(매시 :00) 핑크빛 하늘.
     윤승 님 "훨씬 더 드라마틱하게 하늘색도 핑크색으로 핑크빛으로 좀 물들고"
     · pinkSkyLevel 0~1 을 main.js(정각 1분 이벤트)가 프레임마다 올리고 내린다.
     · 1 이면 시간대와 무관하게(낮·밤 모두) 하늘이 핑크빛으로 물든다.
     · 0 으로 돌아가면 원래 시간대별 하늘(SKY_KEYS — 밤 #14243f 등) 그대로 복귀한다.
     🎀 2026-12-24 am6 — 윤승 님 "핑크빛 하늘은 조금 더 연해도 될 것 같아. 원래 보랏빛 하늘이랑
     비슷한 톤에서 비슷한 밝기에서 약간 핑크만 톤이 바뀐 정도?"
     · am5 의 새된 장밋빛(#c8417e·#ff6d9c·#ffb0c4, 채도 100% + 조명 1.16배)을 걷어내고,
       pm19 이전 보랏빛 밤하늘(#2b2259 → #cfc3f2, 밤 반구광 1.50·달빛 1.55·노출 1.15)과
       같은 명도 곡선(상대 휘도 0.03 → 0.60)을 유지한 채 색상만 보라(≈250°) → 더스티 로즈(≈315~341°)로
       살짝 돌린 저채도 핑크로 바꿨다. 조명·노출은 밤 기준에서 조금 낮춰(아래 pv 배율) 옛 보랏빛 밤과
       비슷한 밝기로 맞춘다. */
  let pinkSkyLevel = 0;
  const PINK_SKY = {
    top: '#4d2343', mid1: '#713859', mid2: '#955073', hor1: '#b6728e', hor2: '#d199ae', bot: '#e7c1cd',
    fog: '#93637f', hemiTop: '#ecd0e0', hemiBot: '#e6c3d6', dir: '#fbe6f0',
    aurora: '#e9b0cc', mount: '#8e5972', mountSnow: '#dcb8c9',
  };
  world.pinkSky = () => pinkSkyLevel;
  /* 🌅 2026-12-24 am13 — 정각 1분 'It's Christmas' 조명 세기 80%.
     v(0~1)는 main.js xmasHourTick 이 보내는 값으로, 최대가 이미 XMAS_HOUR_PINK_MAX = 0.80 이다.
     아래 updateSkyByTime 의 하늘 그라데이션·안개·반구광·달빛·노출·오로라 와 pinkAurora opacity(0.70*pv / pv*(0.58+…))는
     모두 이 pinkSkyLevel(pv)에 정비례하므로 — 최대 세기는 기존(1.0) 대비 정확히 ×0.80 이 된다. */
  world.setPinkSky = (v) => {
    const nv = Math.max(0, Math.min(1, Number(v) || 0));
    if (Math.abs(nv - pinkSkyLevel) < 0.0004) return;
    pinkSkyLevel = nv;
    lastSkyMinute = -1;
    updateSkyByTime(true);
  };
  /* 2026-12-19 — 하늘 밝기(밤 정도) 0=한낮 ~ 1=한밤. 촛불 광원·글로우 세기를 낮에는 줄이고
     밤에는 은은하게 살리기 위해 updateSkyByTime 이 매번 갱신한다. */
  let skyNightLevel = 1;
  function updateSkyByTime(force) {
    const now = new Date();
    const minKey = now.getHours() * 60 + now.getMinutes();
    if (!force && minKey === lastSkyMinute) return;
    /* 💜 2026-12-25 am19 — 한음시(00:21 · 12:21) 보랏빛 하늘 복원 (윤승 님 "엉 복원").
       pm19 에서 제거했던 '한음시 전용 보랏빛·연보라 파스텔 하늘' 분기를 되살렸다.
       · 한음시(setHaneumSiSky)에만 적용 — 생일 모드(bdaySkyOn)는 pm19 그대로 시간대별 원래 하늘 유지.
       · 별똥별·메테오 연출은 popup 쪽에서 그대로 돌아간다.
       · 밤에는 옛 보랏빛 밤하늘(#2b2259 → #cfc3f2 · 반구광 1.50 · 달빛 1.55 · 노출 1.15), 낮에는 연보라 파스텔. */
    if (haneumSiSky) {
      const hr = minKey / 60;
      const isDay = (hr >= 6.8 && hr <= 17.5);
      /* 밤에는 밤으로 느껴지게 skyNightLevel 을 밤 1.0 으로 두어 촛불 광원·글로우가 은은하게 살아나게 한다 */
      skyNightLevel = isDay ? 0.0 : 1.0;
      try { world.skyNightLevel = skyNightLevel; } catch (e) {}
      const g = skyCanvas.getContext('2d');
      const gr = g.createLinearGradient(0, 0, 0, 256);
      if (isDay) {
        /* 2026-12-15 윤승 님 — "보랏빛 하늘인데 밝기는 평소처럼 낮에는 밝게" / 12-18 "좀 더 밝고 옅게" */
        gr.addColorStop(0.0,  '#8f80d6');
        gr.addColorStop(0.28, '#a696e4');
        gr.addColorStop(0.52, '#c0b2ef');
        gr.addColorStop(0.72, '#d9cff6');
        gr.addColorStop(1.0,  '#f1eaff');
        g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
        skyTex.needsUpdate = true;
        if (scene.fog) { scene.fog.color.set('#d2c6ee'); scene.fog.density = 0.0022; }
        hemi.color.set('#fbf6ff');
        hemi.groundColor.set('#d6c9f0');
        hemi.intensity = 1.62;
        moonLight.color.set('#fff6fc');
        moonLight.intensity = 1.92;
        if (renderer) renderer.toneMappingExposure = 1.20;
        if (starsMat) starsMat.opacity = 0.30;
        if (world.aurora) { world.aurora.material.opacity = 0; world.aurora.visible = false; }
        if (world.pinkAurora) world.pinkAurora.visible = false;
        if (moonHalo) moonHalo.material.opacity = 0.35;
        if (moonDisc) moonDisc.material.opacity = 0.78;
        if (mMountMat) mMountMat.color.set('#a99ee2');
        if (mMountSnowMat) mMountSnowMat.color.set('#efe9ff');
      } else {
        gr.addColorStop(0.0,  '#2b2259');
        gr.addColorStop(0.34, '#44387d');
        gr.addColorStop(0.52, '#6354a3');
        gr.addColorStop(0.62, '#8575c2');
        gr.addColorStop(0.72, '#aa9be0');
        gr.addColorStop(1.0,  '#cfc3f2');
        g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
        skyTex.needsUpdate = true;
        if (scene.fog) { scene.fog.color.set('#7567ab'); scene.fog.density = 0.0026; }
        hemi.color.set('#d9ccff');
        hemi.groundColor.set('#cbbcf5');
        hemi.intensity = 1.50;
        moonLight.color.set('#f5e8ff');
        moonLight.intensity = 1.55;
        if (renderer) renderer.toneMappingExposure = 1.15;
        if (starsMat) starsMat.opacity = 0.75;
        if (world.aurora) world.aurora.material.opacity = 0.35;
        if (world.pinkAurora) world.pinkAurora.visible = false;
        if (moonHalo) moonHalo.material.opacity = 0.55;
        if (moonDisc) moonDisc.material.opacity = 0.92;
        if (mMountMat) mMountMat.color.set('#6c5fa6');
        if (mMountSnowMat) mMountSnowMat.color.set('#c4b8eb');
      }
      /* 파스텔 하늘에서는 전나무들도 파스텔로 — 검은 나무 실루엣이 하늘에 뜨지 않게 */
      if (matFir) matFir.color.set(FIR_PASTEL.fir);
      if (matFirDark) matFirDark.color.set(FIR_PASTEL.firDark);
      lastSkyMinute = minKey;
      return;
    }
    /* 🚫💜 2026-12-24 pm19 — 윤승 님 "[#137916/#137927] 보랏빛 하늘 원래대로 / 원래 보랏빛 아니었으니까"
       생일 모드(bdaySkyOn)의 보랏빛·연보라 파스텔 하늘 분기는 없앴다 — 시간대별 하늘(SKY_KEYS)로 되돌린다.
       (한음시 보랏빛 하늘은 am19 에서 위 분기로 복원 — 생일 모드는 원래 하늘 유지) */
    const hr = minKey / 60;
    let k0 = SKY_KEYS[0], k1 = SKY_KEYS[SKY_KEYS.length - 1];
    for (let i = 0; i < SKY_KEYS.length - 1; i++) {
      if (hr >= SKY_KEYS[i][0] && hr <= SKY_KEYS[i + 1][0]) {
        k0 = SKY_KEYS[i]; k1 = SKY_KEYS[i + 1]; break;
      }
    }
    const span = Math.max(0.001, k1[0] - k0[0]);
    const rawT = clamp((hr - k0[0]) / span, 0, 1);
    const u = rawT * rawT * (3 - 2 * rawT);

    /* 2026-12-24 am5 — 정각 1분 핑크빛: 시간대 기본색 → PINK_SKY 로 pinkSkyLevel 만큼 섞는다 */
    const pv = pinkSkyLevel;
    const pick = (base, pinkHex) => (pv > 0.0004 ? ('#' + _cA.set(base).lerp(_cB.set(pinkHex), pv).getHexString()) : base);
    const g = skyCanvas.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0.0,  pick(lerpHex(k0[1], k1[1], u), PINK_SKY.top));
    gr.addColorStop(0.34, pick(lerpHex(k0[2], k1[2], u), PINK_SKY.mid1));
    gr.addColorStop(0.52, pick(lerpHex(k0[3], k1[3], u), PINK_SKY.mid2));
    gr.addColorStop(0.62, pick(lerpHex(k0[4], k1[4], u), PINK_SKY.hor1));
    gr.addColorStop(0.72, pick(lerpHex(k0[5], k1[5], u), PINK_SKY.hor2));
    gr.addColorStop(1.0,  pick(lerpHex(k0[6], k1[6], u), PINK_SKY.bot));
    g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
    skyTex.needsUpdate = true;

    if (scene.fog) {
      lastSkyMinute = minKey;
      scene.fog.color.set(pick(lerpHex(k0[7], k1[7], u), PINK_SKY.fog));
      /* am6 — 핑크빛 동안은 안개를 더 짙게 하지 않는다(옛 보랏빛 밤 0.0026 ≈ 밤 0.0030×0.87) */
      scene.fog.density = lerp(k0[8], k1[8], u) * (1 - 0.13 * pv);
    }
    hemi.color.set(pick(lerpHex(k0[9], k1[9], u), PINK_SKY.hemiTop));
    hemi.groundColor.set(pick(lerpHex(k0[10], k1[10], u), PINK_SKY.hemiBot));
    /* am6 — am5 는 핑크빛에 조명을 1.16배로 올려 더 밝았다. 이제는 밤 기준에서 살짝 낮춰(옛 보랏빛 밤 수준) */
    hemi.intensity = Math.max(0.95, lerp(k0[11], k1[11], u) * 1.18) * (1 - 0.12 * pv);
    moonLight.color.set(pick(lerpHex(k0[12], k1[12], u), PINK_SKY.dir));
    moonLight.intensity = Math.max(1.05, lerp(k0[13], k1[13], u) * 1.15) * (1 - 0.20 * pv);

    const night = lerp(k0[14], k1[14], u);
    skyNightLevel = night;
    try { world.skyNightLevel = skyNightLevel; } catch (e) {}   // am102 #4 — 1층 오두막 노출 계산용
    /* 2026-12-16 저녁 — "저녁에도 너무 어둡다" : 밤에만 노출·반구광을 조금 더 올려
       눈밭과 광장이 푸른빛 속에서도 환하게 읽히게 한다(낮·한음시·생일 하늘은 그대로). */
    if (night > 0.001) {
      /* pm5 — 밤 기본 노출을 한 단계 더(1.26 → 1.29). 낮·한음시·생일 하늘은 그대로 */
      /* 🎣 am106 #11 — 윤승 님 "지금 밤인대 너무밝아" → "살짝만 어둡고 아늑하개": 밤 전용 상향폭을 공제(반구광 1.27→1.07 · 달빛 1.175→1.03 · 노출 0.15→0.06, 밤 1.30→1.21) → 전체 약 -18% */
      hemi.intensity *= 1 + 0.07 * night;
      moonLight.intensity *= 1 + 0.03 * night;
      if (renderer) renderer.toneMappingExposure = 1.15 + 0.06 * night;
    } else if (renderer && renderer.toneMappingExposure !== 1.15) {
      renderer.toneMappingExposure = 1.15;
    }
    /* am6 — 핑크빛 동안 노출을 옛 보랏빛 밤하늘(1.15) 수준으로 살짝 낮춘다(밤 1.29 → ≈1.17) */
    if (pv > 0.0004 && renderer) renderer.toneMappingExposure *= 1 - 0.09 * pv;
    if (starsMat) starsMat.opacity = 0.9 * Math.max(night, 0.35 * pv);
    if (world.aurora) {
      world.aurora.material.opacity = 0.32 * Math.max(night, pv * 0.55);
      world.aurora.material.color.set(pv > 0.0004 ? pick('#ffffff', PINK_SKY.aurora) : '#ffffff');
    }
    if (world.pinkAurora) {
      /* am13 — pv 최대 0.80(main.js XMAS_HOUR_PINK_MAX) → opacity 최대 0.70×0.80 = 0.56 */
      world.pinkAurora.visible = pv > 0.01;
      world.pinkAurora.material.opacity = 0.70 * pv;
    }
    if (moonHalo) moonHalo.material.opacity = 0.55 * night;
    if (moonDisc) moonDisc.material.opacity = 0.95 * night;
    /* 먼 산도 하늘 밝기에 맞춰 — 한낮엔 연하늘빛(공기 원근), 밤엔 하늘과 어우리는 남보라 실루엣 */
    if (mMountMat) mMountMat.color.set(pick(lerpHex('#8ea8d6', '#3b4a78', night), PINK_SKY.mount));
    if (mMountSnowMat) mMountSnowMat.color.set(pick(lerpHex('#e8f0ff', '#c8d8f0', night), PINK_SKY.mountSnow));
    /* 생일·한음시 파스텔 하늘에서 물들였던 전나무를 일반 하늘의 원래 짙은 초록으로 되돌린다 */
    if (matFir) matFir.color.set(FIR_BASE.fir);
    if (matFirDark) matFirDark.color.set(FIR_BASE.firDark);
    /* am44 — 2층 다락방 쉼터 전용: 하늘 반구광·달빛이 실내로 새는 양을 줄인다(사무실은 자체 조명으로 밝게 유지) */
    { const _ak = Number(world.atticSkyDimK); if (_ak >= 0 && _ak < 1) { hemi.intensity *= _ak; moonLight.intensity *= _ak; } }
    /* am51 #5 — 다락방에서는 하늘 노출 덮어쓰기 금지 (정각 분이 바뀌어 하늘이 갱신될 때마다 노출이 1.29 로 튀었다가 되돌아오는 '뚝' 현상 방지) */
    try { if (world.atticMoodLock && renderer) renderer.toneMappingExposure = world.atticMoodLock.exposure; } catch (e) {}
  }
  updateSkyByTime();
  /* am43 — 오두막(특히 2층)에서 am40 노출(1.15)로 고정했다가 나올 때 즉시 하늘 노출을 되돌리는 용도 */
  world.refreshSkyNow = () => { try { updateSkyByTime(true); } catch (e) {} };
  world.skyLightRefs = { hemi, moonLight };

  /* 별똥별 — 2026-12-15 윤승 님 "별똥별은 항상 떨어지게"
     한음시 12:21 이벤트뿐만 아니라 겨울 광장 하늘에 24시간 내내 은은하게 별똥별이 쏟아진다. */
  const shootingStars = [];
  const shootGroup = new THREE.Group();
  shootGroup.visible = true;
  scene.add(shootGroup);
  const shootGeo = new THREE.CylinderGeometry(0.03, 0.22, 6.5, 6);
  shootGeo.rotateX(Math.PI / 2);
  const shootMat = new THREE.MeshBasicMaterial({ color: 0xffe9ff, transparent: true, opacity: 0.92, depthWrite: false });
  const headGeo = new THREE.SphereGeometry(0.32, 8, 8);
  const headMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.98, depthWrite: false });
  function resetShootingStar(st) {
    const ang = Math.random() * Math.PI * 2;
    const rad = 45 + Math.random() * 55;
    st.mesh.position.set(Math.cos(ang) * rad, 42 + Math.random() * 28, Math.sin(ang) * rad);
    const dir = new THREE.Vector3(-Math.cos(ang) * 0.7 + (Math.random() - 0.5) * 0.5, -0.58 - Math.random() * 0.25, -Math.sin(ang) * 0.7 + (Math.random() - 0.5) * 0.5).normalize();
    st.vel.copy(dir).multiplyScalar(32 + Math.random() * 18);
    st.mesh.lookAt(st.mesh.position.clone().add(dir));
    st.life = 0;
    st.maxLife = 1.1 + Math.random() * 1.1;
  }
  for (let i = 0; i < 12; i++) {
    const g = new THREE.Group();
    const tail = new THREE.Mesh(shootGeo, shootMat);
    tail.position.z = -3.2;
    const head = new THREE.Mesh(headGeo, headMat);
    g.add(tail, head);
    shootGroup.add(g);
    const st = { mesh: g, vel: new THREE.Vector3(), life: 0, maxLife: 1.5 };
    resetShootingStar(st);
    st.life = Math.random() * st.maxLife;
    shootingStars.push(st);
  }
  /* 2026-12-25 am19 — 한음시(00:21·12:21) 보랏빛 하늘 복원(윤승 님 "엉 복원"). 별똥별·메테오는 popup 쪽에서 그대로. */
  world.setHaneumSiSky = (on) => {
    haneumSiSky = !!on;
    lastSkyMinute = -1;
    updateSkyByTime(true);
  };
  world.haneumSiSkyOn = () => haneumSiSky;
  world.setBirthdaySkySnow = (on) => {
    bdaySkyOn = !!on;              // (pm19 — 이제 하늘 색에는 쓰지 않는다: 보랏빛 하늘 제거)
    bdaySnowHeavy = !!on;          // 생일 모드의 굵은 폭설은 그대로 유지
    if (snow.points && snow.points.material) {
      snow.points.material.size = bdaySnowHeavy ? 0.23 : 0.14;
    }
    lastSkyMinute = -1;
    updateSkyByTime(true);
  };
  world.updateShootingStars = (dt) => {
    for (const st of shootingStars) {
      st.life += dt;
      st.mesh.position.addScaledVector(st.vel, dt);
      if (st.life >= st.maxLife || st.mesh.position.y < 8) resetShootingStar(st);
    }
  };

  /* ---------------------------------------------------- 큰 크리스마스 트리 */
  const TREE_GROW = 1.10;
  const TIERS = [
    { base: 0.30, h: 4.2, r: 5.05 },
    { base: 2.60, h: 3.9, r: 4.60 },
    { base: 4.70, h: 3.6, r: 4.05 },
    { base: 6.60, h: 3.3, r: 3.50 },
    { base: 8.30, h: 3.0, r: 2.95 },
    { base: 9.90, h: 2.7, r: 2.40 },
    { base: 11.30, h: 2.4, r: 1.85 },
    { base: 12.50, h: 2.1, r: 1.30 },
    { base: 13.50, h: 1.9, r: 0.75 },
  ].map((t) => ({ base: t.base * TREE_GROW, h: t.h * TREE_GROW, r: t.r * TREE_GROW }));
  /* 밑동 넓은 가지 — 아래쪽 외곽 반지름 계산에도 포함한다 */
  const SKIRT = { base: 0.05 * TREE_GROW, h: 1.5 * TREE_GROW, r: 5.6 * TREE_GROW };
  function treeRadiusAtHeight(y) {
    let r = 0;
    const scan = (t) => {
      if (y >= t.base && y <= t.base + t.h) {
        r = Math.max(r, t.r * (1 - (y - t.base) / t.h));
      }
    };
    TIERS.forEach(scan);
    scan(SKIRT);
    return Math.max(0.5, r);
  }

  const treeGroup = new THREE.Group();
  const treeY = groundHeight(0, -4);
  treeGroup.position.set(0, treeY, -4);
  scene.add(treeGroup);

  {
    // 줄기
    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.45, 0.72, 3.2, 10),
      new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.95 })
    );
    trunk.position.y = 1.5; trunk.castShadow = true; trunk.receiveShadow = true;
    treeGroup.add(trunk);

    // 가지 층
    const snowCapSpots = [];
    const greenMat = new THREE.MeshStandardMaterial({ color: 0x2c6448, roughness: 0.88, flatShading: true });
    const greenMatHi = new THREE.MeshStandardMaterial({ color: 0x377a56, roughness: 0.86, flatShading: true });
    TIERS.forEach((t, i) => {
      const cone = new THREE.Mesh(
        new THREE.ConeGeometry(t.r, t.h, i < 2 ? 18 : 14),
        i % 2 === 0 ? greenMat : greenMatHi
      );
      cone.position.y = t.base + t.h / 2;
      cone.rotation.y = i * 0.4;
      cone.castShadow = true; cone.receiveShadow = true;
      treeGroup.add(cone);

      // 가지 위 눈 봉우리 자리 모으기 (아래에서 인스턴스로 한 번에)
      const capCount = 4;
      for (let k = 0; k < capCount; k++) {
        const a = (k / capCount) * Math.PI * 2 + i * 0.5;
        const rr = t.r * (0.55 + (k % 3) * 0.14);
        snowCapSpots.push({ x: Math.cos(a) * rr, y: t.base + t.h * (0.1 + (k % 3) * 0.08), z: Math.sin(a) * rr, s: 0.28 + t.r * 0.045 });
      }
    });

    // 가지 위 눈 봉우리 (인스턴스 하나로)
    if (snowCapSpots.length) {
      const capGeo = new THREE.SphereGeometry(1, 8, 6);
      const caps = new THREE.InstancedMesh(capGeo, matSnow, snowCapSpots.length);
      const d = new THREE.Object3D();
      snowCapSpots.forEach((c, i) => {
        d.position.set(c.x, c.y, c.z);
        d.scale.set(c.s * 1.5, c.s * 0.42, c.s * 1.2);
        d.rotation.set(0, i * 0.7, 0);
        d.updateMatrix();
        caps.setMatrixAt(i, d.matrix);
      });
      caps.frustumCulled = false;
      treeGroup.add(caps);
    }

    // 트리 아래 눈더미
    const drift = new THREE.Mesh(new THREE.SphereGeometry(5.4 * TREE_GROW, 22, 12), matSnowFlat);
    drift.scale.set(1, 0.16, 1);
    drift.position.y = 0.02;
    drift.receiveShadow = true;
    treeGroup.add(drift);

    // 밑동 넓은 가지 (광장 느낌)
    const baseSkirt = new THREE.Mesh(new THREE.ConeGeometry(5.6 * TREE_GROW, 1.5 * TREE_GROW, 20), greenMat);
    baseSkirt.position.y = 0.8 * TREE_GROW;
    baseSkirt.castShadow = true;
    treeGroup.add(baseSkirt);
  }

  // 별 장식 (꼭대기)
  {
    const starMat = new THREE.MeshStandardMaterial({
      color: 0xffe6a0, emissive: 0xffc247, emissiveIntensity: 1.5,
      roughness: 0.35, metalness: 0.45,
    });
    const geo = new THREE.ExtrudeGeometry(starShape(0.78, 0.32), {
      depth: 0.18, bevelEnabled: true, bevelSize: 0.04, bevelThickness: 0.04, bevelSegments: 2,
    });
    geo.center();
    const star = new THREE.Mesh(geo, starMat);
    star.position.y = 15.55 * TREE_GROW;
    treeGroup.add(star);

    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xffd479, transparent: true, opacity: 0.36,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    halo.scale.set(6.2, 6.2, 1);
    halo.position.y = 15.55 * TREE_GROW;
    treeGroup.add(halo);

    /* 별 조명은 후광 스프라이트로 대신한다 (장면 전체 포인트 조명 수를 줄여 프레임 비용 절감) */
    world.treeStar = { star, halo, light: null };
  }

  // 전구 줄 (나선형)
  {
    const palette = [0xfff0c4, 0xffd06a, 0xff7a6a, 0x8fe3b8, 0x9fd8ff, 0xffb6d8];
    const N = 420;
    const pos = new Float32Array(N * 3);
    const col = new Float32Array(N * 3);
    const c = new THREE.Color();
    for (let i = 0; i < N; i++) {
      const t = i / N;
      const y = (1.6 + t * 13.0) * TREE_GROW;
      const a = t * Math.PI * 2 * 7.5;
      // 부드럽게 좁아지는 실루엣을 따라 (층 경계에서 띠처럼 뭉치지 않게)
      const r = Math.pow(Math.max(0.04, 1 - y / (16.4 * TREE_GROW)), 0.92) * 5.0 * TREE_GROW * 0.98 + 0.05 + Math.sin(t * 40) * 0.05;
      pos[i * 3] = Math.cos(a) * r;
      pos[i * 3 + 1] = y;
      pos[i * 3 + 2] = Math.sin(a) * r;
      c.setHex(palette[i % palette.length]);
      col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const mkMat = (op, size) => new THREE.PointsMaterial({
      size, map: flakeTex, vertexColors: true, transparent: true, opacity: op,
      depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const layerA = new THREE.Points(g, mkMat(0.95, 0.34));
    const layerB = new THREE.Points(g, mkMat(0.0, 0.62));
    layerA.frustumCulled = false; layerB.frustumCulled = false;
    treeGroup.add(layerA, layerB);

    // 전구 본체 (작은 구슬)
    const bulbGeo = new THREE.SphereGeometry(0.055, 6, 5);
    const bulbMat = new THREE.MeshStandardMaterial({ color: 0xfff2cf, emissive: 0xffcf8f, emissiveIntensity: 2.2 });
    const bulbs = new THREE.InstancedMesh(bulbGeo, bulbMat, 180);
    const d = new THREE.Object3D();
    for (let i = 0; i < 180; i++) {
      const idx = Math.floor((i / 180) * N);
      d.position.set(pos[idx * 3], pos[idx * 3 + 1], pos[idx * 3 + 2]);
      d.scale.setScalar(1);
      d.updateMatrix();
      bulbs.setMatrixAt(i, d.matrix);
    }
    bulbs.frustumCulled = false;
    treeGroup.add(bulbs);

    world.treeLights = { layerA, layerB, bulbs };
  }

  // 트리 안쪽 따뜻한 빛
  {
    const l = new THREE.PointLight(0xffc070, 58, 36, 2);
    l.position.set(0, 6.5, 0);
    treeGroup.add(l);
    world.treeLight = l;
  }

  // 선물 상자
  {
    const R = mulberry32(606);
    const ribbons = [0xd93a34, 0xffd479, 0x7fc8ea, 0xf18fba, 0x7fd8b6];
    const boxes = [
      { x: 4.9, z: 1.0, s: 1.0, ry: 0.4 },
      { x: -5.2, z: 0.4, s: 0.85, ry: -0.7 },
      { x: 3.1, z: 4.4, s: 1.15, ry: 0.2 },
      { x: -3.4, z: 4.6, s: 0.8, ry: 1.1 },
      { x: 0.6, z: 5.5, s: 0.9, ry: 0.9 },
      { x: -4.4, z: -2.4, s: 0.75, ry: 2.0 },
    ];
    boxes.forEach((b, i) => {
      const g = new THREE.Group();
      const y = groundHeight(b.x, b.z - 4);
      g.position.set(b.x, y, b.z + 0);
      g.position.z += -4;
      g.rotation.y = b.ry;
      const hue = [0xb5382f, 0x2f6f8f, 0x4a7a4a, 0xc9a24a, 0x8a5a8f, 0x9d3232][i % 6];
      const box = new THREE.Mesh(
        new THREE.BoxGeometry(1.1 * b.s, 0.95 * b.s, 1.1 * b.s),
        new THREE.MeshStandardMaterial({ color: hue, roughness: 0.72 })
      );
      box.position.y = 0.48 * b.s; box.castShadow = true; box.receiveShadow = true;
      g.add(box);
      const ribMat = new THREE.MeshStandardMaterial({ color: ribbons[i % ribbons.length], roughness: 0.55, metalness: 0.2 });
      const r1 = new THREE.Mesh(new THREE.BoxGeometry(0.16 * b.s, 1.0 * b.s, 1.14 * b.s), ribMat);
      r1.position.y = 0.48 * b.s; g.add(r1);
      const r2 = new THREE.Mesh(new THREE.BoxGeometry(1.14 * b.s, 1.0 * b.s, 0.16 * b.s), ribMat);
      r2.position.y = 0.48 * b.s; g.add(r2);
      const bow = new THREE.Mesh(new THREE.TorusGeometry(0.16 * b.s, 0.06 * b.s, 6, 12), ribMat);
      bow.position.y = 1.0 * b.s; bow.rotation.x = Math.PI / 2; g.add(bow);
      const snowTop = new THREE.Mesh(new THREE.BoxGeometry(1.14 * b.s, 0.06 * b.s, 1.14 * b.s), matSnowFlat);
      snowTop.position.y = 0.97 * b.s; g.add(snowTop);
      treeGroup.add(g);
    });
  }

  /* ------------------------------- 오너먼트 슬롯 */
  const SLOT_COUNT = 110;
  const SLOT_OUT = 0.78;     // 가지 겉면에서 이만큼 바깥에 매단다 (원뿔에 파묻히지 않게)
  const slots = [];
  for (let i = 0; i < SLOT_COUNT; i++) {
    const t = (i + 0.5) / SLOT_COUNT;
    // 층별로 고르게 퍼지도록 높이를 비선형으로
    const y = (1.75 + Math.pow(t, 1.02) * 11.9) * TREE_GROW;
    const a = i * 2.399963 + 0.55;
    const r = treeRadiusAtHeight(y) + SLOT_OUT;
    slots.push(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r));
  }

  const ornamentLayer = new THREE.Group();
  treeGroup.add(ornamentLayer);

  /* ---------------------------------------------------- 두 번째 트리 (100칸) */
  const TREE2_GROW = 0.96;
  const TREE2_SLOTS = 100;
  const TOTAL_SLOTS = SLOT_COUNT + TREE2_SLOTS;
  const t2x = 28, t2z = -12;
  const t2y = groundHeight(t2x, t2z);
  const tree2Group = new THREE.Group();
  tree2Group.position.set(t2x, t2y, t2z);
  scene.add(tree2Group);
  const TIERS2 = [
    { base: 0.30, h: 4.2, r: 5.05 },
    { base: 2.60, h: 3.9, r: 4.60 },
    { base: 4.70, h: 3.6, r: 4.05 },
    { base: 6.60, h: 3.3, r: 3.50 },
    { base: 8.30, h: 3.0, r: 2.95 },
    { base: 9.90, h: 2.7, r: 2.40 },
    { base: 11.30, h: 2.4, r: 1.85 },
    { base: 12.50, h: 2.1, r: 1.30 },
    { base: 13.50, h: 1.9, r: 0.75 },
  ].map((t) => ({ base: t.base * TREE2_GROW, h: t.h * TREE2_GROW, r: t.r * TREE2_GROW }));
  const SKIRT2 = { base: 0.05 * TREE2_GROW, h: 1.5 * TREE2_GROW, r: 5.6 * TREE2_GROW };
  function tree2RadiusAtHeight(y) {
    let r = 0;
    const scan = (t) => {
      if (y >= t.base && y <= t.base + t.h) r = Math.max(r, t.r * (1 - (y - t.base) / t.h));
    };
    TIERS2.forEach(scan);
    scan(SKIRT2);
    return Math.max(0.5, r);
  }
  {
    const trunk2 = new THREE.Mesh(
      new THREE.CylinderGeometry(0.42, 0.68, 3.0, 10),
      new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.95 })
    );
    trunk2.position.y = 1.4; trunk2.castShadow = true; trunk2.receiveShadow = true;
    tree2Group.add(trunk2);
    const gm2 = new THREE.MeshStandardMaterial({ color: 0x2c6448, roughness: 0.88, flatShading: true });
    const gmh2 = new THREE.MeshStandardMaterial({ color: 0x377a56, roughness: 0.86, flatShading: true });
    TIERS2.forEach((t, i) => {
      const cone = new THREE.Mesh(
        new THREE.ConeGeometry(t.r, t.h, i < 2 ? 18 : 14),
        i % 2 === 0 ? gm2 : gmh2
      );
      cone.position.y = t.base + t.h / 2;
      cone.rotation.y = i * 0.4 + 0.8;
      cone.castShadow = true; cone.receiveShadow = true;
      tree2Group.add(cone);
    });
    const baseSkirt2 = new THREE.Mesh(new THREE.ConeGeometry(5.6 * TREE2_GROW, 1.5 * TREE2_GROW, 20), gm2);
    baseSkirt2.position.y = 0.8 * TREE2_GROW; baseSkirt2.castShadow = true; baseSkirt2.receiveShadow = true;
    tree2Group.add(baseSkirt2);
    const star2 = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.72, 0),
      new THREE.MeshStandardMaterial({ color: 0xffe290, emissive: 0xffc64b, emissiveIntensity: 1.55, roughness: 0.2, metalness: 0.6 })
    );
    star2.position.y = 15.55 * TREE2_GROW; star2.rotation.z = Math.PI / 4;
    tree2Group.add(star2);
    const halo2 = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xffd782, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    halo2.position.y = 15.55 * TREE2_GROW; halo2.scale.set(5.2, 5.2, 1);
    tree2Group.add(halo2);
    // 2번 트리 나선형 전구줄
    const turns2 = 5.5, bulbCount2 = 96;
    const bulbGeo2 = new THREE.SphereGeometry(0.08, 6, 5);
    const palette2 = [0xfff0c2, 0xffb38a, 0xa8e0ff, 0xffc2d4];
    const bulbMat2 = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffe8b0, emissiveIntensity: 2.35, roughness: 0.22 });
    const bulbInst2 = new THREE.InstancedMesh(bulbGeo2, bulbMat2, bulbCount2);
    const bd2 = new THREE.Object3D();
    for (let i = 0; i < bulbCount2; i++) {
      const t = i / bulbCount2;
      const y = (1.6 + t * 13.0) * TREE2_GROW;
      const a = t * turns2 * Math.PI * 2 + 1.1;
      const r = Math.pow(Math.max(0.04, 1 - y / (16.4 * TREE2_GROW)), 0.92) * 5.0 * TREE2_GROW * 0.98 + 0.05;
      bd2.position.set(Math.cos(a) * r, y, Math.sin(a) * r);
      bd2.updateMatrix();
      bulbInst2.setMatrixAt(i, bd2.matrix);
      bulbInst2.setColorAt(i, new THREE.Color(palette2[i % palette2.length]));
    }
    bulbInst2.instanceMatrix.needsUpdate = true;
    if (bulbInst2.instanceColor) bulbInst2.instanceColor.needsUpdate = true;
    tree2Group.add(bulbInst2);
    const t2Light = new THREE.PointLight(0xffcb78, 62, 36, 2);
    t2Light.position.set(0, 8.2, 0);
    tree2Group.add(t2Light);
    world.tree2Light = t2Light;
  }
  const slots2 = [];
  for (let i = 0; i < TREE2_SLOTS; i++) {
    const t = (i + 0.5) / TREE2_SLOTS;
    const y = (1.75 + Math.pow(t, 1.02) * 11.9) * TREE2_GROW;
    const a = i * 2.399963 + 1.4;
    const r = tree2RadiusAtHeight(y) + SLOT_OUT;
    slots2.push(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r));
  }
  const ornamentLayer2 = new THREE.Group();
  tree2Group.add(ornamentLayer2);

  world.tree = {
    group: treeGroup,
    pos: new THREE.Vector3(0, treeY, -4),
    slots,
    layer: ornamentLayer,
    ornaments: [],
    meshes: [],
    radius: 5.6 * TREE_GROW,
  };
  world.tree2 = {
    group: tree2Group,
    pos: new THREE.Vector3(t2x, t2y, t2z),
    slots: slots2,
    layer: ornamentLayer2,
    radius: 5.6 * TREE2_GROW,
  };

  /* ---------------------------------------- 오너먼트 후광 (THREE.Points 1콜/트리)
     2026-12-17 경량화 — 예전에는 오너먼트마다 후광 스프라이트가 하나씩 붙어
     (트리 오너먼트 318개 기준 드로우콜 318개) 화면을 채웠다. 지금은 트리마다
     버텍스 컬러를 쓰는 THREE.Points 하나로 모아 그리고, 깜빡임(오너먼트별 위상)은
     색을 프레임마다 조금씩 바꿔서 낸다. 크기는 예전 glow.scale 2.0 × 그룹 배율
     ORN_SCALE 그대로(2.32m)이고, 밝기는 예전 opacity 0.4±0.16 → 색 배율 0.4±0.16
     으로 같은 값이 되도록 맞췄다(가산 합성이라 둘은 같은 결과다). */
  const ORN_HALO_SIZE = 2.0 * ORN_SCALE;
  const mkOrnHaloPool = (layer) => {
    const geo = new THREE.BufferGeometry();
    const mat = new THREE.PointsMaterial({
      map: glowTex, size: ORN_HALO_SIZE, sizeAttenuation: true, vertexColors: true,
      transparent: true, opacity: 1, blending: THREE.AdditiveBlending, depthWrite: false,
    });
    const pts = new THREE.Points(geo, mat);
    pts.frustumCulled = false;
    layer.add(pts);
    return { pts, geo, mat, pos: null, col: null, cap: 0, n: 0 };
  };
  const ornHalo = {
    pools: [
      { pool: mkOrnHaloPool(ornamentLayer), layer: ornamentLayer },
      { pool: mkOrnHaloPool(ornamentLayer2), layer: ornamentLayer2 },
    ],
    dirty: true,
  };
  world.ornHalo = ornHalo;
  /* 점 스프라이트(THREE.Points)의 화면 크기는 스프라이트와 달리 투영 행렬의
     tan(fov/2) 항이 빠져 있어서, 같은 월드 크기로 보이도록 fov 로 보정해 준다.
     main.js 가 시작·리사이즈 때 camera.fov 를 넘겨 준다. */
  world.setOrnHaloFov = (fovDeg) => {
    /* 점 크기 공식(gl_PointSize = size·H/2z)에 스프라이트 투영의 tan(fov/2) 를 맞춘다 */
    const k = 1 / Math.tan((((fovDeg || 60) * Math.PI) / 180) / 2);
    for (const { pool } of ornHalo.pools) pool.mat.size = ORN_HALO_SIZE * k;
  };
  world.setOrnHaloFov(60);

  const ensureHaloCap = (pool, n) => {
    if (!pool.pos || pool.cap < n) {
      const cap = Math.max(16, Math.ceil(n * 1.25));
      pool.pos = new Float32Array(cap * 3);
      pool.col = new Float32Array(cap * 3);
      pool.cap = cap;
      pool.geo.setAttribute('position', new THREE.BufferAttribute(pool.pos, 3));
      pool.geo.setAttribute('color', new THREE.BufferAttribute(pool.col, 3));
    }
    pool.n = n;
    pool.geo.setDrawRange(0, n);
  };

  /* 오너먼트 목록이 바뀔 때(추가·삭제·전체 비우기) 한 번만 버퍼를 다시 채운다 */
  const rebuildOrnHalos = () => {
    ornHalo.dirty = false;
    ornHalo.pools.forEach(({ pool, layer }, pi) => {
      const list = world.tree.ornaments.filter((o) => (o.layer || ornamentLayer) === layer);
      ensureHaloCap(pool, list.length);
      for (let i = 0; i < list.length; i++) {
        const rec = list[i];
        rec.haloPool = pool;
        rec.haloPoolIdx = pi;
        rec.haloIdx = i;
        if (!rec.haloColor) rec.haloColor = new THREE.Color(rec.data.colorHex || '#d93a34');
        const g = rec.group;
        pool.pos[i * 3] = g.position.x;
        pool.pos[i * 3 + 1] = g.position.y;
        pool.pos[i * 3 + 2] = g.position.z;
        pool.col[i * 3] = rec.haloColor.r * 0.2;
        pool.col[i * 3 + 1] = rec.haloColor.g * 0.2;
        pool.col[i * 3 + 2] = rec.haloColor.b * 0.2;
      }
      if (pool.geo.attributes.position) {
        pool.geo.attributes.position.needsUpdate = true;
        pool.geo.attributes.color.needsUpdate = true;
      }
    });
  };


function createSticker(data) {
  const grp = new THREE.Group();
  const c = document.createElement('canvas');
  c.width = c.height = 160;
  const ctx = c.getContext('2d');
  const cx = 80, cy = 80;
  const colMap = {
    gold: '#ffd65c', red: '#ff5d6c', pink: '#ff96c0',
    sky: '#76d1ff', mint: '#7ce8be', silver: '#e8f1ff',
  };
  const fillCol = colMap[data.color] || '#ff96c0';
  const shape = data.shape || 'star';
  const emojiMap = { star: '⭐', ribbon: '🩷', candy: '🍭', snow: '❄️', bell: '🔔', ball: '✨' };
  const sym = emojiMap[shape] || '⭐';

  // 하얀 다꾸 스티커 외곽선 + 파스텔 배경
  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,0.22)';
  ctx.shadowBlur = 8;
  ctx.shadowOffsetY = 3;
  ctx.beginPath();
  ctx.arc(cx, cy, 56, 0, Math.PI * 2);
  ctx.fillStyle = '#ffffff';
  ctx.fill();
  ctx.restore();

  ctx.beginPath();
  ctx.arc(cx, cy, 48, 0, Math.PI * 2);
  ctx.fillStyle = fillCol;
  ctx.globalAlpha = 0.28;
  ctx.fill();
  ctx.globalAlpha = 1;

  // 글리터 옵션이면 작은 반짝이 점 추가
  if (data.pattern === 'glitter') {
    ctx.fillStyle = '#ffffff';
    for (const [sx, sy, sr] of [[42, 46, 4], [116, 48, 3.5], [112, 114, 4], [46, 112, 3]]) {
      ctx.beginPath(); ctx.arc(sx, sy, sr, 0, Math.PI * 2); ctx.fill();
    }
  }

  ctx.font = '68px "Apple Color Emoji", "Segoe UI Emoji", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(sym, cx, cy + 4);

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.MeshBasicMaterial({
    map: t, transparent: true, alphaTest: 0.08, side: THREE.DoubleSide,
    polygonOffset: true, polygonOffsetFactor: -2,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.56), mat);
  grp.add(mesh);
  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.34, 8, 6),
    new THREE.MeshBasicMaterial({ visible: false })
  );
  grp.add(hit);
  grp.userData.ornament = data;
  grp.userData.hit = hit;
  grp.userData.phase = Math.random() * Math.PI * 2;
  return grp;
}

  const GIANT_SLOTS_MAX = 40;
  const ALL_SLOTS_MAX = TOTAL_SLOTS + GIANT_SLOTS_MAX;
  world.addOrnament = (data, slotIndex, animate) => {
    let idx = typeof slotIndex === 'number' && slotIndex >= 0 && slotIndex < ALL_SLOTS_MAX ? slotIndex : -1;
    if (idx < 0 || world.tree.ornaments.some((o) => o.slotIndex === idx)) {
      idx = 0;
      const used = new Set(world.tree.ornaments.map((o) => o.slotIndex));
      while (used.has(idx) && idx < TOTAL_SLOTS) idx++;
      if (idx >= TOTAL_SLOTS) idx = world.tree.ornaments.length % TOTAL_SLOTS;
    }
    const onGiant = idx >= TOTAL_SLOTS && world.giantSnowman;
    const onSecond = !onGiant && idx >= SLOT_COUNT;
    const p = onGiant
      ? world.giantSnowman.slots[(idx - TOTAL_SLOTS) % world.giantSnowman.slots.length]
      : (onSecond ? slots2[idx - SLOT_COUNT] : slots[idx]);
    const targetLayer = onGiant ? world.giantSnowman.layer : (onSecond ? ornamentLayer2 : ornamentLayer);
    const targetTreePos = onGiant ? world.giantSnowman.pos : (onSecond ? world.tree2.pos : world.tree.pos);
    const g = onGiant ? createSticker({ ...data, slot_index: idx }) : createOrnament({ ...data, slot_index: idx }, glowTex);
    // 안쪽을 향해 살짝 기울여 매달기
    const a = Math.atan2(p.z, p.x);
    g.position.set(p.x, p.y, p.z);
    if (onGiant) {
      const nrm = p.normal || new THREE.Vector3(p.x, 0, p.z).normalize();
      g.lookAt(p.clone().add(nrm));
      g.rotateZ((Math.random() - 0.5) * 0.28);
      g.scale.setScalar(0.86);
    } else {
      g.rotation.y = -a + Math.PI / 2;
      g.rotation.z = Math.sin(a) * 0.12;
    }
    g.userData.baseZ = g.rotation.z;
    g.userData.baseRotY = g.rotation.y;
    targetLayer.add(g);
    /* 가지에 거는 쇠고리/끈 — 왕눈사람에는 스티커처럼 끈 없이 붙는다 */
    if (!onGiant) {
    const inw = 0.9;
    const dW = new THREE.Vector3(-Math.cos(a) * inw, -0.22, -Math.sin(a) * inw).normalize();
    const invY = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -g.rotation.y, 0));
    const dL = dW.clone().applyQuaternion(invY);
    const hookStart = new THREE.Vector3(0, 0.46, 0);
    const hookLen = 1.02;
    const twine = new THREE.Mesh(
      ornGeo('ornTwine', () => new THREE.CylinderGeometry(0.017, 0.017, hookLen, 6)),
      ornGeoMat('ornTwineMat', () => new THREE.MeshStandardMaterial({ color: 0xd9c193, roughness: 0.72, metalness: 0.15 }))
    );
    twine.position.copy(hookStart).addScaledVector(dL, hookLen * 0.5);
    twine.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dL);
    twine.castShadow = false;
    g.add(twine);
    const hookRing = new THREE.Mesh(
      ornGeo('ornHookRing', () => new THREE.TorusGeometry(0.055, 0.014, 6, 12, Math.PI * 1.4)),
      ornGeoMat('ornHookMat', () => new THREE.MeshStandardMaterial({ color: 0xe2c896, roughness: 0.5, metalness: 0.35 }))
    );
    hookRing.position.copy(hookStart).addScaledVector(dL, hookLen);
    hookRing.castShadow = false;
    g.add(hookRing);
    }

    const rec = {
      group: g, slotIndex: idx,
      slotX: p.x, slotY: p.y, slotZ: p.z,
      layer: targetLayer,
      treePos: targetTreePos,
      data: g.userData.ornament,
      hit: g.userData.hit,
      phase: g.userData.phase,
      born: animate ? performance.now() : 0,
      onGiant,
    };
    if (g.userData.hit) g.userData.hit.userData.ornamentRec = rec;
    world.tree.ornaments.push(rec);
    ornHalo.dirty = true;
    g.traverse((o) => { if (o.isMesh) world.tree.meshes.push(o); });
    if (animate) {
      g.scale.setScalar(ORN_SCALE * 0.01);
      rec.anim = { from: new THREE.Vector3(p.x, p.y + 9, p.z), t: 0 };
    }
    return rec;
  };

  world.removeOrnament = (id) => {
    const idx = world.tree.ornaments.findIndex((o) => String(o.data.id) === String(id));
    if (idx < 0) return false;
    const rec = world.tree.ornaments[idx];
    rec.group.traverse((o) => {
      if (o.isMesh) {
        const mi = world.tree.meshes.indexOf(o);
        if (mi >= 0) world.tree.meshes.splice(mi, 1);
      }
    });
    (rec.layer || ornamentLayer).remove(rec.group);
    world.tree.ornaments.splice(idx, 1);
    ornHalo.dirty = true;
    return true;
  };

  world.clearOrnaments = () => {
    /* 후광 Points 는 이 레이어의 상시 자식이라 지우지 않는다 */
    for (const layer of [ornamentLayer, ornamentLayer2]) {
      for (let i = layer.children.length - 1; i >= 0; i--) {
        const ch = layer.children[i];
        if (!ch.isPoints) layer.remove(ch);
      }
    }
    world.tree.ornaments.length = 0;
    world.tree.meshes.length = 0;
    ornHalo.dirty = true;
  };


  const gameDuckLayer = new THREE.Group();
  scene.add(gameDuckLayer);
  world.gameDucks = [];
  world.spawnGameDuck = (id, x, z, team, rot = 0, matchId = '') => {
    const existing = world.gameDucks.find((d) => d.id === id);
    if (existing) return existing;
    const grp = new THREE.Group();
    const matBody = ornGeoMat('duckBody_' + team, () => new THREE.MeshStandardMaterial({ color: team === 'pink' ? 0xff9ec7 : 0x8ad8ff, roughness: 0.75 }));
    const matBeak = ornGeoMat('duckBeak', () => new THREE.MeshStandardMaterial({ color: 0xff8a2b, roughness: 0.5 }));
    const matEye = ornGeoMat('duckEye', () => new THREE.MeshStandardMaterial({ color: 0x1b1e28, roughness: 0.3 }));
    const b = new THREE.Mesh(ornGeo('duckBody', () => new THREE.SphereGeometry(0.32, 14, 12)), matBody);
    b.scale.set(1.05, 0.85, 1.25); b.position.y = 0.24; b.castShadow = true; grp.add(b);
    const h = new THREE.Mesh(ornGeo('duckHead', () => new THREE.SphereGeometry(0.22, 14, 12)), matBody);
    h.position.set(0, 0.56, 0.14); h.castShadow = true; grp.add(h);
    const bk = new THREE.Mesh(ornGeo('duckBeak2', () => new THREE.ConeGeometry(0.06, 0.13, 8)), matBeak);
    bk.rotation.x = Math.PI / 2; bk.position.set(0, 0.54, 0.36); grp.add(bk);
    for (const ex of [-0.08, 0.08]) {
      const eye = new THREE.Mesh(ornGeo('duckEye2', () => new THREE.SphereGeometry(0.028, 8, 8)), matEye);
      eye.position.set(ex, 0.60, 0.33); grp.add(eye);
    }
    const y = groundHeight(x, z);
    grp.position.set(x, y, z);
    grp.rotation.y = rot;
    grp.userData.gameDuckId = id;
    grp.userData.gameDuckTeam = team;
    gameDuckLayer.add(grp);
    const obj = { id, team, group: grp, x, z, matchId, createdAt: Date.now() };   // am22 — 판(match)별 정리·오래된 눈오리 자동 청소가 실제로 동작하게
    world.gameDucks.push(obj);
    return obj;
  };
  world.removeGameDuck = (id) => {
    const idx = world.gameDucks.findIndex((d) => d.id === id);
    if (idx < 0) return false;
    const [d] = world.gameDucks.splice(idx, 1);
    if (d.group && d.group.parent) d.group.parent.remove(d.group);
    return true;
  };
  world.clearGameDucks = (matchId = '') => {
    if (!matchId) {
      while (world.gameDucks.length) {
        const d = world.gameDucks.pop();
        if (d.group && d.group.parent) d.group.parent.remove(d.group);
      }
    } else {
      world.gameDucks = world.gameDucks.filter((d) => {
        if (d.matchId === matchId) {
          if (d.group && d.group.parent) d.group.parent.remove(d.group);
          return false;
        }
        return true;
      });
    }
  };

  world.freeSlotIndex = (target = 'tree') => {
    const used = new Set(world.tree.ornaments.map((o) => o.slotIndex));
    if (target === 'snowman') {
      for (let i = TOTAL_SLOTS; i < ALL_SLOTS_MAX; i++) if (!used.has(i)) return i;
      return TOTAL_SLOTS + (world.tree.ornaments.length % GIANT_SLOTS_MAX);
    }
    for (let i = 0; i < TOTAL_SLOTS; i++) if (!used.has(i)) return i;
    return world.tree.ornaments.length % TOTAL_SLOTS;
  };

  /* ------------------------------- 오너먼트 강조 (달린 위치 스포트라이트) */
  const ringTex = ringTexture();
  const sparkTex = sparkTexture();

  world.clearOrnamentHighlight = (id) => {
    const list = id == null
      ? world.tree.ornaments.slice()
      : world.tree.ornaments.filter((o) => String(o.data.id) === String(id));
    for (const rec of list) {
      if (rec.hlFx) {
        rec.group.remove(rec.hlFx.group);
        rec.hlFx.rings.forEach((sp) => sp.material.dispose());
        rec.hlFx.halo.material.dispose();
        rec.hlFx.sparks.forEach((sp) => sp.material.dispose());
        rec.hlFx = null;
      }
      if (rec.hlLight) {
        rec.group.remove(rec.hlLight);
        rec.hlLight.dispose();
        rec.hlLight = null;
      }
      if (rec.hl) {
        const g = rec.group;
        g.position.set(rec.slotX, rec.slotY, rec.slotZ);
        g.rotation.z = g.userData.baseZ || 0;
        g.rotation.y = rec.hl.baseRotY;
        g.scale.setScalar(rec.hl.baseScale);
        rec.hl = null;
      }
    }
  };

  /**
   * 오너먼트를 금빛으로 강조한다: 통통 튀는 바운스 + 금빛 링/빛망울/반짝이.
   * opts = { dur, delay, rings, sparks }
   */
  world.highlightOrnament = (id, opts = {}) => {
    const rec = world.tree.ornaments.find((o) => String(o.data.id) === String(id));
    if (!rec) return null;
    world.clearOrnamentHighlight();
    const g = rec.group;
    const dur = opts.dur != null ? opts.dur : 2.2;
    const baseRotY = g.userData.baseRotY != null ? g.userData.baseRotY : g.rotation.y;
    rec.hl = {
      t: 0, dur,
      delay: opts.delay || 0,
      baseRotZ: g.rotation.z,
      baseRotY,
      baseScale: rec.anim ? ORN_SCALE : (g.scale.x > 0.05 ? g.scale.x : ORN_SCALE),
    };
    // 달려 내려오는 중이었다면 바로 제자리에 놓고 바운스를 시작한다
    if (rec.anim) {
      rec.anim = null;
      g.position.set(rec.slotX, rec.slotY, rec.slotZ);
      g.scale.setScalar(ORN_SCALE);
    }

    const fx = new THREE.Group();
    const rings = [];
    const nRings = opts.rings != null ? opts.rings : 3;
    for (let i = 0; i < nRings; i++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({
        map: ringTex, color: 0xffd27a, transparent: true, opacity: 0,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      sp.scale.set(0.01, 0.01, 1);
      fx.add(sp);
      rings.push(sp);
    }
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xffd98a, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    halo.scale.set(1.5, 1.5, 1);
    fx.add(halo);

    // 톡톡 튀는 금빛 반짝이
    const sparks = [];
    const nSparks = opts.sparks != null ? opts.sparks : 8;
    for (let i = 0; i < nSparks; i++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({
        map: sparkTex, color: 0xffe9b0, transparent: true, opacity: 0,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      const a = (i / nSparks) * Math.PI * 2 + Math.random() * 0.5;
      sp.userData.dir = new THREE.Vector3(Math.cos(a), 0.35 + Math.random() * 0.9, Math.sin(a)).normalize();
      sp.userData.spd = 0.7 + Math.random() * 0.9;
      sp.userData.lag = Math.random() * 0.22;
      sp.userData.spin = (Math.random() - 0.5) * 4.5;
      sp.scale.set(0.24, 0.24, 1);
      fx.add(sp);
      sparks.push(sp);
    }
    if (!opts.noLight) {
      const light = new THREE.PointLight(0xffcf8a, 0, 5.2, 2);
      fx.add(light);
      rec.hlLight = light;
    }
    g.add(fx);
    rec.hlFx = { group: fx, rings, halo, sparks };
    return rec;
  };

  /* ------------------------------- 밤비가 만든 눈사람 (눈송이 30개) */
  world.addSnowman = (opt = {}) => {
    const x = Number(opt.x) || 0;
    const z = Number(opt.z) || 0;
    const y = groundHeight(x, z);
    const s = opt.scale || 1.0;
    const g = buildSnowman(opt);
    g.position.set(x, y, z);
    g.rotation.y = opt.rot || 0;
    g.scale.setScalar(0.001);
    scene.add(g);

    const rec = {
      group: g, scale: s, baseY: y, homeRot: g.rotation.y,
      center: new THREE.Vector3(x, y + 0.55 * s, z),
      head: new THREE.Vector3(x, y + 1.23 * s, z),
      hitT: 0, cooldown: 0, phase: Math.random() * Math.PI * 2,
      pop: 0, mine: !!opt.mine, species: opt.species || 'deer',
    };
    world.snowmen.push(rec);
    return g;
  };

  /* 눈오리 — 빈 눈밭을 톡 누르면 그 자리에 뿅 (황금 버프 중이면 금빛 눈오리) */
  world.addSnowDuck = (opt = {}) => {
    const x = Number(opt.x) || 0;
    const z = Number(opt.z) || 0;
    const y = groundHeight(x, z);
    const s = opt.scale || 1;
    const gold = !!opt.gold;
    const spName = String(opt.species || (gold ? 'duck_gold' : 'duck'));
    /* 12/19~22 이벤트 — 눈오리 대신 눈하트 (species 'heart_...') */
    const heart = spName.indexOf('heart_') === 0;
    const g = heart
      ? buildSnowHeart({ scale: s, gold, species: spName })
      : buildSnowDuck({ scale: s, gold });
    g.position.set(x, y, z);
    g.rotation.y = opt.rot || 0;
    g.scale.setScalar(0.001);
    scene.add(g);
    const rec = {
      group: g, scale: s, baseY: y, homeRot: g.rotation.y,
      center: new THREE.Vector3(x, y + 0.3 * s, z),
      pop: 0, phase: Math.random() * Math.PI * 2, mine: !!opt.mine,
      gold, heart, species: spName,
    };
    world.ducks.push(rec);
    return rec;
  };

  world.meltSnowDuck = (rec) => {
    if (!rec || rec.melting != null) return false;
    rec.melting = 0;
    return true;
  };

  /* 눈사람 치우기 — 살짝 녹아내린 뒤 사라진다 */
  world.meltSnowman = (rec) => {
    if (!rec || rec.melting != null) return false;
    rec.melting = 0;
    return true;
  };

  /* ------------------------------- 하늘색 선물상자 (정각 선물찾기 · 관리자 테스트 모드)
     스카이블루 상자 + 흰 리본 + 뚜껑 위 리본 매듭. 둘레에 은은한 하늘색 빛을 띄워
     지나가다 발견할 수 있게 하고, 살짝 떠서 반짝인다. */
  {
    const giftBoxMat = new THREE.MeshStandardMaterial({
      color: 0x7fd4ff, roughness: 0.38, metalness: 0.18,
      emissive: new THREE.Color(0x2b7fb8), emissiveIntensity: 0.34,
    });
    const giftLidMat = new THREE.MeshStandardMaterial({
      color: 0xbfeaff, roughness: 0.34, metalness: 0.2,
      emissive: new THREE.Color(0x3d93c9), emissiveIntensity: 0.36,
    });
    const giftRibbonMat = new THREE.MeshStandardMaterial({
      color: 0xffffff, roughness: 0.3, metalness: 0.25,
      emissive: new THREE.Color(0x9fd3ff), emissiveIntensity: 0.25,
    });
    const BOX = 0.62, LID_H = 0.15;

    const buildGiftBox = (rot) => {
      const grp = new THREE.Group();
      grp.rotation.y = rot || 0;

      const base = new THREE.Mesh(C_GEO.box(BOX, BOX, BOX), giftBoxMat);
      base.position.y = BOX / 2 + 0.04;
      base.castShadow = false;
      base.receiveShadow = false;
      grp.add(base);

      const lid = new THREE.Mesh(C_GEO.box(BOX + 0.08, LID_H, BOX + 0.08), giftLidMat);
      lid.position.y = BOX + 0.04 + LID_H / 2 - 0.02;
      grp.add(lid);

      // 상자 둘레를 감는 리본 두 줄
      const bandV = new THREE.Mesh(C_GEO.box(0.12, BOX + 0.02, BOX + 0.04), giftRibbonMat);
      bandV.position.y = BOX / 2 + 0.04;
      grp.add(bandV);
      const bandH = new THREE.Mesh(C_GEO.box(BOX + 0.04, BOX + 0.02, 0.12), giftRibbonMat);
      bandH.position.y = BOX / 2 + 0.04;
      grp.add(bandH);

      // 뚜껑 위 리본 매듭 (고리 두 개 + 가운데 매듭)
      const bowY = BOX + 0.04 + LID_H - 0.01;
      for (const sx of [-1, 1]) {
        const loop = new THREE.Mesh(C_GEO.torus(0.13, 0.038, 8, 18), giftRibbonMat);
        loop.position.set(sx * 0.11, bowY + 0.09, 0);
        loop.rotation.y = Math.PI / 2;
        loop.rotation.z = sx * 0.5;
        grp.add(loop);
      }
      const knot2 = new THREE.Mesh(C_GEO.sphere(0.062, 10, 8), giftLidMat);
      knot2.position.set(0, bowY + 0.08, 0);
      grp.add(knot2);

      // 눈을 살짝 얹은 느낌 (뚜껑 위 얇은 눈)
      const snowCap = new THREE.Mesh(C_GEO.sphere(0.34, 12, 8), new THREE.MeshStandardMaterial({
        color: 0xf2f9ff, roughness: 0.85, metalness: 0.02,
      }));
      snowCap.position.set(0, BOX + 0.12, 0);
      snowCap.scale.set(1, 0.14, 1);
      grp.add(snowCap);

      const glow = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0x8fdcff, transparent: true, opacity: 0.42,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      glow.position.y = 0.5;
      glow.scale.set(2.4, 2.4, 1);
      grp.add(glow);

      return { grp, glow };
    };

    world.addGiftBox = (opt = {}) => {
      const x = Number(opt.x) || 0;
      const z = Number(opt.z) || 0;
      const y = groundHeight(x, z);
      const { grp, glow } = buildGiftBox(opt.rot || 0);
      grp.position.set(x, y + 0.02, z);
      grp.userData.giftIdx = Number(opt.idx) || 0;
      /* 마감된 라운드에서 새로 만들어져도 숨김 상태를 지킨다 */
      if (world.giftBoxesHidden) { grp.visible = false; if (glow) glow.visible = false; }
      scene.add(grp);
      const rec = {
        idx: Number(opt.idx) || 0,
        group: grp,
        glow,
        baseY: y + 0.02,
        rot: opt.rot || 0,
        phase: Math.random() * Math.PI * 2,
        taken: false,
        pop: 0,
        dead: false,
      };
      world.giftBoxes.push(rec);
      return rec;
    };

    /* 정각 라운드가 마감되면 상자를 통째로 숨긴다(다시 열리면 보인다). 숨긴 상자는 클릭도 막힌다 */
    world.setGiftBoxesVisible = (on) => {
      world.giftBoxesHidden = !on;
      for (const b of (world.giftBoxes || [])) {
        if (!b) continue;
        b.hidden = !on;
        if (b.group) b.group.visible = !!on;
        if (b.glow) b.glow.visible = !!on;
      }
    };

    world.collectGiftBox = (rec) => {
      if (!rec || rec.taken || rec.hidden) return false;
      rec.taken = true;
      rec.pop = 0;
      return true;
    };

    world.clearGiftBoxes = () => {
      for (const b of world.giftBoxes) scene.remove(b.group);
      world.giftBoxes = [];
    };
  }

  {
    const fill = new THREE.DirectionalLight(0xa9c8ef, 0.5);
    fill.position.set(-8, 14, 30);
    scene.add(fill);
    const fill2 = new THREE.DirectionalLight(0xffe2bb, 0.28);
    fill2.position.set(10, 6, 18);
    scene.add(fill2);
  }

  /* ---------------------------------------------------- 오두막 */
  const smokePuffs = [];
  const windowGlows = [];
  {
    const cabin = new THREE.Group();
    cabin.position.set(-16.5, groundHeight(-16.5, -17), -17);
    cabin.rotation.y = 0.52;
    scene.add(cabin);
    world.colliders.push({ type: 'circle', x: 0, z: -4, r: 3.75 });
    world.colliders.push({ type: 'circle', x: 28, z: -12, r: 3.6 });
    world.colliders.push({ type: 'box', x: -16.5, z: -17, hw: 6.1, hd: 4.9, rot: 0.52 });

    const W = 11.2, D = 8.6, H = 4.4;

    const base = new THREE.Mesh(new THREE.BoxGeometry(W + 0.6, 0.55, D + 0.5), matStoneTex);
    base.position.y = -0.05; base.receiveShadow = true; base.castShadow = true;
    cabin.add(base);

    const w1 = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), matWood);
    w1.position.y = H / 2 + 0.2;
    w1.castShadow = true; w1.receiveShadow = true;
    cabin.add(w1);

    {
      const geo = new THREE.CylinderGeometry(0.26, 0.26, 0.52, 8);
      const inst = new THREE.InstancedMesh(geo, matLog, 36);
      const d = new THREE.Object3D();
      let n = 0;
      for (let lvl = 0; lvl < 9; lvl++) {
        const y = 0.5 + lvl * 0.5;
        const alongX = lvl % 2 === 0;
        for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
          if (alongX) {
            d.position.set(sx * (W / 2 + 0.16), y, sz * (D / 2 - 0.25));
            d.rotation.set(0, 0, Math.PI / 2);
          } else {
            d.position.set(sx * (W / 2 - 0.25), y, sz * (D / 2 + 0.16));
            d.rotation.set(Math.PI / 2, 0, 0);
          }
          d.scale.setScalar(1);
          d.updateMatrix(); inst.setMatrixAt(n++, d.matrix);
        }
      }
      inst.castShadow = true;
      cabin.add(inst);
    }

    {
      const s = new THREE.Shape();
      s.moveTo(-W / 2, 0); s.lineTo(W / 2, 0); s.lineTo(0, 3.3); s.lineTo(-W / 2, 0);
      const g = new THREE.ExtrudeGeometry(s, { depth: D, bevelEnabled: false });
      g.translate(0, 0, -D / 2);
      const m = new THREE.Mesh(g, matWoodDark);
      m.position.y = H + 0.2;
      m.castShadow = true; m.receiveShadow = true;
      cabin.add(m);
    }

    const ridgeY = H + 0.2 + 3.3;
    const roofAngle = Math.atan2(3.3, D / 2 + 0.9);
    for (const side of [1, -1]) {
      const panel = new THREE.Mesh(new THREE.BoxGeometry(W + 2.2, 0.26, 6.6), new THREE.MeshStandardMaterial({ color: 0x3a2c22, roughness: 0.9 }));
      panel.position.set(0, (ridgeY + H + 0.1) / 2 + 0.05, side * 2.75);
      panel.rotation.x = side * roofAngle;
      panel.castShadow = true; panel.receiveShadow = true;
      cabin.add(panel);

      const snow = new THREE.Mesh(new THREE.BoxGeometry(W + 2.35, 0.2, 6.7), matSnowFlat);
      snow.position.set(0, panel.position.y + 0.2 * Math.cos(roofAngle), side * (2.75 + 0.18 * Math.sin(roofAngle)));
      snow.rotation.x = side * roofAngle;
      snow.castShadow = true; snow.receiveShadow = true;
      cabin.add(snow);
    }
    {
      const beam = new THREE.Mesh(new THREE.BoxGeometry(W + 2.6, 0.3, 0.6), new THREE.MeshStandardMaterial({ color: 0x2f241c, roughness: 0.9 }));
      beam.position.set(0, ridgeY + 0.02, 0); beam.castShadow = true;
      cabin.add(beam);
      const cap = new THREE.Mesh(new THREE.BoxGeometry(W + 2.8, 0.24, 0.8), matSnowFlat);
      cap.position.set(0, ridgeY + 0.24, 0); cap.castShadow = true;
      cabin.add(cap);
    }

    {
      const geo = new THREE.ConeGeometry(0.055, 0.45, 5);
      const mat = new THREE.MeshStandardMaterial({ color: 0xd6ecff, roughness: 0.25, metalness: 0.05, transparent: true, opacity: 0.9 });
      const inst = new THREE.InstancedMesh(geo, mat, 26);
      const d = new THREE.Object3D();
      const R = mulberry32(17);
      for (let i = 0; i < 26; i++) {
        const sx = (i % 2 === 0 ? 1 : -1);
        d.position.set(-(W + 2) / 2 + (i / 25) * (W + 2), 4.32 + R() * 0.1, sx * 5.35);
        d.rotation.set(Math.PI, 0, 0);
        const s = 0.6 + R() * 1.1;
        d.scale.set(1, s, 1);
        d.updateMatrix(); inst.setMatrixAt(i, d.matrix);
      }
      cabin.add(inst);
    }

    {
      const ch = new THREE.Mesh(new THREE.BoxGeometry(1.35, 5.6, 1.35), matStoneTex);
      ch.position.set(-3.1, 6.9, -2.6);
      ch.castShadow = true; ch.receiveShadow = true;
      cabin.add(ch);
      const capSnow = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.26, 1.6), matSnowFlat);
      capSnow.position.set(-3.1, 9.75, -2.6); capSnow.castShadow = true;
      cabin.add(capSnow);
      for (let i = 0; i < 10; i++) {
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({
          map: smokeTex, transparent: true, opacity: 0, depthWrite: false, color: 0xdde9fb,
        }));
        const s = 0.5 + Math.random() * 0.5;
        sp.scale.set(s, s, 1);
        sp.position.set(-3.1 + (Math.random() - 0.5) * 0.3, 10.0, -2.6 + (Math.random() - 0.5) * 0.3);
        sp.userData = { seed: i / 10, speed: 0.5 + Math.random() * 0.25, sway: 0.3 + Math.random() * 0.5 };
        cabin.add(sp);
        smokePuffs.push(sp);
      }
    }

    const makeWindow = (w, h) => {
      const g = new THREE.Group();
      const pane = new THREE.Mesh(
        new THREE.PlaneGeometry(w, h),
        new THREE.MeshStandardMaterial({ color: 0x2a1d12, emissive: 0xffb45e, emissiveIntensity: 1.5, roughness: 1 })
      );
      pane.position.z = 0.01;
      g.add(pane);
      const frameMat = new THREE.MeshStandardMaterial({ color: 0x4b2f1c, roughness: 0.85 });
      const t = 0.13;
      const top = new THREE.Mesh(new THREE.BoxGeometry(w + t * 2, t, 0.12), frameMat); top.position.y = h / 2;
      const bot = top.clone(); bot.position.y = -h / 2;
      const lft = new THREE.Mesh(new THREE.BoxGeometry(t, h + t * 2, 0.12), frameMat); lft.position.x = -w / 2;
      const rgt = lft.clone(); rgt.position.x = w / 2;
      const midV = new THREE.Mesh(new THREE.BoxGeometry(t * 0.7, h, 0.1), frameMat);
      const midH = new THREE.Mesh(new THREE.BoxGeometry(w, t * 0.7, 0.1), frameMat);
      g.add(top, bot, lft, rgt, midV, midH);
      const sill = new THREE.Mesh(new THREE.BoxGeometry(w + 0.5, 0.14, 0.34), matSnowFlat);
      sill.position.set(0, -h / 2 - 0.12, 0.1);
      g.add(sill);
      return g;
    };
    for (const [x, y, z, ry] of [[-3.05, 2.65, D / 2 + 0.06, 0], [3.05, 2.65, D / 2 + 0.06, 0], [W / 2 + 0.06, 2.6, -1.3, Math.PI / 2]]) {
      const win = makeWindow(1.55, 1.45);
      win.position.set(x, y, z); win.rotation.y = ry;
      cabin.add(win);
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xffbe7a, transparent: true, opacity: 0.5,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      glow.scale.set(3.6, 3.2, 1);
      glow.position.set(x + (ry ? 0.35 : 0), y, z + (ry ? 0 : 0.28));
      cabin.add(glow);
      windowGlows.push(glow);
    }

    {
      const door = new THREE.Mesh(new THREE.BoxGeometry(1.55, 3.0, 0.14), matWoodDark);
      door.position.set(0.1, 1.72, D / 2 + 0.05);
      door.castShadow = true;
      cabin.add(door);
      const frame = new THREE.Mesh(new THREE.BoxGeometry(1.9, 3.2, 0.1), new THREE.MeshStandardMaterial({ color: 0x4a2e1a, roughness: 0.9 }));
      frame.position.set(0.1, 1.75, D / 2 - 0.01);
      cabin.add(frame);
      const round = new THREE.Mesh(new THREE.CircleGeometry(0.26, 20), new THREE.MeshStandardMaterial({ color: 0x3a2616, emissive: 0xffb45e, emissiveIntensity: 1.1 }));
      round.position.set(0.1, 2.45, D / 2 + 0.13);
      cabin.add(round);
      const knob = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 8), new THREE.MeshStandardMaterial({ color: 0xd9b06a, roughness: 0.35, metalness: 0.7 }));
      knob.position.set(0.72, 1.62, D / 2 + 0.14);
      cabin.add(knob);
      const wreath = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.09, 8, 18), new THREE.MeshStandardMaterial({ color: 0x2d5c3c, roughness: 0.9 }));
      wreath.position.set(0.1, 2.45, D / 2 + 0.16);
      cabin.add(wreath);
      const bow = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.16, 0.06), new THREE.MeshStandardMaterial({ color: 0xb5382f, roughness: 0.7 }));
      bow.position.set(0.1, 2.12, D / 2 + 0.18);
      cabin.add(bow);
      const step1 = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.2, 0.7), matWoodDark);
      step1.position.set(0.1, 0.12, D / 2 + 1.5); step1.receiveShadow = true; cabin.add(step1);
      const step2 = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.2, 0.6), matWoodDark);
      step2.position.set(0.1, -0.02, D / 2 + 2.05); step2.receiveShadow = true; cabin.add(step2);
    }

    {
      const deck = new THREE.Mesh(new THREE.BoxGeometry(7.0, 0.22, 2.6), matWoodDark);
      deck.position.set(0, 0.28, D / 2 + 1.25);
      deck.receiveShadow = true; deck.castShadow = true;
      cabin.add(deck);
      for (const sx of [-1, 1]) {
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, 2.5, 8), matLog);
        post.position.set(sx * 3.15, 1.6, D / 2 + 2.35);
        post.castShadow = true;
        cabin.add(post);
        const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.3, 0.24),
          new THREE.MeshStandardMaterial({ color: 0x2a1a0e, emissive: 0xffb765, emissiveIntensity: 1.5 }));
        lamp.position.set(sx * 3.15, 2.62, D / 2 + 2.35);
        cabin.add(lamp);
        const lampCap = new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.16, 4), new THREE.MeshStandardMaterial({ color: 0x2a1c10, roughness: 0.9 }));
        lampCap.position.set(sx * 3.15, 2.85, D / 2 + 2.35);
        lampCap.rotation.y = Math.PI / 4;
        cabin.add(lampCap);
        const gl = new THREE.Sprite(new THREE.SpriteMaterial({
          map: glowTex, color: 0xffc27a, transparent: true, opacity: 0.7,
          blending: THREE.AdditiveBlending, depthWrite: false,
        }));
        gl.scale.set(2.0, 2.0, 1);
        gl.position.copy(lamp.position);
        cabin.add(gl);
        windowGlows.push(gl);
      }
      const awn = new THREE.Mesh(new THREE.BoxGeometry(7.4, 0.18, 3.0), new THREE.MeshStandardMaterial({ color: 0x3a2c22, roughness: 0.9 }));
      awn.position.set(0, 2.92, D / 2 + 1.4);
      awn.rotation.x = 0.08;
      awn.castShadow = true;
      cabin.add(awn);
      const awnSnow = new THREE.Mesh(new THREE.BoxGeometry(7.5, 0.18, 3.05), matSnowFlat);
      awnSnow.position.set(0, 3.08, D / 2 + 1.4);
      awnSnow.rotation.x = 0.08;
      cabin.add(awnSnow);
      for (const sx of [-1, 1]) {
        const rail = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.12, 2.4), matLog);
        rail.position.set(sx * 3.15, 1.35, D / 2 + 1.25);
        cabin.add(rail);
        for (let i = 0; i < 4; i++) {
          const bal = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.9, 6), matLog);
          bal.position.set(sx * 3.15, 0.85, D / 2 + 0.25 + i * 0.62);
          cabin.add(bal);
        }
      }
      const bulbGeo = new THREE.SphereGeometry(0.055, 6, 5);
      const bulbMat = new THREE.MeshStandardMaterial({ color: 0xfff0cf, emissive: 0xffcf8f, emissiveIntensity: 2.4 });
      const bulbs = new THREE.InstancedMesh(bulbGeo, bulbMat, 26);
      const d = new THREE.Object3D();
      let n = 0;
      for (const sx of [-1, 1]) {
        for (let i = 0; i < 13; i++) {
          const t = i / 12;
          const x = sx * lerp(3.15, 5.4, t);
          const sag = Math.sin(t * Math.PI) * 0.42;
          const y = lerp(2.6, 3.9, t) - sag;
          const z = lerp(D / 2 + 2.35, D / 2 + 0.12, t);
          d.position.set(x, y, z);
          d.scale.setScalar(1);
          d.updateMatrix(); bulbs.setMatrixAt(n++, d.matrix);
        }
      }
      cabin.add(bulbs);
    }

    {
      const g = new THREE.CylinderGeometry(0.16, 0.16, 1.3, 7);
      const inst = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: 0x7a4c2a, roughness: 0.9 }), 12);
      const d = new THREE.Object3D();
      let n = 0;
      for (let row = 0; row < 3; row++) {
        for (let i = 0; i < 4; i++) {
          d.position.set(-6.6 + i * 0.34, 0.2 + row * 0.3, D / 2 + 0.6 + (row % 2) * 0.10);
          d.rotation.set(0, 0, Math.PI / 2);
          d.rotation.y = 0.15;
          d.updateMatrix(); inst.setMatrixAt(n++, d.matrix);
        }
      }
      inst.castShadow = true;
      cabin.add(inst);
    }

    for (let i = 0; i < 5; i++) {
      const mound = new THREE.Mesh(new THREE.SphereGeometry(1.1 + Math.random() * 0.4, 10, 8), matSnowFlat);
      mound.scale.set(1, 0.32, 0.6);
      mound.position.set(-5 + i * 2.5, 4.5, D / 2 + 0.2);
      cabin.add(mound);
    }

    world.cabin = cabin;

    /* 2026-12-17 경량화 — 문 앞 porch(18/14)를 이 하나로 합쳤다.
       오두막 앞을 밝히는 두 점광원이 7m 안에 겹쳐 있어 하나로 줄이고, 문 앞(파사드 밖)으로
       옮겨 세기를 맞췄다(밤/낮 문가 밝기 비교로 확인: before 와 ±3% 이내). */
    const cl = new THREE.PointLight(0xffbb70, 26, 28, 2);
    cl.position.set(0, 3.05, 4.6);
    cabin.add(cl);
    world.cabinLight = cl;

    // 오두막 입구 월드 좌표
    const doorLocal = new THREE.Vector3(0.1, 0, D / 2 + 2.8);
    doorLocal.applyAxisAngle(new THREE.Vector3(0, 1, 0), cabin.rotation.y);
    world.cabinDoorPos = new THREE.Vector3(
      cabin.position.x + doorLocal.x,
      groundHeight(cabin.position.x + doorLocal.x, cabin.position.z + doorLocal.z),
      cabin.position.z + doorLocal.z
    );

    const gableWin = new THREE.Mesh(
      new THREE.CircleGeometry(0.42, 20),
      new THREE.MeshStandardMaterial({ color: 0x3a2616, emissive: 0xffb45e, emissiveIntensity: 1.7 })
    );
    gableWin.position.set(0, 6.0, D / 2 + 0.03);
    cabin.add(gableWin);
    const gableRing = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.06, 6, 20), new THREE.MeshStandardMaterial({ color: 0x4b2f1c, roughness: 0.9 }));
    gableRing.position.copy(gableWin.position);
    cabin.add(gableRing);
  }

  /* ---------------------------------------------------- 오두막 실내: 한음이 방 */
  {
    const ROOM_Y = 120;
    const room = new THREE.Group();
    room.position.set(0, ROOM_Y, 0);
    scene.add(room);
    world.cabinRoom = room;
    world.roomOriginY = ROOM_Y;
    world.roomDoorPos = new THREE.Vector3(-3.4, ROOM_Y, 18.8);
    world.roomFrames = [];

    const RW = 52.0, RD = 40.0, RH = 12.0;
    const rFloorMat = new THREE.MeshStandardMaterial({ color: 0x7b4e2d, roughness: 0.78 });
    // 심플한 세로 스트라이프 + 웨인스코팅 벽지 텍스처
    const wallCv = document.createElement('canvas');
    wallCv.width = 256; wallCv.height = 256;
    const wctx = wallCv.getContext('2d');
    wctx.fillStyle = '#533422'; wctx.fillRect(0, 0, 256, 256);
    wctx.fillStyle = 'rgba(255, 224, 185, 0.06)';
    for (let x = 0; x < 256; x += 32) wctx.fillRect(x, 0, 12, 256);
    wctx.fillStyle = '#3b2214'; wctx.fillRect(0, 196, 256, 60);
    wctx.fillStyle = 'rgba(255, 210, 110, 0.25)'; wctx.fillRect(0, 194, 256, 4);
    const wallTex = new THREE.CanvasTexture(wallCv);
    wallTex.wrapS = wallTex.wrapT = THREE.RepeatWrapping;
    wallTex.repeat.set(12, 1);
    wallTex.colorSpace = THREE.SRGBColorSpace;
    const rWallMat = new THREE.MeshStandardMaterial({ map: wallTex, roughness: 0.86 });

    // 바닥 큰 양탄자 텍스처
    const carpCv = document.createElement('canvas');
    carpCv.width = 256; carpCv.height = 256;
    const cctx = carpCv.getContext('2d');
    cctx.fillStyle = '#7e2432'; cctx.fillRect(0, 0, 256, 256);
    cctx.strokeStyle = 'rgba(255, 218, 130, 0.35)'; cctx.lineWidth = 6;
    cctx.strokeRect(10, 10, 236, 236);
    cctx.strokeStyle = 'rgba(255, 240, 210, 0.14)'; cctx.lineWidth = 2;
    for (let i = 32; i < 256; i += 32) {
      cctx.beginPath(); cctx.moveTo(i, 16); cctx.lineTo(i, 240); cctx.stroke();
      cctx.beginPath(); cctx.moveTo(16, i); cctx.lineTo(240, i); cctx.stroke();
    }
    const carpTex = new THREE.CanvasTexture(carpCv);
    carpTex.wrapS = carpTex.wrapT = THREE.RepeatWrapping;
    carpTex.repeat.set(4, 3);
    carpTex.colorSpace = THREE.SRGBColorSpace;
    const rTrimMat = new THREE.MeshStandardMaterial({ color: 0x2f1c10, roughness: 0.85 });
    const rCreamMat = new THREE.MeshStandardMaterial({ color: 0xf7efe4, roughness: 0.9 });
    const rPinkMat = new THREE.MeshStandardMaterial({ color: 0xe87b9e, roughness: 0.82 });
    const rGoldMat = new THREE.MeshStandardMaterial({ color: 0xffd264, metalness: 0.55, roughness: 0.3 });

    // 바닥 & 천장 & 4면 벽
    const floor = new THREE.Mesh(new THREE.BoxGeometry(RW, 0.25, RD), rFloorMat);
    floor.position.set(0, -0.12, 0);
    floor.receiveShadow = true;
    room.add(floor);

    const ceil = new THREE.Mesh(new THREE.BoxGeometry(RW, 0.25, RD), rTrimMat);
    ceil.position.set(0, RH, 0);
    room.add(ceil);

    const wallN = new THREE.Mesh(new THREE.PlaneGeometry(RW, RH), rWallMat);
    wallN.position.set(0, RH / 2, -RD / 2);
    room.add(wallN);

    /* ♨️ am103 #1 — 남쪽 벽(z=+20) 가운데를 넓게 열어(찜질방 확장 별관 입구): 좌/우 벽 조각 + 개구부 위 헤더.
       UV 를 조각 폭 비율로 잘라 벽지 무늬가 원래 벽과 똑같은 간격으로 이어진다. */
    const S_OPEN_X0 = 16.0, S_OPEN_X1 = 20.6, S_OPEN_H = 3.9;   // ♨ am103 #22 — 아담한 입구 아치(폭 4.6m · 높이 3.9m) 최대한 왼쪽(동쪽 x=18.3) 자리
    {
      const wallSPiece = (xa, xb, ya, yb) => {
        const gw = xb - xa, gh = yb - ya;
        const geo = new THREE.PlaneGeometry(gw, gh);
        const u0 = (xa + RW / 2) / RW, u1 = (xb + RW / 2) / RW;
        const uv = geo.attributes.uv;
        for (let i = 0; i < uv.count; i++) uv.setX(i, u0 + uv.getX(i) * (u1 - u0));
        uv.needsUpdate = true;
        const m = new THREE.Mesh(geo, rWallMat);
        m.position.set((xa + xb) / 2, (ya + yb) / 2, RD / 2);
        m.rotation.y = Math.PI;
        room.add(m);
        return m;
      };
      wallSPiece(-RW / 2, S_OPEN_X0, 0, RH);                    // 서쪽(왼) 벽 조각
      wallSPiece(S_OPEN_X1, RW / 2, 0, RH);                     // 동쪽(오른) 벽 조각
      wallSPiece(S_OPEN_X0, S_OPEN_X1, S_OPEN_H, RH);           // 개구부 위 헤더
    }

    const wallW = new THREE.Mesh(new THREE.PlaneGeometry(RD, RH), rWallMat);
    wallW.position.set(-RW / 2, RH / 2, 0);
    wallW.rotation.y = Math.PI / 2;
    room.add(wallW);

    const wallE = new THREE.Mesh(new THREE.PlaneGeometry(RD, RH), rWallMat);
    wallE.position.set(RW / 2, RH / 2, 0);
    wallE.rotation.y = -Math.PI / 2;
    room.add(wallE);

    // 홀 전체 바닥을 감싸는 대형 양탄자
    const hallCarpet = new THREE.Mesh(
      new THREE.BoxGeometry(RW - 8.0, 0.02, RD - 7.0),
      new THREE.MeshStandardMaterial({ map: carpTex, roughness: 0.94 })
    );
    hallCarpet.position.set(0, 0.012, 0);
    room.add(hallCarpet);

    // 포근한 원형 러그
    const rugOuter = new THREE.Mesh(new THREE.CylinderGeometry(8.5, 8.5, 0.03, 40), rCreamMat);
    rugOuter.position.set(0, 0.02, 0.2);
    room.add(rugOuter);
    const rugInner = new THREE.Mesh(new THREE.CylinderGeometry(6.5, 6.5, 0.035, 40), new THREE.MeshStandardMaterial({ color: 0xb63f52, roughness: 0.95 }));
    rugInner.position.set(0, 0.025, 0.2);
    room.add(rugInner);

    // 가운데 큰 원형 테이블 + 의자 13개 (다 같이 앉아 채팅!)
    /* 가운데 테이블 — X축으로 길쭉한 타원 상판 (rx 5.0 · rz 3.2) */
    const TBL_RX = 5.0, TBL_RZ = 3.21;
    const tblTop = new THREE.Mesh(new THREE.CylinderGeometry(TBL_RZ, TBL_RZ, 0.16, 40), rTrimMat);
    tblTop.scale.set(TBL_RX / TBL_RZ, 1, 1);
    tblTop.position.set(0, 0.92, 0.2);
    room.add(tblTop);
    const tblLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.9, 0.88, 16), rTrimMat);
    tblLeg.scale.set(1.25, 1, 1);
    tblLeg.position.set(0, 0.44, 0.2);
    room.add(tblLeg);
    // 테이블 위 크리스마스 리스 + 3구 캔들 센터피스 + 따뜻한 불빛
    const tblWreath = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.11, 8, 22), new THREE.MeshStandardMaterial({ color: 0x1f5c36, roughness: 0.85 }));
    tblWreath.rotation.x = Math.PI / 2;
    tblWreath.position.set(0, 1.04, 0.2);
    room.add(tblWreath);
    const tblGoldRing = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.34, 0.05, 18), rGoldMat);
    tblGoldRing.position.set(0, 1.02, 0.2);
    room.add(tblGoldRing);
    for (const [cx, cz, ch, col] of [[-0.14, 0.14, 0.36, 0xd43844], [0.15, 0.16, 0.28, 0xf7efe4], [0.0, 0.34, 0.22, 0x2f7a49]]) {
      const cd = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.072, ch, 12), new THREE.MeshStandardMaterial({ color: col, roughness: 0.6 }));
      cd.position.set(cx, 1.04 + ch / 2, cz);
      room.add(cd);
      const fl = new THREE.Mesh(new THREE.ConeGeometry(0.038, 0.11, 7), new THREE.MeshBasicMaterial({ color: 0xffcf56 }));
      fl.position.set(cx, 1.04 + ch + 0.06, cz);
      room.add(fl);
    }

    // 도자기 티팟 (리스 옆) + 8인분 머그컵·받침접시
    const teapot = new THREE.Group();
    teapot.position.set(0.68, 1.0, 0.42);
    const tpBody = new THREE.Mesh(new THREE.SphereGeometry(0.22, 14, 12), rCreamMat);
    tpBody.scale.set(1, 0.85, 1);
    tpBody.position.y = 0.19;
    teapot.add(tpBody);
    const tpLid = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.12, 0.06, 12), rGoldMat);
    tpLid.position.y = 0.37;
    teapot.add(tpLid);
    const tpKnob = new THREE.Mesh(new THREE.SphereGeometry(0.04, 8, 8), rGoldMat);
    tpKnob.position.y = 0.42;
    teapot.add(tpKnob);
    const tpSpout = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.055, 0.22, 8), rCreamMat);
    tpSpout.position.set(0.2, 0.22, 0);
    tpSpout.rotation.z = -0.85;
    teapot.add(tpSpout);
    const tpHandle = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.028, 6, 12, Math.PI), rGoldMat);
    tpHandle.position.set(-0.2, 0.2, 0);
    tpHandle.rotation.z = Math.PI / 2;
    teapot.add(tpHandle);
    room.add(teapot);

    const teaLiquidMat = new THREE.MeshStandardMaterial({ color: 0x6b3a1e, roughness: 0.25 });
    for (let m = 0; m < 18; m++) {
      const ma = (m / 18) * Math.PI * 2;
      const mx = Math.cos(ma) * 4.05;
      const mz = 0.2 + Math.sin(ma) * 2.28;
      const saucer = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.12, 0.025, 14), rCreamMat);
      saucer.position.set(mx, 1.01, mz);
      room.add(saucer);
      const cupCol = m % 2 === 0 ? rCreamMat : rPinkMat;
      const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.08, 0.16, 12), cupCol);
      mug.position.set(mx, 1.1, mz);
      room.add(mug);
      const tea = new THREE.Mesh(new THREE.CylinderGeometry(0.082, 0.082, 0.01, 10), teaLiquidMat);
      tea.position.set(mx, 1.165, mz);
      room.add(tea);
      const mHandle = new THREE.Mesh(new THREE.TorusGeometry(0.05, 0.016, 6, 10, Math.PI), cupCol);
      mHandle.position.set(mx + Math.cos(ma) * 0.095, 1.1, mz + Math.sin(ma) * 0.095);
      mHandle.rotation.y = -ma;
      mHandle.rotation.z = -Math.PI / 2;
      room.add(mHandle);
    }

    world.roomChairs = [];
    for (let c = 0; c < 18; c++) {
      const ang = (c / 18) * Math.PI * 2;
      const cx = Math.cos(ang) * 5.85;
      const cz = 0.2 + Math.sin(ang) * 4.06;
      const ch = new THREE.Group();
      ch.position.set(cx, 0, cz);
      ch.rotation.y = Math.atan2(-cx, 0.2 - cz);
      const seat = new THREE.Mesh(new THREE.BoxGeometry(0.74, 0.1, 0.74), rFloorMat);
      seat.position.y = 0.52;
      ch.add(seat);
      const back = new THREE.Mesh(new THREE.BoxGeometry(0.74, 0.65, 0.1), rTrimMat);
      back.position.set(0, 0.86, -0.32);
      ch.add(back);
      for (const sx of [-0.28, 0.28]) for (const sz of [-0.28, 0.28]) {
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.52, 6), rTrimMat);
        leg.position.set(sx, 0.26, sz);
        ch.add(leg);
      }
      room.add(ch);
      world.roomChairs.push({
        pos: new THREE.Vector3(cx, ROOM_Y, cz),
        yaw: Math.atan2(-cx, 0.2 - cz),
      });
    }

    // 추가 테이블 — am38: 앞쪽 작은 원형 테이블 2개(-13,8 · 13,8) 제거, 뒤쪽 1개만 유지
    const extraTableCenters = [[-14.0, -9.5]];
    world.extraTableCenters = extraTableCenters;
    extraTableCenters.forEach(([tx, tz]) => {
      const etTop = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.05, 0.15, 24), rTrimMat);
      etTop.position.set(tx, 0.92, tz);
      room.add(etTop);
      const etLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.5, 0.88, 12), rTrimMat);
      etLeg.position.set(tx, 0.44, tz);
      room.add(etLeg);
      const ew = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.08, 7, 18), new THREE.MeshStandardMaterial({ color: 0x1f5c36, roughness: 0.85 }));
      ew.rotation.x = Math.PI / 2;
      ew.position.set(tx, 1.03, tz);
      room.add(ew);
      const ec = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.065, 0.3, 10), new THREE.MeshStandardMaterial({ color: 0xd43844, roughness: 0.6 }));
      ec.position.set(tx, 1.18, tz);
      room.add(ec);
      const efl = new THREE.Mesh(new THREE.ConeGeometry(0.036, 0.1, 6), new THREE.MeshBasicMaterial({ color: 0xffcf56 }));
      efl.position.set(tx, 1.38, tz);
      room.add(efl);
      const etp = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 10), rCreamMat);
      etp.position.set(tx + 0.55, 1.14, tz + 0.25);
      room.add(etp);
      for (let c = 0; c < 6; c++) {
        const ang = (c / 6) * Math.PI * 2;
        const cx = tx + Math.cos(ang) * 2.85;
        const cz = tz + Math.sin(ang) * 2.85;
        const ch = new THREE.Group();
        ch.position.set(cx, 0, cz);
        ch.rotation.y = Math.atan2(tx - cx, tz - cz);
        const seat = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.1, 0.95), rFloorMat);
        seat.position.y = 0.52; ch.add(seat);
        const back = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.65, 0.1), rTrimMat);
        back.position.set(0, 0.85, -0.43); ch.add(back);
        for (const sx of [-0.36, 0.36]) for (const sz of [-0.36, 0.36]) {
          const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.52, 6), rTrimMat);
          leg.position.set(sx, 0.26, sz); ch.add(leg);
        }
        room.add(ch);
        world.roomChairs.push({
          pos: new THREE.Vector3(cx, ROOM_Y, cz),
          yaw: Math.atan2(tx - cx, tz - cz),
        });
      }
    });

    // am38 — 💃 댄스 플로어(미러볼·원형 무대·디스코 조명) 제거. 옛 무대 자리(14,-9)는 태양이 전용 코너로 쓴다.
    world.danceStagePos = null;
    world.mirrorBall = null;
    world.stageGlow = null;

    // 실내 조명 (따뜻한 샹들리에 + 벽난로 빛)
    /* am53 #6 — 윤승 님 "오두막 좀더 아늑하게" / "조명만 점 바꿀까": 1층 오두막 실내 주조명만 살짝 더 따뜻한 호박빛으로
       (0xffe1b5 → 0xffc98c · 85 → 78) + 벽난로 앞 잔불 온기(roomHearthGlow) 추가.
       광장·2층 다락방 전용 조명(ambAttic · setAtticLights · ATTIC_EXPOSURE)은 그대로 */
    /* 🕯️ am100 #9 — 2안 · 저녁 벽난로 무드 약 -30% (윤승 님 IMG_7417 대비 -30% 확정):
       주조명 호박빛을 78 → 54(약 ×0.69) 로 차분하게 낮추고 조금 더 깊은 앰버(0xffc98c → 0xffbf7e),
       벽난로 잔불 온기는 살짝 올려(14 → 19) 불 주변에 따뜻한 초점을 준다.
       노란 트리·캐릭터·러그·액자는 자기 발광/벽난로 빛으로 그대로 잘 보인다. */
    const ambRoom = new THREE.PointLight(0xffbf7e, 23, 78, 1.3);   // 🔅 am103 #22 — 윤승 님 "좀더어둡게해줘": 36 → 23 (은은한 벽난로 무드)
    ambRoom.position.set(0, 9.5, 0);
    room.add(ambRoom);
    world.roomAmbLight = ambRoom;

    const roomFireLight = new THREE.PointLight(0xff8e3c, 34, 22, 1.5);
    roomFireLight.position.set(0, 1.2, -RD / 2 + 2.2);
    roomFireLight.visible = false;   // 벽난로를 끈 상태에서는 셰이더 광원 목록에서 제외
    room.add(roomFireLight);
    world.roomFireLight = roomFireLight;
    /* am53 #6 — 난로 앞 은은한 호박빛 온기(벽난로 불을 꺼도 남아 있는 잔불 감성) — 1층 오두막 전용 · 아주 약하게 */
    const roomHearthGlow = new THREE.PointLight(0xff9648, 19, 20, 1.8);   /* am100 #9 — 저녁 벽난로 무드: 잔불 온기 14 → 19 */
    roomHearthGlow.position.set(0, 1.1, -RD / 2 + 3.0);
    room.add(roomHearthGlow);
    world.roomHearthGlow = roomHearthGlow;

    // 북쪽 벽 중앙 벽난로
    const fpBase = new THREE.Mesh(new THREE.BoxGeometry(2.8, 2.2, 0.9), matStoneTex);
    fpBase.position.set(0, 1.1, -RD / 2 + 0.52);
    room.add(fpBase);
    const fpHole = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.2, 0.5), new THREE.MeshBasicMaterial({ color: 0x160b07 }));
    fpHole.position.set(0, 0.65, -RD / 2 + 0.78);
    room.add(fpHole);
    const fpFlame = new THREE.Mesh(new THREE.ConeGeometry(0.38, 0.85, 7), new THREE.MeshBasicMaterial({ color: 0xff7b26 }));
    fpFlame.position.set(0, 0.56, -RD / 2 + 0.85);
    fpFlame.visible = false;
    room.add(fpFlame);
    world.roomFlame = fpFlame;
    world.roomFireOn = false;
    world.roomFireplacePos = new THREE.Vector3(0, ROOM_Y, -RD / 2 + 1.8);
    const fpMantel = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.18, 1.08), rTrimMat);
    fpMantel.position.set(0, 2.26, -RD / 2 + 0.56);
    room.add(fpMantel);
    // 벽난로 위 크리스마스 양말 2개 & 별 장식
    for (const [sx, col] of [[-0.85, 0xd93848], [0.85, 0x3a8c58]]) {
      const sock = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.42, 0.08), new THREE.MeshStandardMaterial({ color: col, roughness: 0.85 }));
      sock.position.set(sx, 2.02, -RD / 2 + 1.04);
      room.add(sock);
    }
    const mantelStar = new THREE.Mesh(new THREE.OctahedronGeometry(0.22, 0), rGoldMat);
    mantelStar.position.set(0, 2.6, -RD / 2 + 0.6);
    room.add(mantelStar);

    // 서쪽 벽: 포근한 한음이 침대 + 협탁 무드등
    const bedFrame = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.45, 3.6), rTrimMat);
    bedFrame.position.set(-RW / 2 + 1.55, 0.25, -1.0);
    room.add(bedFrame);
    const mattress = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.35, 3.4), rCreamMat);
    mattress.position.set(-RW / 2 + 1.55, 0.62, -1.0);
    room.add(mattress);
    const blanket = new THREE.Mesh(new THREE.BoxGeometry(2.44, 0.22, 2.2), new THREE.MeshStandardMaterial({ color: 0x7cb3e8, roughness: 0.88 }));
    blanket.position.set(-RW / 2 + 1.55, 0.76, -0.38);
    room.add(blanket);
    const pillow = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.22, 0.68), rPinkMat);
    pillow.position.set(-RW / 2 + 1.55, 0.88, -2.25);
    room.add(pillow);
    world.roomBedPos = new THREE.Vector3(-RW / 2 + 1.55, ROOM_Y, -1.0);
    /* 2026-12-23 pm10 윤승 님 — "침대에 누우면 이불덮게해줘" · "지금 살짝 베개에 파묻혀잇음":
       main.js 가 누운 자세일 때 이불(blanket)을 몸 위로 올리고, 일어나면 원래 자리로 내린다 */
    world.roomBedBlanket = blanket;
    world.roomBedPillow = pillow;
    /* am36 — 침대 5연속 탭(관리자 모드 트리거)용 투명 히트박스 */
    {
      const bedHit = new THREE.Mesh(new THREE.BoxGeometry(2.5, 1.35, 3.5), new THREE.MeshBasicMaterial({ visible: false }));
      bedHit.position.set(-RW / 2 + 1.55, 0.95, -1.0);
      bedHit.name = 'roomBedHit';
      bedHit.userData.isRoomBedHit = true;
      room.add(bedHit);
      world.roomBedHit = bedHit;
    }
    world.roomBedBlanketRest = { x: blanket.position.x, y: blanket.position.y, z: blanket.position.z };
    /* 2026-12-26 am32 — [#146494] 누웠을 때 이불이 둥둥 떠 보이던 문제:
       기존 이불(roomBedBlanket)은 두께 0.22 의 딱딱한 상자라, 누운 자세에서 y=1.50 으로 올리면
       매트리스(윗면 0.795)와 몸 사이에 0.5~0.6m 공중에 떠 있었다.
       → 누운 동안에는 상자 이불을 숨기고, 턱 아래부터 발끝·매트리스까지 몸을 따라 흐르는
         '덮인 이불'(roomBedQuilt)을 보여 준다. 가운데는 몸 위에 얹히고 양옆은 매트리스 위로 흘러내린다. */
    {
      const Q_BX = -RW / 2 + 1.55, Q_BZ = -1.0;       // 침대 중심 (roomBedPos 와 같은 x·z)
      /* am36 — 윤승 님 "침대에 누웠을 때 이불이 너무 얼굴까지 다 덮어져서 좀 밑으로 내려줘":
         이불 상단(QZ0)을 -0.98(턱·얼굴) → -0.62(가슴·어깨선)로 내리고 능선 높이도 그 지점(1.58)에서 시작한다 */
      /* am38 — 윤승 님 "발쪽 끝 길이만 매트리스 끝단까지 길게 연장":
         가슴 아래 시작(QZ0)과 곡선은 그대로, 발쪽 끝(QZ1)만 매트리스 끝단(bedPos.z + 1.70)까지 늘린다 */
      const QZ0 = -0.62, QZ1 = 1.70;                   // bedPos.z 기준 dz (가슴/어깨선 ~ 매트리스 끝단)
      const Q_HALF = 1.14;                             // 이불 반폭 (매트리스 반폭 1.20)
      const Q_RIDGE_HALF = 0.50;                       // 몸 위 평평한 부분 반폭
      const Q_EDGE_Y = 0.84;                           // 매트리스 윗면(0.795) + 이불 두께감
      /* 몸(누운 자세 · root y 1.02 · rot.x -π/2+0.34) 윗면을 실측(정점 스캔)해서 뽑은 능선 높이 */
      const ridgeKeys = [[-0.62, 1.58], [-0.42, 1.60], [-0.22, 1.42], [-0.02, 1.30], [0.14, 1.22]];
      const ridgeAt = (dz) => {
        if (dz <= ridgeKeys[0][0]) return ridgeKeys[0][1];
        for (let i = 1; i < ridgeKeys.length; i++) {
          if (dz <= ridgeKeys[i][0]) {
            const a = ridgeKeys[i - 1], b = ridgeKeys[i];
            const t = (dz - a[0]) / (b[0] - a[0]);
            return a[1] + (b[1] - a[1]) * t;
          }
        }
        /* 발끝 너머: 몸 높이에서 매트리스로 부드럽게 내려앉는다 */
        const u = clamp((dz - 0.14) / 0.16, 0, 1);
        return Q_EDGE_Y + (ridgeKeys[ridgeKeys.length - 1][1] - Q_EDGE_Y) * (0.5 + 0.5 * Math.cos(Math.PI * u));
      };
      const NX = 21, NZ = 26;
      const qPos = new Float32Array((NX + 1) * (NZ + 1) * 3);
      const qIdx = [];
      let qk = 0;
      for (let iz = 0; iz <= NZ; iz++) {
        const dz = QZ0 + (QZ1 - QZ0) * (iz / NZ);
        const ry = ridgeAt(dz);
        for (let ix = 0; ix <= NX; ix++) {
          const x = -Q_HALF + 2 * Q_HALF * (ix / NX);
          const u = clamp((Math.abs(x) - Q_RIDGE_HALF) / (Q_HALF - Q_RIDGE_HALF), 0, 1);
          const b = 0.5 + 0.5 * Math.cos(Math.PI * u);
          const ripple = 0.016 * Math.sin(dz * 9 + x * 3.1) * b;     // 살짝 주름
          qPos[qk++] = x; qPos[qk++] = Q_EDGE_Y + (ry - Q_EDGE_Y) * b + ripple; qPos[qk++] = dz;
        }
      }
      for (let iz = 0; iz < NZ; iz++) for (let ix = 0; ix < NX; ix++) {
        const a = iz * (NX + 1) + ix, b2 = a + 1, c = a + NX + 1, d2 = c + 1;
        qIdx.push(a, c, b2, b2, c, d2);
      }
      const qGeo = new THREE.BufferGeometry();
      qGeo.setAttribute('position', new THREE.BufferAttribute(qPos, 3));
      qGeo.setIndex(qIdx);
      qGeo.computeVertexNormals();
      const quilt = new THREE.Group();
      quilt.position.set(Q_BX, 0, Q_BZ);
      const qMat = new THREE.MeshStandardMaterial({ color: 0x7cb3e8, roughness: 0.88, side: THREE.DoubleSide });
      const qMesh = new THREE.Mesh(qGeo, qMat);
      qMesh.receiveShadow = true; qMesh.castShadow = false;
      quilt.add(qMesh);
      /* 가슴선에 접힌 이불 끝단 — 말아 놓은 둥근 테두리 (몸 위 평평한 폭만큼) */
      const qHem = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 1.12, 12), qMat);
      qHem.rotation.z = Math.PI / 2;
      qHem.position.set(0, 1.58, -0.62);
      quilt.add(qHem);
      quilt.visible = false;
      room.add(quilt);
      world.roomBedQuilt = quilt;
    }
        const headBoard = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.3, 0.18), rTrimMat);
    headBoard.position.set(-RW / 2 + 1.55, 0.88, -2.75);
    room.add(headBoard);

    const stand = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.72, 0.9), rTrimMat);
    stand.position.set(-RW / 2 + 0.75, 0.36, 1.45);
    room.add(stand);
    const lampShade = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.35, 10), new THREE.MeshStandardMaterial({ color: 0xfff0c8, emissive: 0xffc66e, emissiveIntensity: 0.8 }));
    lampShade.position.set(-RW / 2 + 0.75, 1.05, 1.45);
    room.add(lampShade);

    // 동쪽 벽: 아늑한 소파 + 미니 트리
    world.roomSofaPos = new THREE.Vector3(RW / 2 - 2.90, ROOM_Y, 0.6);
    world.roomSofaSeats = [
      new THREE.Vector3(RW / 2 - 2.85, ROOM_Y, -1.15),
      new THREE.Vector3(RW / 2 - 2.85, ROOM_Y, 0.6),
      new THREE.Vector3(RW / 2 - 2.85, ROOM_Y, 2.35),
    ];
    const sofaMat = new THREE.MeshStandardMaterial({ color: 0xa63c48, roughness: 0.85 });
    const sofaBackMat = new THREE.MeshStandardMaterial({ color: 0x8e303b, roughness: 0.85 });
    const sofaSeat = new THREE.Mesh(new THREE.BoxGeometry(1.45, 0.55, 5.8), sofaMat);
    sofaSeat.position.set(RW / 2 - 2.45, 0.35, 0.6);
    room.add(sofaSeat);
    const sofaBack = new THREE.Mesh(new THREE.BoxGeometry(0.32, 1.15, 5.8), sofaBackMat);
    sofaBack.position.set(RW / 2 - 1.85, 0.78, 0.6);
    room.add(sofaBack);
    for (const az of [-2.22, 3.42]) {
      const arm = new THREE.Mesh(new THREE.BoxGeometry(1.45, 0.82, 0.28), sofaBackMat);
      arm.position.set(RW / 2 - 2.45, 0.48, az);
      room.add(arm);
    }
    const miniTreeTrunk = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 0.55, 8), matLog);
    miniTreeTrunk.position.set(RW / 2 - 1.2, 0.28, -3.4);
    room.add(miniTreeTrunk);
    for (let lv = 0; lv < 3; lv++) {
      const cone = new THREE.Mesh(new THREE.ConeGeometry(0.95 - lv * 0.22, 1.15, 9), new THREE.MeshStandardMaterial({ color: 0x1e5c38, roughness: 0.85 }));
      cone.position.set(RW / 2 - 1.2, 0.95 + lv * 0.65, -3.4);
      room.add(cone);
    }
    const miniStar = new THREE.Mesh(new THREE.OctahedronGeometry(0.18, 0), rGoldMat);
    miniStar.position.set(RW / 2 - 1.2, 2.9, -3.4);
    room.add(miniStar);

    // 천장 샹들리에 3개
    for (const cx of [-13, 0, 13]) {
      const chGrp = new THREE.Group();
      chGrp.position.set(cx, RH - 0.4, 0);
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 2.0, 8), rGoldMat);
      rod.position.y = -1.0; chGrp.add(rod);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(1.5, 0.08, 8, 24), rGoldMat);
      ring.rotation.x = Math.PI / 2; ring.position.y = -2.0; chGrp.add(ring);
      for (let b = 0; b < 8; b++) {
        const ba = (b / 8) * Math.PI * 2;
        const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 8), new THREE.MeshBasicMaterial({ color: 0xfff0b8 }));
        bulb.position.set(Math.cos(ba) * 1.5, -1.85, Math.sin(ba) * 1.5);
        chGrp.add(bulb);
      }
      room.add(chGrp);
    }

    // 북쪽 벽 책장 2개 (벽난로 양옆)
    for (const bx of [-16.5, 16.5]) {
      const shelf = new THREE.Mesh(new THREE.BoxGeometry(4.2, 5.2, 1.0), rTrimMat);
      shelf.position.set(bx, 2.6, -RD / 2 + 0.65);
      room.add(shelf);
      const bookCols = [0xc9424b, 0x3b78b5, 0xe8b948, 0x3e8c5e, 0xf2e4cf];
      for (let row = 0; row < 4; row++) {
        for (let k = 0; k < 7; k++) {
          const bk = new THREE.Mesh(
            new THREE.BoxGeometry(0.42, 0.72 + (k % 3) * 0.12, 0.65),
            new THREE.MeshStandardMaterial({ color: bookCols[(row + k) % bookCols.length], roughness: 0.75 })
          );
          bk.position.set(bx - 1.5 + k * 0.5, 0.8 + row * 1.15, -RD / 2 + 0.85);
          room.add(bk);
        }
      }
    }

    // 왼쪽 앞 그랜드 피아노 코너 (-18.5, 12.5)
    const piano = new THREE.Group();
    piano.position.set(-18.5, 0, 12.5);
    piano.rotation.y = 0.55;
    const pBody = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.7, 2.6), new THREE.MeshStandardMaterial({ color: 0x16141a, roughness: 0.25, metalness: 0.3 }));
    pBody.position.y = 1.25; piano.add(pBody);
    const pKeys = new THREE.Mesh(new THREE.BoxGeometry(3.1, 0.14, 0.55), rCreamMat);
    pKeys.position.set(0, 1.2, 1.45); piano.add(pKeys);
    for (const [lx, lz] of [[-1.4, -1.0], [1.4, -1.0], [0, 1.1]]) {
      const pLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.08, 1.2, 8), new THREE.MeshStandardMaterial({ color: 0x16141a }));
      pLeg.position.set(lx, 0.6, lz); piano.add(pLeg);
    }
    const pBench = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.65, 0.7), rTrimMat);
    pBench.position.set(0, 0.33, 2.25); piano.add(pBench);
    room.add(piano);
    world.roomPianoPos = new THREE.Vector3(-18.5 + Math.sin(0.55) * 2.25, ROOM_Y, 12.5 + Math.cos(0.55) * 2.25);
    world.roomPianoYaw = 0.55 + Math.PI;

    // 4개 구석 대형 크리스마스 트리 + 선물 상자 (터치 시 색깔 변경!)
    world.roomTrees = [];
    const treeCols = [0xd43844, 0x3b78b5, 0xffc64b, 0xe87b9e];
    [[-22.5, -16.5], [22.5, -16.5], [-22.5, 16.5], [22.5, 16.5]].forEach(([tx, tz], tIdx) => {
      const treeGrp = new THREE.Group();
      const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.35, 1.0, 8), matLog);
      tr.position.set(tx, 0.5, tz); treeGrp.add(tr);
      const leafMat = new THREE.MeshStandardMaterial({ color: 0x1c5934, roughness: 0.8 });
      for (let lv = 0; lv < 4; lv++) {
        const cn = new THREE.Mesh(new THREE.ConeGeometry(2.1 - lv * 0.42, 2.1, 10), leafMat);
        cn.position.set(tx, 1.6 + lv * 1.15, tz);
        cn.userData = { isRoomTree: true, treeIdx: tIdx };
        treeGrp.add(cn);
      }
      const st = new THREE.Mesh(new THREE.OctahedronGeometry(0.32, 0), rGoldMat);
      st.position.set(tx, 6.2, tz); st.userData = { isRoomTree: true, treeIdx: tIdx }; treeGrp.add(st);
      treeGrp.userData = { mat: leafMat, colorIdx: 0 };
      world.roomTrees.push(treeGrp);
      room.add(treeGrp);
      for (let g = 0; g < 3; g++) {
        const gb = new THREE.Mesh(
          new THREE.BoxGeometry(0.75, 0.65, 0.75),
          new THREE.MeshStandardMaterial({ color: treeCols[(g + (tx > 0 ? 1 : 0)) % 4], roughness: 0.6 })
        );
        gb.position.set(tx + (g - 1) * 1.1, 0.33, tz + (tz > 0 ? -1.4 : 1.4));
        room.add(gb);
      }
    });

    // 남쪽 벽: 나가기 문 — 2026-12-23 윤승 님 "문은 살짝오른쪽으로" → 화면 기준 오른쪽(월드 -x)으로 이동 (-3.4)
    const rDoor = new THREE.Mesh(new THREE.BoxGeometry(1.65, 3.1, 0.16), rTrimMat);
    rDoor.position.set(-3.4, 1.55, RD / 2 - 0.14);
    room.add(rDoor);
    const rKnob = new THREE.Mesh(new THREE.SphereGeometry(0.06, 8, 8), rGoldMat);
    rKnob.position.set(-3.4 + 0.62, 1.5, RD / 2 - 0.24);
    room.add(rKnob);

    /* 2026-12-23 pm4 윤승 님 — "세로형티비밑에 소파도 놔줘 4명정도 앉게":
       남쪽(문 쪽) 벽 세로형 TV 아래 4인용 소파 — 딥 레드 패브릭 + 흰 털 트리밍 + 골드 쿠션.
       문(x=-3.4 · 폭 1.65 → -4.225~-2.575)을 비켜 살짝 오른쪽(월드 +x)으로: 중심 x=0.35 · z=RD/2-1.15.
       좌석 4자리는 방 안(-z · 북쪽)을 바라보고 앉는다. */
    {
      const SOFA_CX = 0.35, SOFA_W = 5.0, SOFA_Z = RD / 2 - 1.15;
      const sofaGrp = new THREE.Group();
      sofaGrp.position.set(SOFA_CX, 0, SOFA_Z);
      const matRed = new THREE.MeshStandardMaterial({ color: 0x8f1f2b, roughness: 0.82 });
      const matRedDeep = new THREE.MeshStandardMaterial({ color: 0x6f1620, roughness: 0.86 });
      const matFur = new THREE.MeshStandardMaterial({ color: 0xfdf6ec, roughness: 0.95 });
      const matGoldCush = new THREE.MeshStandardMaterial({ color: 0xd9a441, roughness: 0.72 });
      /* 받침대 */
      const sBase = new THREE.Mesh(new THREE.BoxGeometry(SOFA_W, 0.44, 1.35), matRedDeep);
      sBase.position.set(0, 0.22, 0);
      sofaGrp.add(sBase);
      /* 등받이(벽 쪽 +z) + 흰 털 트리밍 */
      const sBack = new THREE.Mesh(new THREE.BoxGeometry(SOFA_W, 1.15, 0.38), matRed);
      sBack.position.set(0, 0.98, 0.5);
      sofaGrp.add(sBack);
      const sFur = new THREE.Mesh(new THREE.BoxGeometry(SOFA_W + 0.06, 0.16, 0.46), matFur);
      sFur.position.set(0, 1.62, 0.5);
      sofaGrp.add(sFur);
      /* 팔걸이 2개 */
      for (const sx of [-1, 1]) {
        const arm = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.95, 1.35), matRed);
        arm.position.set(sx * (SOFA_W / 2 - 0.21), 0.82, 0);
        sofaGrp.add(arm);
        const armFur = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.14, 1.4), matFur);
        armFur.position.set(sx * (SOFA_W / 2 - 0.21), 1.36, 0);
        sofaGrp.add(armFur);
      }
      /* 좌석 쿠션 4개 */
      const sofaSeatX = [-1.71, -0.57, 0.57, 1.71];
      for (const sx of sofaSeatX) {
        const c = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.26, 1.05), matRed);
        c.position.set(sx, 0.55, -0.05);
        sofaGrp.add(c);
      }
      /* 골드 포인트 쿠션 2개 (양 끝 자리) */
      for (const sx of [sofaSeatX[0] + 0.14, sofaSeatX[3] - 0.14]) {
        const cu = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.66, 0.16), matGoldCush);
        cu.position.set(sx, 1.04, 0.34);
        cu.rotation.x = -0.22;
        sofaGrp.add(cu);
      }
      room.add(sofaGrp);
      world.roomTVSofa = sofaGrp;
      world.roomTVSofaPos = new THREE.Vector3(SOFA_CX, ROOM_Y, SOFA_Z);
      world.roomTVSofaSeats = sofaSeatX.map((sx) => new THREE.Vector3(SOFA_CX + sx, ROOM_Y + 0.56, SOFA_Z - 0.06));

      /* 2026-12-23 pm5 윤승 님 — "벽난로아래에도 소파놔주ㅜ":
         북쪽 벽난로(+북쪽 세로형 TV) 앞에도 남쪽과 똑같은 4인용 소파 1개를 180° 돌려 놓는다.
         소파 등받이는 벽난로 쪽(-z), 좌석은 방 안(+z)을 바라본다 — 중심 x=0 · z=-17.8
         (벽난로 앞면 z≈-19.03 → 등받이 뒤 z≈-18.49, 원탁 북쪽 의자 z≈-4.5 와 충분히 떨어짐). */
      const SOFA_NCX = 0.0, SOFA_NZ = -17.8;
      const sofaGrpN = sofaGrp.clone(true);
      sofaGrpN.position.set(SOFA_NCX, 0, SOFA_NZ);
      sofaGrpN.rotation.y = Math.PI;
      room.add(sofaGrpN);
      world.roomNSofa = sofaGrpN;
      world.roomNSofaPos = new THREE.Vector3(SOFA_NCX, ROOM_Y, SOFA_NZ);
      world.roomNSofaSeats = sofaSeatX.map((sx) => new THREE.Vector3(SOFA_NCX - sx, ROOM_Y + 0.56, SOFA_NZ + 0.06));
    }

    /* ===== am54 #2 — 1층 오두막 아늑화 4종: ① 해먹 · ② 포근한 좌식 존 · ③ 벽난로 잔불 글로우 · ④ 천장 꼬마전구 ===== */
    {
      const softWood = new THREE.MeshStandardMaterial({ color: 0xc99a62, roughness: 0.74, emissive: 0x3a2410, emissiveIntensity: 0.22 });
      const creamMat = new THREE.MeshStandardMaterial({ color: 0xf3e7d3, roughness: 0.95, emissive: 0x2a2014, emissiveIntensity: 0.18 });

      /* ① 1층 해먹 — am54 기존 1개(서쪽 벽 앞 z -9.8) 그대로 + am62 같은 규격 3개 추가 → 총 4개.
         2층 해먹과 같은 독립형 프레임 · 눕기/일어나기/흔들기 포즈 가능 · 각 해먹 1인 전용(멀티 동기화).
         추가 3개: 서쪽 남쪽(-23.9, 11.4) · 동쪽 북쪽(23.9, -11.4) · 동쪽 남쪽(23.9, 11.4)
         (액자 idx2~5(z ±4.27~±8.73)와 모서리 트리(±22.5, ±16.5) 사이 빈 벽 앞 · 피아노(-18.5,12.5)·좌식 존(13.6,12.0)과 겹치지 않음) */
      {
        const _buildCabinHammock = (idx, HX, HZ) => {
          const HL = 4.1, HY = 2.55, HSAG = 1.05;
          const hGrp = new THREE.Group(); hGrp.name = idx === 0 ? 'cabinHammock' : ('cabinHammock' + idx);
          const postMat = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.8 });
          for (const pz of [HZ - HL / 2 - 0.1, HZ + HL / 2 + 0.1]) {
            const post = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.17, 2.9, 10), rTrimMat); post.position.set(HX, 1.45, pz); hGrp.add(post);
            const knob = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8), postMat); knob.position.set(HX, 2.98, pz); hGrp.add(knob);
            const foot = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.1, 0.32), rTrimMat); foot.position.set(HX, 0.05, pz); hGrp.add(foot);
            const foot2 = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.1, 1.0), rTrimMat); foot2.position.set(HX, 0.05, pz); hGrp.add(foot2);
            const ring = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.03, 6, 12), rGoldMat); ring.position.set(HX, HY + 0.07, pz); ring.rotation.y = Math.PI / 2; hGrp.add(ring);
          }
          const NS = 18, NW = 8;
          const hg = new THREE.BufferGeometry(); const pos = new Float32Array((NS + 1) * (NW + 1) * 3); let k = 0;
          for (let is = 0; is <= NS; is++) {
            const s = is / NS; const z = -HL / 2 + HL * s;
            const sg = Math.sin(Math.PI * s);
            const yC = HY - HSAG * sg;
            const halfW = 0.34 + 0.36 * sg;
            for (let iw = 0; iw <= NW; iw++) {
              const w = iw / NW - 0.5;
              pos[k++] = w * 2 * halfW; pos[k++] = (yC - HY) + 0.42 * (w * w) * (0.5 + sg); pos[k++] = z;
            }
          }
          const idxs = [];
          for (let is = 0; is < NS; is++) for (let iw = 0; iw < NW; iw++) {
            const a = is * (NW + 1) + iw, b2 = a + 1, c = a + NW + 1, d2 = c + 1;
            idxs.push(a, c, b2, b2, c, d2);
          }
          hg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
          hg.setIndex(idxs); hg.computeVertexNormals();
          const netMat = new THREE.MeshStandardMaterial({ color: 0xf3dcae, roughness: 0.9, side: THREE.DoubleSide, emissive: 0x3a2b18, emissiveIntensity: 0.26 });
          const net = new THREE.Mesh(hg, netMat);
          const swing = new THREE.Group(); swing.name = idx === 0 ? 'cabinHammockSwing' : ('cabinHammockSwing' + idx); swing.position.set(HX, HY, HZ); hGrp.add(swing); swing.add(net);
          for (const pz of [HZ - HL / 2 - 0.1, HZ + HL / 2 + 0.1]) {
            const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.44, 6), new THREE.MeshStandardMaterial({ color: 0xd9c39a, roughness: 1 }));
            rope.position.set(0, -0.04, (pz - HZ) + (pz < HZ ? 0.22 : -0.22)); rope.rotation.x = pz < HZ ? -0.6 : 0.6; swing.add(rope);
          }
          /* 편한 베개 하나 */
          const hPil = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.16, 0.42), new THREE.MeshStandardMaterial({ color: 0xf8e4cf, roughness: 0.95, emissive: 0x2a2014, emissiveIntensity: 0.2 }));
          hPil.position.set(0, -HSAG + 0.46, -HL / 2 + 0.85); hPil.rotation.x = 0.35; swing.add(hPil);
          hGrp.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          room.add(hGrp);
          const surfaceY = HY - HSAG;
          const hm = {
            idx, side: HX < 0 ? 'west' : 'east', group: hGrp, swing, net, pos: new THREE.Vector3(HX, ROOM_Y, HZ),
            liePos: new THREE.Vector3(HX, ROOM_Y + surfaceY + 0.31, HZ), surfaceY, yaw: 0, swingY: HY, swingT: null, _theta: 0,
            posts: [new THREE.Vector3(HX, ROOM_Y, HZ - HL / 2 - 0.1), new THREE.Vector3(HX, ROOM_Y, HZ + HL / 2 + 0.1)],
          };
          const hHit = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.3, HL + 0.5), new THREE.MeshBasicMaterial({ visible: false })); hHit.position.set(HX, 1.5, HZ); hHit.name = idx === 0 ? 'cabinHammockHit' : ('cabinHammockHit' + idx); room.add(hHit);
          hm.hit = hHit;
          return hm;
        };
        world.cabinHammocks = [
          _buildCabinHammock(0, -23.9, -9.8),
          _buildCabinHammock(1, -23.9, 11.4),
          _buildCabinHammock(2, 23.9, -11.4),
          _buildCabinHammock(3, 23.9, 11.4),
        ];
        world.cabinHammock = world.cabinHammocks[0];
      }

      /* ② 포근한 좌식 존 — 남동쪽 넓은 빈 자리(13.6, 12.0): 크림/베이지 대형 러그 + 낮은 좌식 테이블 + 쿠션 4 + 빈백
         ♨️ am103 #1 — 윤승 님 "원래형태에서 확장느낌으로" · "원래공간을 더 차지하는게아니야" → 본홀(cabinCozy) 그대로 원복.
         찜질방은 남쪽 벽(z=+20) 바깥으로 열어 만든 오픈형 확장 별관(world.cabinJjim)에만 둔다. */
      {
        const CX = 13.6, CZ = 12.0;
        /* 크림 러그 텍스처 */
        const rc = document.createElement('canvas'); rc.width = 256; rc.height = 256;
        const rg = rc.getContext('2d');
        rg.fillStyle = '#f5ead6'; rg.fillRect(0, 0, 256, 256);
        rg.strokeStyle = '#e2cda9'; rg.lineWidth = 14; rg.strokeRect(10, 10, 236, 236);
        rg.strokeStyle = '#d6bd94'; rg.lineWidth = 3; rg.strokeRect(28, 28, 200, 200);
        rg.fillStyle = 'rgba(210,190,155,0.35)';
        for (let i = 40; i < 236; i += 22) for (let j = 40; j < 236; j += 22) rg.fillRect(i, j, 3, 3);
        const rugTex = new THREE.CanvasTexture(rc); rugTex.colorSpace = THREE.SRGBColorSpace; rugTex.wrapS = rugTex.wrapT = THREE.RepeatWrapping; rugTex.repeat.set(2, 2);
        const rugUnder = new THREE.Mesh(new THREE.BoxGeometry(8.3, 0.03, 5.0), new THREE.MeshStandardMaterial({ color: 0xd8c1a0, roughness: 0.97, emissive: 0x2a2014, emissiveIntensity: 0.16 }));
        rugUnder.position.set(CX, 0.022, CZ); rugUnder.receiveShadow = true; room.add(rugUnder);
        const rugTop = new THREE.Mesh(new THREE.BoxGeometry(7.5, 0.035, 4.3), new THREE.MeshStandardMaterial({ map: rugTex, roughness: 0.96, emissive: 0x2a2014, emissiveIntensity: 0.16 }));
        rugTop.position.set(CX, 0.048, CZ); rugTop.receiveShadow = true; room.add(rugTop);
        /* 낮은 좌식 테이블 */
        const tbTop = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.12, 1.1), new THREE.MeshStandardMaterial({ color: 0xb9855a, roughness: 0.6, emissive: 0x3a2410, emissiveIntensity: 0.2 })); tbTop.position.set(CX, 0.42, CZ); room.add(tbTop);
        for (const lx of [-0.82, 0.82]) for (const lz of [-0.42, 0.42]) { const lg = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.36, 0.11), rTrimMat); lg.position.set(CX + lx, 0.18, CZ + lz); room.add(lg); }
        /* 테이블 위: 티포트 · 머그 2 · 접시 */
        const tp = new THREE.Mesh(new THREE.SphereGeometry(0.19, 14, 12), creamMat); tp.scale.set(1, 0.85, 1); tp.position.set(CX - 0.45, 0.63, CZ + 0.05); room.add(tp);
        const tpLid = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.11, 0.06, 12), rGoldMat); tpLid.position.set(CX - 0.45, 0.81, CZ + 0.05); room.add(tpLid);
        for (const [mx, mz, col] of [[0.35, -0.2, 0xf7efe4], [0.55, 0.22, 0xe8c3c0]]) {
          const mug2 = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.075, 0.15, 12), new THREE.MeshStandardMaterial({ color: col, roughness: 0.7 })); mug2.position.set(CX + mx, 0.56, CZ + mz); room.add(mug2);
        }
        const plate = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.24, 0.04, 16), creamMat); plate.position.set(CX + 0.02, 0.50, CZ + 0.28); room.add(plate);
        for (const [px2, pz2] of [[-0.07, 0.02], [0.06, -0.04], [0.02, 0.08]]) { const ck2 = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.04, 10), new THREE.MeshStandardMaterial({ color: 0xd9a45b, roughness: 0.8 })); ck2.position.set(CX + 0.02 + px2, 0.54, CZ + 0.28 + pz2); room.add(ck2); }
        /* 쿠션 4개 + 빈백 2개 — am62: 모두 1인 좌석(앉기·일어나기 가능)으로 world.cabinCozy.seats 에 등록 */
        const cozySeats = [];
        const cushCols = [0xf6ead6, 0xcbd8b6, 0xe8c3c0, 0xe3cda9];
        const cushPos = [[CX - 2.1, CZ - 1.35], [CX + 2.2, CZ - 1.25], [CX - 2.0, CZ + 1.35], [CX + 2.25, CZ + 1.3]];
        cushPos.forEach(([px2, pz2], i) => {
          const cu = new THREE.Group(); cu.position.set(px2, 0, pz2); cu.rotation.y = i * 0.7;
          const body = new THREE.Mesh(new THREE.SphereGeometry(0.56, 16, 12), new THREE.MeshStandardMaterial({ color: cushCols[i], roughness: 0.96, emissive: 0x2a2014, emissiveIntensity: 0.18 }));
          body.scale.set(1.05, 0.42, 1.05); body.position.y = 0.2; cu.add(body);
          const but = new THREE.Mesh(new THREE.SphereGeometry(0.28, 12, 10), new THREE.MeshStandardMaterial({ color: 0xfdf7ec, roughness: 0.96 })); but.scale.set(1, 0.5, 1); but.position.set(0.05, 0.38, 0.05); cu.add(but);
          room.add(cu);
          /* am62 — 앉을 때 테이블 중앙(좌식 테이블)을 바라보도록 yaw · 카메라는 3/4 정면(camYaw) */
          const syaw = Math.atan2(CX - px2, CZ - pz2);
          const _ci = cozySeats.length;
          /* 🛋️ am100 #7 — 쿠션별 착석 카메라: 왼쪽 위 흰 쿠션(↔ 화면 왼쪽 위, world idx 3)과 그 반대편(idx 1)은
             카메라가 벽·코너 트리·TV 소파 쪽으로 꺾이지 않고 오두막 안쪽(중앙 테이블·건너편 쿠션·트리)을
             시원하게 보도록 camYaw 를 안쪽 반대편에서 잡고 거리를 8.2~8.5m 로 맞춘다. */
          const _seatCam = _ci === 3 ? { camYaw: 0.75, camDist: 8.2 } : _ci === 1 ? { camYaw: 1.40, camDist: 8.5 } : { camYaw: syaw + 0.50 };
          cozySeats.push(Object.assign({ idx: _ci, kind: 'cushion', group: cu, x: px2, z: pz2, pos: new THREE.Vector3(px2, ROOM_Y, pz2), seatY: 0.34, yaw: syaw }, _seatCam));
        });
        for (const [bx2, bz2, col] of [[CX + 3.9, CZ + 2.2, 0xe8d3b0], [CX - 3.9, CZ + 1.7, 0xf0dcc4]]) {
          /* am62 — 빈백은 하나의 그룹으로 묶어 3D 톡(레이캐스트) 대상에 포함 */
          const bgGrp = new THREE.Group(); bgGrp.position.set(bx2, 0, bz2);
          const bb = new THREE.Mesh(new THREE.SphereGeometry(0.72, 16, 12), new THREE.MeshStandardMaterial({ color: col, roughness: 0.96, emissive: 0x2a2014, emissiveIntensity: 0.17 })); bb.scale.set(1, 0.66, 1); bb.position.set(0, 0.42, 0); bgGrp.add(bb);
          const dent = new THREE.Mesh(new THREE.SphereGeometry(0.34, 12, 10), new THREE.MeshStandardMaterial({ color: 0xdfc8a2, roughness: 0.96 })); dent.scale.set(1, 0.35, 1); dent.position.set(0, 0.78, 0); bgGrp.add(dent);
          room.add(bgGrp);
          const syaw = Math.atan2(CX - bx2, CZ - bz2);
          cozySeats.push({ idx: cozySeats.length, kind: 'beanbag', group: bgGrp, x: bx2, z: bz2, pos: new THREE.Vector3(bx2, ROOM_Y, bz2), seatY: 0.72, yaw: syaw, camYaw: syaw + 0.50 });
        }
        /* 작은 꽃병/식물 포인트 */
        const vPot = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.11, 0.24, 12), new THREE.MeshStandardMaterial({ color: 0xc9785a, roughness: 0.8 })); vPot.position.set(CX - 0.78, 0.6, CZ - 0.28); room.add(vPot);
        const vLeaf = new THREE.Mesh(new THREE.SphereGeometry(0.19, 10, 8), new THREE.MeshStandardMaterial({ color: 0x5a9a63, roughness: 0.9 })); vLeaf.scale.set(1, 1.1, 1); vLeaf.position.set(CX - 0.78, 0.82, CZ - 0.28); room.add(vLeaf);
        world.cabinCozy = { table: new THREE.Vector3(CX, ROOM_Y, CZ), rug: new THREE.Vector3(CX, ROOM_Y, CZ), beanbags: [[CX + 3.9, CZ + 2.2], [CX - 3.9, CZ + 1.7]], seats: cozySeats };
      }

      /* ③ 벽난로 온기 강화 — am53 roomHearthGlow 에 더해 메시 불씨 + 주황빛 글로우(PointLight 추가 없음) */
      {
        const fxG = new THREE.Group(); fxG.position.set(0, 0, -RD / 2 + 0.86); room.add(fxG);
        /* 장작 위 숯 + 불씨 */
        const logMat2 = new THREE.MeshStandardMaterial({ color: 0x3a2214, roughness: 0.95, emissive: 0x8a2e08, emissiveIntensity: 0.55 });
        for (const [lx, ly, lz, rz] of [[-0.22, 0.28, 0.02, 0.5], [0.2, 0.28, 0.03, -0.5], [0, 0.42, 0.04, 0.05]]) { const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.1, 0.8, 8), logMat2); lg.rotation.z = Math.PI / 2 + rz; lg.position.set(lx, ly, lz); fxG.add(lg); }
        const emberMat = new THREE.MeshBasicMaterial({ color: 0xff9a3c, toneMapped: false });
        const emberMat2 = new THREE.MeshBasicMaterial({ color: 0xffc66e, toneMapped: false });
        const embers = [];
        for (let i = 0; i < 14; i++) {
          const a = (i / 14) * Math.PI * 2;
          const e = new THREE.Mesh(new THREE.SphereGeometry(0.045 + (i % 3) * 0.02, 8, 6), i % 2 ? emberMat : emberMat2);
          e.position.set(Math.cos(a) * (0.12 + (i % 4) * 0.08), 0.2 + (i % 5) * 0.06, 0.08 + Math.sin(a * 2) * 0.06 + (i % 2) * 0.07);
          fxG.add(e); embers.push({ m: e, ph: i * 1.7 });
        }
        /* 주황 글로우 스프라이트 2겹 */
        const glow1 = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xff8a3a, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false }));
        glow1.scale.set(2.4, 2.0, 1); glow1.position.set(0, 0.62, 0.25); fxG.add(glow1);
        const glow2 = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffc47a, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false }));
        glow2.scale.set(1.1, 1.0, 1); glow2.position.set(0, 0.48, 0.32); fxG.add(glow2);
        /* 바닥 앞쪽 은은한 주황 온기 — 가산 평면 */
        const fgCv = document.createElement('canvas'); fgCv.width = 128; fgCv.height = 128;
        const fgx = fgCv.getContext('2d'); const fgr = fgx.createRadialGradient(64, 64, 4, 64, 64, 62);
        fgr.addColorStop(0, 'rgba(255,150,70,0.55)'); fgr.addColorStop(0.55, 'rgba(255,120,40,0.22)'); fgr.addColorStop(1, 'rgba(255,120,40,0)');
        fgx.fillStyle = fgr; fgx.fillRect(0, 0, 128, 128);
        const fgTex = new THREE.CanvasTexture(fgCv);
        const floorGlow = new THREE.Mesh(new THREE.PlaneGeometry(8.5, 6.0), new THREE.MeshBasicMaterial({ map: fgTex, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
        floorGlow.rotation.x = -Math.PI / 2; floorGlow.position.set(0, 0.08, -RD / 2 + 4.2); room.add(floorGlow);
        /* 떠오르는 잔불 입자 (additive points) */
        const EN = 16; const ep = new Float32Array(EN * 3);
        for (let i = 0; i < EN; i++) { ep[i * 3] = (Math.random() - 0.5) * 0.9; ep[i * 3 + 1] = 0.3 + Math.random() * 1.1; ep[i * 3 + 2] = 0.1 + (Math.random() - 0.5) * 0.3; }
        const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3));
        const epMat = new THREE.PointsMaterial({ size: 0.14, map: glowTex, color: 0xffb056, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending });
        const epts = new THREE.Points(eg, epMat); fxG.add(epts);
        world.cabinHearthFx = { group: fxG, embers, glow1, glow2, floorGlow, epts, epMat, epGeo: eg, basePos: ep.slice(), floorGlowBase: 0.5 };
      }

      /* ④ 천장 꼬마전구 — 따뜻한 페어리 라이트 한 줄 (인스턴스 불빛 + 글로우 포인트 · 저부하) */
      {
        const X0 = -25.4, X1 = 25.4, FY = 9.5, FZ = 8.6, SAG = 1.6, N = 70;
        const pts = [];
        for (let i = 0; i <= N; i++) { const t = i / N; pts.push(new THREE.Vector3(X0 + (X1 - X0) * t, FY - SAG * Math.sin(Math.PI * t), FZ)); }
        /* 전선 */
        const wireGeo = new THREE.BufferGeometry().setFromPoints(pts);
        const wire = new THREE.Line(wireGeo, new THREE.LineBasicMaterial({ color: 0x3a2a1c, transparent: true, opacity: 0.85 })); room.add(wire);
        /* 전구 (InstancedMesh) */
        const bulbGeo = new THREE.SphereGeometry(0.095, 8, 6);
        const bulbMat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
        const inst = new THREE.InstancedMesh(bulbGeo, bulbMat, N + 1);
        const cols = [0xffe3a6, 0xffd27a, 0xfff1c9, 0xffc98a];
        const dummy = new THREE.Object3D(); const col = new THREE.Color();
        for (let i = 0; i <= N; i++) {
          dummy.position.set(pts[i].x, pts[i].y - 0.13, pts[i].z); dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix);
          col.setHex(cols[i % cols.length]); inst.setColorAt(i, col);
        }
        inst.instanceMatrix.needsUpdate = true; if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
        inst.frustumCulled = false; room.add(inst);
        /* 불빛 번짐 (Points) */
        const gp = new Float32Array((N + 1) * 3);
        for (let i = 0; i <= N; i++) { gp[i * 3] = pts[i].x; gp[i * 3 + 1] = pts[i].y - 0.13; gp[i * 3 + 2] = pts[i].z; }
        const gGeo = new THREE.BufferGeometry(); gGeo.setAttribute('position', new THREE.BufferAttribute(gp, 3));
        const gpMat = new THREE.PointsMaterial({ size: 0.62, map: glowTex, color: 0xffc06a, transparent: true, opacity: 0.6, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
        const gpts = new THREE.Points(gGeo, gpMat); gpts.frustumCulled = false; room.add(gpts);
        world.cabinFairy = { inst, bulbMat, gpts, gpMat, count: N + 1, x0: X0, x1: X1, y: FY, z: FZ, sag: SAG, pts };
      }
    }

    /* ==========================================================================================
       🕹️ am66 · am92 — 1층 오두막 미니 레트로 오락기 3대 (🐹 두더지 잡기 · 레트로 점프 · 갤러그)
       ─ 윤승 님 지시: 1층 오두막 안에 조그만 레트로 오락기 3대를 나란히 두고 기존 미니게임 3종을
         연결하되 랭킹은 2층 다락방 오락실과 완전히 분리한다(랭킹 키 cabin_mole / cabin_jump / cabin_galaga ·
         am92 — 팩맨 → 두더지 잡기 · 기존 cabin_pacman DB 기록은 지우지 않는다).
       ─ 자리: 남쪽 벽(z=20)의 빈 벽면 — 남쪽 TV 소파(오른쪽 끝 x≈2.85)와 사진 액자 idx7(왼쪽 끝 x≈9.27)
         사이 x 4.17~8.03 · z 19.50(벽 앞 0.15m). 기존 해먹 4개 · 좌식 존 · 문 · 소파 · 액자 · 코너 트리와
         겹치지 않고, 방 경계(z≤18.0)보다 벽 쪽이라 출입·좌식·계단 동선을 막지 않는다.
         방 안에서 남쪽 벽을 바라봤을 때(+x 가 왼쪽) 왼쪽부터 두더지 잡기(x=7.50) · 레트로 점프(6.10) · 갤러그(4.70).
       ─ 화면: 96×120 픽셀 캔버스에 해당 게임 미니 데모가 5fps 로 실시간 재생(1층에 있을 때만 갱신)
         · 상단 마퀴에 한글 네임플레이트(두더지 / 레트로 점프 / 갤러그) · 네온 사이드 스트립 + 전구.
       ─ 톡(레이캐스트) → main.js 가 #arcade-modal 을 1층 오두막 오락기 모드로 연다.
       ========================================================================================== */
    {
      /* 🕹️ am103 #1 — 오락기 3대도 남쪽 벽 바깥으로 열린 '확장 찜질방 별관'(world.cabinJjim) 서쪽 벽 안쪽으로!
         · annex 서쪽 벽 x=3.2 → 기계 중심 x=3.62 · z 21.8 / 23.1 / 24.4 (간격 1.3) — 화면·마퀴가 방 안(+x)을 바라본다(rotation.y = +π/2)
         · 본홀 남쪽 벽(z=20)의 옛 오락기 자리는 비워 두어 본홀(cabinCozy)을 원래대로 되살린다 */
      const _cabSpecs = [
        { kind: 'galaga', label: '갤러그', x: -3.0, z: 22.60, ry: Math.PI / 2, trim: 0x5fe0ff, neon: 0x7be8ff, neonCss: '#7be8ff', borderCss: '#c44a7a' },
        { kind: 'jump',   label: '레트로 점프', x: -3.0, z: 23.90, ry: Math.PI / 2, trim: 0xff9c3f, neon: 0x8dffb0, neonCss: '#8dffb0', borderCss: '#2fae6a' },
        { kind: 'mole',   label: '사슴 잡기', x: -3.0, z: 25.20, ry: Math.PI / 2, trim: 0xd9a441, neon: 0x8dffb0, neonCss: '#8dffb0', borderCss: '#7a4e2a' },   // 🦌 am102 #18 — 표시 이름 통일
      ];
      const CAB_Z = 19.50;                    // (am66 구 위치 — am102 부터 spec.z 사용)
      const _CAB_W = 96, _CAB_H = 120;        // 미니 게임 화면 캔버스 (4:5 세로)

      /* ---------------- 미니 게임 화면 3종 (실시간 픽셀 데모) ---------------- */
      const _cabGameTex = () => {
        const cv = document.createElement('canvas'); cv.width = _CAB_W; cv.height = _CAB_H;
        const c = cv.getContext('2d'); c.imageSmoothingEnabled = false;
        const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
        tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.generateMipmaps = false;
        return { cv, c, tex };
      };
      const _CAB_GAMES = {
        /* ① 🐹 am92 두더지 잡기 — 3×3 구멍에서 두더지가 쏙쏙 올라온다 (가끔 황금 두더지) */
        mole() {
          const { cv, c, tex } = _cabGameTex();
          const CX = [22, 48, 74], CY = [42, 68, 94];
          const holes = Array.from({ length: 9 }, (_, i) => ({ i, state: 'idle', kind: 'normal', t: 0, hold: 0, cd: 0.2 + Math.random() * 0.5 }));
          let tt = 0, spawnT = 0.35, upIdx = -1, ups = 0;
          const step = (dt) => {
            tt += dt; spawnT -= dt;
            for (const h of holes) {
              if (h.cd > 0) h.cd = Math.max(0, h.cd - dt);
              if (h.state === 'up') { h.t += dt; if (h.t >= h.hold) { h.state = 'down'; h.t = 0; h.cd = 0.25; } }
              else if (h.state === 'down') { h.t += dt; if (h.t >= 0.12) { h.state = 'idle'; h.t = 0; } }
            }
            if (spawnT <= 0) {
              spawnT = 0.55 + Math.random() * 0.35;
              const free = holes.filter((h) => h.state === 'idle' && h.cd <= 0);
              if (free.length) {
                const h = free[Math.floor(Math.random() * free.length)];
                h.kind = Math.random() < 0.16 ? 'gold' : 'normal'; h.state = 'up'; h.t = 0; h.hold = 0.55 + Math.random() * 0.35; upIdx = h.i;
              }
            }
          };
          const draw = () => {
            c.fillStyle = '#14213a'; c.fillRect(0, 0, 96, 120);
            for (let i = 0; i < 10; i++) { c.globalAlpha = 0.4 + 0.5 * Math.abs(Math.sin(tt * 1.8 + i)); c.fillStyle = '#cfe6ff'; c.fillRect((i * 29 + 5) % 92, 2 + (i * 7) % 12, 1.5, 1.5); }
            c.globalAlpha = 1;
            c.fillStyle = '#3f8a47'; c.fillRect(3, 18, 90, 99);
            c.strokeStyle = '#7fd07a'; c.lineWidth = 1.5; c.strokeRect(3, 18, 90, 99);
            ups = 0;
            for (const h of holes) {
              const hx = CX[h.i % 3], hy = CY[Math.floor(h.i / 3)];
              c.fillStyle = '#25140b'; c.beginPath(); c.ellipse(hx, hy, 11.5, 4.6, 0, 0, Math.PI * 2); c.fill();
              c.strokeStyle = '#a9743f'; c.lineWidth = 1.4; c.beginPath(); c.ellipse(hx, hy, 11.5, 4.6, 0, 0, Math.PI * 2); c.stroke();
              let rise = 0;
              if (h.state === 'up') { rise = Math.min(1, h.t / 0.1, (h.hold - h.t) / 0.1); ups++; }
              else if (h.state === 'down') rise = Math.max(0, 1 - h.t / 0.12);
              if (rise > 0.02) {
                const col = h.kind === 'gold' ? '#ffcf3e' : '#a9743f', dk = h.kind === 'gold' ? '#e0a41c' : '#7d5327', sn = h.kind === 'gold' ? '#fff0b0' : '#f2d3a4';
                const my = hy + 3 - rise * 14;
                c.save(); c.beginPath(); c.rect(hx - 14, hy - 22, 28, 25); c.clip();
                c.fillStyle = col; c.beginPath(); c.ellipse(hx, my, 6.6, 7, 0, 0, Math.PI * 2); c.fill();
                c.strokeStyle = dk; c.lineWidth = 0.9; c.stroke();
                c.fillStyle = sn; c.beginPath(); c.ellipse(hx, my + 1.4, 4.2, 3.2, 0, 0, Math.PI * 2); c.fill();
                c.fillStyle = col; c.beginPath(); c.arc(hx - 5.2, my - 4.6, 1.9, 0, Math.PI * 2); c.fill(); c.beginPath(); c.arc(hx + 5.2, my - 4.6, 1.9, 0, Math.PI * 2); c.fill();
                c.fillStyle = '#22160e'; c.fillRect(hx - 3, my - 2.6, 1.6, 1.8); c.fillRect(hx + 1.4, my - 2.6, 1.6, 1.8);
                c.fillStyle = '#ff8fa3'; c.fillRect(hx - 1, my - 0.4, 2, 1.4);
                if (h.kind === 'gold') { c.fillStyle = '#fff6b0'; c.globalAlpha = 0.5 + 0.5 * Math.abs(Math.sin(tt * 12)); c.fillRect(hx - 10, my - 8, 2, 2); c.fillRect(hx + 8, my - 5, 2, 2); c.fillRect(hx + 2, my - 12, 2, 2); c.globalAlpha = 1; }
                c.restore();
              }
              c.fillStyle = '#3a2415'; c.beginPath(); c.ellipse(hx, hy + 1, 11.2, 3.9, 0, 0, Math.PI); c.closePath(); c.fill();
            }
            c.fillStyle = '#ffe08a'; c.textAlign = 'left'; c.font = '700 8px monospace'; c.fillText('WHACK!', 4, 13);
            c.textAlign = 'right'; c.fillStyle = '#bff4ff'; c.fillText('x' + ups, 92, 13);
          };
          draw();
          return { kind: 'mole', cv, c, tex, step, draw, info: () => ({ kind: 'mole', upIdx, holesUp: holes.filter((h) => h.state === 'up').map((h) => ({ i: h.i, kind: h.kind })), golden: holes.some((h) => h.state === 'up' && h.kind === 'gold') }) };
        },
        /* ② 레트로 점프 — 작은 사슴이 장애물을 자동으로 뛰어넘으며 달린다 */
        jump() {
          const { cv, c, tex } = _cabGameTex();
          const GY = 104;
          let x = 26, y = GY, vy = 0, onG = true, obstacles = [], stars = [], tt = 0, speed = 40, score = 0, spawnT = 0.5, starT = 1.0;
          const step = (dt) => {
            tt += dt; score += speed * dt * 0.1;
            spawnT -= dt; if (spawnT <= 0) { spawnT = 1.0 + Math.random() * 0.85; obstacles.push({ x: 104, w: 7 + Math.floor(Math.random() * 6), h: 8 + Math.floor(Math.random() * 7) }); }
            starT -= dt; if (starT <= 0) { starT = 1.5 + Math.random() * 1.5; stars.push({ x: 108, y: GY - 26 - Math.random() * 10 }); }
            for (let i = obstacles.length - 1; i >= 0; i--) { obstacles[i].x -= speed * dt; if (obstacles[i].x < -12) obstacles.splice(i, 1); }
            for (let i = stars.length - 1; i >= 0; i--) { stars[i].x -= speed * dt; if (stars[i].x < -8) stars.splice(i, 1); }
            const near = obstacles.find((o) => o.x - x > 7 && o.x - x < 22);
            if (onG && near) { vy = -84; onG = false; }
            if (!onG) { vy += 210 * dt; y += vy * dt; if (y >= GY) { y = GY; vy = 0; onG = true; } }
            for (let i = stars.length - 1; i >= 0; i--) { const s = stars[i]; if (Math.abs(s.x - x) < 6 && Math.abs(s.y - (y - 9)) < 9) { stars.splice(i, 1); score += 50; } }
            const hit = obstacles.find((o) => Math.abs(o.x - x) < (o.w + 5) / 2 && y > GY - o.h + 1);
            if (hit) { vy = -84; onG = false; }
          };
          const draw = () => {
            c.fillStyle = '#081026'; c.fillRect(0, 0, _CAB_W, _CAB_H);
            c.fillStyle = 'rgba(190,215,255,.5)'; for (let i = 0; i < 12; i++) c.fillRect((i * 31 + 11) % _CAB_W, 16 + (i * 19) % 44, 1, 1);
            c.fillStyle = 'rgba(255,220,150,.16)'; c.beginPath(); c.arc(76, 28, 17, 0, Math.PI * 2); c.fill();
            c.fillStyle = '#ffd98a'; c.beginPath(); c.arc(76, 28, 9, 0, Math.PI * 2); c.fill();
            c.fillStyle = '#2b53f0'; c.fillRect(0, GY, _CAB_W, 2);
            c.fillStyle = 'rgba(90,130,255,.25)'; c.fillRect(0, GY + 5, _CAB_W, 1);
            for (const o of obstacles) { c.fillStyle = '#ff5d6c'; c.fillRect(Math.round(o.x), GY - o.h, o.w, o.h); c.fillStyle = 'rgba(255,255,255,.45)'; c.fillRect(Math.round(o.x), GY - o.h, o.w, 1); }
            for (const s of stars) { c.fillStyle = '#ffe14d'; c.fillRect(Math.round(s.x) - 1, Math.round(s.y) - 4, 3, 1); c.fillRect(Math.round(s.x) - 4, Math.round(s.y) - 1, 9, 1); c.fillRect(Math.round(s.x) - 1, Math.round(s.y) + 1, 3, 3); }
            const yy = Math.round(y);
            c.fillStyle = '#b9895a'; c.fillRect(x - 5, yy - 7, 3, 7); c.fillRect(x + 2, yy - 7, 3, 7);
            c.fillStyle = '#ffe8c8'; c.fillRect(x - 5, yy - 16, 10, 9);
            c.fillStyle = '#ff9c3f'; c.fillRect(x - 4, yy - 16, 8, 2);
            c.fillStyle = '#ffe8c8'; c.fillRect(x + 1, yy - 21, 7, 6); c.fillRect(x - 1, yy - 25, 2, 4); c.fillRect(x + 4, yy - 25, 2, 4);
            c.fillStyle = '#1b2a6b'; c.fillRect(x + 4, yy - 20, 1, 2);
            c.fillStyle = '#9fd8ff'; c.textAlign = 'left'; c.font = '700 8px monospace'; c.fillText('1UP ' + Math.floor(score), 4, 10);
          };
          draw();
          return { kind: 'jump', cv, c, tex, step, draw, info: () => ({ kind: 'jump', score: Math.floor(score), obstacles: obstacles.length, stars: stars.length, critter: [x, Math.round(y)], onGround: onG }) };
        },
        /* ③ 갤러그 — 우주선이 빔을 쏴 외계인 편대를 하나씩 떨어뜨린다 */
        galaga() {
          const { cv, c, tex } = _cabGameTex();
          const COLS = 4, ROWS = 3;
          const makeAliens = () => {
            const list = [];
            for (let r0 = 0; r0 < ROWS; r0++) for (let c0 = 0; c0 < COLS; c0++) list.push({ col: c0, row: r0, kind: r0 === 0 ? 'boss' : (r0 === 1 ? 'mid' : 'bug'), dead: false, boom: 0 });
            return list;
          };
          let aliens = makeAliens();
          let sway = 0, swayDir = 1, ph = 0, clearT = 0, wave = 1, score = 0, hits = 0;
          let shipX = 48, shipVx = 16, fireT = 0.15;
          const beams = [];
          const stars = [];
          for (let i = 0; i < 22; i++) stars.push({ x: Math.floor(Math.random() * _CAB_W), y: Math.floor(Math.random() * _CAB_H), sp: 3 + Math.random() * 9, b: 0.35 + Math.random() * 0.6 });
          const alienPos = (a) => ({ x: 19 + a.col * 19 + sway, y: 26 + a.row * 14 + Math.sin(ph * 2 + a.col * 0.6) * 1.6 });
          const step = (dt) => {
            ph += dt;
            for (const s of stars) { s.y += s.sp * dt * 5; if (s.y > _CAB_H) { s.y = 0; s.x = Math.floor(Math.random() * _CAB_W); } }
            if (clearT > 0) { clearT -= dt; if (clearT <= 0) { aliens = makeAliens(); wave = (wave % 99) + 1; sway = 0; swayDir = 1; beams.length = 0; } return; }
            sway += dt * 10 * swayDir;
            if (sway >= 8) { sway = 8; swayDir = -1; } else if (sway <= -8) { sway = -8; swayDir = 1; }
            if (Math.random() < dt * 0.75) shipVx = (Math.random() < 0.5 ? -1 : 1) * (13 + Math.random() * 13);
            shipX += shipVx * dt;
            if (shipX >= 88) { shipX = 88; shipVx = -Math.abs(shipVx); }
            if (shipX <= 8) { shipX = 8; shipVx = Math.abs(shipVx); }
            fireT -= dt;
            if (fireT <= 0) { fireT = 0.45 + Math.random() * 0.35; beams.push({ x: Math.round(shipX), y: 98 }); }
            for (let i = beams.length - 1; i >= 0; i--) {
              const b = beams[i]; b.y -= 66 * dt;
              if (b.y < 9) { beams.splice(i, 1); continue; }
              for (const a of aliens) {
                if (a.dead || a.boom > 0) continue;
                const ap = alienPos(a);
                if (Math.abs(ap.x - b.x) <= 4 && Math.abs(ap.y - b.y) <= 3) {
                  a.boom = 0.45; hits++; score += a.kind === 'boss' ? 150 : (a.kind === 'mid' ? 80 : 50);
                  beams.splice(i, 1); break;
                }
              }
            }
            for (const a of aliens) { if (a.boom > 0) { a.boom -= dt; if (a.boom <= 0) { a.boom = 0; a.dead = true; } } }
            if (aliens.every((a) => a.dead)) clearT = 1.0;
          };
          const drawAlien = (ax, ay, col, eye, flap) => {
            c.fillStyle = col;
            c.fillRect(ax - 5, ay - 2, 10, 4); c.fillRect(ax - 3, ay - 4, 6, 2); c.fillRect(ax - 7, ay - 3 + flap, 2, 2); c.fillRect(ax + 5, ay - 3 + flap, 2, 2);
            c.fillStyle = eye; c.fillRect(ax - 3, ay - 1, 2, 2); c.fillRect(ax + 1, ay - 1, 2, 2);
          };
          const drawShip = (sx, sy) => {
            c.fillStyle = '#e8f6ff'; c.fillRect(sx - 1, sy - 5, 2, 4); c.fillRect(sx - 3, sy - 1, 6, 3); c.fillRect(sx - 6, sy + 2, 12, 2);
            c.fillStyle = '#5fe0ff'; c.fillRect(sx - 1, sy - 3, 2, 2);
            c.fillStyle = '#ff9c3f'; c.fillRect(sx - 1, sy + 4, 2, 2 + (Math.floor(ph * 6) % 2));
          };
          const draw = () => {
            c.fillStyle = '#04060f'; c.fillRect(0, 0, _CAB_W, _CAB_H);
            for (const s of stars) {
              const tw = 0.55 + 0.45 * Math.sin(ph * 3 + s.x);
              c.fillStyle = 'rgba(190,215,255,' + (s.b * tw).toFixed(2) + ')';
              c.fillRect(s.x, Math.round(s.y), 1, 1);
            }
            c.textAlign = 'left'; c.font = '700 8px monospace';
            c.fillStyle = '#9fd8ff'; c.fillText('1UP', 4, 9);
            c.fillStyle = '#ffffff'; c.fillText(String(score), 4, 18);
            c.textAlign = 'right'; c.fillStyle = '#ffd23e'; c.fillText('W' + wave, _CAB_W - 4, 9);
            for (const a of aliens) {
              if (a.dead) continue;
              const ap = alienPos(a);
              if (a.boom > 0) {
                const bx = Math.round(ap.x), by = Math.round(ap.y);
                c.fillStyle = '#ffffff'; c.fillRect(bx - 4, by, 9, 1); c.fillRect(bx, by - 4, 1, 9);
                c.fillStyle = '#ffb347'; c.fillRect(bx - 3, by - 3, 2, 2); c.fillRect(bx + 2, by - 3, 2, 2); c.fillRect(bx - 3, by + 2, 2, 2); c.fillRect(bx + 2, by + 2, 2, 2);
                continue;
              }
              const flap = ((Math.floor(ph * 4) + a.col) % 2) ? 1 : -1;
              if (a.kind === 'boss') drawAlien(ap.x, ap.y, '#ff5d9a', '#ffe9a8', flap);
              else if (a.kind === 'mid') drawAlien(ap.x, ap.y, '#ffd23e', '#1b2a6b', flap);
              else drawAlien(ap.x, ap.y, '#5fe0ff', '#1b2a6b', flap);
            }
            for (const b of beams) {
              c.fillStyle = '#bff4ff'; c.fillRect(Math.round(b.x), Math.round(b.y) - 5, 1, 6);
              c.fillStyle = '#ffffff'; c.fillRect(Math.round(b.x), Math.round(b.y) - 5, 1, 2);
            }
            drawShip(Math.round(shipX), 104);
            if (clearT > 0) { c.textAlign = 'center'; c.fillStyle = '#ffd23e'; c.font = '700 10px monospace'; c.fillText('WAVE CLEAR!', 48, 70); }
          };
          draw();
          return { kind: 'galaga', cv, c, tex, step, draw, info: () => ({ kind: 'galaga', score, hits, wave, alive: aliens.filter((a) => !a.dead && a.boom <= 0).length, clearT: +Math.max(0, clearT).toFixed(2), ship: [Math.round(shipX), 104], beams: beams.length }) };
        },
      };

      /* ---------------- 상단 마퀴 한글 네임플레이트 (192×48 캔버스) ---------------- */
      const _mkCabinMarqueeTex = (label, borderCss, neonCss) => {
        const cv = document.createElement('canvas'); cv.width = 192; cv.height = 48;
        const c = cv.getContext('2d');
        const draw = () => {
          const bg = c.createLinearGradient(0, 0, 0, 48);
          bg.addColorStop(0, '#1a1030'); bg.addColorStop(0.5, '#2a1440'); bg.addColorStop(1, '#120b1c');
          c.fillStyle = bg; c.fillRect(0, 0, 192, 48);
          c.strokeStyle = borderCss; c.lineWidth = 3; c.strokeRect(2.5, 2.5, 187, 43);
          c.strokeStyle = 'rgba(255,255,255,.18)'; c.lineWidth = 1; c.strokeRect(7.5, 7.5, 177, 33);
          c.fillStyle = neonCss;
          for (const [sx, sy] of [[15, 13], [177, 13], [15, 36], [177, 36]]) { c.fillRect(sx - 3, sy - 1, 7, 2); c.fillRect(sx - 1, sy - 3, 2, 7); }
          c.textAlign = 'center'; c.textBaseline = 'middle';
          const fs = label.length >= 5 ? 24 : 30;
          c.font = '900 ' + fs + 'px Galmuri11, "Apple SD Gothic Neo", "Noto Sans CJK KR", sans-serif';
          c.fillStyle = 'rgba(0,0,0,.55)'; c.fillText(label, 97, 27);
          c.shadowColor = neonCss; c.shadowBlur = 8;
          c.fillStyle = '#fff7dc'; c.fillText(label, 96, 25.5);
          c.shadowBlur = 0;
        };
        draw();
        const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
        tex.magFilter = THREE.LinearFilter;
        try { if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { try { draw(); tex.needsUpdate = true; } catch (e) {} }); } catch (e) {}
        return tex;
      };

      /* ---------------- 캐비닛 1대 조립 ---------------- */
      const _buildCabinCabinet = (spec, game) => {
        const g = new THREE.Group(); g.name = 'cabinArcade_' + spec.kind;
        const bodyMat = new THREE.MeshStandardMaterial({ color: 0x3b2415, roughness: 0.72 });
        const bodyDark = new THREE.MeshStandardMaterial({ color: 0x2a1a0e, roughness: 0.75 });
        const bezelMat = new THREE.MeshStandardMaterial({ color: 0x0c0f17, roughness: 0.5, metalness: 0.25 });
        const trimMat = new THREE.MeshStandardMaterial({ color: spec.trim, roughness: 0.42, metalness: 0.35, emissive: spec.trim, emissiveIntensity: 0.32 });
        const neonMat = new THREE.MeshBasicMaterial({ color: spec.neon, toneMapped: false });
        const warmMat = new THREE.MeshBasicMaterial({ color: 0xffe8a8, toneMapped: false });

        /* 받침 · 본체(동전함) · 조작 데크 · 화면함 · 마퀴 · 윗판 */
        const plinth = new THREE.Mesh(new THREE.BoxGeometry(1.06, 0.08, 0.70), bodyDark); plinth.position.set(0, 0.04, 0); g.add(plinth);
        const base = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.60, 0.64), bodyMat); base.position.set(0, 0.38, 0); g.add(base);
        const deck = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.32, 0.66), bodyMat); deck.position.set(0, 0.78, 0); g.add(deck);
        const screenBox = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.98, 0.56), bodyMat); screenBox.position.set(0, 1.46, -0.06); g.add(screenBox);
        const marqueeBox = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.26, 0.36), bodyDark); marqueeBox.position.set(0, 2.07, 0.08); g.add(marqueeBox);
        const cap = new THREE.Mesh(new THREE.BoxGeometry(1.10, 0.07, 0.76), bodyMat); cap.position.set(0, 2.215, 0); g.add(cap);
        for (const sx of [-1, 1]) {
          const side = new THREE.Mesh(new THREE.BoxGeometry(0.05, 2.17, 0.68), bodyDark); side.position.set(sx * 0.505, 1.12, 0); g.add(side);
          /* 네온 사이드 스트립 (앞 모서리) — 전광판처럼 살짝 빛난다 */
          const strip = new THREE.Mesh(new THREE.BoxGeometry(0.03, 1.92, 0.03), neonMat); strip.position.set(sx * 0.51, 1.13, 0.345); g.add(strip);
        }
        /* 동전함 */
        const coinFrame = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.38, 0.04), trimMat); coinFrame.position.set(0, 0.42, 0.325); g.add(coinFrame);
        const coinPlate = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.30, 0.03), bezelMat); coinPlate.position.set(0, 0.42, 0.34); g.add(coinPlate);
        for (const cx of [-0.06, 0.06]) {
          const slot = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.10, 0.02), warmMat); slot.position.set(cx, 0.46, 0.355); g.add(slot);
        }
        const coinLed = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.03, 0.02), new THREE.MeshBasicMaterial({ color: 0xff4d5e, toneMapped: false })); coinLed.position.set(0, 0.31, 0.355); g.add(coinLed);
        /* 조작 패널 (살짝 앞으로 기운 판 + 조이스틱 + 버튼 2) */
        const panel = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.08, 0.46), bodyDark); panel.position.set(0, 0.975, 0.16); panel.rotation.x = 0.22; g.add(panel);
        const jBase = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.085, 0.02, 12), bezelMat); jBase.position.set(-0.27, 0.985, 0.30); g.add(jBase);
        const jPole = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.12, 8), new THREE.MeshStandardMaterial({ color: 0xd8dde8, roughness: 0.35, metalness: 0.5 })); jPole.position.set(-0.27, 1.04, 0.30); g.add(jPole);
        const jBall = new THREE.Mesh(new THREE.SphereGeometry(0.052, 12, 10), new THREE.MeshStandardMaterial({ color: 0xff4d5e, roughness: 0.35, emissive: 0x5a1018, emissiveIntensity: 0.4 })); jBall.position.set(-0.27, 1.12, 0.30); g.add(jBall);
        const b1 = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.035, 12), new THREE.MeshStandardMaterial({ color: 0xffd23e, roughness: 0.4, emissive: 0x6a4a00, emissiveIntensity: 0.4 })); b1.position.set(0.04, 0.99, 0.30); g.add(b1);
        const b2 = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.035, 12), new THREE.MeshStandardMaterial({ color: 0x5fe0ff, roughness: 0.4, emissive: 0x0c4658, emissiveIntensity: 0.4 })); b2.position.set(0.22, 1.0, 0.20); g.add(b2);
        /* 화면 베젤 + 라이브 화면 */
        const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.80, 0.88, 0.05), bezelMat); bezel.position.set(0, 1.47, 0.22); g.add(bezel);
        const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.60, 0.75), new THREE.MeshBasicMaterial({ map: game.tex, toneMapped: false, fog: false }));
        screen.position.set(0, 1.47, 0.248); g.add(screen);
        /* 마퀴 네임플레이트 + 전구 7개 + 꼭대기 별 */
        const mqTex = _mkCabinMarqueeTex(spec.label, spec.borderCss, spec.neonCss);
        const marquee = new THREE.Mesh(new THREE.PlaneGeometry(0.86, 0.215), new THREE.MeshBasicMaterial({ map: mqTex, toneMapped: false, fog: false }));
        marquee.position.set(0, 2.07, 0.266); g.add(marquee);
        for (let i = 0; i < 7; i++) {
          const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 6), i % 2 ? warmMat : neonMat);
          bulb.position.set(-0.42 + i * 0.14, 2.186, 0.262); g.add(bulb);
        }
        const topStar = new THREE.Mesh(new THREE.OctahedronGeometry(0.075, 0), new THREE.MeshBasicMaterial({ color: 0xffe08a, toneMapped: false })); topStar.position.set(0, 2.33, 0.12); g.add(topStar);
        /* 투명 히트박스 (레이캐스트 톡 판정) */
        const hit = new THREE.Mesh(new THREE.BoxGeometry(1.2, 2.4, 0.86), new THREE.MeshBasicMaterial({ visible: false }));
        hit.position.set(0, 1.2, 0.06); hit.name = 'cabinArcadeHit_' + spec.kind; g.add(hit);
        g.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        return { group: g, screen, marquee, mqTex, hit };
      };

      const _cabList = [];
      _cabSpecs.forEach((spec, idx) => {
        const game = _CAB_GAMES[spec.kind]();
        const built = _buildCabinCabinet(spec, game);
        built.group.position.set(spec.x, 0, spec.z != null ? spec.z : CAB_Z);
        const _ryC = (spec.ry != null) ? spec.ry : Math.PI;   // am102 #6 — 찜질방 서쪽 벽: +π/2 (화면·마퀴가 방 안 +x 를 바라본다)
        built.group.rotation.y = _ryC;
        room.add(built.group);
        _cabList.push({
          idx, kind: spec.kind, label: spec.label, key: 'cabin_' + spec.kind, rankKey: 'cabin_' + spec.kind,
          x: spec.x, z: (spec.z != null ? spec.z : CAB_Z), yaw: _ryC, w: 1.06, h: 2.25, d: 0.70,
          group: built.group, screen: built.screen, marquee: built.marquee, hit: built.hit, game, frames: 0,
        });
      });
      world.cabinArcade = {
        list: _cabList, z: _cabList[0] ? _cabList[0].z : CAB_Z, xMin: -2.0, xMax: -1.0, height: 2.25,
        /* 1층 찜질방 안(서쪽 벽)으로 이동 — am102 #6 */
        insideCabinJjim: true,
        /* 충돌(방 roomObs)용 — 오락기별 원 반경 */
        colliders: _cabList.map((c) => ({ x: c.x, z: c.z, r: 0.95 })),
      };
      /* 1층에 있을 때만 5fps 로 화면 갱신 (2층·광장에선 완전 정지 = 부하 0) */
      world._cabAcc = 0; world._cabSteps = 0;
      world.cabinArcadeTick = (dt) => {
        const L = _cabList; if (!L.length) return;
        world._cabAcc = (world._cabAcc || 0) + dt;
        if (world._cabAcc < 0.2) return;
        world._cabAcc = 0;
        world._cabSteps = (world._cabSteps || 0) + 1;
        for (const c of L) {
          try { c.game.step(0.2); c.game.draw(); c.game.tex.needsUpdate = true; c.frames++; } catch (e) {}
        }
      };
      world.cabinArcadeState = () => _cabList.map((c) => Object.assign({
        idx: c.idx, kind: c.kind, label: c.label, key: c.key, rankKey: c.rankKey, x: c.x, z: c.z, yaw: c.yaw,
        frames: c.frames, canvas: [c.game.cv.width, c.game.cv.height], screenSize: [c.screen.geometry.parameters.width, c.screen.geometry.parameters.height],
      }, c.game.info ? c.game.info() : {}));
      /* 디버그·검증용: 오락기 화면/마퀴를 잠깐 렌더해서 dataURL 로 돌려준다 */
      world.cabinArcadeCanvasData = (idx) => {
        const c = _cabList[idx]; if (!c) return null;
        try { c.game.step(0.01); c.game.draw(); c.game.tex.needsUpdate = true; return { screen: c.game.cv.toDataURL('image/png'), marquee: c.marquee.material.map.image.toDataURL('image/png') }; } catch (e) { return null; }
      };
    }


    /* ==========================================================================================
       ♨️ am103 #22 — 오두막 '편백 찜질방 확장 별관' (본홀 100% 원복 + 남쪽 벽 바깥으로 넓게 확장)
       · 윤승 님: "원래형태에서 확장느낌으로" · "찜질방은 최대한 왼쪽으로" · "안에 좀 넓혀주고" · "벽면표시는 좀더 적게"
       · 아치 입구: 남쪽 벽(x 16.0~20.6 · 폭 4.6m · 높이 3.9m) — 사용자 시야 기준 최대한 왼쪽(동쪽 x=18.3)
         · 본홀 쪽 남벽은 '원래 갈색 스트라이프 벽지' 그대로 — 편백은 문틀·아치 포인트에만
         · 문 오른쪽(screen right)에 액자 2개(idx7 x=12.2 · idx8 x=7.4) 나란히
       · 별관: room 로컬 x 1.4~22.6 (가로 21.2m) × z 20.0~36.4 (깊이 16.4m) × 천장 9.0m
         · 편백 매트 8장(온돌 평상 2개 · 넓은 동선) · 양머리 수건 · 식혜·맥반석 계란 · 노래방(+전광판) · 오락기 3대
       · z-fighting 0: 본홀 남벽(z=20)과 별관 내부 북벽면(z=20.24)을 0.24m 분리 · 별관 벽은 Plane(안쪽 면만)
       · 간판 '♨ 편백 찜질방 90℃' 는 아치 꼭대기 위로 충분히 올려 가리지 않게 (y 7.55)
       ========================================================================================== */
    {
      const CJ = {
        x0: -3.5, x1: 27.5, z0: 20.0, z1: 44.0, ceilY: 9.0,     // ♨ am104 #80 — 사방으로 더 넓게 (x -3.5~27.5 · z 20~44)
        openX0: 16.0, openX1: 20.6, openH: 3.9, openCx: 18.3,
        cx: 12.0, cz: 32.0, w: 31.0, d: 24.0,
      };
      const CJW = CJ.w, CJD = CJ.d, CJC = CJ.ceilY;
      const cjG = new THREE.Group(); cjG.name = 'cabinJjimRoom'; room.add(cjG);
      const cj = { zone: CJ, group: cjG, mats: [], signs: [] };
      world.cabinJjim = cj;

      const CJFONT = '"Galmuri11", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif';
      const cjTextTex = (w, h, draw) => {
        const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
        const c = cv.getContext('2d');
        const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
        const redraw = () => { try { c.clearRect(0, 0, w, h); draw(c, w, h); tex.needsUpdate = true; } catch (e) {} };
        draw(c, w, h);
        cj.signs.push({ tex, redraw });
        try { if (document.fonts) { document.fonts.load('700 64px "Galmuri11"', '편백 찜질방 90℃ 맥반석 계란 식혜 양머리 수건 노래방').then(redraw).catch(() => {}); document.fonts.ready.then(redraw).catch(() => {}); } } catch (e) {}
        try { setTimeout(redraw, 1200); setTimeout(redraw, 3500); } catch (e) {}
        return tex;
      };
      const cjWallTex = (() => {
        const cv = document.createElement('canvas'); cv.width = 256; cv.height = 256;
        const g2 = cv.getContext('2d');
        g2.fillStyle = '#efd4a6'; g2.fillRect(0, 0, 256, 256);
        for (let x = 0; x < 256; x += 16) {
          g2.fillStyle = (x / 16) % 2 ? '#e6c590' : '#f2dab0'; g2.fillRect(x, 0, 16, 256);
          g2.fillStyle = 'rgba(150,105,58,0.42)'; g2.fillRect(x, 0, 2, 256);
          g2.fillStyle = 'rgba(255,240,210,0.5)'; g2.fillRect(x + 2, 0, 2, 256);
        }
        const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(5, 3);
        return t;
      })();
      const cjWallMat = new THREE.MeshStandardMaterial({ map: cjWallTex, roughness: 0.86, emissive: 0x4a3014, emissiveIntensity: 0.30 });
      const cjTrim = new THREE.MeshStandardMaterial({ color: 0xc99a62, roughness: 0.78, emissive: 0x3a2410, emissiveIntensity: 0.22 });
      const cjDark = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.8 });
      const cjWood = new THREE.MeshStandardMaterial({ color: 0xd9b177, roughness: 0.72, emissive: 0x4a3014, emissiveIntensity: 0.2 });
      const cjWoodTop = new THREE.MeshStandardMaterial({ color: 0xe6c491, roughness: 0.72, emissive: 0x4a3014, emissiveIntensity: 0.22 });
      const cjTowelMat = new THREE.MeshStandardMaterial({ color: 0xfdf8ee, roughness: 0.96, emissive: 0x2a2218, emissiveIntensity: 0.18 });
      const cjBox = (w, h, d, x, y, z, mat) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.frustumCulled = true; m.castShadow = false; m.receiveShadow = false; cjG.add(m); return m; };
      const cjPlane = (w, h, x, y, z, mat, ry) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); m.position.set(x, y, z); if (ry) m.rotation.y = ry; m.castShadow = false; m.receiveShadow = false; cjG.add(m); return m; };

      /* ---- 별관 벽 3면(서·동·남) + 천장 + 바닥. 북쪽(본홀 남벽 z=20)은 본홀 벽지 그대로 두고,
         별관 안쪽 면만 z=20.24 에 따로 세워 0.24m 분리 (z-fighting 0) ---- */
      cjBox(0.16, CJC, CJD, CJ.x0 - 0.08, CJC / 2, CJ.cz, cjWallMat);
      cjBox(0.16, CJC, CJD, CJ.x1 + 0.08, CJC / 2, CJ.cz, cjWallMat);
      cjBox(CJW + 0.32, CJC, 0.16, CJ.cx, CJC / 2, CJ.z1 + 0.08, cjWallMat);
      const nL = CJ.openX0 - CJ.x0, nR = CJ.x1 - CJ.openX1, oW = CJ.openX1 - CJ.openX0;
      cjPlane(nL, CJC, (CJ.x0 + CJ.openX0) / 2, CJC / 2, CJ.z0 + 0.24, cjWallMat);                 // 별관 안쪽 북벽(왼쪽) — +z(남)을 바라봄
      cjPlane(nR, CJC, (CJ.openX1 + CJ.x1) / 2, CJC / 2, CJ.z0 + 0.24, cjWallMat);                 // 오른쪽
      cjPlane(oW, CJC - CJ.openH, CJ.openCx, (CJ.openH + CJC) / 2, CJ.z0 + 0.24, cjWallMat);       // 개구부 위 헤더(별관 안쪽)
      const cjCeil = cjBox(CJW + 0.32, 0.24, CJD + 0.32, CJ.cx, CJC + 0.16, CJ.cz, new THREE.MeshStandardMaterial({ color: 0xd9b47c, roughness: 0.85, emissive: 0x4a3014, emissiveIntensity: 0.28 }));
      cjCeil.name = 'cabinJjimCeil';
      const cjPlankTex = (() => {
        const cv = document.createElement('canvas'); cv.width = 256; cv.height = 256;
        const g2 = cv.getContext('2d');
        g2.fillStyle = '#e7c390'; g2.fillRect(0, 0, 256, 256);
        for (let y = 0; y < 256; y += 32) {
          g2.fillStyle = (y / 32) % 2 ? '#dfb77f' : '#edd0a0'; g2.fillRect(0, y, 256, 32);
          g2.fillStyle = 'rgba(140,95,50,0.45)'; g2.fillRect(0, y, 256, 2);
          g2.fillStyle = 'rgba(120,80,40,0.25)';
          for (let k = 0; k < 3; k++) g2.fillRect(((y * 37 + k * 97) % 250), y + 4, 2, 26);
          g2.fillStyle = 'rgba(255,245,220,0.35)'; g2.fillRect(0, y + 2, 256, 1);
        }
        const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(CJW / 3.4, CJD / 3.4);
        return t;
      })();
      const cjFloor = cjBox(CJW, 0.06, CJD, CJ.cx, 0.03, CJ.cz, new THREE.MeshStandardMaterial({ map: cjPlankTex, roughness: 0.78, emissive: 0x4a3014, emissiveIntensity: 0.24 }));
      cjFloor.name = 'cabinJjimFloor';
      /* 아담한 입구 아치 + 문틀 (본홀 쪽을 바라본다 · '1층' 문구 없음) */
      for (const px of [CJ.openX0 - 0.21, CJ.openX1 + 0.21]) cjBox(0.42, CJ.openH + 0.16, 0.50, px, (CJ.openH + 0.16) / 2, CJ.z0 - 0.16, cjTrim);
      cjBox(oW + 0.84, 0.26, 0.50, CJ.openCx, CJ.openH + 0.09, CJ.z0 - 0.16, cjTrim);
      {
        const archR = oW / 2 + 0.21;
        const arch = new THREE.Mesh(new THREE.TorusGeometry(archR, 0.19, 8, 28, Math.PI), cjTrim);
        arch.name = 'cabinJjimArch'; arch.position.set(CJ.openCx, CJ.openH + 0.20, CJ.z0 - 0.22); cjG.add(arch);
        const archIn = new THREE.Mesh(new THREE.TorusGeometry(archR - 0.17, 0.085, 6, 24, Math.PI), cjWoodTop);
        archIn.position.set(CJ.openCx, CJ.openH + 0.20, CJ.z0 - 0.40); cjG.add(archIn);
        const key = cjBox(0.46, 0.42, 0.56, CJ.openCx, CJ.openH + 0.20 + archR + 0.16, CJ.z0 - 0.20, cjTrim); key.name = 'cabinJjimArchKey';
        const lampMat = new THREE.MeshBasicMaterial({ color: 0xffe2ae, toneMapped: false });
        for (const sx of [-1, 1]) { const lb = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 8), lampMat); lb.position.set(CJ.openCx + sx * (archR + 0.5), CJ.openH + 0.5, CJ.z0 - 0.42); cjG.add(lb); }
      }
      {
        /* ♨ am106 #28 — 현판 문구를 '♨ 밤비즈 찜질방'으로 통일 (가운데 정렬 · 글자 안 잘리게 자동 축소) */
        const t = cjTextTex(768, 192, (c) => {
          c.fillStyle = '#7a4a22'; c.fillRect(0, 0, 768, 192);
          c.strokeStyle = '#f6dba4'; c.lineWidth = 9; c.strokeRect(7, 7, 754, 178);
          c.fillStyle = '#fff0cf'; c.textAlign = 'left'; c.textBaseline = 'middle';
          const S2 = '♨ 밤비즈 찜질방'; let fs2 = 92; c.font = '700 ' + fs2 + 'px ' + CJFONT;
          while (fs2 > 30 && c.measureText(S2).width > 768 - 120) { fs2 -= 2; c.font = '700 ' + fs2 + 'px ' + CJFONT; }
          c.fillText(S2, (768 - c.measureText(S2).width) / 2, 100);
        });
        const sign = new THREE.Mesh(new THREE.PlaneGeometry(4.0, 1.0), new THREE.MeshBasicMaterial({ map: t, toneMapped: false }));
        sign.name = 'cabinJjimEntranceSign';
        sign.position.set(CJ.openCx, 7.30, CJ.z0 - 0.46); sign.rotation.y = Math.PI; cjG.add(sign);   // ♨ am103 #41 — 가랜드 줄 아래·아치 꼭대기(6.81) 바로 위로
        cj.entranceSign = sign;
      }
      /* ---- 등롱 8개 (InstancedMesh 1개) + 따뜻한 점광원 1개 (16~18 수준 · #22 더 아늑하게) ---- */
      {
        const LAMPS = [[1.5, 24.0, 6.4], [12.0, 23.2, 6.8], [22.5, 24.0, 6.4], [1.5, 34.0, 6.4], [12.0, 34.0, 7.0], [22.5, 34.0, 6.4], [6.5, 40.5, 6.8], [17.5, 40.5, 6.8], [7.0, 29.0, 7.0]];
        const lanternGeo = new THREE.SphereGeometry(0.34, 12, 8);
        const lanternMat = new THREE.MeshBasicMaterial({ color: 0xffe7bd, toneMapped: false });
        const inst = new THREE.InstancedMesh(lanternGeo, lanternMat, LAMPS.length);
        inst.name = 'cabinJjimLanterns'; inst.frustumCulled = false;
        const dm = new THREE.Object3D();
        LAMPS.forEach(([lx, lz, ly], i) => { dm.position.set(lx, ly, lz); dm.scale.set(1, 1.15, 1); dm.updateMatrix(); inst.setMatrixAt(i, dm.matrix); });
        inst.instanceMatrix.needsUpdate = true; cjG.add(inst);
        const cl = new THREE.PointLight(0xffcf8f, 18, 42, 1.4);
        cl.position.set(CJ.cx, 6.0, 32.0); cjG.add(cl);
        cj.light = cl;
      }

      /* ---- ♨ am104 #63 — 1층 별관 평상(단상) 제거: 편백 매트 6장(남 4 + 동 2)을 바닥에 얇고 밀착시켜 자유롭게 밟고 지나갈 수 있다 ---- */
      const PLAT_A = { x0: 5.0, x1: 14.1, z0: 30.0, z1: 36.0 };
      const PLAT_B = { x0: 17.9, x1: 22.3, z0: 23.0, z1: 29.4 };
      const MAT_COLS = [0xbfe3c9, 0xf8d0bc, 0xd8c6ee, 0xf3e6c4, 0xbcd9ee, 0xf4c8d6];
      const matSpots = [];
      for (let i = 0; i < 4; i++) matSpots.push({ x: 6.2 + i * 2.22, z: 33.0 });        // 평상 A: 매트 4장 나란히 (남쪽)
      /* ♨ am106 #19 — 동쪽 벽(이용 수칙 아래) 매트 2장: 벽으로 바짝 당기고 오른쪽 90° 회전(긴 축이 벽을 향함 · 베개도 벽 쪽 +x) */
      matSpots.push({ x: 26.1, z: 24.6, rot: -Math.PI / 2 });
      matSpots.push({ x: 26.1, z: 27.0, rot: -Math.PI / 2 });
      {
        const MAT_T = 0.08, MAT_Y = 0.10;   // am104 #63 — 바닥(윗면 0.06)에 바로 밀착
        const mg = new THREE.BoxGeometry(1.86, MAT_T, 2.72);
        const mm = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.94, emissive: 0x2a1a0a, emissiveIntensity: 0.22 });
        const mInst = new THREE.InstancedMesh(mg, mm, matSpots.length); mInst.name = 'cabinJjimMats'; mInst.frustumCulled = false; mInst.castShadow = false;
        const pg = new THREE.CylinderGeometry(0.135, 0.135, 0.64, 10);
        const pm = new THREE.MeshStandardMaterial({ color: 0xfff7e6, roughness: 0.95, emissive: 0x2a1a0a, emissiveIntensity: 0.2 });
        const pInst = new THREE.InstancedMesh(pg, pm, matSpots.length); pInst.name = 'cabinJjimPillows'; pInst.frustumCulled = false; pInst.castShadow = false;
        const dm = new THREE.Object3D(), col = new THREE.Color();
        matSpots.forEach((s, i) => {
          const rt = s.rot || 0;
          dm.rotation.order = 'YXZ';
          dm.position.set(s.x, MAT_Y, s.z); dm.rotation.set(0, rt, 0); dm.scale.set(1, 1, 1); dm.updateMatrix(); mInst.setMatrixAt(i, dm.matrix);
          col.setHex(MAT_COLS[i % MAT_COLS.length]); mInst.setColorAt(i, col);
          /* 베개: 매트 머리쪽(local z -1.02) → rot 만큼 회전한 위치 · 원통 축도 함께 회전 */
          const px = s.x + (-1.02) * Math.sin(rt), pz = s.z + (-1.02) * Math.cos(rt);
          dm.position.set(px, 0.28, pz); dm.rotation.set(0, rt, Math.PI / 2); dm.updateMatrix(); pInst.setMatrixAt(i, dm.matrix);
          cj.mats.push({ idx: i, x: s.x, z: s.z, top: 0.14, color: MAT_COLS[i % MAT_COLS.length], lie: { y: 0.17, tilt: 0.10, xOff: 0, zOff: 0, yaw: rt } });
        });
        mInst.instanceMatrix.needsUpdate = true; if (mInst.instanceColor) mInst.instanceColor.needsUpdate = true;
        pInst.instanceMatrix.needsUpdate = true;
        cjG.add(mInst); cjG.add(pInst);
        cj.matsInst = mInst; cj.pillowsInst = pInst;
      }

      /* 🧶 am106 #30 — 윤승 님 "장판 러그도 좀 깔아줘": 중앙 편백 매트 구역 아래 따뜻한 크림/베이지 격자 장판 러그 (y 0.066 · z-fighting 0 · 충돌 없음) */
      {
        const rcv2 = document.createElement('canvas'); rcv2.width = 512; rcv2.height = 320;
        const rc2 = rcv2.getContext('2d');
        if (rc2) {
          rc2.fillStyle = '#efe2c6'; rc2.fillRect(0, 0, 512, 320);
          rc2.strokeStyle = '#e2cfa8'; rc2.lineWidth = 3;
          for (let i = 0; i <= 16; i++) { rc2.beginPath(); rc2.moveTo(i * 32, 0); rc2.lineTo(i * 32, 320); rc2.stroke(); }
          for (let j = 0; j <= 10; j++) { rc2.beginPath(); rc2.moveTo(0, j * 32); rc2.lineTo(512, j * 32); rc2.stroke(); }
          rc2.strokeStyle = '#c79a63'; rc2.lineWidth = 14; rc2.strokeRect(9, 9, 494, 302);
          rc2.strokeStyle = '#8a5a36'; rc2.lineWidth = 5; rc2.strokeRect(24, 24, 464, 272);
          rc2.fillStyle = 'rgba(199,154,99,0.30)';
          for (let k = 0; k < 10; k++) { rc2.beginPath(); rc2.arc(60 + k * 44, 160, 7, 0, Math.PI * 2); rc2.fill(); }
        }
        const rtx2 = new THREE.CanvasTexture(rcv2); rtx2.colorSpace = THREE.SRGBColorSpace; rtx2.anisotropy = 4;
        const rug2 = new THREE.Mesh(new THREE.PlaneGeometry(14.4, 9.0), new THREE.MeshStandardMaterial({ map: rtx2, roughness: 0.95, emissive: 0x3a2a14, emissiveIntensity: 0.20 }));
        rug2.name = 'cabinJjimFloorRug'; rug2.rotation.x = -Math.PI / 2; rug2.position.set(9.3, 0.066, 32.4); rug2.castShadow = false; rug2.receiveShadow = false; cjG.add(rug2);
      }

      /* ---- 남쪽 벽 앞 낮은 편백 벤치 (가운데) + 수건 더미 + 무드등 ---- */
      {
        const bx = 8.5, bz = 43.3, bw = 5.2;   // am104 #80 — 남쪽 벽 쪽으로
        cjBox(bw, 0.14, 0.92, bx, 0.55, bz, cjWood);
        for (const lx of [-2.3, 2.3]) for (const lz of [-0.34, 0.34]) cjBox(0.14, 0.5, 0.14, bx + lx, 0.25, bz + lz, cjTrim);
        cjBox(bw - 0.4, 0.08, 0.8, bx, 0.2, bz, cjTrim);
        for (let k = 0; k < 3; k++) { const tw = cjBox(0.62, 0.12, 0.44, bx - 1.9, 0.68 + k * 0.12, bz + 0.05, cjTowelMat); tw.rotation.y = k * 0.12 - 0.1; }
        const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 0.3, 10), new THREE.MeshBasicMaterial({ color: 0xffe2ae, toneMapped: false }));
        lamp.position.set(bx + 1.9, 0.78, bz); cjG.add(lamp);
      }
      /* 뒤벽 간판 '♨ 밤비즈 찜질방' (♨ am106 #28 — 문구 통일) */
      {
        const S = '♨ 밤비즈 찜질방';
        const t = cjTextTex(768, 176, (c) => {
          c.fillStyle = '#8a5629'; c.fillRect(0, 0, 768, 176);
          c.strokeStyle = '#f6dba4'; c.lineWidth = 8; c.strokeRect(7, 7, 754, 162);
          c.fillStyle = '#fff0cf'; c.textAlign = 'center'; c.textBaseline = 'middle';
          let fs = 58; c.font = '700 ' + fs + 'px ' + CJFONT;
          while (fs > 24 && c.measureText(S).width > 768 - 112) { fs -= 2; c.font = '700 ' + fs + 'px ' + CJFONT; }
          c.fillText(S, 384, 92);
        });
        const bs = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 1.01), new THREE.MeshBasicMaterial({ map: t, toneMapped: false }));
        bs.name = 'cabinJjimBackSign';
        bs.position.set(CJ.cx, 5.4, CJ.z1 - 0.11); bs.rotation.y = Math.PI; cjG.add(bs);
        cj.backSign = bs;
      }

      /* ---- 맥반석 계란 · 식혜 · 미숫가루 트레이 (am106 #15 — 매점 메뉴판 바로 아래 서쪽 벽면으로 이동 · 정면은 방 안(동쪽 +x)) ---- */
      {
        const TRX = -2.85, TRZ = 37.5;   // am106 #15 — 서쪽 벽(x -3.5)에 바짝 · 매점 메뉴판(z 37.5) 아래
        const tr = new THREE.Group(); tr.name = 'cabinJjimTray'; tr.position.set(TRX, 0, TRZ); tr.rotation.y = Math.PI / 2; cjG.add(tr);
        tr.userData.jjimTray = true;
        const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.userData.jjimTray = true; m.castShadow = false; tr.add(m); return m; };
        add(new THREE.BoxGeometry(2.6, 0.12, 1.05), cjWood, 0, 0.52, 0);
        for (const lx of [-1.1, 1.1]) for (const lz of [-0.4, 0.4]) add(new THREE.BoxGeometry(0.12, 0.5, 0.12), cjTrim, lx, 0.25, lz);
        add(new THREE.BoxGeometry(2.2, 0.06, 0.8), new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: 0.6 }), 0, 0.61, 0);
        add(new THREE.CylinderGeometry(0.42, 0.38, 0.05, 16), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.6 }), -0.55, 0.66, 0.02);
        const eggMat = new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: 0.55, emissive: 0x3a2210, emissiveIntensity: 0.35 });
        [[-0.72, 0.72, -0.1], [-0.55, 0.73, -0.14], [-0.38, 0.72, -0.08], [-0.63, 0.75, 0.06], [-0.46, 0.75, 0.08], [-0.55, 0.82, 0], [-0.68, 0.82, 0.04], [-0.44, 0.82, 0.02]].forEach(([ex, ey, ez]) => { const e = add(new THREE.SphereGeometry(0.095, 10, 8), eggMat, ex, ey, ez); e.scale.set(1, 1.18, 1); });
        add(new THREE.CylinderGeometry(0.11, 0.12, 0.46, 12), new THREE.MeshStandardMaterial({ color: 0xf0c060, roughness: 0.25, transparent: true, opacity: 0.92, emissive: 0x5a3a10, emissiveIntensity: 0.3 }), 0.45, 0.86, -0.12);
        add(new THREE.CylinderGeometry(0.08, 0.09, 0.1, 12), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.5 }), 0.45, 1.12, -0.12);
        for (const [cx2, cz2] of [[0.22, 0.22], [0.7, 0.2]]) add(new THREE.CylinderGeometry(0.085, 0.075, 0.16, 10), new THREE.MeshStandardMaterial({ color: 0xf7e9c8, roughness: 0.3, emissive: 0x4a3010, emissiveIntensity: 0.25 }), cx2, 0.72, cz2);
        /* 🥤 am106 #15 — 미숫가루 컵 (고소한 베이지색 + 얼음 + 빨대) */
        {
          const muMat = new THREE.MeshStandardMaterial({ color: 0xd9c096, roughness: 0.42, emissive: 0x4a3a1c, emissiveIntensity: 0.28 });
          add(new THREE.CylinderGeometry(0.15, 0.115, 0.44, 14), muMat, 0.94, 0.86, 0.1);
          add(new THREE.CylinderGeometry(0.158, 0.158, 0.05, 14), new THREE.MeshStandardMaterial({ color: 0xf6eedb, roughness: 0.45 }), 0.94, 1.085, 0.1);
          const iceMat = new THREE.MeshStandardMaterial({ color: 0xf8f4ea, roughness: 0.25, emissive: 0x6a6558, emissiveIntensity: 0.25 });
          for (const [ix, iz, ry2] of [[-0.055, 0.03, 0.3], [0.05, -0.04, 0.9], [0.02, 0.075, -0.4]]) { const ic = add(new THREE.BoxGeometry(0.085, 0.055, 0.085), iceMat, 0.94 + ix, 1.10, 0.1 + iz); ic.rotation.y = ry2; }
          const straw = add(new THREE.CylinderGeometry(0.022, 0.024, 0.52, 8), new THREE.MeshStandardMaterial({ color: 0x2f6fb4, roughness: 0.5 }), 1.0, 1.26, 0.1); straw.rotation.z = -0.3;
        }
        const t = cjTextTex(448, 148, (c) => { c.fillStyle = '#fff3d8'; c.fillRect(0, 0, 448, 148); c.strokeStyle = '#8a5a36'; c.lineWidth = 11; c.strokeRect(6, 6, 436, 136); c.fillStyle = '#5a3418'; c.font = '700 42px ' + CJFONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('계란 · 식혜 · 미숫가루', 224, 78); });
        const sg = new THREE.Mesh(new THREE.PlaneGeometry(1.16, 0.383), new THREE.MeshBasicMaterial({ map: t, toneMapped: false })); sg.name = 'cabinJjimTraySign'; sg.position.set(0, 1.30, 0.48); sg.userData.jjimTray = true; tr.add(sg);
        add(new THREE.CylinderGeometry(0.025, 0.025, 0.62, 6), cjDark, 0, 0.98, 0.49);
        cj.tray = { group: tr, pos: new THREE.Vector3(TRX, ROOM_Y, TRZ) };
      }

      /* ---- 양머리 수건 바구니 (남동쪽 모서리 · x 20.8 · z 34.6) ---- */
      {
        const tw = new THREE.Group(); tw.name = 'cabinJjimTowel'; tw.position.set(-2.65, 0, 39.85); cjG.add(tw);   // ♨ am106 #15 — tray(37.5) 바로 남쪽 옆 · 같은 서쪽 벽
        const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.userData.jjimTowel = true; m.castShadow = false; tw.add(m); return m; };
        tw.userData.jjimTowel = true;
        add(new THREE.CylinderGeometry(0.55, 0.62, 0.5, 12), cjTrim, 0, 0.25, 0);
        add(new THREE.CylinderGeometry(0.62, 0.62, 0.08, 12), cjWood, 0, 0.54, 0);
        add(new THREE.CylinderGeometry(0.44, 0.36, 0.3, 12, 1, true), new THREE.MeshStandardMaterial({ color: 0xc79a63, roughness: 0.9, side: THREE.DoubleSide }), 0, 0.74, 0);
        for (const [tx2, tz2, ry] of [[-0.14, 0.08, 0.4], [0.16, -0.04, -0.5], [0.02, 0.2, 1.2]]) { const roll = add(new THREE.CylinderGeometry(0.11, 0.11, 0.42, 10), cjTowelMat, tx2, 0.86, tz2); roll.rotation.z = Math.PI / 2; roll.rotation.y = ry; }
        add(new THREE.BoxGeometry(0.5, 0.12, 0.36), cjTowelMat, 0, 1.02, 0);
        const t = cjTextTex(448, 148, (c) => { c.fillStyle = '#fff3d8'; c.fillRect(0, 0, 448, 148); c.strokeStyle = '#8a5a36'; c.lineWidth = 11; c.strokeRect(6, 6, 436, 136); c.fillStyle = '#5a3418'; c.font = '700 44px ' + CJFONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('양머리 수건', 224, 76); });
        const sg = new THREE.Mesh(new THREE.PlaneGeometry(1.16, 0.383), new THREE.MeshBasicMaterial({ map: t, toneMapped: false })); sg.name = 'cabinJjimTowelSign'; sg.position.set(0, 1.72, 0.48); sg.userData.jjimTowel = true; tw.add(sg);
        add(new THREE.CylinderGeometry(0.025, 0.025, 0.6, 6), cjDark, 0, 1.25, 0.5);
        cj.towel = { group: tw, pos: new THREE.Vector3(-2.65, ROOM_Y, 39.85) };
      }

      /* ---- 🎤 노래방 코너 (서쪽 벽 · x 1.86 · z 30.5) + 바로 위 노래방 전광판 ---- */
      {
        const kg = new THREE.Group(); kg.name = 'cabinJjimKaraoke'; kg.position.set(-3.0, 0, 31.0); kg.rotation.y = Math.PI / 2; cjG.add(kg);   // am104 #80 — 확장된 서쪽 벽 쪽
        {
          const bodyMat = new THREE.MeshStandardMaterial({ color: 0x2a1a2e, roughness: 0.6 });
          const body = new THREE.Mesh(new THREE.BoxGeometry(1.3, 1.55, 0.56), bodyMat); body.position.set(0, 0.78, 0); kg.add(body);
          const base = new THREE.Mesh(new THREE.BoxGeometry(1.44, 0.1, 0.66), cjDark); base.position.set(0, 0.05, 0); kg.add(base);
          const scrTex = cjTextTex(384, 240, (c) => {
            const gr = c.createLinearGradient(0, 0, 384, 240); gr.addColorStop(0, '#1b1440'); gr.addColorStop(0.5, '#4a2180'); gr.addColorStop(1, '#16306e');
            c.fillStyle = gr; c.fillRect(0, 0, 384, 240);
            c.strokeStyle = '#ffd86b'; c.lineWidth = 8; c.strokeRect(5, 5, 374, 230);
            c.textAlign = 'center'; c.textBaseline = 'middle';
            c.fillStyle = '#ffe066'; c.font = '700 56px ' + CJFONT; c.fillText('♪ 노래방 ♪', 192, 74);
            c.fillStyle = '#ffffff'; c.font = '700 34px ' + CJFONT; c.fillText('장한음 · CARTOON', 192, 142);
            c.fillStyle = '#ffd8a8'; c.font = '700 28px ' + CJFONT; c.fillText('톡! 노래 부르기', 192, 196);
          });
          const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.86, 0.54), new THREE.MeshBasicMaterial({ map: scrTex, toneMapped: false }));
          scr.position.set(0, 1.18, 0.285); kg.add(scr);
          const spkMat = new THREE.MeshStandardMaterial({ color: 0x15121c, roughness: 0.7 });
          for (const sx of [-0.42, 0.42]) { const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.05, 14), spkMat); sp.rotation.x = Math.PI / 2; sp.position.set(sx, 0.45, 0.285); kg.add(sp); }
        const neon = new THREE.Mesh(new THREE.PlaneGeometry(1.34, 0.06), new THREE.MeshBasicMaterial({ color: 0xff7fd0, toneMapped: false })); neon.position.set(0, 1.58, 0.285); kg.add(neon);
          const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 1.4, 6), cjDark); pole.position.set(0.86, 0.7, 0.2); kg.add(pole);
          const mbase = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.24, 0.05, 12), cjDark); mbase.position.set(0.86, 0.03, 0.2); kg.add(mbase);
          const micHead = new THREE.Mesh(new THREE.SphereGeometry(0.075, 12, 10), new THREE.MeshStandardMaterial({ color: 0xcfd6e2, roughness: 0.35, metalness: 0.4 })); micHead.position.set(0.86, 1.44, 0.2); kg.add(micHead);
          const sgTex = cjTextTex(384, 96, (c) => { c.fillStyle = '#241436'; c.fillRect(0, 0, 384, 96); c.strokeStyle = '#ff9de2'; c.lineWidth = 7; c.strokeRect(5, 5, 374, 86); c.fillStyle = '#ffe066'; c.font = '700 48px ' + CJFONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('♪ 노래방 ♪', 192, 52); });
          const sg = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.375), new THREE.MeshBasicMaterial({ map: sgTex, toneMapped: false })); sg.name = 'cabinJjimKaraokeSign'; sg.position.set(0, 2.25, 0.12); kg.add(sg);
        }
        kg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        cj.karaoke = { group: kg, pos: new THREE.Vector3(-3.0, ROOM_Y, 31.0) };
        world.cabinJjimKaraoke = cj.karaoke;

        const TVX = CJ.x0 + 0.12, TVY = 4.95, TVZ = 31.0;
        const tvw = 4.4, tvh = 2.475;
        const ktv = new THREE.Group(); ktv.name = 'cabinJjimKaraokeTv'; ktv.position.set(TVX, TVY, TVZ); ktv.rotation.y = Math.PI / 2;
        const kFrame = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.44, tvh + 0.44, 0.16), new THREE.MeshStandardMaterial({ color: 0x2c1c18, roughness: 0.6 })); kFrame.castShadow = false; ktv.add(kFrame);
        const kTrim = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.2, tvh + 0.2, 0.19), new THREE.MeshStandardMaterial({ color: 0xffd166, roughness: 0.38, metalness: 0.45, emissive: 0x6a4a10, emissiveIntensity: 0.45 })); kTrim.position.z = 0.015; kTrim.castShadow = false; ktv.add(kTrim);
        const ktvCv = document.createElement('canvas'); ktvCv.width = 1024; ktvCv.height = 576;
        const ktvTex = new THREE.CanvasTexture(ktvCv); ktvTex.colorSpace = THREE.SRGBColorSpace; ktvTex.anisotropy = 4;
        const ktvMat = new THREE.MeshBasicMaterial({ map: ktvTex, toneMapped: false });
        const ktvScreen = new THREE.Mesh(new THREE.PlaneGeometry(tvw, tvh), ktvMat); ktvScreen.position.z = 0.12; ktvScreen.userData.cabinJjimKaraokeTvScreen = true; ktv.add(ktvScreen);
        const ktvSignTex = cjTextTex(640, 96, (c) => {
          c.fillStyle = '#1c1226'; c.fillRect(0, 0, 640, 96);
          c.strokeStyle = '#ff9de2'; c.lineWidth = 6; c.strokeRect(4, 4, 632, 88);
          c.fillStyle = '#ffe066'; c.font = '900 50px ' + CJFONT; c.textAlign = 'center'; c.textBaseline = 'middle';
          c.fillText('♪ 노래방 전광판 ♪', 320, 52);
        });
        const ktvSign = new THREE.Mesh(new THREE.PlaneGeometry(3.1, 0.46), new THREE.MeshBasicMaterial({ map: ktvSignTex, toneMapped: false }));
        ktvSign.position.set(0, tvh / 2 + 0.52, 0.10); ktv.add(ktvSign);
        ktv.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        cjG.add(ktv);
        cj.karaokeTv = { group: ktv, screen: ktvScreen, mat: ktvMat, canvas: ktvCv, ctx: ktvCv.getContext('2d'), tex: ktvTex, w: tvw, h: tvh, pos: new THREE.Vector3(TVX, ROOM_Y + TVY, TVZ) };
        world.cabinJjimKaraokeTv = cj.karaokeTv;
      }

      /* ---- 충돌(1층 roomObs: 원 · world.cabinJjim.colliders 사각형) ---- */
      cj.colliders = {
        boxes: [
          { x: CJ.x0 - 0.08, z: CJ.cz, hw: 0.10, hd: CJD / 2 },                       // 서쪽 벽
          { x: CJ.x1 + 0.08, z: CJ.cz, hw: 0.10, hd: CJD / 2 },                       // 동쪽 벽
          { x: CJ.cx, z: CJ.z1 + 0.08, hw: CJW / 2 + 0.16, hd: 0.10 },                // 뒤(남쪽) 벽
          { x: (CJ.x0 + CJ.openX0) / 2, z: CJ.z0 + 0.08, hw: nL / 2, hd: 0.10 },      // 북쪽 벽 왼조각(본홀 남벽)
          { x: (CJ.openX1 + CJ.x1) / 2, z: CJ.z0 + 0.08, hw: nR / 2, hd: 0.10 },      // 북쪽 벽 오른조각
          { x: 8.5, z: 43.3, hw: 2.65, hd: 0.48 },                                   // 남쪽 벤치 (am104 #80)
          { x: -2.85, z: 37.5, hw: 0.60, hd: 1.38 },                                 // ♨ am106 #15 — 계란·식혜·미숫가루 트레이 (매점 메뉴판 아래 서쪽 벽)
        ],
        circles: [
          { x: CJ.openX0 - 0.21, z: CJ.z0 - 0.16, r: 0.36 }, { x: CJ.openX1 + 0.21, z: CJ.z0 - 0.16, r: 0.36 },   // 문틀 기둥
          { x: -3.0, z: 31.0, r: 0.85 },     // 노래방 기기 (am104 #80)
          { x: -2.65, z: 39.85, r: 0.72 },    // 수건 바구니 (♨ am106 #15 — 트레이 남쪽 옆)
          { x: -3.0, z: 22.6, r: 0.95 }, { x: -3.0, z: 23.9, r: 0.95 }, { x: -3.0, z: 25.2, r: 0.95 },   // 오락기 3대 (am104 #80)
        ],
      };
      /* 🎣 am103 #10 — 찜질방 ↔ 얼음 낚시터 '통로 문' (별관 동쪽 벽 x=22.6 · z=31.4) */
      {
        const dz = 31.4, dx = CJ.x1 - 0.02;
        const doorTex = cjTextTex(384, 512, (c) => {
          const gr = c.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#bfe8ff'); gr.addColorStop(0.55, '#5aa8e0'); gr.addColorStop(1, '#1f4f86');
          c.fillStyle = gr; c.fillRect(0, 0, 384, 512);
          c.fillStyle = 'rgba(255,255,255,0.30)'; for (let i = 0; i < 9; i++) c.fillRect(20 + i * 42, 40, 16, 432);
          c.strokeStyle = '#f6e2b0'; c.lineWidth = 14; c.strokeRect(7, 7, 370, 498);
          c.textAlign = 'center'; c.textBaseline = 'middle';
          c.fillStyle = '#ffffff'; c.font = '700 86px ' + CJFONT; c.fillText('🎣', 192, 130);
          c.fillStyle = '#ffffff'; c.font = '700 52px ' + CJFONT; c.fillText('얼음 낚시터', 192, 238);
          c.fillStyle = '#ffeaa8'; c.font = '700 40px ' + CJFONT; c.fillText('문을 지나면 슝!', 192, 330);
          c.fillStyle = '#ffffff'; c.font = '700 60px ' + CJFONT; c.fillText('→', 192, 430);
        });
        const door = cjPlane(2.2, 2.94, dx, 1.5, dz, new THREE.MeshBasicMaterial({ map: doorTex, toneMapped: false }), -Math.PI / 2);
        door.name = 'cabinJjimPassageDoor';
        for (const off of [-1.24, 1.24]) cjBox(0.3, 3.3, 0.3, CJ.x1 - 0.15, 1.65, dz + off, cjTrim);
        cjBox(0.34, 0.32, 2.78, CJ.x1 - 0.17, 3.28, dz, cjTrim);
        const sgTex = cjTextTex(640, 128, (c) => { c.fillStyle = '#1c3556'; c.fillRect(0, 0, 640, 128); c.strokeStyle = '#a8e0ff'; c.lineWidth = 8; c.strokeRect(5, 5, 630, 118); c.fillStyle = '#eaf8ff'; c.font = '700 56px ' + CJFONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('🎣 얼음 낚시터로 가는 문', 320, 68); });
        const sg = cjPlane(2.5, 0.5, CJ.x1 - 0.25, 3.86, dz, new THREE.MeshBasicMaterial({ map: sgTex, toneMapped: false }), -Math.PI / 2);
        sg.name = 'cabinJjimPassageSign';
        cj.passage = { x: CJ.x1 - 1.25, z: dz, r: 1.15, trig: 0.9 };
        world.cabinJjimPassage = cj.passage;
      }
      /* 🕹️ am104 #77 — 오락기 3대 밑 아케이드 러그 (PlaneGeometry 1장 · 바닥 +0.045 · 충돌 없음 · 레트로 패턴) */
      {
        const rcv = document.createElement('canvas'); rcv.width = 512; rcv.height = 384;
        const rc = rcv.getContext('2d');
        if (rc) {
          rc.fillStyle = '#2b2350'; rc.fillRect(0, 0, 512, 384);
          rc.fillStyle = '#3a2f6b'; for (let y = 16; y < 384; y += 32) for (let x = (y / 32 % 2) * 16; x < 512; x += 32) rc.fillRect(x, y, 16, 16);
          rc.strokeStyle = '#ffd166'; rc.lineWidth = 12; rc.strokeRect(10, 10, 492, 364);
          rc.strokeStyle = '#ff8ec2'; rc.lineWidth = 5; rc.strokeRect(26, 26, 460, 332);
          rc.fillStyle = '#7be8ff'; for (let i = 0; i < 12; i++) rc.fillRect(40 + i * 38, 40, 10, 10);
          rc.fillStyle = '#ffe066'; rc.font = '700 54px "Galmuri11", sans-serif'; rc.textAlign = 'center'; rc.textBaseline = 'middle';
          rc.fillText('★ ARCADE ★', 256, 340);
          rc.fillStyle = '#8dffb0'; rc.fillRect(120, 70, 272, 6); rc.fillRect(120, 80, 272, 6);
        }
        const rtex = new THREE.CanvasTexture(rcv); rtex.colorSpace = THREE.SRGBColorSpace;
        const rug = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 5.2), new THREE.MeshStandardMaterial({ map: rtex, roughness: 0.95, emissive: 0x221a44, emissiveIntensity: 0.35 }));
        rug.name = 'cabinJjimArcadeRug'; rug.rotation.x = -Math.PI / 2; rug.rotation.z = Math.PI / 2; rug.position.set(-1.75, 0.085, 23.9); rug.castShadow = false; rug.receiveShadow = false; cjG.add(rug);
        cj.arcadeRug = rug;
      }
      /* 🕰️ am104 #78 — 1층 별관 벽 소품: 원목 아날로그 벽시계(KST 실시간) · 매점 메뉴판 · 온도·습도계 · 이용 수칙판 · 빈티지 벽걸이 선풍기 */
      {
        const mkBoard = (w, h, draw, sup) => {
          const cv = document.createElement('canvas'); cv.width = sup.w; cv.height = sup.h;
          const c2 = cv.getContext('2d'); if (c2) draw(c2, sup.w, sup.h);
          const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4;
          return new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tx, toneMapped: false }));
        };
        /* ① 원목 아날로그 벽시계 (남쪽 벽 · 실제 KST 시침/분침) */
        const ckg = new THREE.Group(); ckg.name = 'cabinJjimWallClock'; ckg.position.set(21.0, 5.4, CJ.z1 - 0.12); ckg.rotation.y = Math.PI; cjG.add(ckg);
        /* 🕰️ am106 #13 — 원형 다이얼(CircleGeometry + 투명 캔바스 텍스처): 검정 네모 모서리 0 */
        const dcv = document.createElement('canvas'); dcv.width = 256; dcv.height = 256;
        const dctx = dcv.getContext('2d');
        if (dctx) {
          dctx.fillStyle = '#fff7e6'; dctx.beginPath(); dctx.arc(128, 128, 124, 0, Math.PI * 2); dctx.fill();
          dctx.strokeStyle = '#8a5a36'; dctx.lineWidth = 12; dctx.beginPath(); dctx.arc(128, 128, 114, 0, Math.PI * 2); dctx.stroke();
          dctx.fillStyle = '#3a2414';
          for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; const r0 = i % 3 === 0 ? 88 : 98; dctx.fillRect(128 + Math.sin(a) * r0 - (i % 3 === 0 ? 6 : 3), 128 - Math.cos(a) * r0 - 7, i % 3 === 0 ? 12 : 6, 16); }
        }
        const dtx = new THREE.CanvasTexture(dcv); dtx.colorSpace = THREE.SRGBColorSpace; dtx.anisotropy = 4;
        const dial = new THREE.Mesh(new THREE.CircleGeometry(0.78, 48), new THREE.MeshBasicMaterial({ map: dtx, toneMapped: false }));
        dial.name = 'cabinJjimWallClockDial';
        dial.position.z = 0.03; ckg.add(dial);
        const rim = new THREE.Mesh(new THREE.TorusGeometry(0.8, 0.075, 10, 30), new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.7, emissive: 0x3a2410, emissiveIntensity: 0.25 })); ckg.add(rim);
        const hrHand = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.44, 0.02), new THREE.MeshBasicMaterial({ color: 0x2a1c10 })); hrHand.geometry.translate(0, 0.20, 0); hrHand.position.z = 0.06; ckg.add(hrHand);
        const minHand = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.64, 0.02), new THREE.MeshBasicMaterial({ color: 0x2a1c10 })); minHand.geometry.translate(0, 0.30, 0); minHand.position.z = 0.075; ckg.add(minHand);
        const secHand = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.68, 0.02), new THREE.MeshBasicMaterial({ color: 0xd2453c })); secHand.geometry.translate(0, 0.30, 0); secHand.position.z = 0.09; ckg.add(secHand);
        const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.04, 12), new THREE.MeshBasicMaterial({ color: 0xd9a441 })); cap.rotation.x = Math.PI / 2; cap.position.z = 0.105; ckg.add(cap);
        /* ② 매점 메뉴판 (서쪽 벽) */
        const menu = mkBoard(3.4, 2.1, (c2, w, h) => {
          c2.fillStyle = '#3a2a1c'; c2.fillRect(0, 0, w, h);
          c2.strokeStyle = '#f6dba4'; c2.lineWidth = 10; c2.strokeRect(8, 8, w - 16, h - 16);
          /* ♨ am106 #27 — 제목·메뉴 줄을 전체적으로 살짝 아래로(위 테두리와 여백) */
          c2.fillStyle = '#ffe066'; c2.font = '700 62px "Galmuri11", sans-serif'; c2.textAlign = 'center'; c2.textBaseline = 'middle';
          c2.fillText('🍵 매점 메뉴', w / 2, 104);
          c2.fillStyle = '#fff3d8'; c2.font = '700 46px "Galmuri11", sans-serif';
          c2.fillText('식혜 3,000원', w / 2, 190); c2.fillText('맥반석 계란 2,000원', w / 2, 260); c2.fillText('미숫가루 3,500원', w / 2, 330);
        }, { w: 768, h: 480 });
        menu.name = 'cabinJjimMenuBoard'; menu.position.set(CJ.x0 + 0.14, 4.4, 37.5); menu.rotation.y = Math.PI / 2; cjG.add(menu);
        /* 🗑 am106 #14 — 원형 온도·습도계는 삭제(윤승 님 "온도계걍없어주ㅜ") — 시계·메뉴툐·수칙툐·선풍기는 유지 */
        /* ④ 나무 이용 수칙판 (동쪽 벽) */
        const rules = mkBoard(3.2, 2.0, (c2, w, h) => {
          c2.fillStyle = '#a9743f'; c2.fillRect(0, 0, w, h);
          c2.fillStyle = '#8a5a2c'; for (let i = 0; i < 5; i++) c2.fillRect(0, i * 96 + 46, w, 3);
          c2.strokeStyle = '#5a3418'; c2.lineWidth = 12; c2.strokeRect(6, 6, w - 12, h - 12);
          c2.fillStyle = '#fff3d8'; c2.textAlign = 'center'; c2.textBaseline = 'middle';
          c2.font = '700 56px "Galmuri11", sans-serif'; c2.fillText('♨ 이용 수칙', w / 2, 78);
          c2.font = '700 40px "Galmuri11", sans-serif';
          c2.fillText('정숙 · 수건은 1인 1장', w / 2, 190);
          c2.fillText('머리로 계란 깨기 주의 🥚', w / 2, 268);
        }, { w: 768, h: 480 });
        rules.name = 'cabinJjimRules'; rules.position.set(CJ.x1 - 0.14, 4.6, 25.5); rules.rotation.y = -Math.PI / 2; cjG.add(rules);
        /* ⑤ 🌀 am106 #17 — 빈티지 벽걸이 선풍기: 가늘고 성긴 안전망 살 + 넓고 둥근 3엽 파란 날개(0x3a9cff) + 좌우 자동 회전(오실레이션) */
        const fan = new THREE.Group(); fan.name = 'cabinJjimWallFan'; fan.position.set(CJ.x1 - 0.42, 5.0, 37.5); cjG.add(fan);
        const fanMat = new THREE.MeshStandardMaterial({ color: 0x9fb6a0, roughness: 0.55, metalness: 0.35, emissive: 0x1c2a1c, emissiveIntensity: 0.25 });
        const fanThin = new THREE.MeshStandardMaterial({ color: 0xc8d6cc, roughness: 0.45, metalness: 0.45, emissive: 0x22301f, emissiveIntensity: 0.2 });
        const bladeMat = new THREE.MeshStandardMaterial({ color: 0x3a9cff, roughness: 0.42, metalness: 0.1, emissive: 0x0c3a78, emissiveIntensity: 0.35, side: THREE.DoubleSide });
        const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.075, 0.5, 8), fanMat); arm.rotation.z = Math.PI / 2; arm.position.x = 0.2; fan.add(arm);
        const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.26, 8), fanMat); neck.position.set(-0.02, 0, 0); neck.rotation.z = Math.PI / 2; fan.add(neck);
        const head = new THREE.Group(); head.name = 'cabinJjimWallFanHead'; head.position.set(-0.06, 0, 0); fan.add(head);
        const cage = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.022, 6, 26), fanThin); cage.rotation.y = Math.PI / 2; cage.position.x = -0.10; head.add(cage);
        const cage2 = new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.012, 5, 22), fanThin); cage2.rotation.y = Math.PI / 2; cage2.position.x = -0.15; head.add(cage2);
        const hubCap = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.05, 12), fanMat); hubCap.rotation.z = Math.PI / 2; hubCap.position.x = -0.17; head.add(hubCap);
        {
          const spokeGeo = new THREE.CylinderGeometry(0.009, 0.009, 0.42, 4);
          for (let i = 0; i < 8; i++) { const sp = new THREE.Mesh(spokeGeo, fanThin); sp.rotation.x = i * Math.PI / 4; sp.position.set(-0.12, 0, 0); head.add(sp); }
        }
        const blades = new THREE.Group(); blades.name = 'cabinJjimWallFanBlades'; blades.position.set(-0.085, 0, 0); head.add(blades);
        {
          const bladeGeo = new THREE.CircleGeometry(0.165, 14);
          for (let i = 0; i < 3; i++) {
            const piv = new THREE.Group(); piv.rotation.x = i * Math.PI * 2 / 3; blades.add(piv);
            const bl = new THREE.Mesh(bladeGeo, bladeMat); bl.rotation.y = Math.PI / 2; bl.scale.set(1.42, 1, 1); bl.position.set(0, 0.21, 0); piv.add(bl);
          }
        }
        cj.wallFan = { group: fan, blades, head };
        /* 💨 am106 #18 — 찜질방 은은한 수증기 (초경량 Sprite 10개 · opacity 0.08~0.16 · 천천히 위로 떠오르며 사라짐) */
        {
          const scv = document.createElement('canvas'); scv.width = 64; scv.height = 64;
          const sctx = scv.getContext('2d');
          if (sctx) { const gr = sctx.createRadialGradient(32, 32, 2, 32, 32, 31); gr.addColorStop(0, 'rgba(255,255,255,0.92)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.40)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); sctx.fillStyle = gr; sctx.fillRect(0, 0, 64, 64); }
          const stex = new THREE.CanvasTexture(scv); stex.colorSpace = THREE.SRGBColorSpace;
          const SR = mulberry32(10618);
          const steam = [];
          for (let i = 0; i < 10; i++) {
            const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: stex, color: 0xfff4e4, transparent: true, opacity: 0.1, depthWrite: false }));
            const bx2 = 1.0 + SR() * 22.0, bz2 = 23.0 + SR() * 17.0, sc2 = 2.3 + SR() * 1.7;
            sp.scale.set(sc2, sc2, 1); sp.position.set(bx2, 1 + SR() * 4.5, bz2); sp.frustumCulled = false; cjG.add(sp);
            steam.push({ sp, spd: 0.10 + SR() * 0.10, off: SR(), top: 4.2 + SR() * 3.2, sc: sc2 });
          }
          cj.steam = steam;
        }
        cj.wallClock = { group: ckg, hr: hrHand, min: minHand, sec: secHand };
        cj.wallItems = { clock: true, menu: true, temp: false, rules: true, fan: true };
      }
      let _jjTickT = 0;
      world.cabinJjimWallTick = (dt) => {
        try {
          _jjTickT += dt || 0.016;
          const wc = world.cabinJjim && world.cabinJjim.wallClock;
          if (wc) {
            const now = new Date(Date.now() + 9 * 3600 * 1000);
            const sec = now.getUTCSeconds(), m = now.getUTCMinutes() + sec / 60, hh = (now.getUTCHours() % 12) + m / 60;
            wc.min.rotation.z = -m / 60 * Math.PI * 2; wc.hr.rotation.z = -hh / 12 * Math.PI * 2;
            if (wc.sec) wc.sec.rotation.z = -sec / 60 * Math.PI * 2;
          }
          const wf = world.cabinJjim && world.cabinJjim.wallFan;
          if (wf) {
            if (wf.blades) wf.blades.rotation.x += (dt || 0.016) * 26;                  // am106 #17 — 진짜 선풍기처럼 빠르게
            if (wf.head) wf.head.rotation.y = Math.sin(_jjTickT * 0.9) * 0.5;          // 좌우 오실레이션 ±28.6°
          }
          const stm = world.cabinJjim && world.cabinJjim.steam;
          if (stm) {
            for (const s of stm) {
              const k = ((_jjTickT * s.spd + s.off) % 1);
              s.sp.position.y = 0.5 + k * s.top;
              const sc = s.sc * (0.72 + 0.6 * k);
              s.sp.scale.set(sc, sc, 1);
              s.sp.material.opacity = Math.sin(Math.PI * k) * 0.125;
            }
          }
        } catch (e) {}
      };
      world.cabinJjimState = () => ({
        zone: CJ, mats: cj.mats.map((m) => ({ idx: m.idx, x: m.x, z: m.z, lieY: m.lie.y })),
        tray: [cj.tray.pos.x, cj.tray.pos.z], towel: [cj.towel.pos.x, cj.towel.pos.z], karaoke: [cj.karaoke.pos.x, cj.karaoke.pos.z],
        karaokeTv: cj.karaokeTv ? [cj.karaokeTv.pos.x, cj.karaokeTv.pos.y, cj.karaokeTv.pos.z] : null,
        boxes: cj.colliders.boxes.length, circles: cj.colliders.circles.length, meshes: cjG.children.length, passage: cj.passage ? [cj.passage.x, cj.passage.z] : null,
      });
    }

    // 한음이 인스타 사진 액자 4개 (벽난로 좌/우, 침대 위, 소파 위)
    /* 2026-12-11 로딩 최적화 — 사진 텍스처는 첫 화면에 보이지 않는다(실내는 숨김 상태).
       여기서 바로 받지 않고, 오두막에 들어갈 때 main.js 가 액자별 사진을 걸어 준다.
       (예전 기본 사진은 userData.defaultPhotoSrc 에 남겨 두고 그대로 쓴다) */
    const frameSpecs = [
      { img: './assets/top_01.jpg', pos: [-9.0, 5.30, -RD / 2 + 0.25], rotY: 0, title: '금발 블랙 재킷 한음이' },
      { img: './assets/insta_latest/insta_01.jpg', pos: [9.0, 5.30, -RD / 2 + 0.25], rotY: 0, title: '인스타그램 최신 @ihankm', isInsta: true },
      { img: './assets/top_04.jpg', pos: [-RW / 2 + 0.25, 5.30, -6.5], rotY: Math.PI / 2, title: '보랏빛 무대 한음이' },
      { img: './assets/top_05.jpg', pos: [-RW / 2 + 0.25, 5.30, 6.5], rotY: Math.PI / 2, title: '주근깨 클로즈업' },
      /* 🖼️ am102 #2 — 윤승 님 "태양이 액자는 왼쪽벽에잇는 두개액자로 이동":
         IMG_7431(남쪽 벽)의 태양이 액자 2개(idx 7·8) → 1층 왼쪽(동쪽 x=+26) 벽의 액자 2개 자리(idx 4·5)로 이동.
         idx 4·5 가 태양이 사진 액자(기본 p01·p02)가 되고, idx 7 은 일반 사진 풀, idx 8 은 261229 인스타 액자로 돌아간다.
         (main.js FRAME_TAEYANG_IDXS = [4, 5] 와 반드시 함께 맞춘다) */
      { img: './assets/taeyang_gallery/p01.jpg', pos: [RW / 2 - 0.25, 5.30, -6.5], rotY: -Math.PI / 2, title: '태양이 세로 사진 1' },
      { img: './assets/taeyang_gallery/p02.jpg', pos: [RW / 2 - 0.25, 5.30, 6.5], rotY: -Math.PI / 2, title: '태양이 세로 사진 2' },
      { img: './assets/top_10.jpg', pos: [-11.5, 5.30, RD / 2 - 0.25], rotY: Math.PI, title: '백스테이지 네이비 재킷' },
      { img: './assets/top_14.jpg', pos: [12.2, 5.30, RD / 2 - 0.25], rotY: Math.PI, title: '크리스마스 트리 앞 한음이' },   // ♨ am103 #22 — 아치 문 오른쪽에 두 액자 나란히(1)
      /* am59 — 2026-12-29 인스타그램 @haneum_official 게시물(DhiIoUCEc7d · 8장) 전용 추가 액자(idx 8).
         1층 오두막 남쪽 벽 — 7번 액자(11.5)와 남동쪽 코너 트리(20.5~) 사이 빈 벽 중앙(17.25) · 양쪽 각 ~0.7m 여유.
         사진 목록은 main.js CABIN_IG_261229_PHOTOS (전용 8장 · 톡 치면 #1→#2→…→#8 순서로). */
      { img: './assets/fancon_frames/ig_261229_01.jpg', pos: [7.4, 5.30, RD / 2 - 0.25], rotY: Math.PI, title: '261229 인스타 · @haneum_official #1' },   // ♨ am103 #22 — 아치 문 오른쪽에 두 액자 나란히(2)
    ];
    const rWalnutMat = new THREE.MeshStandardMaterial({ color: 0x3b2010, roughness: 0.55, metalness: 0.12 });
    const rAntGoldMat = new THREE.MeshStandardMaterial({ color: 0xe3be58, roughness: 0.32, metalness: 0.68 });
    const fOuterGeo = new THREE.BoxGeometry(4.46, 5.26, 0.14);
    const fMidGeo   = new THREE.BoxGeometry(4.12, 4.92, 0.16);
    const fGoldGeo  = new THREE.BoxGeometry(3.84, 4.64, 0.175);
    const fInnerGeo = new THREE.BoxGeometry(3.56, 4.36, 0.185);

    frameSpecs.forEach((fs, idx) => {
      const fg = new THREE.Group();
      fg.position.set(fs.pos[0], fs.pos[1], fs.pos[2]);
      fg.rotation.y = fs.rotY;
      fg.add(new THREE.Mesh(fOuterGeo, rWalnutMat));
      const mid = new THREE.Mesh(fMidGeo, rWalnutMat);
      mid.position.z = 0.015;
      fg.add(mid);
      const goldTrim = new THREE.Mesh(fGoldGeo, rAntGoldMat);
      goldTrim.position.z = 0.02;
      fg.add(goldTrim);
      const inner = new THREE.Mesh(fInnerGeo, rCreamMat);
      inner.position.z = 0.025;
      fg.add(inner);
      /* 2026-12-23 윤승 님 — "최대한 원본사진처럼 보이기" · "지금은 좀 어두운필더씌인거같아":
         톤매핑·안개·그림자 없이 원본 색감 그대로. 앞면(내부 박스 0.115)과 겹치지 않게 z=0.14. */
      const picMat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, fog: false });
      const pic = new THREE.Mesh(new THREE.PlaneGeometry(3.3, 4.1), picMat);
      pic.position.z = 0.14;
      pic.receiveShadow = false;
      pic.castShadow = false;
      fg.add(pic);
      fg.traverse((o) => { if (o.isMesh) { o.receiveShadow = false; o.castShadow = false; } });
      fg.userData.frameIdx = idx;
      fg.userData.isInsta = !!fs.isInsta;
      fg.userData.defaultPhotoSrc = fs.img;
      fg.userData.photoTitle = fs.title;
      if (fs.isInsta) {
        const plaque = new THREE.Mesh(
          new THREE.BoxGeometry(2.4, 0.44, 0.06),
          new THREE.MeshStandardMaterial({ color: 0xd4af37, roughness: 0.3, metalness: 0.8, emissive: 0x4a3a10 })
        );
        plaque.position.set(0, -2.42, 0.16);
        fg.add(plaque);
      }
      room.add(fg);
      world.roomFrames.push(fg);
    });

    /* ------------------------------------------- 벽난로 위 세로형(9:16) TV (2026-12-23am1)
       윤승 님 — "이 자리에 세로형 티비 두고 세로형 영상도 틀고싶어"
       북쪽 벽 벽난로 바로 위, 두 큰 액자(0·1번) 사이 중앙에 세로형 TV 틀을 건다.
       · 영상이 없을 때: 대기 캔버스(CanvasTexture) — 'WINTER DAYDREAM · 곧 세로 영상이 올라와요'
       · main.js 가 world.setVerticalTvPlaylist(list, opts) 로 9:16 세로 영상을 걸면 THREE.VideoTexture 로 재생한다.
       · 화면을 터치하면 main.js 가 world.roomTV.toggleMuted() 로 소리 ON/OFF + 안내 토스트. */
    {
      /* 2026-12-23 윤승 님 — "크기 더 키워줘": 2.56×4.551 → 3.36×5.973 (약 1.31배, 9:16 정확히 유지 · 양옆 액자·천장·벽난로와 겹치지 않음) */
      const VTV_W = 3.36, VTV_H = VTV_W * 16 / 9;            // 3.36 × 5.973 (9:16)
      const vtvGroup = new THREE.Group();
      vtvGroup.position.set(0, 3.08 + VTV_H / 2, -RD / 2 + 0.26);
      vtvGroup.userData.isRoomTV = true;
      room.add(vtvGroup);
      const vtvBezelMat = new THREE.MeshStandardMaterial({ color: 0x1f130c, roughness: 0.45, metalness: 0.3 });
      const vtvBezel = new THREE.Mesh(new THREE.BoxGeometry(VTV_W + 0.38, VTV_H + 0.38, 0.16), vtvBezelMat);
      vtvGroup.add(vtvBezel);
      const vtvTrim = new THREE.Mesh(new THREE.BoxGeometry(VTV_W + 0.22, VTV_H + 0.22, 0.18), rAntGoldMat);
      vtvTrim.position.z = 0.012; vtvGroup.add(vtvTrim);
      const vtvInner = new THREE.Mesh(new THREE.BoxGeometry(VTV_W + 0.08, VTV_H + 0.08, 0.19), new THREE.MeshStandardMaterial({ color: 0x0b0806, roughness: 0.6 }));
      vtvInner.position.z = 0.02; vtvGroup.add(vtvInner);
      /* 영상이 켜졌을 때 벽난로·액자 사이를 은은하게 물들이는 무드 라이트 */
      const vtvGlow = new THREE.PointLight(0xffb46a, 3.6, 9, 1.6);
      vtvGlow.position.set(0, -VTV_H / 2 - 0.2, 1.0);
      vtvGroup.add(vtvGlow);

      const vtvCv = document.createElement('canvas');
      vtvCv.width = 540; vtvCv.height = 960;
      const vg = vtvCv.getContext('2d');
      (function drawVtvIdle() {
        const gr = vg.createLinearGradient(0, 0, 0, 960);
        gr.addColorStop(0, '#1a1030'); gr.addColorStop(0.55, '#3a1730'); gr.addColorStop(1, '#120b1c');
        vg.fillStyle = gr; vg.fillRect(0, 0, 540, 960);
        const R = mulberry32(231223);
        for (let i = 0; i < 90; i++) {
          const x = R() * 540, y = R() * 960, r = 1 + R() * 2.6;
          vg.globalAlpha = 0.15 + R() * 0.55;
          vg.fillStyle = i % 5 === 0 ? '#ffd9e6' : '#ffffff';
          vg.beginPath(); vg.arc(x, y, r, 0, Math.PI * 2); vg.fill();
        }
        vg.globalAlpha = 0.14;
        vg.fillStyle = '#ffcf9a'; vg.beginPath(); vg.arc(270, 320, 190, 0, Math.PI * 2); vg.fill();
        vg.globalAlpha = 1;
        vg.textAlign = 'center';
        vg.fillStyle = 'rgba(255, 205, 140, 0.95)';
        vg.font = '700 58px Georgia, serif'; vg.fillText('✦', 270, 250);
        vg.fillStyle = '#ffe9c9';
        vg.font = '700 50px Georgia, serif'; vg.fillText('WINTER', 270, 470); vg.fillText('DAYDREAM', 270, 534);
        vg.strokeStyle = 'rgba(255, 224, 160, 0.55)'; vg.lineWidth = 2;
        vg.beginPath(); vg.moveTo(110, 572); vg.lineTo(430, 572); vg.stroke();
        vg.fillStyle = 'rgba(255, 236, 214, 0.92)'; vg.font = '600 26px sans-serif';
        vg.fillText('곧 세로 영상이 올라와요', 270, 632);
        vg.fillStyle = 'rgba(255, 190, 205, 0.9)'; vg.font = '32px sans-serif';
        vg.fillText('♡   ✦   ♡', 270, 716);
      })();
      const vtvTex = new THREE.CanvasTexture(vtvCv);
      vtvTex.colorSpace = THREE.SRGBColorSpace;
      /* 2026-12-23 — 원본 색감 그대로(톤매핑·안개 없음) + Z-fighting 제거(내부 박스 앞면 0.115 → 화면 0.15)
         · 2026-12-23 윤승 님 "그고 세로형영상 자꾸 검정색깜빡혀" — 화면을 앞으로 뜨게 하고 VideoTexture 전환은 준비된 뒤에만 */
      const vtvMat = new THREE.MeshBasicMaterial({ map: vtvTex, color: 0xffffff, toneMapped: false, fog: false });
      const vtvScreen = new THREE.Mesh(new THREE.PlaneGeometry(VTV_W, VTV_H), vtvMat);
      vtvScreen.position.z = 0.15;
      vtvScreen.receiveShadow = false;
      vtvScreen.castShadow = false;
      vtvScreen.userData = { isRoomTV: true };
      vtvGroup.add(vtvScreen);
      world.roomTVMesh = vtvScreen;
      world.roomTVGroup = vtvGroup;

      /* 2026-12-23 윤승 님 — "여기에도 세로형 티비가운데에넣고 문은 살짝오른쪽으로"
         오두막 남쪽(문 쪽) 벽 중앙에도 같은 9:16 세로형 TV 1대 더 — 북쪽 TV 와 같은 재질(vtvMat)을 공유해
         같은 VideoTexture·같은 소리를 그대로 쓴다 (디코딩 부하 0 · 소리 중복 0 · 100% 프레임 동기화). */
      const vtvGroupS = new THREE.Group();
      vtvGroupS.position.set(0, 3.08 + VTV_H / 2, RD / 2 - 0.26);
      vtvGroupS.rotation.y = Math.PI;         // 실내(-z) 쪽을 바라본다
      vtvGroupS.userData.isRoomTV = true;
      room.add(vtvGroupS);
      const vtvBezelS = new THREE.Mesh(new THREE.BoxGeometry(VTV_W + 0.38, VTV_H + 0.38, 0.16), vtvBezelMat);
      vtvGroupS.add(vtvBezelS);
      const vtvTrimS = new THREE.Mesh(new THREE.BoxGeometry(VTV_W + 0.22, VTV_H + 0.22, 0.18), rAntGoldMat);
      vtvTrimS.position.z = 0.012; vtvGroupS.add(vtvTrimS);
      const vtvInnerS = new THREE.Mesh(new THREE.BoxGeometry(VTV_W + 0.08, VTV_H + 0.08, 0.19), new THREE.MeshStandardMaterial({ color: 0x0b0806, roughness: 0.6 }));
      vtvInnerS.position.z = 0.02; vtvGroupS.add(vtvInnerS);
      const vtvGlowS = new THREE.PointLight(0xffb46a, 3.6, 9, 1.6);
      vtvGlowS.position.set(0, -VTV_H / 2 - 0.2, 1.0);
      vtvGroupS.add(vtvGlowS);
      const vtvScreenS = new THREE.Mesh(new THREE.PlaneGeometry(VTV_W, VTV_H), vtvMat);
      vtvScreenS.position.z = 0.15;
      vtvScreenS.receiveShadow = false;
      vtvScreenS.castShadow = false;
      vtvScreenS.userData = { isRoomTV: true };
      vtvGroupS.add(vtvScreenS);
      world.roomTVMeshS = vtvScreenS;
      world.roomTVGroupS = vtvGroupS;
      world.roomTVGroups = [vtvGroup, vtvGroupS];

      const vtvMaxAniso = (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) ? renderer.capabilities.getMaxAnisotropy() : 8;
      const vtvRef = {
        group: vtvGroup, groupS: vtvGroupS, mesh: vtvScreen, meshS: vtvScreenS, mat: vtvMat, canvas: vtvCv, tex: vtvTex,
        video: null, videoTex: null, videoSrc: '', usingVideo: false, posterTex: null, posterSrc: '',
        playlist: [], plIdx: -1, plOpts: null, muted: true, onChange: null, onEnded: null, startedAt: 0,
        _prewarmed: false,
        posters: [],
        setMuted(m) {
          vtvRef.muted = !!m;
          if (!vtvRef.muted) vtvRef._prewarmed = false;
          if (vtvRef.video) {
            vtvRef.video.muted = vtvRef.muted;
            vtvRef.video.defaultMuted = vtvRef.muted;
            vtvRef.video.volume = vtvRef.muted ? 0 : 0.6;
            if (!vtvRef.muted && vtvRef.video.paused) { try { vtvRef.video.play().catch(() => {}); } catch (e) {} }
          }
        },
        toggleMuted() { vtvRef.setMuted(!vtvRef.muted); return vtvRef.muted; },
        setPlaylist(list, opts) {
          const arr = (list || []).filter(Boolean);
          if (!arr.length) return false;
          vtvRef.playlist = arr.slice();
          vtvRef.plOpts = opts || {};
          vtvRef.posters = Array.isArray(opts && opts.posters) ? opts.posters.slice() : [];
          if (opts && typeof opts.muted === 'boolean') vtvRef.setMuted(opts.muted);
          /* 2026-12-23 pm17 — startIdx 로 시작 항목을 고른다 (세로형 TV 가 1번을 내려받다 말고 지금 UTC 위치로 갈아치우던 것을 막음) */
          const si = (opts && Number.isInteger(opts.startIdx)) ? (((opts.startIdx % arr.length) + arr.length) % arr.length) : 0;
          vtvRef.plIdx = si;
          vtvRef.startedAt = (opts && opts.startedAt) || Date.now();
          return vtvRef.setVideoSource(arr[si], Object.assign({}, vtvRef.plOpts, { loop: arr.length === 1, startedAt: vtvRef.startedAt, poster: vtvRef.posters[si] || '' }));
        },
        /* 2026-12-25 am20 — 오두막 진입 직전 프리워밍: 지금 UTC 채널 1편을 미리 받아 둔다.
           · 무음 · 숨김으로 바로 play() 해서 (iOS Safari 는 preload="auto" 만으론 버퍼하지 않는다) 첫 프레임·버퍼를 미리 채운다.
           · 들어갈 때 startVerticalTv → setPlaylist(같은 시작 항목) → setVideoSource(같은 src) 가 이 <video> 를 그대로 이어 쓴다.
           · 오두막 밖이므로 화면(roomTV)은 보이지 않고, 가드는 음소거된 이 비디오를 그대로 통과한다. */
        prewarm(list, opts) {
          const arr = (list || []).filter(Boolean);
          if (!arr.length) return false;
          const o = opts || {};
          const n = arr.length;
          const si = Number.isInteger(o.startIdx) ? (((o.startIdx % n) + n) % n) : 0;
          const src = arr[si];
          if (vtvRef.video && vtvRef.videoSrc === src) {
            try { if (vtvRef.video.paused && !vtvRef.video.ended) vtvRef.video.play().catch(() => {}); } catch (e) {}
            return true;
          }
          vtvRef.playlist = arr.slice();
          vtvRef.plOpts = opts || {};
          vtvRef.posters = Array.isArray(o.posters) ? o.posters.slice() : [];
          vtvRef.plIdx = si;
          vtvRef.startedAt = o.startedAt || Date.now();
          vtvRef.muted = true;                 // 프리워밍 중에는 항상 무음(소리는 오두막에 들어가면 켜진다)
          return vtvRef.setVideoSource(src, Object.assign({}, vtvRef.plOpts, { loop: n === 1, startedAt: vtvRef.startedAt, poster: vtvRef.posters[si] || '', prewarm: true }));
        },
        /* 프리워밍 취소 — 오두막에서 멀어져 들어가지 않았을 때: 받던 것을 멈추고 지운다 */
        cancelPrewarm() {
          if (!vtvRef._prewarmed || !vtvRef.video) return false;
          const v = vtvRef.video;
          try { v.pause(); } catch (e) {}
          if (v.parentNode) v.parentNode.removeChild(v);
          vtvRef.video = null; vtvRef.videoSrc = ''; vtvRef.usingVideo = false; vtvRef.plIdx = -1; vtvRef.startedAt = 0;
          vtvRef._prewarmed = false;
          return true;
        },
        /* 2026-12-23 — UTC 시계 동기화용: idx·시작 시각으로 영상을 맞춘다 */
        setIndex(idx, startedAt = Date.now()) {
          const n = vtvRef.playlist ? vtvRef.playlist.length : 0;
          if (!n) return false;
          const next = ((idx % n) + n) % n;
          vtvRef.plIdx = next;
          vtvRef.startedAt = Number(startedAt) || Date.now();
          const ok = vtvRef.setVideoSource(vtvRef.playlist[next], Object.assign({}, vtvRef.plOpts, { loop: n === 1, startedAt: vtvRef.startedAt, poster: (vtvRef.posters && vtvRef.posters[next]) || '' }));
          if (vtvRef.onChange) try { vtvRef.onChange(); } catch (e) {}
          return ok;
        },
        setVideoSource(src, opts) {
          const o = opts || {};
          if (!src) return false;
          const seekOff = o.startedAt ? Math.max(0, (Date.now() - o.startedAt) / 1000) : 0;
          /* VideoTexture 로 전환 — readyState>=2(loadeddata/canplay)이고 실제 재생(playing) 중일 때만 교체한다.
             준비 전에는 포스터(없으면 대기 캔버스)가 그대로 보여 검은 빈 텍스처 깜빡임이 없다. */
          function attachVideoTex(el) {
            if (vtvRef.video !== el || !el || el.readyState < 2) return;
            if (vtvRef.videoTex && vtvRef.videoTex.image === el) {
              if (vtvMat.map !== vtvRef.videoTex) { vtvMat.map = vtvRef.videoTex; vtvMat.needsUpdate = true; }
              vtvRef.usingVideo = true;
              return;
            }
            if (vtvRef.videoTex) { try { vtvRef.videoTex.dispose(); } catch (e) {} vtvRef.videoTex = null; }
            const vt = new THREE.VideoTexture(el);
            vt.colorSpace = THREE.SRGBColorSpace;
            vt.minFilter = THREE.LinearFilter;
            vt.magFilter = THREE.LinearFilter;
            vt.anisotropy = Math.min(8, vtvMaxAniso);
            vt.generateMipmaps = false;
            vt.needsUpdate = true;
            vtvRef.videoTex = vt;
            vtvMat.map = vt;
            vtvMat.color.setHex(0xffffff);
            vtvMat.needsUpdate = true;
            vtvRef.usingVideo = true;
          }
          if (vtvRef.video && vtvRef.videoSrc === src) {
            const sv = vtvRef.video;
            vtvRef._prewarmed = false;
            sv.muted = vtvRef.muted;
            sv.defaultMuted = vtvRef.muted;
            sv.volume = vtvRef.muted ? 0 : 0.6;
            try { sv.playbackRate = 1; sv.defaultPlaybackRate = 1; sv.preservesPitch = true; if ('webkitPreservesPitch' in sv) sv.webkitPreservesPitch = true; } catch (e) {}
            if (o.startedAt && !o.skipSeek && isFinite(sv.duration) && sv.duration > 0 && sv.readyState >= 3 && !sv.seeking) {
              const want = ((seekOff % sv.duration) + sv.duration) % sv.duration;
              if (Math.abs((sv.currentTime || 0) - want) > 0.5) { try { sv.currentTime = want; } catch (e) {} }
            } else if (!o.skipSeek && seekOff > 1 && isFinite(sv.duration) && sv.duration > 0) {
              try { sv.currentTime = seekOff % sv.duration; } catch (e) {}
            }
            if (!vtvRef.usingVideo && sv.readyState >= 2) attachVideoTex(sv);
            if (!vtvRef.muted) { try { sv.play().catch(() => {}); } catch (e) {} }
            return true;
          }
          const old = vtvRef.video;
          const isPrewarm = !!o.prewarm;
          const v = document.createElement('video');
          v.loop = o.loop !== false;
          v.muted = isPrewarm ? true : vtvRef.muted;
          v.defaultMuted = v.muted;
          v.volume = v.muted ? 0 : 0.6;
          v.playsInline = true;
          v.setAttribute('playsinline', '');
          v.setAttribute('webkit-playsinline', '');
          v.setAttribute('aria-hidden', 'true');
          v.setAttribute('preload', 'auto');
          v.crossOrigin = 'anonymous';
          try { v.defaultPlaybackRate = 1; v.playbackRate = 1; v.preservesPitch = true; if ('webkitPreservesPitch' in v) v.webkitPreservesPitch = true; } catch (e) {}
          v.style.cssText = 'position:fixed;left:0;top:0;width:2px;height:2px;opacity:0.001;pointer-events:none;z-index:-1;';
          v.src = src;                       // preload·속성을 먼저 세운 뒤 src (불필요한 재로드 방지)
          document.body.appendChild(v);
          vtvRef.video = v;
          vtvRef.videoSrc = src;
          vtvRef._prewarmed = isPrewarm;
          vtvRef.usingVideo = false;
          /* 포스터 이미지를 먼저 올려 두고(없거나 실패하면 기존 대기 캔버스 유지) 영상이 준비되면 바꾼다 */
          const posterUrl = o.poster || '';
          if (posterUrl) {
            if (vtvRef.posterSrc !== posterUrl || !vtvRef.posterTex) {
              vtvRef.posterSrc = posterUrl;
              try {
                new THREE.TextureLoader().load(posterUrl, (pt) => {
                  if (vtvRef.video !== v || vtvRef.usingVideo) return;
                  pt.colorSpace = THREE.SRGBColorSpace;
                  pt.generateMipmaps = false;
                  pt.minFilter = THREE.LinearFilter;
                  pt.magFilter = THREE.LinearFilter;
                  pt.anisotropy = Math.min(8, vtvMaxAniso);
                  pt.needsUpdate = true;
                  vtvRef.posterTex = pt;
                  if (!vtvRef.usingVideo) { vtvMat.map = pt; vtvMat.needsUpdate = true; }
                }, undefined, () => {});
              } catch (e) {}
            } else if (vtvRef.posterTex) {
              vtvMat.map = vtvRef.posterTex; vtvMat.needsUpdate = true;
            }
          }
          const swapSoon = () => { if (vtvRef.video !== v) return; requestAnimationFrame(() => attachVideoTex(v)); };
          v.addEventListener('loadeddata', swapSoon);
          v.addEventListener('canplay', swapSoon);
          v.addEventListener('playing', swapSoon);
          v.addEventListener('loadedmetadata', () => {
            /* 2026-12-23 — setIndex 로 나중에 바뀐 startedAt(UTC 시계 동기화)까지 반영해 시작 지점을 맞춘다 */
            const so = vtvRef.startedAt ? Math.max(0, (Date.now() - vtvRef.startedAt) / 1000) : seekOff;
            if (so > 1 && isFinite(v.duration) && v.duration > 0) {
              try { v.currentTime = so % v.duration; } catch (e) {}
            }
          });
          v.addEventListener('ended', () => {
            if (vtvRef.video !== v) return;
            vtvRef.startedAt = Date.now();
            /* 2026-12-23 — main.js 가 UTC 시계 동기화(onEnded)를 걸어 두면 그쪽이 다음 장면을 정한다 */
            if (typeof vtvRef.onEnded === 'function') { try { vtvRef.onEnded(); } catch (e) {} return; }
            if (vtvRef.playlist && vtvRef.playlist.length > 1) {
              const next = (vtvRef.plIdx + 1) % vtvRef.playlist.length;
              vtvRef.setIndex(next, Date.now());
            } else {
              try { v.currentTime = 0; v.play().catch(() => {}); } catch (e) {}
            }
            if (vtvRef.onChange) try { vtvRef.onChange(); } catch (e) {}
          });
          try { v.play().catch(() => {}); } catch (e) {}
          if (old && old !== v) { try { old.pause(); } catch (e) {} if (old.parentNode) old.parentNode.removeChild(old); }
          return true;
        },
        useIdle() {
          if (vtvRef.video) { try { vtvRef.video.pause(); } catch (e) {} if (vtvRef.video.parentNode) vtvRef.video.parentNode.removeChild(vtvRef.video); }
          vtvRef.video = null; vtvRef.videoSrc = ''; vtvRef.usingVideo = false; vtvRef.plIdx = -1; vtvRef._prewarmed = false;
          vtvMat.map = vtvTex; vtvMat.needsUpdate = true;
        },
        pause() { if (vtvRef.video) { try { vtvRef.video.pause(); } catch (e) {} } },
        resume() {
          if (!vtvRef.video) return Promise.resolve(false);
          try { const p = vtvRef.video.play(); return (p && typeof p.then === 'function') ? p : Promise.resolve(true); } catch (e) { return Promise.resolve(false); }
        },
        /* 2026-12-23 — 오두막 입장 시 소리 ON 자동 재생 (브라우저가 막으면 호출한 쪽에서 무음 폴백) */
        playSound() {
          vtvRef.setMuted(false);
          if (!vtvRef.video) return Promise.resolve(false);
          try { const p = vtvRef.video.play(); return (p && typeof p.then === 'function') ? p : Promise.resolve(true); } catch (e) { return Promise.reject(e); }
        },
      };
      world.roomTV = vtvRef;
      world.setVerticalTvPlaylist = (list, opts) => vtvRef.setPlaylist(list, opts);
      world.setVerticalTvSource = (src, opts) => vtvRef.setVideoSource(src, opts);
      world.clearVerticalTvSource = () => vtvRef.useIdle();
    }

    /* ------------------------------------------- 오두막 실내 창문 🪟 (2026-12-26 am32)
       윤승 님 — "실내 좀 답답해 보이는데 오두막 안에 좀 투명한 창문 좀 놓을까? 밖에 보일 수 있게."
       실내(한음이 방)는 지상 120m 위에 따로 만든 공간이라 바깥 광장이 그대로 비치지는 않는다.
       → 벽마다 '밖 보기 창'을 만든다: 나무 창틀·십자 창살 + 투명 유리, 그 뒤로 밤하늘·달·별·눈 덮인 언덕·
         전나무 숲·떨어지는 눈송이를 담은 작은 창밖 디오라마.
       · 북쪽 벽(TV 양옆) 2개 · 서쪽 벽(침대 위) 1개 · 동쪽 벽(소파 위) 1개 = 4개
       · 창밖 눈송이는 world.update 에서 방이 보일 때(cabinRoom.visible)만 떨어뜨린다. */
    const cabinWindows = [];
    world.cabinWindows = cabinWindows;
    {
      /* am38 — 창문 4개가 각자 다른 겨울밤 풍경을 보여 준다.
         (am36 의 '실제 광장 RT' 1개를 4창이 같이 쓰다 보니 너무 하얗고 4개가 똑같았다.
          외부 씬 추가 렌더(RT)를 없애 모바일 부하도 오히려 줄이고, 깊은 네이비~보라 겨울밤 대비를 살린
          캔버스 풍경 4종을 창문마다 따로 그린다.  ① 트리·오두막 마당  ② 달·별·전나무 숲
          ③ 콘서트장·불빛  ④ 눈사람·얼음길) */
      const makeWindowSceneTex = (kind, seed = 1) => {
        const S = 512;
        const cv = document.createElement('canvas'); cv.width = S; cv.height = S;
        const g = cv.getContext('2d');
        const R = mulberry32((seed | 0) * 977 + 13);
        /* 깊은 겨울밤 하늘 — 네이비 → 인디고 → 보라 (흰색으로 날아가지 않게 어둡게 유지) */
        const sky = g.createLinearGradient(0, 0, 0, S);
        sky.addColorStop(0, '#030714'); sky.addColorStop(0.30, '#08102e');
        sky.addColorStop(0.60, '#161544'); sky.addColorStop(0.82, '#2a1d54');
        sky.addColorStop(1, '#1c1538');
        g.fillStyle = sky; g.fillRect(0, 0, S, S);
        /* 은은한 보랏빛 오로라·운하 띠 */
        const band = g.createLinearGradient(0, 120, S, 300);
        band.addColorStop(0, 'rgba(92,74,170,0)'); band.addColorStop(0.45, 'rgba(104,86,190,0.22)');
        band.addColorStop(0.75, 'rgba(160,104,190,0.16)'); band.addColorStop(1, 'rgba(70,110,190,0)');
        g.fillStyle = band; g.fillRect(0, 120, S, 190);
        /* 별 — 작고 차분하게 */
        for (let i = 0; i < 120; i++) {
          const sx = R() * S, sy = R() * 330, sr = 0.45 + R() * 1.45;
          g.globalAlpha = 0.22 + R() * 0.62;
          g.fillStyle = i % 7 === 0 ? '#ffe2ae' : (i % 11 === 0 ? '#a9c4ff' : '#f4f1ff');
          g.beginPath(); g.arc(sx, sy, sr, 0, Math.PI * 2); g.fill();
        }
        g.globalAlpha = 1;
        /* 눈 덮인 언덕 — 흰색 대신 차분한 연보라·남색 */
        const hill = (baseY, amp, col, ph) => {
          g.fillStyle = col; g.beginPath(); g.moveTo(0, S); g.lineTo(0, baseY);
          for (let x = 0; x <= S; x += 16) {
            const y = baseY - Math.sin(x * 0.012 + ph) * amp - Math.sin(x * 0.029 + ph * 2.1) * amp * 0.32;
            g.lineTo(x, y);
          }
          g.lineTo(S, S); g.closePath(); g.fill();
        };
        const snowGround = (y0 = 404) => {
          const gg = g.createLinearGradient(0, y0, 0, S);
          gg.addColorStop(0, '#4a5a90'); gg.addColorStop(0.55, '#37447a'); gg.addColorStop(1, '#252f5e');
          g.fillStyle = gg; g.beginPath(); g.moveTo(0, S); g.lineTo(0, y0);
          for (let x = 0; x <= S; x += 16) g.lineTo(x, y0 - Math.sin(x * 0.02 + seed) * 9 - Math.sin(x * 0.05 + seed * 1.7) * 3);
          g.lineTo(S, S); g.closePath(); g.fill();
          for (let i = 0; i < 42; i++) {
            g.globalAlpha = 0.18 + R() * 0.35; g.fillStyle = '#9fb0e0';
            g.beginPath(); g.arc(R() * S, y0 + 6 + R() * (S - y0 - 8), 0.7 + R() * 1.3, 0, Math.PI * 2); g.fill();
          }
          g.globalAlpha = 1;
        };
        const pine = (x, baseY, h, col, capCol) => {
          g.fillStyle = col;
          for (let l = 0; l < 3; l++) {
            const lw = h * (0.50 - l * 0.12), ly = baseY - h + h * 0.26 * l, lh = h * 0.42;
            g.beginPath(); g.moveTo(x, ly); g.lineTo(x - lw, ly + lh); g.lineTo(x + lw, ly + lh); g.closePath(); g.fill();
          }
          if (capCol) {
            g.fillStyle = capCol; g.globalAlpha = 0.8;
            for (let l = 0; l < 3; l++) {
              const lw = h * (0.50 - l * 0.12) * 0.8, ly = baseY - h + h * 0.26 * l, lh = h * 0.26;
              g.beginPath(); g.moveTo(x, ly); g.lineTo(x - lw * 0.62, ly + lh); g.lineTo(x, ly + lh * 0.72); g.lineTo(x + lw * 0.62, ly + lh); g.closePath(); g.fill();
            }
            g.globalAlpha = 1;
          }
        };
        const warmGlow = (x, y, r, a = 0.5) => {
          const rg = g.createRadialGradient(x, y, 0, x, y, r);
          rg.addColorStop(0, `rgba(255,206,128,${a})`); rg.addColorStop(0.45, `rgba(255,170,90,${a * 0.35})`);
          rg.addColorStop(1, 'rgba(255,150,70,0)');
          g.fillStyle = rg; g.fillRect(x - r, y - r, r * 2, r * 2);
        };
        const moon = (mx, my, mr) => {
          const halo = g.createRadialGradient(mx, my, mr * 0.2, mx, my, mr * 4.6);
          halo.addColorStop(0, 'rgba(240,236,214,0.44)'); halo.addColorStop(0.35, 'rgba(176,186,246,0.16)');
          halo.addColorStop(1, 'rgba(120,140,230,0)');
          g.fillStyle = halo; g.fillRect(mx - mr * 5, my - mr * 5, mr * 10, mr * 10);
          g.fillStyle = '#e9e4cf'; g.beginPath(); g.arc(mx, my, mr, 0, Math.PI * 2); g.fill();
          g.fillStyle = 'rgba(182,190,222,0.55)';
          g.beginPath(); g.arc(mx - mr * 0.3, my - mr * 0.2, mr * 0.2, 0, Math.PI * 2); g.fill();
          g.beginPath(); g.arc(mx + mr * 0.34, my + mr * 0.28, mr * 0.15, 0, Math.PI * 2); g.fill();
        };

        if (kind === 'yard') {
          /* ① 트리·오두막 마당 — 크리스마스 트리 + 불 켜진 오두막 + 전구줄 */
          hill(346, 18, '#273367', seed + 0.4);
          snowGround(398);
          /* 오두막 (왼쪽) */
          const hx = 118, hy = 354;
          g.fillStyle = '#3a2a3f'; g.fillRect(hx - 58, hy - 62, 116, 62);
          g.fillStyle = '#241a30'; g.beginPath(); g.moveTo(hx - 72, hy - 60); g.lineTo(hx, hy - 116); g.lineTo(hx + 72, hy - 60); g.closePath(); g.fill();
          g.fillStyle = '#4d3c63'; g.fillRect(hx + 28, hy - 108, 16, 38);   // 굴뚝
          g.fillStyle = 'rgba(160,170,210,0.28)'; g.beginPath(); g.arc(hx + 38, hy - 118, 15, 0, Math.PI * 2); g.fill();
          g.fillStyle = '#ffcf7a'; g.fillRect(hx - 34, hy - 46, 26, 28); g.fillRect(hx + 12, hy - 46, 26, 28);
          g.strokeStyle = '#22162e'; g.lineWidth = 3;
          g.strokeRect(hx - 34, hy - 46, 26, 28); g.strokeRect(hx + 12, hy - 46, 26, 28);
          g.beginPath(); g.moveTo(hx - 21, hy - 46); g.lineTo(hx - 21, hy - 18); g.moveTo(hx + 25, hy - 46); g.lineTo(hx + 25, hy - 18); g.stroke();
          warmGlow(hx - 20, hy - 32, 60, 0.32); warmGlow(hx + 26, hy - 32, 60, 0.32);
          /* 크리스마스 트리 (오른쪽) */
          const tx = 330, ty = 408, th = 250;
          g.fillStyle = '#2f2340'; g.fillRect(tx - 9, ty - 16, 18, 22);
          for (let l = 0; l < 4; l++) {
            const lw = 108 - l * 22, ly = ty - th + l * 52, lh = 86 - l * 8;
            g.fillStyle = l % 2 ? '#123a49' : '#0f3142';
            g.beginPath(); g.moveTo(tx, ly); g.lineTo(tx - lw, ly + lh); g.lineTo(tx + lw, ly + lh); g.closePath(); g.fill();
          }
          /* 트리 불빛 + 별 */
          for (let i = 0; i < 46; i++) {
            const yy = ty - 30 - R() * (th - 40), t = (ty - yy) / th;
            const ww = 100 * t; const xx = tx + (R() - 0.5) * ww * 1.6;
            g.fillStyle = i % 3 === 0 ? '#ffd884' : (i % 3 === 1 ? '#ff9fbe' : '#8fd6ff');
            g.globalAlpha = 0.55 + R() * 0.45;
            g.beginPath(); g.arc(xx, yy, 2 + R() * 2.1, 0, Math.PI * 2); g.fill();
          }
          g.globalAlpha = 1;
          warmGlow(tx, ty - th + 14, 46, 0.55);
          g.fillStyle = '#ffe29a'; g.beginPath();
          for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? 5 : 13; g.lineTo(tx + Math.cos(a) * rr, ty - th + 12 + Math.sin(a) * rr); }
          g.closePath(); g.fill();
          /* 오두막 ↔ 트리 전구줄 */
          g.strokeStyle = 'rgba(30,24,56,0.9)'; g.lineWidth = 2;
          g.beginPath(); g.moveTo(hx + 60, hy - 60); g.quadraticCurveTo(228, hy - 30, tx - 56, ty - th + 140); g.stroke();
          for (let i = 0; i < 12; i++) {
            const t = (i + 0.5) / 12, x = (1 - t) * (hx + 60) + t * (tx - 56) + (1 - t) * t * 150;
            const y = (1 - t) * (hy - 60) + t * (ty - th + 140) - Math.sin(Math.PI * t) * 42 + 18;
            g.fillStyle = i % 2 ? '#ffdb8a' : '#ffadc8'; g.beginPath(); g.arc(x, y, 3.2, 0, Math.PI * 2); g.fill();
            warmGlow(x, y, 17, 0.32);
          }
          /* 눈길 */
          g.strokeStyle = 'rgba(112,130,190,0.55)'; g.lineWidth = 22; g.lineCap = 'round';
          g.beginPath(); g.moveTo(210, 508); g.quadraticCurveTo(250, 452, 212, 404); g.stroke();
          for (let i = 0; i < 6; i++) pine(28 + i * 38, 392 + (i % 2) * 6, 36 + (i % 3) * 12, '#0d2338', '#4b5f96');
        } else if (kind === 'forest') {
          /* ② 달·별·전나무 숲 */
          moon(122, 96, 30);
          hill(344, 20, '#1d2858', seed + 1.1);
          for (let i = 0; i < 18; i++) pine(10 + R() * 492, 368 + R() * 18, 46 + R() * 56, i % 2 ? '#0d2438' : '#0a1e30', null);
          hill(392, 14, '#2a3770', seed + 2.3);
          snowGround(424);
          for (let i = 0; i < 5; i++) {
            const x = 38 + i * 108 + (R() - 0.5) * 40, h = 118 + R() * 64;
            pine(x, 462, h, i % 2 ? '#0b2033' : '#081b2c', '#5d70a8');
          }
          /* 멀리 전나무 사이 작은 따뜻한 불빛 */
          warmGlow(396, 372, 26, 0.45); g.fillStyle = '#ffd58a'; g.fillRect(393, 369, 6, 5);
          warmGlow(70, 380, 20, 0.35); g.fillStyle = '#ffd58a'; g.fillRect(68, 378, 4, 4);
        } else if (kind === 'concert') {
          /* ③ 콘서트장·불빛 — 무대 실루엣 + 스포트라이트 빔 + 응원봉 물결 */
          hill(360, 14, '#1b1c4c', seed + 0.8);
          /* 무대 프레임 */
          g.fillStyle = '#120f2c'; g.fillRect(96, 336, 320, 76);
          g.fillStyle = '#191540'; g.fillRect(140, 300, 232, 40);
          g.strokeStyle = '#2b2a6a'; g.lineWidth = 5;
          g.beginPath(); g.moveTo(96, 336); g.lineTo(96, 250); g.lineTo(416, 250); g.lineTo(416, 336); g.moveTo(256, 220); g.lineTo(256, 250); g.stroke();
          /* 스포트라이트 빔 5개 */
          const beams = [[168, '#ff8fd0'], [212, '#7fd8ff'], [256, '#ffd884'], [300, '#b49aff'], [344, '#7ff0d0']];
          beams.forEach(([bx, col], i) => {
            const gr = g.createLinearGradient(bx, 250, 256 + (i - 2) * 44, 430);
            gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(40,30,90,0)');
            g.globalAlpha = 0.30; g.fillStyle = gr;
            g.beginPath(); g.moveTo(bx - 7, 250); g.lineTo(bx + 7, 250); g.lineTo(256 + (i - 2) * 62 + 46, 440); g.lineTo(256 + (i - 2) * 62 - 46, 440); g.closePath(); g.fill();
            g.globalAlpha = 1;
            g.fillStyle = col; g.beginPath(); g.arc(bx, 250, 6, 0, Math.PI * 2); g.fill();
            warmGlow(bx, 250, 22, 0.35);
          });
          /* 무대 위 조명 줄 */
          for (let i = 0; i < 15; i++) {
            const x = 108 + i * 21.5;
            g.fillStyle = i % 3 === 0 ? '#ffd884' : (i % 3 === 1 ? '#ff9fcf' : '#8fd8ff');
            g.globalAlpha = 0.75 + R() * 0.25; g.beginPath(); g.arc(x, 306 + Math.sin(i * 1.4) * 3, 3, 0, Math.PI * 2); g.fill();
          }
          g.globalAlpha = 1;
          /* 객석 물결 — 어두운 군중 + 응원봉 */
          const g2 = g.createLinearGradient(0, 412, 0, S);
          g2.addColorStop(0, '#0b0d26'); g2.addColorStop(1, '#06081a');
          g.fillStyle = g2; g.beginPath(); g.moveTo(0, S); g.lineTo(0, 438);
          for (let x = 0; x <= S; x += 14) g.lineTo(x, 426 - Math.sin(x * 0.05 + seed) * 10 - Math.sin(x * 0.13) * 5);
          g.lineTo(S, S); g.closePath(); g.fill();
          for (let i = 0; i < 78; i++) {
            const x = R() * S, y = 432 + R() * 68, col = i % 4 === 0 ? '#ffd884' : (i % 4 === 1 ? '#ff8fc8' : (i % 4 === 2 ? '#7fd8ff' : '#c4a6ff'));
            g.globalAlpha = 0.45 + R() * 0.5; g.fillStyle = col;
            g.beginPath(); g.arc(x, y, 1.8 + R() * 2.2, 0, Math.PI * 2); g.fill();
            if (i % 5 === 0) warmGlow(x, y, 14, 0.25);
          }
          g.globalAlpha = 1;
        } else {
          /* ④ 눈사람·얼음길 — 눈사람 + 반짝이는 얼음길 + 등불 */
          moon(398, 88, 24);
          hill(344, 20, '#1c2859', seed + 0.6);
          for (let i = 0; i < 10; i++) pine(16 + R() * 480, 366 + R() * 16, 44 + R() * 58, i % 2 ? '#0d2438' : '#0a1d2f', '#4e6199');
          snowGround(392);
          /* 얼음길 — 아래에서 언덕 위로 굽이치는 푸른빛 */
          const ice = g.createLinearGradient(180, 512, 330, 360);
          ice.addColorStop(0, '#5d7fc7'); ice.addColorStop(0.55, '#7fa2e2'); ice.addColorStop(1, '#45609f');
          g.strokeStyle = ice; g.lineWidth = 46; g.lineCap = 'round'; g.globalAlpha = 0.9;
          g.beginPath(); g.moveTo(150, 512); g.bezierCurveTo(230, 468, 300, 448, 292, 396); g.stroke();
          g.globalAlpha = 1;
          g.strokeStyle = 'rgba(198,220,255,0.6)'; g.lineWidth = 4;
          g.beginPath(); g.moveTo(162, 506); g.bezierCurveTo(236, 464, 298, 444, 288, 398); g.stroke();
          g.strokeStyle = 'rgba(232,242,255,0.38)'; g.lineWidth = 2;
          g.beginPath(); g.moveTo(138, 490); g.lineTo(162, 474); g.moveTo(230, 436); g.lineTo(256, 448); g.moveTo(268, 420); g.lineTo(294, 430); g.stroke();
          /* 눈사람 */
          const sx = 150, sy = 420;
          g.fillStyle = '#b6c4e8'; g.beginPath(); g.arc(sx, sy - 26, 40, 0, Math.PI * 2); g.fill();
          g.fillStyle = '#a6b5de'; g.beginPath(); g.arc(sx, sy - 88, 30, 0, Math.PI * 2); g.fill();
          g.fillStyle = '#bcc9ec'; g.beginPath(); g.arc(sx, sy - 136, 21, 0, Math.PI * 2); g.fill();
          g.fillStyle = 'rgba(64,80,138,0.45)'; g.beginPath(); g.arc(sx + 14, sy - 14, 30, 0, Math.PI * 2); g.fill();
          g.fillStyle = '#d8d2c4'; g.beginPath(); g.moveTo(sx, sy - 138); g.lineTo(sx + 22, sy - 130); g.lineTo(sx, sy - 124); g.closePath(); g.fill();
          g.fillStyle = '#191626';
          g.beginPath(); g.arc(sx - 8, sy - 142, 3, 0, Math.PI * 2); g.arc(sx + 8, sy - 142, 3, 0, Math.PI * 2); g.fill();
          g.fillStyle = '#18141f'; g.fillRect(sx - 24, sy - 162, 48, 6); g.fillRect(sx - 15, sy - 184, 30, 24);
          g.fillStyle = '#c87493'; g.beginPath(); g.ellipse(sx, sy - 116, 25, 7, 0, 0, Math.PI * 2); g.fill();
          g.fillStyle = '#b45f7e'; g.fillRect(sx + 16, sy - 114, 9, 32);
          g.strokeStyle = '#2e2440'; g.lineWidth = 5; g.lineCap = 'round';
          g.beginPath(); g.moveTo(sx - 26, sy - 38); g.lineTo(sx - 58, sy - 56); g.moveTo(sx + 26, sy - 38); g.lineTo(sx + 54, sy - 58); g.stroke();
          g.fillStyle = '#1a1728'; g.beginPath(); g.arc(sx, sy - 54, 4, 0, Math.PI * 2); g.arc(sx, sy - 38, 4, 0, Math.PI * 2); g.fill();
          /* 얼음길 등불 2개 */
          for (const [lx, ly] of [[310, 392], [248, 472]]) {
            g.strokeStyle = '#1b1830'; g.lineWidth = 4; g.beginPath(); g.moveTo(lx, ly); g.lineTo(lx, ly + 34); g.stroke();
            warmGlow(lx, ly, 34, 0.5); g.fillStyle = '#ffdc96'; g.beginPath(); g.arc(lx, ly, 5, 0, Math.PI * 2); g.fill();
          }
        }
        /* 눈 내리는 점 (정적 텍스처용 — 실제 눈송이는 별도 파티클) */
        for (let i = 0; i < 36; i++) {
          g.globalAlpha = 0.12 + R() * 0.3; g.fillStyle = '#cfd9ff';
          g.beginPath(); g.arc(R() * S, R() * S, 0.6 + R() * 1.3, 0, Math.PI * 2); g.fill();
        }
        g.globalAlpha = 1;
        const tex = new THREE.CanvasTexture(cv);
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.minFilter = THREE.LinearFilter; tex.magFilter = THREE.LinearFilter; tex.generateMipmaps = false;
        return tex;
      };
      const makeNightViewTex = (seed, moonSide) => makeWindowSceneTex('forest', seed);
      world._makeWindowSceneTex = makeWindowSceneTex;
      world._makeNightViewTex = makeNightViewTex;   // 다락방 창문이 재사용

      /* am40 — 창문 풍경: 실제 게임 광장 각도별 야경 캡처 4종(assets/cabin_windows/win_*.jpg)
         · 1층·2층 공용 텍스처 캐시 · RT 없음(렉 0) · 로드 전엔 위 캔버스 풍경이 잠깐 보인다 */
      const WIN_PHOTO_NAME = { yard: 'win_tree', concert: 'win_concert', forest: 'win_field', snowman: 'win_skate' };
      const winPhotoCache = {};
      const winPhotoTex = (name) => {
        if (winPhotoCache[name]) return winPhotoCache[name];
        const tex = new THREE.TextureLoader().load('./assets/cabin_windows/' + name + '.jpg', (t) => {
          t.colorSpace = THREE.SRGBColorSpace; t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = false;
          t.needsUpdate = true;
          for (const cw of cabinWindows) if (cw.photoName === name && cw.backMat) { cw.backMat.map = t; cw.backMat.needsUpdate = true; }
          for (const aw of (world.atticWindows || [])) {
            if (aw.userData.windowPhoto === name && aw.userData.windowBackMat) { aw.userData.windowBackMat.map = t; aw.userData.windowBackMat.needsUpdate = true; }
          }
        }, undefined, () => {});
        tex.colorSpace = THREE.SRGBColorSpace; tex.minFilter = THREE.LinearFilter; tex.magFilter = THREE.LinearFilter; tex.generateMipmaps = false;
        winPhotoCache[name] = tex;
        return tex;
      };
      world._winPhotoTex = winPhotoTex;
      world.cabinWindowPhotoNames = WIN_PHOTO_NAME;

      const wfMat = new THREE.MeshStandardMaterial({ color: 0x4b2f1c, roughness: 0.8 });
      const wfMat2 = new THREE.MeshStandardMaterial({ color: 0x6b452a, roughness: 0.72 });
      const wGlassMat = new THREE.MeshStandardMaterial({
        color: 0xcfe6ff, roughness: 0.06, metalness: 0.2, transparent: true, opacity: 0.14, depthWrite: false,
      });
      const wStreakMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.055, depthWrite: false, side: THREE.DoubleSide });

      const addCabinWindow = (cfg) => {
        const { w, h, x, y, z, ry, seed, kind } = cfg;
        const grp = new THREE.Group();
        grp.position.set(x, y, z);
        grp.rotation.y = ry;
        grp.userData.isCabinWindow = true;
        grp.userData.windowKind = kind || 'forest';
        room.add(grp);
        const R = mulberry32(seed + 77);

        /* 창밖 — am40: 실제 게임 광장 야경 캡처(jpg 4종) + 창문마다 다른 눈송이 파티클 · RT 제거(모바일 부하 0) */
        const sceneTex = makeWindowSceneTex(kind || 'forest', seed);        // 사진 로드 전 잠깐 보이는 폴백
        const photoName = WIN_PHOTO_NAME[kind || 'forest'] || 'win_field';
        const photoTex = winPhotoTex(photoName);
        const backMat = new THREE.MeshBasicMaterial({ map: (photoTex && photoTex.image) ? photoTex : sceneTex, toneMapped: false, fog: false });
        const back = new THREE.Mesh(new THREE.PlaneGeometry(w + 0.04, h + 0.04), backMat);
        back.position.z = 0.05;
        grp.add(back);

        // 창밖 떨어지는 눈송이
        const SN = 26;
        const sPos = new Float32Array(SN * 3), sSpd = new Float32Array(SN), sPh = new Float32Array(SN);
        for (let i = 0; i < SN; i++) {
          sPos[i * 3] = (R() - 0.5) * (w - 0.25);
          sPos[i * 3 + 1] = (R() - 0.5) * (h - 0.2);
          sPos[i * 3 + 2] = 0.08 + R() * 0.17;
          sSpd[i] = 0.22 + R() * 0.3;
          sPh[i] = R() * 6.283;
        }
        const sGeo = new THREE.BufferGeometry();
        sGeo.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
        const sMat = new THREE.PointsMaterial({ size: 0.1, map: flakeTex, color: 0xd6e2ff, transparent: true, opacity: 0.85, depthWrite: false, sizeAttenuation: true });
        const sPts = new THREE.Points(sGeo, sMat);
        sPts.frustumCulled = false;
        grp.add(sPts);

        // 십자 창살
        const mull = 0.09;
        const vBar = new THREE.Mesh(new THREE.BoxGeometry(mull, h, 0.09), wfMat); vBar.position.z = 0.27; grp.add(vBar);
        const hBar = new THREE.Mesh(new THREE.BoxGeometry(w, mull, 0.09), wfMat); hBar.position.set(0, h * 0.14, 0.27); grp.add(hBar);

        // 투명 유리 + 유리 반사 (대각선 두 줄 — 아주 은은하게)
        const glass = new THREE.Mesh(new THREE.PlaneGeometry(w, h), wGlassMat);
        glass.position.z = 0.30; glass.renderOrder = 2; grp.add(glass);
        for (const [gx, gw, rot] of [[-w * 0.18, 0.16, -0.55], [w * 0.06, 0.06, -0.55]]) {
          const streak = new THREE.Mesh(new THREE.PlaneGeometry(gw * 3.4, h * 0.86), wStreakMat);
          streak.position.set(gx, 0, 0.305); streak.rotation.z = rot; streak.renderOrder = 3;
          grp.add(streak);
        }

        // 창틀 테두리 4변 (벽에서 0.44m 튀어나온 깊은 창틀) + 실내 쪽 창턱 선반
        const t = 0.22, dep = 0.44, zC = 0.19;
        const bTop = new THREE.Mesh(new THREE.BoxGeometry(w + t * 2, t, dep), wfMat); bTop.position.set(0, h / 2 + t / 2, zC); grp.add(bTop);
        const bBot = new THREE.Mesh(new THREE.BoxGeometry(w + t * 2, t, dep), wfMat); bBot.position.set(0, -h / 2 - t / 2, zC); grp.add(bBot);
        const bLft = new THREE.Mesh(new THREE.BoxGeometry(t, h, dep), wfMat); bLft.position.set(-w / 2 - t / 2, 0, zC); grp.add(bLft);
        const bRgt = new THREE.Mesh(new THREE.BoxGeometry(t, h, dep), wfMat); bRgt.position.set(w / 2 + t / 2, 0, zC); grp.add(bRgt);
        const sill = new THREE.Mesh(new THREE.BoxGeometry(w + t * 2 + 0.34, 0.12, 0.62), wfMat2);
        sill.position.set(0, -h / 2 - t, 0.3);
        grp.add(sill);

        cabinWindows.push({ grp, sPos, sSpd, sPh, sGeo, sPts, w, h, count: SN, back, backMat, kind: kind || 'forest', photoName, fallbackTex: sceneTex, sceneTex, photoTex });
      };

      /* am42 — 윤승 님 "여기 창문 없는 게 깔끔할 듯" (IMG_6956 빨간 X): 1층 오두막 정면(북쪽) 벽 — 벽난로 위 세로 TV 양쪽의 작은 창문 2개 제거
         → 양옆 사진 액자 2개 + 중앙 세로 TV만 남긴다 */
      // (북쪽 벽 창문 없음 — 서쪽·동쪽 벽 창문 2개만 유지)
      // 서쪽 벽 — 침대 위 1개: ② 달·별·전나무 숲
      addCabinWindow({ w: 3.3, h: 3.4, x: -RW / 2 + 0.02, y: 5.9, z: -1.0, ry: Math.PI / 2, seed: 1203, kind: 'forest' });
      // 동쪽 벽 — 소파 위 1개: ④ 눈사람·얼음길
      addCabinWindow({ w: 3.3, h: 3.4, x: RW / 2 - 0.02, y: 5.9, z: 0.6, ry: -Math.PI / 2, seed: 1204, kind: 'snowman' });

      world.cabinWindowScenes = cabinWindows.map((cw) => cw.kind);
      world.cabinWindowPhotos = cabinWindows.map((cw) => cw.photoName);
      world.cabinViewRT = null;
      world.cabinViewCam = null;
      world.cabinViewRenders = 0;
      world.updateCabinWindows = (dt, t) => {
        if (room.visible) {
        /* am38 — 캔버스 텍스처가 첫 프레임에 GPU 업로드되지 않고 어둡게 남는 경우가 있어(서쪽 창) 첫 5프레임 동안 한 번 더 needsUpdate */
        if ((world._cwKick || 0) < 5) {
          world._cwKick = (world._cwKick || 0) + 1;
          for (const cw of cabinWindows) { if (cw.fallbackTex) cw.fallbackTex.needsUpdate = true; if (cw.photoTex && cw.photoTex.image) cw.photoTex.needsUpdate = true; if (cw.backMat) cw.backMat.needsUpdate = true; }
        }
        for (const cw of cabinWindows) {
          const a = cw.sPos;
          for (let i = 0; i < cw.count; i++) {
            const iy = i * 3 + 1;
            a[iy] -= dt * cw.sSpd[i];
            a[i * 3] += Math.sin(t * 0.9 + cw.sPh[i]) * dt * 0.06;
            if (a[iy] < -cw.h / 2) { a[iy] = cw.h / 2; a[i * 3] = (((i * 37) % 100) / 100 - 0.5) * (cw.w - 0.25); }
          }
          cw.sGeo.attributes.position.needsUpdate = true;
        }
        }
        /* am40 — 2층 다락방 창문 눈송이도 같은 틱에서 (attic 은 이 블록 스코프 밖이라 world.atticRoom 참조) */
        if (world.atticRoom && world.atticRoom.visible && world.updateAtticWindowSnow) world.updateAtticWindowSnow(dt, t);
      };
    }

    /* ============================================================ 🧧 am100 #20 — 오두막 1층 실내 '복주머니 소원나무'
       윤승 님(IMG_7421): 1층 남쪽 벽 — 왼쪽 액자(비니 장한음 idx6 · x -11.5)와 오른쪽 빨간 소파 위 세로 TV(0) 사이 빈 벽 앞.
       · 자리: 남쪽 벽 문(x -3.4)과 왼쪽 액자(-9.27) 사이 빈 벽 앞 (-6.75, 17.55) · 아담한 실내 트리(높이 ~2.6m)
       · 광장 금빛 복주머니 거치대(world.wishRack)와 '완전히 같은' WISH 데이터로 동기화 — main.js wishApplyRack 이
         두 곳 모두에 같은 목록(최대 30개 · 색·id)을 건다 · 모달(#wish-modal)도 같은 것 하나를 쓴다
       · 복주머니 30칸(아래 9 · 1.02m r1.00 / 8 · 1.60m r0.84 / 7 · 2.05m r0.65 / 6 · 2.42m r0.44) — 앞(방 안쪽 −z)부터 채운다 */
    /* ============================================================ 🧧 am101 #7 — 복주머니 소원나무 공용 빌더
       윤승 님 — "새해 소원 나무(복주머니) 2곳 추가 + 4곳 전부 완전 동기화":
         · 기존 광장 금빛 거치대(world.wishRack · 전광판 오른쪽) + am100 오두막 1층 소원나무(world.cabinWishTree)
         · + 투표함 왼쪽(world.wishTreeVoteLeft) + 케이크 계단 왼쪽(world.wishTreeCakeLeft)
       네 곳 모두 main.js wishApplyRack 이 '같은 목록(개수·색·id)'을 걸어 완전히 동기화하고,
       누르면 같은 소원 모달(#wish-modal)이 열린다.
       · Geometry/Material 은 4그루가 나눠 쓴다(_wtShared) — 새 Geometry 0개(히트박스·라벨 스프라이트만 1개씩) */
    const _wtShared = (() => {
      let c = null;
      return () => {
        if (c) return c;
        const colMats = {
          red: new THREE.MeshStandardMaterial({ color: 0xd4343c, roughness: 0.48, metalness: 0.05, emissive: 0x3a0508, emissiveIntensity: 0.42 }),
          gold: new THREE.MeshStandardMaterial({ color: 0xf0b23e, roughness: 0.4, metalness: 0.25, emissive: 0x4a2e04, emissiveIntensity: 0.44 }),
          pink: new THREE.MeshStandardMaterial({ color: 0xf58fbb, roughness: 0.48, metalness: 0.05, emissive: 0x3c1226, emissiveIntensity: 0.38 }),
          lavender: new THREE.MeshStandardMaterial({ color: 0xb59cf0, roughness: 0.48, metalness: 0.05, emissive: 0x241a40, emissiveIntensity: 0.38 }),
        };
        c = {
          mPot: new THREE.MeshStandardMaterial({ color: 0x7a2230, roughness: 0.55, metalness: 0.12, emissive: 0x1c0508, emissiveIntensity: 0.28 }),
          mGold: new THREE.MeshStandardMaterial({ color: 0xefc25c, roughness: 0.36, metalness: 0.6, emissive: 0x3a2a07, emissiveIntensity: 0.32 }),
          mGoldDeep: new THREE.MeshStandardMaterial({ color: 0xc8963a, roughness: 0.44, metalness: 0.55, emissive: 0x2a1c04, emissiveIntensity: 0.22 }),
          mLeaf: new THREE.MeshStandardMaterial({ color: 0x2a6042, roughness: 0.8, emissive: 0x0a1c12, emissiveIntensity: 0.35 }),
          mLeaf2: new THREE.MeshStandardMaterial({ color: 0x31704e, roughness: 0.78, emissive: 0x0c2216, emissiveIntensity: 0.35 }),
          /* ⛄ am102 #19 — 흰색(화이트 트리) 잎 재질 (윤승 님 "캐이크옆만 흰색") — 복주머니 색이 더 선명하게 */
          mLeafW: new THREE.MeshStandardMaterial({ color: 0xf6f9ff, roughness: 0.82, emissive: 0x6a7890, emissiveIntensity: 0.3 }),
          mLeafW2: new THREE.MeshStandardMaterial({ color: 0xe6eef8, roughness: 0.8, emissive: 0x5a6a84, emissiveIntensity: 0.28 }),
          mTrunk: new THREE.MeshStandardMaterial({ color: 0x6a4528, roughness: 0.85 }),
          mLamp: new THREE.MeshBasicMaterial({ color: 0xffe3a2, toneMapped: false }),
          mStar: new THREE.MeshBasicMaterial({ color: 0xffd76a, toneMapped: false }),
          colMats,
          gPot: new THREE.CylinderGeometry(0.40, 0.32, 0.34, 16),
          gPotRim: new THREE.TorusGeometry(0.40, 0.028, 8, 20),
          gSnow: new THREE.CylinderGeometry(0.375, 0.365, 0.05, 16),
          gTrunk: new THREE.CylinderGeometry(0.075, 0.105, 0.78, 10),
          gC1: new THREE.ConeGeometry(0.98, 0.96, 14),
          gC2: new THREE.ConeGeometry(0.76, 0.86, 14),
          gC3: new THREE.ConeGeometry(0.52, 0.74, 12),
          gStar: new THREE.OctahedronGeometry(0.11, 0),
          gBulb: new THREE.SphereGeometry(0.032, 8, 6),
          gRing: new THREE.TorusGeometry(0.026, 0.006, 6, 10),
          gStr: new THREE.CylinderGeometry(0.005, 0.005, 0.075, 5),
          gBand: new THREE.CylinderGeometry(0.032, 0.042, 0.042, 10),
          gBody: (() => { const g = new THREE.SphereGeometry(0.098, 12, 10); g.scale(1, 1.05, 0.86); return g; })(),
          gTas: new THREE.CylinderGeometry(0.010, 0.026, 0.092, 8),
          gHit: new THREE.BoxGeometry(1, 1, 1),
          hitMat: new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, colorWrite: false }),
          labelTex: null, labelMat: null,
          geos: [], mats: [],
        };
        c.geos = [c.gPot, c.gPotRim, c.gSnow, c.gTrunk, c.gC1, c.gC2, c.gC3, c.gStar, c.gBulb, c.gRing, c.gStr, c.gBand, c.gBody, c.gTas, c.gHit];
        c.mats = [c.mPot, c.mGold, c.mGoldDeep, c.mLeaf, c.mLeaf2, c.mLeafW, c.mLeafW2, c.mTrunk, c.mLamp, c.mStar, ...Object.values(colMats)];
        for (const g of c.geos) g.userData.shared = true;
        for (const m of c.mats) m.userData.shared = true;
        return c;
      };
    })();
    const WISH_TREE_ROWS = [
      { y: 1.02, n: 9, r: 1.00 },
      { y: 1.60, n: 8, r: 0.84 },
      { y: 2.05, n: 7, r: 0.65 },
      { y: 2.42, n: 6, r: 0.44 },
    ];
    let _wishTreeSlots = null;
    function _wishTreeSlotsOf() {
      if (_wishTreeSlots) return _wishTreeSlots;
      const sl = [];
      for (let ri = 0; ri < WISH_TREE_ROWS.length; ri++) {
        const row = WISH_TREE_ROWS[ri];
        for (let k = 0; k < row.n; k++) {
          const a = (k / row.n) * Math.PI * 2 + ri * 0.42;
          const sx = Math.cos(a) * row.r, sz = Math.sin(a) * row.r;
          sl.push({ x: sx, y: row.y, z: sz, row: ri, key: Math.abs(Math.atan2(sx, -sz)) + ri * 0.12 });
        }
      }
      sl.sort((a, b) => a.key - b.key);
      _wishTreeSlots = sl;
      return sl;
    }
    function _wishTreeLabel() {
      const S = _wtShared();
      if (S.labelMat) return S.labelMat;
      const cv = makeCanvas(768, 172), ctx = cv.getContext('2d');
      const tx = tex(cv);
      const draw = () => {
        const c = ctx, W = 768, H = 172;
        c.clearRect(0, 0, W, H);
        c.beginPath(); const x0 = 8, y0 = 10, w0 = W - 16, h0 = H - 20, rr = 72;
        c.moveTo(x0 + rr, y0); c.arcTo(x0 + w0, y0, x0 + w0, y0 + h0, rr); c.arcTo(x0 + w0, y0 + h0, x0, y0 + h0, rr); c.arcTo(x0, y0 + h0, x0, y0, rr); c.arcTo(x0, y0, x0 + w0, y0, rr); c.closePath();
        c.fillStyle = 'rgba(30,32,20,.82)'; c.fill(); c.lineWidth = 7; c.strokeStyle = 'rgba(255,214,120,.95)'; c.stroke();
        c.textAlign = 'center'; c.textBaseline = 'middle';
        c.font = '700 62px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; c.fillStyle = '#ffeab4';
        c.fillText('🧧 새해 소원 나무', W / 2, H / 2 + 4);
        tx.needsUpdate = true;
      };
      draw();
      try { if (document.fonts) { document.fonts.load('700 62px Jua').then(() => { try { draw(); } catch (e) {} }).catch(() => {}); } } catch (e) {}
      S.labelTex = tx;
      S.labelMat = new THREE.SpriteMaterial({ map: tx, transparent: true, depthWrite: false, fog: false });
      S.labelMat.userData.shared = true;
      return S.labelMat;
    }
    /* cfg: { name, parent, x, y, z, rotY, scale, hitName, worldY } */
    function makeWishTree(cfg) {
      const S = _wtShared();
      const sc = cfg.scale || 1;
      const grp = new THREE.Group(); grp.name = cfg.name;
      grp.position.set(cfg.x, cfg.y, cfg.z);
      if (cfg.rotY) grp.rotation.y = cfg.rotY;
      if (sc !== 1) grp.scale.setScalar(sc);
      (cfg.parent || scene).add(grp);
      const pot = new THREE.Mesh(S.gPot, S.mPot); pot.position.y = 0.17; grp.add(pot);
      const potRim = new THREE.Mesh(S.gPotRim, S.mGold); potRim.rotation.x = Math.PI / 2; potRim.position.y = 0.34; grp.add(potRim);
      const snow = new THREE.Mesh(S.gSnow, matSnowFlat); snow.position.y = 0.355; grp.add(snow);
      const trunk = new THREE.Mesh(S.gTrunk, S.mTrunk); trunk.position.y = 0.72; grp.add(trunk);
      /* ⛄ am102 #19 — cfg.white 면 흰색(화이트 트리) 잎 */
      const c1 = new THREE.Mesh(S.gC1, cfg.white ? S.mLeafW : S.mLeaf); c1.position.y = 1.48; grp.add(c1);
      const c2 = new THREE.Mesh(S.gC2, cfg.white ? S.mLeafW2 : S.mLeaf2); c2.position.y = 2.06; grp.add(c2);
      const c3 = new THREE.Mesh(S.gC3, cfg.white ? S.mLeafW : S.mLeaf); c3.position.y = 2.56; grp.add(c3);
      const star = new THREE.Mesh(S.gStar, S.mStar); star.position.y = 3.02; grp.add(star);
      /* 🔧 am101 성능 — 전구 8개·고리 30개는 InstancedMesh 1개씩으로 (나무 1그루당 draw call 2개로 묶음) */
      const _m4 = new THREE.Matrix4(), _iq = new THREE.Quaternion(), _ie = new THREE.Euler(), _ip = new THREE.Vector3(), _is = new THREE.Vector3();
      const bulbIM = new THREE.InstancedMesh(S.gBulb, S.mLamp, 8);
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 + 0.3, yy = 1.34 + (i % 3) * 0.42;
        const rr = (yy < 1.6 ? 0.74 : yy < 2.1 ? 0.56 : 0.38);
        _ip.set(Math.cos(a) * rr, yy, Math.sin(a) * rr); _is.set(1, 1, 1); _iq.set(0, 0, 0, 1); _m4.compose(_ip, _iq, _is); bulbIM.setMatrixAt(i, _m4);
      }
      bulbIM.instanceMatrix.needsUpdate = true; bulbIM.frustumCulled = false; grp.add(bulbIM);
      const slots = _wishTreeSlotsOf();
      const ringIM = new THREE.InstancedMesh(S.gRing, S.mGoldDeep, slots.length);
      for (let i = 0; i < slots.length; i++) {
        const sl = slots[i];
        _ie.set(0, Math.atan2(sl.x, sl.z), 0); _iq.setFromEuler(_ie);
        _ip.set(sl.x, sl.y - 0.02, sl.z); _is.set(0.86, 0.86, 0.86); _m4.compose(_ip, _iq, _is); ringIM.setMatrixAt(i, _m4);
      }
      ringIM.instanceMatrix.needsUpdate = true; ringIM.frustumCulled = false; grp.add(ringIM);
      const pouches = [];
      for (let i = 0; i < slots.length; i++) {
        const sl = slots[i];
        const sg = new THREE.Group(); sg.position.set(sl.x, sl.y, sl.z); sg.scale.setScalar(0.86);
        sg.rotation.y = Math.atan2(sl.x, sl.z);
        grp.add(sg);
        const pg = new THREE.Group(); pg.position.y = -0.05; pg.visible = false; sg.add(pg);
        const str = new THREE.Mesh(S.gStr, S.mGoldDeep); str.position.y = -0.04; pg.add(str);
        const band = new THREE.Mesh(S.gBand, S.mGold); band.position.y = -0.10; pg.add(band);
        const body = new THREE.Mesh(S.gBody, S.colMats.red); body.position.y = -0.215; pg.add(body);
        const tassel = new THREE.Mesh(S.gTas, S.mGold); tassel.position.y = -0.36; pg.add(tassel);
        pouches.push({ sg, pg, body, ph: (i * 0.77) % 6.283, pop: 0, on: false, color: 'red', wishId: '' });
      }
      const labelSp = new THREE.Sprite(_wishTreeLabel());
      labelSp.position.set(0, 3.42, 0); labelSp.scale.set(2.35, 0.53, 1); grp.add(labelSp);
      grp.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
      const hit = new THREE.Mesh(S.gHit, S.hitMat);
      hit.name = cfg.hitName || (cfg.name + 'Hitbox');
      hit.scale.set(2.5, 3.8, 2.5); hit.position.set(0, 1.9, 0); hit.renderOrder = -1; hit.userData.wishHitbox = true; grp.add(hit);
      const wpos = new THREE.Vector3(cfg.x, cfg.worldY != null ? cfg.worldY : cfg.y, cfg.z);
      const ref = {
        group: grp, name: cfg.name,
        pos: wpos,
        interact: new THREE.Vector3(cfg.x, wpos.y + 1.3 * sc, cfg.z),
        width: 2.0 * sc, height: 3.0 * sc, max: slots.length,
        rows: WISH_TREE_ROWS.map((r) => r.n),
        colors: ['red', 'gold', 'pink', 'lavender'],
        label: '🧧 새해 소원 나무',
        hitbox: hit,
        labelSprite: labelSp,
        scale: sc,
        _pouches: pouches, _count: 0,
        setWishes(list) {
          const arr = Array.isArray(list) ? list.slice(0, slots.length) : [];
          ref._count = arr.length;
          for (let i = 0; i < pouches.length; i++) {
            const p = pouches[i], w = arr[i];
            if (w) {
              const col = S.colMats[w.color] ? w.color : 'red';
              p.color = col; p.wishId = String(w.id == null ? '' : w.id);
              if (p.body.material !== S.colMats[col]) p.body.material = S.colMats[col];
              p.pg.visible = true;
              if (!p.on) { p.on = true; p.pop = 1; }
            } else { p.on = false; p.pop = 0; p.pg.visible = false; p.wishId = ''; p.pg.scale.setScalar(1); }
          }
          return ref._count;
        },
        state() {
          const vis = pouches.filter((p) => p.pg.visible);
          return { name: cfg.name, count: ref._count, visible: vis.length, max: slots.length, rows: WISH_TREE_ROWS.map((r) => r.n),
            colors: vis.map((p) => p.color), ids: vis.map((p) => p.wishId),
            pos: [+cfg.x.toFixed(2), +wpos.y.toFixed(2), +cfg.z.toFixed(2)], height: +(3.0 * sc).toFixed(2), scale: sc, label: '🧧 새해 소원 나무', rings: pouches.length };
        },
      };
      return ref;
    }
    world._makeWishTree = makeWishTree;   // am101 #7 — 다른 블록(광장 거치대 옆)에서도 부를 수 있게 world 에 연결

    /* ---- 오두막 1층 실내 '복주머니 소원나무' (am100 #20 · 남쪽 벽 문과 왼쪽 액자 사이) ---- */
    world.cabinWishTree = null;
    try {
      world.cabinWishTree = makeWishTree({ name: 'cabinWishTree', parent: room, x: -6.75, y: 0, z: 17.55, worldY: ROOM_Y, scale: 1.0, hitName: 'cabinWishTreeHitbox' });
    } catch (e) { world.cabinWishTree = null; }

    /* ============================================================ 🐶 am36 → am38 펫 코너(매트·밥그릇·물그릇) + 공 소품
       1층 오두막과 2층 다락방이 같은 빌더를 쓴다. main.js 가 world.petCorner('cabin'|'attic') 로 읽는다.
       am38 — 1층(cfg.shelter=true)은 옛 댄스 플로어 자리에 '태양이 전용 코너'로 통합:
         크고 예쁜 강아지 집(따뜻한 우드톤/크림 지붕) · 포근한 방석/담요 · 따뜻한 무드등 · 밥·물그릇 · 공 2개 */
    const _buildPetCorner = (parent, cfg) => {
      const g = new THREE.Group();
      g.position.set(cfg.x, 0, cfg.z);
      parent.add(g);
      const matMat = new THREE.MeshStandardMaterial({ color: 0xcfe4f7, roughness: 0.95 });
      const matMat2 = new THREE.MeshStandardMaterial({ color: 0xf6c9d4, roughness: 0.95 });
      const matBowl = new THREE.MeshStandardMaterial({ color: 0x7fc4ee, roughness: 0.42 });
      const matBowl2 = new THREE.MeshStandardMaterial({ color: 0xffc7d8, roughness: 0.42 });
      const matKib = new THREE.MeshStandardMaterial({ color: 0xb9783c, roughness: 0.72 });
      const matWater = new THREE.MeshStandardMaterial({ color: 0x7fd3ff, roughness: 0.06, metalness: 0.15, transparent: true, opacity: 0.86 });
      const matRim = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35 });
      /* 귀여운 매트 (2겹) — 1층은 넉넉한 크기 */
      const MW = cfg.shelter ? 3.5 : 2.6, MD = cfg.shelter ? 2.2 : 1.5;
      const mat1 = new THREE.Mesh(new THREE.BoxGeometry(MW, 0.05, MD), matMat);
      mat1.position.set(0, 0.028, cfg.shelter ? 0.35 : 0); g.add(mat1);
      const mat2 = new THREE.Mesh(new THREE.BoxGeometry(MW - 0.4, 0.06, MD - 0.38), matMat2);
      mat2.position.set(0, 0.045, cfg.shelter ? 0.35 : 0); g.add(mat2);
      /* 발바닥 모양 장식 2개 (매트 위) */
      for (const dx of [-(MW / 2 - 0.28), (MW / 2 - 0.28)]) {
        const paw = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.012, 12), matRim);
        paw.position.set(dx, 0.08, cfg.shelter ? 0.35 : 0); g.add(paw);
      }
      const bowlZ = cfg.shelter ? 0.55 : 0.02;
      /* 밥그릇 (사료 알갱이 가득) */
      const food = new THREE.Group(); food.position.set(-0.62, 0.075, bowlZ); g.add(food);
      const fBase = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.25, 0.17, 22), matBowl); fBase.position.y = 0.085; food.add(fBase);
      const fIn = new THREE.Mesh(new THREE.CylinderGeometry(0.275, 0.275, 0.05, 22), new THREE.MeshStandardMaterial({ color: 0x569bd2, roughness: 0.6 })); fIn.position.y = 0.16; food.add(fIn);
      for (let i = 0; i < 14; i++) {
        const k = new THREE.Mesh(new THREE.SphereGeometry(0.048, 8, 6), matKib);
        const a = (i / 14) * Math.PI * 2, rr = (i % 3) * 0.085;
        k.position.set(Math.cos(a) * rr, 0.195 + (i % 2) * 0.022, Math.sin(a) * rr); food.add(k);
      }
      food.userData.petBowl = 'food';
      food.traverse((o) => { o.userData.petBowl = 'food'; });
      /* 물그릇 (맑은 물) */
      const water = new THREE.Group(); water.position.set(0.62, 0.075, bowlZ); g.add(water);
      const wBase = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.25, 0.17, 22), matBowl2); wBase.position.y = 0.085; water.add(wBase);
      const wWat = new THREE.Mesh(new THREE.CylinderGeometry(0.275, 0.275, 0.03, 22), matWater); wWat.position.y = 0.16; water.add(wWat);
      water.userData.petBowl = 'water';
      water.traverse((o) => { o.userData.petBowl = 'water'; });

      const out = {
        group: g, mat: mat1, food, water, waterMesh: wWat,
        pos: new THREE.Vector3(cfg.x, 0, cfg.z),
        foodPos: new THREE.Vector3(cfg.x - 0.62, 0, cfg.z + bowlZ),
        waterPos: new THREE.Vector3(cfg.x + 0.62, 0, cfg.z + bowlZ),
      };

      if (cfg.shelter) {
        out.cushionPos = new THREE.Vector3(cfg.x + 2.3, 0, cfg.z - 1.15);
        /* ---- 🏠 크고 예쁜 태양이 전용 강아지 집 (우드톤 벽 + 크림 지붕) ---- */
        const HX = 3.1, HZ = -3.3;                     // 코너 그룹 기준 (월드 16.0, -11.3)
        const house = new THREE.Group();
        house.position.set(HX, 0, HZ);
        house.name = 'taeyangDogHouse';
        house.userData.petDoghouse = true;
        g.add(house);
        const mWood = new THREE.MeshStandardMaterial({ color: 0xc99565, roughness: 0.76 });
        const mWoodDk = new THREE.MeshStandardMaterial({ color: 0x93613b, roughness: 0.8 });
        const mCreamWood = new THREE.MeshStandardMaterial({ color: 0xf7ead2, roughness: 0.86 });
        const mRoof = new THREE.MeshStandardMaterial({ color: 0xd09a61, roughness: 0.78 });
        const mRoofRim = new THREE.MeshStandardMaterial({ color: 0xf4dcae, roughness: 0.82 });
        const mInside = new THREE.MeshStandardMaterial({ color: 0x2e1c10, roughness: 0.95 });
        const mGold = new THREE.MeshStandardMaterial({ color: 0xffd264, metalness: 0.5, roughness: 0.32 });
        const mPink = new THREE.MeshStandardMaterial({ color: 0xf3b5c3, roughness: 0.9 });
        /* 바닥 판 */
        const base = new THREE.Mesh(new THREE.BoxGeometry(3.25, 0.14, 2.8), mWoodDk);
        base.position.y = 0.07; house.add(base);
        /* 뒷벽·옆벽·앞벽(문 빼고) — 벽 높이 1.72 */
        const WALL_H = 1.72, WALL_Y = 0.14 + WALL_H / 2;
        const back = new THREE.Mesh(new THREE.BoxGeometry(2.92, WALL_H, 0.16), mCreamWood);
        back.position.set(0, WALL_Y, -1.28); house.add(back);
        for (const sx of [-1, 1]) {
          const side = new THREE.Mesh(new THREE.BoxGeometry(0.16, WALL_H, 2.56), mCreamWood);
          side.position.set(sx * 1.38, WALL_Y, 0); house.add(side);
          /* 나무 기둥 트림 */
          const post = new THREE.Mesh(new THREE.BoxGeometry(0.22, WALL_H, 0.22), mWoodDk);
          post.position.set(sx * 1.41, WALL_Y, 1.27); house.add(post);
        }
        /* 앞벽 — 문 폭 1.08, 높이 1.32 */
        const DOOR_W = 1.08, DOOR_H = 1.32;
        const halfW = (2.8 - DOOR_W) / 2;
        for (const sx of [-1, 1]) {
          const fw = new THREE.Mesh(new THREE.BoxGeometry(halfW, WALL_H, 0.16), mCreamWood);
          fw.position.set(sx * (DOOR_W / 2 + halfW / 2), WALL_Y, 1.26); house.add(fw);
        }
        const lintel = new THREE.Mesh(new THREE.BoxGeometry(DOOR_W, WALL_H - DOOR_H, 0.16), mCreamWood);
        lintel.position.set(0, 0.14 + DOOR_H + (WALL_H - DOOR_H) / 2, 1.26); house.add(lintel);
        /* 문틀 (우드) */
        for (const sx of [-1, 1]) {
          const jamb = new THREE.Mesh(new THREE.BoxGeometry(0.11, DOOR_H, 0.22), mWood);
          jamb.position.set(sx * (DOOR_W / 2 + 0.02), 0.14 + DOOR_H / 2, 1.27); house.add(jamb);
        }
        const head = new THREE.Mesh(new THREE.BoxGeometry(DOOR_W + 0.26, 0.12, 0.24), mWood);
        head.position.set(0, 0.14 + DOOR_H + 0.06, 1.27); house.add(head);
        /* 안쪽 어두운 실내 + 포근한 쿠션 */
        const inside = new THREE.Mesh(new THREE.PlaneGeometry(DOOR_W - 0.06, DOOR_H - 0.04), mInside);
        inside.position.set(0, 0.14 + DOOR_H / 2, -0.2); house.add(inside);
        const inFloor = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.1, 1.9), new THREE.MeshStandardMaterial({ color: 0x6d4528, roughness: 0.9 }));
        inFloor.position.set(0, 0.19, -0.1); house.add(inFloor);
        const inBed = new THREE.Mesh(new THREE.CylinderGeometry(0.52, 0.58, 0.16, 18), mPink);
        inBed.position.set(0, 0.33, -0.1); house.add(inBed);
        /* 박공지붕 — 크림 지붕 + 우드 리지 */
        const gableShape = new THREE.Shape();
        gableShape.moveTo(-1.46, 0); gableShape.lineTo(1.46, 0); gableShape.lineTo(0, 1.0); gableShape.closePath();
        const gableGeo = new THREE.ShapeGeometry(gableShape);
        const gFront = new THREE.Mesh(gableGeo, mCreamWood);
        gFront.position.set(0, 0.14 + WALL_H, 1.25); house.add(gFront);
        const gBack = new THREE.Mesh(gableGeo, mCreamWood);
        gBack.position.set(0, 0.14 + WALL_H, -1.25); gBack.rotation.y = Math.PI; house.add(gBack);
        for (const sx of [-1, 1]) {
          const panel = new THREE.Mesh(new THREE.BoxGeometry(2.02, 0.15, 3.15), mRoof);
          panel.position.set(sx * 0.84, 2.30, 0);
          panel.rotation.z = sx * -0.60;
          house.add(panel);
          const rim = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.19, 3.18), mRoofRim);
          rim.position.set(sx * 1.70, 1.67, 0); rim.rotation.z = sx * -0.60;
          house.add(rim);
        }
        const ridge = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.10, 3.2, 10), mRoofRim);
        ridge.rotation.x = Math.PI / 2; ridge.position.set(0, 2.93, 0); house.add(ridge);
        /* 문 위 뼈다귀 장식 표찰 */
        const bone = new THREE.Group(); bone.position.set(0, 1.78, 1.38); house.add(bone);
        const bMid = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.13, 0.06), mGold); bone.add(bMid);
        for (const bx of [-0.33, 0.33]) for (const by of [-0.085, 0.085]) {
          const knob = new THREE.Mesh(new THREE.SphereGeometry(0.082, 10, 8), mGold);
          knob.position.set(bx, by, 0); bone.add(knob);
        }
        /* 작은 문 위 아치 트림 */
        const arch = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.06, 8, 18, Math.PI), mWood);
        arch.position.set(0, 0.14 + DOOR_H, 1.30); house.add(arch);
        out.doghouse = house;
        out.doghousePos = new THREE.Vector3(cfg.x + HX, 0, cfg.z + HZ);

        /* ---- 포근한 방석 + 담요 ---- */
        const cushion = new THREE.Group();
        cushion.position.set(2.3, 0, -1.15);           // 집 문 앞 (월드 15.2, -9.15)
        cushion.name = 'taeyangCushion';
        cushion.userData.petCushion = true;
        g.add(cushion);
        const cBase = new THREE.Mesh(new THREE.CylinderGeometry(1.06, 1.12, 0.2, 26), new THREE.MeshStandardMaterial({ color: 0xe9a2b4, roughness: 0.95 }));
        cBase.position.y = 0.14; cushion.add(cBase);
        const cTop = new THREE.Mesh(new THREE.CylinderGeometry(0.94, 1.0, 0.14, 26), new THREE.MeshStandardMaterial({ color: 0xf9d3dc, roughness: 0.96 }));
        cTop.position.y = 0.29; cushion.add(cTop);
        const cBtn = new THREE.Mesh(new THREE.SphereGeometry(0.07, 8, 6), mGold);
        cBtn.position.y = 0.37; cushion.add(cBtn);
        const blanket = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.08, 0.78), new THREE.MeshStandardMaterial({ color: 0xfdf4e4, roughness: 0.96 }));
        blanket.position.set(0.32, 0.40, 0.18); blanket.rotation.y = 0.34; cushion.add(blanket);
        const bStripe = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.018, 0.15), new THREE.MeshStandardMaterial({ color: 0xe9a2b4, roughness: 0.95 }));
        bStripe.position.set(0.32, 0.445, 0.18); bStripe.rotation.y = 0.34; cushion.add(bStripe);
        out.cushion = cushion;
        /* am48 — 방석 실제 메쉬(윗면 원통 cTop)에서 중심·윗면 높이를 그대로 계산한다 (하드코딩 제거) */
        out.cushionTop = cTop.position.y + (cTop.geometry.parameters.height || 0) / 2;
        out.cushionRadius = cTop.geometry.parameters.radiusTop || 0.94;
        out.cushionPos = new THREE.Vector3(cfg.x + cushion.position.x, 0, cfg.z + cushion.position.z);

        /* ---- 따뜻한 스탠드 무드등 (발광 갓 + 가산 글로우 — 추가 점광원 없이 모바일 부담 최소) ---- */
        const lamp = new THREE.Group();
        lamp.position.set(4.75, 0, 0.55);               // 월드 17.65, -7.45
        lamp.name = 'taeyangMoodLamp';
        lamp.userData.petLamp = true;
        g.add(lamp);
        const lBase = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.4, 0.09, 18), mWoodDk);
        lBase.position.y = 0.045; lamp.add(lBase);
        const lPole = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 1.78, 10), mGold);
        lPole.position.y = 0.95; lamp.add(lPole);
        const lShade = new THREE.Mesh(new THREE.ConeGeometry(0.42, 0.56, 18, 1, true), new THREE.MeshStandardMaterial({ color: 0xffe2b4, emissive: 0xffb765, emissiveIntensity: 1.15, roughness: 0.7, side: THREE.DoubleSide }));
        lShade.position.y = 2.02; lamp.add(lShade);
        const lBulb = new THREE.Mesh(new THREE.SphereGeometry(0.12, 10, 8), new THREE.MeshBasicMaterial({ color: 0xfff0c8 }));
        lBulb.position.y = 1.9; lamp.add(lBulb);
        const lGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffc47a, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false }));
        lGlow.scale.set(2.4, 2.4, 1); lGlow.position.y = 1.98; lamp.add(lGlow);
        out.lamp = lamp;
        out.lampPos = new THREE.Vector3(cfg.x + 4.75, 0, cfg.z + 0.55);
      } else {
        /* am38 — 다락방(그리고 공통) 태양이 전용 포근한 쿠션 (낮잠 zZz 자리) */
        const ac = new THREE.Group();
        ac.position.set(-1.9, 0, 1.5);
        ac.name = 'taeyangCushion';
        ac.userData.petCushion = true;
        g.add(ac);
        const acBase = new THREE.Mesh(new THREE.CylinderGeometry(0.86, 0.92, 0.18, 24), new THREE.MeshStandardMaterial({ color: 0xd99aae, roughness: 0.95 }));
        acBase.position.y = 0.13; ac.add(acBase);
        const acTop = new THREE.Mesh(new THREE.CylinderGeometry(0.76, 0.82, 0.13, 24), new THREE.MeshStandardMaterial({ color: 0xf7cfd9, roughness: 0.96 }));
        acTop.position.y = 0.27; ac.add(acTop);
        const acBtn = new THREE.Mesh(new THREE.SphereGeometry(0.06, 8, 6), new THREE.MeshStandardMaterial({ color: 0xffd264, metalness: 0.5, roughness: 0.32 }));
        acBtn.position.y = 0.35; ac.add(acBtn);
        const acBlanket = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.07, 0.62), new THREE.MeshStandardMaterial({ color: 0xfdf4e4, roughness: 0.96 }));
        acBlanket.position.set(0.22, 0.37, 0.14); acBlanket.rotation.y = 0.3; ac.add(acBlanket);
        out.cushion = ac;
        /* am48 — 방석 실제 메쉬(윗면 원통 acTop)에서 중심·윗면 높이를 그대로 계산 */
        out.cushionTop = acTop.position.y + (acTop.geometry.parameters.height || 0) / 2;
        out.cushionRadius = acTop.geometry.parameters.radiusTop || 0.76;
        out.cushionPos = new THREE.Vector3(cfg.x + ac.position.x, 0, cfg.z + ac.position.z);
      }
      return out;
    };
    const _makeBallTex = () => {
      const cv = document.createElement('canvas'); cv.width = 128; cv.height = 64;
      const c = cv.getContext('2d');
      const cols = ['#ff6f7d', '#fff7ea', '#ffd24d', '#fff7ea', '#5cc3ff', '#fff7ea', '#7fe08a', '#fff7ea'];
      cols.forEach((col, i) => { c.fillStyle = col; c.fillRect(Math.floor(i * 16), 0, 16, 64); });
      c.fillStyle = '#fff'; c.beginPath(); c.arc(64, 14, 8, 0, Math.PI * 2); c.fill();
      const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
    };
    /* am38 — 두 번째 공: 라벤더 바탕에 크림·레몬·민트 물방울무늬 (기존 줄무늬 공과 색·무늬가 다르다) */
    const _makeBallTex2 = () => {
      const cv = document.createElement('canvas'); cv.width = 128; cv.height = 64;
      const c = cv.getContext('2d');
      c.fillStyle = '#c7b3ff'; c.fillRect(0, 0, 128, 64);
      c.fillStyle = 'rgba(255,255,255,0.28)'; c.fillRect(0, 28, 128, 8);
      const dots = ['#fff3c4', '#ffd0e0', '#b9f2dc', '#ffffff'];
      for (let r = 0; r < 4; r++) for (let i = 0; i < 8; i++) {
        const x = (i * 16) + (r % 2 ? 8 : 0), y = 8 + r * 16;
        c.fillStyle = dots[(r + i) % dots.length];
        c.beginPath(); c.arc(x, y, 4.2, 0, Math.PI * 2); c.fill();
      }
      const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
    };
    const _buildPetBall = (parent, cfg) => {
      const variant = cfg.variant || 0;
      const r = cfg.r || 0.17;
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), new THREE.MeshStandardMaterial({ map: variant === 1 ? _makeBallTex2() : _makeBallTex(), roughness: 0.42 }));
      mesh.position.set(cfg.x, r + 0.03, cfg.z);
      mesh.name = variant === 1 ? 'petBall2' : 'petBall';
      mesh.userData.petBall = true;
      mesh.userData.petBallIdx = variant;
      parent.add(mesh);
      return { mesh, rest: { x: cfg.x, z: cfg.z, r }, variant };
    };
    world._buildPetCorner = _buildPetCorner;
    world._buildPetBall = _buildPetBall;

    /* 1층 오두막 태양이 전용 코너 — 옛 댄스 플로어 자리(14,-9)에 통합 (들어오자마자 보이는 자리) */
    world.petCorners = world.petCorners || {};
    world.petCorners.cabin = _buildPetCorner(room, { x: 12.9, z: -8.0, shelter: true });
    world.petBall = world.petBall || {};
    world.petBalls = world.petBalls || {};
    /* am38 — 장난감 공은 1개만 (기존 줄무늬 공). 던진 위치는 main.js 가 같은 층에 동기화·저장한다 */
    world.petBalls.cabin = [
      _buildPetBall(room, { x: 16.0, z: -5.4, r: 0.17, variant: 0 }),
    ];
    world.petBall.cabin = world.petBalls.cabin[0];

    /* 🫏 am52 #1 — 1층 오두막 '태양이 장난감 구석'에 동키(당나귀) 봉제 인형
       윤승 님 "태양이 장난감 구석에 두어줘" / "동키인형"
       · 공 옆·무드등 아래 구석(17.35, -5.15)에 앉아 있는 저폴리곤 회색/연회색 당나귀 인형.
       · 긴 귀(핑크 안쪽·진회색 끝) · 둥근 크림색 코 · 검정 콧구멍 2개 · 복슬 갈기·꼬리 숱 · 반짝이는 눈 · 볼터치 · 핑크 리본.
       · 보행 동선(매트·집 문·무드등)과 겹치지 않는 자리 · 충돌 반경 r=0.5 (main.js roomObs) */
    {
      const DKX = 17.35, DKZ = -5.15, DKYAW = -1.15;   // 장난감 공(16.0,-5.4) 바로 오른쪽 구석 · 방 안쪽을 바라본다
      const dk = new THREE.Group(); dk.name = 'donkeyToy';
      dk.position.set(DKX, 0, DKZ); dk.rotation.y = DKYAW;
      const mGrey = new THREE.MeshStandardMaterial({ color: 0xb9bec8, roughness: 0.96 });    // 연회색 몸
      const mGrey2 = new THREE.MeshStandardMaterial({ color: 0x989eab, roughness: 0.96 });   // 진회색 다리·엉덩이
      const mMane = new THREE.MeshStandardMaterial({ color: 0x6c717d, roughness: 0.98 });    // 복슬 갈기·꼬리 숱·귀 끝
      const mCream = new THREE.MeshStandardMaterial({ color: 0xf2ede3, roughness: 0.96 });   // 둥근 코·배 패치
      const mPink = new THREE.MeshStandardMaterial({ color: 0xf0aebf, roughness: 0.95 });    // 귀 안쪽·볼터치·리본
      const mDark = new THREE.MeshStandardMaterial({ color: 0x24262c, roughness: 0.5 });     // 눈·콧구멍·입
      const mWhite = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4 });     // 눈 하이라이트
      /* 몸통 — 뒤로 살짝 기댄 앉은 자세 */
      const body = new THREE.Mesh(new THREE.SphereGeometry(0.34, 14, 12), mGrey);
      body.scale.set(0.95, 1.02, 1.1); body.position.set(0, 0.37, -0.04); dk.add(body);
      const belly = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 10), mCream);
      belly.scale.set(0.78, 0.9, 0.64); belly.position.set(0, 0.31, 0.205); dk.add(belly);
      /* 바닥에 퍼진 엉덩이 */
      const bum = new THREE.Mesh(new THREE.SphereGeometry(0.30, 12, 10), mGrey2);
      bum.scale.set(1.08, 0.52, 0.98); bum.position.set(0, 0.125, -0.13); dk.add(bum);
      /* 앞다리 2개 — 앞으로 뻗은 봉제 다리 + 진회색 발굽 */
      for (const sx of [-1, 1]) {
        const leg = new THREE.Mesh(new THREE.CapsuleGeometry(0.082, 0.26, 5, 10), mGrey2);
        leg.position.set(sx * 0.155, 0.155, 0.31); leg.rotation.x = 1.08; dk.add(leg);
        const hoof = new THREE.Mesh(new THREE.CylinderGeometry(0.082, 0.09, 0.08, 10), mMane);
        hoof.position.set(sx * 0.155, 0.112, 0.505); hoof.rotation.x = 1.08; dk.add(hoof);
      }
      /* 뒷다리 2개 — 옆으로 딱 붙인 굴린 다리 */
      for (const sx of [-1, 1]) {
        const hleg = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), mGrey2);
        hleg.scale.set(0.78, 0.72, 1.12); hleg.position.set(sx * 0.285, 0.155, 0.11); dk.add(hleg);
        const hhoof = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.076, 0.07, 10), mMane);
        hhoof.position.set(sx * 0.30, 0.135, 0.245); hhoof.rotation.x = 1.3; dk.add(hhoof);
      }
      /* 목 */
      const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.19, 0.24, 10), mGrey);
      neck.position.set(0, 0.62, 0.09); neck.rotation.x = 0.22; dk.add(neck);
      /* 핑크 리본 목걸이 */
      const ribbon = new THREE.Mesh(new THREE.TorusGeometry(0.172, 0.028, 6, 18), mPink);
      ribbon.position.set(0, 0.645, 0.10); ribbon.rotation.x = Math.PI / 2 - 0.22; dk.add(ribbon);
      /* 머리 */
      const head = new THREE.Group(); head.position.set(0, 0.80, 0.155); dk.add(head);
      const skull = new THREE.Mesh(new THREE.SphereGeometry(0.225, 14, 12), mGrey);
      skull.scale.set(0.96, 0.95, 1.04); head.add(skull);
      /* 둥근 크림색 코 */
      const muzzle = new THREE.Mesh(new THREE.SphereGeometry(0.145, 12, 10), mCream);
      muzzle.scale.set(1.08, 0.85, 0.95); muzzle.position.set(0, -0.075, 0.195); head.add(muzzle);
      /* 검정 콧구멍 2개 */
      for (const sx of [-1, 1]) {
        const nost = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 6), mDark);
        nost.scale.set(1.0, 1.35, 0.6); nost.position.set(sx * 0.052, -0.05, 0.323); head.add(nost);
      }
      /* 웃는 입 (실밥) */
      const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.042, 0.011, 5, 10, Math.PI), mDark);
      mouth.position.set(0, -0.088, 0.312); mouth.rotation.set(0.36, 0, Math.PI); head.add(mouth);
      /* 반짝이는 눈 + 볼터치 */
      for (const sx of [-1, 1]) {
        const eye = new THREE.Mesh(new THREE.SphereGeometry(0.032, 10, 8), mDark);
        eye.position.set(sx * 0.105, 0.05, 0.19); head.add(eye);
        const hl = new THREE.Mesh(new THREE.SphereGeometry(0.011, 6, 5), mWhite);
        hl.position.set(sx * 0.105 + 0.012, 0.063, 0.217); head.add(hl);
        const bl = new THREE.Mesh(new THREE.SphereGeometry(0.036, 8, 6), mPink);
        bl.scale.set(1.25, 0.7, 0.32); bl.position.set(sx * 0.148, -0.032, 0.165); head.add(bl);
      }
      /* 긴 귀 2개 — 연회색 겉 · 핑크 안쪽 · 진회색 끝 */
      for (const sx of [-1, 1]) {
        const ear = new THREE.Group(); ear.position.set(sx * 0.112, 0.185, -0.01); ear.rotation.set(-0.14, 0, sx * -0.44); head.add(ear);
        const outer = new THREE.Mesh(new THREE.CapsuleGeometry(0.056, 0.30, 5, 10), mGrey);
        outer.scale.set(1, 1, 0.55); outer.position.y = 0.17; ear.add(outer);
        const inner = new THREE.Mesh(new THREE.CapsuleGeometry(0.032, 0.22, 4, 8), mPink);
        inner.scale.set(1, 1, 0.5); inner.position.set(0, 0.16, 0.032); ear.add(inner);
        const tip = new THREE.Mesh(new THREE.SphereGeometry(0.048, 8, 6), mMane);
        tip.scale.set(1, 0.82, 0.55); tip.position.y = 0.345; ear.add(tip);
      }
      /* 복슬 갈기 — 이마→목덜미→등 위로 6덩이 */
      for (const [mx, my, mz, mr] of [[0, 0.228, -0.045, 0.066], [0, 0.168, -0.15, 0.075]]) {
        const tuft = new THREE.Mesh(new THREE.SphereGeometry(mr, 8, 6), mMane);
        tuft.scale.set(0.78, 1.22, 0.86); tuft.position.set(mx, my, mz); head.add(tuft);
      }
      for (const [my, mz, mr] of [[0.70, -0.055, 0.082], [0.61, -0.145, 0.088], [0.51, -0.215, 0.092], [0.40, -0.275, 0.086]]) {
        const tuft = new THREE.Mesh(new THREE.SphereGeometry(mr, 8, 6), mMane);
        tuft.scale.set(0.74, 1.16, 0.95); tuft.position.set(0, my, mz); dk.add(tuft);
      }
      /* 꼬리 — 옆으로 살짝 말린 꼬리 + 복슬 숱 */
      const tail = new THREE.Group(); tail.position.set(-0.20, 0.24, -0.30); tail.rotation.set(-0.55, 0.25, -0.95); dk.add(tail);
      const tSeg = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.036, 0.2, 6), mGrey2); tSeg.position.y = 0.10; tail.add(tSeg);
      const tTuft = new THREE.Mesh(new THREE.SphereGeometry(0.082, 8, 6), mMane); tTuft.scale.set(0.88, 1.25, 0.88); tTuft.position.y = 0.25; tail.add(tTuft);
      dk.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
      room.add(dk);
      world.donkeyToy = { group: dk, x: DKX, z: DKZ, r: 0.5, yaw: DKYAW, tapT: 0, children: 0 };
      let _dkc = 0; dk.traverse((o) => { if (o.isMesh) _dkc++; }); world.donkeyToy.children = _dkc;
    }

    /* ============================================================ 🏠 am39 — 히든 오두막 2층 다락방 (분리형 · 높은 박공 천장)
       am39 윤승 님 지시 반영 (2026-12-27 13:02 실기기 피드백):
       · 52×40m 유지 · ESN 사무실 ↔ 쉼터/놀이 사이 중앙 파티션/가벽(통로 문) 복원
       · 천장 16~18m급 시원한 박공(gable) 천장 — 벽 14.8m · 용마루 19.6m + 목조 트러스
       · 나무 받침대가 있는 독립형 해먹 4개(서·동 벽 쪽으로 살짝 밀어) · 침대 3개(1층식 곡면 이불)
       · 마시멜로 좌식 방석 10개(할리갈리 테이블 둘레 6 + 가장자리 4) + 낮은 좌식 할리갈리 원탁(종·카드)
       · 사내 안내판 am36 문구 원복 · 웰컴 드링크 냉장고를 왼쪽(대표 책상 바로 옆)으로 이동 · 공식 인사 액자
       · 태양이 사진·영상 액자 2개(쉼터 북쪽 벽) · 바닥 카펫 가득 깔기 */
    {
      const AY = 220;
      const AW = 52.0, AD = 40.0;
      /* am40 — 윤승 님 "쉬는 공간은 지금보다 공간을 조금 더 늘려줘": 사무실(z>0)은 그대로 두고
         뒤쪽 쉼터(z<0)만 북쪽으로 6m 확장 (북쪽 벽 z = -26 · 전체 깊이 46m) */
      const SH_EXT = 6.0;
      const SNZ = -AD / 2 - SH_EXT;         // 북쪽 벽 z = -26
      const TOT_D = AD + SH_EXT;            // 전체 깊이 46
      const MID_Z = (AD / 2 + SNZ) / 2;     // 중심 z = -3
      /* am39 최종 — 윤승 님 "2층의 높이랑 층고랑 시야는 1층이랑 똑같이": 1층 오두막(RH=12.0)과 같은 12m 천장 */
      const AH = 12.0;            // 천장 높이 (1층 오두막과 동일)
      const EAVE = 12.0;          // 벽 높이
      const attic = new THREE.Group();
      attic.position.set(0, AY, 0);
      attic.name = 'atticRoom';
      attic.visible = false;
      scene.add(attic);
      world.atticRoom = attic;
      world.atticOriginY = AY;
      world.atticSize = { w: AW, d: TOT_D, h: AH, zMin: SNZ, zMax: AD / 2, officeD: AD, shelterD: -SNZ };
      world.atticSpawn = { x: 0, y: AY + 0.04, z: 7.5, yaw: Math.PI };   // am39 — 1층 입장 자리(0, 7.5)와 같은 기본 시야
      world.atticLadderPos = new THREE.Vector3(22.5, AY, AD / 2 - 1.15);
      world.atticFrames = [];
      world.atticChairs = [];

      const aFloorMat = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.82 });
      const aTrimMat = new THREE.MeshStandardMaterial({ color: 0x4b2c17, roughness: 0.85 });
      const aCream = new THREE.MeshStandardMaterial({ color: 0xf7efe2, roughness: 0.9 });
      const aRose = new THREE.MeshStandardMaterial({ color: 0xe6a1b1, roughness: 0.9 });
      const aGold = new THREE.MeshStandardMaterial({ color: 0xffd264, metalness: 0.55, roughness: 0.3 });
      /* am39 — 💡 불 끄기 스위치용 조명 레지스트리 */
      const pendShadeMats = [], pendGlowMats = [], bedLampShades = [], bedLampGlows = [];

      /* 따뜻한 베이지 벽지 + 나무 웨인스코팅 (높아진 벽에 맞춰 웨인스코팅 비율을 낮춤) */
      const aWallCv = document.createElement('canvas'); aWallCv.width = 256; aWallCv.height = 256;
      const awg = aWallCv.getContext('2d');
      awg.fillStyle = '#ead8b8'; awg.fillRect(0, 0, 256, 256);
      awg.fillStyle = 'rgba(196, 165, 120, 0.28)';
      for (let x = 0; x < 256; x += 32) awg.fillRect(x, 0, 10, 256);
      awg.fillStyle = '#6e4526'; awg.fillRect(0, 212, 256, 44);
      awg.fillStyle = 'rgba(255, 226, 170, 0.5)'; awg.fillRect(0, 210, 256, 4);
      const aWallTex = new THREE.CanvasTexture(aWallCv);
      aWallTex.wrapS = aWallTex.wrapT = THREE.RepeatWrapping;
      aWallTex.repeat.set(14, 1);
      aWallTex.colorSpace = THREE.SRGBColorSpace;
      const aWallMat = new THREE.MeshStandardMaterial({ map: aWallTex, roughness: 0.88 });

      /* 바닥·벽 4면 (높이 EAVE) — am40: 쉼터 확장으로 z = [SNZ, AD/2] 비대칭 */
      const aFloor = new THREE.Mesh(new THREE.BoxGeometry(AW, 0.25, TOT_D), aFloorMat);
      aFloor.position.set(0, -0.12, MID_Z); aFloor.receiveShadow = true; attic.add(aFloor);
      const aWallN = new THREE.Mesh(new THREE.PlaneGeometry(AW, EAVE), aWallMat); aWallN.position.set(0, EAVE / 2, SNZ); attic.add(aWallN);
      /* ♨️ 편백나무 미니 찜질방 코너 — am58: 입구는 그대로(z 13.8~19.4 · 높이 5.2m),
         안쪽을 북쪽 숨은 포켓(z 5.0)과 서쪽 깊이(x -45)로 더 넓혀 확 트인 편백 방(x -45~-26 · z 5.0~19.8 · 천장 8.6m).
         · 남쪽 벽(z=20)은 닫힌 벽 한 장 그대로.
         · 서쪽 벽(x=-26)은 개구부(z 13.8~19.4 · 높이 openH)를 두고 북쪽 벽 조각(ESN 간판·웰컴드링크 뒤, z<13.8) + 남쪽 모서리 조각 + 위 헤더로 나눈다.
           → ESN 로고(z 4.5~12.7)는 닫힌 서쪽 벽 위에 홀로 깔끔하게 놓인다.
         · am58 #1 — 천장 메쉬가 서쪽 벽 밖(x=-25.8)으로 삐져나와 ESN 로고 앞을 가로지르던 나무 띠 제거(천장을 방 안쪽으로만 정확히 맞춤).
         · JJIM_ENABLED=false 면 am55 그대로 서쪽 벽도 닫힌 한 장. */
      let JJ = null;
      const aWallS = new THREE.Mesh(new THREE.PlaneGeometry(AW, EAVE), aWallMat);
      aWallS.position.set(0, EAVE / 2, AD / 2); aWallS.rotation.y = Math.PI; aWallS.name = 'atticSouthWallClosed'; attic.add(aWallS);
      if (JJIM_ENABLED) {
        JJ = {
          axis: 'west', wallX: -AW / 2, x0: -53.0, x1: -AW / 2, z0: 5.0, z1: 19.8, cx: -39.5, cz: 12.4,
          w: 14.8, d: 27.0, openZ0: 13.8, openZ1: 19.4, openW: 5.6, openH: 5.2, ceilY: 8.6,   // ♨ am104 #19 — 왼쪽으로 -53까지 확장(깊이 27m): 황토 불가마·아이스방 들어가는 길
          matYaw: -Math.PI / 2, camYawBase: Math.PI / 2,
          /* am58 #5 — 편백 평상(로컬 lx·lz 범위 · collisions 삭제) · 걷기 시 발높이 보정용 */
          plat: { lx0: -6.2, lx1: 1.4, lz0: 6.75, lz1: 10.45, y: 0.04 },   // am104 #63 — 평상 제거, 매트 바닥 밀착
          /* am73 — 서쪽 연장 평상(매트 2장 추가분) 포함 발높이 보정용 평상 목록 */
          plats: [],
        };
        const _mkWestWallPiece = (z0, z1, y0, y1) => {
          const w = z1 - z0, h = y1 - y0;
          const t = aWallTex.clone(); t.needsUpdate = true; t.repeat.set(Math.max(0.2, 14 * w / TOT_D), Math.max(0.2, h / EAVE));
          const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: 0.88 }));
          m.position.set(-AW / 2, (y0 + y1) / 2, (z0 + z1) / 2); m.rotation.y = Math.PI / 2; attic.add(m);
        };
        _mkWestWallPiece(SNZ, JJ.openZ0, 0, EAVE);            // 서쪽 벽 북쪽 조각 (웰컴드링크 냉장고 뒤 포함)
        _mkWestWallPiece(JJ.openZ1, AD / 2, 0, EAVE);         // 서쪽 벽 남쪽 모서리 조각
        _mkWestWallPiece(JJ.openZ0, JJ.openZ1, JJ.openH, EAVE);   // 개구부 위 헤더
      }
      world.atticJjimRoom = JJ;
      if (!(JJIM_ENABLED && JJ)) {
        const aWallW = new THREE.Mesh(new THREE.PlaneGeometry(TOT_D, EAVE), aWallMat); aWallW.position.set(-AW / 2, EAVE / 2, MID_Z); aWallW.rotation.y = Math.PI / 2; attic.add(aWallW);
      }
      const aWallE = new THREE.Mesh(new THREE.PlaneGeometry(TOT_D, EAVE), aWallMat); aWallE.position.set(AW / 2, EAVE / 2, MID_Z); aWallE.rotation.y = -Math.PI / 2; attic.add(aWallE);

      /* am39 — 시원한 박공(gable) 천장: 처마 14.8m → 용마루 19.6m */
      const ROOF_RISE = AH - EAVE;                       // 4.8m
      const ROOF_ANG = Math.atan2(ROOF_RISE, AW / 2);    // 0.1827 rad
      const ROOF_LEN = Math.hypot(AW / 2, ROOF_RISE) + 0.34;
      const aRoofMat = new THREE.MeshStandardMaterial({ color: 0x7a5230, roughness: 0.9, side: THREE.DoubleSide, emissive: 0x2a1a0e, emissiveIntensity: 0.45 });
      const aRoofW = new THREE.Mesh(new THREE.BoxGeometry(ROOF_LEN, 0.26, TOT_D + 0.5), aRoofMat);
      aRoofW.position.set(-AW / 4, (EAVE + AH) / 2 + 0.10, MID_Z); aRoofW.rotation.z = ROOF_ANG; attic.add(aRoofW);
      const aRoofE = new THREE.Mesh(new THREE.BoxGeometry(ROOF_LEN, 0.26, TOT_D + 0.5), aRoofMat);
      aRoofE.position.set(AW / 4, (EAVE + AH) / 2 + 0.10, MID_Z); aRoofE.rotation.z = -ROOF_ANG; attic.add(aRoofE);
      /* 박공 삼각 벽 (남·북) + 테두리 몰딩 */
      const aGableMat = new THREE.MeshStandardMaterial({ color: 0xe7d5b2, roughness: 0.9, side: THREE.DoubleSide });
      const gableGeo = new THREE.BufferGeometry();
      gableGeo.setAttribute('position', new THREE.Float32BufferAttribute([-AW / 2, EAVE, 0, AW / 2, EAVE, 0, 0, AH, 0], 3));
      gableGeo.computeVertexNormals();
      const gableN = new THREE.Mesh(gableGeo, aGableMat); gableN.position.z = SNZ + 0.02; attic.add(gableN);
      const gableS = new THREE.Mesh(gableGeo, aGableMat); gableS.position.z = AD / 2 - 0.02; gableS.rotation.y = Math.PI; attic.add(gableS);
      for (const zz of [SNZ + 0.12, AD / 2 - 0.12]) {
        for (const sx of [-1, 1]) {
          const trimB = new THREE.Mesh(new THREE.BoxGeometry(ROOF_LEN, 0.28, 0.28), aTrimMat);
          trimB.position.set(sx * AW / 4, (EAVE + AH) / 2, zz); trimB.rotation.z = sx * ROOF_ANG; attic.add(trimB);
        }
      }
      /* 박공 목조 트러스 — 들보 + 서까래 + 수직 기둥 + 용마루 (am40: 확장된 쉼터 쪽 -20.5 · -25.2 추가) */
      for (const tz of [-25.2, -20.5, -14.0, -7.0, 0.0, 7.0, 14.0]) {
        const tie = new THREE.Mesh(new THREE.BoxGeometry(AW, 0.26, 0.34), aTrimMat);
        tie.position.set(0, EAVE - 0.40, tz); attic.add(tie);
        for (const sx of [-1, 1]) {
          const raf = new THREE.Mesh(new THREE.BoxGeometry(ROOF_LEN - 0.25, 0.2, 0.28), aTrimMat);
          raf.position.set(sx * AW / 4, (EAVE + AH) / 2 - 0.22, tz); raf.rotation.z = sx * ROOF_ANG; attic.add(raf);
        }
        const king = new THREE.Mesh(new THREE.BoxGeometry(0.24, ROOF_RISE + 0.1, 0.28), aTrimMat);
        king.position.set(0, EAVE - 0.40 + (ROOF_RISE + 0.1) / 2, tz); attic.add(king);
      }
      const ridge = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.32, TOT_D), aTrimMat);
      ridge.position.set(0, AH - 0.36, MID_Z); attic.add(ridge);

      const _textTex = (w, h, draw) => {
        const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
        const c = cv.getContext('2d'); draw(c, w, h);
        const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
      };
      const KFONT = '"Jua","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';

      /* ---- am39 — 바닥 카펫: 사무실·쉼터 모두 빈 맨바닥 없이 큼직하게 ---- */
      const _carpetTex = (base, tone, accent, check) => {
        const cv = document.createElement('canvas'); cv.width = cv.height = 128;
        const g = cv.getContext('2d');
        g.fillStyle = base; g.fillRect(0, 0, 128, 128);
        if (check) {
          g.fillStyle = tone; g.fillRect(0, 0, 64, 64); g.fillRect(64, 64, 64, 64);
        } else {
          g.fillStyle = tone; g.globalAlpha = 0.35;
          for (let i = 0; i < 128; i += 16) g.fillRect(i, 0, 4, 128);
          g.globalAlpha = 1;
        }
        g.strokeStyle = accent; g.lineWidth = 3; g.globalAlpha = 0.4; g.strokeRect(2, 2, 124, 124); g.globalAlpha = 1;
        const t = new THREE.CanvasTexture(cv);
        t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
        return t;
      };
      const _addCarpet = (w, d, x, z, y, base, tone, accent, check, tile) => {
        const t = _carpetTex(base, tone, accent, check);
        t.repeat.set(w / (tile || 4), d / (tile || 4));
        const m = new THREE.Mesh(new THREE.BoxGeometry(w, 0.03, d), new THREE.MeshStandardMaterial({ map: t, roughness: 0.96 }));
        m.position.set(x, y, z); m.receiveShadow = true; attic.add(m); return m;
      };
      /* 사무실 구역(z>0): 따뜻한 크림 체크 카펫 + ESN 차분한 청록 러그 */
      _addCarpet(47.0, 18.0, 0, 10.6, 0.010, '#efe2cb', '#e5d5ba', '#c9a97c', true, 5.0);
      _addCarpet(31.0, 12.0, -7.5, 9.4, 0.026, '#587c90', '#517487', '#9fc1d4', false, 3.4);
      /* 쉼터 구역(z<0): 따뜻한 로즈-베이지 체크 카펫 + 큰 원형 러그 2겹 (am40 — 확장된 깊이 26m 만개) */
      _addCarpet(47.0, 24.6, 0, -12.7, 0.010, '#f1e5d2', '#e7d6bd', '#c9a97c', true, 5.0);
      const sharpRug = new THREE.Mesh(new THREE.CylinderGeometry(9.3, 9.3, 0.03, 48), new THREE.MeshStandardMaterial({ color: 0xe9d3b0, roughness: 0.96 }));
      sharpRug.position.set(0.5, 0.034, -10.4); attic.add(sharpRug);
      const innerRug = new THREE.Mesh(new THREE.CylinderGeometry(6.9, 6.9, 0.035, 42), new THREE.MeshStandardMaterial({ color: 0xc98b76, roughness: 0.96 }));
      innerRug.position.set(0.5, 0.042, -10.4); attic.add(innerRug);

      /* ===================== 중앙 낮은 가벽 (z=0) — am39: 시야가 트이는 허리~가슴 높이(1.45m) 가벽 + 가운데 6.4m 통로 ===================== */
      const PART_H = 1.45, DOOR_HALF = 3.2;
      for (const sx of [-1, 1]) {
        const pw = AW / 2 - DOOR_HALF;               // 22.8m
        const px = sx * (DOOR_HALF + pw / 2);        // ±14.6
        const wall = new THREE.Mesh(new THREE.BoxGeometry(pw, PART_H, 0.26), aTrimMat);
        wall.position.set(px, PART_H / 2, 0); attic.add(wall);
        const cap = new THREE.Mesh(new THREE.BoxGeometry(pw + 0.2, 0.12, 0.54), new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.75 }));
        cap.position.set(px, PART_H + 0.06, 0); attic.add(cap);
        const slatMat = new THREE.MeshStandardMaterial({ color: 0xa5744a, roughness: 0.8 });
        for (let i = 0; i < 15; i++) {
          const slat = new THREE.Mesh(new THREE.BoxGeometry(0.10, PART_H - 0.12, 0.36), slatMat);
          slat.position.set(px - pw / 2 + 1.0 + i * (pw - 2.0) / 14, (PART_H - 0.12) / 2, 0); attic.add(slat);
        }
        /* 가벽 위 작은 화분 장식 2개 */
        for (const ox of [-pw * 0.3, pw * 0.25]) {
          const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.12, 0.24, 12), new THREE.MeshStandardMaterial({ color: 0xc9785a, roughness: 0.8 }));
          pot.position.set(px + ox, PART_H + 0.24, 0); attic.add(pot);
          const bush = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 10), new THREE.MeshStandardMaterial({ color: 0x4f8a53, roughness: 0.9 }));
          bush.position.set(px + ox, PART_H + 0.52, 0); attic.add(bush);
        }
      }
      /* 통로 입구 낮은 기둥 2개 (높은 아치 없음 — 시야가 시원하게 트임) */
      for (const sx of [-1, 1]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.3, PART_H + 0.3, 0.46), aTrimMat);
        post.position.set(sx * DOOR_HALF, (PART_H + 0.3) / 2, 0); attic.add(post);
        const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.12, 12, 10), new THREE.MeshBasicMaterial({ color: 0xffe9b8 }));
        lamp.position.set(sx * DOOR_HALF, PART_H + 0.42, 0); attic.add(lamp);
      }

      /* ===================== 앞쪽(z>0): ESN 엔터테인먼트 사무실 ===================== */
      /* ESN 사인 (서쪽 벽) */
      /* am44 — ESN ENTERTAINMENT 실제 간판 로고 재현 (다크/블랙 배경 + 화이트 미니멀 기하학 로고)
         · E: 왼쪽 세로줄 없는 가로 3줄(≡) · S: 얇고 각진 듯 부드러운 기하학적 와이드 S
         · N: 미세하게 끊긴 미니멀 N · 아래: 넓은 자간의 얇은 대문자 ENTERTAINMENT */
      const esnTex = _textTex(1024, 384, (c) => {
        const gr = c.createLinearGradient(0, 0, 0, 384); gr.addColorStop(0, '#070809'); gr.addColorStop(0.6, '#0c0d0f'); gr.addColorStop(1, '#111214');
        c.fillStyle = gr; c.fillRect(0, 0, 1024, 384);
        /* 아주 은은한 스포트라이트 느낌 */
        const rg = c.createRadialGradient(512, 190, 30, 512, 190, 520);
        rg.addColorStop(0, 'rgba(255,255,255,0.045)'); rg.addColorStop(1, 'rgba(255,255,255,0)');
        c.fillStyle = rg; c.fillRect(0, 0, 1024, 384);
        const WH = '#f7f8fa';
        c.fillStyle = WH; c.strokeStyle = WH;
        /* am45 — 윤승 님 "esn간판 글자 중앙정렬 / 지금 약간 오른쪽이야":
           로고 블록(E 왼쪽 끝 ~ N 오른쪽 끝)의 실제 좌우 경계를 1:1 정중앙(512)에 맞춘다.
           (기존 블록 166~961.5 → 중심 563.75 로 오른쪽 치우침 → 전체 -51.75px 이동: 114.25~909.75 · 중심 512) */
        const LOGO_DX = -51.75;
        const LX = (px) => px + LOGO_DX;
        /* E — 세로줄 없는 가로 3줄 (≡) */
        c.fillRect(LX(166), 108, 216, 28);
        c.fillRect(LX(166), 176, 190, 28);
        c.fillRect(LX(166), 244, 210, 28);
        /* S — 기하학적 와이드 S */
        c.lineWidth = 28; c.lineJoin = 'round'; c.lineCap = 'butt';
        c.beginPath();
        c.moveTo(LX(690), 122);
        c.lineTo(LX(520), 122);
        c.bezierCurveTo(LX(474), 122, LX(474), 190, LX(520), 190);
        c.lineTo(LX(622), 190);
        c.bezierCurveTo(LX(668), 190, LX(668), 258, LX(622), 258);
        c.lineTo(LX(468), 258);
        c.stroke();
        /* N — 미세하게 끊긴 미니멀 N (왼세로는 아래에서 시작, 대각선·오른세로는 위로 솟음) */
        c.lineWidth = 27; c.lineCap = 'butt';
        c.beginPath(); c.moveTo(LX(760), 182); c.lineTo(LX(760), 272); c.stroke();
        c.beginPath(); c.moveTo(LX(758), 108); c.lineTo(LX(948), 272); c.stroke();
        c.beginPath(); c.moveTo(LX(948), 86); c.lineTo(LX(948), 272); c.stroke();
        /* ENTERTAINMENT — 넓은 자간의 얇은 대문자 (블록 중앙 512 에 정확히) */
        const word = 'ENTERTAINMENT';
        c.font = '500 36px "Helvetica Neue", Arial, system-ui, sans-serif';
        c.textBaseline = 'middle'; c.textAlign = 'left';
        const gap = 22;
        let tw = 0; for (const ch of word) tw += c.measureText(ch).width + gap;
        tw -= gap;
        let lx = 512 - tw / 2;
        for (const ch of word) { c.fillText(ch, lx, 336); lx += c.measureText(ch).width + gap; }
        /* QA — 좌우 여백 1:1 (블록 왼쪽 114.25 · 오른쪽 909.75 · 중심 512) */
        try { world.atticEsnSignMeta = { canvasW: 1024, left: 114.25, right: 909.75, center: 512, marginL: 114.25, marginR: 114.25, wordCenter: 512 }; } catch (e) {}
      });
      const esnSign = new THREE.Mesh(new THREE.PlaneGeometry(8.2, 3.05), new THREE.MeshBasicMaterial({ map: esnTex, toneMapped: false }));
      esnSign.position.set(-AW / 2 + 0.07, 6.9, 8.6); esnSign.rotation.y = Math.PI / 2; attic.add(esnSign);
      world.atticEsnSign = esnSign;

      /* ESN 사내 안내판 (남쪽 벽 왼쪽) — am47: 윤승 님 확정 '엄근진 공지' 5개 문구로 교체.
         am48 — 윤승 님 "타이틀 볼드처리": 1~5번 앞쪽 소제목만 굵게(800 + Jua 획 보강), 뒤쪽 '— 설명'은 일반 굵기(400).
         디자인(크림 종이·나무 테두리·제목·구분선)은 그대로, 긴 항목은 글자 수에 맞춰 자동 줄바꿈·글씨 크기 조절 */
      const boardTex = _textTex(768, 552, (c) => {
        c.fillStyle = '#f7efdc'; c.fillRect(0, 0, 768, 552);
        c.strokeStyle = '#6e4526'; c.lineWidth = 14; c.strokeRect(7, 7, 754, 538);
        c.fillStyle = '#4b2c17'; c.font = '900 46px ' + KFONT; c.textAlign = 'center'; c.fillText('ESN 사내 안내판', 384, 66);
        c.strokeStyle = 'rgba(110,69,38,.5)'; c.lineWidth = 3; c.beginPath(); c.moveTo(40, 88); c.lineTo(728, 88); c.stroke();
        c.textAlign = 'left';
        const items = [
          { t: '1. 보리차 냉장고 문', d: '절대 열어 두지 마십시오.' },
          { t: '2. 근무 중 딴짓 금지', d: '직원 모니터를 유심히 보시기 바랍니다.' },
          { t: '3. 노래방 기기', d: '근무 중 열창 금지.' },
          { t: '4. 아이스크림 통', d: '윤 이사님께 가위바위보로 이겨야 합법입니다. 몰래 드시지 마십시오.' },
          { t: '5. 호칭 주의', d: '채팅창에서 대표와 이사의 이름을 함부로 부르지 마십시오.' },
          { t: '6. 맥반석 계란', d: '대표와 이사의 머리로 깨지 마십시오.' },   /* am97 */
        ];
        const PADX = 44, MAXW = 768 - PADX * 2, TOP = 112, BOT = 532;
        const titleFont = (fs) => '800 ' + fs + 'px ' + KFONT;
        const descFont = (fs) => '400 ' + fs + 'px ' + KFONT;
        const wrapAll = (fs) => {
          const out = [];
          for (const it of items) {
            c.font = titleFont(fs);
            const indentW = c.measureText(it.t.split(' ')[0] + ' ').width;
            const toks = [];
            for (const wd of it.t.split(' ')) toks.push({ s: 't', text: wd });
            toks.push({ s: 'd', text: '—' });
            for (const wd of it.d.split(' ')) toks.push({ s: 'd', text: wd });
            const tw = (tk) => { c.font = tk.s === 't' ? titleFont(fs) : descFont(fs); return c.measureText(tk.text).width; };
            const sw = (tk) => { c.font = tk.s === 't' ? titleFont(fs) : descFont(fs); return c.measureText(' ').width; };
            const lines = [];
            let cur = [], curW = 0;
            for (const tk of toks) {
              const limit = lines.length === 0 ? MAXW : (MAXW - indentW);
              const add = (cur.length ? sw(tk) : 0) + tw(tk);
              if (cur.length && curW + add > limit) {
                lines.push(cur);
                cur = [tk]; curW = tw(tk);
              } else { cur.push(tk); curW += add; }
            }
            if (cur.length) lines.push(cur);
            out.push({ lines, indentW });
          }
          return out;
        };
        let fs = 32, wrapped = wrapAll(fs), lh = Math.round(fs * 1.38), total = 0;
        const gapY = 22;
        for (let k = 0; k < 40; k++) {
          wrapped = wrapAll(fs);
          lh = Math.round(fs * 1.38);
          total = wrapped.reduce((n, w) => n + w.lines.length, 0);
          if (total * lh + (wrapped.length - 1) * gapY <= (BOT - TOP)) break;
          fs -= 1;
        }
        const blockH = total * lh + (wrapped.length - 1) * gapY;
        let y = TOP + Math.max(0, ((BOT - TOP) - blockH) / 2);
        for (const it of wrapped) {
          for (let j = 0; j < it.lines.length; j++) {
            const toks = it.lines[j];
            let x = j === 0 ? PADX : PADX + it.indentW;
            for (const tk of toks) {
              if (tk.s === 't') {
                c.font = titleFont(fs);
                c.fillStyle = '#3a2415';
                c.fillText(tk.text, x, y + fs);
                /* Jua 는 단일 굵기 폰트라 800 만으로는 굵어 보이지 않는다 → 같은 색 외곽선으로 획을 보강해 확실한 볼드 */
                c.lineJoin = 'round';
                c.lineWidth = Math.max(1, fs * 0.055);
                c.strokeStyle = '#3a2415';
                c.strokeText(tk.text, x, y + fs);
              } else {
                c.font = descFont(fs);
                c.fillStyle = '#4a3524';
                c.fillText(tk.text, x, y + fs);
              }
              const wtxt = c.measureText(tk.text).width;
              c.font = tk.s === 't' ? titleFont(fs) : descFont(fs);
              x += wtxt + c.measureText(' ').width;
            }
            y += lh;
          }
          y += gapY;
        }
      });
      const notice = new THREE.Mesh(new THREE.PlaneGeometry(5.0, 3.6), new THREE.MeshBasicMaterial({ map: boardTex, toneMapped: false }));
      notice.position.set(-10.0, 5.6, AD / 2 - 0.06); notice.rotation.y = Math.PI; attic.add(notice);
      world.atticNotice = notice;
      world.atticNoticeText = 'ESN 사내 안내판';

      /* ESN 명패 (남쪽 벽 오른쪽) */
      const esnTex2 = esnTex.clone(); esnTex2.needsUpdate = true;
      const logoWall = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 1.65), new THREE.MeshBasicMaterial({ map: esnTex2, toneMapped: false }));
      logoWall.position.set(10.0, 6.6, AD / 2 - 0.06); logoWall.rotation.y = Math.PI; attic.add(logoWall);

      /* 책상 (서쪽 = 왼쪽 사무실 공간, 웰컴 드링크 냉장고 바로 옆)
         am51 #6 — 윤승 님 "대표의자를 좀더 오른쪽(놀이방쪽)으로": 책상·의자 세트를 서쪽 벽을 따라 놀이방(가벽 z=0) 쪽
         = 오른쪽(서쪽을 바라볼 때 오른쪽 = -z) 으로 2.5m 옮겼다 (DESK_Z 7.2 → 4.7, 의자 8.85 → 6.35) */
      const DESK_X = -21.0, DESK_Z = 4.7;
      const deskTop = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.12, 1.4), new THREE.MeshStandardMaterial({ color: 0x9b6a3e, roughness: 0.6 }));
      deskTop.position.set(DESK_X, 0.95, DESK_Z); attic.add(deskTop);
      for (const lx of [-1.8, 1.8]) for (const lz of [-0.55, 0.55]) {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.9, 0.12), aTrimMat);
        leg.position.set(DESK_X + lx, 0.46, DESK_Z + lz); attic.add(leg);
      }
      /* 모니터 (화면이 켜진 느낌) */
      const monTex = _textTex(384, 224, (c) => {
        c.fillStyle = '#0d1a2a'; c.fillRect(0, 0, 384, 224);
        c.fillStyle = '#7fd4ff'; c.font = '700 26px ' + KFONT; c.fillText('ESN 업무 현황', 20, 40);
        c.fillStyle = '#ffd264'; c.font = '700 22px ' + KFONT; c.fillText('▸ 오늘의 목표: 다 같이 칼퇴!', 20, 90);
        c.fillStyle = '#d7e9ff'; c.font = '600 20px ' + KFONT; c.fillText('▸ 보리차 재고: 가득', 20, 130);
        c.fillText('▸ 쉼터 이용 현황: 여유', 20, 168);
        c.fillStyle = '#7dffb0'; c.fillText('● ONLINE', 20, 206);
      });
      const mon = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.78, 0.07), new THREE.MeshStandardMaterial({ color: 0x161a22, roughness: 0.4 }));
      mon.position.set(DESK_X - 0.7, 1.52, DESK_Z - 0.32); attic.add(mon);
      const monScr = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 0.69), new THREE.MeshBasicMaterial({ map: monTex, toneMapped: false }));
      monScr.position.set(DESK_X - 0.7, 1.52, DESK_Z - 0.28); attic.add(monScr);
      const monStand = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.2, 0.3, 12), new THREE.MeshStandardMaterial({ color: 0x161a22 }));
      monStand.position.set(DESK_X - 0.7, 1.06, DESK_Z - 0.34); attic.add(monStand);
      const kb = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.04, 0.24), new THREE.MeshStandardMaterial({ color: 0x252b36, roughness: 0.6 }));
      kb.position.set(DESK_X - 0.7, 1.03, DESK_Z + 0.13); attic.add(kb);
      /* 명패 — '홍동명 대표' */
      const nameTex = _textTex(320, 96, (c) => {
        const gr = c.createLinearGradient(0, 0, 0, 96); gr.addColorStop(0, '#f4d780'); gr.addColorStop(1, '#bf9135');
        c.fillStyle = gr; c.fillRect(0, 0, 320, 96);
        c.strokeStyle = '#fff2c0'; c.lineWidth = 6; c.strokeRect(5, 5, 310, 86);
        c.fillStyle = '#3a2410'; c.font = '900 44px ' + KFONT; c.textAlign = 'center'; c.fillText('홍동명 대표', 160, 64);
      });
      const nameplate = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.26, 0.06), new THREE.MeshStandardMaterial({ color: 0xcaa040, roughness: 0.35, metalness: 0.5 }));
      nameplate.position.set(DESK_X + 0.85, 1.14, DESK_Z + 0.28); attic.add(nameplate);
      const npFace = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.22), new THREE.MeshBasicMaterial({ map: nameTex, toneMapped: false }));
      npFace.position.set(DESK_X + 0.85, 1.14, DESK_Z + 0.315); attic.add(npFace);
      /* 책상 위 소품 — 머그컵 · 서류 · 삑삑 망치 */
      const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.065, 0.13, 14), aCream);
      mug.position.set(DESK_X + 1.35, 1.08, DESK_Z - 0.2); attic.add(mug);
      const papers = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.05, 0.36), new THREE.MeshStandardMaterial({ color: 0xfdf8ec, roughness: 0.9 }));
      papers.position.set(DESK_X + 0.1, 1.03, DESK_Z + 0.2); papers.rotation.y = 0.2; attic.add(papers);
      const hammer = new THREE.Group();
      hammer.position.set(DESK_X + 0.28, 1.12, DESK_Z - 0.28); hammer.rotation.z = 0.5;
      const hmHandle = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.42, 8), new THREE.MeshStandardMaterial({ color: 0xffd264, roughness: 0.5 }));
      hmHandle.position.y = 0.18; hammer.add(hmHandle);
      const hmHead = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.14, 0.16), new THREE.MeshStandardMaterial({ color: 0xff6f8a, roughness: 0.5 }));
      hmHead.position.y = 0.42; hammer.add(hmHead);
      hammer.userData = { isComicHammer: true };
      attic.add(hammer);
      world.atticDesk = new THREE.Vector3(DESK_X, AY, DESK_Z);
      world.atticHammer = hammer;

      /* ESN 대표실 의자 — 책상을 정면으로 바라본다 (등받이는 뒤쪽 +z) */
      const chair = new THREE.Group(); chair.position.set(DESK_X, 0, DESK_Z + 1.65); chair.rotation.y = 0;
      chair.name = 'atticDeskChair';
      const chSeat = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.14, 0.92), new THREE.MeshStandardMaterial({ color: 0x2e3a52, roughness: 0.8 })); chSeat.position.y = 0.58; chair.add(chSeat);
      const chPad = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.06, 0.78), new THREE.MeshStandardMaterial({ color: 0x3d4f74, roughness: 0.85 })); chPad.position.y = 0.67; chair.add(chPad);
      const chBack = new THREE.Mesh(new THREE.BoxGeometry(0.92, 1.0, 0.14), new THREE.MeshStandardMaterial({ color: 0x2e3a52, roughness: 0.8 })); chBack.position.set(0, 1.18, 0.42); chair.add(chBack);
      const chBackPad = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.66, 0.06), new THREE.MeshStandardMaterial({ color: 0x3d4f74, roughness: 0.85 })); chBackPad.position.set(0, 1.22, 0.34); chair.add(chBackPad);
      const chPole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.5, 10), aTrimMat); chPole.position.y = 0.30; chair.add(chPole);
      for (let i = 0; i < 5; i++) {
        const a = (i / 5) * Math.PI * 2;
        const sp = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.06, 0.1), aTrimMat);
        sp.position.set(Math.cos(a) * 0.26, 0.07, Math.sin(a) * 0.26); sp.rotation.y = -a; chair.add(sp);
      }
      chair.userData.atticChairIdx = -1;   // 대표실 의자
      attic.add(chair);
      world.atticChair = chair;
      world.atticChairPos = new THREE.Vector3(DESK_X, AY, DESK_Z + 1.65);
      /* 앉는 자리 — 책상(정면 = -z)을 정확히 바라보도록 yaw 를 계산한다 (am39: 방향 보정) */
      world.atticChairSeat = { x: DESK_X, z: DESK_Z + 1.62, y: 0.56, yaw: Math.atan2(DESK_X - DESK_X, DESK_Z - (DESK_Z + 1.62)) };

      /* 사무실 천장 조명 패널 2개 (높은 천장에 매달림) + 따뜻한 포인트 라이트 */
      const panelMat = new THREE.MeshBasicMaterial({ color: 0xfff6dc });
      for (const [lx, lz] of [[-20.0, 8.0], [2.0, 10.4]]) {
        const panel = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.08, 0.8), panelMat);
        panel.position.set(lx, 9.7, lz); attic.add(panel);
        for (const sx of [-1.5, 1.5]) {
          const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 2.3, 6), aTrimMat);
          rod.position.set(lx + sx, 10.89, lz); attic.add(rod);
        }
      }
      const ambAttic = new THREE.PointLight(0xffe8c8, 190, 140, 1.15);
      ambAttic.position.set(-2.0, 11.5, 5.0); attic.add(ambAttic);
      world.atticAmbientLight = ambAttic;
      /* am39 — 넓어진 하늘 같은 박공 천장에서도 먼 벽면이 어둡게 죽지 않도록 은은한 전체 조명 */
      const atticAmb = new THREE.AmbientLight(0xffe9d2, 2.0);
      attic.add(atticAmb);
      /* am39 — 모서리(펫 코너·침대 쪽)도 어둡게 죽지 않게 따뜻한 보조 등 2개 */
      const fillW = new THREE.PointLight(0xffe2c4, 70, 42, 1.3); fillW.position.set(-15.5, 7.5, -12.5); attic.add(fillW);
      const fillE = new THREE.PointLight(0xffe2c4, 70, 42, 1.3); fillE.position.set(15.5, 7.5, -12.5); attic.add(fillE);
      const officeLight = new THREE.PointLight(0xffe2c0, 70, 46, 1.3);
      officeLight.position.set(-19.5, 8.5, 9.4); attic.add(officeLight);
      /* am41 — 사무실 동쪽(직원 책상·파노라마 창) 전용 보조등 — 쉼터로는 새지 않게 거리 제한 */
      const officeEastLight = new THREE.PointLight(0xffe8cc, 120, 26, 1.3);
      officeEastLight.position.set(17, 9.5, 9.5); attic.add(officeEastLight);
      world.atticOfficeEastLight = officeEastLight;
      /* am48 — am47에서 넣었던 '사무실 형광등' 보조 포인트라이트 5개는 제거했다 (벽·바닥에 동그란 핀조명 핫스팟의 원인).
         am51 #5 — 사무실·쉼터 구분 없는 고정 조명은 아래 world.setAtticLights 가 담당한다(방 중간 높이의 넓은 확산광 3개, 핫스팟 0). */

      /* ---- am39 — 웰컴 드링크 냉장고: 왼쪽(서쪽 벽) · 홍동명 대표 책상 바로 옆 ----
         am41 — ESN 간판 왼쪽으로 이동 (인스타 액자 자리 · 간판 4.5~12.7 비켜서 z=16.4)
         am51 #7 — 윤승 님 "웰컴드링크랑 아이스크림도 좀더 그쪽으로이동": 대표 의자와 같은 방향(놀이방 쪽 = -z)으로
         냉장고 z 16.4 → 13.2 · 아이스크림 z 13.9 → 10.5 (둘 사이 간격은 기존과 같은 1.2m 유지) ---- */
      {
        const FRZ = 7.4;   // am56 — 찜질방 서쪽 벽 개구부(z 9.1~19.4) 자리를 비키도록 북쪽으로 이동(13.2→7.4 · 대표 책상 옆 ESN 간판 아래)
        const fridge = new THREE.Group();
        fridge.position.set(-AW / 2 + 1.05, 0, FRZ);       // 서쪽 벽 앞
        fridge.rotation.y = Math.PI / 2;                    // 문(+z)이 방 안(+x) 쪽을 향한다
        attic.add(fridge);
        const matShell = new THREE.MeshStandardMaterial({ color: 0xf3f7fc, roughness: 0.45, metalness: 0.12 });
        const matIn = new THREE.MeshStandardMaterial({ color: 0xcfe9ff, roughness: 0.4, emissive: 0x6fb7e8, emissiveIntensity: 0.5 });
        const matShelf = new THREE.MeshStandardMaterial({ color: 0xb9d7ef, roughness: 0.35, transparent: true, opacity: 0.85 });
        const FW = 1.7, FH = 2.6, FD = 0.95;
        const backP = new THREE.Mesh(new THREE.BoxGeometry(FW, FH, 0.1), matShell); backP.position.set(0, FH / 2, -FD / 2 + 0.05); fridge.add(backP);
        for (const sx of [-1, 1]) { const sw = new THREE.Mesh(new THREE.BoxGeometry(0.1, FH, FD), matShell); sw.position.set(sx * (FW / 2 - 0.05), FH / 2, 0); fridge.add(sw); }
        const topP = new THREE.Mesh(new THREE.BoxGeometry(FW, 0.12, FD), matShell); topP.position.set(0, FH - 0.06, 0); fridge.add(topP);
        const botP = new THREE.Mesh(new THREE.BoxGeometry(FW, 0.14, FD), matShell); botP.position.set(0, 0.07, 0); fridge.add(botP);
        const inBack = new THREE.Mesh(new THREE.PlaneGeometry(FW - 0.24, FH - 0.34), matIn); inBack.position.set(0, FH / 2, -FD / 2 + 0.11); fridge.add(inBack);
        const bottleMat = new THREE.MeshStandardMaterial({ color: 0xc58a3e, roughness: 0.25, metalness: 0.05, transparent: true, opacity: 0.92 });
        const capMat = new THREE.MeshStandardMaterial({ color: 0x5a3a1a, roughness: 0.5 });
        const labelMat = new THREE.MeshStandardMaterial({ color: 0xfff6d8, roughness: 0.7 });
        const packMat = new THREE.MeshStandardMaterial({ color: 0xe9c98a, roughness: 0.8 });
        const shelfY = [0.56, 1.04, 1.52, 2.0, 2.34];
        shelfY.forEach((sy, si) => {
          if (si < 4) { const sh = new THREE.Mesh(new THREE.BoxGeometry(FW - 0.24, 0.045, FD - 0.26), matShelf); sh.position.set(0, sy, -0.02); fridge.add(sh); }
          const yBase = sy + (si < 4 ? 0.03 : 0.0);
          if (si < 4) {
            for (let i = 0; i < 5; i++) {
              if (i === 2) {
                for (const dz of [-0.16, 0.14]) {
                  const pk = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.34, 0.16), packMat);
                  pk.position.set(-0.24 + i * 0.3, yBase + 0.17, dz); fridge.add(pk);
                  const lb = new THREE.Mesh(new THREE.BoxGeometry(0.245, 0.11, 0.165), labelMat);
                  lb.position.set(-0.24 + i * 0.3, yBase + 0.2, dz); fridge.add(lb);
                }
              } else {
                const b = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.066, 0.4, 10), bottleMat);
                b.position.set(-0.52 + i * 0.27, yBase + 0.2, 0.02); fridge.add(b);
                const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.06, 8), capMat);
                cap.position.set(-0.52 + i * 0.27, yBase + 0.43, 0.02); fridge.add(cap);
                const lb = new THREE.Mesh(new THREE.CylinderGeometry(0.063, 0.064, 0.14, 10), labelMat);
                lb.position.set(-0.52 + i * 0.27, yBase + 0.19, 0.02); fridge.add(lb);
              }
            }
          }
        });
        const door = new THREE.Group();
        door.position.set(-FW / 2, 0, FD / 2 + 0.01);
        fridge.add(door);
        const doorPanel = new THREE.Mesh(new THREE.BoxGeometry(FW, FH - 0.06, 0.1), matShell);
        doorPanel.position.set(FW / 2, FH / 2, 0.05); door.add(doorPanel);
        const doorInner = new THREE.Mesh(new THREE.PlaneGeometry(FW - 0.2, FH - 0.3), new THREE.MeshBasicMaterial({ color: 0xeaf4ff }));
        doorInner.position.set(FW / 2, FH / 2, -0.012); doorInner.rotation.y = Math.PI; door.add(doorInner);
        const handle = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.62, 0.09), new THREE.MeshStandardMaterial({ color: 0x9fb7cc, roughness: 0.3, metalness: 0.6 }));
        handle.position.set(FW - 0.16, FH / 2 + 0.1, 0.16); door.add(handle);
        const drTex = _textTex(300, 110, (c) => {
          c.fillStyle = '#e9f6ff'; c.fillRect(0, 0, 300, 110);
          c.strokeStyle = '#4a9fd8'; c.lineWidth = 6; c.strokeRect(4, 4, 292, 102);
          c.fillStyle = '#23608f'; c.font = '900 38px ' + KFONT; c.textAlign = 'center'; c.fillText('웰컴 드링크', 150, 48);
          c.fillStyle = '#7a4a1a'; c.font = '700 26px ' + KFONT; c.fillText('시원한 보리차', 150, 86);
        });
        const drSign = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.35), new THREE.MeshBasicMaterial({ map: drTex, toneMapped: false }));
        drSign.position.set(FW / 2, 1.92, 0.105); door.add(drSign);
        const drTex2 = drTex.clone(); drTex2.needsUpdate = true;
        const topSign = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.95), new THREE.MeshBasicMaterial({ map: drTex2, toneMapped: false }));
        topSign.position.set(-AW / 2 + 0.07, 4.25, FRZ); topSign.rotation.y = Math.PI / 2; attic.add(topSign);
        const fLight = new THREE.PointLight(0xcfeaff, 8, 6, 1.6); fLight.position.set(0.4, 1.6, 0.9); fridge.add(fLight);
        fridge.traverse((o) => { if (o.isMesh) o.userData.atticFridge = true; });
        world.atticFridge = {
          group: fridge, door, open: 0, target: 0, light: fLight,
          pos: new THREE.Vector3(-AW / 2 + 1.05, AY, FRZ),
          front: new THREE.Vector3(-AW / 2 + 2.3, AY, FRZ),
          stand: new THREE.Vector3(-AW / 2 + 3.35, AY, FRZ),
          faceYaw: -Math.PI / 2,           // 냉장고(+x 가 아니라 -x 벽) 쪽을 바라본다
        };
      }

      /* ---- am44 — 윤승 님 "아이스크림 통도 냉장고 옆에 놔주라. 보리차 옆에": 웰컴 드링크 냉장고 바로 옆 아이스크림 냉동고
         am45 — 윤승 님 "아이스크림을 냉장고 오른쪽으로": 냉장고를 정면(서쪽 벽)으로 봤을 때 오른쪽(북쪽, z 작은 쪽)으로 이동.
         냉장고(z 16.4 · 폭 1.7 → 15.55~17.25)와 문 열림 범위를 비켜 z 13.9 (아이스크림 통 z 13.23~14.57) ---- */
      {
        /* am51 #7 — 냉장고와 함께 놀이방 쪽(-z)으로: ICZ 13.9 → 10.5 (냉장고 z 13.2 · 아이스크림 통 z 9.86~11.14) ---- */
        /* am56 — 냉장고와 함께 북쪽으로(10.5→5.2 · 대표 책상(z 4.0~5.4) 옆)
           am60 — 윤승 님 "성모가 아이스크림에 낀다 · 왼쪽으로 이동": 대표 책상·의자(홍동명 대표)와 아이스크림 통 사이가
           너무 좁아 윤성모 이사가 끼이던 자리(z 5.2)에서, 화면 왼쪽(남쪽 +z) 빈 벽 — 웰컴 드링크 냉장고(z 6.55~8.25 ·
           문 열림 최대 z 8.9)와 찜질방 입구(z 13.8~19.4) 사이 — 으로 이동: ICZ 5.2 → 11.0 (아이스크림 통 z 10.33~11.67).
           → 책상 옆(북쪽)은 넓은 통로로 비고, 통은 냉장고 왼쪽(남쪽)에 냉장고 문 열림·찜질방 동선과 2m 이상 여유를 두고 놓인다. */
        const ICX = -24.85, ICZ = 11.0;
        const ig = new THREE.Group(); ig.name = 'atticIceCreamFreezer'; ig.position.set(ICX, 0, ICZ);
        const icBody = new THREE.MeshStandardMaterial({ color: 0xcfeaff, roughness: 0.42, metalness: 0.08 });
        const icTrim = new THREE.MeshStandardMaterial({ color: 0xf7fbff, roughness: 0.5 });
        const icLid = new THREE.MeshStandardMaterial({ color: 0xffb7c9, roughness: 0.55 });
        const icPink = new THREE.MeshStandardMaterial({ color: 0xff8fae, roughness: 0.6 });
        const icGold = new THREE.MeshStandardMaterial({ color: 0xffd264, roughness: 0.35, metalness: 0.5 });
        const body = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.74, 1.28), icBody); body.position.y = 0.37; ig.add(body);
        const base = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.10, 1.34), icTrim); base.position.y = 0.05; ig.add(base);
        const lid = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.16, 1.34), icLid); lid.position.y = 0.82; ig.add(lid);
        const lidTop = new THREE.Mesh(new THREE.BoxGeometry(0.80, 0.05, 1.22), icPink); lidTop.position.y = 0.92; ig.add(lidTop);
        const handle = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.06, 0.52), new THREE.MeshStandardMaterial({ color: 0xdfe7f0, roughness: 0.3, metalness: 0.6 })); handle.position.set(0.48, 0.72, 0); ig.add(handle);
        /* 앞면 스티커 간판 */
        /* am46 #6 — '🍦 아이스크림' 마지막 'ㅁ' 이 오른쪽으로 잘리던 문제: 글자 폭을 재서 좌우 여백(26px) 안에 꼭 들어오게 자동 축소 */
        const icTex = _textTex(420, 220, (c) => {
          c.fillStyle = '#fff8fb'; c.fillRect(0, 0, 420, 220);
          c.strokeStyle = '#ff8fae'; c.lineWidth = 12; c.strokeRect(6, 6, 408, 208);
          const _t1 = '🍦 아이스크림';
          let _fs = 66;
          c.font = '900 ' + _fs + 'px ' + KFONT;
          try { const _w = c.measureText(_t1).width || 0; if (_w > 368) _fs = Math.max(40, Math.floor(_fs * 368 / _w)); } catch (e) {}
          c.fillStyle = '#e2577f'; c.font = '900 ' + _fs + 'px ' + KFONT; c.textAlign = 'center'; c.fillText(_t1, 210, 100);
          const _t2 = '시원하게 하나 골라요!';
          let _fs2 = 36;
          c.font = '700 ' + _fs2 + 'px ' + KFONT;
          try { const _w2 = c.measureText(_t2).width || 0; if (_w2 > 368) _fs2 = Math.max(24, Math.floor(_fs2 * 368 / _w2)); } catch (e) {}
          c.fillStyle = '#6b86a8'; c.font = '700 ' + _fs2 + 'px ' + KFONT; c.fillText(_t2, 210, 166);
          try { world.atticIceCreamSticker = { title: _t1, fontSize: _fs, subFont: _fs2, w: 420, h: 220 }; } catch (e) {}
        });
        const sticker = new THREE.Mesh(new THREE.PlaneGeometry(0.72, 0.38), new THREE.MeshBasicMaterial({ map: icTex, toneMapped: false }));
        sticker.position.set(0.435, 0.42, 0); sticker.rotation.y = Math.PI / 2; ig.add(sticker);
        /* 위에 살짝 놓인 콘·아이스크림 장식 */
        for (const dz of [-0.4, 0.38]) {
          const cone = new THREE.Mesh(new THREE.ConeGeometry(0.075, 0.22, 10), new THREE.MeshStandardMaterial({ color: 0xd9a45b, roughness: 0.8 })); cone.position.set(0.12, 1.04, dz); cone.rotation.x = Math.PI; ig.add(cone);
          const scoop = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 10), new THREE.MeshStandardMaterial({ color: dz < 0 ? 0xffe0ec : 0xd9f0ff, roughness: 0.7 })); scoop.position.set(0.12, 1.16, dz); ig.add(scoop);
        }
        const icLight = new THREE.PointLight(0xcfeaff, 4, 4, 1.7); icLight.position.set(0.7, 1.3, 0); ig.add(icLight);
        ig.traverse((o) => { if (o.isMesh) o.castShadow = false; });
        attic.add(ig);
        world.atticIceCream = { group: ig, pos: new THREE.Vector3(ICX, AY, ICZ), top: AY + 0.95, sticker };
      }

      /* ---- am41 — ESN 사무실 바닥·가구 소품 + 직원 책상 2세트 (동선을 해치지 않게 구석·벽 쪽으로) ---- */
      world.atticOfficeDecor = { plants: [], desks: [], boxes: [] };
      {
        const _plant = (px, pz, big) => {
          const g = new THREE.Group(); g.position.set(px, 0, pz);
          const potMat = new THREE.MeshStandardMaterial({ color: big ? 0xd8c4a8 : 0xc9785a, roughness: 0.8 });
          const pot = new THREE.Mesh(new THREE.CylinderGeometry(big ? 0.5 : 0.34, big ? 0.38 : 0.26, big ? 0.8 : 0.5, 16), potMat); pot.position.y = big ? 0.4 : 0.25; g.add(pot);
          const leafMat = new THREE.MeshStandardMaterial({ color: 0x3f7d4c, roughness: 0.9 });
          const leafMat2 = new THREE.MeshStandardMaterial({ color: 0x5a9a63, roughness: 0.9 });
          const n = big ? 7 : 5;
          for (let i = 0; i < n; i++) {
            const a = (i / n) * Math.PI * 2 + 0.4;
            const ll = new THREE.Mesh(new THREE.SphereGeometry(big ? 0.42 : 0.28, 12, 10), i % 2 ? leafMat : leafMat2);
            ll.scale.set(0.55, 1.7, 0.55); ll.position.set(Math.cos(a) * (big ? 0.34 : 0.2), (big ? 1.45 : 0.95) + (i % 2) * 0.2, Math.sin(a) * (big ? 0.34 : 0.2));
            ll.rotation.set(Math.sin(a) * 0.5, 0, -Math.cos(a) * 0.5); g.add(ll);
          }
          const mid = new THREE.Mesh(new THREE.SphereGeometry(big ? 0.4 : 0.26, 12, 10), leafMat); mid.scale.set(1, 1.2, 1); mid.position.y = big ? 1.55 : 1.0; g.add(mid);
          attic.add(g); world.atticOfficeDecor.plants.push({ x: px, z: pz, r: big ? 0.7 : 0.45 });
          return g;
        };
        _plant(-24.3, 1.7, true);      // 서남쪽 구석 큰 화분
        _plant(24.3, 17.1, true);      // 동남쪽 구석(사다리 옆) 큰 화분
        _plant(15.4, 17.9, false);     // 남쪽 벽 작은 화분
        /* 택배 박스·서류함 더미 (남쪽 벽 · 로고 옆) */
        {
          const boxMat = new THREE.MeshStandardMaterial({ color: 0xc79a63, roughness: 0.85 });
          const boxMat2 = new THREE.MeshStandardMaterial({ color: 0xb9884f, roughness: 0.85 });
          const tapeMat = new THREE.MeshStandardMaterial({ color: 0xe9d9b8, roughness: 0.7 });
          const mk = (bx, by, bz, w, h, d, ry, mat) => {
            const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); b.position.set(bx, by, bz); b.rotation.y = ry; attic.add(b);
            const tp = new THREE.Mesh(new THREE.BoxGeometry(w * 0.24, 0.02, d + 0.02), tapeMat); tp.position.set(bx, by + h / 2 + 0.004, bz); tp.rotation.y = ry; attic.add(tp);
          };
          mk(8.5, 0.3, 18.6, 0.9, 0.6, 0.7, 0.12, boxMat);
          mk(9.45, 0.25, 18.4, 0.75, 0.5, 0.65, -0.2, boxMat2);
          mk(8.65, 0.76, 18.55, 0.62, 0.36, 0.5, 0.4, boxMat2);
          /* 파일 바인더 서너 권 */
          for (let i = 0; i < 4; i++) { const bd = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.42, 0.34), new THREE.MeshStandardMaterial({ color: [0x4a6fa5, 0xc86a5a, 0x5a8f6b, 0xd9a441][i], roughness: 0.8 })); bd.position.set(10.1 + i * 0.11, 0.21 + (i === 3 ? 0.0 : 0), 18.75); bd.rotation.z = i === 3 ? -0.25 : 0; attic.add(bd); }
          world.atticOfficeDecor.boxes.push({ x: 9.0, z: 18.5, r: 1.05 });
        }
        /* ===== am46 #1 — 직원 모니터 2대: 픽셀 게임(팩맨풍 미로 추격 · 테트리스풍 블록 낙하) 애니메이션 화면
           · 128×96 캔버스 텍스처(최근접 필터) · 2층(state.inAttic)일 때만 5fps 로 갱신 → 광장·1층 부하 0
           · MeshBasic + toneMapped:false 라서 사무실 바닥에서도 밝고 또렷하게 읽힌다 ===== */
        const _MON_GAMES = (() => {
          const W = 128, H = 96;
          const mkTex = () => {
            const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
            const c = cv.getContext('2d'); c.imageSmoothingEnabled = false;
            const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
            tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.generateMipmaps = false;
            return { cv, c, tex };
          };
          /* ---------- ⓪ 🐹 am92 두더지 잡기 — 3×3 구멍에서 두더지가 쏙쏙! (황금 두더지 반짝임) ---------- */
          const mkMole = () => {
            const { cv, c, tex } = mkTex();
            const CX = [28, 64, 100], CY = [30, 57, 84];
            const holes = Array.from({ length: 9 }, (_, i) => ({ i, state: 'idle', kind: 'normal', t: 0, hold: 0, cd: 0.2 + Math.random() * 0.5 }));
            let tt = 0, spawnT = 0.35, upIdx = -1;
            const step = (dt) => {
              tt += dt; spawnT -= dt;
              for (const h of holes) {
                if (h.cd > 0) h.cd = Math.max(0, h.cd - dt);
                if (h.state === 'up') { h.t += dt; if (h.t >= h.hold) { h.state = 'down'; h.t = 0; h.cd = 0.25; } }
                else if (h.state === 'down') { h.t += dt; if (h.t >= 0.12) { h.state = 'idle'; h.t = 0; } }
              }
              if (spawnT <= 0) {
                spawnT = 0.55 + Math.random() * 0.35;
                const free = holes.filter((h) => h.state === 'idle' && h.cd <= 0);
                if (free.length) {
                  const h = free[Math.floor(Math.random() * free.length)];
                  h.kind = Math.random() < 0.16 ? 'gold' : 'normal'; h.state = 'up'; h.t = 0; h.hold = 0.55 + Math.random() * 0.35; upIdx = h.i;
                }
              }
            };
            const draw = () => {
              c.fillStyle = '#14213a'; c.fillRect(0, 0, 128, 96);
              for (let i = 0; i < 12; i++) { c.globalAlpha = 0.4 + 0.5 * Math.abs(Math.sin(tt * 1.8 + i)); c.fillStyle = '#cfe6ff'; c.fillRect((i * 37 + 5) % 124, 2 + (i * 7) % 14, 2, 2); }
              c.globalAlpha = 1;
              c.fillStyle = '#3f8a47'; c.fillRect(3, 16, 122, 77);
              c.strokeStyle = '#7fd07a'; c.lineWidth = 2; c.strokeRect(3, 16, 122, 77);
              for (const h of holes) {
                const hx = CX[h.i % 3], hy = CY[Math.floor(h.i / 3)];
                c.fillStyle = '#25140b'; c.beginPath(); c.ellipse(hx, hy, 15.5, 6, 0, 0, Math.PI * 2); c.fill();
                c.strokeStyle = '#a9743f'; c.lineWidth = 1.8; c.beginPath(); c.ellipse(hx, hy, 15.5, 6, 0, 0, Math.PI * 2); c.stroke();
                let rise = 0;
                if (h.state === 'up') rise = Math.min(1, h.t / 0.1, (h.hold - h.t) / 0.1);
                else if (h.state === 'down') rise = Math.max(0, 1 - h.t / 0.12);
                if (rise > 0.02) {
                  const col = h.kind === 'gold' ? '#ffcf3e' : '#a9743f', dk = h.kind === 'gold' ? '#e0a41c' : '#7d5327', sn = h.kind === 'gold' ? '#fff0b0' : '#f2d3a4';
                  const my = hy + 3 - rise * 17;
                  c.save(); c.beginPath(); c.rect(hx - 19, hy - 28, 38, 32); c.clip();
                  c.fillStyle = col; c.beginPath(); c.ellipse(hx, my, 8.6, 9, 0, 0, Math.PI * 2); c.fill();
                  c.strokeStyle = dk; c.lineWidth = 1.1; c.stroke();
                  c.fillStyle = sn; c.beginPath(); c.ellipse(hx, my + 1.8, 5.4, 4, 0, 0, Math.PI * 2); c.fill();
                  c.fillStyle = col; c.beginPath(); c.arc(hx - 6.8, my - 6, 2.4, 0, Math.PI * 2); c.fill(); c.beginPath(); c.arc(hx + 6.8, my - 6, 2.4, 0, Math.PI * 2); c.fill();
                  c.fillStyle = '#22160e'; c.fillRect(hx - 4, my - 3.4, 2.2, 2.4); c.fillRect(hx + 1.8, my - 3.4, 2.2, 2.4);
                  c.fillStyle = '#ff8fa3'; c.fillRect(hx - 1.4, my - 0.4, 2.8, 1.8);
                  if (h.kind === 'gold') { c.fillStyle = '#fff6b0'; c.globalAlpha = 0.5 + 0.5 * Math.abs(Math.sin(tt * 12)); c.fillRect(hx - 13, my - 10, 3, 3); c.fillRect(hx + 10, my - 6, 3, 3); c.fillRect(hx + 3, my - 16, 3, 3); c.globalAlpha = 1; }
                  c.restore();
                }
                c.fillStyle = '#3a2415'; c.beginPath(); c.ellipse(hx, hy + 1.5, 15, 5, 0, 0, Math.PI); c.closePath(); c.fill();
              }
              c.fillStyle = '#ffe08a'; c.textAlign = 'left'; c.font = '700 8px monospace'; c.fillText('WHACK!', 4, 11);
              c.textAlign = 'right'; c.fillStyle = '#bff4ff'; c.fillText('MOLES', 124, 11);
            };
            draw();
            return { kind: 'mole', cv, c, tex, step, draw, info: () => ({ kind: 'mole', upIdx, holesUp: holes.filter((h) => h.state === 'up').map((h) => ({ i: h.i, kind: h.kind })), golden: holes.some((h) => h.state === 'up' && h.kind === 'gold') }) };
          };
          /* ---------- ① 팩맨풍 미로 추격 ---------- */
          const mkPacman = () => {
            const { cv, c, tex } = mkTex();
            const COLS = 16, ROWS = 12, CS = 8;
            const HC = [1, 4, 8, 11, 14], HR = [1, 3, 5, 7, 9];
            const isWall = (x, y) => (x <= 0 || y <= 0 || x >= COLS - 1 || y >= ROWS - 1) ? true : !(HC.indexOf(x) >= 0 || HR.indexOf(y) >= 0);
            const cells = [];
            for (let y = 1; y < ROWS - 1; y++) for (let x = 1; x < COLS - 1; x++) if (!isWall(x, y)) cells.push([x, y]);
            const mkPellets = () => { const p = {}; for (const [x, y] of cells) p[x + ',' + y] = 1; return p; };
            let pellets = mkPellets(), left = cells.length;
            const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
            const mkActor = (x, y, sp) => ({ x, y, px: x, py: y, nx: x, ny: y, t: 0, sp, dx: 0, dy: 0 });
            const pac = mkActor(1, 1, 5.0); pac.dx = 1; pac.dy = 0; pac.nx = 2; pac.ny = 1;
            const ghosts = [
              Object.assign(mkActor(8, 5, 3.7), { col: '#ff4b4b', sx: 8, sy: 5 }),
              Object.assign(mkActor(4, 5, 3.4), { col: '#ff9ee0', sx: 4, sy: 5 }),
              Object.assign(mkActor(11, 5, 3.2), { col: '#4fe3ff', sx: 11, sy: 5 }),
              Object.assign(mkActor(8, 3, 3.0), { col: '#ffb347', sx: 8, sy: 3 }),
            ];
            const resetGhosts = () => { for (const g of ghosts) { g.x = g.sx; g.y = g.sy; g.px = g.sx; g.py = g.sy; g.nx = g.sx; g.ny = g.sy; g.t = 0; g.dx = 0; g.dy = 0; } };
            let caught = 0, clearT = 0, tt = 0, safeT = 0;
            const canGo = (x, y, dx, dy) => !isWall(x + dx, y + dy);
            const pickPacDir = (a) => {
              const opts = dirs.filter(([dx, dy]) => canGo(a.x, a.y, dx, dy));
              if (!opts.length) return null;
              const fwd = opts.find(([dx, dy]) => dx === a.dx && dy === a.dy);
              const nonRev = opts.filter(([dx, dy]) => !(dx === -a.dx && dy === -a.dy));
              const pool = nonRev.length ? nonRev : opts;
              if (fwd && Math.random() < 0.7) return fwd;
              return pool[Math.floor(Math.random() * pool.length)];
            };
            const pickGhostDir = (g) => {
              const opts = dirs.filter(([dx, dy]) => canGo(g.x, g.y, dx, dy));
              if (!opts.length) return null;
              const nonRev = opts.filter(([dx, dy]) => !(dx === -g.dx && dy === -g.dy));
              const pool = nonRev.length ? nonRev : opts;
              if (pool.length === 1) return pool[0];
              if (Math.random() < 0.48) {
                let best = pool[0], bd = 1e9;
                for (const o of pool) { const d = Math.abs(g.x + o[0] - pac.x) + Math.abs(g.y + o[1] - pac.y); if (d < bd) { bd = d; best = o; } }
                return best;
              }
              return pool[Math.floor(Math.random() * pool.length)];
            };
            const resetAll = () => {
              pellets = mkPellets(); left = cells.length; caught = 0; safeT = 0;
              pac.x = 1; pac.y = 1; pac.px = 1; pac.py = 1; pac.nx = 2; pac.ny = 1; pac.t = 0; pac.dx = 1; pac.dy = 0;
              resetGhosts();
            };
            const respawn = () => {
              pac.x = 1; pac.y = 1; pac.px = 1; pac.py = 1; pac.nx = 2; pac.ny = 1; pac.t = 0; pac.dx = 1; pac.dy = 0;
              resetGhosts(); safeT = 2.4;
            };
            const moveActor = (a, dt, pick) => {
              a.t += dt * a.sp;
              let guard = 0;
              while (a.t >= 1 && guard++ < 4) {
                a.t -= 1; a.x = a.nx; a.y = a.ny; a.px = a.x; a.py = a.y;
                const d = pick(a);
                if (d) { a.dx = d[0]; a.dy = d[1]; } else { a.dx = 0; a.dy = 0; }
                a.nx = a.x + a.dx; a.ny = a.y + a.dy;
                if (a === pac) { const k = a.x + ',' + a.y; if (pellets[k]) { delete pellets[k]; left--; } }
              }
              if (a.t >= 1) a.t = 0.99;
            };
            const step = (dt) => {
              tt += dt;
              if (clearT > 0) { clearT -= dt; if (clearT <= 0) resetAll(); return; }
              if (caught > 0) { caught -= dt; if (caught <= 0) respawn(); return; }
              if (safeT > 0) safeT = Math.max(0, safeT - dt);
              const p0x = pac.x, p0y = pac.y;
              moveActor(pac, dt, pickPacDir);
              for (const g of ghosts) moveActor(g, dt, pickGhostDir);
              const pk = pac.x + ',' + pac.y; if (pellets[pk]) { delete pellets[pk]; left--; }
              if (left <= 0) { clearT = 0.6; return; }
              if (safeT <= 0) for (const g of ghosts) if (g.x === pac.x && g.y === pac.y) { caught = 0.75; break; }
            };
            const drawGhost = (gx, gy, col, dir) => {
              c.fillStyle = col;
              c.beginPath(); c.arc(gx, gy - 1, 3.4, Math.PI, 0);
              c.lineTo(gx + 3.4, gy + 3.1);
              for (let i = 0; i < 3; i++) { const bx = gx + 3.4 - (i + 0.5) * (6.8 / 3); c.lineTo(bx, gy + 1.9); c.lineTo(bx - 6.8 / 6, gy + 3.1); }
              c.lineTo(gx - 3.4, gy - 1); c.closePath(); c.fill();
              c.fillStyle = '#ffffff'; c.fillRect(gx - 2.6 + dir * 0.6, gy - 2.3, 2.1, 2.5); c.fillRect(gx + 0.5 + dir * 0.6, gy - 2.3, 2.1, 2.5);
              c.fillStyle = '#1b2a6b'; c.fillRect(gx - 1.8 + dir * 0.9, gy - 1.6, 1.2, 1.5); c.fillRect(gx + 1.3 + dir * 0.9, gy - 1.6, 1.2, 1.5);
            };
            const draw = () => {
              c.fillStyle = '#070b1c'; c.fillRect(0, 0, W, H);
              for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) if (isWall(x, y)) {
                c.fillStyle = '#2b53f0'; c.fillRect(x * CS + 1, y * CS + 1, CS - 2, CS - 2);
                c.fillStyle = '#7c9cff'; c.fillRect(x * CS + 1, y * CS + 1, CS - 2, 1);
              }
              c.fillStyle = '#ffe9a8';
              for (const k in pellets) {
                const p2 = k.split(','), x = +p2[0], y = +p2[1]; const big = (x === 1 || x === 14) && (y === 1 || y === 9);
                c.beginPath(); c.arc(x * CS + CS / 2, y * CS + CS / 2, big ? 2.4 : 1.15, 0, Math.PI * 2); c.fill();
              }
              const kt = Math.max(0, Math.min(1, pac.t));
              const ix = (pac.px + (pac.nx - pac.px) * kt) * CS + CS / 2;
              const iy = (pac.py + (pac.ny - pac.py) * kt) * CS + CS / 2;
              if (clearT <= 0) {
                const ang = Math.atan2(pac.dy, pac.dx);
                const mouth = caught > 0 ? 0.05 : (0.20 + 0.44 * Math.abs(Math.sin(tt * 11)));
                c.fillStyle = (caught > 0 && Math.floor(tt * 10) % 2) ? '#8a7a30' : '#ffe14d';
                c.beginPath(); c.moveTo(ix, iy); c.arc(ix, iy, 3.6, ang + mouth, ang + Math.PI * 2 - mouth); c.closePath(); c.fill();
              }
              if (caught <= 0) for (const g of ghosts) {
                const kg = Math.max(0, Math.min(1, g.t));
                const gx = (g.px + (g.nx - g.px) * kg) * CS + CS / 2;
                const gy = (g.py + (g.ny - g.py) * kg) * CS + CS / 2;
                drawGhost(gx, gy, g.col, g.dx || 0);
              }
            };
            draw();
            return { kind: 'pacman', cv, c, tex, step, draw, info: () => ({ kind: 'pacman', pelletsLeft: left, caught: caught > 0, cells: cells.length, pac: [pac.x, pac.y], ghosts: ghosts.map((g) => [g.x, g.y, g.col]) }) };
          };
          /* ---------- ② 테트리스풍 블록 낙하 ---------- */
          const mkTetris = () => {
            const { cv, c, tex } = mkTex();
            const COLS = 10, ROWS = 8, CS = 12, OX = 4;
            const SHAPES = [
              { m: [[1, 1, 1, 1]], col: '#55d8ff' },
              { m: [[1, 1], [1, 1]], col: '#ffe14d' },
              { m: [[0, 1, 0], [1, 1, 1]], col: '#c98bff' },
              { m: [[0, 1, 1], [1, 1, 0]], col: '#5ce07a' },
              { m: [[1, 1, 0], [0, 1, 1]], col: '#ff5d6c' },
              { m: [[1, 0, 0], [1, 1, 1]], col: '#5d8bff' },
              { m: [[0, 0, 1], [1, 1, 1]], col: '#ffa64d' },
            ];
            let board = Array.from({ length: ROWS }, () => Array(COLS).fill(null));
            let piece = null, fallT = 0, flashRows = [], flashT = 0, tt = 0, lines = 0, pieces = 0;
            const rotCW = (m) => m[0].map((_, i) => m.map((r) => r[i]).reverse());
            const collide = (m, px, py) => {
              for (let y = 0; y < m.length; y++) for (let x = 0; x < m[y].length; x++) if (m[y][x]) {
                const bx = px + x, by = py + y;
                if (bx < 0 || bx >= COLS || by >= ROWS) return true;
                if (by >= 0 && board[by][bx]) return true;
              }
              return false;
            };
            const spawn = () => {
              const s = SHAPES[Math.floor(Math.random() * SHAPES.length)];
              const m = s.m.map((r) => r.slice());
              const px = Math.floor((COLS - m[0].length) / 2);
              if (collide(m, px, 0)) { for (let y = 0; y < ROWS; y++) board[y] = Array(COLS).fill(null); lines = 0; }
              piece = { m, px, py: -m.length + 1, col: s.col };
              pieces++;
            };
            const lock = () => {
              const p = piece; if (!p) return;
              for (let y = 0; y < p.m.length; y++) for (let x = 0; x < p.m[y].length; x++) if (p.m[y][x]) {
                const by = p.py + y, bx = p.px + x;
                if (by >= 0 && by < ROWS && bx >= 0 && bx < COLS) board[by][bx] = p.col;
              }
              const full = [];
              for (let y = 0; y < ROWS; y++) if (board[y].every((v) => v)) full.push(y);
              if (full.length) { flashRows = full; flashT = 0.36; }
              piece = null;
            };
            const clearRows = () => {
              flashRows.slice().sort((a, b) => a - b).forEach((y) => { board.splice(y, 1); board.unshift(Array(COLS).fill(null)); lines++; });
              flashRows = [];
            };
            const step = (dt) => {
              tt += dt;
              if (flashT > 0) { flashT -= dt; if (flashT <= 0) { clearRows(); spawn(); } return; }
              if (!piece) spawn();
              if (!piece) return;
              fallT += dt;
              while (fallT >= 0.26) {
                fallT -= 0.26;
                if (!collide(piece.m, piece.px, piece.py + 1)) piece.py++;
                else { lock(); return; }
              }
              if (Math.random() < dt * 1.5) {
                const dir = Math.random() < 0.5 ? -1 : 1;
                if (!collide(piece.m, piece.px + dir, piece.py)) piece.px += dir;
              }
              if (Math.random() < dt * 0.9) {
                const rm = rotCW(piece.m);
                if (!collide(rm, piece.px, piece.py)) piece.m = rm;
              }
            };
            const drawBlock = (bx, by, col, flash) => {
              const x = OX + bx * CS, y = by * CS;
              c.fillStyle = flash ? '#ffffff' : col; c.fillRect(x + 1, y + 1, CS - 2, CS - 2);
              c.fillStyle = flash ? '#ffffff' : 'rgba(255,255,255,.55)'; c.fillRect(x + 1, y + 1, CS - 2, 2);
              c.fillStyle = 'rgba(0,0,0,.30)'; c.fillRect(x + 1, y + CS - 3, CS - 2, 2);
            };
            const draw = () => {
              c.fillStyle = '#081026'; c.fillRect(0, 0, W, H);
              c.strokeStyle = 'rgba(100,140,235,.28)'; c.lineWidth = 1;
              for (let x = 0; x <= COLS; x++) { c.beginPath(); c.moveTo(OX + x * CS + 0.5, 0); c.lineTo(OX + x * CS + 0.5, ROWS * CS); c.stroke(); }
              for (let y = 0; y <= ROWS; y++) { c.beginPath(); c.moveTo(OX, y * CS + 0.5); c.lineTo(OX + COLS * CS, y * CS + 0.5); c.stroke(); }
              const on = flashT > 0 && Math.floor(tt * 22) % 2 === 0;
              for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) if (board[y][x]) drawBlock(x, y, board[y][x], on && flashRows.indexOf(y) >= 0);
              if (piece) for (let y = 0; y < piece.m.length; y++) for (let x = 0; x < piece.m[y].length; x++) if (piece.m[y][x] && piece.py + y >= 0) drawBlock(piece.px + x, piece.py + y, piece.col, false);
            };
            draw();
            return { kind: 'tetris', cv, c, tex, step, draw, info: () => ({ kind: 'tetris', lines, pieces, flashing: flashT > 0 }) };
          };
          /* ---------- ③ 갤러그(Galaga)풍 우주 슈팅 (am51 #1 — 윤승 님 "책상하나더넣을까" → "갤러그가머지" → "ㄹㅇㅇㅇ") ----------
             · 위쪽에 줄 맞춘 외계인(보스·중간·벌레 3줄 × 8마리 · 좌우로 유유히 흔들림)
             · 아래에서 좌우로 움직이며 빔을 쏘는 우주선 · 맞으면 폭발 → 다 잡으면 WAVE CLEAR 후 다음 웨이브
             · 상단 1UP 점수판 · 별 배경 · 128×96 캔버스(다른 두 게임과 동일하게 5fps 로만 갱신) ---------- */
          const mkGalaga = () => {
            const { cv, c, tex } = mkTex();
            const SPR = {
              boss:  ['..#.#..', '..###..', '.#####.', '##.#.##', '#.###.#'],
              mid:   ['.#.#.', '#####', '#.#.#', '.#.#.'],
              bug:   ['#.#.#.#', '.#####.', '..###..', '.#.#.#.'],
              ship:  ['...#...', '..###..', '.#####.', '#######', '#.###.#'],
            };
            const PAL = { bossA: '#ffd23e', bossB: '#ff5d6c', mid: '#5fe0ff', bug: '#7bff7b' };
            const drawSpr = (rows, cx, cy, col) => {
              const w = rows[0].length, h = rows.length;
              c.fillStyle = col;
              const x0 = Math.round(cx - w / 2), y0 = Math.round(cy - h / 2);
              for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (rows[y][x] === '#') c.fillRect(x0 + x, y0 + y, 1, 1);
            };
            const stars = [];
            for (let i = 0; i < 26; i++) stars.push({ x: Math.floor(Math.random() * W), y: Math.floor(Math.random() * H), sp: 3 + Math.random() * 9, b: 0.35 + Math.random() * 0.6 });
            const COLS = 8, ROWS = 3;
            const makeAliens = () => {
              const list = [];
              for (let r0 = 0; r0 < ROWS; r0++) for (let c0 = 0; c0 < COLS; c0++) {
                list.push({ col: c0, row: r0, kind: r0 === 0 ? 'boss' : (r0 === 1 ? 'mid' : 'bug'), dead: false, boom: 0 });
              }
              return list;
            };
            let aliens = makeAliens();
            let sway = 0, swayDir = 1, ph = 0, clearT = 0, wave = 1, score = 0, hits = 0;
            let shipX = 64, shipVx = 18, fireT = 0.15;
            const beams = [];
            const alienPos = (a) => ({ x: 16 + a.col * 13 + sway, y: 20 + a.row * 11 + Math.sin(ph * 2 + a.col * 0.6) * 1.4 });
            const step = (dt) => {
              ph += dt;
              for (const s of stars) { s.y += s.sp * dt * 5; if (s.y > H) { s.y = 0; s.x = Math.floor(Math.random() * W); } }
              if (clearT > 0) { clearT -= dt; if (clearT <= 0) { aliens = makeAliens(); wave = (wave % 99) + 1; sway = 0; swayDir = 1; beams.length = 0; } return; }
              /* 편대 좌우 흔들기 */
              sway += dt * 10 * swayDir;
              if (sway >= 9) { sway = 9; swayDir = -1; } else if (sway <= -9) { sway = -9; swayDir = 1; }
              /* 우주선 좌우 이동 */
              if (Math.random() < dt * 0.75) shipVx = (Math.random() < 0.5 ? -1 : 1) * (13 + Math.random() * 13);
              shipX += shipVx * dt;
              if (shipX >= 118) { shipX = 118; shipVx = -Math.abs(shipVx); }
              if (shipX <= 10) { shipX = 10; shipVx = Math.abs(shipVx); }
              /* 빔 발사 */
              fireT -= dt;
              if (fireT <= 0) { fireT = 0.5 + Math.random() * 0.35; beams.push({ x: Math.round(shipX), y: 80 }); }
              for (let i = beams.length - 1; i >= 0; i--) {
                const b = beams[i]; b.y -= 64 * dt;
                if (b.y < 9) { beams.splice(i, 1); continue; }
                for (const a of aliens) {
                  if (a.dead || a.boom > 0) continue;
                  const ap = alienPos(a);
                  if (Math.abs(ap.x - b.x) <= 3.5 && Math.abs(ap.y - b.y) <= 2.6) {
                    a.boom = 0.5; hits++; score += a.kind === 'boss' ? 150 : (a.kind === 'mid' ? 80 : 50);
                    beams.splice(i, 1); break;
                  }
                }
              }
              for (const a of aliens) { if (a.boom > 0) { a.boom -= dt; if (a.boom <= 0) { a.boom = 0; a.dead = true; } } }
              if (aliens.every((a) => a.dead)) clearT = 1.1;
            };
            const draw = () => {
              c.fillStyle = '#04060f'; c.fillRect(0, 0, W, H);
              for (const s of stars) {
                const tw = 0.55 + 0.45 * Math.sin(ph * 3 + s.x);
                c.fillStyle = 'rgba(190,215,255,' + (s.b * tw).toFixed(2) + ')';
                c.fillRect(s.x, Math.round(s.y), 1, 1);
              }
              /* 1UP 점수판 */
              c.textAlign = 'left'; c.font = '700 8px monospace';
              c.fillStyle = '#9fd8ff'; c.fillText('1UP', 4, 8);
              c.fillStyle = '#ffffff'; c.fillText(String(score), 4, 16);
              c.textAlign = 'right'; c.fillStyle = '#ffd23e'; c.fillText('WAVE ' + wave, W - 4, 10);
              /* 외계인 편대 */
              for (const a of aliens) {
                if (a.dead) continue;
                const ap = alienPos(a);
                if (a.boom > 0) {
                  const bx = Math.round(ap.x), by = Math.round(ap.y);
                  c.fillStyle = '#ffffff'; c.fillRect(bx - 3, by, 7, 1); c.fillRect(bx, by - 3, 1, 7);
                  c.fillStyle = '#ffb347'; c.fillRect(bx - 2, by - 2, 1, 1); c.fillRect(bx + 2, by - 2, 1, 1); c.fillRect(bx - 2, by + 2, 1, 1); c.fillRect(bx + 2, by + 2, 1, 1);
                  continue;
                }
                if (a.kind === 'boss') drawSpr(SPR.boss, ap.x, ap.y, ((Math.floor(ph * 4) + a.col) % 2) ? PAL.bossA : PAL.bossB);
                else if (a.kind === 'mid') drawSpr(SPR.mid, ap.x, ap.y, PAL.mid);
                else drawSpr(SPR.bug, ap.x, ap.y, PAL.bug);
              }
              /* 빔 */
              for (const b of beams) {
                c.fillStyle = '#bff4ff'; c.fillRect(Math.round(b.x), Math.round(b.y) - 4, 1, 5);
                c.fillStyle = '#ffffff'; c.fillRect(Math.round(b.x), Math.round(b.y) - 4, 1, 2);
              }
              /* 우주선 */
              if (Math.floor(ph * 6) % 2 === 0) { c.fillStyle = '#ff9c3f'; c.fillRect(Math.round(shipX) - 1, 88, 3, 2); }
              drawSpr(SPR.ship, shipX, 84, '#e8f6ff');
              if (clearT > 0) { c.textAlign = 'center'; c.fillStyle = '#ffd23e'; c.font = '700 10px monospace'; c.fillText('WAVE CLEAR!', 64, 56); }
            };
            draw();
            return { kind: 'galaga', cv, c, tex, step, draw, info: () => ({ kind: 'galaga', score, hits, wave, alive: aliens.filter((a) => !a.dead && a.boom <= 0).length, clearT: +Math.max(0, clearT).toFixed(2), ship: [Math.round(shipX), 84], beams: beams.length }) };
          };
          /* ---------- ④ 벽돌깨기(Breakout)풍 자동 플레이 (am63 — 영업팀 모니터) ----------
             · 아래 바가 공을 따라다니며 공을 튕겨 올려 벽돌을 깬다 · 다 깨면 벽돌이 다시 채워진다
             · 128×96 캔버스(다른 모니터처럼 2층일 때만 5fps 로 갱신) — 오락실 팝업의 🧱 벽돌깨기와 짝 ---------- */
          const mkBreakout = () => {
            const { cv, c, tex } = mkTex();
            const BW = 16, BH = 7, COLS = 6, ROWS = 4, OX = 16, OY = 18;
            const PAL = ['#ff6b9d', '#ffb347', '#ffe14d', '#7bff7b', '#5fe0ff', '#c98bff'];
            let bricks = [], ball = { x: 40, y: 70, vx: 46, vy: -52 }, px = 40, pw = 22, tt = 0, cleared = 0, score = 0;
            const fill = () => {
              bricks = [];
              for (let r = 0; r < ROWS; r++) for (let k = 0; k < COLS; k++) bricks.push({ c: k, r, on: 1, col: PAL[(r + k) % PAL.length] });
            };
            fill();
            const step = (dt) => {
              tt += dt;
              const n = 6, h = dt / n;
              for (let i = 0; i < n; i++) {
                ball.x += ball.vx * h; ball.y += ball.vy * h;
                if (ball.x < 3) { ball.x = 3; ball.vx = Math.abs(ball.vx); }
                if (ball.x > 125) { ball.x = 125; ball.vx = -Math.abs(ball.vx); }
                if (ball.y < 3) { ball.y = 3; ball.vy = Math.abs(ball.vy); }
                if (ball.y > 84 && ball.vy > 0) {
                  if (Math.abs(ball.x - px) < pw / 2 + 2) { ball.vy = -Math.abs(ball.vy); ball.vx = Math.max(-70, Math.min(70, ball.vx + (ball.x - px) * 1.1)); }
                  else { ball.x = 64; ball.y = 72; ball.vx = (Math.random() < 0.5 ? -1 : 1) * 44; ball.vy = -52; }
                }
                for (const b of bricks) {
                  if (!b.on) continue;
                  const bx = OX + b.c * BW, by = OY + b.r * BH;
                  if (ball.x > bx - 2 && ball.x < bx + BW + 2 && ball.y > by - 2 && ball.y < by + BH + 2) {
                    b.on = 0; cleared++; score += 10; ball.vy = -ball.vy;
                    if (Math.random() < 0.4) ball.vx = -ball.vx;
                    break;
                  }
                }
                if (px < ball.x) px = Math.min(128 - pw / 2, px + 64 * h); else px = Math.max(pw / 2, px - 64 * h);
              }
              if (bricks.every((b) => !b.on)) { fill(); ball.x = 64; ball.y = 72; ball.vx = 46; ball.vy = -52; }
            };
            const draw = () => {
              c.fillStyle = '#070b1c'; c.fillRect(0, 0, W, H);
              c.fillStyle = 'rgba(120,170,255,.16)'; c.fillRect(0, 12, W, 1);
              for (const b of bricks) {
                if (!b.on) continue;
                const bx = OX + b.c * BW, by = OY + b.r * BH;
                c.fillStyle = b.col; c.fillRect(bx + 1, by + 1, BW - 2, BH - 2);
                c.fillStyle = 'rgba(255,255,255,.5)'; c.fillRect(bx + 1, by + 1, BW - 2, 1);
              }
              c.fillStyle = '#7be8ff'; c.fillRect(Math.round(px - pw / 2), 86, pw, 4);
              c.fillStyle = '#ffffff'; c.fillRect(Math.round(ball.x) - 2, Math.round(ball.y) - 2, 4, 4);
              c.fillStyle = '#9fd8ff'; c.textAlign = 'left'; c.font = '700 8px monospace'; c.fillText('1UP ' + score, 4, 10);
            };
            draw();
            return { kind: 'breakout', cv, c, tex, step, draw, info: () => ({ kind: 'breakout', score, cleared, left: bricks.filter((b) => b.on).length, ball: [Math.round(ball.x), Math.round(ball.y)], paddle: Math.round(px) }) };
          };
          /* ---------- ⑤ 레트로 점프(Jump)풍 자동 질주 (am63 — 기획팀 모니터) ----------
             · 작은 사슴이 사슴이 장애물을 자동으로 뛰어넘으며 오른쪽에서 왼쪽으로 흐르는 화면 · 별은 보너스
             · 128×96 캔버스 — 오락실 팝업의 🦘 레트로 점프와 짝 ---------- */
          const mkJump = () => {
            const { cv, c, tex } = mkTex();
            const GY = 82;
            let x = 22, y = GY, vy = 0, onG = true, obstacles = [], stars = [], tt = 0, speed = 42, score = 0, spawnT = 0.5, starT = 1.0;
            const step = (dt) => {
              tt += dt; score += speed * dt * 0.1;
              spawnT -= dt;
              if (spawnT <= 0) { spawnT = 1.05 + Math.random() * 0.9; obstacles.push({ x: 132, w: 7 + Math.floor(Math.random() * 6), h: 8 + Math.floor(Math.random() * 7) }); }
              starT -= dt;
              if (starT <= 0) { starT = 1.5 + Math.random() * 1.5; stars.push({ x: 136, y: GY - 25 - Math.random() * 10 }); }
              for (let i = obstacles.length - 1; i >= 0; i--) { obstacles[i].x -= speed * dt; if (obstacles[i].x < -14) obstacles.splice(i, 1); }
              for (let i = stars.length - 1; i >= 0; i--) { stars[i].x -= speed * dt; if (stars[i].x < -10) stars.splice(i, 1); }
              const near = obstacles.find((o) => o.x - x > 7 && o.x - x < 22);
              if (onG && near) { vy = -82; onG = false; }
              if (!onG) { vy += 210 * dt; y += vy * dt; if (y >= GY) { y = GY; vy = 0; onG = true; } }
              for (let i = stars.length - 1; i >= 0; i--) { const s = stars[i]; if (Math.abs(s.x - x) < 6 && Math.abs(s.y - (y - 9)) < 8) { stars.splice(i, 1); score += 50; } }
              const hit = obstacles.find((o) => Math.abs(o.x - x) < (o.w + 5) / 2 && y > GY - o.h + 1);
              if (hit) { vy = -82; onG = false; }   // 데모: 부딪히면 한 번 더 점프해 넘긴다
            };
            const draw = () => {
              c.fillStyle = '#081026'; c.fillRect(0, 0, W, H);
              c.fillStyle = 'rgba(190,215,255,.5)'; for (let i = 0; i < 9; i++) c.fillRect((i * 29 + 11) % W, 8 + (i * 17) % 34, 1, 1);
              c.fillStyle = '#ffd98a'; c.beginPath(); c.arc(104, 20, 7, 0, Math.PI * 2); c.fill();
              c.fillStyle = '#2b53f0'; c.fillRect(0, GY, W, 2);
              c.fillStyle = 'rgba(90,130,255,.25)'; c.fillRect(0, GY + 4, W, 1);
              for (const o of obstacles) { c.fillStyle = '#ff5d6c'; c.fillRect(Math.round(o.x), GY - o.h, o.w, o.h); c.fillStyle = 'rgba(255,255,255,.45)'; c.fillRect(Math.round(o.x), GY - o.h, o.w, 1); }
              for (const s of stars) { c.fillStyle = '#ffe14d'; c.fillRect(Math.round(s.x) - 1, Math.round(s.y) - 3, 3, 1); c.fillRect(Math.round(s.x) - 3, Math.round(s.y) - 1, 7, 1); c.fillRect(Math.round(s.x) - 1, Math.round(s.y + 1), 3, 2); }
              const yy = Math.round(y);
              c.fillStyle = '#b9895a'; c.fillRect(x - 4, yy - 6, 2, 6); c.fillRect(x + 2, yy - 6, 2, 6);
              c.fillStyle = '#ffe8c8'; c.fillRect(x - 4, yy - 13, 8, 8);
              c.fillStyle = '#ff9c3f'; c.fillRect(x - 3, yy - 13, 6, 2);
              c.fillStyle = '#ffe8c8'; c.fillRect(x + 1, yy - 17, 5, 5); c.fillRect(x - 1, yy - 20, 1, 3); c.fillRect(x + 3, yy - 20, 1, 3);
              c.fillStyle = '#1b2a6b'; c.fillRect(x + 3, yy - 16, 1, 1);
              c.fillStyle = '#9fd8ff'; c.textAlign = 'left'; c.font = '700 8px monospace'; c.fillText('1UP ' + Math.floor(score), 4, 10);
            };
            draw();
            return { kind: 'jump', cv, c, tex, step, draw, info: () => ({ kind: 'jump', score: Math.floor(score), obstacles: obstacles.length, stars: stars.length, critter: [x, Math.round(y)], onGround: onG }) };
          };
          return { pacman: mkPacman, tetris: mkTetris, galaga: mkGalaga, breakout: mkBreakout, jump: mkJump, mole: mkMole };
        })();
        world.atticOfficeMonitors = [];
        /* 직원용 책상 세트 3개 (동쪽 통창 쪽 · am46 #2: 벽에서 살짝 띄워 20.7 → 19.1 — 의자·검열 동선이 자연스럽게)
           am50 #11 — 윤승 님 "이 책상 오른쪽으로 90도 돌려줘" (IMG_7028 보라 동그라미 · 왼쪽 영업팀 책상):
           opt.rotY 로 책상 그룹 방향을 정한다(기본 Math.PI/2 = 모니터가 -x·의자가 +x). 영업팀 책상은 rotY 0
           (= π/2 에서 −90° 시계 방향) → 모니터가 가벽 쪽 -z, 의자가 남쪽 +z, 화면이 남쪽(사용자 카메라)을 향한다.
           am51 #8 — 윤승 님 IMG_7031 "여기도 의자좀만 이동 / 벽이랑 겹쳐서 잘 안 보여서":
             세 책상이 가벽·오른쪽(동쪽 통창) 벽과 겹치지 않고 한눈에 보이도록 자리를 다시 잡았다.
             · 영업팀(pacman, rotY 0): 가벽에서 1.4m 더 남쪽으로 · 서쪽(12.5 → 10.6, 5.1 → 6.5) — 의자 (10.6, 7.65)
             · 기획팀(tetris, rotY π/2): 오른쪽 벽에서 떼어 서쪽으로 (16.4 → 14.6, 6.9 → 7.6) — 의자 (15.75, 7.6)
             · 개발팀(galaga, rotY 0 · am51 #1 신규): 오른쪽에 나란히 (18.8, 7.2) — 모니터 남쪽(+z) · 의자 (18.8, 8.35)
             세 책상은 x 9.1~20.3 사이에 1m 이상 간격으로 떨어져 서로 겹치지 않는다. */
        const _mkStaffDesk = (dx, dz, label, gk, opt) => {
          const rotY = (opt && typeof opt.rotY === 'number') ? opt.rotY : Math.PI / 2;
          const faceX = Math.sin(rotY), faceZ = Math.cos(rotY);   // 모니터 화면이 바라보는 방향(월드) · 의자는 그 방향에 선다
          const alongX = Math.abs(faceZ) > 0.5;                   // 책상 가로축(2.9m)이 x 방향인지(z 방향인지)
          const g = new THREE.Group(); g.position.set(dx, 0, dz); g.rotation.y = rotY;
          const topMat = new THREE.MeshStandardMaterial({ color: 0xb9895a, roughness: 0.6 });
          const legMat = aTrimMat;
          const dtop = new THREE.Mesh(new THREE.BoxGeometry(2.9, 0.1, 1.24), topMat); dtop.position.y = 0.95; g.add(dtop);
          for (const lx of [-1.3, 1.3]) for (const lz of [-0.48, 0.48]) { const lg = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.9, 0.09), legMat); lg.position.set(lx, 0.46, lz); g.add(lg); }
          /* 모니터 + 켜진 화면 (am46 — 픽셀 게임 캔버스 텍스처 · 4:3 화면 비율에 맞춰 모니터를 살짝 키움) */
          /* am47 — 윤승 님 "직원 책상 모니터 살짝만 더 앞으로": 모니터·화면·받침을 책상 앞쪽(방 쪽, 로컬 -z)으로 0.15 더 내밀어
             지나가며 팩맨·테트리스 화면을 더 잘 보게 (책상 앞 끝 -0.62 안쪽이라 책상·의자와 겹치지 않는다) */
          const mon = new THREE.Mesh(new THREE.BoxGeometry(1.4, 1.04, 0.07), new THREE.MeshStandardMaterial({ color: 0x10141c, roughness: 0.4 })); mon.position.set(0, 1.62, -0.47); g.add(mon);
          const game = _MON_GAMES[gk]();
          const scr = new THREE.Mesh(new THREE.PlaneGeometry(1.24, 0.93), new THREE.MeshBasicMaterial({ map: game.tex, toneMapped: false, fog: false })); scr.position.set(0, 1.62, -0.433); g.add(scr);
          world.atticOfficeMonitors.push({ kind: gk, game, deskX: dx, deskZ: dz, scr, mon, label, frames: 0, rotY, faceX, faceZ });   // am63 — mon·label 추가(모니터 톡 → 그 모니터 게임 팝업)
          const stand = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.2, 0.3, 12), new THREE.MeshStandardMaterial({ color: 0x10141c })); stand.position.set(0, 1.08, -0.49); g.add(stand);
          const kb = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.035, 0.22), new THREE.MeshStandardMaterial({ color: 0x252b36, roughness: 0.6 })); kb.position.set(0, 1.01, 0.14); g.add(kb);
          const mouse = new THREE.Mesh(new THREE.SphereGeometry(0.06, 10, 8), new THREE.MeshStandardMaterial({ color: 0x252b36, roughness: 0.6 })); mouse.scale.set(1, 0.5, 1.4); mouse.position.set(0.55, 1.02, 0.2); g.add(mouse);
          /* 머그 + 서류철 + 작은 스탠드 */
          const mg = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.06, 0.12, 14), new THREE.MeshStandardMaterial({ color: 0xf7efe2, roughness: 0.5 })); mg.position.set(-0.95, 1.06, 0.16); g.add(mg);
          for (let i = 0; i < 3; i++) { const fl = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.05, 0.44), new THREE.MeshStandardMaterial({ color: [0x6f93c4, 0xe0cfa8, 0xc98b8b][i], roughness: 0.85 })); fl.position.set(1.0, 1.03 + i * 0.05, 0.1 - i * 0.02); fl.rotation.y = 0.15 * i; g.add(fl); }
          const dlBase = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, 0.03, 12), legMat); dlBase.position.set(-1.15, 1.02, -0.3); g.add(dlBase);
          const dlPole = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.34, 6), legMat); dlPole.position.set(-1.15, 1.2, -0.3); g.add(dlPole);
          const dlShade = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.16, 12), new THREE.MeshStandardMaterial({ color: 0xfff0c8, emissive: 0xffc66e, emissiveIntensity: 1.2 })); dlShade.position.set(-1.15, 1.42, -0.26); dlShade.rotation.x = 0.3; g.add(dlShade);
          /* 직원 의자 */
          const ch = new THREE.Group(); ch.position.set(0, 0, 1.15);
          const seat = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.1, 0.72), new THREE.MeshStandardMaterial({ color: 0x3d4f74, roughness: 0.85 })); seat.position.y = 0.56; ch.add(seat);
          const back = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.72, 0.1), new THREE.MeshStandardMaterial({ color: 0x2e3a52, roughness: 0.8 })); back.position.set(0, 1.05, 0.32); ch.add(back);
          const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.42, 8), legMat); pole.position.y = 0.3; ch.add(pole);
          for (let i = 0; i < 5; i++) { const a2 = (i / 5) * Math.PI * 2; const sp = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.05, 0.08), legMat); sp.position.set(Math.cos(a2) * 0.22, 0.06, Math.sin(a2) * 0.22); sp.rotation.y = -a2; ch.add(sp); }
          g.add(ch);
          attic.add(g);
          /* am50 #11 — 회전된 책상에 맞춘 충돌·조향 정보: 가로/세로 반폭 교체(hw/hd), 의자 위치·모니터 정면 방향(faceX/faceZ) */
          world.atticOfficeDecor.desks.push({
            x: dx, z: dz, hw: alongX ? 1.5 : 0.68, hd: alongX ? 0.68 : 1.5,
            chairX: dx + faceX * 1.15, chairZ: dz + faceZ * 1.15,
            rotY, faceX, faceZ, label, monitor: gk,
          });
          return g;
        };
        /* am49 — 윤승 님 IMG_7024 "직원책상은 이렇게": 동쪽 벽 옆(19.1) → 사무실 중앙/오른쪽 앞 오픈 공간 2곳(보라색 네모 2곳)으로 이동.
           am50 #11 — 왼쪽(영업팀·pacman) 책상만 오른쪽으로 90도 회전(rotY 0) · 기획팀(tetris) 책상은 기존 방향(rotY π/2) 유지
           am51 #8 — 세 책상 배치 조정(가벽·동쪽 벽에서 떼어 겹치지 않게) · am51 #1 — 갤러그 모니터 3번째 책상(개발팀) 추가 */
        /* am52 #3 — 윤승 님 IMG_7040 "책상 둘이 형태서로 바꿔주고 각도" / "책상 세개 다 놀이방쪽으로 좀더 당겨줘":
           · 1번(영업팀 pacman) ↔ 2번(기획팀 tetris) 방향·형태 교환:
               pacman = 세로형(rotY π/2 · 모니터 +x·의자 오른쪽) · tetris = 가로형(rotY 0 · 모니터 남쪽·의자 앞)
           · 세 책상 모두 놀이방(가벽 z=0) 쪽으로 1.6m 당김: 6.5→4.9 · 7.6→6.0 · 7.2→5.6
             (pacman 은 의자가 오른쪽(+x)으로 오므로 10.6→10.2 로 살짝 왼쪽에 두어
              의자(11.35,4.9)와 tetris 책상 왼쪽 끝(13.1) 사이 1.25m 통로 확보 · 의자·모니터·충돌 박스는 _mkStaffDesk 가 자동 계산) */
        /* am53 #11 — 윤승 님 IMG_7091 "여기책상두개를 / 앞으로좀만 이동 / 오른쪽책상두개":
           오른쪽 두 책상(기획팀 tetris · 개발팀 galaga)만 놀이방 가벽(-z) 쪽으로 앞으로 당겨
           왼쪽 영업팀(pacman z=4.9)과 한 줄로 깔끔하게 정렬한다. (6.0 → 4.9 · 5.6 → 4.9 · 의자·모니터·충돌박스 자동 갱신)
           · 가벽(z=0, hd 0.3)과 책상 앞면(z=4.22) 사이 3.9m 통로 유지 · 책상끼리 x 간격 그대로 */
        /* 🕹️ am63 → am64 — 세 모니터 화면을 실제로 플레이하는 3종 오락실 게임과 일치시킨다(윤승 님 "이 모니터마다 게임이 좀 달랐으면 좋겠어"):
           영업팀 = 🐹 두더지 잡기(am92 — 팩맨 → 두더지 잡기 · 윤승 님 "팩맨 자리 → 두더지 잡기") · 기획팀 = 🦘 레트로 점프 · 개발팀 = 🚀 갤러그(기존 화면 그대로).
           (기존 팩맨·테트리스·벽돌깨기 화면 생성기는 _MON_GAMES 에 그대로 남겨 둔다) */
        _mkStaffDesk(10.2, 4.9, '영업팀', 'mole');
        _mkStaffDesk(14.6, 4.9, '기획팀', 'jump', { rotY: 0 });
        _mkStaffDesk(18.8, 4.9, '개발팀', 'galaga', { rotY: 0 });
        /* ---- 💿 am51 #14 → am56 → 🏰 am100 #14 → 🏰 am101 #26 — DAYDREAM 앨범 성: 3안 · 아치 궁전 (전부 '실물 DAYDREAM 앨범 박스'로 건축)
           윤승 님 "아니 앨범성 디자인 진짜 앨범으로 다 만들어야지":
           · 아치 궁전 실루엣 그대로: 가운데 금빛 아치 정문 + 양옆 쌍둥이 원뿔 첨탑(하늘빛 깃발) + 성곽 치형(배틀먼트)
           · 성벽 · 중앙 몸체 · 양옆 기둥 · 쌍둥이 탑 · 흉벽(치형) 블록까지 전부 실제 DAYDREAM 앨범 박스!
             - 앨범 박스 비율 그대로: 앞/뒷면 800×560 (폭:높이 = 1 : 0.70) · 두께 142/800 = 0.1775×폭 → 벽은 앨범을 앞뒤로 층층이 쌓아 두께를 채운다
             - 실제 텍스처: assets/daydream_box/{day,dream}_{front,back,spine_l,spine_r,top}.webp (DAY·DREAM 두 판을 번갈아 쌓음)
             - 윗면은 top 스트립(1600×142)을 repeat.x 0.5 로 잘라 실제 비율(800:142)에 맞춤
           · 성능: 상자 하나하나를 Mesh 로 만들지 않고 InstancedMesh 2개(day·dream)로 인스턴스 렌더 — 텍스처 10장 · 삼각형 ~7천 · 추가 draw call 극소
           · 위치·충돌 박스·결제 클릭 반경 그대로 (ALBS 1.85 → 폭 7.4m × 높이 ~4.6m) */
        {
          world.atticAlbumCastle = null;
          try {
            const ALBS = 1.85, ALBX = 4.0, ALBZ = 19.25;
            const P_BLUE = 0xB9D5F0, P_BLUE2 = 0xA2C6E8, P_IVORY = 0xF4EDDC;
            /* 🏰 am102 #7 — 윤승 님 "아앨범성 지붕 이상한데" → "그냥 앨범을 쌓아서 피라미드 형태로 쌓아서 자연스럽게":
               am101 #26 의 원뿔 지붕(ConeGeometry + roofTex)은 원뿔 UV 가 꼭지점으로 모이며 앨범 사진이 찌그러져 보였다.
               원뿔을 걷어내고 **실물 DAYDREAM 앨범 박스를 4단(4→3→2→1권) 계단식 피라미드**로 쌓는다.
               (비율 왜곡 0 — 같은 InstancedMesh(day/dream)에 인스턴스만 추가 · 새 지오메트리/재질/텍스처 0)
               꼭대기엔 작은 금빛 구슬 + 하늘색 깃발 유지. */
            const ivoryMat = new THREE.MeshStandardMaterial({ color: P_IVORY, roughness: 0.66 });
            const goldMat = new THREE.MeshStandardMaterial({ color: 0xE8CC8C, roughness: 0.38, metalness: 0.45, emissive: 0x3a2c10, emissiveIntensity: 0.25 });
            const winMat = new THREE.MeshBasicMaterial({ color: 0xFFE2A0, toneMapped: false });
            const gateMat = new THREE.MeshBasicMaterial({ color: 0xFFDF9A, toneMapped: false, transparent: true, opacity: 0.95 });
            const flagMat = new THREE.MeshStandardMaterial({ color: 0xBFD9F2, roughness: 0.85, side: THREE.DoubleSide });

            const acg = new THREE.Group(); acg.name = 'atticAlbumCastle';
            acg.position.set(ALBX, 0, ALBZ); acg.rotation.y = Math.PI; acg.scale.setScalar(ALBS);
            const addM = (geo, mat, x, y, z, ry) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); if (ry) m.rotation.y = ry; acg.add(m); return m; };
            const G_BOX = new THREE.BoxGeometry(1, 1, 1);
            const box = (mat, x, y, z, w, h, d, ry) => { const m = addM(G_BOX, mat, x, y, z, ry); m.scale.set(w, h, d); return m; };

            /* ── 실물 앨범 박스 인스턴스 목록 (DAY · DREAM 두 판) ── */
            const INST = { day: [], dream: [] };
            const addInst = (ver, x, y, z, w, h, d) => INST[ver === 'dream' ? 'dream' : 'day'].push({ x, y, z, w, h, d });
            const ALB_H = 0.70, ALB_D = 0.1775;      // 앞면 800×560 · 두께 142/800
            /* 🏰 am102 #7 보완 — 윤승 님 "앨범성에 몇개는 크기가 너무 작아서 안맞는데":
               모든 앨범 박스를 **단일 표준 크기 BW × BW*0.70 × BW*0.1775 (= 0.40 × 0.28 × 0.071)** 로 100% 통일.
               (예전 0.20 짜리 작은 치형·작은 앨범을 없애고, 깊이도 실제 두께의 정수배로만 쌓는다 → 층 두께 dz = d0 로 일정) */
            const ALB_T = 0.40 * ALB_D;              // 0.071 — 앨범 한 권 두께 (BW 0.40 × 0.1775)
            const brickBlock = (x, y, zc, w, depth, seed) => {
              const d0 = w * ALB_D;
              const n = Math.max(1, Math.round(depth / d0));
              for (let i = 0; i < n; i++) {
                addInst((((i + (seed || 0)) % 2) + 2) % 2 ? 'dream' : 'day', x, y, zc - (n * d0) / 2 + d0 * (i + 0.5), w, w * ALB_H, d0);
              }
            };

            const baseY = 0.08, R = 0.28, BW = 0.40;   // 한 줄 높이 0.28 (앨범 폭 0.40 × 0.70)
            /* ── 받침 플린스 (아이보리 + 금테) ── */
            box(ivoryMat, 0, 0.04, 0, 4.16, 0.08, 0.94);
            box(goldMat, 0, 0.086, 0, 4.18, 0.016, 0.96);
            /* ── 쌍둥이 탑 (앨범 박스 4줄 × 2권, 엇갈림 쌓기 · 깊이 11층) ── */
            const TWX = 1.32, TDEP = 11 * ALB_T;      // 0.781 — 정확히 앨범 11권 두께(0.071×11)
            const THN = baseY + R * 4;                 // 1.20 — 탑 꼭대기(앨범 4줄)
            for (const side of [-1, 1]) {
              const tx = side * TWX;
              for (let r = 0; r < 4; r++) {
                const y = baseY + R * 0.5 + r * R;
                const xs = (r % 2 === 0) ? [-0.20, 0.20] : [-0.17, 0.23];
                xs.forEach((dx2, j) => brickBlock(tx + dx2, y, 0, BW, TDEP, r + j * 3));
              }
              /* 탑 상단 턱(아이보리 코니스) */
              box(ivoryMat, tx, THN + 0.035, 0, 0.90, 0.06, 0.84);
              /* 🏰 am102 #7 — 앨범 박스 계단식 피라미드 지붕(4단: 4→3→2→1권 · 단마다 깊이도 11→9→7→5층으로 줄어 사방이 계단)
                 · 한 단 높이 = 앨범 높이 0.28 (폭 0.40 × 0.70) · 깊이 = 층수 × 실제 앨범 두께 0.071 (왜곡 0)
                 · 지붕 아래 치형(merlon)은 지붕과 겹쳐서 제거 — 피라미드 + 금빛 구슬 + 하늘색 깃발이 탑의 왕관 */
              /* 🏰 am104 #65 — 지붕이 코니스(윗면 THN+0.065) 위에 정확히 얹히게 y 보정: 첫 단 중심 = 코니스 윗면 + 0.14(앨범 반높이) */
              const PYR = [
                { n: 4, layers: 11, y: THN + 0.205 },
                { n: 3, layers: 9,  y: THN + 0.485 },
                { n: 2, layers: 7,  y: THN + 0.765 },
                { n: 1, layers: 5,  y: THN + 1.045 },
              ];
              PYR.forEach((tier, ti) => {
                const pitch = 0.41, y = tier.y;
                const dep = tier.layers * ALB_T;
                for (let i = 0; i < tier.n; i++) {
                  const dx3 = (i - (tier.n - 1) / 2) * pitch;
                  brickBlock(tx + dx3, y, 0, BW, dep, ti + i);
                }
              });
              const PY_TOP = PYR[3].y + 0.14;
              /* 꼭대기 꼭지 앨범 위 금빛 구슬 + 깃대 + 하늘색 깃발 */
              addM(new THREE.SphereGeometry(0.062, 10, 8), goldMat, tx, PY_TOP + 0.062, 0);
              addM(new THREE.CylinderGeometry(0.011, 0.011, 0.30, 6), goldMat, tx, PY_TOP + 0.20, 0);
              const fShape = new THREE.Shape(); fShape.moveTo(0, 0.12); fShape.lineTo(0.24, 0.06); fShape.lineTo(0, 0); fShape.closePath();
              const fl = addM(new THREE.ShapeGeometry(fShape), flagMat, tx + 0.008, PY_TOP + 0.235, 0); fl.scale.x = side;
              /* 따뜻한 아치 창문 1개 (앞면 앨범 커버 위에 작게) */
              box(winMat, tx, 0.62, TDEP / 2 + 0.006, 0.115, 0.20, 0.01);
              addM(new THREE.CircleGeometry(0.058, 12), winMat, tx, 0.72, TDEP / 2 + 0.012);
            }
            /* ── 중앙 성벽: 아치 양옆 기둥(앨범 2줄) + 아치 위 성벽(앨범 1줄) ── */
            for (const side of [-1, 1]) {
              for (let r = 0; r < 2; r++) brickBlock(side * 0.615, baseY + R * 0.5 + r * R, 0, BW, 10 * ALB_T, r + (side > 0 ? 1 : 0));
            }
            for (const bx2 of [-0.42, 0, 0.42]) brickBlock(bx2, baseY + R * 2.5, 0, BW, 10 * ALB_T, Math.round(bx2 * 10));
            box(ivoryMat, 0, 0.925, 0, 1.84, 0.06, 0.80);                      // 🏰 am104 #65 — 상단 턱 깊이 0.80 (80*ALB_T=5.68 오타로 앞으로 튀어나와 중앙을 가리던 것 수정)
            /* 치형(흉벽) — 작은 앨범(0.20) 대신 **표준 앨범(BW 0.40)** 을 앞뒤로 5권씩 세워 2개의 성곽 이(merlon) */
            for (const mx of [-0.44, 0.44]) {
              brickBlock(mx, 0.955 + R * 0.5, 0, BW, 5 * ALB_T, Math.round(mx * 10));
            }
            /* ── 금빛 아치 정문: 반원 아치 헤더 + 양쪽 문틀 + 따스하게 빛나는 문 안쪽 ── */
            const arch = addM(new THREE.TorusGeometry(0.30, 0.055, 8, 20, Math.PI), goldMat, 0, 0.58, 0.40);
            arch.scale.set(1, 1.08, 0.6);
            box(goldMat, -0.36, 0.30, 0.40, 0.115, 0.56, 0.06);
            box(goldMat, 0.36, 0.30, 0.40, 0.115, 0.56, 0.06);
            box(ivoryMat, 0, 0.045, 0.42, 0.86, 0.07, 0.12);
            const gate = addM(new THREE.PlaneGeometry(0.52, 0.58), gateMat, 0, 0.37, 0.398);
            gate.material = gateMat;
            /* ── 좌우 낮은 날개 성벽(앨범 2줄) + 치형 ── */
            for (const side of [-1, 1]) {
              for (let r = 0; r < 2; r++) brickBlock(side * 1.86, baseY + R * 0.5 + r * R, 0, BW, 10 * ALB_T, r + (side > 0 ? 2 : 0));
              box(ivoryMat, side * 1.86, 0.665, 0, 0.46, 0.05, 10 * ALB_T + 0.07);
              /* 날개 성벽 치형 — 표준 앨범 1권 폭(BW)을 앞뒤로 4권씩 세운 성곽 이 1개 */
              brickBlock(side * 1.86, 0.69 + R * 0.5, 0, BW, 4 * ALB_T, 1);
            }

            /* ── InstancedMesh 2개(DAY · DREAM)로 전부 렌더 ── */
            const TLD = new THREE.TextureLoader();
            const loadTex = (name, rep) => {
              const t = TLD.load('./assets/daydream_box/' + name + '.webp', (tt) => { tt.colorSpace = THREE.SRGBColorSpace; tt.needsUpdate = true; });
              t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
              if (rep) { t.wrapS = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.offset.set(rep[2] || 0, rep[3] || 0); }
              return t;
            };
            const albumMat = (map) => new THREE.MeshStandardMaterial({ map, roughness: 0.52, metalness: 0.05, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 0.16 });
            const albumMats = (ver) => [
              albumMat(loadTex(ver + '_spine_r')), albumMat(loadTex(ver + '_spine_l')),
              albumMat(loadTex(ver + '_top', [0.5, 1, 0.25, 0])), albumMat(loadTex(ver + '_top', [0.5, 1, 0.25, 0])),
              albumMat(loadTex(ver + '_front')), albumMat(loadTex(ver + '_back')),
            ];
            const unitGeo = new THREE.BoxGeometry(1, 1, 1);
            const _m4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3();
            let instTotal = 0;
            for (const ver of ['day', 'dream']) {
              const arr = INST[ver]; if (!arr.length) continue;
              const im = new THREE.InstancedMesh(unitGeo, albumMats(ver), arr.length);
              im.name = 'albumCastle_' + ver;
              for (let i = 0; i < arr.length; i++) {
                const o = arr[i]; _p.set(o.x, o.y, o.z); _s.set(o.w, o.h, o.d);
                _m4.compose(_p, _q, _s); im.setMatrixAt(i, _m4);
              }
              im.instanceMatrix.needsUpdate = true;
              im.frustumCulled = false;
              acg.add(im); instTotal += arr.length;
            }
            acg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
            attic.add(acg);
            const topLocal = THN + 1.70;                             // 깃대 끝(×1.85 ≈ 5.4m)
            world.atticAlbumCastle = {
              group: acg, x: ALBX, z: ALBZ,
              hw: 2.08 * ALBS, hd: 0.45 * ALBS, topY: 2.22 * ALBS, radius: 2.0 * ALBS, scale: ALBS,
              layers: 20, bridgeCrenels: 7, flags: 2, style: 'palace3', albums: instTotal,
            };
            try { acg.userData.castleInfo = { style: 'palace3', roof: 'album-pyramid', roofTiers: 4, roofCone: false, albums: instTotal, dayInstances: INST.day.length, dreamInstances: INST.dream.length, meshes: acg.children.length, width: 4.16 * ALBS, topY: topLocal * ALBS, scale: ALBS, crenels: 7 }; } catch (e) {}
          } catch (e) { world.atticAlbumCastle = null; }
        }
        /* am46 #1 — 2층(state.inAttic)일 때만 5fps 로 게임 화면 갱신 (다른 곳에선 완전 정지 = 부하 0) */
        world._monAcc = 0; world._monSteps = 0;
        world.atticOfficeMonitorTick = (dt) => {
          const list = world.atticOfficeMonitors || []; if (!list.length) return;
          world._monAcc = (world._monAcc || 0) + dt;
          if (world._monAcc < 0.2) return;
          world._monAcc = 0;
          world._monSteps = (world._monSteps || 0) + 1;
          for (const m of list) {
            try { m.game.step(0.2); m.game.draw(); m.game.tex.needsUpdate = true; m.frames++; } catch (e) {}
          }
        };
        world.atticOfficeMonitorState = () => (world.atticOfficeMonitors || []).map((m) => Object.assign({ deskX: m.deskX, deskZ: m.deskZ, frames: m.frames, canvas: [m.game.cv.width, m.game.cv.height] }, m.game.info ? m.game.info() : {}));
        /* 대표님 책상 위 미니 스탠드 */
        {
          const lB = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 0.03, 12), aTrimMat); lB.position.set(DESK_X - 1.55, 1.025, DESK_Z - 0.36); attic.add(lB);
          const lP = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.3, 6), aTrimMat); lP.position.set(DESK_X - 1.55, 1.18, DESK_Z - 0.36); attic.add(lP);
          const lS = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.14, 12), new THREE.MeshStandardMaterial({ color: 0xfff0c8, emissive: 0xffc66e, emissiveIntensity: 1.2 })); lS.position.set(DESK_X - 1.52, 1.36, DESK_Z - 0.32); lS.rotation.x = 0.35; attic.add(lS);
        }
      }

      /* ---- am41 — 윤승 님 "esn 사무실에 액자는 다 빼줘 그냥": ESN 사무실 영역의 사진 액자 전부 제거
         (공식 인스타 액자 · 한음이 사진 액자 4개(흰 액자 포함) · 서쪽 벽 elv_01 모두 없다) — 자리는 아래 벽면 소품으로
         채운다(동그란 벽시계 · 미니 화이트보드 · 코르크 게시판 · 미니 선반/화분 · 트로피). world.atticOfficeFrames 는 빈 배열 유지 */
      world.atticOfficeFrames = [];
      world.atticOfficeFramesEnabled = false;   // am41 — 사무실 사진 액자 없음 (검증용)
      world.atticInstaFrame = null; world.atticInstaPic = null;
      /* am41 — ESN 사무실 벽면 리얼 회사 소품 (사진 액자 아님) */
      {
        const _wallTex = (w, h, draw) => _textTex(w, h, draw);
        /* ① 동그란 벽시계 — 서쪽 벽, 간판 오른쪽 (z=2.6) */
        {
          /* am42 — 윤승 님 "시계 좀 더 키워주고 시계는 지금 시간이랑 맞춰서 움직일 수 있게": 1.5배 크게 + 실제 시각(시·분·초침) */
          const ck = new THREE.Group(); ck.position.set(-AW / 2 + 0.12, 7.4, 2.7); ck.rotation.y = Math.PI / 2;
          const rim = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 1.18, 0.16, 36), aTrimMat); rim.rotation.x = Math.PI / 2; ck.add(rim);
          const faceTex = _wallTex(512, 512, (c, w, h) => {
            c.fillStyle = '#fff8e8'; c.beginPath(); c.arc(256, 256, 236, 0, Math.PI * 2); c.fill();
            c.strokeStyle = '#6e4526'; c.lineWidth = 14; c.stroke();
            for (let i = 0; i < 60; i++) {
              const a2 = (i / 60) * Math.PI * 2, big = i % 5 === 0;
              const r0 = big ? (i % 15 === 0 ? 168 : 186) : 204;
              c.strokeStyle = big ? '#5a3a20' : '#9a7a5a'; c.lineWidth = big ? (i % 15 === 0 ? 14 : 9) : 3;
              c.beginPath(); c.moveTo(256 + Math.cos(a2) * r0, 256 + Math.sin(a2) * r0); c.lineTo(256 + Math.cos(a2) * 222, 256 + Math.sin(a2) * 222); c.stroke();
            }
            /* 숫자 12·3·6·9 */
            c.fillStyle = '#4a2f1c'; c.font = '900 54px ' + KFONT; c.textAlign = 'center'; c.textBaseline = 'middle';
            [[12, 0, -142], [3, 142, 0], [6, 0, 142], [9, -142, 0]].forEach(([n, nx, ny]) => c.fillText(String(n), 256 + nx, 256 + ny));
          });
          const face = new THREE.Mesh(new THREE.CircleGeometry(1.05, 36), new THREE.MeshBasicMaterial({ map: faceTex, toneMapped: false })); face.position.z = 0.085; ck.add(face);
          const hMat = new THREE.MeshBasicMaterial({ color: 0x3a2415, toneMapped: false });
          const mkHand = (len, wd, colMat, z) => {
            const pv = new THREE.Group(); pv.position.z = z;
            const m = new THREE.Mesh(new THREE.BoxGeometry(wd, len, 0.02), colMat); m.position.y = len / 2 - 0.05; pv.add(m);
            const cap = new THREE.Mesh(new THREE.CylinderGeometry(wd * 0.75, wd * 0.75, 0.03, 12), colMat); cap.rotation.x = Math.PI / 2; pv.add(cap);
            ck.add(pv); return pv;
          };
          const hourHand = mkHand(0.56, 0.075, hMat, 0.10);
          const minHand = mkHand(0.80, 0.055, hMat, 0.115);
          const secHand = mkHand(0.88, 0.026, new THREE.MeshBasicMaterial({ color: 0xc22f45, toneMapped: false }), 0.13);
          world.atticClock = { group: ck, hourHand, minHand, secHand, face, size: 2.36 };
          attic.add(ck);
        }
        /* ② 미니 화이트보드 — 남쪽 벽 (안내판 오른쪽 · x=-2.0) */
        {
          /* am42 — 윤승 님 "이달의 목표 좀 더 키워주고": 화이트보드 확대(3.0×1.9 → 4.4×2.8) + 고해상도 텍스처 */
          const wb = new THREE.Group(); wb.position.set(-2.2, 5.5, AD / 2 - 0.08); wb.rotation.y = Math.PI;
          const board = new THREE.Mesh(new THREE.BoxGeometry(4.4, 2.8, 0.08), new THREE.MeshStandardMaterial({ color: 0xd9dde3, roughness: 0.5, metalness: 0.2 })); wb.add(board);
          const wbTex = _wallTex(768, 488, (c, w, h) => {
            c.fillStyle = '#f7f9fb'; c.fillRect(0, 0, w, h);
            c.strokeStyle = '#9aa4b0'; c.lineWidth = 10; c.strokeRect(5, 5, w - 10, h - 10);
            c.fillStyle = '#c22f45'; c.font = '900 56px ' + KFONT; c.fillText('이달의 목표', 30, 76);
            /* am42 — 윤승 님 "칼퇴성공 없애고 · 장한음은 정년퇴직" → am43 — "이달의 목표 시정 예정 없애줘": 최종 3줄 */
            c.fillStyle = '#1f3b6e'; c.font = '800 50px ' + KFONT; c.fillText('· 윤성모 이사 퇴사', 34, 164);
            c.fillText('· 장한음 정년퇴직', 34, 240);
            c.fillText('· 보리차 완판! 🍵', 34, 316);
            c.fillStyle = '#7b8794'; c.font = '700 34px ' + KFONT; c.fillText('오늘도 화이팅~', 34, 444);
          });
          const face = new THREE.Mesh(new THREE.PlaneGeometry(4.16, 2.6), new THREE.MeshBasicMaterial({ map: wbTex, toneMapped: false })); face.position.z = 0.045; wb.add(face);
          const tray = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.1, 0.24), new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.7 })); tray.position.set(0, -1.47, 0.08); wb.add(tray);
          attic.add(wb);
        }
        /* ③ 코르크 게시판(메모지 몇 장) — 남쪽 벽 (명패 왼쪽 · x=5.2) */
        {
          const cb2 = new THREE.Group(); cb2.position.set(5.4, 5.2, AD / 2 - 0.08); cb2.rotation.y = Math.PI;
          const cork = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.7, 0.07), new THREE.MeshStandardMaterial({ color: 0xb98a55, roughness: 0.95 })); cb2.add(cork);
          const frame = new THREE.Mesh(new THREE.BoxGeometry(2.76, 1.86, 0.05), aTrimMat); frame.position.z = -0.01; cb2.add(frame);
          const noteCols = [0xfff2a8, 0xffc9d6, 0xcde9ff, 0xd8f5d0, 0xffe0b0];
          [[-0.75, 0.35, 0.25, -0.08], [-0.15, 0.42, -0.12, 0.06], [0.5, 0.3, 0.14, 0.05], [0.82, -0.3, -0.06, -0.1], [-0.5, -0.36, 0.08, 0.04], [0.05, -0.4, -0.2, -0.04]].forEach(([nx, ny, rz, ry], i) => {
            const note = new THREE.Mesh(new THREE.PlaneGeometry(0.46, 0.46), new THREE.MeshStandardMaterial({ color: noteCols[i % noteCols.length], roughness: 0.9, side: THREE.DoubleSide }));
            note.position.set(nx, ny, 0.05); note.rotation.set(0, ry, rz); cb2.add(note);
            const pin = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 6), new THREE.MeshBasicMaterial({ color: [0xd94a4a, 0x4a8ad9, 0x49b06a][i % 3] })); pin.position.set(nx, ny + 0.16, 0.07); cb2.add(pin);
          });
          attic.add(cb2);
        }
        /* ④ 작은 벽 선반 + 미니 화분 2개 — 남쪽 벽 (오른쪽 · x=13.0) */
        {
          const sh = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.12, 0.6), aTrimMat); sh.position.set(14.6, 4.9, AD / 2 - 0.34); attic.add(sh);
          for (const [bx, col] of [[13.7, 0xd6a35a], [15.3, 0xf2c6d4]]) {
            const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.17, 0.34, 14), new THREE.MeshStandardMaterial({ color: col, roughness: 0.8 })); pot.position.set(bx, 5.13, AD / 2 - 0.34); attic.add(pot);
            const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.3, 12, 10), new THREE.MeshStandardMaterial({ color: 0x4f8a53, roughness: 0.9 })); leaf.position.set(bx, 5.46, AD / 2 - 0.34); leaf.scale.set(1, 0.9, 1); attic.add(leaf);
          }
          /* 작은 트로피 */
          const tr = new THREE.Group(); tr.position.set(14.65, 4.96, AD / 2 - 0.34);
          const trBase = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.12, 0.34), aTrimMat); trBase.position.y = 0.06; tr.add(trBase);
          const trStem = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.22, 10), aGold); trStem.position.y = 0.24; tr.add(trStem);
          const trCup = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.08, 0.34, 14, 1, true), aGold); trCup.position.y = 0.5; tr.add(trCup);
          attic.add(tr);
        }
      }

      /* ===================== am58 — ♨️ 편백나무 미니 찜질방 코너 (오른쪽 북쪽 포켓·안쪽 더 깊게 · 천장 8.6m · 계란 직선 동선) =====================
         윤승 님 요청(am58): "찜질방 좀더 넓여줘" · "오른쪽이랑 안쪽으로 더 넓혀줘" · "천장도 더 넓히고" · "계란집으러 갈때 베개에 부딪혀서 직선이동이어랴워" · "편백매트 충돌삭제"
         · 입구(개구부): 서쪽 벽 x=-26 의 남쪽 절반 z 13.8~19.4(폭 5.6m) · 높이 5.2m 그대로 → ESN 로고(z 4.5~12.7)와 겹치지 않는다.
         · 안쪽 확장부: x -45~-26(깊이 19m) × z 5.0~19.8(폭 14.8m) × 천장 8.6m — 입구 북쪽 벽 뒤(z 5.0~13.8)의 넓은 숨은 포켓까지 확장.
         · jG(로컬) 좌표: 로컬 +x = 월드 +z(남쪽) · 로컬 +z = 월드 −x(서쪽 깊이) · 로컬 x = 월드 z − cz · 로컬 z = wallX − 월드 x.
           개구부 로컬 x = openZ0-cz(+1.4) ~ openZ1-cz(+7.0) · 가운데 +4.2.
         · am58 #4 — 맥반석 계란·식혜 트레이를 입구 중심(로컬 x=OP_CX) 바로 앞 뒤벽으로 옮겨 입구→트레이 직선 동선에 평상·베개·콜라이더가 없게 한다.
         · am58 #1 — 천장(jCeil)은 방 면적(JW×JD)에만 정확히 맞추고 서쪽 벽 밖으로 내밀지 않는다(ESN 앞 가로 나무 띠 제거). */
      if (JJIM_ENABLED && JJ) {
        const JW = JJ.w, JD = JJ.d, CEIL = JJ.ceilY;
        const OP_X0 = JJ.openZ0 - JJ.cz;          // 개구부 북쪽 끝 (로컬 x) = +1.4
        const OP_X1 = JJ.openZ1 - JJ.cz;          // 개구부 남쪽 끝 (로컬 x) = +7.0
        const OP_CX = (OP_X0 + OP_X1) / 2;        // 개구부 가운데 = +4.2
        const jG = new THREE.Group(); jG.name = 'atticJjimRoom'; jG.position.set(JJ.wallX, 0, JJ.cz); jG.rotation.y = -Math.PI / 2;
        attic.add(jG);
        world.atticJjim = { room: JJ, group: jG, mats: [], tray: null, towel: null, bench: null };

        /* am57 #4 — 찜질방 안 모든 글씨를 게임 UI 와 같은 Galmuri11 픽셀 폰트로 통일.
           폰트가 비동기로 늦게 도착할 수 있으니 document.fonts 로드 후 다시 그린다(태양이 집 팻말과 같은 방식). */
        const JJFONT = '"Galmuri11", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif';
        world.atticJjimSigns = [];
        world.atticJjimFont = 'Galmuri11';
        const _jjTextTex = (w, h, draw) => {
          const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
          const c = cv.getContext('2d');
          const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
          const redraw = () => { try { c.clearRect(0, 0, w, h); draw(c, w, h); tex.needsUpdate = true; } catch (e) {} };
          draw(c, w, h);
          world.atticJjimSigns.push({ tex, redraw, font: 'Galmuri11' });
          try {
            if (document.fonts) {
              document.fonts.load('700 64px "Galmuri11"', '편백 미니 찜질방 80℃ 맥반석 계란 식혜 양머리 수건').then(redraw).catch(() => {});
              document.fonts.ready.then(redraw).catch(() => {});
            }
          } catch (e) {}
          try { setTimeout(redraw, 1200); setTimeout(redraw, 3500); } catch (e) {}
          return tex;
        };

        /* 편백(밝은 우드) 세로 슬랫 벽 텍스처 */
        const hinokiWallTex = (rw, rh) => {
          const cv = document.createElement('canvas'); cv.width = 256; cv.height = 256;
          const g = cv.getContext('2d');
          g.fillStyle = '#efd4a6'; g.fillRect(0, 0, 256, 256);
          for (let x = 0; x < 256; x += 16) {
            g.fillStyle = (x / 16) % 2 ? '#e6c590' : '#f2dab0';
            g.fillRect(x, 0, 16, 256);
            g.fillStyle = 'rgba(150,105,58,0.42)'; g.fillRect(x, 0, 2, 256);
            g.fillStyle = 'rgba(255,240,210,0.5)'; g.fillRect(x + 2, 0, 2, 256);
          }
          const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
          t.repeat.set(Math.max(1, Math.round(rw / 3.2)), Math.max(1, Math.round(rh / 5.4)));
          return t;
        };
        const mkHinokiWall = (w, h) => new THREE.MeshStandardMaterial({ map: hinokiWallTex(w, h), roughness: 0.86, emissive: 0x4a3014, emissiveIntensity: 0.34 });
        const jTrimMat = new THREE.MeshStandardMaterial({ color: 0xc99a62, roughness: 0.78, emissive: 0x3a2410, emissiveIntensity: 0.25 });
        const jDarkTrim = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.8 });

        /* 확장부 바닥 · 천장(8.6m) · 편백 벽 3면
           am58 #1·#3 — 천장은 방 면적(JW×JD)에만 꼭 맞게: 서쪽 벽(x=-26) 밖으로 0.2m 삐져나와 ESN 로고 앞을 가로지르던 나무 띠 제거.
           입구 쪽 가장자리만 0.08m 안쪽(로컬 z=0.08)에서 시작해 서쪽 벽 헤더 평면과 겹치지 않는다(방 안에서는 eN/eS/eH 가 위까지 올라와 틈 0). */
        const CEIL_TOP = CEIL + 0.24;
        const jFloor = new THREE.Mesh(new THREE.BoxGeometry(JW, 0.25, JD), aFloorMat); jFloor.position.set(0, -0.12, JD / 2); jFloor.receiveShadow = true; jG.add(jFloor);
        const jCeilD = JD - 0.08;
        const jCeil = new THREE.Mesh(new THREE.BoxGeometry(JW, 0.24, jCeilD), new THREE.MeshStandardMaterial({ color: 0xd9b47c, roughness: 0.85, emissive: 0x4a3014, emissiveIntensity: 0.3 }));
        jCeil.name = 'jjimCeil';
        jCeil.position.set(0, CEIL + 0.12, 0.08 + jCeilD / 2); jG.add(jCeil);
        for (const bz of [2.6, 5.2, 7.8, 10.4, 13.0, 15.6, 18.2, 20.8, 23.4, 26.0]) {
          const beam = new THREE.Mesh(new THREE.BoxGeometry(JW, 0.22, 0.26), jTrimMat); beam.position.set(0, CEIL - 0.11, bz); jG.add(beam);
        }
        const jWallBack = new THREE.Mesh(new THREE.PlaneGeometry(JW, CEIL), mkHinokiWall(JW, CEIL)); jWallBack.position.set(0, CEIL / 2, JD); jWallBack.rotation.y = Math.PI; jG.add(jWallBack);
        const jWallL = new THREE.Mesh(new THREE.PlaneGeometry(JD, CEIL), mkHinokiWall(JD, CEIL)); jWallL.position.set(-JW / 2, CEIL / 2, JD / 2); jWallL.rotation.y = Math.PI / 2; jG.add(jWallL);
        const jWallR = new THREE.Mesh(new THREE.PlaneGeometry(JD, CEIL), mkHinokiWall(JD, CEIL)); jWallR.position.set(JW / 2, CEIL / 2, JD / 2); jWallR.rotation.y = -Math.PI / 2; jG.add(jWallR);

        /* 입구 쪽 안벽(로컬 z=0 면 · 방 안쪽을 바라본다 = 기본 +z 면): 입구 북쪽 벽 뒤(숨은 포켓의 동쪽 벽) · 남쪽 모서리 · 문 위 안쪽 헤더 */
        {
          const eN = new THREE.Mesh(new THREE.PlaneGeometry(OP_X0 + JW / 2, CEIL_TOP), mkHinokiWall(OP_X0 + JW / 2, CEIL_TOP));
          eN.position.set((-JW / 2 + OP_X0) / 2, CEIL_TOP / 2, -0.03); jG.add(eN);
          const eS = new THREE.Mesh(new THREE.PlaneGeometry(JW / 2 - OP_X1, CEIL_TOP), mkHinokiWall(JW / 2 - OP_X1, CEIL_TOP));
          eS.position.set((OP_X1 + JW / 2) / 2, CEIL_TOP / 2, -0.03); jG.add(eS);
          const eH = new THREE.Mesh(new THREE.PlaneGeometry(JJ.openW, CEIL_TOP - JJ.openH), mkHinokiWall(JJ.openW, CEIL_TOP - JJ.openH));
          eH.position.set(OP_CX, (JJ.openH + CEIL_TOP) / 2, -0.03); jG.add(eH);
        }

        /* 개구부 기둥 2개 + 상인방 몰딩 (높이 5.2m 로 올린 넓은 입구) */
        for (const px of [OP_X0 - 0.21, OP_X1 + 0.21]) {
          const post = new THREE.Mesh(new THREE.BoxGeometry(0.42, JJ.openH + 0.16, 0.56), jTrimMat); post.position.set(px, (JJ.openH + 0.16) / 2, 0.04); jG.add(post);
        }
        const lintel = new THREE.Mesh(new THREE.BoxGeometry(JJ.openW + 0.84, 0.26, 0.56), jTrimMat); lintel.position.set(OP_CX, JJ.openH + 0.09, 0.04); jG.add(lintel);
        /* 개구부 위 입간판 — '♨ 편백 미니 찜질방' (서쪽 벽 · 사무실 쪽을 바라본다 · Galmuri11) */
        {
          const jSignTex = _jjTextTex(768, 192, (c) => {
            c.fillStyle = '#7a4a22'; c.fillRect(0, 0, 768, 192);
            c.strokeStyle = '#f6dba4'; c.lineWidth = 9; c.strokeRect(7, 7, 754, 178);
            c.fillStyle = '#fff0cf'; c.font = '700 74px ' + JJFONT; c.textAlign = 'center'; c.textBaseline = 'middle';
            c.fillText('♨ 편백 미니 찜질방', 384, 100);
          });
          const jSign = new THREE.Mesh(new THREE.PlaneGeometry(3.9, 0.975), new THREE.MeshBasicMaterial({ map: jSignTex, toneMapped: false }));
          jSign.name = 'jjimEntranceSign';
          jSign.position.set(OP_CX, JJ.openH + 1.08, -0.10); jSign.rotation.y = Math.PI; jG.add(jSign);
          world.atticJjimEntranceSign = jSign;
        }

        /* 편백나무 바닥 구역 (밝은 우드 플랭크) */
        const plankCv = document.createElement('canvas'); plankCv.width = 256; plankCv.height = 256;
        {
          const g = plankCv.getContext('2d');
          g.fillStyle = '#e7c390'; g.fillRect(0, 0, 256, 256);
          for (let y = 0; y < 256; y += 32) {
            g.fillStyle = (y / 32) % 2 ? '#dfb77f' : '#edd0a0'; g.fillRect(0, y, 256, 32);
            g.fillStyle = 'rgba(140,95,50,0.45)'; g.fillRect(0, y, 256, 2);
            g.fillStyle = 'rgba(120,80,40,0.25)';
            for (let k = 0; k < 3; k++) g.fillRect(((y * 37 + k * 97) % 250), y + 4, 2, 26);
            g.fillStyle = 'rgba(255,245,220,0.35)'; g.fillRect(0, y + 2, 256, 1);
          }
        }
        const plankTex = new THREE.CanvasTexture(plankCv); plankTex.colorSpace = THREE.SRGBColorSpace; plankTex.wrapS = plankTex.wrapT = THREE.RepeatWrapping;
        plankTex.repeat.set(JW / 3.4, JD / 3.4);
        const jFloorArea = new THREE.Mesh(new THREE.BoxGeometry(JW - 0.5, 0.04, JD - 0.5), new THREE.MeshStandardMaterial({ map: plankTex, roughness: 0.78, emissive: 0x4a3014, emissiveIntensity: 0.26 }));
        jFloorArea.position.set(0, 0.02, JD / 2); jFloorArea.receiveShadow = true; jG.add(jFloorArea);

        /* 은은한 따뜻한 조명 — 높아진 천장(8.6m)에 긴 줄로 내려오는 발광 종이등 6개 (넓어진 방 전체에 고루) */
        const lampMat = new THREE.MeshBasicMaterial({ color: 0xffe7bd, toneMapped: false });
        world.atticJjimLamps = [];
        for (const [lx, lz, ly] of [[-5.2, 2.6, 6.3], [-5.2, 8.6, 6.2], [-5.2, 14.6, 6.3], [1.8, 4.6, 6.4], [1.8, 11.6, 6.3], [4.2, 16.0, 6.5], [0.0, 21.8, 6.4], [4.4, 24.6, 6.4], [-4.4, 24.4, 6.3]]) {
          const cord = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, CEIL - ly, 6), jDarkTrim); cord.position.set(lx, (CEIL + ly) / 2, lz); jG.add(cord);
          const lantern = new THREE.Mesh(new THREE.SphereGeometry(0.34, 14, 10), lampMat); lantern.scale.set(1, 1.15, 1); lantern.position.set(lx, ly, lz); jG.add(lantern);
          const glMat = new THREE.SpriteMaterial({ map: glowTex, color: 0xffc47a, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false });
          const gl = new THREE.Sprite(glMat); gl.scale.set(3.0, 3.0, 1); gl.position.set(lx, ly, lz); jG.add(gl);
          world.atticJjimLamps.push({ glMat, phase: lx + lz });
        }

        /* ---- 편백 평상(낮은 나무 플랫폼) + 눕는 매트 4개 + 목베개 — 넓어진 북쪽 포켓에 여유롭게 (am58: 입구 직선 동선을 비킨 오른쪽) ---- */
        const PLAT_CX = JJ.plat.lx0 + 3.8, PLAT_CZ = 8.6;   // 로컬 x(폭) -2.4 · 로컬 z(깊이) 8.6 → lx -6.2~1.4 · lz 6.75~10.45 (월드 z 6.2~13.8 · x -32.75~-36.45)
        /* ♨ am104 #63 — 두꺼운 나무 평상(단상) 제거: 편백 매트를 바닥에 얇게 바로 밀착 (밟고 지나다닐 수 있게 충돌 없음) */
        world.atticJjimMats = world.atticJjim.mats;
        const MAT_COLS = [0xbfe3c9, 0xf8d0bc, 0xd8c6ee, 0xf3e6c4];
        for (let i = 0; i < 4; i++) {
          const mx = PLAT_CX - 2.85 + i * 1.9;          // 로컬 폭(x) 방향으로 나란히 4장
          const mg = new THREE.Group(); mg.position.set(mx, 0, PLAT_CZ); mg.name = 'jjimMat' + i;
          const matMat = new THREE.MeshStandardMaterial({ color: MAT_COLS[i], roughness: 0.94, emissive: 0x2a1a0a, emissiveIntensity: 0.22 });
          const mat = new THREE.Mesh(new THREE.BoxGeometry(1.86, 0.09, 2.72), matMat); mat.position.y = 0.095; mg.add(mat);
          const matEdge = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.03, 2.76), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.95 })); matEdge.position.y = 0.05; mg.add(matEdge);
          const pil = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.64, 14), new THREE.MeshStandardMaterial({ color: 0xfff7e6, roughness: 0.95, emissive: 0x2a1a0a, emissiveIntensity: 0.2 }));
          pil.rotation.z = Math.PI / 2; pil.position.set(0, 0.27, -1.02); mg.add(pil);
          if (i === 1 || i === 3) {
            const tw = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.1, 0.24), new THREE.MeshStandardMaterial({ color: 0xfbf5ea, roughness: 0.95 })); tw.position.set(0.62, 0.19, -0.86); tw.rotation.y = 0.2; mg.add(tw);
          }
          mg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; o.userData.jjimMatIdx = i; } });
          jG.add(mg);
          /* 월드 좌표: 로컬 +z(깊이)=월드 −x · 로컬 +x=월드 +z · 머리(베개) 쪽은 로컬 −z=월드 +x(입구 쪽) */
          world.atticJjim.mats.push({ idx: i, group: mg, x: JJ.wallX - PLAT_CZ, z: JJ.cz + mx, localX: mx, localZ: PLAT_CZ, lie: { y: 0.17, tilt: 0.10, xOff: -0.18, zOff: 0, yaw: JJ.matYaw }, top: 0.14, color: MAT_COLS[i] });
        }

        /* ---- am73 → am74 — 윤승 님 "방향을 돌려 줘. 90도?": 서쪽 연장 평상(매트 4·5)을 90도 회전 ----
           · am73에서는 기존 4장과 같은 방향(긴 변 = x · 목베개 = +x 입구쪽)이었으나,
             이제 기존 평상 서쪽(x −36.45)에 맞대되 긴 변(x 2.72)을 z(북↔남)로 돌리고 북벽 라인(z 6.2) 옆에 붙인다.
           · 서쪽 연장 평상: 로컬 x −6.2~−3.3 (= 월드 z 6.2~9.1) × 로컬 z 10.45~14.55 (= 월드 x −40.55~−36.45) — x폭 4.1 · z깊이 2.9 · 윗면 0.28 · 재질 기존과 동일
           · 매트 2장은 x 방향으로 나란히(테두리 간격 0.14 · 중심 간격 2.04): 매트 4 연하늘 (x −37.48, z 7.65) · 매트 5 연핑크 (x −39.52, z 7.65)
           · 매트 그룹을 로컬 Y +90° 회전 → 목베개(머리)가 로컬 −x = 월드 −z(북쪽 벽 쪽) · 발은 +z(방 가운데 · 양동이 쪽)
           · 눕기(yaw)도 90° 돌린 매트에 맞춤: yaw 0 = 머리 −z(북쪽) · zOff +0.18 만큼 발 쪽으로 (기존 매트 0~3 값은 그대로)
           · 양동이(lx 2.2·lz 11.0) · 입구→계란 트레이 직선 동선(lx 4.2) · 뒤쪽 벤치(lz 17.7~) · 북쪽 포켓 벤치 모두와 겹치지 않는다(최소 ≥0.5m) */
        const WING_LX0 = -6.2, WING_LX1 = -3.3, WING_LZ0 = 10.45, WING_LZ1 = 14.55;
        const WING_W = WING_LX1 - WING_LX0, WING_D = WING_LZ1 - WING_LZ0;
        const WING_CX = (WING_LX0 + WING_LX1) / 2, WING_CZ = (WING_LZ0 + WING_LZ1) / 2;
        {
          /* ♨ am104 #63 — 서쪽 연장 평상(단상)도 제거: 매트 2장 바닥 밀착 */
          JJ.plats = [];
        }
        const MAT_COLS2 = [0xbcd9ee, 0xf4c8d6];   // am73 — 연하늘 · 연핑크 (기존 민트·피치·라벤더·크림과 같은 파스텔 톤)
        for (let k = 0; k < 2; k++) {
          const i = 4 + k;
          const mz = WING_CZ + (k === 0 ? -1.02 : 1.02);   // 로컬 깊이(z = 월드 x) 방향으로 나란히: 매트 4가 기존 평상 쪽(동쪽) · 테두리 간격 0.14
          const mg = new THREE.Group(); mg.position.set(WING_CX, 0, mz); mg.rotation.y = Math.PI / 2; mg.name = 'jjimMat' + i;
          const matMat = new THREE.MeshStandardMaterial({ color: MAT_COLS2[k], roughness: 0.94, emissive: 0x2a1a0a, emissiveIntensity: 0.22 });
          const mat = new THREE.Mesh(new THREE.BoxGeometry(1.86, 0.09, 2.72), matMat); mat.position.y = 0.095; mg.add(mat);
          const matEdge = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.03, 2.76), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.95 })); matEdge.position.y = 0.05; mg.add(matEdge);
          const pil = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.64, 14), new THREE.MeshStandardMaterial({ color: 0xfff7e6, roughness: 0.95, emissive: 0x2a1a0a, emissiveIntensity: 0.2 }));
          pil.rotation.z = Math.PI / 2; pil.position.set(0, 0.27, -1.02); mg.add(pil);
          if (k === 1) {
            const tw = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.1, 0.24), new THREE.MeshStandardMaterial({ color: 0xfbf5ea, roughness: 0.95 })); tw.position.set(0.62, 0.19, -0.86); tw.rotation.y = 0.2; mg.add(tw);
          }
          mg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; o.userData.jjimMatIdx = i; } });
          jG.add(mg);
          /* 월드 좌표: x = wallX − lz(깊이) · z = cz + lx(폭) — 그룹을 +90° 돌려 머리(베개)가 로컬 −x = 월드 −z(북쪽 벽 쪽) · 발은 +z(방 가운데) */
          world.atticJjim.mats.push({ idx: i, group: mg, x: JJ.wallX - mz, z: JJ.cz + WING_CX, localX: WING_CX, localZ: mz, lie: { y: 0.17, tilt: 0.10, xOff: 0, zOff: 0.18, yaw: 0 }, top: 0.14, color: MAT_COLS2[k] });
        }

        /* ---- 뒤쪽(서쪽) 벽 앞 낮은 나무 벤치 (로컬 x -1.9 · 폭 6.4) + 수건 더미 + 편백 향 그릇 ---- */
        const jBench = new THREE.Group(); jBench.position.set(-6.5, 0, 16.9); jBench.rotation.y = Math.PI / 2; jBench.name = 'jjimBench';   // ♨ am104 #19 — 확장부 남쪽 벽 쪽(월드 x -43.4 · z 5.9)으로 이동(불가마 문 안 가리게)
        {
          const bSeat = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.14, 1.15), new THREE.MeshStandardMaterial({ color: 0xd9b177, roughness: 0.72, emissive: 0x4a3014, emissiveIntensity: 0.22 })); bSeat.position.y = 0.55; jBench.add(bSeat);
          for (const lx of [-2.95, 2.95]) for (const lz of [-0.45, 0.45]) { const lg = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.5, 0.14), jTrimMat); lg.position.set(lx, 0.25, lz); jBench.add(lg); }
          const bShelf = new THREE.Mesh(new THREE.BoxGeometry(6.0, 0.08, 0.9), jTrimMat); bShelf.position.set(0, 0.2, 0); jBench.add(bShelf);
          const towelMat = new THREE.MeshStandardMaterial({ color: 0xfdf8ee, roughness: 0.96, emissive: 0x2a2218, emissiveIntensity: 0.18 });
          for (let k = 0; k < 3; k++) { const tw = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.12, 0.44), towelMat); tw.position.set(-2.45, 0.68 + k * 0.12, 0.05); tw.rotation.y = k * 0.12 - 0.1; jBench.add(tw); }
          /* 편백 향 그릇 + 나무 국자 */
          const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.24, 0.2, 16, 1, true), new THREE.MeshStandardMaterial({ color: 0xc99a62, roughness: 0.7, side: THREE.DoubleSide })); bowl.position.set(0.2, 0.72, 0.02); jBench.add(bowl);
          const bowlBot = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.03, 16), new THREE.MeshStandardMaterial({ color: 0xb9884f, roughness: 0.8 })); bowlBot.position.set(0.2, 0.63, 0.02); jBench.add(bowlBot);
          for (let k = 0; k < 4; k++) { const chip = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.05, 0.26), new THREE.MeshStandardMaterial({ color: 0xf2dab0, roughness: 0.8 })); chip.position.set(0.14 + k * 0.05, 0.8 + (k % 2) * 0.03, 0.02); chip.rotation.y = k * 0.7; jBench.add(chip); }
          /* 작은 무드등(발광) */
          const miniLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 0.3, 12), new THREE.MeshBasicMaterial({ color: 0xffe2ae, toneMapped: false })); miniLamp.position.set(2.25, 0.78, 0.0); jBench.add(miniLamp);
          const mlGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffbe72, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false })); mlGlow.scale.set(1.6, 1.6, 1); mlGlow.position.set(2.25, 0.82, 0.0); jBench.add(mlGlow);
        }
        jBench.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        jG.add(jBench);
        world.atticJjim.bench = jBench;
        /* 벽면 나무 간판 '♨ 편백 80℃ · 맥반석 계란' (뒤벽 · Galmuri11 · 높아진 천장에 맞춰 위로)
           am58 #8 — 글자가 테두리에 바짝 붙어 '란' 이 잘려 보이던 문제: 폰트 크기를 캔버스 폭에 맞춰 자동 축소(좌우 56px 여유). */
        {
          const BACK_SIGN = '♨ 편백 80℃ · 맥반석 계란';
          const bsTex = _jjTextTex(768, 176, (c) => {
            c.fillStyle = '#8a5629'; c.fillRect(0, 0, 768, 176);
            c.strokeStyle = '#f6dba4'; c.lineWidth = 8; c.strokeRect(7, 7, 754, 162);
            c.fillStyle = '#fff0cf'; c.textAlign = 'center'; c.textBaseline = 'middle';
            let fs = 60; c.font = '700 ' + fs + 'px ' + JJFONT;
            const maxW = 768 - 2 * 56;
            while (fs > 24 && c.measureText(BACK_SIGN).width > maxW) { fs -= 2; c.font = '700 ' + fs + 'px ' + JJFONT; }
            const bsw = c.measureText(BACK_SIGN).width;
            try { world.atticJjimBackSignFit = { fs, textW: Math.round(bsw), maxW, font: JJFONT }; } catch (e) {}
            c.fillText(BACK_SIGN, 384, 92);
          });
          const bs = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 1.01), new THREE.MeshBasicMaterial({ map: bsTex, toneMapped: false }));
          bs.name = 'jjimBackSign';
          bs.position.set(0, 4.7, 19.55); jG.add(bs);   // ♨ am104 #19 — 불가마·아이스방 위 벽면(동쪽을 바라봄)
          world.atticJjimBackSign = bs;
        }

        /* 맥반석 계란 & 식혜 트레이 — am58 #4: 입구 중심(로컬 x=OP_CX) 바로 앞 뒤벽으로 옮겨 입구→트레이 직선 동선 확보 */
        const jTray = new THREE.Group(); jTray.position.set(6.2, 0, 16.8); jTray.rotation.y = -Math.PI / 2; jTray.name = 'jjimTray';   // ♨ am104 #19 — 확장부 북쪽 벽 쪽(월드 x -42.8 · z 18.6)으로 이동
        {
          const tTop = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.12, 1.25), new THREE.MeshStandardMaterial({ color: 0xd9b177, roughness: 0.72, emissive: 0x4a3014, emissiveIntensity: 0.22 })); tTop.position.y = 0.52; jTray.add(tTop);
          for (const lx of [-1.1, 1.1]) for (const lz of [-0.48, 0.48]) { const lg = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.5, 0.12), jTrimMat); lg.position.set(lx, 0.25, lz); jTray.add(lg); }
          const tray = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.06, 0.86), new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: 0.6 })); tray.position.y = 0.61; jTray.add(tray);
          const eggPlate = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.38, 0.05, 18), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.6 })); eggPlate.position.set(-0.55, 0.66, 0.02); jTray.add(eggPlate);
          const eggMat = new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: 0.55, emissive: 0x3a2210, emissiveIntensity: 0.35 });
          [[-0.72, 0.72, -0.1], [-0.55, 0.73, -0.14], [-0.38, 0.72, -0.08], [-0.63, 0.75, 0.06], [-0.46, 0.75, 0.08], [-0.55, 0.82, 0], [-0.68, 0.82, 0.04], [-0.44, 0.82, 0.02]].forEach(([ex, ey, ez]) => { const e = new THREE.Mesh(new THREE.SphereGeometry(0.095, 12, 10), eggMat); e.scale.set(1, 1.18, 1); e.position.set(ex, ey, ez); jTray.add(e); });
          const sikhBottle = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.12, 0.46, 14), new THREE.MeshStandardMaterial({ color: 0xf0c060, roughness: 0.25, transparent: true, opacity: 0.92, emissive: 0x5a3a10, emissiveIntensity: 0.3 })); sikhBottle.position.set(0.45, 0.86, -0.12); jTray.add(sikhBottle);
          const sikhCap = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 0.1, 14), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.5 })); sikhCap.position.set(0.45, 1.12, -0.12); jTray.add(sikhCap);
          for (const [cx2, cz2] of [[0.22, 0.22], [0.7, 0.2]]) { const gl2 = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.075, 0.16, 12), new THREE.MeshStandardMaterial({ color: 0xf7e9c8, roughness: 0.3, emissive: 0x4a3010, emissiveIntensity: 0.25 })); gl2.position.set(cx2, 0.72, cz2); jTray.add(gl2); }
          const traySignTex = _jjTextTex(448, 148, (c) => { c.fillStyle = '#fff3d8'; c.fillRect(0, 0, 448, 148); c.strokeStyle = '#8a5a36'; c.lineWidth = 11; c.strokeRect(6, 6, 436, 136); c.fillStyle = '#5a3418'; c.font = '700 42px ' + JJFONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('맥반석 계란 · 식혜', 224, 78); });
          const traySign = new THREE.Mesh(new THREE.PlaneGeometry(1.16, 0.383), new THREE.MeshBasicMaterial({ map: traySignTex, toneMapped: false })); traySign.name = 'jjimTraySign'; traySign.position.set(0, 1.30, 0.55); traySign.rotation.y = Math.PI; jTray.add(traySign);
          const traySignPole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.62, 6), jDarkTrim); traySignPole.position.set(0, 0.98, 0.56); jTray.add(traySignPole);
        }
        jTray.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; o.userData.jjimTray = true; } });
        jG.add(jTray);
        world.atticJjim.tray = { group: jTray, pos: new THREE.Vector3(JJ.wallX - 16.8, AY, JJ.cz + 6.2) };
        world.atticJjimTray = world.atticJjim.tray;

        /* ---- 양머리 수건 바구니 (문 안쪽 남쪽 모서리 — 들어오자마자 수건을 집는다 · am57: 바구니 안에도 롤 수건을 큼직하게) ---- */
        const TOWEL_X = 6.05, TOWEL_Z = 1.25;
        const jTowel = new THREE.Group(); jTowel.position.set(TOWEL_X, 0, TOWEL_Z); jTowel.rotation.y = 0.18; jTowel.name = 'jjimTowel';
        {
          const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.62, 0.5, 16), jTrimMat); ped.position.y = 0.25; jTowel.add(ped);
          const pedTop = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.08, 16), new THREE.MeshStandardMaterial({ color: 0xd9b177, roughness: 0.7 })); pedTop.position.y = 0.54; jTowel.add(pedTop);
          const bas = new THREE.Mesh(new THREE.CylinderGeometry(0.44, 0.36, 0.3, 16, 1, true), new THREE.MeshStandardMaterial({ color: 0xc79a63, roughness: 0.9, side: THREE.DoubleSide })); bas.position.y = 0.74; jTowel.add(bas);
          const basBot = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.03, 16), new THREE.MeshStandardMaterial({ color: 0xb9884f, roughness: 0.9 })); basBot.position.y = 0.60; jTowel.add(basBot);
          const towelMat2 = new THREE.MeshStandardMaterial({ color: 0xfdf8ee, roughness: 0.96, emissive: 0x2a2218, emissiveIntensity: 0.18 });
          for (const [tx2, tz2, ry] of [[-0.14, 0.08, 0.4], [0.16, -0.04, -0.5], [0.02, 0.2, 1.2]]) {
            const roll = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.42, 12), towelMat2); roll.rotation.z = Math.PI / 2; roll.rotation.y = ry; roll.position.set(tx2, 0.86, tz2); jTowel.add(roll);
          }
          const fold1 = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.12, 0.36), towelMat2); fold1.position.set(0.0, 1.02, 0.0); jTowel.add(fold1);
          /* 작은 입간판 '🐑 양머리 수건' (Galmuri11) */
          const tSignTex = _jjTextTex(448, 148, (c) => { c.fillStyle = '#fff3d8'; c.fillRect(0, 0, 448, 148); c.strokeStyle = '#8a5a36'; c.lineWidth = 11; c.strokeRect(6, 6, 436, 136); c.fillStyle = '#5a3418'; c.font = '700 44px ' + JJFONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('양머리 수건', 224, 76); });
          const tSign = new THREE.Mesh(new THREE.PlaneGeometry(1.16, 0.383), new THREE.MeshBasicMaterial({ map: tSignTex, toneMapped: false })); tSign.name = 'jjimTowelSign'; tSign.position.set(0, 1.72, 0.5); tSign.rotation.y = Math.PI; jTowel.add(tSign);
          const tPole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.6, 6), jDarkTrim); tPole.position.set(0, 1.25, 0.52); jTowel.add(tPole);
        }
        jTowel.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; o.userData.jjimTowel = true; } });
        jG.add(jTowel);
        world.atticJjim.towel = { group: jTowel, pos: new THREE.Vector3(JJ.wallX - TOWEL_Z, AY, JJ.cz + TOWEL_X) };
        world.atticJjimTowel = world.atticJjim.towel;

        /* ---- am58 — 넓어진 북쪽 포켓의 북벽(z=5.0)을 따라 놓은 낮은 편백 벤치 + 접은 수건 + 무드등 ---- */
        const jAlcove = new THREE.Group(); jAlcove.position.set(-6.85, 0, 4.0); jAlcove.name = 'jjimAlcoveBench';
        {
          const aSeat = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.14, 5.4), new THREE.MeshStandardMaterial({ color: 0xd9b177, roughness: 0.72, emissive: 0x4a3014, emissiveIntensity: 0.22 })); aSeat.position.y = 0.5; jAlcove.add(aSeat);
          for (const lx of [-0.38, 0.38]) for (const lz of [-2.4, 2.4]) { const lg = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.5, 0.13), jTrimMat); lg.position.set(lx, 0.25, lz); jAlcove.add(lg); }
          const aShelf = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.08, 5.0), jTrimMat); aShelf.position.set(0, 0.2, 0); jAlcove.add(aShelf);
          const towelMat3 = new THREE.MeshStandardMaterial({ color: 0xfdf8ee, roughness: 0.96, emissive: 0x2a2218, emissiveIntensity: 0.18 });
          for (const [sx2, sz2, n] of [[0.08, -1.9, 3], [-0.04, 1.5, 2]]) {
            for (let k = 0; k < n; k++) { const tw = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.12, 0.44), towelMat3); tw.position.set(sx2, 0.63 + k * 0.12, sz2); tw.rotation.y = k * 0.1 - 0.08; jAlcove.add(tw); }
          }
          const aLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 0.3, 12), new THREE.MeshBasicMaterial({ color: 0xffe2ae, toneMapped: false })); aLamp.position.set(0.12, 0.72, 2.25); jAlcove.add(aLamp);
          const aGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffbe72, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false })); aGlow.scale.set(1.7, 1.7, 1); aGlow.position.set(0.12, 0.78, 2.25); jAlcove.add(aGlow);
        }
        jAlcove.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        jG.add(jAlcove);

        /* ---- am58 — 평상 남동쪽 모서리 옆 편백 물통 + 국자 (소품 · 직선 동선 z 16.6 에서 1.6m 비켜) ---- */
        {
          const wb = new THREE.Group(); wb.position.set(2.2, 0, 11.0);
          const tub = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.34, 0.44, 18, 1, true), new THREE.MeshStandardMaterial({ color: 0xd9b177, roughness: 0.78, side: THREE.DoubleSide, emissive: 0x4a3014, emissiveIntensity: 0.2 })); tub.position.y = 0.22; wb.add(tub);
          const tubBot = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.05, 18), new THREE.MeshStandardMaterial({ color: 0xb9884f, roughness: 0.85 })); tubBot.position.y = 0.03; wb.add(tubBot);
          const water = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.03, 18), new THREE.MeshStandardMaterial({ color: 0xa8d8e8, roughness: 0.15, transparent: true, opacity: 0.75, emissive: 0x3a6a78, emissiveIntensity: 0.25 })); water.position.y = 0.36; wb.add(water);
          const ladle = new THREE.Group(); ladle.position.set(0.1, 0.4, 0.05); ladle.rotation.set(0, 0.6, 0.9); wb.add(ladle);
          const lHandle = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.62, 8), jTrimMat); lHandle.position.y = 0.28; ladle.add(lHandle);
          const lCup = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.07, 0.1, 12), jTrimMat); lCup.position.y = -0.04; ladle.add(lCup);
          wb.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          jG.add(wb);
        }
      }


        /* ---- 🔥❄️ am104 #19 — 2층 다락방 찜질방 왼쪽 확장(x -53) + 실제로 걸어 들어가는 '황토 불가마' · '아이스방' (문으로만 출입 · 벽 충돌) ----
           · 확장 스트립(월드 x -45.75~-52.75)에 두 방을 나란히: 불가마(z 5.35~11.75) · 아이스방(z 12.55~19.15)
           · 각 방 입구는 동쪽(x=-45.75) 벽 가운데 폭 2.3m · 높이 2.7m — 문틀 밖은 충돌 박스로 막힌다
           · 황토빛(붉은/노을) 열기 파티클 · 하늘빛 냉기/서리 파티클 (Points 1콜씩 · 가벼움) */
        {
          const KILN = { x0: -52.75, x1: -45.75, z0: 5.35, z1: 11.75, doorZ: 8.55, doorW: 2.3, doorH: 2.7, h: 3.15 };
          const ICE = { x0: -52.75, x1: -45.75, z0: 12.55, z1: 19.15, doorZ: 15.95, doorW: 2.3, doorH: 2.7, h: 3.15 };
          const roomsG = new THREE.Group(); roomsG.name = 'atticJjimRoomsG'; attic.add(roomsG);
          const _roomCols = []; world._atticRoomColliders = _roomCols;
          const _particles = [];
          const mkPoints = (n, color, size, additive) => {
            const geo = new THREE.BufferGeometry(); const arr = new Float32Array(n * 3); const seed = new Float32Array(n * 2);
            for (let i = 0; i < n; i++) { arr[i * 3] = Math.random(); arr[i * 3 + 1] = Math.random(); arr[i * 3 + 2] = Math.random(); seed[i * 2] = Math.random() * 6.28; seed[i * 2 + 1] = 0.4 + Math.random() * 0.9; }
            geo.setAttribute('position', new THREE.BufferAttribute(arr, 3));
            const mat = new THREE.PointsMaterial({ color, size, map: glowTex, transparent: true, opacity: additive ? 0.9 : 0.8, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending });
            const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; return { pts, arr, seed, n };
          };
          const mkRoom = (R, kind) => {
            const warm = kind === 'kiln';
            const grp = new THREE.Group(); grp.name = warm ? 'atticKilnRoom' : 'atticIceRoom'; roomsG.add(grp);
            const T = 0.22, cx = (R.x0 + R.x1) / 2, cz = (R.z0 + R.z1) / 2, wx = R.x1 - R.x0, dz = R.z1 - R.z0;
            const wallM = warm
              ? new THREE.MeshStandardMaterial({ color: 0xc07a3e, roughness: 0.92, emissive: 0x8a3f14, emissiveIntensity: 0.55 })
              : new THREE.MeshStandardMaterial({ color: 0xbfe6ff, roughness: 0.35, metalness: 0.05, emissive: 0x3f86ad, emissiveIntensity: 0.55 });
            const wallM2 = warm
              ? new THREE.MeshStandardMaterial({ color: 0xa8642f, roughness: 0.94, emissive: 0x5a2408, emissiveIntensity: 0.42 })
              : new THREE.MeshStandardMaterial({ color: 0x9fd0ee, roughness: 0.3, metalness: 0.08, emissive: 0x2a6488, emissiveIntensity: 0.45 });
            const floorM = warm
              ? new THREE.MeshStandardMaterial({ color: 0xd39a5c, roughness: 0.95, emissive: 0x6a320e, emissiveIntensity: 0.42 })
              : new THREE.MeshStandardMaterial({ color: 0xd8f2ff, roughness: 0.25, metalness: 0.1, emissive: 0x3a7a9c, emissiveIntensity: 0.42 });
            const addBox = (w, h, d, x, y, z, m) => { const me = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m || wallM); me.position.set(x, y, z); me.castShadow = false; me.receiveShadow = false; grp.add(me); return me; };
            addBox(wx, 0.05, dz, cx, 0.075, cz, floorM);                          // 방 바닥 (본 바닥 위 얇게)
            addBox(wx + T, 0.18, dz + T, cx, R.h + 0.09, cz, wallM2);             // 천장
            addBox(T, R.h, dz, R.x0, R.h / 2, cz, wallM);                         // 서쪽 벽
            addBox(wx, R.h, T, cx, R.h / 2, R.z0, wallM);                         // 북쪽 벽
            addBox(wx, R.h, T, cx, R.h / 2, R.z1, wallM);                         // 남쪽 벽
            const d0 = R.doorZ - R.doorW / 2, d1 = R.doorZ + R.doorW / 2;
            addBox(T, R.h, d0 - R.z0, R.x1, R.h / 2, (R.z0 + d0) / 2, wallM);     // 동쪽 벽(문 북쪽 조각)
            addBox(T, R.h, R.z1 - d1, R.x1, R.h / 2, (d1 + R.z1) / 2, wallM);     // 동쪽 벽(문 남쪽 조각)
            addBox(T, R.h - R.doorH, R.doorW, R.x1, (R.doorH + R.h) / 2, R.doorZ, wallM);   // 문 위 헤더
            const trimM = warm ? new THREE.MeshStandardMaterial({ color: 0x7a3f1a, roughness: 0.85, emissive: 0x3a1a08, emissiveIntensity: 0.4 }) : new THREE.MeshStandardMaterial({ color: 0x3f6f92, roughness: 0.45, emissive: 0x163a52, emissiveIntensity: 0.4 });
            for (const zz of [d0, d1]) addBox(0.3, R.doorH + 0.12, 0.16, R.x1 + 0.02, (R.doorH + 0.12) / 2, zz, trimM);
            addBox(0.3, 0.2, R.doorW + 0.3, R.x1 + 0.02, R.doorH + 0.1, R.doorZ, trimM);
            /* 문 위 간판 (동쪽 = 방 안을 향해) */
            const signTxt = warm ? '🔥 황토 불가마' : '❄️ 아이스방';
            const signCv = document.createElement('canvas'); signCv.width = 640; signCv.height = 160;
            const sc2 = signCv.getContext('2d');
            if (sc2) {
              sc2.fillStyle = warm ? '#7a2e12' : '#174a6a'; sc2.fillRect(0, 0, 640, 160);
              sc2.strokeStyle = warm ? '#ffd9a0' : '#d8f4ff'; sc2.lineWidth = 9; sc2.strokeRect(7, 7, 626, 146);
              /* ♨ am106 #21 — 글자 폭을 재서 정확히 가운데 정렬 (이모지 폭 편차 흡수 · 넘치면 자동 축소) */
              sc2.fillStyle = warm ? '#fff0d0' : '#f2fbff'; sc2.textAlign = 'left'; sc2.textBaseline = 'middle';
              let sfs = 66; sc2.font = '700 ' + sfs + 'px "Galmuri11", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif';
              while (sfs > 26 && sc2.measureText(signTxt).width > 640 - 64) { sfs -= 2; sc2.font = '700 ' + sfs + 'px "Galmuri11", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif'; }
              sc2.fillText(signTxt, (640 - sc2.measureText(signTxt).width) / 2, 84);
            }
            const signTex = new THREE.CanvasTexture(signCv); signTex.colorSpace = THREE.SRGBColorSpace; signTex.anisotropy = 4;
            const sign = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 0.55), new THREE.MeshBasicMaterial({ map: signTex, toneMapped: false }));
            sign.position.set(R.x1 + 0.16, R.doorH + 0.62, R.doorZ); sign.rotation.y = Math.PI / 2; grp.add(sign);
            /* 문 앞 은은한 글루 스프라이트 */
            const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: warm ? 0xff8a3a : 0x8fd8ff, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false }));
            gl.scale.set(3.4, 3.4, 1); gl.position.set(R.x1 + 0.2, 1.5, R.doorZ); grp.add(gl);
            /* 방 안 은은한 포인트 라이트 1개씩 (과한 조명 금지) */
            const pl = new THREE.PointLight(warm ? 0xff8a3a : 0x8fd8ff, warm ? 16 : 10, 11, 1.6); pl.position.set(cx, 2.4, R.doorZ); grp.add(pl);
            let pit = null;
            if (warm) {
              /* 황토 아궁이·화덕: 붉은 불씨 + 황토 돌 + 따뜻한 황토 베이스 */
              const clayM = new THREE.MeshStandardMaterial({ color: 0xb5652f, roughness: 0.95, emissive: 0x6a2a0a, emissiveIntensity: 0.55 });
              const emberM = new THREE.MeshBasicMaterial({ color: 0xffa445, toneMapped: false });
              addBox(0.9, 0.42, 3.4, R.x0 + 0.62, 0.30, cz, clayM);                         // 황토 원적(벤치)
              const pitG = new THREE.Group(); pitG.position.set(cx + 0.15, 0.16, R.doorZ); grp.add(pitG);
              const pitBase = new THREE.Mesh(new THREE.CylinderGeometry(0.72, 0.8, 0.16, 16), clayM); pitBase.position.y = 0.08; pitG.add(pitBase);
              const emberC = new THREE.Mesh(new THREE.CylinderGeometry(0.52, 0.56, 0.1, 14), emberM); emberC.position.y = 0.17; pitG.add(emberC);
              for (let i = 0; i < 7; i++) { const a = i * Math.PI * 2 / 7; const st = new THREE.Mesh(new THREE.DodecahedronGeometry(0.16, 0), clayM); st.position.set(Math.cos(a) * 0.66, 0.2, Math.sin(a) * 0.66); pitG.add(st); }
              for (let i = 0; i < 5; i++) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.11, 8, 6), new THREE.MeshBasicMaterial({ color: i % 2 ? 0xffc05a : 0xff7a2a, toneMapped: false })); e.position.set(Math.cos(i * 1.26) * 0.3, 0.26, Math.sin(i * 1.26) * 0.3); pitG.add(e); }
              const dome = new THREE.Mesh(new THREE.SphereGeometry(0.95, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), clayM); dome.position.set(cx + 0.15, 0.0, R.doorZ);
              dome.scale.set(1, 0.6, 1); dome.visible = false; grp.add(dome);
              /* 황토 벽 선반 */
              addBox(0.5, 0.14, 2.2, cx - 0.8, 1.9, R.z0 + 0.2 + 0.25, clayM);
              pit = mkPoints(34, 0xffa64a, 0.16, true); grp.add(pit.pts);
              _particles.push({ p: pit, kind: 'heat', R });
            } else {
              /* 아이스방: 반짝이는 얼음 블록 의자 + 고드름 + 얼음 기둥 */
              const iceM = new THREE.MeshStandardMaterial({ color: 0xa9e0ff, roughness: 0.18, metalness: 0.15, transparent: true, opacity: 0.82, emissive: 0x3a9ac8, emissiveIntensity: 0.5 });
              const iceM2 = new THREE.MeshStandardMaterial({ color: 0xd8f4ff, roughness: 0.12, metalness: 0.1, transparent: true, opacity: 0.7, emissive: 0x5ab4e0, emissiveIntensity: 0.5 });
              addBox(1.7, 0.44, 0.7, cx, 0.3, R.z0 + 0.6, iceM);                             // 얼음 블록 벤치(북벽)
              addBox(0.7, 0.44, 1.7, R.x0 + 0.6, 0.3, cz, iceM);                             // 얼음 블록 벤치(서벽)
              for (const [px2, pz2] of [[R.x0 + 0.7, R.z0 + 0.7], [R.x0 + 0.7, R.z1 - 0.7], [cx, R.z1 - 0.55]]) {
                const pil2 = new THREE.Mesh(new THREE.ConeGeometry(0.3, 1.7, 7), iceM2); pil2.position.set(px2, 0.9, pz2); grp.add(pil2);
              }
              for (let i = 0; i < 8; i++) { const ic = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.42 + (i % 3) * 0.14, 5), iceM2); ic.rotation.x = Math.PI; ic.position.set(R.x0 + 0.7 + (i % 4) * 1.4, R.h - 0.25, i < 4 ? R.doorZ - 1.4 : R.z1 - 0.4); grp.add(ic); }
              const snowM = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, emissive: 0x6aa8cc, emissiveIntensity: 0.35 });
              const mound = new THREE.Mesh(new THREE.SphereGeometry(0.7, 12, 8), snowM); mound.scale.set(1, 0.4, 1); mound.position.set(cx - 0.6, 0.16, R.z1 - 0.7); grp.add(mound);
              pit = mkPoints(30, 0xd8f4ff, 0.13, false); grp.add(pit.pts);
              _particles.push({ p: pit, kind: 'frost', R });
            }
            /* 벽·천장 충돌 박스 (문 개구부는 비워 둔다) */
            _roomCols.push({ type: 'box', x: R.x0 - 0.11, z: cz, hw: 0.16, hd: dz / 2 + 0.12, rot: 0 });
            _roomCols.push({ type: 'box', x: cx, z: R.z0 - 0.11, hw: wx / 2 + 0.12, hd: 0.16, rot: 0 });
            _roomCols.push({ type: 'box', x: cx, z: R.z1 + 0.11, hw: wx / 2 + 0.12, hd: 0.16, rot: 0 });
            _roomCols.push({ type: 'box', x: R.x1 + 0.11, z: (R.z0 + d0) / 2, hw: 0.16, hd: Math.max(0.1, (d0 - R.z0) / 2), rot: 0 });
            _roomCols.push({ type: 'box', x: R.x1 + 0.11, z: (d1 + R.z1) / 2, hw: 0.16, hd: Math.max(0.1, (R.z1 - d1) / 2), rot: 0 });
            if (warm) { _roomCols.push({ type: 'circle', x: cx + 0.15, z: R.doorZ, r: 0.8 }); _roomCols.push({ type: 'box', x: R.x0 + 0.62, z: cz, hw: 0.5, hd: 1.75, rot: 0 }); }
            else { _roomCols.push({ type: 'box', x: cx, z: R.z0 + 0.6, hw: 0.9, hd: 0.42, rot: 0 }); _roomCols.push({ type: 'box', x: R.x0 + 0.6, z: cz, hw: 0.42, hd: 0.9, rot: 0 }); _roomCols.push({ type: 'circle', x: cx - 0.6, z: R.z1 - 0.7, r: 0.6 }); }
            grp.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
            return grp;
          };
          mkRoom(KILN, 'kiln'); mkRoom(ICE, 'ice');
          const zoneAt = (x, z) => {
            if (x <= KILN.x1 + 0.05 && x >= KILN.x0 && z >= KILN.z0 && z <= KILN.z1) return 'kiln';
            if (x <= ICE.x1 + 0.05 && x >= ICE.x0 && z >= ICE.z0 && z <= ICE.z1) return 'ice';
            return null;
          };
          const tick = (dt, t) => {
            for (const it of _particles) {
              const { p, kind, R } = it; const arr = p.arr; const pos = p.pts.geometry.attributes.position;
              for (let i = 0; i < p.n; i++) {
                const w = p.seed[i * 2], sp = p.seed[i * 2 + 1];
                if (kind === 'heat') {
                  let y = (arr[i * 3 + 1] + dt * (0.28 + sp * 0.35)) % 1;
                  arr[i * 3 + 1] = y;
                  const rx = R.x0 + 1.0 + arr[i * 3] * (R.x1 - R.x0 - 1.4);
                  const rz = R.z0 + 0.6 + arr[i * 3 + 2] * (R.z1 - R.z0 - 1.2);
                  pos.setXYZ(i, rx + Math.sin(t * 1.6 + w) * 0.12, 0.35 + y * (R.h - 0.9), rz + Math.cos(t * 1.3 + w) * 0.12);
                } else {
                  let y = (arr[i * 3 + 1] - dt * (0.12 + sp * 0.16) + 1) % 1;
                  arr[i * 3 + 1] = y;
                  const rx = R.x0 + 0.7 + arr[i * 3] * (R.x1 - R.x0 - 1.2);
                  const rz = R.z0 + 0.4 + arr[i * 3 + 2] * (R.z1 - R.z0 - 0.8);
                  pos.setXYZ(i, rx + Math.sin(t * 0.9 + w) * 0.22, 0.25 + y * (R.h - 0.7), rz + Math.cos(t * 0.7 + w) * 0.22);
                }
              }
              pos.needsUpdate = true;
            }
          };
          world.atticJjimRooms = { kiln: KILN, ice: ICE, zoneAt, tick, group: roomsG };
        }

      /* ===================== 뒤쪽(z<0): 포근한 쉼터 (파티션 너머) ===================== */
      const shelterLight = new THREE.PointLight(0xffc98a, 130, 84, 1.35);
      shelterLight.position.set(0.5, 9.8, -9.5); attic.add(shelterLight);
      /* am42 — 쉼터 북쪽(벽·아이템·침대)까지 따뜻한 주황빛으로 고르게 채우는 보조등 */
      const shelterWarm = new THREE.PointLight(0xffa050, 150, 30, 1.3);
      shelterWarm.position.set(0, 12, -14); attic.add(shelterWarm);
      /* am42 — 쉼터 모서리(태양이 코너·침대 코너)까지 따뜻한 호박빛 (어둡게 죽지 않게) */
      const shelterWarmW = new THREE.PointLight(0xff9d4a, 80, 20, 1.3); shelterWarmW.position.set(-19, 8.5, -16); attic.add(shelterWarmW);
      const shelterWarmE = new THREE.PointLight(0xffa050, 80, 20, 1.3); shelterWarmE.position.set(18.5, 8.5, -18.5); attic.add(shelterWarmE);
      world.atticShelterLight = shelterLight;
      /* 쉼터 펜던트 조명 3개 — 높은 천장(들보 14.4m)에서 내려오는 따뜻한 갓 */
      for (const [px, pz] of [[-9.0, -10.0], [0.0, -10.6], [9.0, -10.0]]) {
        const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 4.9, 8), aTrimMat);
        rod.position.set(px, 9.6 + 1.2, pz); attic.add(rod);   // 12m 천장에 맞춘 짧은 줄
        const shadeMat = new THREE.MeshStandardMaterial({ color: 0xffe4b8, emissive: 0xffb765, emissiveIntensity: 0.95, roughness: 0.7, side: THREE.DoubleSide });
        const shade = new THREE.Mesh(new THREE.ConeGeometry(0.72, 0.62, 18, 1, true), shadeMat);
        shade.position.set(px, 9.6 + 0.05, pz); attic.add(shade);
        const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), new THREE.MeshBasicMaterial({ color: 0xfff0c8 }));
        bulb.position.set(px, 9.6, pz); attic.add(bulb);
        const glMat = new THREE.SpriteMaterial({ map: glowTex, color: 0xffc47a, transparent: true, opacity: 0.45, blending: THREE.AdditiveBlending, depthWrite: false });
        const gl = new THREE.Sprite(glMat);
        gl.scale.set(3.2, 3.2, 1); gl.position.set(px, 9.6, pz); attic.add(gl);
        pendShadeMats.push(shadeMat); pendGlowMats.push(glMat);
      }

      /* ---- am39 — 쉼터 중앙 좌식 공간: 낮은 할리갈리 원탁(종·카드) + 마시멜로 방석 ---- */
      const HGX = 0.5, HGZ = -9.4;
      {
        const tg = new THREE.Group(); tg.position.set(HGX, 0, HGZ);
        /* am39 — 채팅 테이블을 넉넉하게: 지름 2.9m → 3.8m (여럿이 둘러앉기 편하게) */
        const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.8, 0.38, 20), aTrimMat); pedestal.position.y = 0.19; tg.add(pedestal);
        const top = new THREE.Mesh(new THREE.CylinderGeometry(1.86, 1.9, 0.13, 40), new THREE.MeshStandardMaterial({ color: 0x9b6a3e, roughness: 0.55 })); top.position.y = 0.41; tg.add(top);
        const felt = new THREE.Mesh(new THREE.CylinderGeometry(1.66, 1.66, 0.02, 40), new THREE.MeshStandardMaterial({ color: 0x2f6b57, roughness: 0.92 })); felt.position.y = 0.48; tg.add(felt);
        /* 할리갈리 종 */
        const bellBase = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.23, 0.04, 18), aTrimMat); bellBase.position.y = 0.495; tg.add(bellBase);
        const bell = new THREE.Mesh(new THREE.SphereGeometry(0.145, 16, 12), aGold); bell.scale.set(1, 0.85, 1); bell.position.y = 0.585; tg.add(bell);
        const bellTop = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.045, 0.09, 10), aGold); bellTop.position.y = 0.72; tg.add(bellTop);
        const bellKnob = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), aGold); bellKnob.position.y = 0.78; tg.add(bellKnob);
        /* am41 — 윤승 님 "할리갈리판 디자인에 카드도 놔줘":
           벨 주변에 과일 그림 알록달록한 카드 — 뽑기 더미(12장) · 펼쳐진 카드 · 주위 카드 4장 (벨은 그대로 가운데) */
        const cardCols = [0xd93a34, 0xf2c53d, 0x8fc86a, 0x5a6fc0];
        const _cardFaceTex = (colHex, n, seed) => {
          const cv = document.createElement('canvas'); cv.width = 128; cv.height = 184;
          const c = cv.getContext('2d');
          c.fillStyle = '#fffdf6'; c.fillRect(0, 0, 128, 184);
          c.strokeStyle = '#e6dcc4'; c.lineWidth = 6; c.strokeRect(3, 3, 122, 178);
          const col = '#' + colHex.toString(16).padStart(6, '0');
          const R = mulberry32(300 + seed * 17);
          for (let i = 0; i < n; i++) {
            const fx = 32 + (i % 2) * 48 + (R() - 0.5) * 14, fy = 36 + Math.floor(i / 2) * 42 + (R() - 0.5) * 10;
            c.fillStyle = col; c.beginPath(); c.ellipse(fx, fy, 20, 17, R() * 1.5, 0, Math.PI * 2); c.fill();
            c.fillStyle = 'rgba(255,255,255,.35)'; c.beginPath(); c.ellipse(fx - 6, fy - 5, 6, 4, -0.4, 0, Math.PI * 2); c.fill();
            c.strokeStyle = 'rgba(90,60,20,.55)'; c.lineWidth = 2; c.beginPath(); c.moveTo(fx, fy - 16); c.lineTo(fx + 3, fy - 24); c.stroke();
          }
          const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
        };
        const _mkCard = (px, py, pz, ry, colHex, n, seed) => {
          const cg = new THREE.Group(); cg.position.set(px, py, pz); cg.rotation.y = ry;
          const card = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.014, 0.37), new THREE.MeshStandardMaterial({ color: 0xfffdf6, roughness: 0.8 })); cg.add(card);
          const face = new THREE.Mesh(new THREE.PlaneGeometry(0.25, 0.36), new THREE.MeshBasicMaterial({ map: _cardFaceTex(colHex, n, seed), toneMapped: false }));
          face.rotation.x = -Math.PI / 2; face.position.y = 0.0078; cg.add(face);
          tg.add(cg); return cg;
        };
        for (let i = 0; i < 4; i++) {
          const a = (i / 4) * Math.PI * 2 + 0.4;
          _mkCard(Math.cos(a) * 0.72, 0.497, Math.sin(a) * 0.72, -a + Math.PI / 2, cardCols[i], 3 + (i % 3), i + 1);
        }
        /* 뽑기 더미 — 뒷면 빨간 카드 12장을 살짝 어긋나게 쌓았다 */
        {
          const pileMat = new THREE.MeshStandardMaterial({ color: 0xc9433a, roughness: 0.8 });
          for (let i = 0; i < 12; i++) {
            const y = 0.497 + i * 0.0075;
            const c = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.007, 0.37), pileMat);
            c.position.set(-1.1 + (i % 3 - 1) * 0.006, y, 0.5 + (i % 2 ? 0.008 : -0.006));
            c.rotation.y = 0.35 + (i % 4 - 1.5) * 0.035; tg.add(c);
          }
        }
        /* 펼쳐진 카드 5장 — 판 위에 여기저기 */
        _mkCard(1.02, 0.497, -0.72, 0.55, 0xd93a34, 4, 11);
        _mkCard(1.12, 0.497, 0.34, -0.4, 0xf2c53d, 2, 12);
        _mkCard(0.18, 0.497, 1.12, 1.25, 0x8fc86a, 5, 13);
        _mkCard(-1.16, 0.497, -0.44, 0.25, 0x5a6fc0, 1, 14);
        _mkCard(0.26, 0.497, -1.12, -0.9, 0xd93a34, 3, 15);
        attic.add(tg);
        world.atticHalligalliTable = tg;
        world.atticHalligalliPos = new THREE.Vector3(HGX, AY, HGZ);
        world.atticHalligalliCards = tg.children.length;
      }
      /* 마시멜로 방석 — 할리갈리 테이블 둘레 6개 + 가장자리 4개 (모두 앉기 가능) */
      const cCols = [0xe8a3ad, 0xf6d79b, 0x9fc7b1, 0xc8b6e6, 0xf7efe2, 0xe7a87f];
      world.atticCushions = [];
      const _buildCushion = (cx, cz, colorIdx, ring) => {
        const grp = new THREE.Group(); grp.position.set(cx, 0, cz);
        const col = cCols[colorIdx % cCols.length];
        const mat = new THREE.MeshStandardMaterial({ color: col, roughness: 0.95 });
        const base = new THREE.Mesh(new THREE.CylinderGeometry(0.70, 0.76, 0.24, 22), mat); base.position.y = 0.13; grp.add(base);
        const top2 = new THREE.Mesh(new THREE.SphereGeometry(0.68, 22, 12), mat); top2.scale.set(1, 0.24, 1); top2.position.y = 0.25; grp.add(top2);
        const idx = world.atticCushions.length;
        grp.userData.atticCushionIdx = idx;
        grp.traverse((o) => { if (o.isMesh) o.userData.atticCushionIdx = idx; });
        attic.add(grp);
        const yaw = Math.atan2(HGX - cx, HGZ - cz);        // 테이블 중앙을 바라본다
        world.atticCushions.push({
          idx, group: grp, pos: new THREE.Vector3(cx, AY, cz), color: col, ring: !!ring,
          seat: { x: cx, z: cz, y: 0.27, yaw },
        });
        return grp;
      };
      for (let i = 0; i < 6; i++) {
        const ang = (i / 6) * Math.PI * 2 + Math.PI / 6;
        _buildCushion(HGX + Math.cos(ang) * 3.55, HGZ + Math.sin(ang) * 3.55, i, true);   // am39 — 커진 테이블에 맞춰 방석 간격도 넓게
      }
      [[-9.6, -4.9], [9.9, -4.7], [-6.4, -15.6], [7.2, -15.8]].forEach(([cx, cz], k) => _buildCushion(cx, cz, k + 2, false));

      /* ---- am40 → am41 — 2층 창밖 풍경: 실제 게임 광장 야경 캡처 4종(assets/cabin_windows/win_*.jpg)
         am41 — 창문 과감히 축소(15 → 6 + 사무실 파노라마 통창 1) · 오른쪽(동쪽) 벽면 창문 제거 → 그 자리에 액자
         · 북쪽 벽 3(가운데 큰 창 + 양 끝 1씩) · 서쪽 벽 2 · 사무실 동쪽(사다리 옆) 벽 = 가로로 긴 파노라마 통창 4칸
         · 가벼운 눈송이 Points(창당 14 · 통창 칸당 10) · RT 없음 ---- */
      const ATTIC_WIN_PHOTOS = ['win_tree', 'win_skate', 'win_concert', 'win_field'];
      const atticWinSnow = [];
      world.atticWindows = [];
      world.atticSnowTex = null;
      let _awSeed = 0;
      const wf = new THREE.MeshStandardMaterial({ color: 0x4b2f1c, roughness: 0.8 });
      /* 한 겹의 눈송이 Points 레이어 (화면 뒤쪽 z 범위 · 크기 · 개수 · 낙하 속도) — am45에서 함수로 빼서 통창에 여러 겹 쌓는다 */
      const _winSnowLayer = (wgrp, cx, wW, wH, count, zMin, zMax, size, opacity, seed, spdMin, spdMax, drift, color) => {
        const SN = count;
        const sPos = new Float32Array(SN * 3), sSpd = new Float32Array(SN), sPh = new Float32Array(SN), sAmp = new Float32Array(SN);
        const R = mulberry32(seed);
        for (let i = 0; i < SN; i++) {
          sPos[i * 3] = cx + (R() - 0.5) * (wW - 0.25);
          sPos[i * 3 + 1] = (R() - 0.5) * (wH - 0.3);
          sPos[i * 3 + 2] = zMin + R() * (zMax - zMin);
          sSpd[i] = spdMin + R() * (spdMax - spdMin);
          sPh[i] = R() * 6.283;
          sAmp[i] = 0.55 + R() * 0.9;
        }
        const sGeo = new THREE.BufferGeometry(); sGeo.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
        const sMat = new THREE.PointsMaterial({ size, map: flakeTex, color: color || 0xd6e2ff, transparent: true, opacity, depthWrite: false, sizeAttenuation: true, fog: false, toneMapped: false });
        const sPts = new THREE.Points(sGeo, sMat); sPts.frustumCulled = false; sPts.renderOrder = 2; wgrp.add(sPts);
        atticWinSnow.push({ sPos, sSpd, sPh, sAmp, sGeo, w: wW, h: wH, cx, count: SN, drift: drift || 0.06, zMin, zMax });
        return sPts;
      };
      /* 한 칸의 유리 뒤 풍경 평면 + 눈송이 Points 를 만든다 */
      const _winPane = (wgrp, cx, wW, wH, photoName, seedIdx, snowN, snowOpts) => {
        const ptex = (typeof world._winPhotoTex === 'function') ? world._winPhotoTex(photoName) : null;
        const wbackMat = new THREE.MeshBasicMaterial({ map: ptex || null, color: ptex ? 0xffffff : 0x16284a, toneMapped: false, fog: false });
        const wback = new THREE.Mesh(new THREE.PlaneGeometry(wW, wH), wbackMat);
        wback.position.set(cx, 0, 0.01); wgrp.add(wback);
        const so = snowOpts || {};
        _winSnowLayer(wgrp, cx, wW, wH, snowN, so.zMin != null ? so.zMin : 0.05, so.zMax != null ? so.zMax : 0.17,
          so.size != null ? so.size : 0.09, so.opacity != null ? so.opacity : 0.82, 7000 + seedIdx * 131, 0.2, 0.48, 0.06);
        return wbackMat;
      };
      /* opts: { panes: 칸 수(기본 1), photos: 칸별 사진 이름 배열, snow: 칸당 눈송이 수 } */
      const _buildAtticWindow = (wx, wy, wz, wW, wH, rotY, opts) => {
        const o = opts || {};
        const panes = Math.max(1, o.panes || 1);
        const wgrp = new THREE.Group(); wgrp.position.set(wx, wy, wz); wgrp.rotation.y = rotY; attic.add(wgrp);
        const paneW = wW / panes;
        /* am43 — 창 비율이 사진보다 세로로 길어졌을 때: 사진이 늘어나지 않게 가운데를 가득 채우고 좌우만 크롭 */
        if (o.cropImageAspect && o.photos && o.photos[0]) {
          const pt = (typeof world._winPhotoTex === 'function') ? world._winPhotoTex(o.photos[0]) : null;
          if (pt) {
            const winA = wW / wH, imgA = o.cropImageAspect;
            if (winA < imgA) {
              const rx = Math.max(0.2, winA / imgA);
              pt.wrapS = THREE.ClampToEdgeWrapping;
              pt.repeat.set(rx, 1); pt.offset.set((1 - rx) / 2, 0); pt.needsUpdate = true;
            }
          }
        }
        let firstMat = null; const photos = [];
        for (let p = 0; p < panes; p++) {
          const photoName = (o.photos && o.photos[p]) ? o.photos[p] : ATTIC_WIN_PHOTOS[_awSeed % ATTIC_WIN_PHOTOS.length];
          const cx = -wW / 2 + paneW * (p + 0.5);
          /* am45 — ESN 사무실 파노라마 통창: 세로 창살(멀리언 z 0.11~0.21)보다 뒤(z 0.03~0.095)에 눈송이를 쌓아
             배경 사진(z 0.01)과 창살 사이에 눈이 내리는 것처럼 보이게 한다 */
          const _so = o.snowHeavy ? { zMin: 0.032, zMax: 0.095, size: 0.105, opacity: 0.86 } : null;
          const mat = _winPane(wgrp, cx, paneW, wH, photoName, _awSeed, o.snow || 14, _so);
          if (!firstMat) firstMat = mat;
          photos.push(photoName);
          _awSeed += 1;
        }
        /* am45 — 윤승 님 "사무실창문에 눈내리는효과": 13×4.8 통창 전체에 몽글몽글한 눈송이 두 겹을
           더 촘촘히(작은 눈 70 + 크고 부드러운 눈 56) — 창살 뒤·사진 앞. dt 기반 저부하. */
        if (o.snowHeavy) {
          _winSnowLayer(wgrp, 0, wW, wH, 70, 0.034, 0.085, 0.095, 0.9, 9901, 0.24, 0.52, 0.09, 0xe6f0ff);
          _winSnowLayer(wgrp, 0, wW, wH, 56, 0.05, 0.098, 0.19, 0.72, 9902, 0.16, 0.34, 0.12, 0xffffff);
          world.atticPanoramaSnow = { layers: atticWinSnow.filter((sw) => sw.w === wW && sw.h === wH).length, total: atticWinSnow.reduce((n, sw) => n + (sw.w === wW && sw.h === wH ? sw.count : 0), 0), zMin: 0.032, zMax: 0.098, mullionZ: 0.11 };
        }
        wgrp.userData.windowPhoto = photos[0]; wgrp.userData.windowPhotos = photos; wgrp.userData.windowBackMat = firstMat;
        wgrp.userData.windowSize = [wW, wH]; wgrp.userData.panes = panes;
        /* 창틀 — 바깥 테두리 4변 + 칸 사이 세로 살 + 가로 살 + 창턱 */
        for (const [bw, bh, bx, by] of [[wW + 0.4, 0.2, 0, wH / 2 + 0.1], [wW + 0.4, 0.2, 0, -wH / 2 - 0.1], [0.2, wH, -wW / 2 - 0.1, 0], [0.2, wH, wW / 2 + 0.1, 0]]) {
          const bar = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, 0.26), wf); bar.position.set(bx, by, 0.12); wgrp.add(bar);
        }
        for (let p = 1; p < panes; p++) {
          const vdiv = new THREE.Mesh(new THREE.BoxGeometry(0.11, wH, 0.1), wf); vdiv.position.set(-wW / 2 + paneW * p, 0, 0.16); wgrp.add(vdiv);
        }
        if (panes === 1 && !o.noBar) { const vbar = new THREE.Mesh(new THREE.BoxGeometry(0.07, wH, 0.07), wf); vbar.position.z = 0.16; wgrp.add(vbar); }
        /* am43 — 세로 창살(멀리언) 줄: 통창을 실제처럼 세로로 나눠 준다 (사진은 한 장 그대로) */
        const nmul = Math.max(0, o.mullions | 0);
        for (let m = 1; m <= nmul; m++) {
          const mdiv = new THREE.Mesh(new THREE.BoxGeometry(0.11, wH, 0.1), wf);
          mdiv.position.set(-wW / 2 + (wW / (nmul + 1)) * m, 0, 0.16); wgrp.add(mdiv);
        }
        wgrp.userData.mullions = nmul;
        const hbar = new THREE.Mesh(new THREE.BoxGeometry(wW, 0.07, 0.07), wf); hbar.position.set(0, wH * 0.06, 0.16); wgrp.add(hbar);
        const sill = new THREE.Mesh(new THREE.BoxGeometry(wW + 0.5, 0.1, 0.5), new THREE.MeshStandardMaterial({ color: 0x6b452a, roughness: 0.72 })); sill.position.set(0, -wH / 2 - 0.2, 0.2); wgrp.add(sill);
        world.atticWindows.push(wgrp);
        return wgrp;
      };
      world.updateAtticWindowSnow = (dt, t) => {
        if ((world._awKick || 0) < 3) {
          world._awKick = (world._awKick || 0) + 1;
          for (const aw of world.atticWindows) { const m = aw.userData.windowBackMat; if (m && m.map) m.map.needsUpdate = true; }
        }
        for (const sw of atticWinSnow) {
          const a = sw.sPos;
          const dr = sw.drift || 0.06;
          for (let i = 0; i < sw.count; i++) {
            const iy = i * 3 + 1;
            a[iy] -= dt * sw.sSpd[i];
            a[i * 3] += Math.sin(t * 0.9 + sw.sPh[i]) * dt * dr + dt * 0.02 * (sw.sAmp ? sw.sAmp[i] : 1);
            if (a[i * 3] > (sw.cx || 0) + sw.w / 2 - 0.1) a[i * 3] = (sw.cx || 0) - sw.w / 2 + 0.12;
            if (a[iy] < -sw.h / 2) { a[iy] = sw.h / 2; a[i * 3] = (sw.cx || 0) + (((i * 37) % 100) / 100 - 0.5) * (sw.w - 0.25); }
          }
          sw.sGeo.attributes.position.needsUpdate = true;
        }
      };
      world.atticWindowPhotos = () => world.atticWindows.map((aw) => aw.userData.windowPhoto);
      const wNz = SNZ + 0.04, wWx = -AW / 2 + 0.04, wEx = AW / 2 - 0.04;
      /* am42 — 윤승 님 "놀이방 쪽에 창문은 다 없애고 다 액자로": 2층 쉼터(놀이방) 영역 창문 전부 제거.
         ESN 사무실 쪽 가로 파노라마 통창(동쪽·z>0) 1개만 유지 */
      /* am42 (수정) — 윤승 님 IMG_6958·IMG_6959: 북쪽 벽 창문 2개는 그대로 유지 (코코아/간식 코너 오른쪽 트리 창 · 북서쪽 코너 창)
         · 나머지 쉼터 창문(북쪽 가운데 큰 창 · 서쪽 벽 2개)만 제거 */
      _buildAtticWindow(-20.6, 7.2, wNz, 2.6, 3.0, 0, { photos: ['win_field'] });   // IMG_6959 북서쪽 코너 창 — 유지
      _buildAtticWindow(20.6, 7.2, wNz, 2.6, 3.0, 0, { photos: ['win_tree'] });     // IMG_6958 트리 보이는 창 — 유지
      world.atticWindow = null;
      /* am41 — 사무실 동쪽(사다리 옆) 벽: 가로로 길게 뻗은 파노라마 통창 (4칸) — 그대로 유지 */
      /* am42 — 윤승 님 "사무실 창문은 가로형 하나의 이미지로": 4칸 이어붙임 제거 → 단일 와이드 야경 1장(1536×402)
         am43 — 윤승 님 "그 가로로 긴 창문이 좀 찌그러진 것 같아서 세로로 조금 더 늘려 주고, 세로 줄도 좀 넣어 줘":
           높이 3.4 → 4.8 (13.0 × 4.8) · 사진은 비율 유지(좌우만 크롭 · 늘어남 0) · 세로 창살(멀리언) 4줄 추가 */
      world.atticPanoramaWindow = _buildAtticWindow(wEx, 6.75, 8.0, 13.0, 4.8, -Math.PI / 2, { panes: 1, photos: ['win_office_pano'], snow: 34, snowHeavy: true, noBar: true, mullions: 4, cropImageAspect: 1536 / 402 });
      /* am42 — 쉼터 창문을 없앤 자리(북쪽 가운데 0 · 서쪽 2)와 왼쪽(서쪽) 벽에는 태양이 액자를 더 배치 (아래 tgSpecs) */

      /* ---- am40 → am41 — 태양이 사진·영상 액자: 북쪽 벽 6 + 오른쪽(동쪽) 벽 5 = 11개 (4.46×5.26 · 사진면 3.3×4.1)
         am41 — 액자 수 확대(4 → 11) · 간격을 넓혀 서로 겹치지 않게 시원하게 · 벽난로 굴뚝 위 액자는 높게 올려 비겹침 ---- */
      world.atticGalleryFrames = [];
      {
        const fMatW = new THREE.MeshStandardMaterial({ color: 0x3b2010, roughness: 0.55, metalness: 0.12 });
        const fMatG = new THREE.MeshStandardMaterial({ color: 0xe3be58, roughness: 0.32, metalness: 0.68 });
        const SNZf = SNZ + 0.10, EWF = AW / 2 - 0.10, WWF = -AW / 2 + 0.10;
        const tgSpecs = [
          /* am43 — 윤승 님 "액자가 너무 많은 것 같아서 조금만 줄여 줘, 자연스럽게": 16개 → 11개 (북 5 · 동 3 · 서 3)
             · 간격·높이를 여유롭게 재배치 · 유지 창문(±20.6)과 벽난로 굴뚝(8.4 · 4.1m) 자리는 비운다 */
          /* am44 — 윤승 님 "다락방 액자크기도 살짝만 줄여줘": 전체 13% 축소(0.87) + 벽난로 위 액자는 왼쪽 빈 벽으로 내려 배치
             · 서쪽 벽 세 번째 액자는 '태양이 집' 팻말·집 오른쪽 빈 벽(북서쪽 코너 쪽)으로 이동 */
          /* am46 #12 → am47 — 윤승 님 "가로형 영상 나올 때만 크기를 키워 달라는 거였어. 액자 자체가 아니라":
             기본 크기·위치는 am45 그대로(bs 0.87 · x -16.2, y 5.30).
             이 액자(0번)에 '가로형 영상'(width > height 비디오)이 표시될 때만 _tgApplyFrame 이 1.5배(0.87→1.305)로
             키우고 창문(-19.1)·오른쪽 액자(-11.44) 사이 중앙(x=-15.25, y=5.50)으로 살짝 옮겨 겹침을 피한다. */
          /* 🖼️ am97 — 윤승 님 "가로형 영상 확대 전체 적용": 11개 액자 모두 가로형 영상(width > height)일 때만 wideVideoBoost 로 확대.
             k=1.5(폭 4.46×0.87×1.5=5.82m) · 겹침이 생기는 자리만 k 1.35~1.4 또는 x 를 조금 옮겨 옆 액자·창문·벽난로 굴뚝·'태양이 집' 팻말과 안 겹치게 했다
             (0번·9번은 기존 am47·am57 값 그대로 · 사진/세로형 영상이면 _tgApplyFrame 이 basePos·baseScale 로 되돌린다) */
          { x: -16.2, y: 5.30, z: SNZf, ry: 0, bs: 0.87, wideVideoBoost: { x: -15.25, y: 5.50, k: 1.5 } },
          { x: -9.5, y: 5.30, z: SNZf, ry: 0, bs: 0.87, wideVideoBoost: { x: -9.25, y: 5.30, k: 1.5 } },   // am97 — 0번 확대 시 왼쪽 가장자리와 겹치지 않게 x -9.5 → -9.25
          { x: -2.8, y: 5.30, z: SNZf, ry: 0, bs: 0.87, wideVideoBoost: { x: -3.0, y: 5.30, k: 1.5 } },    // am97 — 3번과 겹침 방지(x -2.8 → -3.0)
          { x: 2.9, y: 5.30, z: SNZf, ry: 0, bs: 0.87, wideVideoBoost: { x: 3.1, y: 5.30, k: 1.5 } },      // am44 — 벽난로(8.4) 왼쪽 넓은 빈 벽으로 이동 + 주변 액자 라인 높이에 맞춤 · am97 — 확대 시 2번·굴뚝과 겹침 방지(x 2.9 → 3.1)
          { x: 14.8, y: 5.45, z: SNZf, ry: 0, bs: 0.87, wideVideoBoost: { x: 14.8, y: 5.45, k: 1.5 } },    // am97 — 굴뚝(10.45)·동쪽 창(19.3) 사이 여유
          /* 오른쪽(동쪽) 벽 3개 — am47: 해먹 3개와 1:1 수직 정렬 (6.6m 균등 간격 · z -4.6 · -11.2 · -17.8) · am97 — 3개 모두 wideVideoBoost k 1.5 */
          { x: EWF, y: 5.95, z: -4.6, ry: -Math.PI / 2, bs: 0.87, wideVideoBoost: { x: EWF, y: 5.95, k: 1.5 } },
          { x: EWF, y: 5.95, z: -11.2, ry: -Math.PI / 2, bs: 0.87, wideVideoBoost: { x: EWF, y: 5.95, k: 1.5 } },
          { x: EWF, y: 5.95, z: -17.8, ry: -Math.PI / 2, bs: 0.87, wideVideoBoost: { x: EWF, y: 5.95, k: 1.5 } },
          /* 왼쪽(서쪽) 벽 3개 — am47: 해먹 2개(z -5.4 · -10.6) 바로 위에 1:1 수직 가운데 정렬로 맞춤(앞의 두 액자 z -5.4 · -10.6).
             세 번째는 해먹이 없는 '태양이 집' 옆 빈 벽(z -21.4) 그대로 */
          { x: WWF, y: 5.80, z: -5.4, ry: Math.PI / 2, bs: 0.87, wideVideoBoost: { x: WWF, y: 5.80, z: -4.55, k: 1.5 } },   // am97 — 바로 옆 9번(확대 시 z -13.51~-7.69)과 겹치지 않게 벽을 따라 z -5.4 → -4.55 (해먹 위 자리에서 살짝 +z 쪽)
          /* am57 #7 — 윤승 님 "이영상나올땐 액자 1.5배키워달라구"(IMG_7115): '태양이 집' 간판 바로 왼쪽(서쪽 벽 z=-10.6) 액자는
             가로형 영상(v08 · 720×406)이 나올 때만 1.5배 확대 + 조금 위로(y 5.95). 사진·세로형 슬롯이면 원래 크기·자리로 복귀. */
          { x: WWF, y: 5.95, z: -10.6, ry: Math.PI / 2, bs: 0.87, wideVideoBoost: { x: WWF, y: 5.95, k: 1.5 } },
          { x: WWF, y: 5.95, z: -21.4, ry: Math.PI / 2, bs: 0.87, wideVideoBoost: { x: WWF, y: 5.95, k: 1.4 } },   // am97 — '태양이 집' 팻말(z -18.45)과 겹치지 않게 k 1.4
        ];
        for (let gi = 0; gi < tgSpecs.length; gi++) {
          const sp = tgSpecs[gi];
          const fg = new THREE.Group(); fg.position.set(sp.x, sp.y, sp.z); fg.rotation.y = sp.ry || 0;
          /* 1층 roomFrames 와 같은 크기 (4.46×5.26 · 사진면 3.3×4.1) */
          fg.add(new THREE.Mesh(new THREE.BoxGeometry(4.46, 5.26, 0.14), fMatW));
          const gTrim = new THREE.Mesh(new THREE.BoxGeometry(3.84, 4.64, 0.175), fMatG); gTrim.position.z = 0.02; fg.add(gTrim);
          const mat = new THREE.Mesh(new THREE.BoxGeometry(3.56, 4.36, 0.185), aCream); mat.position.z = 0.025; fg.add(mat);
          const picMat = new THREE.MeshBasicMaterial({ color: 0xe9e2d6, toneMapped: false, fog: false });
          const pic = new THREE.Mesh(new THREE.PlaneGeometry(3.3, 4.1), picMat); pic.position.z = 0.14; fg.add(pic);
          fg.traverse((o) => { if (o.isMesh) { o.receiveShadow = false; o.castShadow = false; } });
          fg.userData.isTaeyangFrame = true; fg.userData.taeyangFrameIdx = gi; fg.userData.pic = pic;
          fg.userData.basePic = { w: 3.3, h: 4.1 };
          fg.userData.baseScale = sp.bs;
          fg.userData.basePos = { x: sp.x, y: sp.y, z: sp.z };     // am47 — 가로형 영상일 때만 확대·이동 후 원래 자리로 돌아오기 위해 · am97 z 포함(서쪽 벽 확대 이동)
          fg.userData.wideVideoBoost = sp.wideVideoBoost || null;
          attic.add(fg);
          world.atticGalleryFrames.push(fg);
        }
      }

      /* am39 최종 — "쉬는 공간이니까 그냥 TV는 빼자": 2층 가로 TV·TV 스탠드 제거 (1층 오두막 TV·광장 전광판은 그대로) */
      world.atticTvMount = null;
      world.atticTv = null;

      /* ---- am39 최종 — 🎵 레트로 CD 플레이어 소품 (쉼터 서쪽 · 재생 중이면 CD가 천천히 빙글빙글) ---- */
      {
        const CDX = -5.6, CDZ = -12.0;
        const cd = new THREE.Group(); cd.name = 'atticCdPlayer'; cd.position.set(CDX, 0, CDZ);
        /* 작은 나무 스툴 받침 */
        const stoolMat = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.75 });
        for (const [lx, lz] of [[-0.3, -0.3], [0.3, -0.3], [-0.3, 0.3], [0.3, 0.3]]) {
          const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.5, 8), stoolMat); lg.position.set(lx, 0.25, lz); cd.add(lg);
        }
        const stTop = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.46, 0.06, 24), new THREE.MeshStandardMaterial({ color: 0xa5744a, roughness: 0.7 })); stTop.position.y = 0.53; cd.add(stTop);
        /* CD 플레이어 본체 (레트로 크림-핑크 · 둥근 모서리 느낌) */
        const bodyMat = new THREE.MeshStandardMaterial({ color: 0xf6d7c8, roughness: 0.55 });
        const bodyMat2 = new THREE.MeshStandardMaterial({ color: 0xe9a7a0, roughness: 0.6 });
        const darkMat = new THREE.MeshStandardMaterial({ color: 0x3a2a28, roughness: 0.6 });
        const body = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.42, 0.2, 28), bodyMat); body.position.y = 0.66; cd.add(body);
        const body2 = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.4, 0.07, 28), bodyMat2); body2.position.y = 0.79; cd.add(body2);
        /* 위쪽 CD 창(검은 원판 + CD + 투명 덮개) */
        const well = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.02, 24), darkMat); well.position.y = 0.826; cd.add(well);
        const disc = new THREE.Group(); disc.position.y = 0.845; cd.add(disc);
        const discMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.012, 32), new THREE.MeshStandardMaterial({ color: 0xcfe0ff, roughness: 0.2, metalness: 0.65, emissive: 0x445577, emissiveIntensity: 0.35 })); disc.add(discMesh);
        const discLabel = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.015, 20), new THREE.MeshStandardMaterial({ color: 0xffd264, roughness: 0.4, metalness: 0.3, emissive: 0x6a4a10, emissiveIntensity: 0.4 })); disc.add(discLabel);
        /* CD 반짝임 표시 (회전 확인용 작은 조각) */
        const shine = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.006, 0.03), new THREE.MeshBasicMaterial({ color: 0xffffff })); shine.position.set(0.08, 0.012, 0.02); shine.rotation.y = 0.6; disc.add(shine);
        /* 덮개(투명) + 경첩 링 */
        const lidMat = new THREE.MeshStandardMaterial({ color: 0xdff2ff, roughness: 0.1, metalness: 0.1, transparent: true, opacity: 0.22, depthWrite: false });
        const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.02, 24), lidMat); lid.position.y = 0.875; cd.add(lid);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.022, 8, 28), bodyMat2); ring.rotation.x = Math.PI / 2; ring.position.y = 0.86; cd.add(ring);
        /* 앞쪽 버튼 3개 + 스피커 구멍 2개 (앞 = -z? 쉼터 중앙 쪽(+x)을 보게 돌린다) */
        for (let i = 0; i < 3; i++) {
          const btn = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.03, 10), new THREE.MeshStandardMaterial({ color: [0xff9bb0, 0xffe066, 0x9fe0c0][i], roughness: 0.45 }));
          btn.rotation.x = Math.PI / 2; btn.position.set(-0.14 + i * 0.14, 0.68, 0.40); cd.add(btn);
        }
        const grille = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.02, 16), darkMat); grille.rotation.x = Math.PI / 2; grille.position.set(0, 0.70, -0.4); cd.add(grille);
        /* 손잡이 (아치) */
        const handle = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.03, 8, 18, Math.PI), bodyMat2); handle.position.y = 0.86; cd.add(handle);
        cd.rotation.y = Math.PI / 2;     // 앞면(버튼)이 +x (쉼터 중앙/테이블) 쪽을 바라본다
        attic.add(cd);
        world.atticCdPlayer = { group: cd, disc, discMesh, pos: new THREE.Vector3(CDX, AY, CDZ), top: AY + 0.86 };
      }

      /* ===================== am40 — 안쪽 쉼터 코지 업그레이드 =====================
         · 작은 미니 벽난로(타닥타닥 주황빛 불빛 + 장작 소리 ASMR) · 천장/파티션 상단 꼬마전구(페어리 스트링)
         · 따뜻한 코코아 코너(탭 → 홀짝 모션) · 폭신한 니트 쿠션 & 작은 책 더미 */
      const atticCozy = { fire: null, fairy: null, cocoa: null, cushions: null, books: null };
      world.atticCozy = atticCozy;
      /* ---- ① 작은 미니 벽난로 (북쪽 벽 · 창문 사이 · x=8.4) ---- */
      {
        const FX = 8.4, FZ = SNZ + 0.5;
        const fg = new THREE.Group(); fg.name = 'atticFireplace'; fg.position.set(FX, 0, FZ);
        const brickMat = new THREE.MeshStandardMaterial({ color: 0xa9644c, roughness: 0.93 });
        const brickMat2 = new THREE.MeshStandardMaterial({ color: 0x8f5440, roughness: 0.94 });
        const stoneMat = new THREE.MeshStandardMaterial({ color: 0x8f8579, roughness: 0.95 });
        const darkMat = new THREE.MeshStandardMaterial({ color: 0x180d08, roughness: 1 });
        const woodMat = new THREE.MeshStandardMaterial({ color: 0x4b2c17, roughness: 0.85 });
        const logMat = new THREE.MeshStandardMaterial({ color: 0x5a3418, roughness: 0.9, emissive: 0x7a2a06, emissiveIntensity: 0.6 });
        const BW = 2.7, BD = 0.85, BH = 1.75;
        const body = new THREE.Mesh(new THREE.BoxGeometry(BW, BH, BD), brickMat); body.position.set(0, BH / 2, 0); fg.add(body);
        /* 벽돌 줄무늬 포인트 (얇은 가로줄 3개) */
        for (let i = 1; i <= 3; i++) {
          const seam = new THREE.Mesh(new THREE.BoxGeometry(BW + 0.02, 0.05, BD + 0.02), brickMat2);
          seam.position.set(0, 0.36 * i + 0.28, 0); fg.add(seam);
        }
        /* 돌 기단 */
        const hearth = new THREE.Mesh(new THREE.BoxGeometry(BW + 0.5, 0.2, BD + 0.9), stoneMat); hearth.position.set(0, 0.1, 0.42); fg.add(hearth);
        /* am45 — 윤승 님 IMG_6985 "여기 삭제": 선반 위로 솟아 있던 사각 굴뚝 덩어리(벽 뱐) 삭제 → 아담한 벽난로 본체 + 불꽃 + 깔끔한 상단 선반만 남긴다 */
        /* 화구 — 검은 입구 + 둥근 아치 */
        const hole = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.9, 0.06), darkMat); hole.position.set(0, 0.75, BD / 2 + 0.005); fg.add(hole);
        const holeArch = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.68, 0.06, 22), darkMat);
        holeArch.rotation.x = Math.PI / 2; holeArch.position.set(0, 1.2, BD / 2 + 0.005); fg.add(holeArch);
        /* 화구 안쪽 벽(깊이감) */
        const inner = new THREE.Mesh(new THREE.BoxGeometry(1.3, 1.1, 0.06), new THREE.MeshStandardMaterial({ color: 0x2a140b, roughness: 1 })); inner.position.set(0, 0.8, BD / 2 - 0.2); fg.add(inner);
        /* 화산 받침 (숯·재) */
        const ashMat = new THREE.MeshStandardMaterial({ color: 0x3b2a22, roughness: 1, emissive: 0xff5a10, emissiveIntensity: 1.2 });
        const ash = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.1, 0.42), ashMat); ash.position.set(0, 0.33, BD / 2 + 0.12); fg.add(ash);
        /* 장작 3개 */
        for (let i = 0; i < 3; i++) {
          const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.095, 0.95, 9), logMat);
          lg.rotation.z = Math.PI / 2; lg.rotation.y = (i - 1) * 0.4; lg.position.set(0, 0.47 + (i === 1 ? 0.12 : 0), BD / 2 + 0.14); fg.add(lg);
        }
        /* 선반(멘텔) — am45: 선반 위 촛불·화분(초록 구슬) 장식 전부 삭제해 깔끔한 상단 선반만 */
        const mantel = new THREE.Mesh(new THREE.BoxGeometry(BW + 0.45, 0.16, 1.05), woodMat); mantel.position.set(0, BH + 0.08, 0.2); mantel.name = 'atticFireplaceMantel'; fg.add(mantel);
        /* 장작 더미 (벽난로 오른쪽 바닥) */
        const ws = new THREE.Group(); ws.position.set(1.9, 0, -0.15);
        for (let i = 0; i < 5; i++) {
          const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.78, 8), new THREE.MeshStandardMaterial({ color: 0x6b4526, roughness: 0.9 }));
          lg.rotation.z = Math.PI / 2; lg.rotation.y = (i % 2) * 0.12;
          lg.position.set(0, 0.1 + Math.floor(i / 2) * 0.16, (i % 2 ? 0.1 : -0.08) + (i / 5 - 0.5) * 0.05);
          lg.rotation.x = (i - 2) * 0.03; ws.add(lg);
        }
        fg.add(ws);
        /* am41 — 불꽃이 더 크고 살아 있게: 불꽃 스프라이트 5장 (큰 불꽃 3 + 작은 불꽃 2) — 흔들림은 main.js atticCozyTick */
        const flames = [];
        const flSpec = [
          { w: 0.72, h: 1.12, y: 0.86, o: 0.95, c: 0xff8a35, ph: 0.0 },
          { w: 0.5, h: 0.82, y: 0.72, o: 0.9, c: 0xffb055, ph: 1.6 },
          { w: 0.32, h: 0.52, y: 0.6, o: 0.88, c: 0xffe08a, ph: 3.0 },
          { w: 0.26, h: 0.46, y: 0.66, o: 0.85, c: 0xffa64a, ph: 4.1, dx: -0.34 },
          { w: 0.24, h: 0.42, y: 0.62, o: 0.85, c: 0xff9a40, ph: 5.2, dx: 0.34 },
        ];
        for (let si = 0; si < flSpec.length; si++) {
          const s = flSpec[si];
          const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: flameTex, color: s.c, transparent: true, opacity: s.o, blending: THREE.AdditiveBlending, depthWrite: false }));
          sp.position.set((s.dx || 0) + (Math.random() - 0.5) * 0.08, s.y, BD / 2 + 0.16);
          sp.scale.set(s.w, s.h, 1);
          sp.userData = { base: s };
          fg.add(sp); flames.push(sp);
        }
        /* 은은한 불빛 번짐(큰 후광 2겹) + 따뜻한 주황빛 점광원 2개(화구 앞 · 위쪽 반사광) */
        const fireGlowMat = new THREE.SpriteMaterial({ map: glowTex, color: 0xff9442, transparent: true, opacity: 0.58, blending: THREE.AdditiveBlending, depthWrite: false });
        const fireGlow = new THREE.Sprite(fireGlowMat);
        fireGlow.position.set(0, 0.72, BD / 2 + 0.3); fireGlow.scale.set(4.4, 3.6, 1); fg.add(fireGlow);
        const fireGlow2Mat = new THREE.SpriteMaterial({ map: glowTex, color: 0xffc070, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false });
        const fireGlow2 = new THREE.Sprite(fireGlow2Mat);
        fireGlow2.position.set(0, 0.5, BD / 2 + 0.55); fireGlow2.scale.set(2.6, 1.6, 1); fg.add(fireGlow2);   // 바닥·기단 위로 퍼지는 주황빛
        const fireLight = new THREE.PointLight(0xff9442, 42, 24, 1.55);
        fireLight.position.set(0, 0.95, BD / 2 + 1.0); fg.add(fireLight);
        /* 위쪽(굴뚝·천장)으로 번지는 주황빛 반사광 — 벽난로가 한눈에 살아 있게 */
        const fireLight2 = new THREE.PointLight(0xff7a2a, 26, 20, 1.5);
        fireLight2.position.set(0, 2.9, BD / 2 + 0.8); fg.add(fireLight2);
        attic.add(fg);
        atticCozy.fire = { group: fg, flames, fireGlow, fireGlowMat, fireGlow2, fireGlow2Mat, light: fireLight, light2: fireLight2, ashMat, pos: new THREE.Vector3(FX, AY, FZ), flameBase: flSpec, sparks: [] };
        world.atticFireplace = atticCozy.fire;
        /* 불꽃에서 이따금 톱아오는 작은 불티 스프라이트 10개 (풀) */
        for (let i = 0; i < 10; i++) {
          const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffb050, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
          s.scale.set(0.08, 0.08, 1); s.position.set(0, 0.5, BD / 2 + 0.2); s.visible = false; fg.add(s);
          atticCozy.fire.sparks.push({ spr: s, t: 0, life: 0, x: 0, y: 0 });
        }
      }

      /* ---- ② 꼬마전구(페어리 스트링) — 천장 들보 사이 스융 5 + 북쪽 스융 3 + 가벽 상단 스융 2 ---- */
      {
        const fr = new THREE.Group(); fr.name = 'atticFairyLights';
        const bulbGeo = new THREE.SphereGeometry(0.062, 8, 6);
        const bulbMat = new THREE.MeshStandardMaterial({ color: 0xfff3cf, emissive: 0xffc35c, emissiveIntensity: 1.5, roughness: 0.32 });
        const haloMat = new THREE.PointsMaterial({ map: glowTex, color: 0xffd27a, size: 0.66, sizeAttenuation: true, transparent: true, opacity: 0.42, blending: THREE.AdditiveBlending, depthWrite: false });
        const wireMat = new THREE.LineBasicMaterial({ color: 0x4a3524, transparent: true, opacity: 0.9 });
        const bulbs = [];
        const addSwag = (x0, z0, x1, z1, yEnd, sag, step, skipFn) => {
          const L = Math.hypot(x1 - x0, z1 - z0);
          const n = Math.max(2, Math.round(L / step));
          const wp = [];
          for (let i = 0; i <= n; i++) {
            const t = i / n;
            const x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t;
            const y = yEnd - sag * Math.sin(Math.PI * t);
            wp.push(new THREE.Vector3(x, y, z));
            if (i > 0 && i < n && !(skipFn && skipFn(x, z))) bulbs.push([x, y - 0.075, z]);
          }
          const g = new THREE.BufferGeometry().setFromPoints(wp);
          fr.add(new THREE.Line(g, wireMat));
        };
        /* 천장 들보(z=-7 · -14, y=11.34) 사이 스융 5개 — 쉼터 천장을 가로지르며 쳐진다 */
        for (const fx2 of [-11.5, -5.75, 0, 5.75, 11.5]) addSwag(fx2, -7.0, fx2, -14.0, 11.3, 2.1, 0.62);
        /* 들보(z=-14) ↔ 북쪽 벽 근처까지 낮게 늘어진 스융 3개 */
        for (const fx2 of [-9.5, 0, 9.5]) addSwag(fx2, -14.0, fx2, -19.4, 11.3, 1.8, 0.62);
        /* 가벽(z=0) 상단 꼬마전구 줄 2개 — 화분 4곳은 비켜 간다 */
        const potXs = [7.76, 20.3, -7.76, -20.3];
        const skipPot = (x) => potXs.some((px2) => Math.abs(x - px2) < 0.5);
        addSwag(-25.4, 0, -3.5, 0, PART_H + 0.2, 0.28, 0.5, skipPot);
        addSwag(3.5, 0, 25.4, 0, PART_H + 0.2, 0.28, 0.5, skipPot);
        const inst = new THREE.InstancedMesh(bulbGeo, bulbMat, Math.max(1, bulbs.length));
        const d0 = new THREE.Object3D();
        bulbs.forEach((p, i) => { d0.position.set(p[0], p[1], p[2]); d0.scale.set(1, 1.2, 1); d0.updateMatrix(); inst.setMatrixAt(i, d0.matrix); });
        inst.frustumCulled = false;
        fr.add(inst);
        const haloGeo = new THREE.BufferGeometry();
        haloGeo.setAttribute('position', new THREE.Float32BufferAttribute(bulbs.flat(), 3));
        const halos = new THREE.Points(haloGeo, haloMat); halos.frustumCulled = false; fr.add(halos);
        attic.add(fr);
        atticCozy.fairy = { group: fr, bulbMat, haloMat, count: bulbs.length, inst, halos };
        world.atticFairy = atticCozy.fairy;
      }

      /* ---- ③ 따뜻한 코코아 코너 (벽난로 오른쪽 · 탭하면 홀짝 마시기 모션) ---- */
      {
        /* am41 — 윤승 님 "코코아 테이블을 ☕ 코코아 팻말 바로 밑으로": 북쪽 벽 간판 바로 앞(z=SNZ+0.92)으로 이동 */
        const CKX = 12.6, CKZ = SNZ + 0.92;
        const cg = new THREE.Group(); cg.name = 'atticCocoaCorner'; cg.position.set(CKX, 0, CKZ);
        const woodTop = new THREE.MeshStandardMaterial({ color: 0x9b6a3e, roughness: 0.7 });
        const stump = new THREE.Mesh(new THREE.CylinderGeometry(0.52, 0.62, 0.56, 20), woodTop); stump.position.y = 0.28; cg.add(stump);
        const top = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.68, 0.07, 24), new THREE.MeshStandardMaterial({ color: 0xa5744a, roughness: 0.68 })); top.position.y = 0.6; cg.add(top);
        const tray = new THREE.Mesh(new THREE.CylinderGeometry(0.44, 0.46, 0.035, 22), new THREE.MeshStandardMaterial({ color: 0x7a3b22, roughness: 0.6 })); tray.position.set(-0.06, 0.65, 0.02); cg.add(tray);
        /* 코코아 냄비 */
        const potMat = new THREE.MeshStandardMaterial({ color: 0xf4ece0, roughness: 0.5 });
        const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.19, 0.26, 18), potMat); pot.position.set(-0.16, 0.79, 0.04); cg.add(pot);
        const lid = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.09, 18), potMat); lid.position.set(-0.16, 0.96, 0.04); cg.add(lid);
        const knob = new THREE.Mesh(new THREE.SphereGeometry(0.035, 10, 8), aGold); knob.position.set(-0.16, 1.02, 0.04); cg.add(knob);
        const spout = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.045, 0.16, 10), potMat); spout.position.set(-0.32, 0.85, 0.04); spout.rotation.z = 0.9; cg.add(spout);
        const kettleHandle = new THREE.Mesh(new THREE.TorusGeometry(0.085, 0.02, 8, 16, Math.PI * 1.2), potMat); kettleHandle.position.set(0.0, 0.85, 0.04); kettleHandle.rotation.y = Math.PI / 2; cg.add(kettleHandle);
        /* 머그컵 2개 + 코코아 표면 */
        const mugCols = [0xf7efe2, 0xd98567];
        for (let i = 0; i < 2; i++) {
          const mx = 0.16 + i * 0.19, mz = 0.16 - i * 0.21;
          const mugMat = new THREE.MeshStandardMaterial({ color: mugCols[i], roughness: 0.5 });
          const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.065, 0.13, 14), mugMat); mug.position.set(mx, 0.74, mz); cg.add(mug);
          const cocoa = new THREE.Mesh(new THREE.CylinderGeometry(0.064, 0.064, 0.012, 12), new THREE.MeshStandardMaterial({ color: 0x6b3a1e, roughness: 0.3 })); cocoa.position.set(mx, 0.806, mz); cg.add(cocoa);
          const h = new THREE.Mesh(new THREE.TorusGeometry(0.04, 0.012, 6, 10, Math.PI), mugMat); h.position.set(mx + 0.075, 0.74, mz); h.rotation.z = -Math.PI / 2; cg.add(h);
        }
        /* 마시멜로 유리단지 */
        const jar = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.2, 16, 1, true), new THREE.MeshStandardMaterial({ color: 0xdfefff, roughness: 0.1, transparent: true, opacity: 0.35, depthWrite: false })); jar.position.set(0.24, 0.73, -0.24); cg.add(jar);
        const mmMat = new THREE.MeshStandardMaterial({ color: 0xfff7ea, roughness: 0.9 });
        for (let i = 0; i < 8; i++) {
          const mm = new THREE.Mesh(new THREE.SphereGeometry(0.032, 8, 6), mmMat); const a2 = i * 2.4;
          mm.position.set(0.24 + Math.cos(a2) * 0.055 * (i % 2 ? 0.6 : 1), 0.67 + (i % 3) * 0.045, -0.24 + Math.sin(a2) * 0.055); cg.add(mm);
        }
        /* 김 모락모락 (스팀 스프라이트 3개 — main.js updateAttic 에서 올라간다) */
        const steams = [];
        for (let i = 0; i < 3; i++) {
          const sm = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffffff, transparent: true, opacity: 0.26, depthWrite: false }));
          sm.position.set(-0.16 + (i - 1) * 0.05, 1.06 + i * 0.1, 0.04); sm.scale.set(0.26, 0.42, 1); cg.add(sm); steams.push(sm);
        }
        attic.add(cg);
        /* 북쪽 벽 '☕ 코코아' 작은 간판 */
        const cocoaSignTex = _textTex(384, 144, (c) => {
          c.fillStyle = '#2c1d14'; c.fillRect(0, 0, 384, 144);
          c.strokeStyle = '#d9b27a'; c.lineWidth = 6; c.strokeRect(5, 5, 374, 134);
          c.fillStyle = '#ffe6b8'; c.font = '900 54px ' + KFONT; c.textAlign = 'center'; c.fillText('☕ 코코아', 192, 72);
          c.fillStyle = '#e4b98a'; c.font = '700 26px ' + KFONT; c.fillText('따뜻한 핫초코 한 잔', 192, 112);
        });
        const cocoaSign = new THREE.Mesh(new THREE.PlaneGeometry(1.55, 0.58), new THREE.MeshBasicMaterial({ map: cocoaSignTex, toneMapped: false }));
        cocoaSign.position.set(CKX, 1.85, SNZ + 0.05); attic.add(cocoaSign);
        atticCozy.cocoa = { group: cg, pos: new THREE.Vector3(CKX, AY, CKZ), steams, top: AY + 1.0 };
        world.atticCocoa = atticCozy.cocoa;
      }

      /* ---- am41 → am49 — 겨울 간식 코너 리모델링 (윤승 님 "간식코너 먼가 제삿상같아" → "동그란책상에 좀더 다채롭게"):
         각 잡힌 직사각 나무 상자(제삿상 느낌) → 아기자기한 원형 홈카페 간식 테이블.
         · 체크 매트 + 레이스 도일리 위에 유리병 사탕 · 쿠키/과자 접시 · 마카롱 접시 · 도넛 접시 · 딸기 케이크 · 머그잔 · 빨대 컵 · 미니 화분을
           비대칭으로 자연스럽게 배치 (파스텔 포인트 컬러) ---- */
      {
        const SNX = 14.85, SNZc = SNZ + 1.12;            // am49 — 원형 테이블(반지름 ~1.02)이 북쪽 벽에 딱 맞게 살짝 앞으로
        const sg = new THREE.Group(); sg.name = 'atticSnackCorner'; sg.position.set(SNX, 0, SNZc);
        /* --- 원형 테이블: 크림빛 원목 상판 + 아담한 기둥 다리 --- */
        const tblTopMat = new THREE.MeshStandardMaterial({ color: 0xf6e2cb, roughness: 0.62 });
        const tblRimMat = new THREE.MeshStandardMaterial({ color: 0xe7c19b, roughness: 0.66 });
        const tblLegMat = new THREE.MeshStandardMaterial({ color: 0xe0b891, roughness: 0.7 });
        const tblFoot = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.56, 0.09, 26), tblLegMat); tblFoot.position.y = 0.045; sg.add(tblFoot);
        const tblStem = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.13, 0.74, 18), tblLegMat); tblStem.position.y = 0.46; sg.add(tblStem);
        const tblTop = new THREE.Mesh(new THREE.CylinderGeometry(1.02, 0.995, 0.085, 40), tblTopMat); tblTop.position.y = 0.865; sg.add(tblTop);
        const tblRim = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.028, 10, 44), tblRimMat); tblRim.rotation.x = Math.PI / 2; tblRim.position.y = 0.905; sg.add(tblRim);
        const TY = 0.908;                                // 상판 윗면 (소품이 놓이는 높이)
        /* --- 체크 매트 (크림×버터 옐로우 깅엄) — 앞쪽 왼편에 살짝 비스듬히 --- */
        {
          const ckCv = document.createElement('canvas'); ckCv.width = ckCv.height = 128;
          const cg2 = ckCv.getContext('2d');
          cg2.fillStyle = '#fff7ea'; cg2.fillRect(0, 0, 128, 128);
          cg2.fillStyle = 'rgba(248,196,122,0.55)';
          for (let i = 0; i < 4; i++) { cg2.fillRect(i * 32, 0, 16, 128); cg2.fillRect(0, i * 32, 128, 16); }
          const ckTex = new THREE.CanvasTexture(ckCv); ckTex.colorSpace = THREE.SRGBColorSpace; ckTex.wrapS = ckTex.wrapT = THREE.RepeatWrapping; ckTex.repeat.set(2, 1.4);
          const ckMat = new THREE.MeshStandardMaterial({ map: ckTex, roughness: 0.9 });
          const mat = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.012, 0.56), ckMat);
          mat.position.set(-0.16, TY + 0.004, 0.44); mat.rotation.y = 0.22; sg.add(mat);
        }
        /* --- 레이스 도일리 (둥근 크림 레이스 매트) — 오른편에 --- */
        {
          const lcCv = document.createElement('canvas'); lcCv.width = lcCv.height = 256;
          const lg2 = lcCv.getContext('2d');
          lg2.clearRect(0, 0, 256, 256);
          lg2.fillStyle = '#fdf3ec'; lg2.beginPath(); lg2.arc(128, 128, 118, 0, Math.PI * 2); lg2.fill();
          lg2.fillStyle = '#f3c9c9';
          for (let i = 0; i < 24; i++) { const a2 = (i / 24) * Math.PI * 2; lg2.beginPath(); lg2.arc(128 + Math.cos(a2) * 120, 128 + Math.sin(a2) * 120, 9, 0, Math.PI * 2); lg2.fill(); }
          lg2.strokeStyle = '#f0b9c4'; lg2.lineWidth = 4; lg2.beginPath(); lg2.arc(128, 128, 96, 0, Math.PI * 2); lg2.stroke();
          lg2.fillStyle = '#f6d4d8'; for (let i = 0; i < 12; i++) { const a2 = (i / 12) * Math.PI * 2 + 0.26; lg2.beginPath(); lg2.arc(128 + Math.cos(a2) * 70, 128 + Math.sin(a2) * 70, 10, 0, Math.PI * 2); lg2.fill(); }
          const lcTex = new THREE.CanvasTexture(lcCv); lcTex.colorSpace = THREE.SRGBColorSpace;
          const lcMat = new THREE.MeshStandardMaterial({ map: lcTex, transparent: true, alphaTest: 0.35, roughness: 0.9 });
          const doily = new THREE.Mesh(new THREE.CircleGeometry(0.44, 36), lcMat);
          doily.rotation.x = -Math.PI / 2; doily.rotation.z = 0.5; doily.position.set(0.46, TY + 0.006, 0.02); sg.add(doily);
        }
        const plateMat = new THREE.MeshStandardMaterial({ color: 0xfffaf2, roughness: 0.38 });
        const pinkPlate = new THREE.MeshStandardMaterial({ color: 0xffe4ea, roughness: 0.4 });
        const mkPlate = (px, pz, r, mt) => { const p = new THREE.Mesh(new THREE.CylinderGeometry(r, r * 0.86, 0.03, 24), mt || plateMat); p.position.set(px, TY + 0.02, pz); sg.add(p); return p; };
        /* ① 유리병 사탕 (뒤쪽 왼편 · 파스텔 뚜껑 + 알록달록 사탕) */
        {
          const jx = -0.50, jz = -0.42;
          const glassMat = new THREE.MeshStandardMaterial({ color: 0xe6f4ff, roughness: 0.1, transparent: true, opacity: 0.34, depthWrite: false });
          const jar = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.125, 0.30, 20), glassMat); jar.position.set(jx, TY + 0.17, jz); sg.add(jar);
          const base = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.03, 20), glassMat); base.position.set(jx, TY + 0.015, jz); sg.add(base);
          const candyCols = [0xff8fb0, 0xffd166, 0x8fe3c0, 0x9fc7ff, 0xc9a7ff, 0xffa36e];
          const cMat = candyCols.map((cc) => new THREE.MeshStandardMaterial({ color: cc, roughness: 0.45 }));
          for (let i = 0; i < 16; i++) {
            const a2 = i * 2.39, rr = 0.045 + (i % 3) * 0.03;
            const cd = new THREE.Mesh(new THREE.SphereGeometry(0.042, 10, 8), cMat[i % cMat.length]);
            cd.position.set(jx + Math.cos(a2) * rr * 1.5, TY + 0.06 + (i % 4) * 0.045, jz + Math.sin(a2) * rr * 1.5);
            cd.scale.set(1, 0.86, 1); sg.add(cd);
          }
          const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.045, 20), new THREE.MeshStandardMaterial({ color: 0xf7a8c0, roughness: 0.5 })); lid.position.set(jx, TY + 0.34, jz); sg.add(lid);
          const knob = new THREE.Mesh(new THREE.SphereGeometry(0.042, 12, 10), new THREE.MeshStandardMaterial({ color: 0xffe08a, roughness: 0.45 })); knob.position.set(jx, TY + 0.39, jz); sg.add(knob);
        }
        /* ② 쿠키 · 과자 접시 (앞쪽 왼편 · 체크 매트 위 · 초코칩 쿠키 + 버터 과자) */
        {
          const cx0 = -0.22, cz0 = 0.34; mkPlate(cx0, cz0, 0.27);
          const cookieMat = new THREE.MeshStandardMaterial({ color: 0xd9a86a, roughness: 0.85 });
          const chipMat = new THREE.MeshStandardMaterial({ color: 0x5a3418, roughness: 0.7 });
          [[-0.07, 0.02, 0.01, 0.2], [0.05, 0.02, -0.06, 0.9], [0.02, 0.05, 0.07, 0.4]].forEach(([ox, oy, oz, ry], i) => {
            const ck = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.026, 16), cookieMat); ck.position.set(cx0 + ox, TY + 0.045 + oy, cz0 + oz); ck.rotation.y = ry; sg.add(ck);
            for (let k = 0; k < 4; k++) { const chip = new THREE.Mesh(new THREE.SphereGeometry(0.013, 6, 5), chipMat); chip.position.set(cx0 + ox + Math.cos(k * 1.7 + i) * 0.042, TY + 0.06 + oy, cz0 + oz + Math.sin(k * 1.7 + i) * 0.042); sg.add(chip); }
          });
          /* 바삭한 과자(스낵) — 납작한 크래커와 길쭉한 버터 쿠키 스틱 */
          const snackMat = new THREE.MeshStandardMaterial({ color: 0xf3c56f, roughness: 0.7 });
          const snackDk = new THREE.MeshStandardMaterial({ color: 0xe2a94f, roughness: 0.75 });
          [[0.13, 0.045, -0.12, 0.5, snackMat], [0.14, 0.045, -0.08, 0.62, snackDk], [0.11, 0.045, -0.10, 0.35, snackMat]].forEach(([ox, oy, oz, ry, mt]) => {
            const stk = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.03, 0.19), mt); stk.position.set(cx0 + ox, TY + oy, cz0 + oz); stk.rotation.y = ry; stk.rotation.x = 0.06; sg.add(stk);
          });
          const cracker = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.028, 0.11), snackDk); cracker.position.set(cx0 - 0.03, TY + 0.10, cz0 - 0.01); cracker.rotation.y = 0.6; sg.add(cracker);
          for (let i = 0; i < 9; i++) { const hole = new THREE.Mesh(new THREE.SphereGeometry(0.008, 5, 4), chipMat); hole.position.set(cx0 - 0.03 + Math.cos(i * 2.3) * 0.03, TY + 0.115, cz0 - 0.01 + Math.sin(i * 2.3) * 0.03); sg.add(hole); }
        }
        /* ③ 마카롱 접시 (오른쪽 앞 · 레이스 도일리 위 · 핑크·민트·레몬 3색) */
        {
          const mx0 = 0.44, mz0 = 0.30; mkPlate(mx0, mz0, 0.21, pinkPlate);
          const mCols = [0xffb3c7, 0xa8e6cf, 0xffe08a];
          const creamMat = new THREE.MeshStandardMaterial({ color: 0xfffaf0, roughness: 0.6 });
          [[-0.065, 0.02, 0.0, 1.0, 0.4], [0.055, 0.02, -0.045, 0.95, 1.1], [0.02, 0.08, 0.055, 0.85, 0.2]].forEach(([ox, oy, oz, sc, ry], i) => {
            const g = new THREE.Group(); g.position.set(mx0 + ox, TY + 0.045 + oy, mz0 + oz); g.rotation.y = ry; g.scale.setScalar(sc);
            const mt = new THREE.MeshStandardMaterial({ color: mCols[i], roughness: 0.55 });
            const bot = new THREE.Mesh(new THREE.SphereGeometry(0.058, 14, 10), mt); bot.scale.set(1, 0.5, 1); bot.position.y = 0.02; g.add(bot);
            const fill = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.022, 14), creamMat); fill.position.y = 0.052; g.add(fill);
            const top = new THREE.Mesh(new THREE.SphereGeometry(0.058, 14, 10), mt); top.scale.set(1, 0.5, 1); top.position.y = 0.083; g.add(top);
            sg.add(g);
          });
        }
        /* ④ 도넛 접시 (뒤쪽 오른편 · 핑크 글레이즈 + 스프링클) */
        {
          const dx0 = 0.40, dz0 = -0.52; mkPlate(dx0, dz0, 0.23, pinkPlate);
          const doughMat = new THREE.MeshStandardMaterial({ color: 0xe9b56f, roughness: 0.75 });
          const glazeMat = new THREE.MeshStandardMaterial({ color: 0xff9ec2, roughness: 0.4 });
          const mkDonut = (ox, oz, tilt) => {
            const g = new THREE.Group(); g.position.set(dx0 + ox, TY + 0.075, dz0 + oz); g.rotation.x = tilt; g.rotation.y = ox * 3;
            const d0 = new THREE.Mesh(new THREE.TorusGeometry(0.082, 0.044, 12, 22), doughMat); d0.rotation.x = Math.PI / 2; g.add(d0);
            const gl = new THREE.Mesh(new THREE.TorusGeometry(0.084, 0.03, 10, 22), glazeMat); gl.rotation.x = Math.PI / 2; gl.position.y = 0.026; g.add(gl);
            const spCols = [0xffffff, 0xffe066, 0x8fd3ff, 0x9be6b8, 0xff6b8a];
            for (let k = 0; k < 7; k++) { const a2 = k * 0.9 + ox * 5; const sp = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.012, 0.012), new THREE.MeshStandardMaterial({ color: spCols[k % spCols.length], roughness: 0.5 })); sp.position.set(Math.cos(a2) * 0.082, 0.055, Math.sin(a2) * 0.082); sp.rotation.y = a2; g.add(sp); }
            sg.add(g);
          };
          mkDonut(-0.06, 0.03, 0.05); mkDonut(0.07, -0.05, 0.22);
        }
        /* ⑤ 딸기 케이크 (앞쪽 가운데 · 작은 원형 딸기 생크림 케이크) */
        {
          const kx = 0.03, kz = 0.78; mkPlate(kx, kz, 0.18, plateMat);
          const sponge = new THREE.MeshStandardMaterial({ color: 0xf2d391, roughness: 0.8 });
          const cream = new THREE.MeshStandardMaterial({ color: 0xfffdf7, roughness: 0.55 });
          const lay1 = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.05, 20), sponge); lay1.position.set(kx, TY + 0.055, kz); sg.add(lay1);
          const lay2 = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.035, 20), cream); lay2.position.set(kx, TY + 0.098, kz); sg.add(lay2);
          const lay3 = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.045, 20), sponge); lay3.position.set(kx, TY + 0.138, kz); sg.add(lay3);
          const frost = new THREE.Mesh(new THREE.CylinderGeometry(0.142, 0.142, 0.03, 20), cream); frost.position.set(kx, TY + 0.175, kz); sg.add(frost);
          const strawMat = new THREE.MeshStandardMaterial({ color: 0xff5a6e, roughness: 0.45 });
          const leafMat = new THREE.MeshStandardMaterial({ color: 0x4f9a55, roughness: 0.8 });
          [[0, 0.06], [0.085, -0.03], [-0.075, -0.05], [-0.02, -0.095], [0.06, 0.06]].forEach(([ox, oz], i) => {
            const sb = new THREE.Mesh(new THREE.ConeGeometry(0.032, 0.07, 10), strawMat); sb.rotation.x = Math.PI; sb.position.set(kx + ox, TY + 0.225 + (i === 0 ? 0.02 : 0), kz + oz); sg.add(sb);
            const lf = new THREE.Mesh(new THREE.SphereGeometry(0.016, 6, 5), leafMat); lf.scale.set(1.5, 0.4, 0.8); lf.position.set(kx + ox + 0.015, TY + 0.265 + (i === 0 ? 0.02 : 0), kz + oz); sg.add(lf);
          });
        }
        /* ⑥ 머그잔 (민트 파스텔 · 따뜻한 코코아) — 가운데 왼편 */
        {
          const mx = -0.42, mz = 0.02;
          const mugMat = new THREE.MeshStandardMaterial({ color: 0xa8e6cf, roughness: 0.45 });
          const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.062, 0.115, 16), mugMat); mug.position.set(mx, TY + 0.06, mz); sg.add(mug);
          const cocoa = new THREE.Mesh(new THREE.CylinderGeometry(0.064, 0.064, 0.012, 14), new THREE.MeshStandardMaterial({ color: 0x7a4a2a, roughness: 0.35 })); cocoa.position.set(mx, TY + 0.113, mz); sg.add(cocoa);
          const hd = new THREE.Mesh(new THREE.TorusGeometry(0.038, 0.012, 6, 12, Math.PI), mugMat); hd.rotation.z = -Math.PI / 2; hd.position.set(mx + 0.078, TY + 0.065, mz); sg.add(hd);
        }
        /* ⑦ 빨대 컵 (오른쪽 · 파스텔 블루 음료 + 핑크 빨대) */
        {
          const sx = 0.80, sz = -0.06;
          const cupMat = new THREE.MeshStandardMaterial({ color: 0xd8f0ff, roughness: 0.25, transparent: true, opacity: 0.82 });
          const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.058, 0.24, 18), cupMat); cup.position.set(sx, TY + 0.12, sz); sg.add(cup);
          const drink = new THREE.Mesh(new THREE.CylinderGeometry(0.066, 0.056, 0.19, 16), new THREE.MeshStandardMaterial({ color: 0xffc7d9, roughness: 0.35 })); drink.position.set(sx, TY + 0.10, sz); sg.add(drink);
          const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.02, 18), new THREE.MeshStandardMaterial({ color: 0xfff3f7, roughness: 0.45 })); lid.position.set(sx, TY + 0.245, sz); sg.add(lid);
          const straw = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.36, 8), new THREE.MeshStandardMaterial({ color: 0xff8fb0, roughness: 0.45 })); straw.position.set(sx + 0.03, TY + 0.40, sz); straw.rotation.z = -0.22; sg.add(straw);
        }
        /* ⑧ 미니 화분 (왼쪽 · 아담한 다육이) */
        {
          const px0 = -0.86, pz0 = -0.06;
          const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.065, 0.12, 14), new THREE.MeshStandardMaterial({ color: 0xe7a27c, roughness: 0.8 })); pot.position.set(px0, TY + 0.06, pz0); sg.add(pot);
          const soil = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.015, 12), new THREE.MeshStandardMaterial({ color: 0x5b3a26, roughness: 0.9 })); soil.position.set(px0, TY + 0.118, pz0); sg.add(soil);
          const leafA = new THREE.MeshStandardMaterial({ color: 0x5aa86a, roughness: 0.85 });
          const leafB = new THREE.MeshStandardMaterial({ color: 0x7cc78a, roughness: 0.85 });
          [[0, 0, 0.06, 0.07], [0.045, 0.02, 0.05, 0.05], [-0.045, 0.015, 0.05, 0.05], [0.01, -0.045, 0.048, 0.05], [-0.02, -0.035, 0.062, 0.045]].forEach(([ox, oz, oy, rr], i) => {
            const lf = new THREE.Mesh(new THREE.SphereGeometry(rr, 10, 8), i % 2 ? leafA : leafB); lf.scale.set(1, 1.15, 1); lf.position.set(px0 + ox, TY + 0.13 + oy, pz0 + oz); sg.add(lf);
          });
        }
        /* ⑨ 흩뿌린 랩 사탕 2개 (테이블 포인트) */
        [[0.14, 0.12, 0xffb3c7], [-0.64, -0.22, 0xffe08a]].forEach(([ox, oz, cc]) => {
          const w = new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), new THREE.MeshStandardMaterial({ color: cc, roughness: 0.45 })); w.position.set(ox, TY + 0.03, oz); w.scale.set(1.3, 0.8, 1); sg.add(w);
        });
        sg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        attic.add(sg);
        /* 북쪽 벽 '🧁 간식 코너' 작은 간판 (코코아 팻말 옆 · am49 문구를 홈카페 간식으로) */
        const snackSignTex = _textTex(384, 144, (c) => {
          c.fillStyle = '#2c1d14'; c.fillRect(0, 0, 384, 144);
          c.strokeStyle = '#f2b95a'; c.lineWidth = 6; c.strokeRect(5, 5, 374, 134);
          c.fillStyle = '#ffe6b8'; c.font = '900 50px ' + KFONT; c.textAlign = 'center'; c.fillText('🧁 간식 코너', 192, 70);
          c.fillStyle = '#e9c59a'; c.font = '700 23px ' + KFONT; c.fillText('과자 · 쿠키 · 마카롱 · 도넛', 192, 112);
        });
        const snackSign = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.56), new THREE.MeshBasicMaterial({ map: snackSignTex, toneMapped: false }));
        snackSign.position.set(SNX, 1.85, SNZ + 0.05); attic.add(snackSign);
        atticCozy.snack = { group: sg, pos: new THREE.Vector3(SNX, AY, SNZc), top: AY + 0.92 };
        world.atticSnackCorner = atticCozy.snack;
      }

      /* ---- am41 — 레트로 노래방 기계 + 마이크 스탠드 (북동쪽 구석) ---- */
      {
        /* am42 — 윤승 님 "노래방 기계는 약간 작업실처럼 사무실에 두면 더 낫겠다": 쉼터 구석 → ESN 사무실 안쪽 남서 구석(작업실/연습실 느낌)으로 이동 */
        const KX = -17.2, KZ = 18.55;   // am56 — 찜질방 입구(서쪽 벽) 앞을 비키도록 남쪽 벽 노래방 전광판 아래로 이동(구 -20.8, 17.3)
        const kg = new THREE.Group(); kg.name = 'atticKaraoke'; kg.position.set(KX, 0, KZ);
        kg.rotation.y = Math.atan2(0.5 - KX, 6.0 - KZ);     // 사무실 안쪽(중앙)을 바라본다
        /* 본체 (레트로 레드-브라운 캐비닛) */
        const kBodyMat = new THREE.MeshStandardMaterial({ color: 0x8a3b34, roughness: 0.55 });
        const kTrimMat = new THREE.MeshStandardMaterial({ color: 0x2c1c18, roughness: 0.6 });
        const kCream = new THREE.MeshStandardMaterial({ color: 0xf3e2c4, roughness: 0.6 });
        const kBody = new THREE.Mesh(new THREE.BoxGeometry(1.15, 1.3, 0.62), kBodyMat); kBody.position.y = 0.65; kg.add(kBody);
        const kBase = new THREE.Mesh(new THREE.BoxGeometry(1.22, 0.12, 0.7), kTrimMat); kBase.position.y = 0.06; kg.add(kBase);
        const kTop = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.1, 0.68), kCream); kTop.position.y = 1.35; kg.add(kTop);
        /* 반짝이는 화면 (TJ · 100점! 감성) */
        const kScrTex = _textTex(512, 288, (c) => {
          const gr = c.createLinearGradient(0, 0, 512, 288); gr.addColorStop(0, '#12245a'); gr.addColorStop(0.55, '#2a57c4'); gr.addColorStop(1, '#7a35c8');
          c.fillStyle = gr; c.fillRect(0, 0, 512, 288);
          c.fillStyle = 'rgba(255,255,255,.12)'; for (let i = 0; i < 8; i++) c.fillRect(0, 30 * i + (i % 2 ? 8 : 0), 512, 3);
          c.fillStyle = '#ffe066'; c.font = '900 96px ' + KFONT; c.textAlign = 'center'; c.fillText('TJ', 256, 118);
          c.fillStyle = '#fff6d8'; c.font = '900 52px ' + KFONT; c.fillText('100점! 🎤', 256, 196);
          c.fillStyle = '#b9e7ff'; c.font = '700 28px ' + KFONT; c.fillText('♪ 오늘도 한 곡 뽑자 ♪', 256, 250);
          for (let i = 0; i < 5; i++) { c.fillStyle = ['#ffd166', '#ef476f', '#06d6a0', '#4cc9f0', '#f78c6b'][i]; c.fillRect(96 + i * 68, 206, 52, 8); }
        });
        const kScreenMat = new THREE.MeshBasicMaterial({ map: kScrTex, toneMapped: false });
        const kScreen = new THREE.Mesh(new THREE.PlaneGeometry(0.82, 0.46), kScreenMat); kScreen.position.set(0, 1.0, 0.315); kg.add(kScreen);
        const kScrGlowMat = new THREE.SpriteMaterial({ map: glowTex, color: 0x6fa8ff, transparent: true, opacity: 0.32, blending: THREE.AdditiveBlending, depthWrite: false });
        const kScrGlow = new THREE.Sprite(kScrGlowMat); kScrGlow.position.set(0, 1.0, 0.36); kScrGlow.scale.set(1.7, 1.3, 1); kg.add(kScrGlow);
        /* 스피커 그릴 2개 + 버튼 줄 + 동전구멍 */
        for (const sx of [-0.28, 0.28]) {
          const spk = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.04, 18), kTrimMat); spk.rotation.x = Math.PI / 2; spk.position.set(sx, 0.42, 0.32); kg.add(spk);
          const spkIn = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.045, 18), new THREE.MeshStandardMaterial({ color: 0x4a3a36, roughness: 0.8 })); spkIn.rotation.x = Math.PI / 2; spkIn.position.set(sx, 0.42, 0.325); kg.add(spkIn);
        }
        for (let i = 0; i < 4; i++) {
          const btn = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.05, 0.03), new THREE.MeshBasicMaterial({ color: [0xffd166, 0xef476f, 0x06d6a0, 0x4cc9f0][i] }));
          btn.position.set(-0.18 + i * 0.12, 0.66, 0.325); kg.add(btn);
        }
        const coin = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.04, 0.03), new THREE.MeshBasicMaterial({ color: 0x111111 })); coin.position.set(0.38, 0.66, 0.325); kg.add(coin);
        /* 위쪽 '노래방' 미니 간판 */
        const kSignTex = _textTex(384, 96, (c) => {
          c.fillStyle = '#1c1226'; c.fillRect(0, 0, 384, 96);
          c.strokeStyle = '#ff9de2'; c.lineWidth = 6; c.strokeRect(4, 4, 376, 88);
          c.fillStyle = '#ffe066'; c.font = '900 52px ' + KFONT; c.textAlign = 'center'; c.fillText('♪ 노래방 ♪', 192, 66);
        });
        const kSign = new THREE.Mesh(new THREE.PlaneGeometry(0.86, 0.22), new THREE.MeshBasicMaterial({ map: kSignTex, toneMapped: false })); kSign.position.set(0, 1.53, 0.2); kg.add(kSign);
        /* 마이크 스탠드 (기계 앞 오른쪽) */
        const ms = new THREE.Group(); ms.position.set(0.9, 0, 0.55); kg.add(ms);
        const msBase = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.24, 0.06, 16), kTrimMat); msBase.position.y = 0.03; ms.add(msBase);
        const msPole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 1.25, 8), new THREE.MeshStandardMaterial({ color: 0xb8c0cc, roughness: 0.3, metalness: 0.6 })); msPole.position.y = 0.66; ms.add(msPole);
        const micHead = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 10), new THREE.MeshStandardMaterial({ color: 0x3a3f4a, roughness: 0.5 })); micHead.position.set(0, 1.36, 0.06); ms.add(micHead);
        const micGrip = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.035, 0.2, 10), new THREE.MeshStandardMaterial({ color: 0x22262e, roughness: 0.5 })); micGrip.position.set(0, 1.24, 0.03); micGrip.rotation.x = 0.35; ms.add(micGrip);
        const micTip = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff5d8f })); micTip.position.set(0, 1.44, 0.09); ms.add(micTip);
        attic.add(kg);
        atticCozy.karaoke = { group: kg, pos: new THREE.Vector3(KX, AY, KZ), screenMat: kScreenMat, glowMat: kScrGlowMat, top: AY + 1.6 };
        world.atticKaraoke = atticCozy.karaoke;
      }

      /* ---- am43 — 🎤 노래방 전광판 (남쪽 벽 · 노래방 기계 바로 위/뒤 · 사내 안내판 오른쪽 ~ 흰 냉장고 왼쪽 빈 벽) ----
         윤승 님 "노래방은 여기에 전광판 달아 주고, 전광판 영상에 카툰 영상 뜨게 해 줘":
         · 화면 텍스처는 main.js 가 채운다 — CARTOON 은 tv_cartoon_karaoke.mp4 VideoTexture(무음 루프),
           그 밖의 곡은 공식 썸네일 + 곡 제목 노래방 타이틀 카드. */
      {
        /* am45 — 윤승 님 "전광판 살짝만 내려서 안내판이랑 평행": 안내판(y=5.6 중심)과 높이를 정확히 맞춤 (6.45 → 5.6) */
        const TVX = -17.4, TVY = 5.6, TVZ = AD / 2 - 0.07;
        const tvw = 5.2, tvh = 2.925;                    // 16:9 가로형
        const ktv = new THREE.Group(); ktv.name = 'atticKaraokeTv'; ktv.position.set(TVX, TVY, TVZ); ktv.rotation.y = Math.PI;
        const kFrame = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.44, tvh + 0.44, 0.16), new THREE.MeshStandardMaterial({ color: 0x2c1c18, roughness: 0.6 }));
        ktv.add(kFrame);
        const kTrim = new THREE.Mesh(new THREE.BoxGeometry(tvw + 0.2, tvh + 0.2, 0.19), new THREE.MeshStandardMaterial({ color: 0xffd166, roughness: 0.38, metalness: 0.45, emissive: 0x6a4a10, emissiveIntensity: 0.45 }));
        kTrim.position.z = 0.015; ktv.add(kTrim);
        const ktvCv = document.createElement('canvas'); ktvCv.width = 1024; ktvCv.height = 576;
        const ktvTex = new THREE.CanvasTexture(ktvCv); ktvTex.colorSpace = THREE.SRGBColorSpace; ktvTex.anisotropy = 4;
        const ktvMat = new THREE.MeshBasicMaterial({ map: ktvTex, toneMapped: false });
        const ktvScreen = new THREE.Mesh(new THREE.PlaneGeometry(tvw, tvh), ktvMat); ktvScreen.position.z = 0.12; ktvScreen.userData.atticKaraokeTvScreen = true; ktv.add(ktvScreen);
        /* 위쪽 미니 네온 간판 '♪ 노래방 전광판 ♪' */
        const ktvSignTex = _textTex(640, 96, (c) => {
          c.fillStyle = '#1c1226'; c.fillRect(0, 0, 640, 96);
          c.strokeStyle = '#ff9de2'; c.lineWidth = 6; c.strokeRect(4, 4, 632, 88);
          c.fillStyle = '#ffe066'; c.font = '900 50px ' + KFONT; c.textAlign = 'center'; c.textBaseline = 'middle';
          c.fillText('♪ 노래방 전광판 ♪', 320, 52);
        });
        const ktvSign = new THREE.Mesh(new THREE.PlaneGeometry(3.1, 0.46), new THREE.MeshBasicMaterial({ map: ktvSignTex, toneMapped: false }));
        ktvSign.position.set(0, tvh / 2 + 0.52, 0.10); ktv.add(ktvSign);
        /* 화면 완충(전구) 12개 — 노래방 전광판 느낌 */
        const ktvBulbMat = new THREE.MeshBasicMaterial({ color: 0xffe066, toneMapped: false });
        for (let i = 0; i < 12; i++) {
          const bx = -tvw / 2 - 0.02 + (tvw + 0.04) * (i / 11);
          for (const by of [tvh / 2 + 0.31, -tvh / 2 - 0.31]) {
            const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 6), ktvBulbMat);
            bulb.position.set(bx, by, 0.13); ktv.add(bulb);
          }
        }
        ktv.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        attic.add(ktv);
        world.atticKaraokeTv = { group: ktv, screen: ktvScreen, mat: ktvMat, canvas: ktvCv, ctx: ktvCv.getContext('2d'), tex: ktvTex, w: tvw, h: tvh, bulbs: ktvBulbMat, pos: new THREE.Vector3(TVX, AY + TVY, TVZ) };
        world.atticKaraokeTvPos = new THREE.Vector3(TVX, AY + TVY, TVZ);
      }

      /* ---- am42 — 🍊 6인용 코타츠 (침대 왼쪽 · 붕어빵/간식 코너 앞 · 6명이 원형으로 둘러앉는 겨울 감성) ----
         · 포근한 퀼트 이불 치마 + 따뜻한 원목 상판 + 위에는 귤 바구니 · 붕어빵 · 코코아 머그컵
         · 둘레 6자리 방석은 기존 마시멜로 방석(world.atticCushions)으로 추가 → [앉기] 인터랙션 그대로 사용 */
      {
        const KOX = 13.4, KOZ = -20.0;
        const ko = new THREE.Group(); ko.name = 'atticKotatsu'; ko.position.set(KOX, 0, KOZ);
        /* 패치워크 퀼트 이불 텍스처 */
        const quiltTex = _textTex(256, 256, (c) => {
          c.fillStyle = '#cf6a4e'; c.fillRect(0, 0, 256, 256);
          c.strokeStyle = 'rgba(255,236,214,.55)'; c.lineWidth = 3;
          for (let i = 0; i <= 8; i++) { c.beginPath(); c.moveTo(i * 32, 0); c.lineTo(i * 32, 256); c.stroke(); c.beginPath(); c.moveTo(0, i * 32); c.lineTo(256, i * 32); c.stroke(); }
          c.fillStyle = 'rgba(255,225,170,.55)';
          for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) if ((i + j) % 2 === 0) { c.beginPath(); c.arc(i * 32 + 16, j * 32 + 16, 4, 0, Math.PI * 2); c.fill(); }
        });
        quiltTex.wrapS = quiltTex.wrapT = THREE.RepeatWrapping; quiltTex.repeat.set(3, 1);
        /* 바닥 깔개 */
        const kRug = new THREE.Mesh(new THREE.CylinderGeometry(1.62, 1.66, 0.04, 36), new THREE.MeshStandardMaterial({ color: 0xf3e2c8, roughness: 0.96 }));
        kRug.position.y = 0.02; ko.add(kRug);
        /* 퀼트 이불 치마 (살짝 네모나게 · 자락 물결) */
        const qGeo = new THREE.CylinderGeometry(1.16, 1.40, 0.50, 36, 3, true);
        {
          const pa = qGeo.attributes.position;
          for (let i = 0; i < pa.count; i++) {
            const x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i);
            const th = Math.atan2(z, x); const k = 1 + 0.085 * Math.cos(th * 4);
            pa.setX(i, x * k); pa.setZ(i, z * k);
            if (y < -0.2) pa.setY(i, y + 0.03 * Math.sin(th * 6));
          }
          qGeo.computeVertexNormals();
        }
        const quilt = new THREE.Mesh(qGeo, new THREE.MeshStandardMaterial({ map: quiltTex, roughness: 0.94, side: THREE.DoubleSide }));
        quilt.position.y = 0.27; ko.add(quilt);
        const qTop = new THREE.Mesh(new THREE.CircleGeometry(1.17, 36), new THREE.MeshStandardMaterial({ color: 0xcf6a4e, roughness: 0.94 }));
        qTop.rotation.x = -Math.PI / 2; qTop.position.y = 0.515; qTop.scale.set(1.085, 1.085, 1); ko.add(qTop);
        /* 따뜻한 원목 상판 */
        const kWood = new THREE.MeshStandardMaterial({ color: 0x9a6a44, roughness: 0.62 });
        const kWoodDk = new THREE.MeshStandardMaterial({ color: 0x6f4527, roughness: 0.7 });
        const kTop = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.085, 1.18), kWood); kTop.position.y = 0.555; ko.add(kTop);
        const kEdge = new THREE.Mesh(new THREE.BoxGeometry(1.24, 0.035, 1.24), kWoodDk); kEdge.position.y = 0.515; ko.add(kEdge);
        /* 귤 바구니 */
        const basketMat = new THREE.MeshStandardMaterial({ color: 0xb98452, roughness: 0.85 });
        const bskt = new THREE.Mesh(new THREE.CylinderGeometry(0.21, 0.17, 0.13, 18, 1, true), basketMat); bskt.position.set(-0.28, 0.66, -0.22); bskt.material.side = THREE.DoubleSide; ko.add(bskt);
        const bskBase = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.02, 18), basketMat); bskBase.position.set(-0.28, 0.605, -0.22); ko.add(bskBase);
        const tangerineMat = new THREE.MeshStandardMaterial({ color: 0xff9a2e, roughness: 0.6 });
        [[-0.36, 0.685, -0.27], [-0.22, 0.685, -0.24], [-0.30, 0.685, -0.15], [-0.27, 0.745, -0.22], [-0.34, 0.745, -0.20], [-0.20, 0.745, -0.28]].forEach(([tx, ty, tz]) => {
          const t2 = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 9), tangerineMat); t2.position.set(tx, ty, tz); t2.scale.set(1, 0.92, 1); ko.add(t2);
        });
        /* 붕어빵 접시 */
        const plateMat = new THREE.MeshStandardMaterial({ color: 0xfdf6ea, roughness: 0.4 });
        const kPlate = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.16, 0.03, 20), plateMat); kPlate.position.set(0.24, 0.615, -0.22); ko.add(kPlate);
        const bbMat = new THREE.MeshStandardMaterial({ color: 0xd9a04a, roughness: 0.72 });
        const mkBB = (px, pz, ry) => {
          const b = new THREE.Group(); b.position.set(px, 0.645, pz); b.rotation.y = ry;
          const body2 = new THREE.Mesh(new THREE.SphereGeometry(0.062, 12, 8), bbMat); body2.scale.set(1.85, 0.42, 0.82); b.add(body2);
          const t3 = new THREE.Mesh(new THREE.ConeGeometry(0.052, 0.1, 8), bbMat); t3.rotation.z = Math.PI / 2; t3.position.x = 0.13; t3.scale.set(1, 1, 0.5); b.add(t3);
          ko.add(b);
        };
        mkBB(0.2, -0.19, 0.35); mkBB(0.28, -0.26, -0.5);
        /* 코코아 머그컵 2개 */
        const mugMat = new THREE.MeshStandardMaterial({ color: 0xfff7ee, roughness: 0.35 });
        const cocoaMat = new THREE.MeshStandardMaterial({ color: 0x7a4a2a, roughness: 0.4 });
        const mkMug = (px, pz) => {
          const mg = new THREE.Group(); mg.position.set(px, 0.598, pz);
          const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.05, 0.11, 16), mugMat); cup.position.y = 0.055; mg.add(cup);
          const co = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.052, 0.012, 14), cocoaMat); co.position.y = 0.105; mg.add(co);
          const hd = new THREE.Mesh(new THREE.TorusGeometry(0.032, 0.011, 6, 12, Math.PI), mugMat); hd.rotation.z = -Math.PI / 2; hd.position.set(-0.062, 0.06, 0); mg.add(hd);
          ko.add(mg);
        };
        mkMug(0.26, 0.22); mkMug(-0.24, 0.25);
        ko.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        attic.add(ko);
        world.atticKotatsu = { group: ko, pos: new THREE.Vector3(KOX, AY, KOZ), top: AY + 0.6, seats: [] };
        atticCozy.kotatsu = world.atticKotatsu;
        /* 둘레 6자리 방석 (기존 방석과 같은 [앉기] 인터랙션 · 테이블 중앙을 바라본다) */
        for (let i = 0; i < 6; i++) {
          const ang = (i / 6) * Math.PI * 2 + Math.PI / 6;
          const sx = KOX + Math.cos(ang) * 1.98, sz = KOZ + Math.sin(ang) * 1.98;
          _buildCushion(sx, sz, i + 1, false);
          const cc = world.atticCushions[world.atticCushions.length - 1];
          cc.seat.yaw = Math.atan2(KOX - sx, KOZ - sz);
          cc.kotatsu = true;
          world.atticKotatsu.seats.push(cc.idx);
        }
      }

      /* ---- ④ 폭신한 니트 쿠션 & 작은 책 더미 (북서쪽 바닥 구석) ---- */
      {
        /* 니트 결 텍스처 — 색은 머티리얼 color 로 */
        const knitCv = document.createElement('canvas'); knitCv.width = knitCv.height = 64;
        const kg = knitCv.getContext('2d');
        kg.fillStyle = '#ffffff'; kg.fillRect(0, 0, 64, 64);
        for (let x = 0; x < 64; x += 8) {
          kg.fillStyle = 'rgba(0,0,0,0.14)'; kg.fillRect(x, 0, 3, 64);
          kg.fillStyle = 'rgba(255,255,255,0.6)'; kg.fillRect(x + 4, 0, 2, 64);
        }
        for (let y = 0; y < 64; y += 10) { kg.fillStyle = 'rgba(0,0,0,0.06)'; kg.fillRect(0, y, 64, 2); }
        const knitTex = new THREE.CanvasTexture(knitCv); knitTex.wrapS = knitTex.wrapT = THREE.RepeatWrapping; knitTex.colorSpace = THREE.SRGBColorSpace; knitTex.anisotropy = 4;
        const cg = new THREE.Group(); cg.name = 'atticKnitCushions'; cg.position.set(-11.4, 0, -17.0);
        const mkKnit = (hex) => new THREE.MeshStandardMaterial({ map: knitTex, color: hex, roughness: 0.98 });
        /* 바닥에 놓인 둥근 쿠션 1 — 크림 */
        const c1 = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.6, 0.28, 20), mkKnit(0xf3e6cf)); c1.position.set(0, 0.16, 0); cg.add(c1);
        const c1t = new THREE.Mesh(new THREE.SphereGeometry(0.56, 20, 10), mkKnit(0xf3e6cf)); c1t.scale.set(1, 0.3, 1); c1t.position.set(0, 0.29, 0); cg.add(c1t);
        /* 기대어 놓은 쿠션 2 — 테라코타 */
        const c2 = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.92, 0.26), mkKnit(0xc8724f)); c2.position.set(0.92, 0.48, -0.28); c2.rotation.set(-0.22, 0.35, 0.08); cg.add(c2);
        /* 작게 놓인 쿠션 3 — 세이지 */
        const c3 = new THREE.Mesh(new THREE.SphereGeometry(0.42, 18, 12), mkKnit(0x8fae8e)); c3.scale.set(1, 0.52, 1); c3.position.set(-0.66, 0.22, 0.62); c3.rotation.y = 0.5; cg.add(c3);
        attic.add(cg);
        atticCozy.cushions = { group: cg, pos: new THREE.Vector3(-11.4, AY, -17.0) };
        world.atticKnitCushions = atticCozy.cushions;
        /* 작은 책 더미 — 4권 소당 + 1권 기대어 */
        const bg = new THREE.Group(); bg.name = 'atticBooks'; bg.position.set(-8.85, 0, -15.9);
        const bookDefs = [
          [0.46, 0.075, 0.34, 0x7a93b8, 0.12], [0.44, 0.06, 0.32, 0xc48b74, -0.18], [0.42, 0.085, 0.3, 0xe8dcc0, 0.3], [0.4, 0.055, 0.29, 0x5f7f6c, -0.06],
        ];
        let by = 0.03;
        for (const [bw, bh, bd, col, yaw] of bookDefs) {
          const bk = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, bd), new THREE.MeshStandardMaterial({ color: col, roughness: 0.85 }));
          bk.position.set(0, by + bh / 2, 0); bk.rotation.y = yaw; bg.add(bk);
          /* 책장(하옅색) — 한쪽 면 */
          const pg = new THREE.Mesh(new THREE.BoxGeometry(bw * 0.92, bh * 0.72, bd * 0.9), new THREE.MeshStandardMaterial({ color: 0xf7efe0, roughness: 0.9 }));
          pg.position.set(0.01, by + bh / 2, 0.005); pg.rotation.y = yaw; bg.add(pg);
          by += bh;
        }
        const lean = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.06, 0.3), new THREE.MeshStandardMaterial({ color: 0x8f6a4f, roughness: 0.85 }));
        lean.position.set(0.52, 0.2, 0.2); lean.rotation.set(0.1, 0.5, 0.85); bg.add(lean);
        attic.add(bg);
        atticCozy.books = { group: bg, pos: new THREE.Vector3(-8.85, AY, -15.9) };
        world.atticBooks = atticCozy.books;
      }

      /* ---- 🎹 am91 (2027-01-01) — 다락방 구석 미니 작곡 코너: 건반 + 통기타 + 악보 노트 (포스트잇·메모 게시판 없음)
         · 쉼터 북동쪽 빈 구석(간식 코너·코타츠 ↔ 침대 사이 · 북벽 앞 x≈19.9, z≈-25.2) — 기존 가구·동선과 겹치지 않는다
         · 건반/기타/악보 노트를 톡하거나 가까이 가면 [🎹 피아노 치기] 버튼 → #attic-piano-modal */
      {
        const MX = 19.9, MZ = -25.2;
        const mg = new THREE.Group(); mg.name = 'atticMusicCorner'; mg.position.set(MX, 0, MZ);
        const mWalnut = new THREE.MeshStandardMaterial({ color: 0x5a3620, roughness: 0.72 });
        const mWalnutDk = new THREE.MeshStandardMaterial({ color: 0x3a2212, roughness: 0.78 });
        const mIvory = new THREE.MeshStandardMaterial({ color: 0xf8f4ea, roughness: 0.5, emissive: 0xfff2dc, emissiveIntensity: 0.32 });
        const mBlackKey = new THREE.MeshStandardMaterial({ color: 0x1b1512, roughness: 0.5 });
        const mBrass = new THREE.MeshStandardMaterial({ color: 0xe6c068, roughness: 0.35, metalness: 0.55, emissive: 0x4a3208, emissiveIntensity: 0.4 });
        const mSpruce = new THREE.MeshStandardMaterial({ color: 0xd79a52, roughness: 0.62, emissive: 0x3a2410, emissiveIntensity: 0.28 });
        const mFelt = new THREE.MeshStandardMaterial({ color: 0xb3392f, roughness: 0.9 });
        const mString = new THREE.MeshStandardMaterial({ color: 0xe8dcc0, roughness: 0.4, emissive: 0x5a5040, emissiveIntensity: 0.35 });

        /* 악보 종이 텍스처 — 5선지 + 음표 (악보 노트·건반 악보대 공용) */
        const sheetTex = _textTex(512, 352, (c, w, h) => {
          c.fillStyle = '#fffdf4'; c.fillRect(0, 0, w, h);
          c.strokeStyle = '#d8cfb8'; c.lineWidth = 4; c.strokeRect(4, 4, w - 8, h - 8);
          c.strokeStyle = '#9a8f78'; c.lineWidth = 2;
          for (let sys = 0; sys < 3; sys++) {
            const y0 = 56 + sys * 104;
            for (let li = 0; li < 5; li++) { c.beginPath(); c.moveTo(26, y0 + li * 9); c.lineTo(w - 26, y0 + li * 9); c.stroke(); }
            /* 음표 몇 개: 머리(타원) + 기둥 */
            const notes = [[0, 3], [1, 1], [2, 4], [3, 2], [4, 3], [5, 0], [6, 2]];
            for (let ni = 0; ni < notes.length; ni++) {
              const nx = 70 + ni * 58 + (sys % 2) * 14, ny = y0 + notes[ni][1] * 9;
              c.fillStyle = '#2a2118'; c.beginPath(); c.ellipse(nx, ny, 7.5, 5.4, -0.35, 0, Math.PI * 2); c.fill();
              c.beginPath(); c.moveTo(nx + 7, ny); c.lineTo(nx + 7, ny - 30); c.stroke();
            }
          }
          c.fillStyle = '#b3392f'; c.font = '700 22px ' + KFONT; c.fillText('♪ 악보 노트', 26, 26);
        });

        /* ── ① 디지털 건반 (스탠드형 · C4~E5 흰건반 10개 + 검은건반 7개) ── */
        const pg = new THREE.Group(); pg.name = 'atticPiano'; pg.position.set(-0.1, 0, 0);
        {
          /* 다리 4 + 받침 · 뒤 패널 */
          for (const sx of [-0.62, 0.62]) for (const sz of [-0.15, 0.16]) {
            const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.05, 0.6, 10), mWalnutDk);
            leg.position.set(sx, 0.3, sz); pg.add(leg);
          }
          const backP = new THREE.Mesh(new THREE.BoxGeometry(1.34, 0.42, 0.06), mWalnutDk); backP.position.set(0, 0.56, -0.17); pg.add(backP);
          const cross = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.05, 0.06), mWalnut); cross.position.set(0, 0.18, 0.0); pg.add(cross);
          /* 건반 케이스 */
          const body = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.16, 0.46), mWalnut); body.position.set(0, 0.72, 0.05); pg.add(body);
          const topLid = new THREE.Mesh(new THREE.BoxGeometry(1.46, 0.025, 0.1), mWalnutDk); topLid.position.set(0, 0.805, -0.15); pg.add(topLid);
          const felt = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.018, 0.02), mFelt); felt.position.set(0, 0.806, -0.07); pg.add(felt);
          /* 흰건반 10개 */
          const KW = 0.132, KD = 0.27, KG = 0.004, KX0 = -(10 * (KW + KG) - KG) / 2 + KW / 2;
          for (let i = 0; i < 10; i++) {
            const wkey = new THREE.Mesh(new THREE.BoxGeometry(KW, 0.036, KD), mIvory);
            wkey.position.set(KX0 + i * (KW + KG), 0.815, 0.105); pg.add(wkey);
          }
          /* 검은건반 7개 (C# D# F# G# A# C# D#) */
          for (const i of [0, 1, 3, 4, 5, 7, 8]) {
            const bkey = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.048, 0.16), mBlackKey);
            bkey.position.set(KX0 + (i + 0.5) * (KW + KG), 0.834, 0.05); pg.add(bkey);
          }
          /* 악보대 (뒤쪽 위로 살짝 젖힌 받침 + 악보 한 장) */
          const rest = new THREE.Group(); rest.position.set(0, 0.84, -0.19); rest.rotation.x = -0.42; pg.add(rest);
          const restBoard = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.36, 0.03), mWalnutDk); restBoard.position.set(0, 0.17, 0.02); rest.add(restBoard);
          const restSheet = new THREE.Mesh(new THREE.PlaneGeometry(0.52, 0.3), new THREE.MeshBasicMaterial({ map: sheetTex, toneMapped: false })); restSheet.position.set(0, 0.18, 0.037); rest.add(restSheet);
          const restLip = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.035, 0.06), mWalnut); restLip.position.set(0, 0.01, 0.045); rest.add(restLip);
          /* 작은 골드 로고 */
          const logo = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.03, 0.012), mBrass); logo.position.set(0, 0.74, 0.282); pg.add(logo);
          /* 건반 앞 스툴(의자) */
          const stool = new THREE.Group(); stool.position.set(0, 0, 0.62); pg.add(stool);
          const seat = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.26, 0.07, 20), mFelt); seat.position.y = 0.46; stool.add(seat);
          const seatRim = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.025, 8, 22), mWalnut); seatRim.rotation.x = Math.PI / 2; seatRim.position.y = 0.45; stool.add(seatRim);
          for (const [lx, lz] of [[-0.18, -0.18], [0.18, -0.18], [-0.18, 0.18], [0.18, 0.18]]) {
            const sl = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.032, 0.44, 8), mWalnutDk); sl.position.set(lx, 0.22, lz); stool.add(sl);
          }
        }
        mg.add(pg);

        /* ── ② 통기타 (받침대에 세워 놓은 어쿠스틱 기타) ── */
        const gg = new THREE.Group(); gg.name = 'atticGuitar'; gg.position.set(-2.75, 0, 0.3); gg.rotation.y = 0.34; mg.add(gg);
        {
          /* 받침대 */
          const base = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.06, 0.34), mWalnutDk); base.position.y = 0.03; gg.add(base);
          const post = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.34, 8), mWalnut); post.position.set(0, 0.2, -0.13); gg.add(post);
          const cradle = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.05, 0.08), mWalnut); cradle.position.set(0, 0.12, 0.02); gg.add(cradle);
          const gb = new THREE.Group(); gb.position.set(0, 0, 0.04); gb.rotation.set(-0.1, 0, 0.07); gg.add(gb);
          /* 몸통(아래·위 두 개의 둥근 울림통 + 허리) */
          const lb = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.11, 26), mSpruce); lb.rotation.x = Math.PI / 2; lb.position.y = 0.38; gb.add(lb);
          const ub = new THREE.Mesh(new THREE.CylinderGeometry(0.215, 0.215, 0.11, 26), mSpruce); ub.rotation.x = Math.PI / 2; ub.position.y = 0.66; gb.add(ub);
          const waist = new THREE.Mesh(new THREE.BoxGeometry(0.43, 0.19, 0.11), mSpruce); waist.position.y = 0.52; gb.add(waist);
          const hole = new THREE.Mesh(new THREE.CylinderGeometry(0.078, 0.078, 0.118, 20), mWalnutDk); hole.rotation.x = Math.PI / 2; hole.position.set(0, 0.55, 0.002); gb.add(hole);
          const ring = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.012, 6, 22), mBrass); ring.position.set(0, 0.55, 0.06); gb.add(ring);
          const bridge = new THREE.Mesh(new THREE.BoxGeometry(0.21, 0.035, 0.025), mWalnutDk); bridge.position.set(0, 0.35, 0.06); gb.add(bridge);
          /* 넥 · 지판 · 헤드 · 튜닝 펙 */
          const neck = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.64, 0.055), mWalnutDk); neck.position.set(0, 1.1, 0.02); gb.add(neck);
          const fret = new THREE.Mesh(new THREE.BoxGeometry(0.078, 0.6, 0.02), mBlackKey); fret.position.set(0, 1.1, 0.054); gb.add(fret);
          const head = new THREE.Mesh(new THREE.BoxGeometry(0.125, 0.18, 0.05), mWalnut); head.position.set(0, 1.5, 0.02); gb.add(head);
          for (const sx of [-1, 1]) for (let ti = 0; ti < 3; ti++) {
            const peg = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.075, 8), mBrass);
            peg.rotation.z = Math.PI / 2; peg.position.set(sx * 0.1, 1.44 + ti * 0.06, 0.02); gb.add(peg);
          }
          /* 현 4줄 */
          for (let si = 0; si < 4; si++) {
            const str = new THREE.Mesh(new THREE.BoxGeometry(0.005, 1.12, 0.004), mString);
            str.position.set(-0.03 + si * 0.02, 0.9, 0.07); gb.add(str);
          }
          gb.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        }

        /* ── ③ 악보 노트 (작은 나무 악보 스탠드 위에 펼친 오선 노트) ── */
        const sg2 = new THREE.Group(); sg2.name = 'atticSheetStand'; sg2.position.set(2.15, 0, 0.42); sg2.rotation.y = -0.32; mg.add(sg2);
        {
          const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.03, 1.05, 8), mWalnut); pole.position.y = 0.525; sg2.add(pole);
          for (let li = 0; li < 3; li++) {
            const a = li * (Math.PI * 2 / 3) + 0.5;
            const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.46, 6), mWalnutDk);
            leg.position.set(Math.cos(a) * 0.17, 0.16, Math.sin(a) * 0.17); leg.rotation.z = Math.cos(a) * 0.72; leg.rotation.x = -Math.sin(a) * 0.72; sg2.add(leg);
          }
          const desk = new THREE.Group(); desk.position.set(0, 1.06, 0.05); desk.rotation.x = -0.36; sg2.add(desk);
          const board2 = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.46, 0.035), mWalnutDk); board2.position.y = 0.2; desk.add(board2);
          /* 펼친 악보 노트: 두 쪽을 한 장의 텍스처로 (가운데 접힘선) */
          const nbCv = document.createElement('canvas'); nbCv.width = 512; nbCv.height = 340;
          const nc = nbCv.getContext('2d');
          nc.fillStyle = '#fffdf4'; nc.fillRect(0, 0, 512, 340);
          nc.strokeStyle = '#cfc4aa'; nc.lineWidth = 6; nc.beginPath(); nc.moveTo(256, 4); nc.lineTo(256, 336); nc.stroke();
          nc.strokeStyle = '#a89c84'; nc.lineWidth = 2;
          for (const px of [24, 280]) {
            for (let sys2 = 0; sys2 < 2; sys2++) {
              const y0 = 78 + sys2 * 118;
              for (let li = 0; li < 5; li++) { nc.beginPath(); nc.moveTo(px + 6, y0 + li * 9); nc.lineTo(px + 196, y0 + li * 9); nc.stroke(); }
              for (let ni = 0; ni < 5; ni++) {
                const nx = px + 34 + ni * 36, ny = y0 + ((ni * 3 + sys2 + px) % 5) * 9;
                nc.fillStyle = '#2a2118'; nc.beginPath(); nc.ellipse(nx, ny, 6.5, 4.8, -0.35, 0, Math.PI * 2); nc.fill();
                nc.beginPath(); nc.moveTo(nx + 6, ny); nc.lineTo(nx + 6, ny - 26); nc.stroke();
              }
            }
          }
          nc.fillStyle = '#b3392f'; nc.font = '700 20px ' + KFONT; nc.fillText('♪', 30, 42); nc.fillText('♪', 288, 42);
          const nbTex = new THREE.CanvasTexture(nbCv); nbTex.colorSpace = THREE.SRGBColorSpace; nbTex.anisotropy = 4;
          const notebook = new THREE.Mesh(new THREE.PlaneGeometry(0.58, 0.38), new THREE.MeshBasicMaterial({ map: nbTex, toneMapped: false })); notebook.position.set(0, 0.2, 0.024); desk.add(notebook);
          const lip2 = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.035, 0.06), mWalnut); lip2.position.set(0, -0.04, 0.04); desk.add(lip2);
          /* 작은 연필 */
          const pencil = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.2, 6), new THREE.MeshStandardMaterial({ color: 0xf2c14e, roughness: 0.6, emissive: 0x4a3a10, emissiveIntensity: 0.3 }));
          pencil.rotation.z = 0.35; pencil.position.set(0.26, -0.015, 0.045); desk.add(pencil);
          sg2.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        }

        /* 3D 라벨 — 🎹 피아노 치기 (건반 위에 둥둥) */
        const lblTex = _textTex(512, 128, (c, w, h) => {
          c.clearRect(0, 0, w, h);
          c.fillStyle = 'rgba(24, 15, 10, 0.82)'; c.beginPath(); c.roundRect(6, 14, 500, 100, 50); c.fill();
          c.strokeStyle = '#ffd98a'; c.lineWidth = 6; c.beginPath(); c.roundRect(6, 14, 500, 100, 50); c.stroke();
          c.fillStyle = '#fff3d6'; c.font = '700 52px ' + KFONT; c.textAlign = 'center'; c.textBaseline = 'middle';
          c.fillText('🎹 피아노 치기', w / 2, h / 2 + 2);
        });
        const label = new THREE.Sprite(new THREE.SpriteMaterial({ map: lblTex, transparent: true, depthWrite: false }));
        label.position.set(-0.1, 1.95, 0.1); label.scale.set(1.56, 0.39, 1); label.renderOrder = 9;
        mg.add(label);

        mg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        attic.add(mg);
        world.atticMusicCorner = {
          group: mg, x: MX, z: MZ, pos: new THREE.Vector3(MX, AY, MZ), label,
          piano: { x: MX - 0.1, z: MZ + 0.05 }, guitar: { x: MX - 2.75, z: MZ + 0.3 }, notebook: { x: MX + 2.15, z: MZ + 0.42 },
          interact: { x: MX - 0.1, z: MZ + 0.3 },
        };
      }

      /* ---- am39 — 나무 받침대가 있는 독립형 해먹 4개 (서·동 벽 쪽으로 살짝 밀어 배치) ---- */
      const _buildFrameHammock = (side, idx, zc) => {
        /* 🛏️ am101 #29 — 윤승 님 "오두막 해먹 위치를 액자 바로 밑으로": 서·동 벽 액자(벽면 ±25.9) 바로 아래로 당김
           (기존 ±21.85 → ±24.35 · 기둥 받침 끝 24.85 로 벽 안쪽 여유 0.9m · 액자와 겹침 없음) */
        const xh = side * 24.35;
        const L = 4.1, yEnd = 2.55, sag = 1.05;
        const pz0 = zc - L / 2 - 0.1, pz1 = zc + L / 2 + 0.1;
        const grp = new THREE.Group(); grp.name = 'atticHammock' + idx;
        const postMat = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.8 });
        for (const pz of [pz0, pz1]) {
          const post = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.17, 2.9, 10), aTrimMat); post.position.set(xh, 1.45, pz); grp.add(post);
          const knob = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8), postMat); knob.position.set(xh, 2.98, pz); grp.add(knob);
          /* 바닥 받침 나무 (십자 받침) */
          const foot = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.1, 0.32), aTrimMat); foot.position.set(xh, 0.05, pz); grp.add(foot);
          const foot2 = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.1, 1.0), aTrimMat); foot2.position.set(xh, 0.05, pz); grp.add(foot2);
          const ring = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.03, 6, 12), aGold); ring.position.set(xh, yEnd + 0.07, pz); ring.rotation.y = Math.PI / 2; grp.add(ring);
        }
        const NS = 18, NW = 8;
        const hg = new THREE.BufferGeometry(); const pos = new Float32Array((NS + 1) * (NW + 1) * 3); let k = 0;
        /* am44 — 해먹 천·로프를 피벗(상단 마루 xh, yEnd, zc) 자식으로 넣어 피벗째 좌우(z축) 회전시킨다 */
        for (let is = 0; is <= NS; is++) {
          const s = is / NS; const z = -L / 2 + L * s;
          const sg = Math.sin(Math.PI * s);
          const yC = yEnd - sag * sg;
          const halfW = 0.34 + 0.36 * sg;
          for (let iw = 0; iw <= NW; iw++) {
            const w = iw / NW - 0.5;
            pos[k++] = w * 2 * halfW; pos[k++] = (yC - yEnd) + 0.42 * (w * w) * (0.5 + sg); pos[k++] = z;
          }
        }
        const idxs = [];
        for (let is = 0; is < NS; is++) for (let iw = 0; iw < NW; iw++) {
          const a = is * (NW + 1) + iw, b2 = a + 1, c = a + NW + 1, d2 = c + 1;
          idxs.push(a, c, b2, b2, c, d2);
        }
        hg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        hg.setIndex(idxs); hg.computeVertexNormals();
        const netMat = new THREE.MeshStandardMaterial({ color: 0xf6e0b8, roughness: 0.9, side: THREE.DoubleSide, emissive: 0x3a2b18, emissiveIntensity: 0.22 });
        const net = new THREE.Mesh(hg, netMat);
        const swing = new THREE.Group(); swing.name = 'atticHammockSwing' + idx; swing.position.set(xh, yEnd, zc); grp.add(swing);
        swing.add(net);
        for (const pz of [pz0, pz1]) {
          const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.44, 6), new THREE.MeshStandardMaterial({ color: 0xd9c39a, roughness: 1 }));
          rope.position.set(0, -0.04, (pz - zc) + (pz < zc ? 0.22 : -0.22)); rope.rotation.x = pz < zc ? -0.6 : 0.6; swing.add(rope);
        }
        grp.traverse((o) => { if (o.isMesh) o.userData.atticHammockIdx = idx; });
        attic.add(grp);
        const surfaceY = yEnd - sag;
        return {
          idx, side: side < 0 ? 'west' : 'east', group: grp, swing, net, pos: new THREE.Vector3(xh, AY, zc),
          liePos: new THREE.Vector3(xh, AY + surfaceY + 0.31, zc), surfaceY, yaw: 0, swingY: yEnd, swingT: null,
          posts: [new THREE.Vector3(xh, AY, pz0), new THREE.Vector3(xh, AY, pz1)],
        };
      };
      /* am47 — 윤승 님(IMG_7018) "해먹 누웠을 때 액자가 중앙에 와서 볼 수 있도록 … 해먹을 가운데 정렬":
         동쪽 벽 해먹 3개(z -5.4 · -10.6 · -16.5)를 그 위 액자 3개(z -4.6 · -11.2 · -17.8) 중심에 정확히 1:1 로 맞춘다.
         (6.6m 균등 간격 — 기둥은 z -19.95~-15.65 로 침대 상자 -21.2 에 닿지 않는다). 서쪽 해먹 2개(-5.4 · -10.6)는
         서쪽 액자(z -5.4 · -10.6)와 이미 1:1 로 맞췄다. */
      world.atticHammocks = [
        _buildFrameHammock(-1, 0, -5.4), _buildFrameHammock(-1, 1, -10.6),
        _buildFrameHammock(1, 2, -4.6), _buildFrameHammock(1, 3, -11.2),
        /* am45 — 윤승 님 IMG_6990 "여기에 해먹 하나 더 추가": 동쪽 세 번째 해먹 (am47: z -17.8 — 위 액자와 정렬) */
        _buildFrameHammock(1, 4, -17.8),
      ];
      world.atticHammock = world.atticHammocks[0];

      /* ---- am39 — 침대 3개 (북동쪽 벽을 따라 나란히 · 각각 1층식 곡면 이불) ---- */
      world.atticBeds = [];
      world.atticBedLamps = [];
      const _buildAtticBed = (idx, BX, BZ, quiltCol) => {
        const frame = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.34, 3.5), aTrimMat); frame.position.set(BX, 0.17, BZ); attic.add(frame);
        const mat = new THREE.Mesh(new THREE.BoxGeometry(2.36, 0.26, 3.24), aCream); mat.position.set(BX, 0.45, BZ); attic.add(mat);
        const blanket = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.14, 2.1), new THREE.MeshStandardMaterial({ color: 0xc4869b, roughness: 0.9 })); blanket.position.set(BX, 0.62, BZ + 0.55); attic.add(blanket);
        const pillow = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.2, 0.62), aRose); pillow.position.set(BX, 0.66, BZ - 1.25); attic.add(pillow);
        const pillow2 = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.18, 0.56), new THREE.MeshStandardMaterial({ color: 0xf2d79b, roughness: 0.9 })); pillow2.position.set(BX, 0.66, BZ - 0.52); attic.add(pillow2);
        const headBoard = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.25, 0.16), aTrimMat); headBoard.position.set(BX, 0.86, BZ - 1.72); attic.add(headBoard);
        /* 머리맡 스탠드 무드등 — am41: 침대별 개별 ON/OFF (가까이 가면 [스탠드 끄기/켜기]) */
        const bShadeMat = new THREE.MeshStandardMaterial({ color: 0xfff0c8, emissive: 0xffc66e, emissiveIntensity: 1.9 });
        const shade = new THREE.Mesh(new THREE.ConeGeometry(0.27, 0.32, 12), bShadeMat); shade.position.set(BX, 2.15, BZ - 1.95); attic.add(shade);
        const bGlowMat = new THREE.SpriteMaterial({ map: glowTex, color: 0xffc47a, transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending, depthWrite: false });
        const lampGlow = new THREE.Sprite(bGlowMat);
        lampGlow.scale.set(1.7, 1.7, 1); lampGlow.position.set(BX, 2.15, BZ - 1.9); attic.add(lampGlow);
        /* 스탠드 기둥 (침대 머리 옆 바닥 → 등까지) */
        const standMat = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.7 });
        const sBase = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.26, 0.06, 16), aTrimMat); sBase.position.set(BX + 1.5, 0.03, BZ - 1.62); attic.add(sBase);
        const sPole = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.045, 2.1, 8), standMat); sPole.position.set(BX + 1.5, 1.08, BZ - 1.62); attic.add(sPole);
        const sArm = new THREE.Mesh(new THREE.BoxGeometry(1.62, 0.06, 0.06), standMat); sArm.position.set(BX + 0.76, 2.2, BZ - 1.78); sArm.rotation.y = 0.21; attic.add(sArm);
        /* 침대 주변만 따뜻하게 비추는 개별 점광원 */
        const lampLight = new THREE.PointLight(0xffc47a, 24, 9, 1.5); lampLight.position.set(BX, 1.95, BZ - 1.65); attic.add(lampLight);
        world.atticBedLamps.push({ idx, shadeMat: bShadeMat, glowMat: bGlowMat, light: lampLight, on: true, x: BX + 1.5, z: BZ - 1.62, lampX: BX, lampZ: BZ - 1.95 });
        bedLampShades.push(bShadeMat); bedLampGlows.push(bGlowMat);
        /* 1층 roomBedQuilt 와 동일한 곡면 이불 (가슴선 ~ 발끝 매트리스 끝단) */
        {
          const QZ0 = -0.62, QZ1 = 1.70, Q_HALF = 1.14, Q_RIDGE_HALF = 0.50, Q_EDGE_Y = 0.84;
          const ridgeKeys = [[-0.62, 1.58], [-0.42, 1.60], [-0.22, 1.42], [-0.02, 1.30], [0.14, 1.22]];
          const ridgeAt = (dz) => {
            if (dz <= ridgeKeys[0][0]) return ridgeKeys[0][1];
            for (let i = 1; i < ridgeKeys.length; i++) {
              if (dz <= ridgeKeys[i][0]) {
                const a = ridgeKeys[i - 1], b2 = ridgeKeys[i];
                const t2 = (dz - a[0]) / (b2[0] - a[0]);
                return a[1] + (b2[1] - a[1]) * t2;
              }
            }
            const u = clamp((dz - 0.14) / 0.16, 0, 1);
            return Q_EDGE_Y + (ridgeKeys[ridgeKeys.length - 1][1] - Q_EDGE_Y) * (0.5 + 0.5 * Math.cos(Math.PI * u));
          };
          const NX = 21, NZ = 26;
          const qPos = new Float32Array((NX + 1) * (NZ + 1) * 3);
          const qIdx = []; let qk = 0;
          for (let iz = 0; iz <= NZ; iz++) {
            const dz = QZ0 + (QZ1 - QZ0) * (iz / NZ);
            const ry = ridgeAt(dz);
            for (let ix = 0; ix <= NX; ix++) {
              const x = -Q_HALF + 2 * Q_HALF * (ix / NX);
              const u = clamp((Math.abs(x) - Q_RIDGE_HALF) / (Q_HALF - Q_RIDGE_HALF), 0, 1);
              const b2 = 0.5 + 0.5 * Math.cos(Math.PI * u);
              const ripple = 0.016 * Math.sin(dz * 9 + x * 3.1) * b2;
              qPos[qk++] = x; qPos[qk++] = Q_EDGE_Y + (ry - Q_EDGE_Y) * b2 + ripple; qPos[qk++] = dz;
            }
          }
          for (let iz = 0; iz < NZ; iz++) for (let ix = 0; ix < NX; ix++) {
            const a = iz * (NX + 1) + ix, b2 = a + 1, c = a + NX + 1, d2 = c + 1;
            qIdx.push(a, c, b2, b2, c, d2);
          }
          const qGeo = new THREE.BufferGeometry();
          qGeo.setAttribute('position', new THREE.BufferAttribute(qPos, 3));
          qGeo.setIndex(qIdx); qGeo.computeVertexNormals();
          const quilt = new THREE.Group(); quilt.position.set(BX, 0, BZ);
          /* am41 — 윤승 님 "누울 때 이불 색이 바뀌어": 누운 뒤 덮는 이불(quilt) 색을 침대 위 이불(blanket 0xc4869b)과 똑같이 */
          const qMat = new THREE.MeshStandardMaterial({ color: 0xc4869b, roughness: 0.88, side: THREE.DoubleSide });
          const qMesh = new THREE.Mesh(qGeo, qMat); qMesh.receiveShadow = true; qMesh.castShadow = false; quilt.add(qMesh);
          const qHem = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 1.12, 12), qMat);
          qHem.rotation.z = Math.PI / 2; qHem.position.set(0, 1.58, -0.62); quilt.add(qHem);
          quilt.visible = false;
          attic.add(quilt);
          var _quilt = quilt;
        }
        const bedHit = new THREE.Mesh(new THREE.BoxGeometry(2.5, 1.35, 3.4), new THREE.MeshBasicMaterial({ visible: false }));
        bedHit.position.set(BX, 0.7, BZ); bedHit.userData.atticBedHit = true; bedHit.userData.atticBedIdx = idx; attic.add(bedHit);
        world.atticBeds.push({ idx, pos: new THREE.Vector3(BX, AY, BZ), lie: { y: 0.82, tilt: 0.34, zOff: -0.22 }, hit: bedHit, quilt: _quilt, blanket, headBoard });
      };
      /* am44 — 윤승 님 "침대는 제일구석 하나만 남겨줘": 북동쪽 제일 구석(x=24.1, z=-23) 침대 1개만 유지
         (왼쪽 2개 x=18.9 · x=21.5 와 그 스탠드·충돌 상자·상호작용 슬롯을 통째로 제거 → 스탠드 1:1 매핑) */
      _buildAtticBed(0, 24.1, -23.0, 0xb3a6e0);
      world.atticBedPos = world.atticBeds[0].pos;
      world.atticBedLie = world.atticBeds[0].lie;
      world.atticBedHit = world.atticBeds[0].hit;
      /* am41 — 침대 스탠드 무드등 개별 ON/OFF (am44: 침대 1개 = 스탠드 1개) */
      world.setAtticBedLamp = (idx, on) => {
        const lp = (world.atticBedLamps || [])[idx]; if (!lp) return false;
        lp.on = !!on;
        lp.shadeMat.emissiveIntensity = lp.on ? 2.4 : 0.08;
        lp.glowMat.opacity = lp.on ? 0.95 : 0.02;
        lp.light.intensity = lp.on ? 24 : 0;
        return lp.on;
      };

      /* 아담한 사다리 (남동쪽 구석 · 벽에 붙은 짧은 해치 사다리) */
      {
        const LX = 22.5, LZ = AD / 2 - 0.55;      // 남동쪽 구석
        const RAIL_H = 2.5;
        for (const sx of [-0.34, 0.34]) {
          const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, RAIL_H, 8), new THREE.MeshStandardMaterial({ color: 0x9b6a3e, roughness: 0.7 }));
          rail.position.set(LX + sx, 0.12 + RAIL_H / 2, LZ); attic.add(rail);
        }
        for (let r = 0; r < 5; r++) {
          const rung = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.76, 8), new THREE.MeshStandardMaterial({ color: 0x9b6a3e, roughness: 0.7 }));
          rung.rotation.z = Math.PI / 2; rung.position.set(LX, 0.42 + r * 0.47, LZ); attic.add(rung);
        }
        const hatch = new THREE.Mesh(new THREE.BoxGeometry(1.35, 1.0, 0.08), new THREE.MeshBasicMaterial({ color: 0x1b120c }));
        hatch.position.set(LX, 0.12 + RAIL_H + 0.55, AD / 2 - 0.06); attic.add(hatch);
        const hatchFrame = new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.14, 0.16), aTrimMat); hatchFrame.position.set(LX, 0.12 + RAIL_H + 1.1, AD / 2 - 0.12); attic.add(hatchFrame);
        for (const sx of [-1, 1]) {
          const hf = new THREE.Mesh(new THREE.BoxGeometry(0.14, 1.16, 0.16), aTrimMat); hf.position.set(LX + sx * 0.76, 0.12 + RAIL_H + 0.55, AD / 2 - 0.12); attic.add(hf);
        }
        const ladderHit = new THREE.Mesh(new THREE.BoxGeometry(1.5, RAIL_H + 0.2, 0.5), new THREE.MeshBasicMaterial({ visible: false }));
        ladderHit.position.set(LX, 0.12 + RAIL_H / 2, LZ); ladderHit.userData.atticLadder = true; attic.add(ladderHit);
        world.atticLadderHit = ladderHit;
        world.atticLadderPos = new THREE.Vector3(LX, AY, AD / 2 - 1.15);
      }

      /* 다락방 펫 코너 + 공 (북서쪽 구석)
         am41 — 윤승 님 "태양이 공이 안 보이는데" / 멜탕 님 "공 던지기 안 나와":
         공의 기본 자리를 쉼터 입구 바로 앞(0, SNZ+22.4 = -3.6) — 입장하자마자 문 너머로 확인히 보이고
         태양이도 닿는 벽 없는 자리로 옮긴다. (저장된 옛 위치가 사무실/장애물 안이면 main.js 가 이 자리로 되돌린다) */
      world.atticBallRest = { x: 0.0, z: -3.6, r: 0.17 };
      world.petCorners.attic = _buildPetCorner(attic, { x: -21.8, z: -16.6 });
      world.petBalls.attic = [_buildPetBall(attic, { x: world.atticBallRest.x, z: world.atticBallRest.z, r: 0.17, variant: 0 })];
      world.petBall.attic = world.petBalls.attic[0];

      /* ---- am42 — ☀️ 태양이 코너: 태양 모양 햇살 미니방석 · 작은 집 · 벽면 태양 스티커 & '태양이 집' 팻말 ----
         · ☀ 미니방석: 펫 코너 옆 낮잠 자리 (태양이가 가끔 그 위에서 똬리 틀고 낮잠)
         · 🏠 작은 집: 북서쪽 코너, 펫 코너 매트 쪽을 바라본다
         · ☀ 스티커 + '태양이 집' 팻말: 서쪽 벽(펫 코너 방석·밥그릇 위) */
      {
        const pcA = world.petCorners.attic;
        const taeyangCorner = { sunCushion: null, sunCushionPos: null, sunCushionTop: 0.24, sunCushionRadius: 0.43, house: null, housePos: null, sign: null, stickers: [] };
        world.atticTaeyangCorner = taeyangCorner;

        /* ① ☀ 태양 모양 햇살 미니방석 */
        {
          const SCX = -21.95, SCZ = -14.35;
          const sc = new THREE.Group(); sc.name = 'taeyangSunCushion'; sc.position.set(SCX, 0, SCZ);
          const sunGold = new THREE.MeshStandardMaterial({ color: 0xffcf4d, roughness: 0.86, emissive: 0x7a4a08, emissiveIntensity: 0.34 });
          const sunRay = new THREE.MeshStandardMaterial({ color: 0xffb938, roughness: 0.86, emissive: 0x7a3c05, emissiveIntensity: 0.3 });
          const sunCream = new THREE.MeshStandardMaterial({ color: 0xfff2b8, roughness: 0.95, emissive: 0x7a6a30, emissiveIntensity: 0.22 });
          const sunBtn = new THREE.MeshStandardMaterial({ color: 0xffc233, roughness: 0.35, metalness: 0.45, emissive: 0x6a4a10, emissiveIntensity: 0.3 });
          /* 햇살 12개 — 꽃잎처럼 둥근 햇살(길이 번갈아) */
          for (let i = 0; i < 12; i++) {
            const a = (i / 12) * Math.PI * 2;
            const L = (i % 2 === 0) ? 0.42 : 0.30;
            const geo = new THREE.ConeGeometry(0.125, L, 10);
            geo.rotateZ(-Math.PI / 2);      // 끝이 +x
            geo.scale(1, 0.34, 1);          // 납작하게 (방석 두께)
            const ray = new THREE.Mesh(geo, sunRay);
            ray.position.set(Math.cos(a) * (0.46 + L / 2 - 0.04), 0.075, Math.sin(a) * (0.46 + L / 2 - 0.04));
            ray.rotation.y = -a;
            sc.add(ray);
          }
          const scBase = new THREE.Mesh(new THREE.CylinderGeometry(0.50, 0.56, 0.15, 28), sunGold); scBase.position.y = 0.085; sc.add(scBase);
          const scTop = new THREE.Mesh(new THREE.CylinderGeometry(0.43, 0.49, 0.09, 28), sunCream); scTop.position.y = 0.195; sc.add(scTop);
          const scBtn = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 8), sunBtn); scBtn.position.y = 0.262; sc.add(scBtn);
          sc.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          attic.add(sc);
          /* am48 — 햇살 미니방석 윗면 높이도 실제 메쉬(scTop)에서 계산 */
          const scTopY = scTop.position.y + (scTop.geometry.parameters.height || 0) / 2;
          taeyangCorner.sunCushion = sc; taeyangCorner.sunCushionPos = new THREE.Vector3(SCX, 0, SCZ); taeyangCorner.sunCushionTop = scTopY;
          taeyangCorner.sunCushionRadius = scTop.geometry.parameters.radiusTop || 0.43;
          pcA.sunCushion = sc; pcA.sunCushionPos = new THREE.Vector3(SCX, 0, SCZ); pcA.sunCushionTop = scTopY;
          pcA.sunCushionRadius = taeyangCorner.sunCushionRadius;
        }

        /* ② 🏠 태양이 작은 집 (북서쪽 코너 · 펫 코너 매트 쪽을 바라본다) */
        {
          const HX = -24.2, HZ = -19.3, HYAW = Math.atan2(-21.8 - HX, -16.6 - HZ);
          const hs = new THREE.Group(); hs.name = 'atticTaeyangHouse'; hs.position.set(HX, 0, HZ); hs.rotation.y = HYAW;
          const hWood = new THREE.MeshStandardMaterial({ color: 0xc99565, roughness: 0.76 });
          const hWoodDk = new THREE.MeshStandardMaterial({ color: 0x93613b, roughness: 0.8 });
          const hCream = new THREE.MeshStandardMaterial({ color: 0xf7ead2, roughness: 0.86 });
          const hRoof = new THREE.MeshStandardMaterial({ color: 0xd09a61, roughness: 0.78 });
          const hRim = new THREE.MeshStandardMaterial({ color: 0xf4dcae, roughness: 0.82 });
          const hGold = new THREE.MeshStandardMaterial({ color: 0xffd264, metalness: 0.5, roughness: 0.32 });
          const hIn = new THREE.MeshStandardMaterial({ color: 0x2e1c10, roughness: 0.95 });
          const hPink = new THREE.MeshStandardMaterial({ color: 0xf3b5c3, roughness: 0.9 });
          const base = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.12, 2.0), hWoodDk); base.position.y = 0.06; hs.add(base);
          const WH = 1.30, WY = 0.12 + WH / 2;
          const back = new THREE.Mesh(new THREE.BoxGeometry(2.06, WH, 0.14), hCream); back.position.set(0, WY, -0.86); hs.add(back);
          for (const sx of [-1, 1]) {
            const side = new THREE.Mesh(new THREE.BoxGeometry(0.14, WH, 1.76), hCream); side.position.set(sx * 0.98, WY, 0); hs.add(side);
            const post = new THREE.Mesh(new THREE.BoxGeometry(0.18, WH, 0.18), hWoodDk); post.position.set(sx * 1.0, WY, 0.88); hs.add(post);
          }
          const DW = 0.78, DH = 0.98, halfW = (1.86 - DW) / 2;
          for (const sx of [-1, 1]) {
            const fw = new THREE.Mesh(new THREE.BoxGeometry(halfW, WH, 0.14), hCream); fw.position.set(sx * (DW / 2 + halfW / 2), WY, 0.86); hs.add(fw);
          }
          const lintel = new THREE.Mesh(new THREE.BoxGeometry(DW, WH - DH, 0.14), hCream); lintel.position.set(0, 0.12 + DH + (WH - DH) / 2, 0.86); hs.add(lintel);
          for (const sx of [-1, 1]) {
            const jamb = new THREE.Mesh(new THREE.BoxGeometry(0.09, DH, 0.2), hWood); jamb.position.set(sx * (DW / 2 + 0.02), 0.12 + DH / 2, 0.87); hs.add(jamb);
          }
          const insideM = new THREE.Mesh(new THREE.PlaneGeometry(DW - 0.04, DH - 0.02), hIn); insideM.position.set(0, 0.12 + DH / 2, -0.1); hs.add(insideM);
          const inBed = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.40, 0.14, 18), hPink); inBed.position.set(0, 0.30, -0.15); hs.add(inBed);
          /* 박공지붕 */
          const gShape = new THREE.Shape(); gShape.moveTo(-1.08, 0); gShape.lineTo(1.08, 0); gShape.lineTo(0, 0.74); gShape.closePath();
          const gGeo = new THREE.ShapeGeometry(gShape);
          const gf = new THREE.Mesh(gGeo, hCream); gf.position.set(0, 0.12 + WH, 0.85); hs.add(gf);
          const gb = new THREE.Mesh(gGeo, hCream); gb.position.set(0, 0.12 + WH, -0.85); gb.rotation.y = Math.PI; hs.add(gb);
          for (const sx of [-1, 1]) {
            const panel = new THREE.Mesh(new THREE.BoxGeometry(1.62, 0.12, 2.08), hRoof);
            panel.position.set(sx * 0.62, 0.12 + WH + 0.42, 0); panel.rotation.z = sx * -0.62; hs.add(panel);
            const rimb = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.15, 2.12), hRim);
            rimb.position.set(sx * 1.24, 0.12 + WH - 0.11, 0); rimb.rotation.z = sx * -0.62; hs.add(rimb);
          }
          const ridge = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.12, 10), hRim); ridge.rotation.x = Math.PI / 2; ridge.position.set(0, 0.12 + WH + 0.92, 0); hs.add(ridge);
          /* 문 위 ☀ 태양 배지 (골드) */
          const badge = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.05, 16), hGold); badge.rotation.x = Math.PI / 2; badge.position.set(0, 0.12 + DH + 0.16, 0.96); hs.add(badge);
          hs.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          attic.add(hs);
          taeyangCorner.house = hs; taeyangCorner.housePos = new THREE.Vector3(HX, AY, HZ);
        }

        /* ③ '태양이 집' 팻말 (서쪽 벽 · 펫 코너 방석/밥그릇 위)
           am43 — 윤승 님 "태양이 집 글씨가 기본 폰트라, 게임 UI랑 똑같이 해 줘": 게임 UI 와 같은 Galmuri11 픽셀 폰트로 통일.
           (폰트는 비동기로 늦게 도착할 수 있어 document.fonts 로드 후 팻말을 한 번 더 그린다)
           am43 — 윤승 님 "태양 그림은 그냥 없애 줘": 주변 태양 캐릭터 스티커 4개 제거 (집·팻말만 유지) */
        {
          const WX = -AW / 2 + 0.07;
          const SIGN_FONT = '"Galmuri11", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif';
          const scv = document.createElement('canvas'); scv.width = 640; scv.height = 224;
          const sctx = scv.getContext('2d');
          const drawSign = () => {
            const c = sctx;
            c.clearRect(0, 0, 640, 224);
            c.fillStyle = '#fff4d8'; c.beginPath(); c.roundRect(8, 8, 624, 208, 36); c.fill();
            c.strokeStyle = '#d98f3f'; c.lineWidth = 13; c.stroke();
            c.strokeStyle = '#f2c27c'; c.lineWidth = 4; c.setLineDash([14, 10]); c.beginPath(); c.roundRect(28, 28, 584, 168, 22); c.stroke(); c.setLineDash([]);
            c.textAlign = 'center'; c.textBaseline = 'middle';
            c.fillStyle = '#7a4a1c'; c.font = '700 92px ' + SIGN_FONT;
            c.fillText('태양이 집', 320, 100);
            c.fillStyle = '#c47a2c'; c.font = '700 28px ' + SIGN_FONT;
            c.fillText('☀  TAEYANG HOUSE  🐾', 320, 174);
          };
          drawSign();
          const signTex = new THREE.CanvasTexture(scv);
          signTex.colorSpace = THREE.SRGBColorSpace; signTex.anisotropy = 4;
          const redrawSign = () => { try { drawSign(); signTex.needsUpdate = true; } catch (e) {} };
          try {
            if (document.fonts) {
              document.fonts.load('700 92px "Galmuri11"', '태양이 집').then(redrawSign).catch(() => {});
              document.fonts.load('700 28px "Galmuri11"', 'TAEYANG HOUSE').then(redrawSign).catch(() => {});
              document.fonts.ready.then(redrawSign).catch(() => {});
            }
          } catch (e) {}
          try { setTimeout(redrawSign, 1500); setTimeout(redrawSign, 4000); } catch (e) {}
          const sign = new THREE.Mesh(new THREE.PlaneGeometry(2.9, 1.02), new THREE.MeshBasicMaterial({ map: signTex, transparent: true, toneMapped: false }));
          sign.position.set(WX, 3.2, -17.0); sign.rotation.y = Math.PI / 2; attic.add(sign);
          const board = new THREE.Mesh(new THREE.BoxGeometry(0.07, 1.16, 3.04), new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.75 }));
          board.position.set(WX - 0.05, 3.2, -17.0); attic.add(board);
          taeyangCorner.sign = sign; taeyangCorner.signTex = signTex; taeyangCorner.signRedraw = redrawSign;
          taeyangCorner.signFont = 'Galmuri11';
        }
      }

      /* 다락방 충돌 상자 — 파티션(통로 문 포함) · 가구 · 해먹 5개 · 침대 1개 · 방석 테이블 */
      {
        const pw = AW / 2 - DOOR_HALF;
        world.atticColliders = [
          { type: 'box', x: -(DOOR_HALF + pw / 2), z: 0, hw: pw / 2, hd: 0.30, rot: 0 },          // 파티션 왼쪽
          { type: 'box', x: (DOOR_HALF + pw / 2), z: 0, hw: pw / 2, hd: 0.30, rot: 0 },           // 파티션 오른쪽
          { type: 'box', x: DESK_X, z: DESK_Z, hw: 2.05, hd: 0.75, rot: 0 },                      // 책상
          { type: 'circle', x: DESK_X, z: DESK_Z + 1.65, r: 0.62 },                               // 대표실 의자
          { type: 'circle', x: -AW / 2 + 1.35, z: (world.atticFridge ? world.atticFridge.pos.z : 13.2), r: 1.25 },   // 웰컴 드링크 냉장고 (am51 #7 — 놀이방 쪽으로 이동)
          { type: 'circle', x: -24.55, z: (world.atticIceCream ? world.atticIceCream.pos.z : 11.0), r: 0.85 },        // am44 → am45 → am51 → am56 → am60 — 아이스크림 냉동고 (웰컴 드링크 냉장고 왼쪽(남쪽 z 11.0) 빈 벽으로 이동)
          { type: 'circle', x: HGX, z: HGZ, r: 2.02 },                                            // 할리갈리 좌식(채팅) 테이블 — 커진 만큼 넉넉히
          { type: 'circle', x: 22.5, z: AD / 2 - 1.2, r: 0.6 },                                   // 사다리
          { type: 'circle', x: -24.2, z: -19.3, r: 1.45 },                                         // am42 — 2층 태양이 작은 집
        ];
        for (const c of (world._atticRoomColliders || [])) world.atticColliders.push(c);   // ♨ am104 #19 — 황토 불가마·아이스방 벽/문틀 충돌
        for (const b of world.atticBeds) world.atticColliders.push({ type: 'box', x: b.pos.x, z: b.pos.z, hw: 1.35, hd: 1.8, rot: 0 });
        if (world.atticCdPlayer) world.atticColliders.push({ type: 'circle', x: world.atticCdPlayer.pos.x, z: world.atticCdPlayer.pos.z, r: 0.62 });   // CD 플레이어 스툴
        for (const h of world.atticHammocks) {
          world.atticColliders.push({ type: 'circle', x: h.pos.x, z: h.pos.z, r: 1.0 });
          for (const pp of h.posts) world.atticColliders.push({ type: 'circle', x: pp.x, z: pp.z, r: 0.3 });
        }
        /* am40 — 코지 쉼터 가구 충돌 */
        if (atticCozy.fire) {
          world.atticColliders.push({ type: 'box', x: atticCozy.fire.pos.x, z: atticCozy.fire.pos.z + 0.2, hw: 1.55, hd: 0.9, rot: 0 });   // 미니 벽난로
          world.atticColliders.push({ type: 'circle', x: atticCozy.fire.pos.x + 1.9, z: atticCozy.fire.pos.z + 0.1, r: 0.5 });        // 장작 더미
        }
        if (atticCozy.cocoa) world.atticColliders.push({ type: 'circle', x: atticCozy.cocoa.pos.x, z: atticCozy.cocoa.pos.z, r: 0.82 });   // 코코아 코너
        if (atticCozy.cushions) world.atticColliders.push({ type: 'circle', x: atticCozy.cushions.pos.x, z: atticCozy.cushions.pos.z, r: 1.2 });   // 니트 쿠션
        if (atticCozy.books) world.atticColliders.push({ type: 'circle', x: atticCozy.books.pos.x, z: atticCozy.books.pos.z, r: 0.52 });   // 책 더미
        /* am41 — 간식 코너 · 노래방 기계 · 사무실 가구 충돌 */
        if (atticCozy.snack) world.atticColliders.push({ type: 'circle', x: atticCozy.snack.pos.x, z: atticCozy.snack.pos.z, r: 1.06 });   // am49 — 원형 홈카페 간식 테이블(반지름 1.02)에 맞게
        if (atticCozy.karaoke) world.atticColliders.push({ type: 'circle', x: atticCozy.karaoke.pos.x, z: atticCozy.karaoke.pos.z, r: 0.95 });
        if (atticCozy.kotatsu) world.atticColliders.push({ type: 'circle', x: atticCozy.kotatsu.pos.x, z: atticCozy.kotatsu.pos.z, r: 1.55 });   // am42 — 6인용 코타츠 (이불 치마)
        /* 🎹 am91 — 다락방 구석 미니 작곡 코너(건반·스툴 · 통기타 · 악보 노트 스탠드) */
        if (world.atticMusicCorner) {
          const mc = world.atticMusicCorner;
          world.atticColliders.push({ type: 'box', x: mc.piano.x, z: mc.z + 0.3, hw: 0.95, hd: 0.62, rot: 0 });
          world.atticColliders.push({ type: 'circle', x: mc.guitar.x, z: mc.guitar.z, r: 0.45 });
          world.atticColliders.push({ type: 'circle', x: mc.notebook.x, z: mc.notebook.z, r: 0.5 });
        }
        const od = world.atticOfficeDecor || { plants: [], desks: [], boxes: [] };
        for (const pl of od.plants) world.atticColliders.push({ type: 'circle', x: pl.x, z: pl.z, r: pl.r });
        for (const dk of od.desks) {
          world.atticColliders.push({ type: 'box', x: dk.x, z: dk.z, hw: dk.hw, hd: dk.hd, rot: 0 });
          world.atticColliders.push({ type: 'circle', x: (dk.chairX != null ? dk.chairX : dk.x + 1.15), z: (dk.chairZ != null ? dk.chairZ : dk.z), r: 0.5 });
        }
        for (const bx of od.boxes) world.atticColliders.push({ type: 'circle', x: bx.x, z: bx.z, r: bx.r });
        /* 💿 am51 #14 — DAYDREAM 앨범 성 충돌 박스 (트윈 타워 + 아치 다리 전체) */
        if (world.atticAlbumCastle) world.atticColliders.push({ type: 'box', x: world.atticAlbumCastle.x, z: world.atticAlbumCastle.z, hw: world.atticAlbumCastle.hw, hd: world.atticAlbumCastle.hd, rot: 0 });
        /* ♨️ am54 #1 — 편백 미니 찜질방 코너 충돌 (확장부 벽·문틀·평상·매트 · 벤치 · 트레이 · 수건 바구니)
           am55 — OFF 면 찜질방 충돌은 하나도 넣지 않고, am53처럼 닫힌 남쪽 벽(z=20) 전체 폭 충돌 박스 하나로 막는다. */
        if (JJIM_ENABLED && world.atticJjim) {
          /* am58 — 편백 미니 찜질방 코너: 입구는 서쪽 벽(x=-26) 남쪽 절반 z 13.8~19.4 · 안쪽은 x -45~-26 · z 5.0~19.8 · 천장 8.6m */
          world.atticColliders.push({ type: 'box', x: 0, z: AD / 2, hw: AW / 2, hd: 0.5, rot: 0 });                                      // 남쪽 벽(z=20) 전체 — 닫힌 벽 그대로
          world.atticColliders.push({ type: 'box', x: -AW / 2, z: (SNZ + JJ.openZ0) / 2, hw: 0.5, hd: (JJ.openZ0 - SNZ) / 2, rot: 0 });  // 서쪽 벽 북쪽 조각(ESN 간판·냉장고 뒤 ~ 개구부 북측 z 13.8)
          world.atticColliders.push({ type: 'box', x: -AW / 2, z: (JJ.openZ1 + AD / 2) / 2, hw: 0.5, hd: (AD / 2 - JJ.openZ1) / 2, rot: 0 }); // 서쪽 벽 남쪽 모서리 조각(z 19.4~20)
          world.atticColliders.push({ type: 'box', x: JJ.cx, z: JJ.z0, hw: (JJ.x1 - JJ.x0) / 2, hd: 0.4, rot: 0 });        // 확장부 북벽 z=5.0 (x -45~-26)
          world.atticColliders.push({ type: 'box', x: JJ.cx, z: JJ.z1, hw: (JJ.x1 - JJ.x0) / 2, hd: 0.4, rot: 0 });        // 확장부 남벽 z=19.8
          world.atticColliders.push({ type: 'box', x: JJ.x0, z: JJ.cz, hw: 0.5, hd: (JJ.z1 - JJ.z0) / 2 + 0.5, rot: 0 });  // 확장부 뒤벽(서 x=-45)
          world.atticColliders.push({ type: 'circle', x: JJ.x1, z: JJ.openZ0, r: 0.3 });                                   // 문틀 기둥 북 (z 13.8)
          world.atticColliders.push({ type: 'circle', x: JJ.x1, z: JJ.openZ1, r: 0.3 });                                   // 문틀 기둥 남 (z 19.4)
          /* am58 #5 — 편백 평상·매트 충돌 박스 삭제: 평상·베개·매트 위를 직선으로 걸어 지나갈 수 있다 (눕기 상호작용은 그대로) */
          world.atticColliders.push({ type: 'box', x: -42.9, z: 5.92, hw: 3.2, hd: 0.62, rot: 0 });                        // ♨ am104 #19 — 나무 벤치(확장부 남쪽 벽 쪽 · x -46.1~-39.7 · z 5.3~6.5)
          world.atticColliders.push({ type: 'box', x: -42.8, z: 18.6, hw: 1.35, hd: 0.66, rot: 0 });                      // ♨ am104 #19 — 계란·식혜 트레이(확장부 북쪽 벽 쪽 · x -44.15~-41.45 · z 17.94~19.26)
          world.atticColliders.push({ type: 'box', x: -30.0, z: 5.55, hw: 2.7, hd: 0.55, rot: 0 });                        // 숨은 북쪽 포켓 편백 벤치 (북벽 x -32.7~-27.3 · z 5.0~6.1)
          world.atticColliders.push({ type: 'circle', x: -27.25, z: 18.45, r: 0.72 });                                     // 양머리 수건 바구니 (문 안쪽 남쪽 모서리)
          world.atticColliders.push({ type: 'circle', x: -37.0, z: 14.6, r: 0.52 });                                       // 편백 물통(국자) 소품
        } else {
          world.atticColliders.push({ type: 'box', x: 0, z: AD / 2, hw: AW / 2, hd: 0.5, rot: 0 });     // am55 OFF — 닫힌 남쪽 벽 전체(x -26~26 · z=20) 충돌 박스
        }
      }
      /* ---- am41 — 불 끄기/켜기 버튼 삭제: 2층 단일 고정 조명 ----
         am43 — 윤승 님 "조명이 아직도 밝아 · 원래 불 끄기 했을 때 나왔던 그 조명으로 꼭 바꿔 줘":
           쉼터 조명을 am40(0e23fdb)의 lightsOn === false ('불 끄기' · 완전 밤) 값 그대로 복원했다(버튼 없음 · 토글 없음).
           · am40 불 끄기: ambAttic 2.5 · shelterLight 3.5 · officeLight 1 · fillW/E 0.8 · atticAmb 0.045(0xffe9d2) · panel 0x140e08
             · pendShade 0.10 · pendGlow 0.05 · bedLamp 1.9/0.95 · fairy 2.8/0.9 · fire baseLight 42 · fireGlow 0.58
           · am42에서 쉼터에 새로 넣은 보조등(shelterWarm·shelterWarmW·shelterWarmE)과 벽난로 2차등(light2·fireGlow2)은 끈다(과노출 제거).
           · ESN 사무실 조명(ambAttic·officeLight·officeEastLight)은 am42처럼 사무실(z>0) 안쪽만 비추도록 거리 제한 유지. */
      world.atticLightsOn = false;          // am41 — 고정 (토글 없음)
      world.setAtticLights = () => {
        /* 🏢 am51 #5 (최종 본정) — 다락방 조명 완전 고정 (플레이어 위치 z 로 바뀌는 전환·블렌드 없음!)
           · 놀이방(쉼터, z<0): am44 '아늑한 주황색 밤 무드' 그대로 고정 (아래 쉼터 블록 = am50 과 동일)
           · ESN 사무실(z>0): **PointLight 0개** — 조명 오브젝트 3개(ambAttic·officeLight·officeEastLight)는 세기 0으로 끈다.
             대신 셰이더 상단 OFFICE_FILL_RGB 의 '거리 감쇠 없는 균일 확산 보광'(z>0·다락방 y 구간에만 적용)이 사무실을 고르게 밝힌다.
             → 광원 거리·위치 개념이 없어 천장/벽 원형 핫스팟·얼룩이 100% 생길 수 없다(위치 무관 · 깜박임 없음).
           · 쉼터(z<0)에는 보광이 적용되지 않아(z smoothstep 0) 아늑한 주황 밤 무드 그대로. */
        ambAttic.color.set(0xffe8cc); ambAttic.intensity = 0; ambAttic.distance = 12.5; ambAttic.decay = 1.0; ambAttic.position.set(0.0, 5.5, 11.5);
        officeLight.color.set(0xffe2c0); officeLight.intensity = 0; officeLight.distance = 12.5; officeLight.decay = 1.0; officeLight.position.set(-17.5, 5.5, 11.5);
        if (officeEastLight) { officeEastLight.color.set(0xffe8cc); officeEastLight.intensity = 0; officeEastLight.distance = 12.5; officeEastLight.decay = 1.0; officeEastLight.position.set(17.5, 5.5, 11.5); }
        /* 쉼터 — am44: 훨씬 더 어둡고 깊은 따뜻한 주황/앰버 밤 무드 (하늘 반구광·달빛도 main.js 가 함께 낮춘다) */
        shelterLight.color.set(0xff9840); shelterLight.intensity = 14; shelterLight.distance = 40; shelterLight.decay = 1.45; shelterLight.position.set(0.5, 8.8, -10.5);
        fillW.color.set(0xff9a44); fillW.intensity = 1.2; fillW.distance = 22; fillW.decay = 1.6; fillW.position.set(-15.5, 7.5, -12.5);
        fillE.color.set(0xff9a44); fillE.intensity = 1.2; fillE.distance = 22; fillE.decay = 1.6; fillE.position.set(15.5, 7.5, -12.5);
        if (shelterWarm) { shelterWarm.color.set(0xff8a36); shelterWarm.intensity = 20; shelterWarm.distance = 26; shelterWarm.decay = 1.4; }
        if (shelterWarmW) { shelterWarmW.color.set(0xff9a44); shelterWarmW.intensity = 9; shelterWarmW.distance = 16; shelterWarmW.decay = 1.5; }
        if (shelterWarmE) { shelterWarmE.color.set(0xff9a44); shelterWarmE.intensity = 9; shelterWarmE.distance = 16; shelterWarmE.decay = 1.5; }
        atticAmb.color.set(0xffb878); atticAmb.intensity = 0.06;
        panelMat.color.set(0x140e08);
        for (const m of pendShadeMats) m.emissiveIntensity = 0.10;
        for (const m of pendGlowMats) m.opacity = 0.05;
        if (atticCozy.fairy) {
          atticCozy.fairy.bulbMat.color.set(0xffd9a0); atticCozy.fairy.bulbMat.emissive.set(0xff9a3c);
          atticCozy.fairy.bulbMat.emissiveIntensity = 3.4;
          atticCozy.fairy.haloMat.opacity = 0.95;
        }
        if (atticCozy.fire) {
          /* am44 — 벽난로 오렌지 불빛이 어두운 쉼터의 주 불빛으로 도드라지게 */
          atticCozy.fire.baseLight = 58;
          atticCozy.fire.fireGlowMat.opacity = 0.66;
          if (atticCozy.fire.fireGlow2Mat) atticCozy.fire.fireGlow2Mat.opacity = 0;
          atticCozy.fire.light.intensity = atticCozy.fire.baseLight;
          if (atticCozy.fire.light2) atticCozy.fire.light2.intensity = 0;
          if (atticCozy.fire.ashMat) atticCozy.fire.ashMat.emissiveIntensity = 1.2;
        }
        return false;
      };
      /* am51 #5 — am48 의 '사무실 존(z>0.35)에서만 밝게' 전환(setAtticOfficeBright)은 완전히 제거했다.
         다락방은 이제 놀이방·사무실 구분 없이 위 setAtticLights 값 하나로 고정이다(위치 기반 전환·블렌드 0).
         (am50 의 밝은 사무실 세팅: atticAmb 2.0 · ambAttic 190/dist140 · officeLight 70/dist46 · officeEastLight 120/dist26 → 폐기) */
      world.atticOfficeBrightOn = false;
      /* am43 — QA·검증용 조명 참조 */
      world.atticLightRefs = { ambAttic, atticAmb, shelterLight, fillW, fillE, officeLight, officeEastLight, shelterWarm, shelterWarmW, shelterWarmE }; 
      world.atticLightState = () => {
        const L = world.atticLightRefs || {}; const g = (l) => l ? +Number(l.intensity).toFixed(2) : null;
        return {
          ambAttic: g(L.ambAttic), officeLight: g(L.officeLight), officeEastLight: g(L.officeEastLight),
          shelterLight: g(L.shelterLight), fillW: g(L.fillW), fillE: g(L.fillE),
          shelterWarm: g(L.shelterWarm), shelterWarmW: g(L.shelterWarmW), shelterWarmE: g(L.shelterWarmE),
          atticAmb: g(L.atticAmb), atticAmbColor: L.atticAmb ? '#' + L.atticAmb.color.getHexString() : null,
          fireBase: atticCozy.fire ? atticCozy.fire.baseLight : null,
          fireGlow: atticCozy.fire ? +atticCozy.fire.fireGlowMat.opacity.toFixed(2) : null,
          fireLight2: atticCozy.fire && atticCozy.fire.light2 ? +atticCozy.fire.light2.intensity.toFixed(2) : null,
          fairy: atticCozy.fairy ? { e: +atticCozy.fairy.bulbMat.emissiveIntensity.toFixed(2), halo: +atticCozy.fairy.haloMat.opacity.toFixed(2) } : null,
          exposure: renderer ? renderer.toneMappingExposure : null,
          lightsOn: world.atticLightsOn,
          officeBright: !!world.atticOfficeBrightOn,
          officeFluor: [],   // am48 — 핀조명 보조등 제거
        };
      };
      /* am41 — 고정 조명 바로 적용 */
      try { world.setAtticLights(); } catch (e) {}
      /* am42 — ESN 벽시계: 실제 현재 시각(로컬)으로 시·분·초침을 매 프레임 갱신 */
      world.updateAtticClock = () => {
        const ck = world.atticClock; if (!ck) return;
        const d = new Date();
        const sec = d.getSeconds() + d.getMilliseconds() / 1000;
        const min = d.getMinutes() + sec / 60;
        const hr = (d.getHours() % 12) + min / 60;
        ck.secHand.rotation.z = -sec * (Math.PI * 2 / 60);
        ck.minHand.rotation.z = -min * (Math.PI * 2 / 60);
        ck.hourHand.rotation.z = -hr * (Math.PI * 2 / 12);
      };
      try { world.updateAtticClock(); } catch (e) {}
      world.atticEnterPos = { x: 0, z: 7.5 };
      world.atticFromBedPos = { x: -20.6, z: -1.0 };   // 1층으로 내려갈 때 침대 옆 자리
    }
  }


  /* ---------------------------------------------------- 모닥불 */
  {
    const fx = 10.6, fz = 1.6;
    const fy = groundHeight(fx, fz);
    const fire = new THREE.Group();
    fire.position.set(fx, fy, fz);
    scene.add(fire);

    const R = mulberry32(303);
    const stoneGeo = new THREE.DodecahedronGeometry(0.22, 0);
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const s = new THREE.Mesh(stoneGeo, new THREE.MeshStandardMaterial({
        color: new THREE.Color().setHSL(0.6, 0.05, 0.24 + R() * 0.12), roughness: 0.95, flatShading: true,
      }));
      s.position.set(Math.cos(a) * 1.28, 0.06, Math.sin(a) * 1.28);
      s.scale.set(0.9 + R() * 0.5, 0.7 + R() * 0.4, 0.9 + R() * 0.5);
      s.rotation.y = R() * 3;
      s.castShadow = true; s.receiveShadow = true;
      fire.add(s);
    }
    const char = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.5, 0.09, 12), new THREE.MeshStandardMaterial({ color: 0x3a1c0c, roughness: 1, emissive: 0xff5a10, emissiveIntensity: 1.4 }));
    char.position.y = 0.05; fire.add(char);

    const logGeo = new THREE.CylinderGeometry(0.115, 0.13, 1.15, 7);
    for (let i = 0; i < 4; i++) {
      const l = new THREE.Mesh(logGeo, new THREE.MeshStandardMaterial({ color: 0x402614, roughness: 0.95, emissive: 0x7a2205, emissiveIntensity: 0.35 }));
      l.position.set(0, 0.16, 0);
      l.rotation.set(Math.PI / 2 - 0.3, (i / 4) * Math.PI, 0);
      l.castShadow = true;
      fire.add(l);
    }

    const flames = [];
    const flameSpec = [
      { w: 1.05, h: 1.75, y: 0.87, o: 0.9, c: 0xffa050, ph: 0 },
      { w: 0.7, h: 1.2, y: 0.6, o: 0.8, c: 0xffcf8a, ph: 1.7 },
      { w: 0.4, h: 0.78, y: 0.39, o: 0.75, c: 0xfff0c8, ph: 3.1 },
    ];
    for (const s of flameSpec) {
      const f = new THREE.Sprite(new THREE.SpriteMaterial({
        map: flameTex, color: s.c, transparent: true, opacity: s.o,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      f.scale.set(s.w, s.h, 1);
      f.position.y = s.y;
      f.userData = { base: s, phase: s.ph };
      fire.add(f);
      flames.push(f);
    }
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xff9a45, transparent: true, opacity: 0.42,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    glow.scale.set(3.6, 3.6, 1);
    glow.position.y = 0.8;
    fire.add(glow);

    const EN = 60, ep = new Float32Array(EN * 3);
    const es = new Float32Array(EN);
    for (let i = 0; i < EN; i++) {
      ep[i * 3] = (Math.random() - 0.5) * 0.7;
      ep[i * 3 + 1] = Math.random() * 1.6;
      ep[i * 3 + 2] = (Math.random() - 0.5) * 0.7;
      es[i] = 0.35 + Math.random() * 0.9;
    }
    const eg = new THREE.BufferGeometry();
    eg.setAttribute('position', new THREE.BufferAttribute(ep, 3));
    const embers = new THREE.Points(eg, new THREE.PointsMaterial({
      size: 0.075, map: flakeTex, color: 0xffb060, transparent: true, opacity: 0.9,
      depthWrite: false, blending: THREE.AdditiveBlending,
    }));
    fire.add(embers);

    for (const [a, d] of [[0.7, 2.7], [3.9, 2.9]]) {
      const b = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.24, 1.45, 9), matLog);
      b.position.set(Math.cos(a) * d, 0.22, Math.sin(a) * d);
      b.rotation.z = Math.PI / 2;
      b.rotation.y = a + 0.4;
      b.castShadow = true;
      fire.add(b);
      const sb = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.05, 0.34), matSnowFlat);
      sb.position.set(Math.cos(a) * d, 0.4, Math.sin(a) * d);
      sb.rotation.y = a + 0.4;
      fire.add(sb);
    }

    const fl = new THREE.PointLight(0xff8a3a, 26, 20, 2);
    fl.position.set(fx, fy + 1.3, fz);
    fl.castShadow = false;
    scene.add(fl);
    world.fireLight = fl;
    world.flames = flames;
    world.fireGlow = glow;
    world.embers = embers;
    world.emberSpeeds = es;
    world.fires = world.fires || [];
    world.fires.push(new THREE.Vector3(fx, fy, fz));
    world.firePos = new THREE.Vector3(fx, fy, fz);
  }

  /* ---------------------------------------------------- 눈사람들 */
  const snowmanData = [];
  for (const cfg of snowmanData) {
    const g = new THREE.Group();
    const y = groundHeight(cfg.x, cfg.z);
    g.position.set(cfg.x, y, cfg.z);
    const s = cfg.s;
    const snowMat2 = new THREE.MeshStandardMaterial({ color: 0xf4f9ff, roughness: 0.72 });
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.8, 18, 14), snowMat2);
    body.position.y = 0.78 * s; body.scale.setScalar(s); body.castShadow = true;
    const mid = new THREE.Mesh(new THREE.SphereGeometry(0.6, 16, 12), snowMat2);
    mid.position.y = 1.5 * s; mid.scale.setScalar(s); mid.castShadow = true;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.44, 16, 12), snowMat2);
    head.position.y = 2.12 * s; head.scale.setScalar(s); head.castShadow = true;
    for (const m of [body, mid, head]) g.add(m);

    const coal = new THREE.MeshStandardMaterial({ color: 0x17130f, roughness: 0.85 });
    for (const ex of [-0.15, 0.15]) {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.055 * s, 8, 6), coal);
      eye.position.set(ex * s, 2.2 * s, 0.4 * s);
      g.add(eye);
    }
    const nose = new THREE.Mesh(new THREE.ConeGeometry(0.07 * s, 0.34 * s, 8), new THREE.MeshStandardMaterial({ color: 0xe07a2f, roughness: 0.7 }));
    nose.position.set(0, 2.11 * s, 0.5 * s);
    nose.rotation.x = Math.PI / 2;
    g.add(nose);
    for (let i = 0; i < 3; i++) {
      const btn = new THREE.Mesh(new THREE.SphereGeometry(0.05 * s, 8, 6), coal);
      btn.position.set(0, (1.85 - i * 0.22) * s, 0.42 * s);
      g.add(btn);
    }
    for (const sx of [-1, 1]) {
      const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.035 * s, 0.025 * s, 0.95 * s, 5), matLog);
      arm.position.set(sx * 0.85 * s, 1.62 * s, 0);
      arm.rotation.z = sx * 1.05;
      arm.rotation.x = 0.15;
      g.add(arm);
    }
    const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.45 * s, 0.11 * s, 7, 16), new THREE.MeshStandardMaterial({ color: cfg.scarf, roughness: 0.9 }));
    scarf.position.y = 1.87 * s;
    scarf.rotation.x = Math.PI / 2;
    g.add(scarf);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(0.2 * s, 0.55 * s, 0.09 * s), new THREE.MeshStandardMaterial({ color: cfg.scarf, roughness: 0.9 }));
    tail.position.set(0.3 * s, 1.6 * s, 0.36 * s);
    tail.rotation.z = 0.25;
    g.add(tail);
    if (cfg.hat) {
      const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.56 * s, 0.56 * s, 0.07 * s, 14), coal);
      brim.position.y = 2.46 * s;
      const top = new THREE.Mesh(new THREE.CylinderGeometry(0.34 * s, 0.36 * s, 0.5 * s, 14), coal);
      top.position.y = 2.72 * s;
      g.add(brim, top);
    }
    const drift = new THREE.Mesh(new THREE.SphereGeometry(1.3 * s, 14, 10), new THREE.MeshStandardMaterial({ color: 0xe9f2ff, roughness: 0.95 }));
    drift.scale.set(1, 0.13, 1);
    drift.position.y = -0.04;
    g.add(drift);

    g.rotation.y = Math.random() * Math.PI * 2;
    scene.add(g);
    world.snowmen.push({
      group: g, scale: s, baseY: y, homeRot: g.rotation.y,
      center: new THREE.Vector3(cfg.x, y + 1.15 * s, cfg.z),
      head: new THREE.Vector3(cfg.x, y + 2.12 * s, cfg.z),
      hitT: 0, cooldown: 0, phase: Math.random() * 6,
    });
    world.colliders.push({ type: 'circle', x: cfg.x, z: cfg.z, r: 0.85 * s });
  }

  /* ---------------------------------------------------- 메모 목록 나무판 */
  {
    const sx = 8.6, sz = 8.2;
    const sy = groundHeight(sx, sz);
    const sign = new THREE.Group();
    sign.position.set(sx, sy, sz);
    sign.rotation.y = -2.25;
    scene.add(sign);

    const postGeo = new THREE.CylinderGeometry(0.1, 0.12, 2.1, 7);
    for (const px of [-1.02, 1.02]) {
      const p = new THREE.Mesh(postGeo, matLog);
      p.position.set(px, 1.0, 0);
      p.castShadow = true;
      sign.add(p);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 6), matSnowFlat);
      cap.position.set(px, 2.06, 0);
      cap.scale.y = 0.5;
      sign.add(cap);
    }
    const boardMat = new THREE.MeshStandardMaterial({ map: signTex, roughness: 0.85 });
    const sideMat = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.9 });
    const board = new THREE.Mesh(new THREE.BoxGeometry(2.5, 1.25, 0.12), [sideMat, sideMat, sideMat, sideMat, boardMat, boardMat]);
    board.position.set(0, 1.55, 0.06);
    board.castShadow = true;
    sign.add(board);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(2.72, 0.14, 0.36), matSnowFlat);
    cap.position.set(0, 2.24, 0.05);
    cap.castShadow = true;
    sign.add(cap);
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.28, 0.22),
      new THREE.MeshStandardMaterial({ color: 0x33220f, emissive: 0xffb765, emissiveIntensity: 1.8 }));
    lamp.position.set(1.02, 2.32, 0);
    sign.add(lamp);
    const gl = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xffc27a, transparent: true, opacity: 0.32,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    gl.scale.set(1.6, 1.6, 1); gl.position.copy(lamp.position);
    sign.add(gl);

    world.interactives.sign = {
      group: sign, pos: new THREE.Vector3(sx, sy, sz), radius: 4.2,
      board, label: '트리 편지함',
    };
    world.colliders.push({ type: 'circle', x: sx, z: sz, r: 1.35 });
  }


  // 광장 정중앙 한음이 왕눈사람 (트리 절반 크기 포토존)
  {
    const gx = 16.5, gz = 14.5;
    const gy = groundHeight(gx, gz);
    let giantLabelSp = null;
    const giant = buildSnowman({ species: 'cat', scale: 4.4, scarf: 0xc83a34, heartEars: true });
    giant.position.set(gx, gy, gz);
    giant.rotation.y = -0.22;
    scene.add(giant);
    const gLight = new THREE.PointLight(0xfff1d6, 52, 28, 2);
    gLight.position.set(gx - 1.5, gy + 8.5, gz + 4.2);
    scene.add(gLight);
    // 왕눈사람 '장한음' 이름표
    {
      const c = makeCanvas(512, 144), g = c.getContext('2d');
      g.fillStyle = 'rgba(14, 24, 42, 0.78)';
      g.strokeStyle = 'rgba(255, 224, 150, 0.85)';
      g.lineWidth = 6;
      const r = 56;
      g.beginPath();
      g.moveTo(r + 12, 16); g.lineTo(500 - r, 16);
      g.quadraticCurveTo(500, 16, 500, 16 + r);
      g.lineTo(500, 128 - r);
      g.quadraticCurveTo(500, 128, 500 - r, 128);
      g.lineTo(r + 12, 128);
      g.quadraticCurveTo(12, 128, 12, 128 - r);
      g.lineTo(12, 16 + r);
      g.quadraticCurveTo(12, 16, r + 12, 16);
      g.closePath();
      g.fill(); g.stroke();
      g.font = 'bold 62px "Noto Sans KR", "Apple SD Gothic Neo", sans-serif';
      g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillStyle = '#fff5d6';
      g.fillText('⛄ 장한음', 256, 74);
      const t = tex(c);
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, fog: false }));
      sp.position.set(gx, gy + 9.2, gz);
      sp.scale.set(4.8, 1.35, 1);
      scene.add(sp);
      giantLabelSp = sp;      // 생일 모드 고깔모자를 쓰면 이름표를 모자 위로 올린다(main.js)
    }
    const giantOrnLayer = new THREE.Group();
    giantOrnLayer.position.set(gx, gy, gz);
    giantOrnLayer.rotation.y = -0.22;
    scene.add(giantOrnLayer);
    const giantSlots = [];
    const GS = 4.4;
    for (let i = 0; i < 40; i++) {
      const onHead = i >= 26;
      const idx = onHead ? i - 26 : i;
      const cnt = onHead ? 14 : 26;
      const t = (idx + 0.5) / cnt;
      if (!onHead) {
        // 몸통 타원체(center y=0.48*GS, rx=0.45*1.02*GS, ry=0.45*0.99*GS, rz=0.45*0.96*GS)
        const phi = lerp(-0.42, 0.22, t);
        const theta = (idx * 2.399963 + 0.4) % (Math.PI * 2);
        const nx = Math.cos(phi) * Math.cos(theta);
        const ny = Math.sin(phi);
        const nz = Math.cos(phi) * Math.sin(theta);
        const v = new THREE.Vector3(
          nx * (0.45 * 1.02 * GS + 0.03),
          0.48 * GS + ny * (0.45 * 0.99 * GS + 0.03),
          nz * (0.45 * 0.96 * GS + 0.03)
        );
        v.normal = new THREE.Vector3(nx, ny, nz).normalize();
        giantSlots.push(v);
      } else {
        // 머리 타원체 — 얼굴 정면(theta≈PI/2 근처)은 피해서 양 볼·이마·옆뒤 배치
        const phi = lerp(-0.20, 0.42, t);
        const rawA = (idx * 2.399963) % (Math.PI * 1.45);
        const theta = Math.PI * 0.78 + rawA; // 정면(+Z, PI/2)을 피한 260도 호
        const nx = Math.cos(phi) * Math.cos(theta);
        const ny = Math.sin(phi);
        const nz = Math.cos(phi) * Math.sin(theta);
        const v = new THREE.Vector3(
          nx * (0.58 * 1.02 * GS + 0.03),
          1.20 * GS + ny * (0.58 * 0.98 * GS + 0.03),
          nz * (0.58 * 1.00 * GS + 0.03)
        );
        v.normal = new THREE.Vector3(nx, ny, nz).normalize();
        giantSlots.push(v);
      }
    }
    world.giantSnowman = {
      group: giant,
      label: giantLabelSp,
      pos: new THREE.Vector3(gx, gy, gz),
      slots: giantSlots,
      layer: giantOrnLayer,
      radius: 2.9,
    };
    world.colliders.push({ type: 'circle', x: gx, z: gz, r: 3.25 });
  }

  /* ---------------------------------------------------- 썰매 (언덕 곳곳에 3대) */
  {
    world.sleds = [];
    const makeSled = (sx, sz, flagHex, faceYaw) => {
      const sy = groundHeight(sx, sz);
      const sled = new THREE.Group();
      sled.position.set(sx, sy + 0.12, sz);
      scene.add(sled);

      const runnerMat = new THREE.MeshStandardMaterial({ color: 0x9d3232, roughness: 0.6 });
      const slatMat = new THREE.MeshStandardMaterial({ color: 0x8a5a34, roughness: 0.85 });
      for (const px of [-0.38, 0.38]) {
        const run = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.09, 1.9), runnerMat);
        run.position.set(px, 0.05, 0);
        sled.add(run);
        const tip = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.28, 0.1), runnerMat);
        tip.position.set(px, 0.16, 0.95);
        tip.rotation.x = -0.6;
        sled.add(tip);
        for (const pz of [-0.6, 0.4]) {
          const leg = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.2, 0.07), runnerMat);
          leg.position.set(px, 0.18, pz);
          sled.add(leg);
        }
      }
      for (let i = 0; i < 5; i++) {
        const slat = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.06, 0.16), slatMat);
        slat.position.set(0, 0.3, -0.72 + i * 0.38);
        slat.castShadow = true;
        sled.add(slat);
      }
      const snowTop = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.05, 0.5), matSnowFlat);
      snowTop.position.set(0, 0.35, -0.4);
      sled.add(snowTop);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1.1, 5), matLog);
      pole.position.set(-0.36, 0.85, -0.82);
      sled.add(pole);
      const flag = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.2, 0.02), new THREE.MeshStandardMaterial({ color: flagHex, roughness: 0.8, side: THREE.DoubleSide }));
      flag.position.set(-0.18, 1.3, -0.82);
      sled.add(flag);
      sled.scale.setScalar(1.18);
      const rope = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.022, 5, 10), new THREE.MeshStandardMaterial({ color: 0xd9c39a, roughness: 1 }));
      rope.position.set(0, 0.2, 0.98);
      rope.rotation.x = Math.PI / 2;
      sled.add(rope);

      // 썰매를 끄는 멋지고 디테일한 루돌프
      const rudolph = new THREE.Group();
      const rFur = new THREE.MeshStandardMaterial({ color: 0x7a4829, roughness: 0.72 });
      const rFurDark = new THREE.MeshStandardMaterial({ color: 0x5c341c, roughness: 0.78 });
      const rBelly = new THREE.MeshStandardMaterial({ color: 0xe6ccb2, roughness: 0.8 });
      const rHoof = new THREE.MeshStandardMaterial({ color: 0x1e1815, roughness: 0.5 });
      const rAntler = new THREE.MeshStandardMaterial({ color: 0x452b18, roughness: 0.65 });
      const rNose = new THREE.MeshStandardMaterial({ color: 0xff1e33, emissive: 0xff1128, emissiveIntensity: 1.0, roughness: 0.25 });
      const rEye = new THREE.MeshBasicMaterial({ color: 0x120e0d });
      const rEyeHi = new THREE.MeshBasicMaterial({ color: 0xffffff });
      const rHarness = new THREE.MeshStandardMaterial({ color: 0xb81d2c, roughness: 0.48 });
      const rGold = new THREE.MeshStandardMaterial({ color: 0xffd25a, metalness: 0.65, roughness: 0.28 });

      // 탄탄한 가슴 + 몸통 + 등 라인
      const rChest = new THREE.Mesh(new THREE.SphereGeometry(0.32, 12, 10), rFur);
      rChest.scale.set(0.92, 1.0, 1.08);
      rChest.position.set(0, 0.68, 0.24);
      rChest.castShadow = true;
      rudolph.add(rChest);

      const rTorso = new THREE.Mesh(new THREE.CapsuleGeometry(0.27, 0.52, 6, 12), rFur);
      rTorso.rotation.x = Math.PI / 2;
      rTorso.position.set(0, 0.65, -0.05);
      rTorso.castShadow = true;
      rudolph.add(rTorso);

      const rBel = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 8), rBelly);
      rBel.scale.set(0.8, 0.72, 1.45);
      rBel.position.set(0, 0.56, 0.02);
      rudolph.add(rBel);

      // 힘찬 목 + 크림색 가슴 털(Mane)
      const rNeck = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.24, 0.48, 10), rFur);
      rNeck.position.set(0, 0.92, 0.36);
      rNeck.rotation.x = 0.42;
      rNeck.castShadow = true;
      rudolph.add(rNeck);

      const rMane = new THREE.Mesh(new THREE.ConeGeometry(0.19, 0.38, 8), rBelly);
      rMane.position.set(0, 0.76, 0.45);
      rMane.rotation.x = 2.65;
      rudolph.add(rMane);

      // 다리 4개 (허벅지/무릎/발목 + 검은 발굽)
      const rLegs = [];
      for (const lx of [-0.17, 0.17]) {
        for (const lz of [-0.28, 0.24]) {
          const legPivot = new THREE.Group();
          legPivot.position.set(lx, 0.56, lz);
          const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.055, 0.28, 8), lz < 0 ? rFurDark : rFur);
          upper.position.set(0, -0.14, 0);
          upper.castShadow = true;
          legPivot.add(upper);
          const lower = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.042, 0.24, 8), rFur);
          lower.position.set(0, -0.38, 0.01);
          lower.castShadow = true;
          legPivot.add(lower);
          const hoof = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.056, 0.07, 8), rHoof);
          hoof.position.set(0, -0.52, 0.02);
          legPivot.add(hoof);
          rudolph.add(legPivot);
          rLegs.push({ mesh: legPivot, phase: (lz > 0 ? 0 : Math.PI) + (lx > 0 ? 0 : Math.PI * 0.5) });
        }
      }

      // 꼬리
      const rTail = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.18, 7), rBelly);
      rTail.position.set(0, 0.75, -0.48);
      rTail.rotation.x = -0.8;
      rudolph.add(rTail);

      // 머리 + 또렷한 눈 + 빛나는 루비 코 + 3갈래 사슴 뿔
      const rHead = new THREE.Group();
      rHead.position.set(0, 1.15, 0.48);
      const rSkull = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 10), rFur);
      rSkull.scale.set(0.92, 0.92, 1.18);
      rSkull.castShadow = true;
      rHead.add(rSkull);

      const rSnout = new THREE.Mesh(new THREE.CapsuleGeometry(0.105, 0.14, 6, 10), rBelly);
      rSnout.rotation.x = Math.PI / 2 + 0.15;
      rSnout.position.set(0, -0.05, 0.22);
      rHead.add(rSnout);

      const rNoseMesh = new THREE.Mesh(new THREE.SphereGeometry(0.074, 12, 12), rNose);
      rNoseMesh.position.set(0, -0.02, 0.36);
      rHead.add(rNoseMesh);

      for (const ex of [-0.11, 0.11]) {
        const eye = new THREE.Mesh(new THREE.SphereGeometry(0.038, 8, 8), rEye);
        eye.position.set(ex, 0.06, 0.21);
        rHead.add(eye);
        const hi = new THREE.Mesh(new THREE.SphereGeometry(0.014, 6, 6), rEyeHi);
        hi.position.set(ex + (ex > 0 ? -0.01 : 0.01), 0.075, 0.24);
        rHead.add(hi);
      }

      for (const side of [-1, 1]) {
        const ear = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.18, 6), rFur);
        ear.position.set(side * 0.21, 0.10, -0.05);
        ear.rotation.z = -side * 0.95;
        rHead.add(ear);
        const earIn = new THREE.Mesh(new THREE.ConeGeometry(0.04, 0.12, 6), rBelly);
        earIn.position.set(side * 0.21, 0.095, -0.03);
        earIn.rotation.z = -side * 0.95;
        rHead.add(earIn);

        // 3갈래 웅장한 사슴 뿔
        const antBase = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.028, 0.44, 6), rAntler);
        antBase.position.set(side * 0.12, 0.36, -0.04);
        antBase.rotation.z = -side * 0.36;
        antBase.rotation.x = -0.15;
        rHead.add(antBase);

        const antFront = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.020, 0.22, 6), rAntler);
        antFront.position.set(side * 0.15, 0.36, 0.07);
        antFront.rotation.x = 0.65;
        antFront.rotation.z = -side * 0.3;
        rHead.add(antFront);

        const antTop = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.018, 0.24, 6), rAntler);
        antTop.position.set(side * 0.23, 0.50, -0.06);
        antTop.rotation.z = -side * 0.65;
        rHead.add(antTop);
      }
      rudolph.add(rHead);

      // 화려한 빨간 가죽 + 금방울 마구(Harness) & 안장
      const rCollar = new THREE.Mesh(new THREE.TorusGeometry(0.23, 0.045, 8, 18), rHarness);
      rCollar.rotation.x = Math.PI / 2 + 0.32;
      rCollar.position.set(0, 0.78, 0.29);
      rudolph.add(rCollar);

      const rSaddle = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.12, 0.34), rHarness);
      rSaddle.position.set(0, 0.87, -0.05);
      rudolph.add(rSaddle);
      const rSaddleTrim = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.04, 0.36), rGold);
      rSaddleTrim.position.set(0, 0.82, -0.05);
      rudolph.add(rSaddleTrim);

      for (const [bx, by, bz] of [[0, 0.68, 0.49], [-0.14, 0.73, 0.43], [0.14, 0.73, 0.43]]) {
        const bell = new THREE.Mesh(new THREE.SphereGeometry(0.048, 8, 8), rGold);
        bell.position.set(bx, by, bz);
        rudolph.add(bell);
      }

      // 황금 고삐가 썰매 양쪽까지 연결
      for (const rx of [-0.24, 0.24]) {
        const rein = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1.48, 6), rGold);
        rein.rotation.x = Math.PI / 2;
        rein.position.set(rx, 0.64, -0.68);
        rudolph.add(rein);
      }
      rudolph.position.set(0, -0.04, 1.80);
      sled.add(rudolph);

      const gx = groundHeight(sx + 1, sz) - groundHeight(sx - 1, sz);
      const gz = groundHeight(sx, sz + 1) - groundHeight(sx, sz - 1);
      /* faceYaw를 주면 그 방향(주로 언덕 아래·광장 쪽)으로 세운다 */
      sled.rotation.y = typeof faceYaw === 'number' ? faceYaw : Math.atan2(-gx, -gz);
      const fx = Math.sin(sled.rotation.y), fz = Math.cos(sled.rotation.y);
      const slopeF = (groundHeight(sx + fx * 1.1, sz + fz * 1.1) - groundHeight(sx - fx * 1.1, sz - fz * 1.1)) / 2.2;
      sled.rotation.x = -Math.atan(slopeF) * 0.85;
      sled.position.y = sy + 0.16;

      const rec = {
        group: sled, home: new THREE.Vector3(sx, sy + 0.16, sz),
        homeRot: sled.rotation.y, pos: new THREE.Vector3(sx, sy + 0.16, sz),
        radius: 3.2, riding: false, spawnT: 0, rudolphLegs: rLegs,
      };
      world.sleds.push(rec);
      return rec;
    };

    const sledA = makeSled(-21.5, 7.0, 0xc2453c);   // 언덕 위 출발점 (기존)
    makeSled(-26.0, 13.5, 0x3f7fb8);                // 언덕 중턱 다른 편
    // 언덕 반대쪽 사면 — 오두막이 아니라 언덕 아래(광장) 쪽을 바라보게
    makeSled(-24.0, -3.0, 0x4f9a5c, Math.atan2(-2 - (-24.0), -1 - (-3.0)));
    world.sled = sledA;                              // 기존 참조 호환
    world.interactives.sled = { group: sledA.group, pos: sledA.home.clone(), radius: 3.6, label: '썰매 타기' };
  }

  /* ---------------------------------------------------- 축음기 */
  {
    const gx = 5.4, gz = 8.2;
    const gy = groundHeight(gx, gz);
    const gram = new THREE.Group();
    gram.position.set(gx, gy, gz);
    gram.rotation.y = 0.25;
    scene.add(gram);

    const base = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.36, 0.85), new THREE.MeshStandardMaterial({ color: 0x5a3520, roughness: 0.7 }));
    base.position.y = 0.18; base.castShadow = true;
    gram.add(base);
    const baseSnow = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.05, 0.9), matSnowFlat);
    baseSnow.position.y = 0.38;
    gram.add(baseSnow);
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.035, 20), new THREE.MeshStandardMaterial({ color: 0x14100e, roughness: 0.5 }));
    disc.position.y = 0.42;
    gram.add(disc);
    const label = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.04, 16), new THREE.MeshStandardMaterial({ color: 0xd8b06a, roughness: 0.6 }));
    label.position.y = 0.425;
    gram.add(label);
    const horn = new THREE.Mesh(
      new THREE.ConeGeometry(0.46, 0.85, 18, 1, true),
      new THREE.MeshStandardMaterial({ color: 0xc9a24a, roughness: 0.35, metalness: 0.75, side: THREE.DoubleSide })
    );
    horn.position.set(0.05, 0.95, -0.12);
    horn.rotation.x = -2.5;
    horn.rotation.z = 0.18;
    gram.add(horn);
    const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.42, 8), new THREE.MeshStandardMaterial({ color: 0xb08c3c, roughness: 0.4, metalness: 0.7 }));
    tube.position.set(0.02, 0.6, 0.02);
    tube.rotation.x = 0.4;
    gram.add(tube);
    const stand = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.4, 0.3), matLog);
    stand.position.set(-0.3, 0.6, 0.28);
    stand.rotation.x = -0.4;
    gram.add(stand);

    world.gramophone = { group: gram, disc, pos: new THREE.Vector3(gx, gy, gz), radius: 3.2 };
    world.colliders.push({ type: 'circle', x: gx, z: gz, r: 1.0 });
    world.interactives.music = { group: gram, pos: new THREE.Vector3(gx, gy, gz), radius: 3.2, label: '축음기' };
  }

  /* ---------------------------------------------------- 울타리 · 랜턴 · 돌길 */
  {
    const R = mulberry32(21);
    const stoneGeo = new THREE.CylinderGeometry(0.26, 0.29, 0.05, 8);
    const stones = new THREE.InstancedMesh(stoneGeo, new THREE.MeshStandardMaterial({ color: 0xc9d7ea, roughness: 0.96 }), 22);
    const d = new THREE.Object3D();
    for (let i = 0; i < 22; i++) {
      const t = i / 21;
      const x = Math.sin(t * 2.4) * 2.0 + (R() - 0.5) * 0.5;
      const z = lerp(2.0, 13.0, t);
      d.position.set(x, groundHeight(x, z) + 0.012, z);
      d.rotation.set(0, R() * 3, 0);
      d.scale.set(0.7 + R() * 0.6, 1, 0.7 + R() * 0.6);
      d.updateMatrix(); stones.setMatrixAt(i, d.matrix);
    }
    stones.receiveShadow = true;
    scene.add(stones);

    // 광장 둘레 울타리 (트리 뒤쪽은 비워 둔다)
    const plazaFence = { posts: [], rails: [] };     // 2026-12-24 am7 — 리본·호랑가시 가랜드용 좌표
    const fenceArc = (from, to, rad, segs) => {
      for (let i = 0; i <= segs; i++) {
        const a = lerp(from, to, i / segs);
        const x = Math.cos(a) * rad, z = Math.sin(a) * rad - 4;
        const y = groundHeight(x, z);
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 1.15, 6), matLog);
        post.position.set(x, y + 0.55, z);
        post.castShadow = true;
        scene.add(post);
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.11, 7, 5), matSnowFlat);
        cap.position.set(x, y + 1.12, z);
        cap.scale.z = 0.6;
        scene.add(cap);
        plazaFence.posts.push({ x, y, z });
        if (i < segs) {
          const a2 = lerp(from, to, (i + 1) / segs);
          const x2 = Math.cos(a2) * rad, z2 = Math.sin(a2) * rad - 4;
          const mx = (x + x2) / 2, mz = (z + z2) / 2;
          const my = groundHeight(mx, mz);
          plazaFence.rails.push({ ax: x, ay: y, az: z, bx: x2, by: groundHeight(x2, z2), bz: z2 });
          for (const hh of [0.42, 0.86]) {
            const len = Math.hypot(x2 - x, z2 - z) * 1.05;
            const rail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, len), matLog);
            rail.position.set(mx, my + hh, mz);
            rail.rotation.y = Math.atan2(x2 - x, z2 - z);
            scene.add(rail);
          }
        }
      }
    };
    fenceArc(0.28, 1.15, 13.5, 8);
    fenceArc(1.98, 2.85, 13.5, 8);


    // 제2의 마을(2번 트리) 연결 돌길
    const stones2 = new THREE.InstancedMesh(stoneGeo, new THREE.MeshStandardMaterial({ color: 0xc9d7ea, roughness: 0.96 }), 14);
    for (let i = 0; i < 14; i++) {
      const t = i / 13;
      const x = lerp(12.2, 22.0, t) + Math.sin(t * 3.1) * 0.6;
      const z = lerp(-2.8, -8.8, t) + Math.cos(t * 2.5) * 0.4;
      d.position.set(x, groundHeight(x, z) + 0.014, z);
      d.rotation.set(0, R() * 3, 0);
      d.scale.set(0.75 + R() * 0.55, 1, 0.75 + R() * 0.55);
      d.updateMatrix(); stones2.setMatrixAt(i, d.matrix);
    }
    stones2.receiveShadow = true;
    scene.add(stones2);

    // 제2의 마을 둘레 울타리 (메인 광장 쪽 입구만 비워 둔다)
    const fenceArc2 = (from, to, rad, segs) => {
      for (let i = 0; i <= segs; i++) {
        const a = lerp(from, to, i / segs);
        const x = 28 + Math.cos(a) * rad, z = -12 + Math.sin(a) * rad;
        const y = groundHeight(x, z);
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 1.15, 6), matLog);
        post.position.set(x, y + 0.55, z);
        post.castShadow = true;
        scene.add(post);
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.11, 7, 5), matSnowFlat);
        cap.position.set(x, y + 1.12, z);
        cap.scale.z = 0.6;
        scene.add(cap);
        plazaFence.posts.push({ x, y, z });
        if (i < segs) {
          const a2 = lerp(from, to, (i + 1) / segs);
          const x2 = 28 + Math.cos(a2) * rad, z2 = -12 + Math.sin(a2) * rad;
          const mx = (x + x2) / 2, mz = (z + z2) / 2;
          const my = groundHeight(mx, mz);
          plazaFence.rails.push({ ax: x, ay: y, az: z, bx: x2, by: groundHeight(x2, z2), bz: z2 });
          for (const hh of [0.42, 0.86]) {
            const len = Math.hypot(x2 - x, z2 - z) * 1.05;
            const rail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, len), matLog);
            rail.position.set(mx, my + hh, mz);
            rail.rotation.y = Math.atan2(x2 - x, z2 - z);
            scene.add(rail);
          }
        }
      }
    };
    fenceArc2(-1.85, 0.45, 11.8, 10);
    fenceArc2(0.85, 2.35, 11.8, 7);
    world.plazaFence = plazaFence;

    // 제2의 마을 밝은 랜턴 기둥 4개 + 조명
    const v2Lanterns = [[20.5, -9.2], [24.2, -3.5], [35.5, -7.5], [31.5, -19.8]];
    v2Lanterns.forEach(([lx, lz], idx) => {
      const ly = groundHeight(lx, lz);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.095, 2.35, 6), matLog);
      post.position.set(lx, ly + 1.12, lz);
      post.castShadow = true;
      scene.add(post);
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.06, 0.06), matLog);
      arm.position.set(lx + 0.18, ly + 2.26, lz);
      scene.add(arm);
      const lamp = new THREE.Mesh(
        new THREE.BoxGeometry(0.24, 0.30, 0.24),
        new THREE.MeshStandardMaterial({ color: 0xffe4aa, emissive: 0xffc66e, emissiveIntensity: 2.3, roughness: 0.25 })
      );
      lamp.position.set(lx + 0.34, ly + 2.08, lz);
      scene.add(lamp);
      const lg = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xffd288, transparent: true, opacity: 0.72, blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      lg.scale.set(2.3, 2.3, 1);
      lg.position.set(lx + 0.34, ly + 2.08, lz);
      scene.add(lg);
    });

    // 제2의 마을 전용 모닥불 (2번 트리 앞쪽)
    {
      const f2x = 22.8, f2z = -7.2;
      const f2y = groundHeight(f2x, f2z);
      const fire2 = new THREE.Group();
      fire2.position.set(f2x, f2y, f2z);
      scene.add(fire2);
      const stGeo2 = new THREE.DodecahedronGeometry(0.21, 0);
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2;
        const s = new THREE.Mesh(stGeo2, new THREE.MeshStandardMaterial({
          color: new THREE.Color().setHSL(0.6, 0.05, 0.26), roughness: 0.95, flatShading: true,
        }));
        s.position.set(Math.cos(a) * 1.15, 0.06, Math.sin(a) * 1.15);
        s.castShadow = true; s.receiveShadow = true;
        fire2.add(s);
      }
      const char2 = new THREE.Mesh(
        new THREE.CylinderGeometry(0.38, 0.45, 0.09, 12),
        new THREE.MeshStandardMaterial({ color: 0x3a1c0c, roughness: 1, emissive: 0xff5a10, emissiveIntensity: 1.5 })
      );
      char2.position.y = 0.05; fire2.add(char2);
      const logGeo2 = new THREE.CylinderGeometry(0.11, 0.125, 1.05, 7);
      for (let i = 0; i < 4; i++) {
        const l = new THREE.Mesh(logGeo2, new THREE.MeshStandardMaterial({ color: 0x402614, roughness: 0.95, emissive: 0x7a2205, emissiveIntensity: 0.4 }));
        l.position.set(0, 0.15, 0);
        l.rotation.set(Math.PI / 2 - 0.3, (i / 4) * Math.PI + 0.4, 0);
        l.castShadow = true;
        fire2.add(l);
      }
      for (const s of [
        { w: 0.98, h: 1.65, y: 0.82, o: 0.9, c: 0xffa050, ph: 0.8 },
        { w: 0.65, h: 1.12, y: 0.56, o: 0.8, c: 0xffcf8a, ph: 2.3 },
      ]) {
        const f = new THREE.Sprite(new THREE.SpriteMaterial({
          map: flameTex, color: s.c, transparent: true, opacity: s.o,
          blending: THREE.AdditiveBlending, depthWrite: false,
        }));
        f.scale.set(s.w, s.h, 1); f.position.y = s.y;
        f.userData = { base: s, phase: s.ph };
        fire2.add(f);
        world.flames.push(f);
      }
      const fg2 = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xff9a45, transparent: true, opacity: 0.62,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      fg2.scale.set(4.6, 4.6, 1); fg2.position.y = 0.8;
      fire2.add(fg2);
      /* 2026-12-17 경량화 — 이 모닥불의 점광원(34/24)은 뺐다. 불꽃 스프라이트와 위 불빛
         번짐이 남아 불은 그대로 보이고, 주변은 광장 모닥불·가로등 emissive 가 밝힌다. */
      world.fires = world.fires || [];
      world.fires.push(new THREE.Vector3(f2x, f2y, f2z));
      world.colliders.push({ type: 'circle', x: f2x, z: f2z, r: 1.45 });
    }
    // 추가 모닥불 2곳 (총 4개: 제2의 마을 뒤편 + 오두막 앞쪽)
    for (const [fx3, fz3, phOff] of [[33.2, -16.8, 1.5], [-10.5, -4.5, 2.7]]) {
      const fy3 = groundHeight(fx3, fz3);
      const fire3 = new THREE.Group();
      fire3.position.set(fx3, fy3, fz3);
      scene.add(fire3);
      const stGeo3 = new THREE.DodecahedronGeometry(0.21, 0);
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2;
        const s = new THREE.Mesh(stGeo3, new THREE.MeshStandardMaterial({
          color: new THREE.Color().setHSL(0.6, 0.05, 0.26), roughness: 0.95, flatShading: true,
        }));
        s.position.set(Math.cos(a) * 1.15, 0.06, Math.sin(a) * 1.15);
        s.castShadow = true; s.receiveShadow = true;
        fire3.add(s);
      }
      const char3 = new THREE.Mesh(
        new THREE.CylinderGeometry(0.38, 0.45, 0.09, 12),
        new THREE.MeshStandardMaterial({ color: 0x3a1c0c, roughness: 1, emissive: 0xff5a10, emissiveIntensity: 1.5 })
      );
      char3.position.y = 0.05; fire3.add(char3);
      const logGeo3 = new THREE.CylinderGeometry(0.11, 0.125, 1.05, 7);
      for (let i = 0; i < 4; i++) {
        const l = new THREE.Mesh(logGeo3, new THREE.MeshStandardMaterial({ color: 0x402614, roughness: 0.95, emissive: 0x7a2205, emissiveIntensity: 0.4 }));
        l.position.set(0, 0.15, 0);
        l.rotation.set(Math.PI / 2 - 0.3, (i / 4) * Math.PI + 0.4, 0);
        l.castShadow = true;
        fire3.add(l);
      }
      for (const s of [
        { w: 0.98, h: 1.65, y: 0.82, o: 0.9, c: 0xffa050, ph: phOff },
        { w: 0.65, h: 1.12, y: 0.56, o: 0.8, c: 0xffcf8a, ph: phOff + 1.4 },
      ]) {
        const f = new THREE.Sprite(new THREE.SpriteMaterial({
          map: flameTex, color: s.c, transparent: true, opacity: s.o,
          blending: THREE.AdditiveBlending, depthWrite: false,
        }));
        f.scale.set(s.w, s.h, 1); f.position.y = s.y;
        f.userData = { base: s, phase: s.ph };
        fire3.add(f);
        world.flames.push(f);
      }
      const fg3 = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xff9a45, transparent: true, opacity: 0.48,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      fg3.scale.set(3.8, 3.8, 1); fg3.position.y = 0.8;
      fire3.add(fg3);
      world.fires = world.fires || [];
      world.fires.push(new THREE.Vector3(fx3, fy3, fz3));
      world.colliders.push({ type: 'circle', x: fx3, z: fz3, r: 1.45 });
    }

    // 랜턴 기둥 (기존 5곳 + 광장 전역 가로등 10곳 — 2026-12-14 윤승 님 요청으로 밝기 보강)
    const plazaLamps = [
      [3.2, 9.6, false], [-3.6, 9.4, false], [12.2, 4.2, true], [-12.0, 2.0, true], [2.6, -13.0, false],
      [-7.5, 22.0, true], [9.5, 25.5, false], [-15.5, 36.0, true], [2.5, 41.0, false], [19.5, 39.0, false],
      [25.5, 19.0, true], [-19.5, 13.5, false], [-4.5, 53.5, true], [34.5, 31.0, false],
      /* am29 (2026-12-26) 윤승 님 — 투표판(20,53) 정면 4번째 칸을 가리던 가로등 [17.0, 49.5]는 치웠다 */
    ];
    world.plazaLamps = plazaLamps.map(([x, z]) => ({ x, z, y: groundHeight(x, z) }));   // am7 — 리본·호랑가시 가랜드용
    for (const [x, z, withLight] of plazaLamps) {
      const y = groundHeight(x, z);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.11, 3.0, 8), new THREE.MeshStandardMaterial({ color: 0x3b2c22, roughness: 0.85 }));
      post.position.set(x, y + 1.45, z);
      post.castShadow = true;
      scene.add(post);
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.07, 0.07), new THREE.MeshStandardMaterial({ color: 0x3b2c22, roughness: 0.85 }));
      arm.position.set(x + 0.22, y + 2.92, z);
      scene.add(arm);
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.34, 0.28),
        new THREE.MeshStandardMaterial({ color: 0xfff0c4, emissive: 0xffc86e, emissiveIntensity: 2.6, roughness: 0.25 }));
      lamp.position.set(x + 0.42, y + 2.68, z);
      scene.add(lamp);
      const cap = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.16, 4), new THREE.MeshStandardMaterial({ color: 0x2a1c10, roughness: 0.9 }));
      cap.position.set(x + 0.42, y + 2.93, z);
      cap.rotation.y = Math.PI / 4;
      scene.add(cap);
      const gl = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xffd58e, transparent: true, opacity: 0.4,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      gl.scale.set(2.8, 2.8, 1);
      gl.position.copy(lamp.position);
      scene.add(gl);
      /* 2026-12-16 렉 최적화 — 가로등 PointLight 6개는 밝기 기여가 아주 작은데(3.2)
         Three.js 전방 렌더는 모든 재질 프래그먼트가 점광원을 전부 계산하므로 지운다.
         전구 emissive + 글로우 스프라이트는 그대로라 밤 풍경은 유지된다. */
    }
  }

  /* ---------------------------------------------------- 눈더미 */
  {
    const R = mulberry32(909);
    const geo = new THREE.SphereGeometry(1, 12, 9);
    const inst = new THREE.InstancedMesh(geo, matSnowFlat, 18);
    const d = new THREE.Object3D();
    let n = 0, guard = 0;
    while (n < 18 && guard++ < 400) {
      const a = R() * Math.PI * 2, r = 12 + R() * 30;
      const x = Math.cos(a) * r, z = Math.sin(a) * r - 4;
      if (Math.hypot(x, z + 4) < 9) continue;
      if (Math.hypot(x - 10.6, z - 1.6) < 5.5) continue;
      if (Math.hypot(x - 8.6, z - 8.2) < 4) continue;
      if (Math.hypot(x + 16.5, z + 17) < 11) continue;
      const s = 0.55 + R() * 1.05;
      d.position.set(x, groundHeight(x, z) - 0.12, z);
      d.scale.set(s, s * 0.22, s * (0.65 + R() * 0.5));
      d.rotation.set(0, R() * 3, 0);
      d.updateMatrix(); inst.setMatrixAt(n++, d.matrix);
    }
    inst.castShadow = true; inst.receiveShadow = true;
    scene.add(inst);
  }

  /* ---------------------------------------------------- 숲 */
  {
    const R = mulberry32(20261207);
    const trees = [];
    const sledA = new THREE.Vector2(-21.5, 7), sledB = new THREE.Vector2(-2, -1);
    const segDist = (x, z) => {
      const vx = sledB.x - sledA.x, vz = sledB.y - sledA.y;
      const t = clamp(((x - sledA.x) * vx + (z - sledA.y) * vz) / (vx * vx + vz * vz), 0, 1);
      return Math.hypot(x - (sledA.x + vx * t), z - (sledA.y + vz * t));
    };
    let guard = 0;
    while (trees.length < 9 && guard++ < 1600) {
      const a = R() * Math.PI * 2;
      // 넓혀진 바깥 테두리(반경 46~58)에만 듬성듬성 — 안쪽 광장 시야와 동선은 탁 트인다
      const r = 46 + Math.sqrt(R()) * 12;
      const x = Math.cos(a) * r, z = Math.sin(a) * r - 4;
      if (Math.hypot(x + 16.5, z + 17) < 30) continue;          // 오두막
      if (Math.hypot(x - 28, z + 12) < 20) continue;            // 제2의 마을(2번 트리)
      if (Math.hypot(x - 34, z - 24) < 16) continue;            // 눈오리 경기장·왕눈사람
      if (Math.hypot(x - 10, z - 35) < 20) continue;            // 캠프파이어 자리
      if (Math.hypot(x - 20, z - 53) < 14) continue;            // 투표판 앞 시야·동선
      if (Math.hypot(x - 8.6, z - 8.2) < 40) continue;          // 나무판 앞 시야 확보
      if (Math.hypot(x - 58, z - 30) < 44) continue;            // 12/19 콘서트장 자리 + 12/16 바깥 순환 얼음길
      if (segDist(x, z) < 26) continue;                         // 썰매 길
      if ((world.sleds || []).some((s) => Math.hypot(x - s.home.x, z - s.home.z) < 22)) continue;  // 썰매 자리
      if (trees.some((t) => Math.hypot(t.x - x, t.z - z) < 9)) continue;
      trees.push({ x, z, s: 0.72 + R() * 0.8, rot: R() * Math.PI * 2 });
    }

    /* 2026-12-16 pm2 — 빙판이 북쪽으로 깊어지면서 북쪽 숲 전나무 3그루가 얼음 위에 서게 된다.
       윤승 님 지시(IMG_5510)대로 없애지 않고 빙판 바깥(뒤쪽)으로 자연스럽게 밀어낸다.
       빙판을 만들 때(관리자 모드 또는 본섭 공개)만 적용 — 빙판이 없으면 숲 배치는 예전 그대로다. */
    if (SKATE_BUILD) {
      for (const tr of trees) {
        if (rinkNorm(tr.x, tr.z) > 1.0 && rinkEdgeGap(tr.x, tr.z) > 3.2) continue;   // 이미 빙판 밖
        const dx = tr.x - SKATE_RINK.cx, dz = tr.z - SKATE_RINK.cz;
        const L = Math.hypot(dx, dz) || 1e-4;
        const rr = Math.hypot(dx / SKATE_RINK.rx, dz / SKATE_RINK.rz);
        const edge = L / rr;                                                          // 이 방향으로의 가장자리까지 거리
        const k = (edge + 3.4) / L;                                                   // 테두리 + 3.4m 바깥
        tr.x = SKATE_RINK.cx + dx * k;
        tr.z = SKATE_RINK.cz + dz * k;
      }
    }
    /* 🎣 am104 #44 — 얼음낚시터 동쪽(연못 오른쪽) 시야를 가리던 큰 크리스마스 전나무 1그루 삭제 (인스턴스·장식·충돌 함께 제거) */
    {
      let bi = -1, bd = 3.2;
      trees.forEach((tr, i) => { const dd = Math.hypot(tr.x + 6.54, tr.z + 68.77); if (dd < bd) { bd = dd; bi = i; } });
      if (bi >= 0) trees.splice(bi, 1);
    }
    /* 연말 장식(울타리·미니 트리)이 숲 전나무와 겹치지 않게 좌표를 넘겨 둔다 */
    world.firTreePts = trees;

    const trunkGeo = new THREE.CylinderGeometry(0.15, 0.26, 1.4, 7);
    const trunkInst = new THREE.InstancedMesh(trunkGeo, new THREE.MeshStandardMaterial({ color: 0x4a3020, roughness: 0.95 }), trees.length);
    const coneGeo = new THREE.ConeGeometry(1, 1, 8);
    const layerSpec = [
      { r: 2.0, h: 2.5, base: 0.8 },
      { r: 1.62, h: 2.2, base: 2.05 },
      { r: 1.2, h: 1.95, base: 3.25 },
      { r: 0.78, h: 1.7, base: 4.35 },
    ];
    const greenInst = new THREE.InstancedMesh(coneGeo, matFir, trees.length * layerSpec.length);
    const snowInst = new THREE.InstancedMesh(coneGeo, matSnow, trees.length * layerSpec.length);
    const d = new THREE.Object3D();
    let gi = 0, si = 0;
    trees.forEach((tr, i) => {
      world.colliders.push({ type: 'circle', x: tr.x, z: tr.z, r: 1.35 * tr.s });
      const y = groundHeight(tr.x, tr.z);
      d.position.set(tr.x, y + 0.68 * tr.s, tr.z);
      d.rotation.set(0, tr.rot, 0);
      d.scale.set(tr.s, tr.s, tr.s);
      d.updateMatrix(); trunkInst.setMatrixAt(i, d.matrix);

      layerSpec.forEach((L) => {
        const cy = y + (L.base + L.h / 2) * tr.s;
        d.position.set(tr.x, cy, tr.z);
        d.rotation.set(0, tr.rot, 0);
        d.scale.set(L.r * tr.s, L.h * tr.s, L.r * tr.s);
        d.updateMatrix(); greenInst.setMatrixAt(gi++, d.matrix);

        d.position.set(tr.x, cy + L.h * tr.s * 0.235, tr.z);
        d.scale.set(L.r * 0.58 * tr.s, L.h * 0.45 * tr.s, L.r * 0.58 * tr.s);
        d.updateMatrix(); snowInst.setMatrixAt(si++, d.matrix);
      });
    });
    trunkInst.castShadow = true;
    greenInst.castShadow = true; greenInst.receiveShadow = true;
    snowInst.castShadow = true;
    trunkInst.frustumCulled = false;
    greenInst.frustumCulled = false;
    snowInst.frustumCulled = false;
    scene.add(trunkInst, greenInst, snowInst);

    const driftGeo = new THREE.SphereGeometry(1.5, 10, 7);
    const driftInst = new THREE.InstancedMesh(driftGeo, matSnowFlat, trees.length);
    trees.forEach((tr, i) => {
      const y = groundHeight(tr.x, tr.z);
      d.position.set(tr.x, y + 0.02, tr.z);
      d.rotation.set(0, tr.rot, 0);
      d.scale.set(tr.s, 0.16, tr.s);
      d.updateMatrix(); driftInst.setMatrixAt(i, d.matrix);
    });
    driftInst.receiveShadow = true;
    scene.add(driftInst);

    /* ------------------------------------------------ 배경 소나무 연말 장식 (2026-12-17)
       윤승 님이 보내신 참고 이미지(IMG_5560)대로 숲 전나무마다
         ① 꼭대기 노란 별  ② 나선으로 감아 내려오는 금빛 전구띠  ③ 빨강·연분홍·금빛 오너먼트 방울
       을 단다.
       ★ 렉 방지 — 나무마다 Mesh 를 만들면 9그루 × 수십 개로 드로우콜이 폭발한다.
         종류별로 전 나무의 장식을 InstancedMesh / Points 한 덩어리에 모아
         추가 드로우콜을 5콜(별 1 · 전구 1 · 오너먼트 1 · 전구 후광 1 · 별 후광 1)로 묶는다.
         그림자 패스에 콜이 더 붙지 않도록 장식은 castShadow 를 켜지 않는다(배경 나무라 기여도 없다). */
    {
      const R2 = mulberry32(20261217);
      const TOP_Y = 6.05;             // 4층 원뿔 꼭대기(로컬 높이)
      const TAPER = 2.0 / 5.25;       // 실루엣 기울기 — 밑동 반지름 2.0 / 높이 5.25
      const silR = (y) => Math.max(0, TOP_Y - y) * TAPER;   // 높이 y 에서의 원뿔 반지름

      const starGeo = new THREE.ExtrudeGeometry(starShape(0.62, 0.26), {
        depth: 0.12, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 1,
      });
      starGeo.center();
      const starMat = new THREE.MeshStandardMaterial({
        color: 0xffe6a6, emissive: 0xffb648, emissiveIntensity: 1.25, roughness: 0.3, metalness: 0.45,
      });
      const bulbGeo = new THREE.SphereGeometry(1, 5, 3);   // 후광이 감싸므로 저해상도로 충분(20삼각형)
      const bulbMat = new THREE.MeshStandardMaterial({
        color: 0xffd77a, emissive: 0xffa93c, emissiveIntensity: 1.15, roughness: 0.45, metalness: 0.15,
      });
      const ornBallGeo = new THREE.SphereGeometry(1, 5, 4);   // 30삼각형 — 배경 나무라 이 정도면 충분
      const ornMat = new THREE.MeshStandardMaterial({
        color: 0xffffff, emissive: 0x2a0f08, emissiveIntensity: 1.0, roughness: 0.26, metalness: 0.35,
      });
      const ORN_COLS = [0xcf3548, 0xd8555a, 0xefa3b9, 0xf2bccb, 0xe2b055, 0xc9923c];

      const starSlots = [], bulbPts = [], ornSlots = [];
      const ornLayerW = [3, 3, 2, 2];   // 층별 오너먼트 비중(아래층이 넓어 더 많이)
      trees.forEach((tr) => {
        const gy = groundHeight(tr.x, tr.z);
        const s = tr.s;

        // ① 꼭대기 별 — 광장 쪽을 보는 별 하나 + 90° 돌린 별 하나를 교차로 세워 어느 각도에서도 별로 보이게
        const faceYaw = Math.atan2(-tr.x, -4 - tr.z);
        starSlots.push({ x: tr.x, y: gy + 6.46 * s, z: tr.z, s, yaw: faceYaw });
        starSlots.push({ x: tr.x, y: gy + 6.46 * s, z: tr.z, s, yaw: faceYaw + Math.PI / 2 });

        // ② 나선 전구띠 — 꼭대기 바로 아래에서 밑동 근처까지 2.6바퀴
        const TURNS = 2.6, NB = 84, yTop = 5.82, yBot = 0.92;
        for (let i = 0; i < NB; i++) {
          const t = i / (NB - 1);
          const y = yTop + (yBot - yTop) * t;
          const a = tr.rot + t * Math.PI * 2 * TURNS;
          const rr = silR(y) + 0.16;
          bulbPts.push({ x: tr.x + Math.cos(a) * rr * s, y: gy + y * s, z: tr.z + Math.sin(a) * rr * s, s });
        }

        // ③ 오너먼트 방울 — 가지 표면에 드문드문
        const total = ornLayerW.reduce((a, b) => a + b, 0);
        const cnt = 20 + Math.floor(R2() * 6);
        for (let i = 0; i < cnt; i++) {
          let pick = R2() * total, li = 0;
          while (li < ornLayerW.length - 1 && pick > ornLayerW[li]) { pick -= ornLayerW[li]; li++; }
          const L = layerSpec[li];
          const ly = L.base + L.h * (0.2 + 0.6 * R2());
          const coneR = L.r * (1 - (ly - L.base) / L.h);
          const rr = coneR * (0.84 + 0.06 * R2()) + 0.05;
          const a = i * 2.399963 + tr.rot + R2() * 0.7;
          const size = (0.105 + R2() * 0.075) * s;
          ornSlots.push({
            x: tr.x + Math.cos(a) * rr * s, y: gy + ly * s, z: tr.z + Math.sin(a) * rr * s,
            s: size, c: ORN_COLS[Math.floor(R2() * ORN_COLS.length)],
          });
        }
      });

      /* 바깥 숲 테두리(100~116m) 큰 전나무들에도 별만 하나씩 —
         참고 이미지처럼 뒤쪽 나무들까지 장식된 숲으로 보이게. (기존 별 인스턴스에 얹어 콜 증가 0) */
      (world.rimFirPts || []).forEach((t) => {
        const yaw = Math.atan2(-t.x, -4 - t.z);
        starSlots.push({ x: t.x, y: t.y + t.h - 0.4 + t.h * 0.075, z: t.z, s: t.h * 0.145, yaw });
      });

      const dm = new THREE.Object3D();
      const cTmp = new THREE.Color();
      const addInst = (geo, mat, count) => {
        const im = new THREE.InstancedMesh(geo, mat, count);
        im.frustumCulled = false;
        im.castShadow = false; im.receiveShadow = false;
        scene.add(im);
        return im;
      };

      // ① 별
      const starInst = addInst(starGeo, starMat, starSlots.length);
      starInst.name = 'firDecoStar';
      starSlots.forEach((p, i) => {
        dm.position.set(p.x, p.y, p.z);
        dm.rotation.set(0, p.yaw, 0);
        dm.scale.setScalar(p.s);
        dm.updateMatrix(); starInst.setMatrixAt(i, dm.matrix);
      });

      // ② 전구
      const bulbInst = addInst(bulbGeo, bulbMat, bulbPts.length);
      bulbInst.name = 'firDecoBulb';
      bulbPts.forEach((p, i) => {
        dm.position.set(p.x, p.y, p.z);
        dm.rotation.set(0, 0, 0);
        dm.scale.setScalar(0.088 * p.s);
        dm.updateMatrix(); bulbInst.setMatrixAt(i, dm.matrix);
      });

      // ③ 오너먼트 (색은 인스턴스 컬러로 — 한 콜에 세 색)
      const ornInst = addInst(ornBallGeo, ornMat, ornSlots.length);
      ornInst.name = 'firDecoOrn';
      ornSlots.forEach((p, i) => {
        dm.position.set(p.x, p.y, p.z);
        dm.rotation.set(0, i * 0.9, 0);
        dm.scale.setScalar(p.s);
        dm.updateMatrix(); ornInst.setMatrixAt(i, dm.matrix);
        cTmp.setHex(p.c); ornInst.setColorAt(i, cTmp);
      });
      if (ornInst.instanceColor) ornInst.instanceColor.needsUpdate = true;

      // 후광 — 전구띠는 점 하나로 이어 붙여 ‘빛의 띠’로, 별은 은은한 노란 기운으로
      const haloTex = glowTex;
      const bulbHaloGeo = new THREE.BufferGeometry();
      const bp = new Float32Array(bulbPts.length * 3);
      bulbPts.forEach((p, i) => { bp[i * 3] = p.x; bp[i * 3 + 1] = p.y; bp[i * 3 + 2] = p.z; });
      bulbHaloGeo.setAttribute('position', new THREE.BufferAttribute(bp, 3));
      const bulbHalo = new THREE.Points(bulbHaloGeo, new THREE.PointsMaterial({
        map: haloTex, color: 0xffab4a, size: 0.52, sizeAttenuation: true,
        transparent: true, opacity: 0.34, blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      bulbHalo.frustumCulled = false; bulbHalo.name = 'firDecoBulbHalo';
      scene.add(bulbHalo);

      const starHaloGeo = new THREE.BufferGeometry();
      const sp = new Float32Array(trees.length * 3);
      trees.forEach((tr, i) => {
        sp[i * 3] = tr.x;
        sp[i * 3 + 1] = groundHeight(tr.x, tr.z) + 6.46 * tr.s;
        sp[i * 3 + 2] = tr.z;
      });
      starHaloGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3));
      const starHalo = new THREE.Points(starHaloGeo, new THREE.PointsMaterial({
        map: haloTex, color: 0xffc25e, size: 2.5, sizeAttenuation: true,
        transparent: true, opacity: 0.36, blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      starHalo.frustumCulled = false; starHalo.name = 'firDecoStarHalo';
      scene.add(starHalo);

      world.firDeco = { stars: trees.length * 2 + (world.rimFirPts || []).length, bulbs: bulbPts.length, ornaments: ornSlots.length };

      /* 🎄 2026-12-24 am7 — 윤승 님(IMG_6515) "이런 트리에도 전구 달아주고":
         별만 달려 있던 바깥 숲 테두리 전나무 30그루(100~116m)와 숲 전나무 9그루에
         금색·따뜻한 노랑·빨강·초록 알전구를 InstancedMesh 1개(+후광 Points 1개)로 통합해 달았다.
         · 테두리 전나무: 꼭대기 아래~밑동 위로 나선 2.4바퀴 · 38개씩 (나무 크기에 비례한 크기)
         · 숲 전나무 9그루: 기존 금빛 전구띠 사이사이에 컬러 전구 24개씩 */
      {
        const R3 = mulberry32(20261224);
        const ACC_COLS = [0xffd447, 0xffe08a, 0xff5a4a, 0x4ade80, 0xff8a5c, 0xffc94a];
        const accPts = [];
        (world.rimFirPts || []).forEach((t, ti) => {
          const TURNS = 2.4, NB = 38;
          const baseY = t.y - 0.4, apexY = baseY + t.h;
          for (let i = 0; i < NB; i++) {
            const k = i / (NB - 1);
            const y = apexY - 0.10 * t.h - k * (t.h * 0.66);
            const u = Math.max(0, Math.min(1, (y - baseY) / t.h));
            const rr = t.h * 0.34 * (1 - u) + 0.22;
            const a = ti * 1.7 + k * Math.PI * 2 * TURNS;
            accPts.push({ x: t.x + Math.cos(a) * rr, y, z: t.z + Math.sin(a) * rr, s: t.h * 0.017 + 0.09, c: ACC_COLS[(i + ti) % ACC_COLS.length] });
          }
        });
        trees.forEach((tr, ti) => {
          const gy = groundHeight(tr.x, tr.z), s = tr.s;
          const NB = 24;
          for (let i = 0; i < NB; i++) {
            const k = (i + 0.5) / NB;
            const y = 1.15 + k * 3.95;
            const rr = silR(y) + 0.15;
            const a = tr.rot + 0.45 + k * Math.PI * 2 * 2.5;
            accPts.push({ x: tr.x + Math.cos(a) * rr * s, y: gy + y * s, z: tr.z + Math.sin(a) * rr * s, s: 0.125 * s + 0.035, c: ACC_COLS[(i + ti * 2 + 1) % ACC_COLS.length] });
          }
        });
        if (accPts.length) {
          const accGeo = new THREE.SphereGeometry(1, 6, 4);
          const accMat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, fog: false });
          const accInst = new THREE.InstancedMesh(accGeo, accMat, accPts.length);
          accInst.name = 'firAccentBulb'; accInst.frustumCulled = false; accInst.castShadow = false;
          const dm2 = new THREE.Object3D(); const c2 = new THREE.Color();
          const haloPos = new Float32Array(accPts.length * 3);
          accPts.forEach((p, i) => {
            dm2.position.set(p.x, p.y, p.z); dm2.rotation.set(0, 0, 0); dm2.scale.setScalar(p.s); dm2.updateMatrix();
            accInst.setMatrixAt(i, dm2.matrix);
            c2.setHex(p.c); accInst.setColorAt(i, c2);
            haloPos[i * 3] = p.x; haloPos[i * 3 + 1] = p.y; haloPos[i * 3 + 2] = p.z;
          });
          if (accInst.instanceColor) accInst.instanceColor.needsUpdate = true;
          scene.add(accInst);
          const accHaloGeo = new THREE.BufferGeometry();
          accHaloGeo.setAttribute('position', new THREE.BufferAttribute(haloPos, 3));
          const accHaloMat = new THREE.PointsMaterial({
            map: glowTex, color: 0xffc98a, size: 0.9, sizeAttenuation: true,
            transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false, fog: false,
          });
          const accHalo = new THREE.Points(accHaloGeo, accHaloMat);
          accHalo.name = 'firAccentHalo'; accHalo.frustumCulled = false;
          scene.add(accHalo);
          world.firAccent = { count: accPts.length, colors: ACC_COLS.length, haloMat: accHaloMat, mesh: accInst };
          world.firDeco.bulbs += accPts.length;
          world.firDeco.accent = accPts.length;
        }
      }
    }
  }

  /* ---------------------------------------------------- 눈 내리기
     2026-12-26 am32 — [#146648] 윤승 님 "눈송이가 너무많은거같애":
     화면에 내리는 눈송이 파티클 520 → 260 (약 50%, 브리프 45~55% 범위 — 시야가 깔끔해지고 모바일 프레임도 가볍게).
     2026-12-26 am33 — [#146935] 윤승 님 "눈송이 좀더줄여줘": 260 → 120 (원본 520의 약 23% — 은은하게 내리는 눈송이).
     바닥 눈밭·모을 수 있는 눈송이(flakes) 게임플레이 오브젝트는 그대로 둔다. */
  const snow = { count: 120, pos: null, speed: null, phase: null, points: null };
  {
    const N = snow.count;
    const pos = new Float32Array(N * 3);
    const spd = new Float32Array(N);
    const sph = new Float32Array(N);
    const R = mulberry32(808);
    for (let i = 0; i < N; i++) {
      pos[i * 3] = (R() - 0.5) * 66;
      pos[i * 3 + 1] = R() * 30 - 2;
      pos[i * 3 + 2] = (R() - 0.5) * 66;
      spd[i] = 0.9 + R() * 1.5;
      sph[i] = R() * 6.28;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const m = new THREE.PointsMaterial({
      size: 0.14, map: flakeTex, color: 0xffffff, transparent: true, opacity: 0.9,
      depthWrite: false, sizeAttenuation: true,
    });
    const p = new THREE.Points(g, m);
    p.frustumCulled = false;
    scene.add(p);
    snow.pos = pos; snow.speed = spd; snow.phase = sph; snow.points = p;
    world.snowfall = snow;
  }


  /* ---------------------------------------------------- 30초 눈싸움 대회장 (왼쪽 앞 빈 눈밭) */
  {
    const AX = -2, AZ = -32, AR = 8.6;
    const ay = groundHeight(AX, AZ);
    const arenaGrp = new THREE.Group();

    const ringGeo = new THREE.RingGeometry(AR - 0.35, AR, 56);
    const ringMat = new THREE.MeshStandardMaterial({
      color: 0x9fd8ff, emissive: 0x5ab2ff, emissiveIntensity: 0.55,
      roughness: 0.4, side: THREE.DoubleSide,
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(AX, ay + 0.03, AZ);
    arenaGrp.add(ring);

    const flagColors = [0xd94848, 0x3b82d6];
    for (let i = 0; i < 8; i++) {
      const ang = (i / 8) * Math.PI * 2 + 0.35;
      if (Math.abs(Math.atan2(Math.sin(ang + 0.4), Math.cos(ang + 0.4))) < 0.45) continue;
      const fx = AX + Math.cos(ang) * (AR + 0.5);
      const fz = AZ + Math.sin(ang) * (AR + 0.5);
      const fy = groundHeight(fx, fz);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 2.2, 6), matLog);
      pole.position.set(fx, fy + 1.1, fz);
      pole.castShadow = true;
      arenaGrp.add(pole);
      const flag = new THREE.Mesh(
        new THREE.BoxGeometry(0.65, 0.38, 0.04),
        new THREE.MeshStandardMaterial({ color: flagColors[i % 2], roughness: 0.6 })
      );
      flag.position.set(fx + 0.34, fy + 1.92, fz);
      arenaGrp.add(flag);
    }

    const sx = -2.0, sz = -22.8;
    const sy = groundHeight(sx, sz);
    const sPost = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 1.4, 6), matLog);
    sPost.position.set(sx, sy + 0.7, sz);
    arenaGrp.add(sPost);
    const sBoard = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.72, 0.09), matLog);
    sBoard.position.set(sx, sy + 1.48, sz);
    sBoard.rotation.y = 0;
    arenaGrp.add(sBoard);
    const sCv = document.createElement('canvas');
    sCv.width = 384; sCv.height = 128;
    const sCtx = sCv.getContext('2d');
    sCtx.fillStyle = '#233b56'; sCtx.fillRect(0, 0, 384, 128);
    sCtx.strokeStyle = '#ffd782'; sCtx.lineWidth = 6; sCtx.strokeRect(6, 6, 372, 116);
    sCtx.fillStyle = '#fff5d6'; sCtx.font = 'bold 30px sans-serif'; sCtx.textAlign = 'center';
    sCtx.fillText('❄️ 눈싸움 대회장', 192, 56);
    sCtx.fillStyle = '#9fd8ff'; sCtx.font = '22px sans-serif';
    sCtx.fillText('30초 대결 · 기록판', 192, 94);
    const sTex = new THREE.CanvasTexture(sCv);
    const sFace = new THREE.Mesh(new THREE.PlaneGeometry(1.76, 0.62), new THREE.MeshBasicMaterial({ map: sTex }));
    sFace.position.set(sx, sy + 1.48, sz + 0.05);
    sFace.rotation.y = 0;
    arenaGrp.add(sFace);


    const arenaBots = [];
    for (const [idx, bx, bz, scarfCol] of [[0, AX - 3.2, AZ - 2.4, 0xd94848], [1, AX - 2.6, AZ + 3.2, 0x3b82d6]]) {
      const by = groundHeight(bx, bz);
      const bot = new THREE.Group();
      const b1 = new THREE.Mesh(new THREE.SphereGeometry(0.55, 14, 12), matSnowFlat);
      b1.position.y = 0.5; bot.add(b1);
      const b2 = new THREE.Mesh(new THREE.SphereGeometry(0.38, 14, 12), matSnowFlat);
      b2.position.y = 1.28; bot.add(b2);
      const sc = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.08, 8, 16), new THREE.MeshStandardMaterial({ color: scarfCol, roughness: 0.7 }));
      sc.rotation.x = Math.PI / 2; sc.position.y = 0.96; bot.add(sc);
      const hat = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.36, 12), new THREE.MeshStandardMaterial({ color: 0x222630, roughness: 0.8 }));
      hat.position.y = 1.76; bot.add(hat);
      const eyeMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1a });
      for (const ex of [-0.12, 0.12]) {
        const eye = new THREE.Mesh(new THREE.SphereGeometry(0.045, 8, 8), eyeMat);
        eye.position.set(ex, 1.34, 0.34); bot.add(eye);
      }
      const nose = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.22, 8), new THREE.MeshStandardMaterial({ color: 0xf07828 }));
      nose.rotation.x = Math.PI / 2; nose.position.set(0, 1.26, 0.44); bot.add(nose);
      bot.position.set(bx, by, bz);
      bot.rotation.y = Math.PI * 0.45;
      arenaGrp.add(bot);
      arenaBots.push({ root: bot, baseX: bx, baseZ: bz, baseY: by, phase: idx * 2.1, hitShake: 0 });
    }

    scene.add(arenaGrp);
    /* 2026-12-16 — 관리자 전용 북쪽 스케이트장이 이 자리(-2,-32)와 겹친다.
       스케이트장이 켜져 있는 동안만 이 그룹을 통째로 숨긴다(표식·봇·간판). 일반 모드에는 늘 그대로. */
    world.arenaGroup = arenaGrp;
    world.arenaHiddenBySkate = false;
    world.arena = {
      pos: new THREE.Vector3(AX, ay, AZ),
      signPos: new THREE.Vector3(sx, sy, sz),
      radius: AR,
      bots: arenaBots,
    };
  }

  /* ---------------------------------------------------- 업데이트 */
  let musicPlaying = false;
  world.setMusicPlaying = (on) => { musicPlaying = on; };


  /* ---------------------------------------------------- (am38 제거) 눈오리 땅따먹기 경기장 표식·간판
     2026-12-27 윤승 님 — "눈오리 경기 UI 진입 버튼/매칭/타이머/오버레이 제거" →
     경기장 링·깃발·간판(월드 진입 표식)도 함께 제거. 일반 빈 눈밭을 톡 눌러 만드는 눈오리와
     DB 의 기존 kind='duck' 데이터는 그대로 둔다. */
  {
    world.duckArenaPos = new THREE.Vector3(34, groundHeight(34, 24), 24);
    world.duckArenaHidden = true;
    world.duckSignGroup = null;
    world.duckArenaWant = false;
    world.duckArenaBlockedBySkate = true;
    world.applyDuckArenaVis = () => { world.duckArenaHidden = true; };
    world.setDuckArenaVisible = () => {};
  }

  /* ---------------------------------------------------- 관리자 전용 얼음 스케이트장 + 얼음 동선(복도)
     2026-12-16 윤승 님 — "스케이트 좋아근데 위치를 다르게하고싶어 지도줘바 표시해중게" + 지도(IMG_5499)
     "이런식으로 동선별로 크게크게" / "눈싸움장 대신에 큰 스케이트장"
     · 지도(IMG_5499) + 2026-12-16 pm 그림(IMG_5505) — 북쪽 설원(-3,-40)에 27×12.4m(반지름) 대형 타원 빙판
       (서쪽 -30 ~ 동쪽 24). 예전 북쪽 눈싸움 대회장(-2,-32) 자리와 겹치므로, 이 스케이트장이 켜져 있는
       동안에만 대회장 표식을 숨긴다(일반 모드에서는 그대로).
     · 2026-12-16 pm2 — 윤승 님이 IMG_5510 에 동그라미로 짚은 북쪽 뒷부분을 8~10m 더 깊게:
       타원 (-3,-44.5) 27×17.0 → 남쪽 경계 z≈-27.5(그대로), 북쪽 경계 z≈-61.5.
       그 자리에 서 있던 북쪽 숲 전나무·가로등은 빙판 바깥(뒤쪽)으로 밀어냈다.
     · 빙판 남쪽 입구 → 대형 트리 2(28,-12) 왼쪽(제2의 마을 서쪽) → 대형 트리 1(0,-4) 동쪽 →
       광장 남문 → 왕눈사람(16.5,14.5) 오른쪽·아래 → 아래쪽 설원(22,22) → 중앙 갈림길(5.5,15.5)까지
       폭 5~8m 얼음 길. (마을 남쪽 울타리·가로등·전용 모닥불은 비켜 간다)
     · 갈림길에서 갈래 A(왼쪽 위) 오두막(-16.5,-17)과 메인 트리 1(0,-4) 사이까지,
       갈래 B(왼쪽 아래) 썰매 언덕(-26,20)까지.
     · 서쪽 외곽 순환길: 확장 빙판 남서쪽 출구 → 오두막·썰매 서쪽 바깥 큰 호(x≈-41) → 갈래 B 끝(-25,20.8).
     · 동쪽 외곽 순환길: 확장 빙판 동쪽 출구 → 트리 2(28,-12) 동쪽 바깥(x≈48) → 콘서트장 마당(61,27)
       반경 35m 바깥으로 크게 돌아 → 남동쪽 얼음길(24.4,13.5 부근)에 합류.
     · 복도 폭은 지점마다 [x, z, 반폭] 으로 조금씩 조절해 트리·모닥불·왕눈사람·가로등·울타리·눈오리장을
       비켜 간다. 지형 높이를 따라가므로 눈더미 위로 자연스럽게 얹힌다.
     · 2026-12-16 pm6 — "⛸️ 콘서트장 완전 외곽 일주 순환길 확장": 콘서트장 바깥을 제대로 한 바퀴
       도는 순환길로 다시 깖다. 남쪽 얼음길(21.8,21) → 눈오리 경기장·모닥불 사이 통로 →
       마당(61,27) 바깥 31~33m 를 남·동·북으로 크게 돌아 → 동쪽 순환길(46.8,-2.4) 합류.
       함께 설원·이동 경계 63m → 92m, 지면 170m → 250m, 바깥 전나무 68~80m → 100~116m,
       먼 산 96~130m → 130~176m 로 밀어냈다(자세한 것은 SK_CONCERT 주석 참고).
     · 빌드 조건은 위 SKATE_BUILD — 관리자 모드이거나 본섭 공개(main.js SKATE_PUBLIC=true → opts.skatePublic)일 때.
       2026-12-16 본섭 공개로 일반 유저 화면에도 빙판·얼음길이 나온다. */
  if (SKATE_BUILD) {
    /* 2026-12-16 pm — 윤승 님 그림(IMG_5505)대로 북쪽 빙판을 서쪽(오두막 북쪽 x≈-30)까지 크게 넓히고
       좌우 외곽 순환 얼음길(서쪽 호 · 동쪽 호)을 연결한다.
       2026-12-16 pm2 — 윤승 님이 IMG_5510 동그라미로 짚은 북쪽 뒷부분을 8~10m 더 깊게(SKATE_RINK).
       테두리·눈더미·가로등·iceAt 은 모두 SK_CX/SK_CZ/SK_RX/SK_RZ 하나에서 나오므로 함께 따라온다. */
    const SK_CX = SKATE_RINK.cx, SK_CZ = SKATE_RINK.cz, SK_RX = SKATE_RINK.rx, SK_RZ = SKATE_RINK.rz;
    const SK_JX = 5.5, SK_JZ = 15.5, SK_JR = 3.6;     // 중앙 갈림길
    /* [x, z, 반폭] — 지도에 그려 주신 빨간 선을 그대로 따라간다 */
    const SK_MAIN = [
      [9.5, -29.5, 3.9], [12.5, -25.5, 3.9], [15.5, -21.5, 3.8], [17.5, -17.0, 3.6],
      [18.4, -12.5, 3.3], [16.8, -8.5, 3.1], [16.0, -3.0, 3.2], [16.8, 1.5, 3.1],
      [18.5, 5.5, 3.2], [21.0, 8.0, 3.3], [23.2, 10.5, 3.2], [24.4, 13.5, 2.9],
      [24.2, 16.0, 2.6], [22.6, 18.4, 2.4], [21.8, 21.0, 3.2], [19.5, 22.4, 3.5],
      [16.5, 22.0, 3.6], [13.5, 21.0, 3.6], [11.0, 18.8, 3.6], [8.5, 17.3, 3.7],
      [6.8, 16.4, 3.7], [5.5, 15.5, 3.6],
    ];
    const SK_LEFT = [                                  // 갈래 A — 오두막과 메인 트리 1 사이
      [5.5, 15.5, 3.6], [1.0, 12.5, 3.4], [-1.2, 9.6, 3.4], [-3.2, 6.2, 3.3],
      [-4.8, 2.6, 3.0], [-6.0, -1.2, 2.6], [-6.6, -4.6, 2.2], [-7.4, -8.2, 2.3],
      [-8.6, -11.5, 2.6],
    ];
    const SK_HILL = [                                  // 갈래 B — 썰매 언덕
      [5.5, 15.5, 3.6], [1.5, 16.8, 3.6], [-4.0, 18.0, 3.6], [-10.0, 18.8, 3.6],
      [-15.0, 19.8, 3.6], [-20.5, 20.3, 3.4], [-25.0, 20.8, 3.0],
    ];
    /* 서쪽 외곽 순환길 — 확장 빙판 남서쪽 출구 → 오두막·썰매 3대 서쪽 바깥 큰 호 → 갈래 B 끝(-25, 20.8) */
    const SK_WEST = [
      [-11.0, -33.5, 3.8], [-17.0, -32.0, 3.8], [-23.5, -29.3, 3.7], [-29.5, -26.2, 3.7],
      [-34.6, -22.0, 3.6], [-38.0, -17.0, 3.6], [-39.8, -11.2, 3.6], [-40.5, -4.8, 3.6],
      [-40.8, 1.8, 3.6], [-40.8, 8.2, 3.6], [-40.2, 14.0, 3.5], [-38.2, 18.8, 3.3],
      [-34.4, 22.0, 3.2], [-29.8, 22.8, 3.1], [-26.2, 21.6, 3.0], [-25.0, 20.8, 3.0],
    ];
    /* 동쪽 외곽 순환길 — 확장 빙판 동쪽 출구 → 제2의 마을(트리 2) 동쪽 바깥 → 콘서트장 마당에서
       충분히 비켜(중심 61,27 반경 33m 바깥) 내려와 남동쪽 얼음길(24.4, 13.5 부근)에 합류.
       2026-12-16 pm6 — 마당 북쪽(46.8,-2.4)에서 콘서트장 바깥 일주 순환길(SK_CONCERT)이 갈라진다. */
    const SK_EAST = [
      [12.5, -37.4, 3.8], [18.5, -37.0, 3.8], [24.8, -36.0, 3.7], [30.8, -34.0, 3.6],
      [36.4, -30.5, 3.6], [41.4, -25.7, 3.5], [45.2, -20.2, 3.4], [47.5, -13.8, 3.4],
      [48.2, -7.5, 3.4], [46.8, -2.4, 3.4], [41.8, -0.8, 3.3], [37.5, 3.6, 3.3],
      [33.8, 7.6, 3.2], [31.2, 11.2, 3.2], [29.4, 12.8, 3.1], [27.4, 13.8, 3.0],
      [25.4, 14.2, 2.9], [24.0, 14.4, 2.9],
    ];
    /* 콘서트장 바깥 완전 일주 순환길 — 2026-12-16 pm6 윤승 님 "콘서트장 완전 외곽 일주 순환길"
       · 남쪽 얼음길(21.8,21)에서 갈라져 눈오리 경기장(34,24·r8.4)과 모닥불(13,32·스툴 6.3) 사이
         좁은 통로를 지나(폭 2.8~3.0 으로 좁혀 두 소품 사이로 비집고 지나간다),
       · 콘서트장 마당(중심 61,27 · 원판 24.2m) 바깥 반경 31~33m 를 남 → 동 → 북으로 크게 돌고
         (동쪽 끝 92.4,26.6 — 원판에서 32m 바깥, 남쪽 끝 60,57.8,
          북쪽은 62.4,-6.4 로 동쪽 순환길(SK_EAST) 곁까지),
       · 동쪽 외곽 순환길(SK_EAST)의 (46.8,-2.4) 에 다시 합류한다.
       → 남쪽 얼음길 + 동쪽 순환길과 함께 콘서트장을 한 바퀴 빙 둘러 도는 닫힌 순환로가 된다.
         (전에는 남서쪽만 작게 감싸는 반원이었다. 이제 원판을 어느 쪽에서나 돌 수 있다) */
    const SK_CONCERT = [
      [21.8, 21.0, 3.0], [21.9, 23.6, 3.1], [21.6, 26.6, 2.8], [22.4, 29.4, 2.8],
      [24.0, 32.0, 3.0], [26.6, 34.6, 3.2], [30.4, 39.4, 3.6], [35.4, 45.0, 3.8],
      [41.8, 50.2, 3.9], [50.5, 55.6, 3.9], [60.0, 57.8, 3.9], [69.6, 55.8, 3.9],
      [78.4, 50.8, 3.9], [85.6, 43.8, 3.8], [90.8, 35.4, 3.7], [92.4, 26.6, 3.7],
      [91.2, 17.6, 3.7], [87.0, 8.6, 3.7], [80.4, 1.0, 3.7], [71.6, -4.2, 3.7],
      [62.4, -6.4, 3.7], [54.2, -5.6, 3.7], [46.8, -2.4, 3.6],
    ];
    const skateGrp = new THREE.Group();
    skateGrp.name = 'skateRink';
    scene.add(skateGrp);

    /* ---- 얼음 텍스처 (파스텔 아이스블루 + 은은한 얼음결) ---- */
    const iceTex = (() => {
      const c = document.createElement('canvas'); c.width = 256; c.height = 256;
      const g = c.getContext('2d');
      const grd = g.createLinearGradient(0, 0, 256, 256);
      grd.addColorStop(0, '#7cc9ec');
      grd.addColorStop(0.45, '#67bbe4');
      grd.addColorStop(1, '#93d5f4');
      g.fillStyle = grd; g.fillRect(0, 0, 256, 256);
      const R = mulberry32(412);
      for (let i = 0; i < 34; i++) {
        g.strokeStyle = `rgba(255,255,255,${0.05 + R() * 0.11})`;
        g.lineWidth = 0.8 + R() * 2.0;
        const y = R() * 256;
        g.beginPath(); g.moveTo(-10, y);
        g.bezierCurveTo(80, y + R() * 26 - 13, 170, y + R() * 26 - 13, 266, y + R() * 20 - 10);
        g.stroke();
      }
      for (let i = 0; i < 140; i++) {
        g.fillStyle = `rgba(255,255,255,${0.08 + R() * 0.22})`;
        g.fillRect(R() * 256, R() * 256, 1 + R() * 2, 1 + R() * 2);
      }
      const t = new THREE.CanvasTexture(c);
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = 4;
      return t;
    })();
    const matSkateIce = new THREE.MeshStandardMaterial({
      map: iceTex, color: 0x86cdec, roughness: 0.34, metalness: 0.06,
      emissive: 0x3d90bb, emissiveIntensity: 0.15, side: THREE.DoubleSide,
    });
    const matSkateSnow = new THREE.MeshStandardMaterial({ color: 0xf6fbff, roughness: 0.92, side: THREE.DoubleSide });
    const matSkateLine = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.42, side: THREE.DoubleSide, depthWrite: false });

    /* ---- 중심선 + 폭 배열을 따라가는 리본 (지형 높이 추종) ---- */
    const addPt = (pos, uv, x, z, lift, uvK) => {
      pos.push(x, groundHeight(x, z) + lift, z);
      uv.push(x * uvK, z * uvK);
    };
    /* pts: [[x, z, 반폭], ...] / 오프셋 = 반폭 × k + add */
    function ribbonGeo(pts, kIn, kOut, addIn, addOut, lift, cols = 4, uvK = 0.09) {
      const pos = [], uv = [], idx = [];
      const N = pts.length, C = cols + 1;
      for (let i = 0; i < N; i++) {
        const p = pts[i];
        const pa = pts[Math.max(0, i - 1)], pb = pts[Math.min(N - 1, i + 1)];
        let tx = pb[0] - pa[0], tz = pb[1] - pa[1];
        const tl = Math.hypot(tx, tz) || 1;
        tx /= tl; tz /= tl;
        const nx = -tz, nz = tx;
        const oL = p[2] * kIn + addIn, oR = p[2] * kOut + addOut;
        for (let c = 0; c <= cols; c++) {
          const off = oL + (oR - oL) * (c / cols);
          addPt(pos, uv, p[0] + nx * off, p[1] + nz * off, lift, uvK);
        }
      }
      for (let i = 0; i < N - 1; i++) {
        for (let c = 0; c < cols; c++) {
          const a = i * C + c, b = a + 1, d = (i + 1) * C + c, e = d + 1;
          idx.push(a, d, b, b, d, e);
        }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      g.setIndex(idx);
      g.computeVertexNormals();
      return g;
    }
    const ellipsePts = (rx, rz, n = 120) => {
      const out = [];
      for (let i = 0; i <= n; i++) {
        const a = (i / n) * Math.PI * 2;
        out.push([SK_CX + Math.cos(a) * rx, SK_CZ + Math.sin(a) * rz]);
      }
      return out;
    };
    /* 지형을 따라가는 둥근 마감(끝단) */
    const roundCap = (x, z, r, lift) => {
      const g = new THREE.CircleGeometry(r, 30);
      g.rotateX(-Math.PI / 2);
      const cp = g.attributes.position;
      for (let i = 0; i < cp.count; i++) cp.setY(i, groundHeight(x + cp.getX(i), z + cp.getZ(i)) + lift);
      cp.needsUpdate = true;
      const m = new THREE.Mesh(g, matSkateIce);
      m.position.set(x, 0, z);
      m.receiveShadow = true;
      skateGrp.add(m);
      return m;
    };

    /* ---- 동선 샘플링 (Catmull-Rom + 폭 보간) ---- */
    const sampleRoute = (ctrl) => {
      const curve = new THREE.CatmullRomCurve3(
        ctrl.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'catmullrom', 0.5
      );
      const len = curve.getLength();
      const N = Math.max(18, Math.min(150, Math.round(len / 1.5)));
      const out = [];
      for (let i = 0; i <= N; i++) {
        const u = i / N;
        const p = curve.getPoint(u);
        const f = u * (ctrl.length - 1);
        const a = Math.min(ctrl.length - 1, Math.floor(f));
        const b = Math.min(ctrl.length - 1, a + 1);
        out.push([p.x, p.z, ctrl[a][2] + (ctrl[b][2] - ctrl[a][2]) * (f - a)]);
      }
      return out;
    };

    /* ---- 빙판 둘레 눈 테두리(iceRuns)는 얼음 길을 다 만든 뒤, 길이 지나가는 출입구마다 잘라서 채운다 ---- */
    const iceRuns = [];
    /* 가로등 좌표 — 아래 연말 장식(울타리·미니 트리)이 겹치지 않게 비켜 세우는 데 쓴다 */
    const lampPts = [];

    /* ---- 빙판 (타원) — 지형 높이를 따라가는 방사형 그물 (눈더미가 뚫고 올라오지 않게) ---- */
    {
      const RINGS = 16, SEGS = 110;
      const pos = [SK_CX, groundHeight(SK_CX, SK_CZ) + 0.05, SK_CZ];
      const uv = [SK_CX * 0.09, SK_CZ * 0.09];
      const idx = [];
      for (let r = 1; r <= RINGS; r++) {
        const k = r / RINGS;
        for (let si = 0; si < SEGS; si++) {
          const a = (si / SEGS) * Math.PI * 2;
          const x = SK_CX + Math.cos(a) * SK_RX * k;
          const z = SK_CZ + Math.sin(a) * SK_RZ * k;
          addPt(pos, uv, x, z, 0.05, 0.09);
        }
      }
      for (let si = 0; si < SEGS; si++) idx.push(0, 1 + ((si + 1) % SEGS), 1 + si);
      for (let r = 1; r < RINGS; r++) {
        const a0 = 1 + (r - 1) * SEGS, b0 = 1 + r * SEGS;
        for (let si = 0; si < SEGS; si++) {
          const s1 = (si + 1) % SEGS;
          idx.push(a0 + si, a0 + s1, b0 + si);
          idx.push(a0 + s1, b0 + s1, b0 + si);
        }
      }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      geo.setIndex(idx);
      geo.computeVertexNormals();
      const disc = new THREE.Mesh(geo, matSkateIce);
      disc.receiveShadow = true;
      skateGrp.add(disc);
    }

    /* ---- 빙판 안쪽 라인 · 센터서클 ---- */
    skateGrp.add(new THREE.Mesh(
      ribbonGeo(ellipsePts(SK_RX * 0.86, SK_RZ * 0.86).map((p) => [p[0], p[1], 0.09]),
        -1, 1, 0, 0, 0.064, 2), matSkateLine));
    {
      const cRing = new THREE.Mesh(
        new THREE.RingGeometry(2.2, 2.36, 60),
        new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.34, side: THREE.DoubleSide, depthWrite: false })
      );
      cRing.rotation.x = -Math.PI / 2;
      cRing.position.set(SK_CX, groundHeight(SK_CX, SK_CZ) + 0.057, SK_CZ);
      skateGrp.add(cRing);
    }

    /* ---- 얼음 길 5개 (본선 · 갈래 A · 갈래 B · 서쪽 외곽 순환 · 동쪽 외곽 순환) ---- */
    const routePts = [];
    /* trimA/trimB — 눈 둑·흰 라인을 자르는 점 개수(약 1.5m/점). trimA='rink' 면 빙판 테두리 밖으로
       나간 뒤부터 눈 둑을 시작한다. gaps=[[x,z,r],...] — 합류부·교차점 둘레에서 다른 길의 얼음
       위로 눈 둑이 가로지르지 않게 점별로 눈 둑·흰 라인을 비운다. */
    const buildRoute = (ctrl, lift, capEnds, trimA = 0, trimB = 0, gaps = []) => {
      const pts = sampleRoute(ctrl);
      routePts.push(pts);
      if (trimA === 'rink') {
        let i = 0;
        while (i < pts.length - 2) {
          const nx = (pts[i][0] - SK_CX) / SK_RX, nz = (pts[i][1] - SK_CZ) / SK_RZ;
          if (nx * nx + nz * nz > 1.14) break;      // 빙판 테두리(1.075) 밖
          i++;
        }
        trimA = Math.min(pts.length - 2, i + 3);
      }
      /* 얼음 */
      const ice = new THREE.Mesh(ribbonGeo(pts, -1, 1, 0, 0, lift, 6), matSkateIce);
      ice.receiveShadow = true;
      skateGrp.add(ice);
      /* 눈 둑·흰 라인은 합류부(gaps)를 비워 가며 이어지는 구간마다 따로 만든다 */
      const runs = [];
      let cur = [];
      for (let i = trimA; i < pts.length - trimB; i++) {
        const [x, z] = pts[i];
        if (gaps.some(([gx, gz, gr]) => Math.hypot(x - gx, z - gz) <= gr)) {
          if (cur.length > 1) runs.push(cur);
          cur = [];
        } else cur.push(pts[i]);
      }
      if (cur.length > 1) runs.push(cur);
      for (const edgePts of runs) {
        /* 양옆 눈 둑 */
        skateGrp.add(new THREE.Mesh(ribbonGeo(edgePts, 1, 1, 0, 1.15, lift + 0.006, 3), matSkateSnow));
        skateGrp.add(new THREE.Mesh(ribbonGeo(edgePts, -1, -1, 0, -1.15, lift + 0.006, 3), matSkateSnow));
        /* 가장자리 흰 라인 */
        skateGrp.add(new THREE.Mesh(ribbonGeo(edgePts, 1, 1, -0.32, -0.16, lift + 0.010, 2), matSkateLine));
        skateGrp.add(new THREE.Mesh(ribbonGeo(edgePts, -1, -1, 0.32, 0.16, lift + 0.010, 2), matSkateLine));
      }
      /* 끝단 둥근 마감 */
      for (const which of capEnds) {
        const p = which === 'start' ? pts[0] : pts[pts.length - 1];
        roundCap(p[0], p[1], p[2], lift - 0.002);
      }
      return pts;
    };
    const GAP_HILL_END = [-25.0, 20.8, 4.4];      // 갈래 B 끝 ↔ 서쪽 순환길 합류부
    const GAP_EAST_JOIN = [24.2, 14.4, 4.6];      // 남동쪽 얼음길 ↔ 동쪽 순환길 합류부
    const GAP_CONCERT_A = [21.8, 21.0, 4.6];      // 남쪽 얼음길 ↔ 콘서트장 바깥 일주 순환길(남쪽 합류)
    const GAP_RING_N = [46.8, -2.4, 4.8];         // 콘서트장 바깥 일주 순환길 ↔ 동쪽 순환길(북쪽 합류)
    const mainPts = buildRoute(SK_MAIN, 0.058, [], 'rink', 6, [GAP_EAST_JOIN, GAP_CONCERT_A]);
    buildRoute(SK_LEFT, 0.062, ['end'], 5, 0);
    buildRoute(SK_HILL, 0.066, ['end'], 5, 0, [GAP_HILL_END]);
    buildRoute(SK_WEST, 0.064, [], 'rink', 0, [GAP_HILL_END]);
    const eastPts = buildRoute(SK_EAST, 0.060, [], 'rink', 0, [GAP_EAST_JOIN, GAP_RING_N]);
    const concertPts = buildRoute(SK_CONCERT, 0.058, [], 4, 4, [GAP_CONCERT_A, GAP_RING_N]);
    /* 중앙 갈림길 — 세 길이 만나는 둥근 광장 / 동쪽 합류부의 둥근 마감 */
    roundCap(SK_JX, SK_JZ, SK_JR, 0.054);
    roundCap(24.2, 14.4, 2.9, 0.054);

    /* ---- 얼음 길 위인지 (길 하나의 중심선 근처) ---- */
    const nearRoute = (x, z, margin) => {
      for (const pts of routePts) {
        for (let i = 0; i < pts.length - 1; i++) {
          const [ax, az, aw] = pts[i], [bx, bz, bw] = pts[i + 1];
          const vx = bx - ax, vz = bz - az;
          const t = clamp(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz), 0, 1);
          const w = aw + (bw - aw) * t;
          if (Math.hypot(x - (ax + vx * t), z - (az + vz * t)) <= w + margin) return true;
        }
      }
      return false;
    };

    /* ---- 빙판 둘레 눈 테두리 — 본선·서쪽·동쪽 얼음길이 지나가는 출입구마다 띠를 끊는다 ---- */
    {
      const N = 260;
      let run = [];
      for (let i = 0; i <= N; i++) {
        const a = (i / N) * Math.PI * 2;
        const x = SK_CX + Math.cos(a) * SK_RX * 1.075, z = SK_CZ + Math.sin(a) * SK_RZ * 1.075;
        if (nearRoute(x, z, 1.45)) {
          if (run.length > 2) iceRuns.push(run);
          run = [];
          continue;
        }
        run.push([x, z, 0.95]);
      }
      if (run.length > 2) iceRuns.push(run);
    }

    /* ---- 얼음 길·빙판 근처인지 (눈더미·가로등을 비켜 놓기) ---- */
    const nearIce = (x, z, margin) => {
      const nx = (x - SK_CX) / SK_RX, nz = (z - SK_CZ) / SK_RZ;
      const rr = Math.sqrt(nx * nx + nz * nz);
      if (rr <= 1.0) return true;
      if ((rr - 1.0) * SK_RZ <= margin) return true;
      if (Math.hypot(x - SK_JX, z - SK_JZ) <= SK_JR + margin) return true;
      return nearRoute(x, z, margin);
    };

    /* ---- 빙판 둘레 눈 테두리 ---- */
    for (const run of iceRuns) {
      const rim = new THREE.Mesh(ribbonGeo(run, 0, 0, 0.95, -0.95, 0.052, 4), matSkateSnow);
      rim.receiveShadow = true;
      skateGrp.add(rim);
    }

    /* ---- 빙판 둘레 눈더미 — am40: 스케이트 모드에서 보이는 눈덩이(눈더미) 수를 절반으로 (74 → 37) ---- */
    {
      const R = mulberry32(1216);
      const lumpPos = [];
      const LUMPS_BEFORE_AM40 = 74;
      const LUMPS_AM40 = 37;
      for (let i = 0; i < LUMPS_AM40; i++) {
        const a = (i / LUMPS_AM40) * Math.PI * 2 + R() * 0.04;
        const rx2 = SK_RX * (1.02 + R() * 0.12), rz2 = SK_RZ * (1.02 + R() * 0.12);
        const x = SK_CX + Math.cos(a) * rx2, z = SK_CZ + Math.sin(a) * rz2;
        if (nearIce(x, z, 1.0)) continue;
        lumpPos.push([x, z, 0.62 + R() * 0.5]);
      }
      const inst = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), matSkateSnow, lumpPos.length);
      const d = new THREE.Object3D();
      lumpPos.forEach(([x, z, s], i) => {
        d.position.set(x, groundHeight(x, z) + 0.02, z);
        d.scale.set(0.72 * s, 0.3 * s, 0.72 * s);
        d.rotation.set(0, R() * 3, 0);
        d.updateMatrix(); inst.setMatrixAt(i, d.matrix);
      });
      inst.receiveShadow = true;
      skateGrp.add(inst);
      world.skateSnowLumps = lumpPos.length;      // am40 — 빙판 둘레 눈더미 수 (74 → 37)
      world.skateSnowLumpsBefore = LUMPS_BEFORE_AM40;
    }

    /* ---- 빙판 둘레 · 얼음 길 가로등
       2026-12-16 pm5 — 윤승 님 "어두워져도 잘보이게 조명도 길사이에 달아줘"
       확장된 북쪽 빙판 둘레는 14개, 얼음길 가장자리는 20m 안팎 간격으로 길 폭 바깥쪽에 세운다.
       낮에는 나무 기둥 + 따뜻한 전구, 밤에는 emissive + 글로우 스프라이트로 길을 밝힌다. */
    {
      const lampMat = new THREE.MeshStandardMaterial({ color: 0xfff2cf, emissive: 0xffd28a, emissiveIntensity: 2.1, roughness: 0.3 });
      /* 2026-12-17 경량화 — 가로등 36~39개를 개별 Mesh(기둥+등갓+글로우)로 만들던 것을
         인스턴스로 모은다. 전에는 다이마다 CylinderGeometry/BoxGeometry/SpriteMaterial 을
         새로 만들어 기둥 39개 · 등갓 36개 · 글로우 36개 = 드로우콜 약 110, 지오메트리 75개였다.
         지금은 기둥·등갓 각각 InstancedMesh 1개(2콜) + 글로우(SpriteMaterial 하나를 나눠 씀).
         모양·높이·발광은 그대로다. */
      const lampSpots = [];      // [x, y, z, h]
      const lampGlowMat = new THREE.SpriteMaterial({
        map: glowTex, color: 0xfff0c8, transparent: true, opacity: 0.32,
        blending: THREE.AdditiveBlending, depthWrite: false,
      });
      const putLamp = (x, z, h) => {
        const y = groundHeight(x, z);
        lampSpots.push([x, y, z, h]);
        const gs = new THREE.Sprite(lampGlowMat);
        gs.scale.set(1.5, 1.5, 1); gs.position.set(x, y + h * 0.48 + h * 0.5 + 0.16, z);
        skateGrp.add(gs);
        lampPts.push([x, z]);
      };
      /* 빙판 테두리 둘레 */
      for (let i = 0; i < 18; i++) {
        const a = (i / 18) * Math.PI * 2 + Math.PI * 0.16;
        const x = SK_CX + Math.cos(a) * SK_RX * 1.10, z = SK_CZ + Math.sin(a) * SK_RZ * 1.10;
        if (nearIce(x, z, 1.2)) continue;
        putLamp(x, z, 2.5);
      }
      /* 얼음길 가장자리 — 길을 따라 일정 간격, 눈 둑 바깥쪽(주행 방해 없게) */
      const lampAlong = (pts, step, side) => {
        let acc = step * 0.55, flip = false;
        for (let i = 1; i < pts.length; i++) {
          const [ax, az] = pts[i - 1], [bx, bz, bw] = pts[i];
          acc += Math.hypot(bx - ax, bz - az);
          if (acc < step) continue;
          acc = 0;
          const vx = bx - ax, vz = bz - az;
          const L = Math.hypot(vx, vz) || 1;
          const nx = -vz / L, nz = vx / L;
          if (side === 0) flip = !flip;
          const s = side === 0 ? (flip ? 1 : -1) : side;
          const x = bx + nx * s * (bw + 1.55), z = bz + nz * s * (bw + 1.55);
          if (nearRoute(x, z, 0.5)) continue;              // 다른 얼음길 위로는 세우지 않는다
          if (rinkNorm(x, z) < 1.04) continue;             // 빙판 위로도 세우지 않는다
          if (world.duckArenaPos && Math.hypot(x - world.duckArenaPos.x, z - world.duckArenaPos.z) < 9.8) continue;   // 눈오리 경기장 안
          if (world.campFirePos && Math.hypot(x - world.campFirePos.x, z - world.campFirePos.z) < 7.8) continue;  // 모닥불 스툴
          putLamp(x, z, 2.35);
        }
      };
      /* 콘서트장 바깥 일주 순환길 — 길 바깥쪽(콘서트장에서 먼 쪽)으로만 가로등을 세운다 */
      const lampAround = (pts, step) => {
        let acc = step * 0.5;
        for (let i = 1; i < pts.length; i++) {
          const [ax, az] = pts[i - 1], [bx, bz, bw] = pts[i];
          acc += Math.hypot(bx - ax, bz - az);
          if (acc < step) continue;
          acc = 0;
          const vx = bx - ax, vz = bz - az;
          const L = Math.hypot(vx, vz) || 1;
          const nx = -vz / L, nz = vx / L;
          const off = bw + 1.55;
          const c1 = [bx + nx * off, bz + nz * off], c2 = [bx - nx * off, bz - nz * off];
          const d1 = Math.hypot(c1[0] - 61, c1[1] - 27), d2 = Math.hypot(c2[0] - 61, c2[1] - 27);
          const [x, z] = d1 >= d2 ? c1 : c2;
          if (nearRoute(x, z, 0.5)) continue;
          if (rinkNorm(x, z) < 1.04) continue;
          if (world.duckArenaPos && Math.hypot(x - world.duckArenaPos.x, z - world.duckArenaPos.z) < 9.8) continue;
          if (world.campFirePos && Math.hypot(x - world.campFirePos.x, z - world.campFirePos.z) < 7.8) continue;
          if (Math.hypot(x - 61, z - 27) < 27) continue;   // 콘서트장 원판 위에는 세우지 않는다
          putLamp(x, z, 2.35);
        }
      };
      lampAlong(mainPts, 15, 0);
      lampAlong(eastPts, 16, 0);
      lampAround(concertPts, 14);
      /* 얼음 길 가로등 2곳 — 길에서 비껴난 빈 설원 */
      putLamp(11.5, -19.0, 2.4);
      putLamp(22.0, 2.0, 2.4);
      /* 가로등 기둥·등갓을 인스턴스로 묶는다 (위치·높이·크기는 putLamp 값 그대로) */
      {
        const n = lampSpots.length;
        if (n) {
          const postInst = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.07, 0.09, 1, 7), matLog, n);
          const headInst = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.32, 0.26), lampMat, n);
          const d = new THREE.Object3D();
          lampSpots.forEach(([x, y, z, h], i) => {
            d.position.set(x, y + h * 0.48, z);
            d.rotation.set(0, 0, 0);
            d.scale.set(1, h, 1);
            d.updateMatrix(); postInst.setMatrixAt(i, d.matrix);
            d.position.set(x, y + h * 0.48 + h * 0.5 + 0.14, z);
            d.scale.set(1, 1, 1);
            d.updateMatrix(); headInst.setMatrixAt(i, d.matrix);
          });
          /* 가로등은 빙판·얼음길 전체에 퍼져 있어 통짜 인스턴스 하나로는 컬링이 의미가 없다.
             두 콜이면 충분히 싸서 통째로 항상 그린다(전에는 100콜 넘게 나가던 자리). */
          postInst.frustumCulled = false;
          headInst.frustumCulled = false;
          skateGrp.add(postInst, headInst);
          world.skateLampCount = n;
        }
      }
      /* 2026-12-16 렉 최적화 — 빙판·얼음길 PointLight 6개 → 3개.
         모바일(iPhone Safari)은 켜진 점광원 수만큼 모든 표준 재질이 프래그먼트마다
         계산하므로, 큰 조명 3개만 남기고 나머지 길은 가로등 emissive + 글로우로 밝힌다.
         (공간을 넓게 쓰도록 거리·세기를 조금 키워 빈 곳이 덜 어둡게) */
      const skLight = new THREE.PointLight(0xdcf1ff, 50, 62, 1.7);
      skLight.position.set(SK_CX, groundHeight(SK_CX, SK_CZ) + 8.5, SK_CZ);
      skateGrp.add(skLight);
      /* 따뜻한 불빛 2곳 — 확장된 북쪽 빙판 · 마을 앞 얼음길 */
      const warmA = new THREE.PointLight(0xffd9a2, 34, 46, 1.7);
      warmA.position.set(SK_CX - 1, groundHeight(SK_CX, SK_CZ - SK_RZ * 0.62) + 6.5, SK_CZ - SK_RZ * 0.62);
      skateGrp.add(warmA);
      const warmC = new THREE.PointLight(0xffd9a2, 30, 42, 1.7);
      warmC.position.set(22.0, groundHeight(22.0, 4.0) + 6.0, 4.0);
      skateGrp.add(warmC);
    }

    /* ---- 간판 (빙판 남쪽 입구 옆) ---- */
    {
      const sx2 = 21.8, sz2 = -25.2;
      const sy2 = groundHeight(sx2, sz2);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 2.0, 8), matLog);
      post.position.set(sx2, sy2 + 1.0, sz2);
      skateGrp.add(post);
      const board = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.92, 0.1), matLog);
      board.position.set(sx2, sy2 + 1.6, sz2);
      skateGrp.add(board);
      const cv = document.createElement('canvas'); cv.width = 384; cv.height = 144;
      const cx2 = cv.getContext('2d');
      cx2.fillStyle = '#1e3550'; cx2.fillRect(0, 0, 384, 144);
      cx2.strokeStyle = '#a9e4ff'; cx2.lineWidth = 6; cx2.strokeRect(6, 6, 372, 132);
      cx2.fillStyle = '#ecfbff'; cx2.font = 'bold 34px sans-serif'; cx2.textAlign = 'center';
      cx2.fillText('⛸️ 얼음 스케이트장', 192, 62);
      cx2.fillStyle = '#9be5ff'; cx2.font = '21px sans-serif';
      cx2.fillText('⛸️ 버튼으로 켜기 · 얼음 위에서 활주', 192, 104);
      const tex2 = new THREE.CanvasTexture(cv);
      const face = new THREE.Mesh(new THREE.PlaneGeometry(2.26, 0.85), new THREE.MeshBasicMaterial({ map: tex2 }));
      face.position.set(sx2, sy2 + 1.6, sz2 + 0.06);
      skateGrp.add(face);
    }

    /* ---------------------------------------- 연말 장식 — 북쪽 대형 스케이트장 둘레
       2026-12-16 저녁 윤승 님 승인(IMG_5534) "북쪽 스케이트장 주변을 연말·크리스마스 분위기로".
       ① 빙판 외곽을 도는 낮은 나무 울타리 + 따뜻한 금빛 전구 가랜드
          (남쪽 주 입구 · 서쪽/동쪽 순환길 연결부 — 얼음길이 지나가는 곳은 울타리를 비운다)
       ② 빙판 가장자리 3~4곳의 미니 크리스마스 트리 + 빨간·금빛 리본 선물상자 더미
       ③ 남쪽 주 입구 랜턴·별 아치 (기둥은 얼음 밖 양옆)
       · 모바일 렉: 추가 PointLight 는 입구 아치 + 북쪽 가장자리, 합계 2개뿐. 전구·별 발광은
         emissive/MeshBasic + 기존 glowTex, 울타리·전구·트리·선물은 InstancedMesh 로 묶어
         드로우콜 증가를 최소화한다(실측 19~27콜 · 장면 전체의 1~3%).
       · 2026-12-16 저녁 추가 요청 "저녁에도 좀 더 밝게" — 밤에는 전구·별·랜턴 발광과
         트리 글로우를 더 세게 켠다(아래 update). */
    {
      const decoGrp = new THREE.Group();
      decoGrp.name = 'skateDeco';
      skateGrp.add(decoGrp);

      const GY = (x, z) => groundHeight(x, z);
      /* 밤에는 전구·별이 환하게, 낮에는 눈에 덜 튀게 — 하늘 시간대(SKY_KEYS)와 같은 경계로 계산 */
      let nfMin = -1, nfCache = 1;
      const nightFactor = () => {
        const d = new Date();
        const min = d.getHours() * 60 + d.getMinutes();
        if (min === nfMin) return nfCache;
        nfMin = min;
        const hr = min / 60;
        if (hr >= 18.8 || hr < 5.5) nfCache = 1;
        else if (hr < 7.0) nfCache = 1 - ((hr - 5.5) / 1.5) * 0.85;
        else if (hr < 15.8) nfCache = 0.15;
        else if (hr < 17.3) nfCache = 0.15 + ((hr - 15.8) / 1.5) * 0.35;
        else nfCache = 0.5 + ((hr - 17.3) / 1.5) * 0.5;
        return nfCache;
      };
      const _d = new THREE.Object3D();
      const _X = new THREE.Vector3(1, 0, 0);
      const _V = new THREE.Vector3();
      const _C = new THREE.Color();

      /* 공용 재질 — 하나씩만 만들어 모든 인스턴스가 나눠 쓴다 */
      const matBulb = new THREE.MeshStandardMaterial({
        color: 0xffdda0, emissive: 0xffa246, emissiveIntensity: 1.2, roughness: 0.36, metalness: 0.05,
      });
      /* 2026-12-17 경량화 — 전구 후광은 화면에서 늘 카메라를 보는 점 하나라
         구 328개(18.4k 삼각형·인스턴스 1콜) 대신 THREE.Points 1콜로 그린다.
         (구를 저해상도로 줄이면 육각형으로 보여서 전구 구 자체는 그대로 두고 후광만 점으로 바꿨다.
          크기 0.96m · 색 · 깜빡임은 기존 구 후광(반지름 0.2m)과 같은 밝기로 맞췄다) */
      const matHalo = new THREE.PointsMaterial({
        map: glowTex, color: 0xffd79a, size: 0.96, sizeAttenuation: true,
        transparent: true, opacity: 0.12, blending: THREE.AdditiveBlending, depthWrite: false,
      });
      const matStar = new THREE.MeshStandardMaterial({
        color: 0xffe6a6, emissive: 0xffb84e, emissiveIntensity: 1.55, roughness: 0.24, metalness: 0.45,
      });
      const matLantern = new THREE.MeshStandardMaterial({
        color: 0xffe7c0, emissive: 0xffb968, emissiveIntensity: 1.25, roughness: 0.32,
      });
      const matGiftBox = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5, metalness: 0.08 });
      const matRibGold = new THREE.MeshStandardMaterial({
        color: 0xd9ab48, roughness: 0.3, metalness: 0.62, emissive: 0x2a1a00, emissiveIntensity: 0.4,
      });
      const matRibRed = new THREE.MeshStandardMaterial({ color: 0xbb2f2b, roughness: 0.42, metalness: 0.12 });
      const matFenceWood = new THREE.MeshStandardMaterial({ color: 0x7c502d, roughness: 0.86 });

      const bulbGeo = new THREE.SphereGeometry(0.068, 6, 5);
      const boxGeo = new THREE.BoxGeometry(1, 1, 1);
      const coneGeo = new THREE.ConeGeometry(1, 1, 8);
      const roundGeo = new THREE.SphereGeometry(1, 7, 5);
      const trunkGeo = new THREE.CylinderGeometry(0.6, 1.0, 1, 6);
      /* 별 — 5각 별 하나를 만들어 미니 트리 꼭대기와 입구 아치가 함께 쓴다 */
      const starGeo = (() => {
        const shp = new THREE.Shape();
        const P = 5, R1 = 0.5, R2 = 0.215;
        for (let i = 0; i < P * 2; i++) {
          const rr = i % 2 === 0 ? R1 : R2;
          const ang = -Math.PI / 2 + (i * Math.PI) / P;
          const px = Math.cos(ang) * rr, py = Math.sin(ang) * rr;
          if (i === 0) shp.moveTo(px, py); else shp.lineTo(px, py);
        }
        shp.closePath();
        const g = new THREE.ExtrudeGeometry(shp, { depth: 0.1, bevelEnabled: false });
        g.translate(0, 0, -0.05);
        return g;
      })();

      /* 2026-12-17 경량화 — 예전에는 frustumCulled=false 라 광장에서 빙판 쪽을 등지고 있어도
         장식 인스턴스 18개(전구·후광·울타리·트리·선물…)를 매 프레임 그렸다.
         인스턴스 전체를 감싸는 바운딩 스피어를 직접 계산해 두고 컬링을 켜서,
         빙판이 화면 밖일 때는 이 드로우콜이 통째로 사라지게 한다(보이는 모습은 그대로). */
      const instMesh = (geo, mat, list, fn, shadow, colorOf) => {
        if (!list.length) return null;
        const im = new THREE.InstancedMesh(geo, mat, list.length);
        if (!geo.boundingSphere) geo.computeBoundingSphere();
        const geoR = geo.boundingSphere ? geo.boundingSphere.radius : 1;
        const px = [], py = [], pz = [];
        let maxS = 0;
        list.forEach((p, i) => {
          fn(p, i);
          _d.updateMatrix();
          im.setMatrixAt(i, _d.matrix);
          if (colorOf) { _C.set(colorOf(p)); im.setColorAt(i, _C); }
          px.push(_d.position.x); py.push(_d.position.y); pz.push(_d.position.z);
          maxS = Math.max(maxS, Math.abs(_d.scale.x), Math.abs(_d.scale.y), Math.abs(_d.scale.z));
        });
        im.instanceMatrix.needsUpdate = true;
        if (im.instanceColor) im.instanceColor.needsUpdate = true;
        if (shadow) im.castShadow = true;
        { /* 인스턴스 전체를 감싸는 구 — three r160 의 InstancedMesh 바운딩 스피어와 같은 규약 */
          let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, z0 = Infinity, z1 = -Infinity;
          for (let i = 0; i < px.length; i++) {
            if (px[i] < x0) x0 = px[i]; if (px[i] > x1) x1 = px[i];
            if (py[i] < y0) y0 = py[i]; if (py[i] > y1) y1 = py[i];
            if (pz[i] < z0) z0 = pz[i]; if (pz[i] > z1) z1 = pz[i];
          }
          const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, cz = (z0 + z1) / 2;
          let r2 = 0;
          for (let i = 0; i < px.length; i++) {
            const dx = px[i] - cx, dy = py[i] - cy, dz = pz[i] - cz;
            const d2 = dx * dx + dy * dy + dz * dz;
            if (d2 > r2) r2 = d2;
          }
          im.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, cy, cz), Math.sqrt(r2) + geoR * maxS);
        }
        im.frustumCulled = true;
        decoGrp.add(im);
        return im;
      };

      /* 함께 모아 두는 인스턴스 목록 */
      const bulbPts = [];        // 울타리 가랜드 + 아치 + 미니 트리 전구
      const colorBulbs = [];     // am7 — 미니 트리 컬러 알전구(금·노랑·빨강·초록)
      const MINI_ACC_COLS = [0xffd447, 0xff8a5c, 0xff5a4a, 0x4ade80, 0xffe08a];
      const starInst = [];       // 미니 트리 꼭대기 별 + 아치 별
      const snowBasePts = [];    // 아치 기둥 밑동 눈더미
      const lanternPts = [];     // 아치 랜턴
      const treeGlows = [];      // 미니 트리마다 은은한 불빛 번짐(스프라이트)

      /* ---------- ① 금빛 전구 가랜드 울타리 ---------- */
      const FENCE_K = 1.19, FENCE_STEP = 3.0, FENCE_H = 0.74;
      const SIGN_X = 21.8, SIGN_Z = -25.2;                       // '얼음 스케이트장' 간판 — 울타리가 비켜 간다
      /* 🎣 am103 #23 — 스케이트장–얼음 낚시터 사이(북쪽) 울타리 완전 제거: 연못 자리(여유 1.6m)는 울타리·기둥·전구를 만들지 않는다 */
      /* 🎣 am106 #3 — 1.75배로 커진 연못(22×12.2)과 그 앞 테이블 자리까지 울타리를 비운다 */
      const inFishPond = (x, z) => (Math.pow((x + 13.0) / 26.0, 2) + Math.pow((z + 74.0) / 14.6, 2)) < 1;
      const fenceBlocked = (x, z) =>
        nearRoute(x, z, 1.55) ||                                 // 얼음길이 지나가는 출입구(남쪽 주 입구·서/동 연결부)
        Math.hypot(x - SIGN_X, z - SIGN_Z) < 2.7 ||              // 간판 자리
        inFishPond(x, z) ||
        (world.firTreePts || []).some((t) => Math.hypot(x - t.x, z - t.z) < 1.9);   // 숲 전나무

      const perim = [];
      {
        const N = 900;
        let acc = 0, px = 0, pz = 0;
        const raw = [];
        for (let i = 0; i <= N; i++) {
          const a = (i / N) * Math.PI * 2;
          const x = SK_CX + Math.cos(a) * SK_RX * FENCE_K;
          const z = SK_CZ + Math.sin(a) * SK_RZ * FENCE_K;
          if (i > 0) acc += Math.hypot(x - px, z - pz);
          raw.push([x, z, acc]);
          px = x; pz = z;
        }
        const total = acc;
        const n = Math.max(24, Math.round(total / FENCE_STEP));
        const step = total / n;
        let k = 0;
        for (let i = 0; i < n; i++) {
          const target = i * step;
          while (k < raw.length - 2 && raw[k + 1][2] < target) k++;
          const a0 = raw[k], a1 = raw[k + 1];
          const f = (target - a0[2]) / Math.max(1e-6, a1[2] - a0[2]);
          perim.push({
            x: a0[0] + (a1[0] - a0[0]) * f,
            z: a0[1] + (a1[1] - a0[1]) * f,
            keep: true,
          });
        }
      }
      const fenceGaps = [];
      {
        let run = null;
        for (const p of perim) {
          p.keep = p.keep && !fenceBlocked(p.x, p.z);
          if (!p.keep) {
            if (!run) { run = []; fenceGaps.push(run); }
            run.push(p);
          } else run = null;
        }
      }
      const fencePosts = perim.filter((p) => p.keep);
      const fenceSpans = [];
      const postPts = [];
      const railPts = [];
      for (let i = 0; i < perim.length; i++) {
        const a = perim[i], b = perim[(i + 1) % perim.length];
        if (!a.keep || !b.keep) continue;
        fenceSpans.push([a, b]);
        const dx = b.x - a.x, dz = b.z - a.z;
        const dy = GY(b.x, b.z) - GY(a.x, a.z);
        const L = Math.hypot(dx, dz);
        if (L > 6.5) continue;                                   // 빈 구간을 가로지르는 선은 긋지 않는다
        for (const hy of [0.34, 0.62]) {
          railPts.push({
            x: (a.x + b.x) / 2, z: (a.z + b.z) / 2,
            y: (GY(a.x, a.z) + GY(b.x, b.z)) / 2 + hy,
            dx, dy, dz, L,
          });
        }
        /* 기둥 사이로 늘어지는 금빛 전구 — 가운데가 살짝 처진다 */
        const ya = GY(a.x, a.z) + FENCE_H, yb = GY(b.x, b.z) + FENCE_H;
        const nb = Math.max(2, Math.round(L / 0.58));
        for (let j = 1; j <= nb; j++) {
          const t = j / (nb + 1);
          const sag = 0.15 * Math.sin(Math.PI * t);
          bulbPts.push([
            a.x + (b.x - a.x) * t,
            ya + (yb - ya) * t - sag,
            a.z + (b.z - a.z) * t,
          ]);
        }
      }
      for (const p of fencePosts) {
        postPts.push({ x: p.x, y: GY(p.x, p.z), z: p.z });
      }

      /* ---------- ③ 남쪽 주 입구 랜턴·별 아치 ---------- */
      let archInfo = null;
      let starGlow = null;
      const archGlows = [];
      let archLight = null;
      {
        const mp = routePts[0] || [];
        let xi = -1;
        for (let i = 1; i < mp.length - 1; i++) {
          if (rinkNorm(mp[i][0], mp[i][1]) >= 1.0) { xi = i; break; }
        }
        if (xi > 0) {
          const p0 = mp[xi - 1], p1 = mp[xi];
          const n0 = rinkNorm(p0[0], p0[1]), n1 = rinkNorm(p1[0], p1[1]);
          const t = n1 > n0 ? clamp((1 - n0) / (n1 - n0), 0, 1) : 1;
          const ex = p0[0] + (p1[0] - p0[0]) * t;
          const ez = p0[1] + (p1[1] - p0[1]) * t;
          const hw = p0[2] + (p1[2] - p0[2]) * t;
          let ux = p1[0] - p0[0], uz = p1[1] - p0[1];
          const ul = Math.hypot(ux, uz) || 1;
          ux /= ul; uz /= ul;
          /* 기둥이 얼음 위로 올라가지 않게 빙판 바깥으로 밀어낸다 */
          const pushOut = (x, z, kk) => {
            const rr = rinkNorm(x, z);
            if (rr >= kk) return [x, z];
            const f = kk / Math.max(rr, 1e-4);
            return [SK_CX + (x - SK_CX) * f, SK_CZ + (z - SK_CZ) * f];
          };
          const off = hw + 1.45;
          const A = pushOut(ex - uz * off, ez + ux * off, 1.06);
          const B = pushOut(ex + uz * off, ez - ux * off, 1.06);
          const yA = GY(A[0], A[1]), yB = GY(B[0], B[1]);
          const ARCH_H = 3.7;
          const postGeo = new THREE.CylinderGeometry(0.1, 0.135, ARCH_H, 8);
          for (const [P, y0] of [[A, yA], [B, yB]]) {
            const post = new THREE.Mesh(postGeo, matLog);
            post.position.set(P[0], y0 + ARCH_H / 2, P[1]);
            post.castShadow = true;
            decoGrp.add(post);
            snowBasePts.push({ x: P[0], y: y0, z: P[1], s: 0.62 });
            world.colliders.push({ type: 'circle', x: P[0], z: P[1], r: 0.34 });
          }
          /* 가로대 — 두 기둥 꼭대기를 잇는 나무 보 */
          const ay = yA + ARCH_H - 0.16, by = yB + ARCH_H - 0.16;
          const mx = (A[0] + B[0]) / 2, mz = (A[1] + B[1]) / 2, my = (ay + by) / 2;
          _V.set(B[0] - A[0], by - ay, B[1] - A[1]);
          const barLen = _V.length() || 1;
          const bar = new THREE.Mesh(boxGeo, matLog);
          bar.position.set(mx, my, mz);
          bar.quaternion.setFromUnitVectors(_X, _V.clone().normalize());
          bar.scale.set(barLen, 0.15, 0.13);
          bar.castShadow = true;
          decoGrp.add(bar);
          /* 가로대에 늘어지는 금빛 전구 */
          const nb = Math.max(5, Math.round(barLen / 0.6));
          for (let i = 1; i < nb; i++) {
            const tt = i / nb;
            const sag = 0.2 * Math.sin(Math.PI * tt);
            bulbPts.push([
              A[0] + (B[0] - A[0]) * tt,
              ay + (by - ay) * tt - sag,
              A[1] + (B[1] - A[1]) * tt,
            ]);
          }
          /* 별 — 길을 따라 들어오는 사람을 정면으로 본다 */
          const faceYaw = Math.atan2(ux, uz);
          starInst.push({ x: mx, y: my + 0.46, z: mz, s: 1.0, yaw: faceYaw });
          for (const tt of [0.2, 0.36, 0.64, 0.8]) {
            starInst.push({
              x: A[0] + (B[0] - A[0]) * tt,
              y: ay + (by - ay) * tt + 0.16,
              z: A[1] + (B[1] - A[1]) * tt,
              s: 0.34, yaw: faceYaw,
            });
          }
          starGlow = new THREE.Sprite(new THREE.SpriteMaterial({
            map: glowTex, color: 0xffd98a, transparent: true, opacity: 0.42,
            blending: THREE.AdditiveBlending, depthWrite: false,
          }));
          starGlow.scale.set(2.6, 2.6, 1);
          starGlow.position.set(mx, my + 0.46, mz);
          decoGrp.add(starGlow);
          /* 랜턴 2개 — 가로대 1/4·3/4 지점에 매달아 둔다 */
          const lanternGlowMat = new THREE.SpriteMaterial({
            map: glowTex, color: 0xffc98a, transparent: true, opacity: 0.55,
            blending: THREE.AdditiveBlending, depthWrite: false,
          });
          for (const tt of [0.27, 0.73]) {
            const lx = A[0] + (B[0] - A[0]) * tt, lz = A[1] + (B[1] - A[1]) * tt;
            const ly = ay + (by - ay) * tt;
            lanternPts.push({ x: lx, y: ly, z: lz });
            const gs = new THREE.Sprite(lanternGlowMat);
            gs.scale.set(1.5, 1.5, 1);
            gs.position.set(lx, ly - 0.72, lz);
            decoGrp.add(gs);
            archGlows.push(gs);
          }
          /* 따뜻한 불빛 1개 — 입구 눈바닥에 온기 (추가 점광원은 이것 하나뿐) */
          archLight = new THREE.PointLight(0xffc98a, 24, 22, 1.8);
          archLight.position.set(mx, my - 0.3, mz);
          decoGrp.add(archLight);
          archInfo = {
            x: +mx.toFixed(2), z: +mz.toFixed(2), span: +barLen.toFixed(2),
            ax: +A[0].toFixed(2), az: +A[1].toFixed(2),
            bx: +B[0].toFixed(2), bz: +B[1].toFixed(2),
            roadHalfW: +hw.toFixed(2),
            postRoadGap: +Math.min(
              Math.hypot(A[0] - ex, A[1] - ez), Math.hypot(B[0] - ex, B[1] - ez),
            ).toFixed(2) - hw,
            postRinkNorm: [+rinkNorm(A[0], A[1]).toFixed(3), +rinkNorm(B[0], B[1]).toFixed(3)],
          };
        }
      }

      /* ---------- ② 미니 크리스마스 트리 + 선물상자 더미 ---------- */
      const treeSpots = [];
      const spotOk = (x, z, r) => {
        if (rinkNorm(x, z) < 1.285) return false;                          // 울타리(1.19) 바깥으로 충분히
        if (Math.pow((x + 13.0) / 26.0, 2) + Math.pow((z + 78.0) / 15.0, 2) < 1) return false;   // 🎣 am106 — 커진 얼음 낚시터 연못 자리는 미니 트리를 피한다
        if (nearIce(x, z, r + 1.1)) return false;
        if (nearRoute(x, z, r + 1.5)) return false;                        // 얼음길 위·가장자리
        if ((world.firTreePts || []).some((t) => Math.hypot(x - t.x, z - t.z) < r + 3.4)) return false;
        if (lampPts.some((p) => Math.hypot(x - p[0], z - p[1]) < r + 1.3)) return false;
        if (Math.hypot(x - SIGN_X, z - SIGN_Z) < r + 3.4) return false;
        if (archInfo && Math.hypot(x - archInfo.x, z - archInfo.z) < r + 5.2) return false;
        if (treeSpots.some((p) => Math.hypot(x - p.x, z - p.z) < 21)) return false;
        return true;
      };
      /* 북쪽(270°=정북)부터 돌면서 조건이 맞는 자리를 4곳 고른다 */
      const PREF_DEG = [270, 292, 248, 315, 226, 200, 336, 180, 0, 156, 20, 120, 45, 95, 140, 350];
      for (const deg of PREF_DEG) {
        if (treeSpots.length >= 4) break;
        for (const kk of [1.31, 1.37, 1.44]) {
          const a = (deg * Math.PI) / 180;
          const x = SK_CX + Math.cos(a) * SK_RX * kk;
          const z = SK_CZ + Math.sin(a) * SK_RZ * kk;
          if (!spotOk(x, z, 1.45)) continue;
          treeSpots.push({ x, z, s: 0.94 + treeSpots.length * 0.07, deg });
          break;
        }
      }

      const TIER = [
        { r: 1.02, h: 1.30, b: 0.26 },
        { r: 0.80, h: 1.12, b: 1.06 },
        { r: 0.55, h: 0.98, b: 1.78 },
      ];
      const GIFT_DEF = [
        { da: -0.48, dist: 1.62, s: 0.5, c: 0xb8352f, rib: 'gold' },
        { da: 0.34, dist: 1.58, s: 0.4, c: 0x2f6b4f, rib: 'gold' },
        { da: -1.05, dist: 1.5, s: 0.44, c: 0xcaa14a, rib: 'red' },
        { da: 0.86, dist: 1.44, s: 0.32, c: 0xe6dcc4, rib: 'red' },
      ];
      const trTrunk = [], trTier = [], trSnow = [];
      const giftBase = [], giftLid = [], giftBandG = [], giftBandR = [], giftBowG = [], giftBowR = [];
      let giftCount = 0;
      treeSpots.forEach((sp, ti) => {
        const { x, z, s } = sp;
        const gy = GY(x, z);
        const yaw0 = Math.atan2(SK_CX - x, SK_CZ - z);
        trTrunk.push({ x, z, y: gy + 0.34 * s, s, yaw: yaw0 });
        TIER.forEach((L) => {
          const cy = gy + (L.b + L.h / 2) * s;
          trTier.push({ x, z, y: cy, rx: L.r * s, h: L.h * s, yaw: yaw0 });
          trSnow.push({ x, z, y: cy + L.h * s * 0.235, rx: L.r * 0.6 * s, h: L.h * 0.42 * s, yaw: yaw0 });
        });
        /* 트리 표면을 도는 전구 줄 */
        for (let j = 0; j < 16; j++) {
          const tt = (j + 0.5) / 16;
          const hAbove = 0.42 + tt * 2.2;
          let rr = 0.12;
          for (const L of TIER) {
            if (hAbove >= L.b && hAbove <= L.b + L.h) {
              rr = Math.max(rr, L.r * (1 - (hAbove - L.b) / L.h));
            }
          }
          const ang = tt * Math.PI * 5.2 + ti * 1.6;
          bulbPts.push([
            x + Math.cos(ang) * rr * 1.02 * s,
            gy + hAbove * s,
            z + Math.sin(ang) * rr * 1.02 * s,
          ]);
        }
        /* am7 — 미니 트리에도 금·노랑·빨강·초록 알전구 14개씩 (더 잘 보이게 큼직하게) */
        for (let j = 0; j < 14; j++) {
          const tt = (j + 0.5) / 14;
          const hAbove = 0.5 + tt * 2.05;
          let rr = 0.14;
          for (const L of TIER) {
            if (hAbove >= L.b && hAbove <= L.b + L.h) rr = Math.max(rr, L.r * (1 - (hAbove - L.b) / L.h));
          }
          const ang = tt * Math.PI * 2 * 3.1 + ti * 2.1 + 0.8;
          colorBulbs.push({
            x: x + Math.cos(ang) * rr * 1.07 * s,
            y: gy + hAbove * s,
            z: z + Math.sin(ang) * rr * 1.07 * s,
            s: 0.085 * s,
            c: MINI_ACC_COLS[(j + ti) % MINI_ACC_COLS.length],
          });
        }
        starInst.push({ x, y: gy + 2.9 * s, z, s: 0.44 * s, yaw: yaw0 });
        /* 밤에 트리 둘레가 따뜻하게 번지도록 — 스프라이트 1장(트리당 1개) */
        {
          const tg = new THREE.Sprite(new THREE.SpriteMaterial({
            map: glowTex, color: 0xffc078, transparent: true, opacity: 0.16,
            blending: THREE.AdditiveBlending, depthWrite: false,
          }));
          tg.scale.set(3.6, 3.6, 1);
          tg.position.set(x, gy + 1.5 * s, z);
          decoGrp.add(tg);
          treeGlows.push(tg);
        }
        world.colliders.push({ type: 'circle', x, z, r: 0.85 * s });
        /* 선물상자 — 트리 앞(빙판 쪽)으로 조금씩 흩어 놓는다 */
        const toC = yaw0;
        GIFT_DEF.forEach((g) => {
          const a = toC + g.da;
          const gx = x + Math.sin(a) * g.dist;
          const gz = z + Math.cos(a) * g.dist;
          if (rinkNorm(gx, gz) < 1.215) return;                 // 울타리에 붙지 않게
          if (nearRoute(gx, gz, 0.9)) return;
          const gy2 = GY(gx, gz);
          const rec = { x: gx, y: gy2, z: gz, s: g.s, c: g.c, yaw: a };
          giftBase.push(rec);
          giftLid.push(rec);
          const bands = g.rib === 'gold' ? giftBandG : giftBandR;
          bands.push({ ...rec, axis: 0 });
          bands.push({ ...rec, axis: 1 });
          (g.rib === 'gold' ? giftBowG : giftBowR).push(rec);
          giftCount++;
          world.colliders.push({ type: 'circle', x: gx, z: gz, r: 0.42 * g.s + 0.18 });
        });
      });

      /* ---------- 인스턴스 메쉬 만들기 ---------- */
      const postGeo2 = new THREE.CylinderGeometry(0.052, 0.07, FENCE_H, 6);
      instMesh(postGeo2, matFenceWood, postPts, (p) => {
        _d.position.set(p.x, p.y + FENCE_H / 2, p.z);
        _d.rotation.set(0, 0, 0);
        _d.scale.set(1, 1, 1);
      }, true);
      instMesh(roundGeo, matSnow, postPts, (p) => {
        _d.position.set(p.x, p.y + FENCE_H + 0.005, p.z);
        _d.rotation.set(0, 0, 0);
        _d.scale.set(0.075, 0.028, 0.075);
      });
      instMesh(boxGeo, matFenceWood, railPts, (r) => {
        _d.position.set(r.x, r.y, r.z);
        _V.set(r.dx, r.dy, r.dz).normalize();
        _d.quaternion.setFromUnitVectors(_X, _V);
        _d.scale.set(r.L, 0.05, 0.045);
      }, true);
      instMesh(bulbGeo, matBulb, bulbPts, (p) => {
        _d.position.set(p[0], p[1], p[2]);
        _d.rotation.set(0, 0, 0);
        _d.quaternion.identity();
        _d.scale.set(1, 1, 1);
      });
      /* 전구 후광 — 불빛마다 점 하나(카메라를 늘 바라본다). 328개를 드로우콜 1로 그린다 */
      const haloPts = (() => {
        if (!bulbPts.length) return null;
        const arr = new Float32Array(bulbPts.length * 3);
        bulbPts.forEach((p, i) => { arr[i * 3] = p[0]; arr[i * 3 + 1] = p[1]; arr[i * 3 + 2] = p[2]; });
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(arr, 3));
        g.computeBoundingSphere();
        const pts = new THREE.Points(g, matHalo);
        pts.frustumCulled = true;
        pts.name = 'skateHalo';
        decoGrp.add(pts);
        return pts;
      })();
      /* am7 — 미니 트리 컬러 알전구 (InstancedMesh 1개 · instanceColor) */
      if (colorBulbs.length) {
        const cbMat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, fog: false });
        const cbInst = instMesh(bulbGeo, cbMat, colorBulbs, (p) => {
          _d.position.set(p.x, p.y, p.z);
          _d.rotation.set(0, 0, 0);
          _d.quaternion.identity();
          _d.scale.setScalar(p.s / 0.068);
        }, false, (p) => p.c);
        if (cbInst) cbInst.name = 'miniTreeColorBulbs';
        world.miniTreeBulbs = colorBulbs.length;
      }
      /* 미니 트리 */
      instMesh(trunkGeo, new THREE.MeshStandardMaterial({ color: 0x4a3020, roughness: 0.95 }), trTrunk, (t) => {
        _d.position.set(t.x, t.y, t.z);
        _d.rotation.set(0, t.yaw, 0);
        _d.scale.set(0.16 * t.s, 0.7 * t.s, 0.16 * t.s);
      }, true);
      instMesh(coneGeo, matFir, trTier, (t) => {
        _d.position.set(t.x, t.y, t.z);
        _d.rotation.set(0, t.yaw, 0);
        _d.scale.set(t.rx, t.h, t.rx);
      }, true);
      instMesh(coneGeo, matSnow, trSnow, (t) => {
        _d.position.set(t.x, t.y, t.z);
        _d.rotation.set(0, t.yaw, 0);
        _d.scale.set(t.rx, t.h, t.rx);
      });
      instMesh(starGeo, matStar, starInst, (st) => {
        _d.position.set(st.x, st.y, st.z);
        _d.rotation.set(0, st.yaw, 0);
        _d.scale.set(st.s, st.s, st.s);
      }, true);
      /* 선물상자 */
      instMesh(boxGeo, matGiftBox, giftBase, (g) => {
        _d.position.set(g.x, g.y + g.s * 0.41, g.z);
        _d.rotation.set(0, g.yaw, 0);
        _d.scale.set(g.s, g.s * 0.82, g.s);
      }, true, (g) => g.c);
      instMesh(boxGeo, matGiftBox, giftLid, (g) => {
        _d.position.set(g.x, g.y + g.s * 0.9, g.z);
        _d.rotation.set(0, g.yaw, 0);
        _d.scale.set(g.s * 1.1, g.s * 0.16, g.s * 1.1);
      }, true, (g) => _C.set(g.c).offsetHSL(0, 0, 0.06).getHex());
      const bandFn = (g) => {
        _d.position.set(g.x, g.y + g.s * 0.43, g.z);
        _d.rotation.set(0, g.yaw, 0);
        if (g.axis === 0) _d.scale.set(g.s * 0.16, g.s * 0.86, g.s * 1.14);
        else _d.scale.set(g.s * 1.14, g.s * 0.86, g.s * 0.16);
      };
      instMesh(boxGeo, matRibGold, giftBandG, bandFn);
      instMesh(boxGeo, matRibRed, giftBandR, bandFn);
      const bowFn = (g) => {
        _d.position.set(g.x, g.y + g.s * 1.0, g.z);
        _d.rotation.set(0, g.yaw, 0);
        _d.scale.set(g.s * 0.34, g.s * 0.17, g.s * 0.34);
      };
      instMesh(roundGeo, matRibGold, giftBowG, bowFn);
      instMesh(roundGeo, matRibRed, giftBowR, bowFn);
      /* 아치 기둥 밑동 눈더미 · 랜턴 */
      instMesh(roundGeo, matSnow, snowBasePts, (p) => {
        _d.position.set(p.x, p.y + 0.02, p.z);
        _d.rotation.set(0, 0, 0);
        _d.scale.set(p.s, p.s * 0.22, p.s);
      });
      instMesh(boxGeo, matLantern, lanternPts, (l) => {
        _d.position.set(l.x, l.y - 0.5, l.z);
        _d.rotation.set(0, 0, 0);
        _d.scale.set(0.3, 0.38, 0.3);
      });
      instMesh(boxGeo, matLog, lanternPts, (l) => {
        _d.position.set(l.x, l.y - 0.22, l.z);
        _d.rotation.set(0, 0, 0);
        _d.scale.set(0.035, 0.34, 0.035);
      });

      /* 북쪽 빙판 가장자리 점광원은 2026-12-17 경량화에서 뺐다.
         실측: 이 조명을 꺼도 북쪽 가장자리 화면 변화가 평균 0.09/255(노이즈 0.07 수준)로,
         밤 밝기 보정(pm9) 이후 달빛·반구광이 이미 그 자리를 밝히고 있어 눈에 보이지 않았다.
         대신 점광원을 하나 줄여(21 → 20) 모든 재질의 프래그먼트 조명 루프를 가볍게 했다.
         (입구 아치의 따뜻한 불빛은 화면에 남아 있어 그대로 둔다) */
      const northLight = null;

      /* QA·검증용 요약 */
      world.skateDeco = {
        group: decoGrp,
        bulbMat: matBulb,
        haloMat: matHalo,
        starMat: matStar,
        posts: postPts.length,
        rails: railPts.length,
        bulbs: bulbPts.length,
        fenceGaps: fenceGaps.map((run) => ({
          n: run.length,
          x: +run[Math.floor(run.length / 2)].x.toFixed(1),
          z: +run[Math.floor(run.length / 2)].z.toFixed(1),
        })),
        treePts: treeSpots.map((p) => ({ x: +p.x.toFixed(2), z: +p.z.toFixed(2), s: +p.s.toFixed(2), deg: p.deg })),
        gifts: giftCount,
        arch: archInfo,
        starGlow, archGlows, archLight, northLight, treeGlows, haloPts,
        update(t) {
          if (!decoGrp.visible || !skateGrp.visible) return;
          const nf = nightFactor();
          const k = 0.5 + 0.5 * Math.sin(t * 1.7);
          matBulb.emissiveIntensity = (0.5 + 0.72 * k) * (0.38 + 1.05 * nf);
          /* 점 스프라이트는 텍스처 알파가 가운데로 모이므로, 예전 구 후광과 같은 밝기가 되도록 조금 더 준다 */
          matHalo.opacity = Math.min(0.85, (0.18 + 0.4 * k) * (0.25 + 1.1 * nf));
          matStar.emissiveIntensity = 0.6 + 1.15 * nf;
          matLantern.emissiveIntensity = 0.55 + 1.05 * nf;
          if (starGlow) {
            const k2 = 0.5 + 0.5 * Math.sin(t * 2.3 + 0.9);
            starGlow.material.opacity = (0.16 + 0.5 * k2) * (0.3 + 0.9 * nf);
            const sc = 2.1 + 0.65 * k2;
            starGlow.scale.set(sc, sc, 1);
          }
          if (archGlows.length) {
            const k3 = 0.5 + 0.5 * Math.sin(t * 3.1);
            const op = (0.2 + 0.42 * k3) * (0.35 + 0.95 * nf);
            for (const g of archGlows) g.material.opacity = op;
          }
          if (treeGlows.length) {
            const op = (0.15 + 0.07 * Math.sin(t * 1.4)) * (0.15 + nf);
            for (const g of treeGlows) g.material.opacity = op;
          }
        },
      };
    }

    /* ---- 조회용: 빙판/얼음 길 위인지 ----
       한 프레임에 updatePlayer·updateSkate 가 같은 좌표로 두 번 묻는다 — 마지막 결과를 재사용.
       (좌표가 다르면 그대로 다시 계산하므로 외부 조회에도 안전하다) */
    let _iceCacheX = NaN, _iceCacheZ = NaN, _iceCacheR = false, _iceCacheVis = true, _iceCacheCon = false;
    const iceAtCore = (x, z) => {
      if (!skateGrp.visible) return false;
      /* 콘서트장이 켜져 있으면 그 데크 아래로는 미끄러지지 않는다 (자리가 겹친다) */
      if (world.concertOn && world.concertHallPos) {
        const hx = world.concertHallPos.x, hz = world.concertHallPos.z;
        if (Math.hypot(x - hx, z - hz) <= (world.concertDeckR || 24) + 0.3) return false;
      }
      const nx = (x - SK_CX) / SK_RX, nz = (z - SK_CZ) / SK_RZ;
      if (nx * nx + nz * nz <= 1.0) return true;
      if (Math.hypot(x - SK_JX, z - SK_JZ) <= SK_JR) return true;
      for (const pts of routePts) {
        for (let i = 0; i < pts.length - 1; i++) {
          const [ax, az, aw] = pts[i], [bx, bz, bw] = pts[i + 1];
          const vx = bx - ax, vz = bz - az;
          const t = clamp(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz), 0, 1);
          const w = aw + (bw - aw) * t;
          if (Math.hypot(x - (ax + vx * t), z - (az + vz * t)) <= w) return true;
        }
      }
      return false;
    };
    const iceAt = (x, z) => {
      const vis = skateGrp.visible, con = !!world.concertOn;
      if (x === _iceCacheX && z === _iceCacheZ && vis === _iceCacheVis && con === _iceCacheCon) return _iceCacheR;
      _iceCacheX = x; _iceCacheZ = z; _iceCacheVis = vis; _iceCacheCon = con;
      _iceCacheR = iceAtCore(x, z);
      return _iceCacheR;
    };

    world.skatePathPts = routePts[0];

    /* ============================================================ 🎣 am103 #3~#9 — 얼음 낚시터 (큰 공동 구멍 1 + 좌석 6 · 북쪽 조과 보드 · 통나무 아치 입구)
       + 겨울 먹거리·전시 존(빙어·송어 튀김 포차 · 붕어빵 포장마차 · 미니 눈사람 피규어 전시대) + 3D 화풍 늠름이 · 늠늠이 말랑이 */
    {
      /* 🎣 am106 #1·#3 — 아치 문 삭제 + 연못을 앞쪽(+z)으로 & 크기 약 1.75배(12.6×7.0 → 22×12.2) · 의자 6석 링 6.6 · 구멍 반지름 4.3 */
      const FP = { x: -13.0, z: -79.0, rx: 22.0, rz: 12.2 };
      /* 연못 바닥 높이 — 커진 타원 가장자리 지형이 한쪽으로 파묻히거나 너무 뜨지 않게 윗선·평균의 중간값 */
      let _fhMax = groundHeight(FP.x, FP.z), _fhSum = 0;
      for (let _i = 0; _i < 24; _i++) { const _a = _i / 24 * Math.PI * 2; const _gv = groundHeight(FP.x + Math.cos(_a) * FP.rx, FP.z + Math.sin(_a) * FP.rz); _fhSum += _gv; if (_gv > _fhMax) _fhMax = _gv; }
      const fhY = _fhMax * 0.5 + (_fhSum / 24) * 0.5 + 0.05;
      const fg = new THREE.Group(); fg.name = 'iceFishing'; fg.position.set(FP.x, fhY, FP.z);
      scene.add(fg);
      const mIce = new THREE.MeshStandardMaterial({ color: 0xc4e8ff, roughness: 0.22, metalness: 0.08, emissive: 0x34648c, emissiveIntensity: 0.28 });   // 🎣 am104 #82 — 밝고 맑은 파랑
      const mIceEdge = new THREE.MeshStandardMaterial({ color: 0xe8f7ff, roughness: 0.34, metalness: 0.08 });
      const mHole = new THREE.MeshBasicMaterial({ color: 0x3f9fe6 });   // 🎣 am104 #82 — 물 색상을 밝고 맑은 하늘빛 파랑으로 (덜 어둡게)
      const mWoodA = new THREE.MeshStandardMaterial({ color: 0x8a5a34, roughness: 0.86 });
      const mWoodB = new THREE.MeshStandardMaterial({ color: 0x6a4326, roughness: 0.9 });
      const mFabric = new THREE.MeshStandardMaterial({ color: 0xc8483c, roughness: 0.88 });
      const mFabricDk = new THREE.MeshStandardMaterial({ color: 0x9c362d, roughness: 0.9 });
      const mMetal = new THREE.MeshStandardMaterial({ color: 0x9aa6b4, roughness: 0.42, metalness: 0.55 });
      const mRod = new THREE.MeshStandardMaterial({ color: 0x4c3524, roughness: 0.7 });
      const mLine = new THREE.MeshBasicMaterial({ color: 0xf4fbff, transparent: true, opacity: 0.8 });
      const mBobRed = new THREE.MeshStandardMaterial({ color: 0xe23a3a, roughness: 0.45, emissive: 0x4a0808, emissiveIntensity: 0.35 });
      const mBobWhite = new THREE.MeshStandardMaterial({ color: 0xfdfdfd, roughness: 0.5 });

      /* ---- ① 얼음 연못 (타원 · 파란 얼음 + 흰 눈 테두리) ---- */
      const pond = new THREE.Mesh(new THREE.CircleGeometry(1, 44), mIce);
      pond.rotation.x = -Math.PI / 2; pond.scale.set(FP.rx, FP.rz, 1); pond.position.y = 0.05; fg.add(pond);
      pond.name = 'icePond';
      const rimOut = new THREE.Mesh(new THREE.RingGeometry(0.985, 1.075, 44), mIceEdge);
      rimOut.rotation.x = -Math.PI / 2; rimOut.scale.set(FP.rx, FP.rz, 1); rimOut.position.y = 0.058; fg.add(rimOut);
      for (const [rr, op] of [[0.55, 0.32], [0.78, 0.22]]) {
        const gl = new THREE.Mesh(new THREE.RingGeometry(rr - 0.012, rr, 40), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: op, depthWrite: false }));
        gl.rotation.x = -Math.PI / 2; gl.scale.set(FP.rx * 0.94, FP.rz * 0.94, 1); gl.position.y = 0.062; fg.add(gl);
      }
      /* ---- ② 가운데 큼직한 공동 얼음 구멍 1개 (#3) — 여러 명이 둘레 6좌석에서 함께 낚시 ---- */
      const HOLE_R = 4.3, HC = { x: 0.0, z: 0.35 };
      const hole = new THREE.Mesh(new THREE.CircleGeometry(HOLE_R, 40), mHole);
      hole.rotation.x = -Math.PI / 2; hole.position.set(HC.x, 0.068, HC.z); hole.name = 'iceFishHoleBig'; fg.add(hole);
      /* #82 — 물빛 그라데이션(가운데 밝은 반사 + 옅은 물결 링) */
      const holeGlow = new THREE.Mesh(new THREE.CircleGeometry(HOLE_R * 0.72, 32), new THREE.MeshBasicMaterial({ color: 0x9fd8ff, transparent: true, opacity: 0.38, depthWrite: false })); holeGlow.rotation.x = -Math.PI / 2; holeGlow.position.set(HC.x, 0.072, HC.z); fg.add(holeGlow);
      const holeSheen = new THREE.Mesh(new THREE.RingGeometry(HOLE_R * 0.5, HOLE_R * 0.52, 32), new THREE.MeshBasicMaterial({ color: 0xd6f0ff, transparent: true, opacity: 0.35, depthWrite: false })); holeSheen.rotation.x = -Math.PI / 2; holeSheen.position.set(HC.x, 0.073, HC.z); fg.add(holeSheen);
      const holeRim = new THREE.Mesh(new THREE.TorusGeometry(HOLE_R + 0.05, 0.085, 8, 40), mIceEdge);
      holeRim.rotation.x = Math.PI / 2; holeRim.position.set(HC.x, 0.076, HC.z); fg.add(holeRim);
      /* 🌊 am106 #8 — 초경량 물 찰랑임: 구멍에서 퍼지는 동심원 잔물결 링 3 + 연못 수면 큰 링 2 + 수면 반잘임 (셰이더 0 · 매 프레임 scale/opacity 만) */
      const ripples = [], pondRings = [];
      for (let _r = 0; _r < 3; _r++) {
        const rg = new THREE.Mesh(new THREE.RingGeometry(0.86, 1.0, 40), new THREE.MeshBasicMaterial({ color: 0xe4f6ff, transparent: true, opacity: 0, depthWrite: false }));
        rg.rotation.x = -Math.PI / 2; rg.position.set(HC.x, 0.084, HC.z); rg.frustumCulled = false; fg.add(rg);
        ripples.push({ m: rg, ph: _r / 3 });
      }
      for (let _r = 0; _r < 2; _r++) {
        const pr = new THREE.Mesh(new THREE.RingGeometry(0.90, 1.0, 48), new THREE.MeshBasicMaterial({ color: 0xf2fbff, transparent: true, opacity: 0, depthWrite: false }));
        pr.rotation.x = -Math.PI / 2; pr.position.set(0, 0.066, 0.05); pr.frustumCulled = false; fg.add(pr);
        pondRings.push({ m: pr, ph: _r * 0.5 });
      }
      const pondShimmer = new THREE.Mesh(new THREE.CircleGeometry(0.985, 44), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.05, depthWrite: false, blending: THREE.AdditiveBlending }));
      pondShimmer.rotation.x = -Math.PI / 2; pondShimmer.position.y = 0.056; pondShimmer.scale.set(FP.rx, FP.rz, 1); fg.add(pondShimmer);
      let _ripT = 0;
      const pondTick = (dt, boost) => {
        try {
          const bt = Math.max(0, Math.min(1.5, boost || 0));
          _ripT += Math.min(0.05, dt || 0.016) * (1 + 0.9 * bt);
          for (const r of ripples) {
            const k = (_ripT * 0.32 + r.ph) % 1;
            const sc = HOLE_R * (0.30 + k * 1.12);
            r.m.scale.set(sc, sc, 1);
            r.m.material.opacity = Math.sin(Math.PI * k) * (0.13 + 0.20 * bt);
          }
          for (const r of pondRings) {
            const k = (_ripT * 0.11 + r.ph) % 1;
            const sc = 0.35 + k * 0.68;
            r.m.scale.set(FP.rx * sc, FP.rz * sc, 1);
            r.m.material.opacity = Math.sin(Math.PI * k) * (0.07 + 0.07 * bt);
          }
          pondShimmer.material.opacity = 0.035 + 0.03 * Math.sin(_ripT * 1.6) + 0.04 * bt;
          holeGlow.material.opacity = 0.34 + 0.08 * Math.sin(_ripT * 2.1) + 0.12 * bt;
        } catch (e) {}
      };
      {
        const chipGeo = new THREE.IcosahedronGeometry(0.12, 0);
        const chips = new THREE.InstancedMesh(chipGeo, mIceEdge, 8); chips.name = 'iceFishChips'; chips.frustumCulled = false;
        const d = new THREE.Object3D();
        for (let i = 0; i < 8; i++) {
          const a = (i / 8) * Math.PI * 2 + 0.3, rr = HOLE_R + 0.42 + (i % 2) * 0.2;
          d.position.set(HC.x + Math.cos(a) * rr, 0.035, HC.z + Math.sin(a) * rr); d.rotation.set(0, a * 3, 0); d.scale.setScalar(0.8 + (i % 3) * 0.25); d.updateMatrix();
          chips.setMatrixAt(i, d.matrix);
        }
        chips.instanceMatrix.needsUpdate = true; fg.add(chips);
      }
      /* ---- ③ 좌석 6개 — 구멍 둘레 60° 간격 (남쪽 입구 쪽 가운데는 비워 둔다) + 낚싯대 6 + 찌 6 ---- */
      const SEAT_R = 6.6;
      const SEAT_ANG = [-150, -90, -30, 30, 90, 150].map((dg) => dg * Math.PI / 180);   // 0 = +z(남쪽 · 스케이트장 쪽)
      const seats = SEAT_ANG.map((a, i) => {
        const sx = HC.x + Math.sin(a) * SEAT_R, sz = HC.z + Math.cos(a) * SEAT_R;
        const yaw = Math.atan2(HC.x - sx, HC.z - sz);
        const bobR = HOLE_R * 0.62;
        return { idx: i, hole: 0, x: sx, z: sz, yaw, bob: { x: HC.x + Math.sin(a) * bobR, z: HC.z + Math.cos(a) * bobR } };
      });
      {
        /* 🎣 am106 #6 — 등받이를 캐릭터 몸 뒤(−z)로 더 빼고·올려 앉았을 때 또렷이 보이게 */
        const seatGeo = new THREE.CylinderGeometry(0.42, 0.38, 0.08, 12), backGeo = new THREE.BoxGeometry(0.72, 0.54, 0.07), legGeo = new THREE.CylinderGeometry(0.05, 0.06, 0.42, 6);
        const sInst = new THREE.InstancedMesh(seatGeo, mFabric, seats.length); sInst.name = 'iceFishSeatTops'; sInst.frustumCulled = false;
        const bInst = new THREE.InstancedMesh(backGeo, mFabric, seats.length); bInst.name = 'iceFishSeatBacks'; bInst.frustumCulled = false;
        const lInst = new THREE.InstancedMesh(legGeo, mWoodB, seats.length); lInst.name = 'iceFishSeatLegs'; lInst.frustumCulled = false;
        const base = new THREE.Object3D(), part = new THREE.Object3D(), M = new THREE.Matrix4();
        seats.forEach((s, i) => {
          base.position.set(s.x, 0, s.z); base.rotation.set(0, s.yaw, 0); base.updateMatrix();
          part.rotation.set(0, 0, 0);
          part.position.set(0, 0.42, 0); part.scale.set(1, 1, 1); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); sInst.setMatrixAt(i, M);
          part.position.set(0, 0.88, -0.50); part.rotation.set(-0.14, 0, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); bInst.setMatrixAt(i, M);
          part.rotation.set(0, 0, 0); part.position.set(0, 0.21, 0); part.updateMatrix(); M.multiplyMatrices(base.matrix, part.matrix); lInst.setMatrixAt(i, M);
        });
        sInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true; lInst.instanceMatrix.needsUpdate = true;
        fg.add(sInst); fg.add(bInst); fg.add(lInst);
      }
      /* 낚싯대 6 (InstancedMesh · 좌석 옆에 기대어 구멍 위로) + 찌 6 */
      const rodGeo = new THREE.CylinderGeometry(0.014, 0.03, 1, 6);
      const rodInst = new THREE.InstancedMesh(rodGeo, mRod, seats.length); rodInst.name = 'iceFishRods'; rodInst.frustumCulled = false;
      const bobGeo = new THREE.SphereGeometry(0.07, 10, 8);
      const bobInst = new THREE.InstancedMesh(bobGeo, mBobRed, seats.length); bobInst.name = 'iceFishBobbers'; bobInst.frustumCulled = false;
      const bobPos = [];
      {
        const d = new THREE.Object3D(), q = new THREE.Quaternion(), v = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
        seats.forEach((s, i) => {
          const dx = HC.x - s.x, dz = HC.z - s.z; const dl = Math.hypot(dx, dz) || 1; const ux = dx / dl, uz = dz / dl;
          /* 낚싯대: 좌석 옆(오른쪽 0.5m)에서 구멍 가장자리 위로 비스듬히 기대어 세운다 */
          const px = -uz, pz = ux;
          const A = new THREE.Vector3(s.x + ux * 0.55 + px * 0.5, 0.12, s.z + uz * 0.55 + pz * 0.5);
          const B = new THREE.Vector3(HC.x - ux * (HOLE_R + 0.1) + px * 0.1, 1.62, HC.z - uz * (HOLE_R + 0.1) + pz * 0.1);
          const dir = B.clone().sub(A); const L = dir.length(); dir.normalize();
          q.setFromUnitVectors(up, dir);
          d.position.copy(A).addScaledVector(dir, L / 2); d.quaternion.copy(q); d.scale.set(1, L, 1); d.updateMatrix(); rodInst.setMatrixAt(i, d.matrix);
          bobPos.push({ x: s.bob.x, y: 0.07, z: s.bob.z, baseY: 0.07 });
          d.position.set(s.bob.x, 0.07, s.bob.z); d.quaternion.identity(); d.scale.set(1, 1.35, 1); d.updateMatrix(); bobInst.setMatrixAt(i, d.matrix);
          void v;
        });
        rodInst.instanceMatrix.needsUpdate = true; bobInst.instanceMatrix.needsUpdate = true;
        fg.add(rodInst); fg.add(bobInst);
      }
      /* ---- ④ '🎣 얼음 낚시터' 라벨 (스프라이트 1장) ---- */
      const flCv = makeCanvas(512, 148), flCtx = flCv.getContext('2d'), flTex = tex(flCv);
      const drawFishLabel = () => {
        const c = flCtx, W = 512, H = 148;
        c.clearRect(0, 0, W, H);
        c.beginPath(); const x0 = 8, y0 = 8, w0 = W - 16, h0 = H - 16, rr = 60;
        c.moveTo(x0 + rr, y0); c.arcTo(x0 + w0, y0, x0 + w0, y0 + h0, rr); c.arcTo(x0 + w0, y0 + h0, x0, y0 + h0, rr); c.arcTo(x0, y0 + h0, x0, y0, rr); c.arcTo(x0, y0, x0 + w0, y0, rr); c.closePath();
        c.fillStyle = 'rgba(12,40,62,.82)'; c.fill(); c.lineWidth = 6; c.strokeStyle = 'rgba(160,225,255,.92)'; c.stroke();
        c.textAlign = 'center'; c.textBaseline = 'middle';
        c.font = '700 58px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; c.fillStyle = '#e8f8ff';
        c.fillText('🎣 얼음 낚시터', W / 2, H / 2 + 4);
        flTex.needsUpdate = true;
      };
      drawFishLabel();
      try { if (document.fonts) { document.fonts.load('700 58px Jua').then(() => { try { drawFishLabel(); } catch (e) {} }).catch(() => {}); } } catch (e) {}
      /* 🎣 am103 #23 — 연못 위 공중 '🎣 얼음 낚시터' 스프라이트 라벨 제거 (입구 아치 현판과 겹침) */
      /* ---- ⑤ 🏆 am104 #47 — 조과 보드: 옛 붕어빵 포장마차 자리(3.4, -78.6)로 이동 · 정면은 남쪽(+z, 입구) ----
         (am104 #58 — 붕어빵 포차는 튀김 포차 옆 서쪽 라인으로 이동해서 그 자리가 비었다) */
      /* 🏆 am106 #12 — '오늘의 조과' 보드를 왼쪽 뒤(피규어 전시대 오른쪽 바로 옆)로 옮기고 1.45배로 키운다 (정면 +z) */
      const BOARD = { x: -15.8, z: -95.5, s: 1.45 };
      const boardCv = makeCanvas(512, 320), boardCtx = boardCv.getContext('2d'), boardTex = tex(boardCv);
      const drawBoard = (rows) => {
        try {
          /* 🏆 am104 #85 확정 — 3D 조과 보드는 최신순(at 내림차순) */
          rows = (rows || []).slice().sort((a, b) => String((b && b.at) || '').localeCompare(String((a && a.at) || '')) || ((Number(b && b.rare) || 0) - (Number(a && a.rare) || 0)) || ((Number(b && b.cm) || 0) - (Number(a && a.cm) || 0)));
          const c = boardCtx, W = 512, H = 320;
          const gr = c.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#27405c'); gr.addColorStop(1, '#132436');
          c.fillStyle = gr; c.fillRect(0, 0, W, H);
          c.strokeStyle = '#9fdcff'; c.lineWidth = 8; c.strokeRect(4, 4, W - 8, H - 8);
          c.textAlign = 'left'; c.textBaseline = 'middle';
          c.fillStyle = '#ffe28a'; c.font = '700 40px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
          c.fillText('🏆 오늘의 조과', 24, 44);
          c.font = '700 26px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
          if (!rows || !rows.length) { c.fillStyle = '#cfe6ff'; c.font = '700 30px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; c.fillText('아직 조과가 없어요!', 24, 130); c.font = '700 24px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; c.fillStyle = '#9fc4e0'; c.fillText('첫 낚시의 주인공이 되어 보세요 🎣', 24, 172); }
          else {
            rows.slice(0, 6).forEach((r, i) => {
              const y = 96 + i * 36;
              c.fillStyle = i === 0 ? '#ffe28a' : '#e8f4ff';
              c.font = '700 24px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
              const nm = String(r.nick || '밤비즈').slice(0, 8);
              c.fillText(`${i + 1}. ${nm} ${String(r.name || '').slice(0, 7)} ${Number(r.cm || 0).toFixed(1)}cm`, 20, y);
            });
          }
          boardTex.needsUpdate = true;
        } catch (e) {}
      };
      drawBoard([]);
      const bg2 = new THREE.Group(); bg2.name = 'iceFishBoard'; bg2.position.set(BOARD.x, groundHeight(BOARD.x, BOARD.z), BOARD.z); bg2.scale.setScalar(BOARD.s); scene.add(bg2);
      const bPostL = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 2.1, 6), mWoodA); bPostL.position.set(-1.2, 1.05, 0); bg2.add(bPostL);
      const bPostR = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 2.1, 6), mWoodA); bPostR.position.set(1.2, 1.05, 0); bg2.add(bPostR);
      const bFrame = new THREE.Mesh(new THREE.BoxGeometry(2.9, 1.85, 0.1), mWoodB); bFrame.position.set(0, 1.65, 0.02); bg2.add(bFrame);
      const bPlane = new THREE.Mesh(new THREE.PlaneGeometry(2.7, 1.68), new THREE.MeshBasicMaterial({ map: boardTex, toneMapped: false }));
      bPlane.name = 'iceFishBoardPlane';
      bPlane.position.set(0, 1.65, 0.08); bg2.add(bPlane);   // 남쪽(입구)을 바라본다
      const bPlaneN = new THREE.Mesh(new THREE.PlaneGeometry(2.7, 1.68), new THREE.MeshBasicMaterial({ map: boardTex, toneMapped: false }));
      bPlaneN.name = 'iceFishBoardPlane';
      bPlaneN.position.set(0, 1.65, -0.04); bPlaneN.rotation.y = Math.PI; bg2.add(bPlaneN);
      bg2.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
      world.colliders.push({ type: 'circle', x: BOARD.x - 1.2 * BOARD.s, z: BOARD.z, r: 0.16 * BOARD.s }, { type: 'circle', x: BOARD.x + 1.2 * BOARD.s, z: BOARD.z, r: 0.16 * BOARD.s });
      fg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
      const setBobber = (dy = 0, tilt = 0, rip = 0, seatIdx) => {
        const d = new THREE.Object3D(); const list = (seatIdx == null) ? bobPos.map((_, i) => i) : [seatIdx | 0];
        void tilt; void rip;
        for (const i of list) { const bp = bobPos[i]; if (!bp) continue; d.position.set(bp.x, bp.baseY + dy, bp.z); d.rotation.set(0, 0, 0); d.scale.set(1, 1.35, 1); d.updateMatrix(); bobInst.setMatrixAt(i, d.matrix); }
        bobInst.instanceMatrix.needsUpdate = true;
      };

      /* 🎣 am106 #1 — 윤승 님 "그냥 얼음 낚시터, 그 팻말 아예 없애고":
         아치 기둥·가로보·현판·꼬마전구·기둥 충돌 전부 삭제. '찜질방으로' 버튼 앵커(GATE)만 남긴다 */
      const GATE = { x: -13.0, z: -66.85, hw: 2.8, h: 3.6 };
      world.iceFishGate = { x: GATE.x, z: GATE.z, hw: GATE.hw, h: GATE.h };

      /* ============================================================ 🍤🐟⛄ #8 — 겨울 먹거리·전시 존 (낚시터 옆)
         · 🍤 빙어·송어 튀김 포차 (서쪽) · 🐟 붕어빵 포장마차 (동쪽) · ⛄ 미니 눈사람 피규어 전시대 (북서쪽) */
      const FONT_KO = 'Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
      /* 🎣 am103 #23 — 현판 캔버스 비율을 PlaneGeometry 비율과 정확히 일치 (글자가 납작해지지 않게 · 자동 폭 맞춤) */
      const mkSignPlane = (lines, w, h, bg, fg, border) => {
        const cw = 768, ch2 = Math.max(96, Math.round(768 * h / w));
        const cv = makeCanvas(cw, ch2), cx = cv.getContext('2d'), tx = tex(cv);
        const k = ch2 / 256;
        const draw = () => {
          try {
            const c = cx; c.clearRect(0, 0, cw, ch2);
            c.fillStyle = bg; c.fillRect(0, 0, cw, ch2);
            c.strokeStyle = border || '#ffe6b0'; c.lineWidth = Math.max(6, Math.round(10 * k)); c.strokeRect(6, 6, cw - 12, ch2 - 12);
            c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = fg || '#fff6e0';
            lines.forEach((ln, i) => {
              let fs = Math.round((ln.size || 66) * k);
              c.font = '700 ' + fs + 'px ' + FONT_KO;
              while (fs > 16 && c.measureText(ln.text).width > cw - 44) { fs -= 2; c.font = '700 ' + fs + 'px ' + FONT_KO; }
              c.fillText(ln.text, cw / 2, ch2 * (ln.y != null ? ln.y : 0.5) + i * 4);
            });
            tx.needsUpdate = true;
          } catch (e) {}
        };
        draw();
        try { if (document.fonts) document.fonts.load('700 66px Jua').then(draw).catch(() => {}); } catch (e) {}
        const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tx, toneMapped: false, side: THREE.DoubleSide }));
        return m;
      };
      /* 공용 마차 재질 */
      const mStallWood = new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: 0.85 });
      const mStallWoodDk = new THREE.MeshStandardMaterial({ color: 0x6a4526, roughness: 0.9 });
      const mStallCream = new THREE.MeshStandardMaterial({ color: 0xfaeed8, roughness: 0.9 });
      const mStallRed = new THREE.MeshStandardMaterial({ color: 0xd2463c, roughness: 0.85 });
      const mStallWarm = new THREE.MeshBasicMaterial({ color: 0xffd98a, toneMapped: false });
      const mStallWarm2 = new THREE.MeshBasicMaterial({ color: 0xffb347, toneMapped: false });

      /* 🍤 빙어·송어 튀김 포차 — 서쪽 (am106 — 커진 연못(서쪽 가장자리 x≈-35) 바깥 서쪽으로 물러섬) */
      const STALL_FRY = { x: -34.0, z: -70.6, ry: 1.45 };   // 🎣 am106 #36 — 연못 남서쪽 물가 앞쪽으로 쭉 당김
      {
        const gy = groundHeight(STALL_FRY.x, STALL_FRY.z);
        const g = new THREE.Group(); g.name = 'iceFryStall'; g.position.set(STALL_FRY.x, gy, STALL_FRY.z); g.rotation.y = STALL_FRY.ry; scene.add(g);
        const counter = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.95, 1.2), mStallWood); counter.position.set(0, 0.475, 0); g.add(counter);
        const top = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.1, 1.4), mStallWoodDk); top.position.set(0, 0.98, 0); g.add(top);
        for (const sx of [-1.35, 1.35]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 2.5, 6), mStallWoodDk); p.position.set(sx, 1.25, -0.55); g.add(p); }
        /* 줄무늬 차양 (교대 색 상자 6개) */
        for (let i = 0; i < 6; i++) { const aw = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.1, 1.9), i % 2 ? mStallCream : mStallRed); aw.position.set(-1.45 + i * 0.58, 2.42, 0.06); aw.rotation.x = 0.2; g.add(aw); }
        /* 튀김 솥 + 기름 + 튀김 6개 (둥근 구) */
        const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.32, 0.3, 14), mMetal); pot.position.set(-0.75, 1.16, 0.05); g.add(pot);
        const oil = new THREE.Mesh(new THREE.CircleGeometry(0.31, 14), mStallWarm); oil.rotation.x = -Math.PI / 2; oil.position.set(-0.75, 1.305, 0.05); g.add(oil);
        const fryMat = new THREE.MeshStandardMaterial({ color: 0xe8b25a, roughness: 0.7, emissive: 0x5a3410, emissiveIntensity: 0.25 });
        for (let i = 0; i < 6; i++) { const f = new THREE.Mesh(new THREE.SphereGeometry(0.1, 8, 6), fryMat); f.scale.set(1.7, 0.8, 0.8); f.rotation.y = i * 0.7; f.position.set(0.15 + (i % 3) * 0.42, 1.07, -0.28 + Math.floor(i / 3) * 0.36); g.add(f); }
        const tray = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.06, 0.8), mStallCream); tray.position.set(0.55, 1.05, 0.0); g.add(tray);
        /* 연기/김 (작은 구 3개, 가산 아님) */
        for (let i = 0; i < 3; i++) { const st = new THREE.Mesh(new THREE.SphereGeometry(0.1 + i * 0.03, 6, 5), new THREE.MeshBasicMaterial({ color: 0xfff2dc, transparent: true, opacity: 0.4 - i * 0.1 })); st.position.set(-0.75 + i * 0.08, 1.5 + i * 0.25, 0.05); g.add(st); }
        /* 현판 + 앞판 '🍤 빙어·송어 튀김' */
        const sg = mkSignPlane([{ text: '🍤 빙어·송어 튀김', size: 62, y: 0.42 }, { text: '바삭바삭 따끈따끈', size: 38, y: 0.74 }], 2.6, 1.3, '#7a3b1e', '#fff2d2', '#ffd27a');
        sg.position.set(0, 1.82, -0.62); g.add(sg);
        /* 🎣 am103 #24 — 카운터 앞을 가리던 sg2 제거 (튀김 솥·튀김·김이 손님 쪽에서 훤히 보이게) */
        for (const lx of [-1.2, 1.2]) { const lb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), mStallWarm2); lb.position.set(lx, 2.1, 0.72); g.add(lb); }
        g.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        world.iceFryStall = { group: g, x: STALL_FRY.x, z: STALL_FRY.z, pos: new THREE.Vector3(STALL_FRY.x, gy, STALL_FRY.z), r: 5.2 };
        world.colliders.push({ type: 'circle', x: STALL_FRY.x, z: STALL_FRY.z, r: 1.7 });
      }
      /* 🐟 붕어빵 포장마차 — am104 #58 — 튀김 포차 바로 옆(같은 x 라인 · 4.6m 간격)에 나란히 · 같은 방향 정면 */
      const STALL_BUNGEO = { x: -37.8, z: -75.4, ry: 1.45 };   // 🎣 am106 #36 — 물가 대각선 라인
      {
        const gy = groundHeight(STALL_BUNGEO.x, STALL_BUNGEO.z);
        const g = new THREE.Group(); g.name = 'iceBungeoStall'; g.position.set(STALL_BUNGEO.x, gy, STALL_BUNGEO.z); g.rotation.y = STALL_BUNGEO.ry; scene.add(g);
        const counter = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.95, 1.2), mStallWood); counter.position.set(0, 0.475, 0); g.add(counter);
        const top = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.1, 1.4), mStallWoodDk); top.position.set(0, 0.98, 0); g.add(top);
        for (const sx of [-1.35, 1.35]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 2.5, 6), mStallWoodDk); p.position.set(sx, 1.25, -0.55); g.add(p); }
        for (let i = 0; i < 6; i++) { const aw = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.1, 1.9), i % 2 ? mStallCream : new THREE.MeshStandardMaterial({ color: 0xe8843c, roughness: 0.85 })); aw.position.set(-1.45 + i * 0.58, 2.42, 0.06); aw.rotation.x = 0.2; g.add(aw); }
        /* 붕어빵 틀 + 굽는 붕어빵 5마리 (작은 캡슐/타원) */
        const iron = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.1, 0.6), new THREE.MeshStandardMaterial({ color: 0x2e2a28, roughness: 0.55, metalness: 0.4 })); iron.position.set(-0.55, 1.08, 0.02); g.add(iron);
        const bunMat = new THREE.MeshStandardMaterial({ color: 0xd99a4e, roughness: 0.75, emissive: 0x4a2a08, emissiveIntensity: 0.25 });
        for (let i = 0; i < 5; i++) { const b = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), bunMat); b.scale.set(1.9, 0.75, 0.9); b.position.set(-0.92 + i * 0.19, 1.16, 0.02); b.rotation.y = 0.2; g.add(b); }
        for (let i = 0; i < 4; i++) { const b = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), bunMat); b.scale.set(1.9, 0.75, 0.9); b.position.set(0.35 + (i % 2) * 0.26, 1.07, -0.16 + Math.floor(i / 2) * 0.3); b.rotation.y = 0.3; g.add(b); }
        for (let i = 0; i < 3; i++) { const st = new THREE.Mesh(new THREE.SphereGeometry(0.1 + i * 0.03, 6, 5), new THREE.MeshBasicMaterial({ color: 0xfff2dc, transparent: true, opacity: 0.4 - i * 0.1 })); st.position.set(-0.55 + i * 0.08, 1.45 + i * 0.25, 0.02); g.add(st); }
        const sg = mkSignPlane([{ text: '🐟 붕어빵', size: 74, y: 0.42 }, { text: '따끈따끈 갓 구운', size: 38, y: 0.74 }], 2.6, 1.3, '#8a4a1a', '#fff4d8', '#ffcf70');
        sg.position.set(0, 1.82, -0.62); g.add(sg);
        /* 🎣 am103 #24 — 카운터 앞을 가리던 sg2 제거 */
        for (const lx of [-1.2, 1.2]) { const lb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), mStallWarm); lb.position.set(lx, 2.1, 0.72); g.add(lb); }
        g.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
        world.iceBungeoStall = { group: g, x: STALL_BUNGEO.x, z: STALL_BUNGEO.z, pos: new THREE.Vector3(STALL_BUNGEO.x, gy, STALL_BUNGEO.z), r: 5.2 };
        world.colliders.push({ type: 'circle', x: STALL_BUNGEO.x, z: STALL_BUNGEO.z, r: 1.7 });
      }

      /* ============================================================ 🧸 #9 — 3D 화풍 아이템: 금발 늠름이 · 늠늠이 말랑이 (공유 지오/재질 캐시) */
      const FIG = (() => {
        const cache = {};
        const geo = (k, make) => cache['g_' + k] || (cache['g_' + k] = make());
        const mat = (k, make) => cache['m_' + k] || (cache['m_' + k] = make());
        const M = {
          skin: () => mat('skin', () => new THREE.MeshStandardMaterial({ color: 0xf8ddca, roughness: 0.92, emissive: 0x3a2a20, emissiveIntensity: 0.16 })),
          skinDk: () => mat('skinDk', () => new THREE.MeshStandardMaterial({ color: 0xf0cdb4, roughness: 0.92, emissive: 0x3a2418, emissiveIntensity: 0.14 })),
          hair: () => mat('hair', () => new THREE.MeshStandardMaterial({ color: 0xf2d79b, roughness: 0.9, emissive: 0x4a3a1a, emissiveIntensity: 0.2 })),
          hairDk: () => mat('hairDk', () => new THREE.MeshStandardMaterial({ color: 0xe2bf7e, roughness: 0.9, emissive: 0x3a2c12, emissiveIntensity: 0.16 })),
          dark: () => mat('dark', () => new THREE.MeshStandardMaterial({ color: 0x2a1c14, roughness: 0.7 })),
          eye: () => mat('eye', () => new THREE.MeshStandardMaterial({ color: 0x24160f, roughness: 0.35 })),
          white: () => mat('white', () => new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false })),
          pink: () => mat('pink', () => new THREE.MeshStandardMaterial({ color: 0xf4a6b4, roughness: 0.8, emissive: 0x4a2028, emissiveIntensity: 0.2 })),
          antler: () => mat('antler', () => new THREE.MeshStandardMaterial({ color: 0x4a2c18, roughness: 0.9, emissive: 0x1a0c04, emissiveIntensity: 0.2 })),
          deerEar: () => mat('deerEar', () => new THREE.MeshStandardMaterial({ color: 0x8a6a3c, roughness: 0.9, emissive: 0x2a1e08, emissiveIntensity: 0.16 })),
          blush: () => mat('blush', () => new THREE.MeshStandardMaterial({ color: 0xf7b3ba, roughness: 0.9 })),
        };
        const G = {
          sph: () => geo('sph', () => new THREE.SphereGeometry(1, 16, 12)),
        };
        const mesh = (g, m, sx, sy, sz, x, y, z, rx, ry, rz) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); if (sx != null) o.scale.set(sx, sy == null ? sx : sy, sz == null ? sx : sz); if (rx) o.rotation.x = rx; if (ry) o.rotation.y = ry; if (rz) o.rotation.z = rz; o.castShadow = false; o.receiveShadow = false; return o; };

        /* 금발 늠름이 — 2등두신 봉제 인형 (앞(+z)을 바라본다 · 키 ≈ 1.0) */
        const buildNeungeum = () => {
          const g = new THREE.Group(); g.name = 'fig_neungeum';
          const S = G.sph();
          /* 몸통 · 팔 · 다리 (연한 살구색) */
          g.add(mesh(S, M.skin(), 0.20, 0.20, 0.16, 0, 0.30, 0));
          g.add(mesh(S, M.skin(), 0.085, 0.15, 0.085, -0.24, 0.32, 0.02, 0, 0, 0.75));
          g.add(mesh(S, M.skin(), 0.085, 0.15, 0.085, 0.24, 0.32, 0.02, 0, 0, -0.75));
          g.add(mesh(S, M.skin(), 0.08, 0.14, 0.08, -0.09, 0.07, 0));
          g.add(mesh(S, M.skin(), 0.08, 0.14, 0.08, 0.09, 0.07, 0));
          /* 머리 (큰 얼굴) + 머리카락 (금발) */
          g.add(mesh(S, M.skin(), 0.30, 0.28, 0.27, 0, 0.62, 0.02));
          g.add(mesh(S, M.hair(), 0.32, 0.30, 0.29, 0, 0.68, -0.03));
          /* 앞머리 가르마 (금발 머리카락 조각 3개) */
          g.add(mesh(S, M.hair(), 0.13, 0.09, 0.05, -0.10, 0.80, 0.24, 0.25, 0, 0.45));
          g.add(mesh(S, M.hair(), 0.13, 0.09, 0.05, 0.10, 0.80, 0.24, 0.25, 0, -0.45));
          g.add(mesh(S, M.hairDk(), 0.05, 0.12, 0.05, 0.0, 0.79, 0.28, 0.3, 0, 0));
          /* 귀 */
          g.add(mesh(S, M.skinDk(), 0.07, 0.075, 0.055, -0.30, 0.60, 0.01));
          g.add(mesh(S, M.skinDk(), 0.07, 0.075, 0.055, 0.30, 0.60, 0.01));
          /* 큰 별 눈 (검정 + 흰 별 반짝) + 눈썹 + 입 */
          g.add(mesh(S, M.eye(), 0.075, 0.085, 0.04, -0.115, 0.62, 0.245));
          g.add(mesh(S, M.eye(), 0.075, 0.085, 0.04, 0.115, 0.62, 0.245));
          g.add(mesh(S, M.white(), 0.028, 0.028, 0.02, -0.135, 0.645, 0.275));
          g.add(mesh(S, M.white(), 0.028, 0.028, 0.02, 0.095, 0.645, 0.275));
          g.add(mesh(S, M.white(), 0.014, 0.014, 0.012, -0.10, 0.60, 0.28));
          g.add(mesh(S, M.white(), 0.014, 0.014, 0.012, 0.13, 0.60, 0.28));
          g.add(mesh(S, M.dark(), 0.085, 0.016, 0.02, -0.115, 0.715, 0.245, 0, 0, -0.12));
          g.add(mesh(S, M.dark(), 0.085, 0.016, 0.02, 0.115, 0.715, 0.245, 0, 0, 0.12));
          g.add(mesh(S, M.pink(), 0.035, 0.02, 0.02, 0, 0.535, 0.25));
          g.add(mesh(S, M.blush(), 0.05, 0.03, 0.02, -0.185, 0.565, 0.215));
          g.add(mesh(S, M.blush(), 0.05, 0.03, 0.02, 0.185, 0.565, 0.215));
          return g;
        };
        /* 늠늠이 말랑이 — 갈색 뿔 + 반짝 눈 + 뾰족 입 (동그란 말랑이 · 지름 ≈ 0.62) */
        const buildNeungmalang = () => {
          const g = new THREE.Group(); g.name = 'fig_neungmalang';
          const S = G.sph();
          g.add(mesh(S, M.skin(), 0.30, 0.28, 0.27, 0, 0.30, 0));
          /* 갈색 뿔 2개 (위로 길게) */
          g.add(mesh(S, M.antler(), 0.075, 0.17, 0.07, -0.13, 0.60, -0.02, 0, 0, 0.28));
          g.add(mesh(S, M.antler(), 0.075, 0.17, 0.07, 0.13, 0.60, -0.02, 0, 0, -0.28));
          g.add(mesh(S, M.antler(), 0.055, 0.10, 0.05, -0.19, 0.62, -0.02, 0, 0, 0.55));
          g.add(mesh(S, M.antler(), 0.055, 0.10, 0.05, 0.19, 0.62, -0.02, 0, 0, -0.55));
          /* 귀 2개 (바깥 갈색 + 안쪽 분홍) */
          g.add(mesh(S, M.deerEar(), 0.15, 0.10, 0.05, -0.31, 0.36, 0.0, 0, 0, 0.3));
          g.add(mesh(S, M.deerEar(), 0.15, 0.10, 0.05, 0.31, 0.36, 0.0, 0, 0, -0.3));
          g.add(mesh(S, M.pink(), 0.09, 0.055, 0.03, -0.31, 0.36, 0.035, 0, 0, 0.3));
          g.add(mesh(S, M.pink(), 0.09, 0.055, 0.03, 0.31, 0.36, 0.035, 0, 0, -0.3));
          /* 눈 (반달눈 + 별 반짝) · 눈썹 — 🐻 am104 #55: 코 아래 '빨간 X' 입·혀 3조각 제거 (윤승 님 IMG_7462) */
          g.add(mesh(S, M.eye(), 0.085, 0.075, 0.04, -0.115, 0.30, 0.245));
          g.add(mesh(S, M.eye(), 0.085, 0.075, 0.04, 0.115, 0.30, 0.245));
          g.add(mesh(S, M.white(), 0.03, 0.03, 0.02, -0.14, 0.32, 0.275));
          g.add(mesh(S, M.white(), 0.03, 0.03, 0.02, 0.09, 0.32, 0.275));
          g.add(mesh(S, M.skin(), 0.07, 0.03, 0.03, -0.115, 0.255, 0.27, 0, 0, 0));
          g.add(mesh(S, M.skin(), 0.07, 0.03, 0.03, 0.115, 0.255, 0.27, 0, 0, 0));
          g.add(mesh(S, M.deerEar(), 0.075, 0.016, 0.02, -0.115, 0.40, 0.25, 0, 0, 0.06));
          g.add(mesh(S, M.deerEar(), 0.075, 0.016, 0.02, 0.115, 0.40, 0.25, 0, 0, -0.06));
          return g;
        };
        return {
          build(id) {
            return id === 'neungeum' ? buildNeungeum() : buildNeungmalang();
          },
        };
      })();
      world.fishFigurine = (id) => FIG.build(id === 'neungeum' ? 'neungeum' : 'neungmalang');

      /* ⛄ am104 #45 — 미니 눈사람 피규어 전시대 (북서쪽) — 1.6배 확대(현판 포함 비율 유지) + 마크식 진열장 8칸 + 진열한 사람 닉네임 라벨 */
      const STAND = { x: -22.0, z: -95.6, scale: 1.6 };   // 🎣 am106 — 2배 연못 북쪽 바깥으로 물러섬
      {
        const gy = groundHeight(STAND.x, STAND.z);
        const g = new THREE.Group(); g.name = 'iceDisplayStand'; g.position.set(STAND.x, gy, STAND.z); g.rotation.y = 0; g.scale.setScalar(STAND.scale); scene.add(g);
        const shelfMat = mStallWood, shelfDk = mStallWoodDk, shelfCream = mStallCream;
        /* 2단 진열대 (뒤쪽 높은 단 + 앞쪽 낮은 단) */
        const base = new THREE.Mesh(new THREE.BoxGeometry(4.6, 0.5, 1.5), shelfMat); base.position.set(0, 0.25, 0); g.add(base);
        const top1 = new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.1, 1.6), shelfDk); top1.position.set(0, 0.55, 0); g.add(top1);
        const up = new THREE.Mesh(new THREE.BoxGeometry(4.6, 0.5, 0.6), shelfCream); up.position.set(0, 0.85, -0.42); g.add(up);
        const top2 = new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.1, 0.7), shelfDk); top2.position.set(0, 1.15, -0.42); g.add(top2);
        for (const sx of [-2.25, 2.25]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 2.4, 6), shelfDk); p.position.set(sx, 1.2, -0.62); g.add(p); }
        /* 현판 '⛄ 미니 눈사람 피규어 전시대' */
        const sg2 = mkSignPlane([{ text: '⛄ 피규어 전시대', size: 62, y: 0.42 }, { text: '낚은 피규어 · 늠름이 · 늠늠이', size: 34, y: 0.74 }], 3.4, 1.13, '#2a4a66', '#f2fbff', '#a8e0ff');
        sg2.position.set(0, 2.05, -0.64); g.add(sg2);

        /* 🎪 자리 8칸 (앞 6 + 뒤 2) — 마크식 진열장 슬롯과 1:1 */
        const SLOT_POS = [
          [-1.75, 0.60, 0.16], [-1.05, 0.60, 0.16], [-0.35, 0.60, 0.16], [0.35, 0.60, 0.16], [1.05, 0.60, 0.16], [1.75, 0.60, 0.16],
          [-0.85, 1.20, -0.44], [0.95, 1.20, -0.44],
        ];
        const slotRoot = [];
        for (let i = 0; i < SLOT_POS.length; i++) {
          const sg = new THREE.Group(); sg.name = 'displaySlot' + i; sg.position.set(SLOT_POS[i][0], SLOT_POS[i][1], SLOT_POS[i][2]); sg.visible = false; g.add(sg); slotRoot.push(sg);
        }
        /* 진열한 사람 닉네임 라벨 (Sprite · 반투명 둥근 배경) */
        const _lblCache = {};
        const labelTex = (nick) => {
          const key = String(nick || '')[0] ? String(nick) : '?';
          if (_lblCache[key]) return _lblCache[key];
          const cv = makeCanvas(360, 96), c = cv.getContext('2d');
          const txt = key.length > 10 ? key.slice(0, 10) + '…' : key;
          c.font = '700 46px Jua, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
          const w = Math.min(340, Math.max(96, c.measureText(txt).width + 56));
          const x0 = (360 - w) / 2, r = 40;
          c.fillStyle = 'rgba(16,26,44,0.72)';
          c.beginPath(); c.moveTo(x0 + r, 8); c.lineTo(x0 + w - r, 8); c.quadraticCurveTo(x0 + w, 8, x0 + w, 8 + r); c.lineTo(x0 + w, 88 - r); c.quadraticCurveTo(x0 + w, 88, x0 + w - r, 88); c.lineTo(x0 + r, 88); c.quadraticCurveTo(x0, 88, x0, 88 - r); c.lineTo(x0, 8 + r); c.quadraticCurveTo(x0, 8, x0 + r, 8); c.closePath(); c.fill();
          c.strokeStyle = 'rgba(168,224,255,0.85)'; c.lineWidth = 4; c.stroke();
          c.fillStyle = '#f4fbff'; c.fillText(txt, 180, 51);
          const t = tex(cv); _lblCache[key] = t; return t;
        };
        const slotLabels = [];
        for (let i = 0; i < SLOT_POS.length; i++) {
          const m = new THREE.SpriteMaterial({ map: labelTex('?'), transparent: true, depthWrite: false });
          const sp = new THREE.Sprite(m); sp.position.set(SLOT_POS[i][0], SLOT_POS[i][1] + 0.56, SLOT_POS[i][2] + 0.02); sp.scale.set(0.82, 0.22, 1); sp.visible = false; g.add(sp); slotLabels.push(sp);
        }
        /* 진열 아이템 3D 모델 빌더 */
        const goldMat = new THREE.MeshStandardMaterial({ color: 0xf6c945, metalness: 0.75, roughness: 0.28, emissive: 0x6a4a06, emissiveIntensity: 0.5 });
        const snowMat = new THREE.MeshStandardMaterial({ color: 0xf3f8ff, roughness: 0.7, emissive: 0x3a4a60, emissiveIntensity: 0.3 });
        const noseM = new THREE.MeshBasicMaterial({ color: 0xff8a2a, toneMapped: false });
        /* 🦌 am106 #33 — 미니 눈사람 → 귀여운 '사슴 눈사람': 작은 사슴 뿔 + 미니 모자 + 검은 눈 두 개 + 당근 코 + 볼터치 · 1.3배 크게 */
        const makeSnowman = (gold) => {
          const sg = new THREE.Group();
          const bodyM = gold ? goldMat : snowMat;
          const bm = new THREE.Mesh(new THREE.SphereGeometry(0.17, 10, 8), bodyM); bm.position.y = 0.17; bm.scale.set(1, 0.92, 1); sg.add(bm);
          const hm = new THREE.Mesh(new THREE.SphereGeometry(0.12, 10, 8), bodyM); hm.position.y = 0.40; sg.add(hm);
          /* 또렷한 검은 눈 두 개 (살짝 반짝) */
          const eyeM = new THREE.MeshStandardMaterial({ color: 0x141018, roughness: 0.3, emissive: 0x000000 });
          for (const ex of [-0.047, 0.047]) { const ey = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 6), eyeM); ey.position.set(ex, 0.425, 0.105); sg.add(ey); }
          /* 당근 코 · 볼터치 */
          const nose = new THREE.Mesh(new THREE.ConeGeometry(0.022, 0.085, 6), gold ? goldMat : noseM); nose.rotation.x = Math.PI / 2; nose.position.set(0, 0.395, 0.125); sg.add(nose);
          const blushM = new THREE.MeshBasicMaterial({ color: 0xf7a3ae, toneMapped: false });
          for (const bx of [-0.075, 0.075]) { const bl = new THREE.Mesh(new THREE.SphereGeometry(0.02, 6, 5), blushM); bl.scale.set(1, 0.6, 0.5); bl.position.set(bx, 0.375, 0.085); sg.add(bl); }
          /* 작은 사슴 뿔 2쌍 */
          const antM = gold ? goldMat : new THREE.MeshStandardMaterial({ color: 0x7a4a26, roughness: 0.85, emissive: 0x2a1808, emissiveIntensity: 0.3 });
          for (const sx of [-1, 1]) {
            const a1 = new THREE.Mesh(new THREE.ConeGeometry(0.016, 0.075, 5), antM); a1.position.set(sx * 0.065, 0.53, 0); a1.rotation.z = -sx * 0.35; sg.add(a1);
            const a2 = new THREE.Mesh(new THREE.ConeGeometry(0.013, 0.055, 5), antM); a2.position.set(sx * 0.1, 0.545, 0); a2.rotation.z = -sx * 0.85; sg.add(a2);
          }
          /* 미니 비니 모자 (황금 눈사람은 금빛 모자) */
          const hatM = gold ? new THREE.MeshStandardMaterial({ color: 0xffd75e, roughness: 0.4, emissive: 0x6a4a06, emissiveIntensity: 0.5 }) : new THREE.MeshStandardMaterial({ color: 0xc8483c, roughness: 0.8, emissive: 0x3a0e0a, emissiveIntensity: 0.3 });
          const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.105, 0.028, 12), hatM); brim.position.set(0, 0.49, 0); sg.add(brim);
          const crown = new THREE.Mesh(new THREE.ConeGeometry(0.095, 0.11, 12), hatM); crown.position.set(0, 0.545, 0); crown.rotation.z = 0.12; sg.add(crown);
          const pom = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 6), new THREE.MeshBasicMaterial({ color: 0xfff6e6, toneMapped: false })); pom.position.set(0.02, 0.6, 0); sg.add(pom);
          sg.scale.setScalar(1.3);   // am106 #33 — 약 1.3배 더 크게
          return sg;
        };
        const makeFish = (col, gold) => {
          const sg = new THREE.Group();
          const bm = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 8), gold ? goldMat : new THREE.MeshStandardMaterial({ color: col, roughness: 0.45, metalness: 0.2, emissive: 0x1a2634, emissiveIntensity: 0.3 }));
          bm.scale.set(1.5, 0.72, 0.42); bm.position.y = 0.2; sg.add(bm);
          const tl = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.16, 4), gold ? goldMat : new THREE.MeshStandardMaterial({ color: col, roughness: 0.5 })); tl.rotation.z = Math.PI / 2; tl.position.set(-0.24, 0.2, 0); tl.scale.set(1, 0.3, 1); sg.add(tl);
          return sg;
        };
        const makePouch = () => {
          const sg = new THREE.Group();
          const red = new THREE.MeshStandardMaterial({ color: 0xd83a45, roughness: 0.55, emissive: 0x3a0a0e, emissiveIntensity: 0.4 });
          const bm = new THREE.Mesh(new THREE.SphereGeometry(0.17, 12, 10), red); bm.position.y = 0.18; bm.scale.set(1, 1.1, 0.9); sg.add(bm);
          const band = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.022, 6, 12), goldMat); band.rotation.x = Math.PI / 2; band.position.y = 0.35; sg.add(band);
          const top = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.1, 8), red); top.position.y = 0.42; sg.add(top);
          return sg;
        };
        const makeBoot = () => {
          const sg = new THREE.Group(); const bm = new THREE.MeshStandardMaterial({ color: 0x5a6f86, roughness: 0.8 });
          const sh = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.1, 0.3, 10), bm); sh.position.y = 0.2; sg.add(sh);
          const ft = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.09, 0.26), bm); ft.position.set(0, 0.045, 0.05); sg.add(ft); return sg;
        };
        const makeFig = (id) => {
          if (id === 'snowf') return makeSnowman(false);
          if (id === 'snowf_gold') return makeSnowman(true);
          if (id === 'gsmelt') return makeFish(0xf6c945, true);
          if (id === 'smelt') return makeFish(0x9fc4e0, false);
          if (id === 'trout') return makeFish(0xd88a5a, false);
          if (id === 'bungeo') return makeFish(0xe8a04a, false);
          if (id === 'bok') return makePouch();
          if (id === 'boot') return makeBoot();
          if (id === 'neungeum') { const n = FIG.build('neungeum'); n.scale.setScalar(0.62); return n; }
          if (id === 'neungmalang') { const n = FIG.build('neungmalang'); n.scale.setScalar(0.95); return n; }
          return null;
        };
        let _lastDispSlots = null;
        const applySlots = (slots) => {
          const arr = Array.isArray(slots) ? slots : [];
          _lastDispSlots = arr.map((q) => (q && q.id ? { id: q.id, nick: q.nick } : null));
          const clean = [];
          for (let i = 0; i < slotRoot.length; i++) {
            const sg = slotRoot[i]; while (sg.children.length) sg.remove(sg.children[0]);
            const s = arr[i] || null;
            if (s && s.id) {
              const md = makeFig(s.id);
              if (md) { sg.add(md); sg.visible = true; clean.push({ id: s.id, nick: s.nick || '' }); }
              else { sg.visible = false; clean.push(null); }
              const sp = slotLabels[i]; sp.visible = true; sp.material.map = labelTex(s.nick || '?'); sp.material.needsUpdate = true;
            } else { sg.visible = false; clean.push(null); slotLabels[i].visible = false; }
            if (sg.visible) sg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          }
          this.slotsData = clean;
          return clean;
        };
        /* 🣎 am106 #16 — 닉네임 이름표도 게임 폰트(Jua)로: 폰트 로드 후 캐시를 비우고 다시 그린다 */
        try {
          if (document.fonts && document.fonts.load) {
            document.fonts.load('700 46px Jua', '가나다 ABC 123 밤비즈').then(() => {
              try { for (const _k in _lblCache) delete _lblCache[_k]; if (_lastDispSlots) applySlots(_lastDispSlots); } catch (e) {}
            }).catch(() => {});
          }
        } catch (e) {}
        g.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });

        /* 🖱 am106 #9 — 전시대 전체를 넉넉하게 덮는 (보이지 않는) 톡 히트박스: 진열장·간판·진열 아이템 어디를 눌러도 전시대 모달 */
        {
          const hit = new THREE.Mesh(new THREE.BoxGeometry(5.2, 3.6, 2.4), new THREE.MeshBasicMaterial({ visible: false }));
          hit.name = 'iceDisplayHit'; hit.position.set(0, 1.7, -0.1); hit.frustumCulled = false; g.add(hit);
        }
        /* 🎪 am104 #58 — 두 포차 정중앙 위로 꼬마전구 가랜드 (나무 기둥 3 + 늘어진 전구 줄 · InstancedMesh 초경량) */
        {
          const POLES = [[-37.2, -79.8], [-35.6, -74.6], [-32.6, -69.8]];   // 🎣 am106 #36 — 물가 라인 가랜드
          const PH = 3.7, NP = POLES.length;
          const poleG = new THREE.CylinderGeometry(0.07, 0.1, PH, 6);
          const poleM = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.9 });
          const pInst = new THREE.InstancedMesh(poleG, poleM, NP); pInst.frustumCulled = false;
          const dm = new THREE.Object3D();
          POLES.forEach((p, i) => { p[2] = groundHeight(p[0], p[1]); dm.position.set(p[0], p[2] + PH / 2, p[1]); dm.updateMatrix(); pInst.setMatrixAt(i, dm.matrix); });
          const pts = [];
          for (let i = 0; i < NP - 1; i++) {
            const a = POLES[i], b = POLES[i + 1];
            for (let k = 1; k < 14; k++) {
              const t = k / 14;
              pts.push([a[0] + (b[0] - a[0]) * t, a[2] + PH + (b[2] - a[2]) * t - Math.sin(Math.PI * t) * 0.6 - 0.09, a[1] + (b[1] - a[1]) * t]);
            }
          }
          const bg = new THREE.SphereGeometry(0.08, 6, 5);
          const bm = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
          const bInst = new THREE.InstancedMesh(bg, bm, pts.length); bInst.frustumCulled = false;
          const cols = [0xffe3a6, 0xffd27a, 0xfff1c9, 0xffc98a]; const cc = new THREE.Color();
          pts.forEach((p, i) => { dm.position.set(p[0], p[1], p[2]); dm.updateMatrix(); bInst.setMatrixAt(i, dm.matrix); cc.setHex(cols[i % cols.length]); bInst.setColorAt(i, cc); });
          pInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true; if (bInst.instanceColor) bInst.instanceColor.needsUpdate = true;
          pInst.castShadow = false; bInst.castShadow = false;
          scene.add(pInst); scene.add(bInst);
          world.iceStallGarland = { poles: NP, bulbs: pts.length };
        }
        /* 🍽 am104 #46 — 동그란 원형 포장마차 테이블 3개 × 각 6석 = 18석 (InstancedMesh 초경량 · 충돌 0) */
        {
          /* 🎣 am106 #1 — [왼쪽] 남서쪽 별판 위(-27.6,-64.8) · [오른쪽] 연못 오른쪽 뒤(12.6,-80.4) · [세 번째] 남동쪽 별판(5.4,-68.6) — 2배 연못과 겹침 0 */
          const TBL = [{ x: -27.6, z: -64.8 }, { x: 12.6, z: -80.4 }, { x: 5.4, z: -68.6 }];
          const pg = new THREE.Group(); pg.name = 'icePicnic'; scene.add(pg);
          const woodM = new THREE.MeshStandardMaterial({ color: 0xb9814a, roughness: 0.82, emissive: 0x3a2210, emissiveIntensity: 0.25 });
          const woodD = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: 0.85 });
          const clothM = new THREE.MeshStandardMaterial({ color: 0xe8574a, roughness: 0.9, emissive: 0x3a0e0a, emissiveIntensity: 0.22 });
          const clothC = new THREE.MeshStandardMaterial({ color: 0xfff3e0, roughness: 0.9, emissive: 0x2a241c, emissiveIntensity: 0.2 });
          const cupM = new THREE.MeshStandardMaterial({ color: 0xfff6e6, roughness: 0.7, emissive: 0x2a2018, emissiveIntensity: 0.2 });
          const plateM = new THREE.MeshStandardMaterial({ color: 0xf2f6fa, roughness: 0.5 });
          const seats = [];
          TBL.forEach((tb, ti) => {
            const gy = groundHeight(tb.x, tb.z);
            const tg = new THREE.Group(); tg.position.set(tb.x, gy, tb.z); pg.add(tg);
            /* 둥근 나무 상판 + 살짝 넓은 식탁보(원형) + 늘어진 보 덮개 */
            const top = new THREE.Mesh(new THREE.CylinderGeometry(1.02, 1.02, 0.09, 22), woodM); top.position.y = 0.76; tg.add(top);
            const cloth = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.14, 0.035, 22), clothM); cloth.position.y = 0.825; tg.add(cloth);
            const drape = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 1.16, 0.24, 22, 1, true), clothM); drape.position.y = 0.70; drape.material.side = THREE.DoubleSide; tg.add(drape);
            const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.44, 0.44, 0.02, 18), clothC); collar.position.y = 0.845; tg.add(collar);
            const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.2, 0.72, 10), woodD); ped.position.y = 0.36; tg.add(ped);
            const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.52, 0.06, 14), woodD); foot.position.y = 0.03; tg.add(foot);
            /* 종이컵·접시 6+6 · 가운데 냄비 */
            for (let k = 0; k < 6; k++) {
              const a = k * Math.PI / 3 + 0.26;
              const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.055, 0.16, 10), cupM); cup.position.set(Math.cos(a) * 0.62, 0.925, Math.sin(a) * 0.62); tg.add(cup);
              const pl = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.15, 0.022, 12), plateM); pl.position.set(Math.cos(a + 0.5) * 0.66, 0.855, Math.sin(a + 0.5) * 0.66); tg.add(pl);
            }
            const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.23, 0.24, 16), new THREE.MeshStandardMaterial({ color: 0x3c4a56, roughness: 0.5 })); pot.position.set(0, 0.97, 0); tg.add(pot);
            const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.03, 16), new THREE.MeshStandardMaterial({ color: 0x54687a, roughness: 0.4 })); lid.position.set(0, 1.10, 0); tg.add(lid);
            tg.traverse((o2) => { if (o2.isMesh) { o2.castShadow = false; o2.receiveShadow = false; } });
            for (let k = 0; k < 6; k++) {
              const a = k * Math.PI / 3;   // 0 = +z (남쪽)부터 60° 간격
              const sx = tb.x + Math.sin(a) * 1.62, sz = tb.z + Math.cos(a) * 1.62;
              const yaw = Math.atan2(tb.x - sx, tb.z - sz);
              seats.push({ idx: seats.length, x: sx, z: sz, yaw, tx: tb.x, tz: tb.z, ti });
            }
            world.icePicnicTables = (world.icePicnicTables || []).concat([{ x: tb.x, z: tb.z, r: 3.2 }]);
          });
          const seatGeo = new THREE.CylinderGeometry(0.32, 0.28, 0.14, 12);
          const seatMat = new THREE.MeshStandardMaterial({ color: 0xcfa26a, roughness: 0.85, emissive: 0x3a2210, emissiveIntensity: 0.22 });
          const sInst = new THREE.InstancedMesh(seatGeo, seatMat, seats.length); sInst.name = 'icePicnicSeats'; sInst.frustumCulled = false;
          const legGeo = new THREE.CylinderGeometry(0.05, 0.06, 0.46, 8);
          const lInst = new THREE.InstancedMesh(legGeo, woodD, seats.length * 4); lInst.frustumCulled = false;
          const backGeo = new THREE.BoxGeometry(0.62, 0.42, 0.08);
          const bInst = new THREE.InstancedMesh(backGeo, woodM, seats.length); bInst.frustumCulled = false;
          const dm = new THREE.Object3D();
          seats.forEach((st, i) => {
            const gy = groundHeight(st.x, st.z);
            dm.position.set(st.x, gy + 0.48, st.z); dm.rotation.set(0, 0, 0); dm.scale.set(1, 1, 1); dm.updateMatrix(); sInst.setMatrixAt(i, dm.matrix);
            dm.position.set(st.x, gy + 0.72, st.z); dm.rotation.set(0, st.yaw, 0); dm.updateMatrix(); bInst.setMatrixAt(i, dm.matrix);
            for (let k = 0; k < 4; k++) { const ang = k * Math.PI / 2 + Math.PI / 4; dm.position.set(st.x + Math.cos(ang) * 0.2, gy + 0.23, st.z + Math.sin(ang) * 0.2); dm.rotation.set(0, 0, 0); dm.updateMatrix(); lInst.setMatrixAt(i * 4 + k, dm.matrix); }
            st.gy = gy;
          });
          sInst.instanceMatrix.needsUpdate = true; lInst.instanceMatrix.needsUpdate = true; bInst.instanceMatrix.needsUpdate = true;
          sInst.castShadow = false; lInst.castShadow = false; bInst.castShadow = false;
          pg.add(sInst); pg.add(lInst); pg.add(bInst);
          world.icePicnic = { group: pg, tables: TBL, seats };
        }
        /* 🪣 am104 #60 — 낚시통 (파란 아이스박스) — 두 포차(튀김·붕어빵) 사이 빈 공간 바로 앞(동쪽)으로 이동 */
        {
          const CH = { x: -19.2, z: -92.4 };   // 🎣 am106 #36 — 포차와 떨어뜨려 연못 북동쪽(피규어 전시대·조과 보드 옆)으로
          const cy0 = groundHeight(CH.x, CH.z);
          const cg = new THREE.Group(); cg.name = 'iceFishChest'; cg.position.set(CH.x, cy0, CH.z); scene.add(cg);
          const boxMat = new THREE.MeshStandardMaterial({ color: 0x2f7bc4, roughness: 0.55, emissive: 0x0e2a4a, emissiveIntensity: 0.35 });
          const boxMat2 = new THREE.MeshStandardMaterial({ color: 0x4a9be0, roughness: 0.5, emissive: 0x123456, emissiveIntensity: 0.35 });
          const silver = new THREE.MeshStandardMaterial({ color: 0xdfe7f0, roughness: 0.3, metalness: 0.7 });
          const mk = (g2, m, x, y, z) => { const me = new THREE.Mesh(g2, m); me.position.set(x, y, z); me.castShadow = false; me.receiveShadow = false; cg.add(me); return me; };
          mk(new THREE.BoxGeometry(1.34, 0.66, 0.86), boxMat, 0, 0.36, 0);
          mk(new THREE.BoxGeometry(1.4, 0.16, 0.92), boxMat2, 0, 0.76, 0);
          mk(new THREE.BoxGeometry(1.4, 0.05, 0.06), silver, 0, 0.68, 0.45);
          for (const sx of [-0.45, 0.45]) { const h = mk(new THREE.TorusGeometry(0.15, 0.03, 6, 12, Math.PI), silver, sx, 0.84, 0); h.rotation.y = Math.PI / 2; }
          mk(new THREE.BoxGeometry(0.22, 0.2, 0.02), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), 0, 0.45, 0.44).name = 'iceFishChestLabel';
          const sgt = mkSignPlane([{ text: '🪣 낚시통', size: 70, y: 0.5 }], 1.9, 0.64, '#173a5c', '#eaf8ff', '#a8e0ff');
          sgt.material.side = THREE.FrontSide; sgt.position.set(0, 1.55, 0.012); cg.add(sgt);
          const sgtB = mkSignPlane([{ text: '🪣 낚시통', size: 70, y: 0.5 }], 1.9, 0.64, '#173a5c', '#eaf8ff', '#a8e0ff');
          sgtB.material.side = THREE.FrontSide; sgtB.position.set(0, 1.55, -0.012); sgtB.rotation.y = Math.PI; cg.add(sgtB);
          mk(new THREE.CylinderGeometry(0.03, 0.03, 0.5, 6), new THREE.MeshStandardMaterial({ color: 0x6b4a2a, roughness: 0.8 }), 0, 1.18, -0.02);
          cg.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
          world.iceFishChest = { group: cg, x: CH.x, z: CH.z, pos: new THREE.Vector3(CH.x, cy0, CH.z), r: 2.0 };
          world.colliders.push({ type: 'circle', x: CH.x, z: CH.z, r: 0.85 });
        }
        world.iceDisplayStand = {
          group: g, x: STAND.x, z: STAND.z, pos: new THREE.Vector3(STAND.x, gy, STAND.z), r: 5.0, scale: STAND.scale,
          slotCount: 8, slotPositions: SLOT_POS, labels: slotLabels,
          applySlots,
          setOwned(counts) { this.owned = counts || {}; },
        };
        world.colliders.push({ type: 'circle', x: STAND.x, z: STAND.z, r: 2.4 });
      }

      world.iceFishing = {
        group: fg, name: 'iceFishing',
        pos: new THREE.Vector3(FP.x, fhY, FP.z),
        pond: FP, hole: { x: FP.x + HC.x, z: FP.z + HC.z, r: HOLE_R },
        holes: [new THREE.Vector3(FP.x + HC.x, fhY, FP.z + HC.z)],
        seats: seats.map((s, i) => ({ idx: i, hole: 0, x: FP.x + s.x, z: FP.z + s.z, yaw: s.yaw, bob: new THREE.Vector3(FP.x + bobPos[i].x, fhY, FP.z + bobPos[i].z) })),
        board: new THREE.Vector3(BOARD.x, groundHeight(BOARD.x, BOARD.z), BOARD.z),
        boardGroup: bg2,
        boardCv, boardCtx, boardTex, drawBoard,
        bobbers: bobInst, rods: rodInst,
        setBobber, tick: pondTick,
        state: () => ({ pos: [+FP.x.toFixed(2), +fhY.toFixed(3), +FP.z.toFixed(2)], pond: FP, hole: { x: +world.iceFishing.hole.x.toFixed(2), z: +world.iceFishing.hole.z.toFixed(2), r: HOLE_R },
          holes: 1, seats: seats.length, board: [+BOARD.x.toFixed(2), +BOARD.z.toFixed(2)], boardS: BOARD.s, gate: [+GATE.x.toFixed(2), +GATE.z.toFixed(2)],
          fry: [STALL_FRY.x, STALL_FRY.z], bungeo: [STALL_BUNGEO.x, STALL_BUNGEO.z], stand: [STAND.x, STAND.z], standScale: STAND.scale, standSlots: 8, meshes: fg.children.length }),
      };
      /* ⛔ am104 #61 — 얼음 구멍(연못 중앙)으로 걸어 들어가지 못하게 원형 충돌 추가 · 둘레 의자 6석도 둥근 충돌(앉기는 [앉기]로 예외) */
      world.colliders.push({ type: 'circle', x: FP.x + HC.x, z: FP.z + HC.z, r: HOLE_R + 0.22 });
      seats.forEach((s) => { world.colliders.push({ type: 'circle', x: FP.x + s.x, z: FP.z + s.z, r: 0.26 }); });
    }

    world.skate = {
      group: skateGrp,
      center: new THREE.Vector3(SK_CX, groundHeight(SK_CX, SK_CZ), SK_CZ),
      cx: SK_CX, cz: SK_CZ, rx: SK_RX, rz: SK_RZ,
      junction: { x: SK_JX, z: SK_JZ, r: SK_JR },
      iceMat: matSkateIce, snowMat: matSkateSnow, iceTex,
      pathPts: routePts[0],
      routes: routePts,
      iceAt,
      setVisible(on) {
        const v = !!on;
        skateGrp.visible = v;
        /* 북쪽 눈싸움 대회장(-2,-32)은 이 빙판 자리를 쓰므로 켜져 있는 동안 표식을 숨긴다.
           대회장 그룹 자체는 그대로 있고, ⛸️ 를 끄면 다시 보인다. */
        if (world.arenaGroup) world.arenaGroup.visible = !v;
        world.arenaHiddenBySkate = v;
      },
      visible: () => skateGrp.visible,
    };
    /* 시작 상태 — 빙판이 켜져 있으므로 북쪽 눈싸움 대회장 표식은 숨김 (일반/관리자 동일) */
    world.skate.setVisible(true);
  }

  /* ---------------------------------------------------- 캠프파이어 (앞쪽 설원 13, 32)
     2026-12-11 윤승 님 지시 — 전광판 소파 3줄을 길게 늘리면서 통나무 스툴이 소파와 겹치지 않도록
     모닥불·스툴 전체를 왼쪽/아래쪽 빈 설원으로 옮겼다(예전 10, 35). 스툴 좌표·충돌·불빛은 모두
     camp 그룹의 로컬 좌표라 이 CX·CZ 하나만 바꾸면 함께 따라온다. */
  {
    const CX = CAMP_FIRE_X, CZ = CAMP_FIRE_Z;
    const cy = groundHeight(CX, CZ);
    const camp = new THREE.Group();
    camp.position.set(CX, cy, CZ);
    scene.add(camp);

    const R = mulberry32(1219);
    // 돌 테두리 — 기존 모닥불보다 한 겹 크게
    const stGeo = new THREE.DodecahedronGeometry(0.3, 0);
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 2;
      const st = new THREE.Mesh(stGeo, new THREE.MeshStandardMaterial({
        color: new THREE.Color().setHSL(0.6, 0.05, 0.24 + R() * 0.12), roughness: 0.95, flatShading: true,
      }));
      st.position.set(Math.cos(a) * 1.92, 0.1, Math.sin(a) * 1.92);
      st.scale.set(1.0 + R() * 0.5, 0.75 + R() * 0.35, 1.0 + R() * 0.5);
      st.rotation.y = R() * 3;
      st.castShadow = true; st.receiveShadow = true;
      camp.add(st);
    }
    const charRing = new THREE.Mesh(
      new THREE.CylinderGeometry(0.66, 0.76, 0.11, 14),
      new THREE.MeshStandardMaterial({ color: 0x3a1c0c, roughness: 1, emissive: 0xff5a10, emissiveIntensity: 1.5 })
    );
    charRing.position.y = 0.06; camp.add(charRing);

    const logGeoBig = new THREE.CylinderGeometry(0.14, 0.16, 1.55, 8);
    for (let i = 0; i < 5; i++) {
      const l = new THREE.Mesh(logGeoBig, new THREE.MeshStandardMaterial({ color: 0x402614, roughness: 0.95, emissive: 0x7a2205, emissiveIntensity: 0.4 }));
      l.position.y = 0.2;
      l.rotation.set(Math.PI / 2 - 0.34, (i / 5) * Math.PI, 0);
      l.castShadow = true;
      camp.add(l);
    }

    const campFlames = [];
    for (const sp of [
      { w: 1.45, h: 2.35, y: 1.15, o: 0.92, c: 0xffa050, ph: 0.4 },
      { w: 0.98, h: 1.62, y: 0.8, o: 0.82, c: 0xffcf8a, ph: 1.9 },
      { w: 0.55, h: 1.02, y: 0.5, o: 0.78, c: 0xfff0c8, ph: 3.3 },
    ]) {
      const f = new THREE.Sprite(new THREE.SpriteMaterial({
        map: flameTex, color: sp.c, transparent: true, opacity: sp.o,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      f.scale.set(sp.w, sp.h, 1);
      f.position.y = sp.y;
      f.userData = { base: sp, phase: sp.ph };
      camp.add(f);
      campFlames.push(f);
      world.flames.push(f);
    }
    const campGlow = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex, color: 0xff9a45, transparent: true, opacity: 0.5,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    campGlow.scale.set(5.0, 5.0, 1); campGlow.position.y = 1.0;
    camp.add(campGlow);

    const campLight = new THREE.PointLight(0xff8a3a, 44, 34, 2);
    campLight.position.set(0, 1.5, 0);
    camp.add(campLight);
    world.campFireLight = campLight;

    // 통나무 스툴 두 줄 — 안쪽 10개(3.8m) · 바깥쪽 13개(5.6m), 모두 모닥불을 바라본다
    world.campStools = [];
    const stoolLogMat = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.95 });
    const stoolTopMat = new THREE.MeshStandardMaterial({ color: 0xb98a5b, roughness: 0.9 });
    const stoolRows = [
      { count: 10, radius: 4.0, offset: Math.PI / 10, scale: 1.0 },
      { count: 13, radius: 5.8, offset: 0, scale: 1.08 },
    ];
    for (const row of stoolRows) {
      const step = (Math.PI * 2) / row.count;
      for (let i = 0; i < row.count; i++) {
        const a = i * step + row.offset;
        const sx = Math.cos(a) * row.radius;
        const sz = Math.sin(a) * row.radius;
        const stool = new THREE.Group();
        stool.position.set(sx, 0, sz);
        const body = new THREE.Mesh(new THREE.CylinderGeometry(0.44 * row.scale, 0.48 * row.scale, 0.52, 12), stoolLogMat);
        body.position.y = 0.26;
        body.castShadow = true; body.receiveShadow = true;
        stool.add(body);
        const top = new THREE.Mesh(new THREE.CylinderGeometry(0.42 * row.scale, 0.42 * row.scale, 0.06, 12), stoolTopMat);
        top.position.y = 0.54;
        stool.add(top);
        const snowCap = new THREE.Mesh(new THREE.CylinderGeometry(0.44 * row.scale, 0.44 * row.scale, 0.025, 12), matSnowFlat);
        snowCap.position.y = 0.575;
        snowCap.rotation.z = 0.02;
        stool.add(snowCap);
        camp.add(stool);
        const yaw = Math.atan2(-Math.cos(a), -Math.sin(a));   // 모닥불 쪽을 바라본다
        world.campStools.push({
          pos: new THREE.Vector3(CX + sx, cy, CZ + sz),
          yaw,
        });
        // clear: 점프로 발이 0.45m 위에 있으면 통나무 스툴도 뛰어넘을 수 있다 (걸어서는 그대로 막힘)
        world.colliders.push({ type: 'circle', x: CX + sx, z: CZ + sz, r: 0.55, clear: 0.45 });
      }
    }

    world.campFirePos = new THREE.Vector3(CX, cy, CZ);
    world.colliders.push({ type: 'circle', x: CX, z: CZ, r: 2.3 });
    world.fires = world.fires || [];
    world.fires.push(new THREE.Vector3(CX, cy, CZ));
  }

  /* ---------------------------------------------------- am29 양면 투표판 (20, 53) — 앞면: 한음이는 어떤 동물일까? / 뒷면: 한음이 머리색 취향 투표
     2026-12-26 윤승 님 — 하나의 양면 게시판으로 교체·통합.
       · 앞면(모닥불·광장 쪽): 「한음이는 어떤 동물일까?」 후보 5종 고양이·강아지·사슴·양·쥐양이
         득표는 id 'avote_<owner>' · kind 'vote' · species=동물 키 (기존 머리색 표와 분리)
       · 뒷면(광장 반대쪽): 기존「한음이 머리색 취향 투표」 후보 5종 금발·은발·갈발·흑발·핑크
         득표는 기존 그대로 id 'vote_<owner>' · kind 'vote' · species=머리색 키 (기존 100표 보존)
     두 면 모두 같은 레이아웃: 아이콘·이름 → 'N표 (N%)'(작게) → 사진 카드(바로 아래) → 스티커(카드 아래). */
  {
    const VX = 20, VZ = 53;
    const vy = groundHeight(VX, VZ);
    const boardGrp = new THREE.Group();
    boardGrp.position.set(VX, vy, VZ);
    // 캠프파이어(13,32) 뒤편 설원에서 모닥불·광장 쪽을 정면으로 바라본다 (옛 머리색 투표판과 같은 자리·방향)
    const yaw = Math.atan2(CAMP_FIRE_X - VX, CAMP_FIRE_Z - VZ);
    boardGrp.rotation.y = yaw;
    scene.add(boardGrp);

    const VOTE_OPTS = [
      { key: 'cat', label: '고양이', emoji: '🐱', color: '#f4a95c' },
      { key: 'dog', label: '강아지', emoji: '🐶', color: '#c99b6a' },
      { key: 'deer', label: '사슴', emoji: '🦌', color: '#c08a5e' },
      { key: 'sheep', label: '양', emoji: '🐑', color: '#efe9db' },
      { key: 'mouse', label: '쥐양이', emoji: '🐭', color: '#b8a8e8' },
    ];
    let voteLastCounts = {};

    /* 대표 사진 — 기존 머리색 투표판과 같은 하단 폴라로이드 카드 구조 (2026-12-26 윤승 님)
       후보마다 사진 풀(배열)을 두고, 접속할 때 한 장씩 무작위로 골라 판·모달에 같은 사진을 쓴다.
       (2026-12-26 추가 지시: "사진을 너무 많이 받아서 랜덤으로 뜰 수 있게")
       사진은 판 근처에 가거나 투표 창을 열 때 비동기로 받는다 — 광장 첫 화면 로딩을 막지 않게 */
    const SHOW_PHOTOS = true;
    const VOTE_PHOTOS = {
      cat: ['./assets/animal_cat.jpg', './assets/animal_cat_2.jpg'],
      dog: ['./assets/animal_dog.jpg', './assets/animal_dog_2.jpg', './assets/animal_dog_3.jpg', './assets/animal_dog_4.jpg'],
      deer: ['./assets/animal_deer.jpg', './assets/animal_deer_3.jpg'],   // am29 — animal_deer_2 는 사용자 요청으로 제외
      sheep: ['./assets/animal_sheep.jpg', './assets/animal_sheep_2.jpg', './assets/animal_sheep_3.jpg', './assets/animal_sheep_4.jpg', './assets/animal_sheep_5.jpg'],
      mouse: ['./assets/animal_mouse.jpg'],   // am29 — 야구장 사진 1장만 (animal_mouse_2 제외)
    };
    const votePhotoPick = {};
    VOTE_OPTS.forEach((op) => {
      const pool = VOTE_PHOTOS[op.key] || [];
      votePhotoPick[op.key] = pool.length ? pool[Math.floor(Math.random() * pool.length)] : '';
    });
    world.votePhotos = { pick: votePhotoPick, pools: VOTE_PHOTOS };   // am29 — main.js 모달도 같은 선택을 본다
    const votePhotoImgs = {};

    const BOARD_W = 11.8, BOARD_H = 5.8, BOARD_CY = 4.35;
    const postMat = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.95 });
    // 기둥은 판 너비 바깥 양옆에 세운다 — 앞면 글씨를 하나도 가리지 않게
    const BOARD_TOP = BOARD_CY + (BOARD_H + 0.7) / 2;
    for (const px of [-(BOARD_W / 2 + 0.62), BOARD_W / 2 + 0.62]) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.32, BOARD_TOP + 0.15, 10), postMat);
      post.position.set(px, (BOARD_TOP + 0.15) / 2, -0.16);
      post.castShadow = true; post.receiveShadow = true;
      boardGrp.add(post);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.3, 8, 6), matSnowFlat);
      cap.position.set(px, BOARD_TOP + 0.15, -0.16);
      cap.scale.y = 0.5;
      boardGrp.add(cap);
    }
    const slab = new THREE.Mesh(new THREE.BoxGeometry(BOARD_W + 0.7, BOARD_H + 0.7, 0.34), postMat);
    slab.position.set(0, BOARD_CY, 0);
    slab.castShadow = true; slab.receiveShadow = true;
    boardGrp.add(slab);
    const snowTop = new THREE.Mesh(new THREE.BoxGeometry(BOARD_W + 0.9, 0.16, 0.5), matSnowFlat);
    snowTop.position.set(0, BOARD_CY + (BOARD_H + 0.7) / 2, 0.02);
    boardGrp.add(snowTop);

    /* 판 그림 (득표수는 여기에 다시 그린다)
       1536×768 캔버스에 2048×1024 좌표로 그린다 — 머리색 투표판과 같은 경량화 방식 */
    const VOTE_TEX_W = 1536, VOTE_TEX_H = 768;
    const VOTE_TEX_K = VOTE_TEX_W / 2048;
    const cv = document.createElement('canvas');
    cv.width = VOTE_TEX_W; cv.height = VOTE_TEX_H;
    const ctx2d = cv.getContext('2d');
    const texV = new THREE.CanvasTexture(cv);
    texV.colorSpace = THREE.SRGBColorSpace;
    texV.anisotropy = 4;
    const VOTE_FONT = 'Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
    const VOTE_EMOJI_FONT = '"Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji", sans-serif';
    function drawBoard(counts) {
      const c = ctx2d;
      c.setTransform(VOTE_TEX_K, 0, 0, VOTE_TEX_K, 0, 0);
      voteLastCounts = counts || {};
      c.fillStyle = '#6c4526'; c.fillRect(0, 0, 2048, 1024);
      for (let i = 0; i < 70; i++) {
        c.strokeStyle = `rgba(0,0,0,${0.03 + (i % 5) * 0.012})`;
        c.lineWidth = 1 + (i % 3);
        const y = i * 15 + 4;
        c.beginPath(); c.moveTo(0, y); c.bezierCurveTo(600, y + 6, 1400, y - 6, 2048, y + 3); c.stroke();
      }
      c.fillStyle = '#7d5330'; c.fillRect(26, 26, 1996, 972);
      c.strokeStyle = '#3f2614'; c.lineWidth = 10; c.strokeRect(26, 26, 1996, 972);
      c.strokeStyle = 'rgba(255,226,180,0.35)'; c.lineWidth = 3; c.strokeRect(44, 44, 1960, 936);

      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillStyle = '#ffe9c2';
      c.font = `bold 86px ${VOTE_FONT}`;
      c.fillText('🐾 한음이는 어떤 동물일까?', 1024, 106);
      c.font = `30px ${VOTE_FONT}`;
      c.fillStyle = '#f0d3a8';
      c.fillText('마음에 드는 동물에 스티커 1개씩!  ·  다시 누르면 바뀌어요', 1024, 180);

      const colW = 1996 / 5, x0 = 26;
      const totalVotes = VOTE_OPTS.reduce((a, op) => a + (counts && counts[op.key] ? counts[op.key] : 0), 0);
      VOTE_OPTS.forEach((op, i) => {
        const cx = x0 + colW * (i + 0.5);
        const n = counts && counts[op.key] ? counts[op.key] : 0;
        const pct = totalVotes ? Math.round((n / totalVotes) * 100) : 0;
        if (i > 0) {
          c.strokeStyle = 'rgba(63,38,20,0.55)'; c.lineWidth = 6;
          c.beginPath(); c.moveTo(x0 + colW * i, 224); c.lineTo(x0 + colW * i, 968); c.stroke();
        }
        // 동물 얼굴 — 옵션 색 원 위에 이모지
        c.beginPath(); c.arc(cx - 112, 306, 54, 0, Math.PI * 2);
        c.fillStyle = op.color; c.fill();
        c.lineWidth = 6; c.strokeStyle = '#3f2614'; c.stroke();
        c.textAlign = 'center';
        c.font = `64px ${VOTE_EMOJI_FONT}`;
        c.fillStyle = '#fff6e2';
        c.fillText(op.emoji, cx - 112, 312);
        // 이름
        c.fillStyle = '#fff6e2';
        c.font = `bold 58px ${VOTE_FONT}`;
        c.textAlign = 'left';
        c.fillText(op.label, cx - 42, 308);
        c.textAlign = 'center';
        // '18표 (18%)' — am29: 지금보다 살짝 작고 단정하게(46→36). 칸 폭(399px)을 넘으면 더 줄인다
        const voteLine = `${n}표 (${pct}%)`;
        let voteFs = 36;
        c.font = `bold ${voteFs}px ${VOTE_FONT}`;
        while (voteFs > 22 && c.measureText(voteLine).width > colW - 36) {
          voteFs -= 2;
          c.font = `bold ${voteFs}px ${VOTE_FONT}`;
        }
        c.fillStyle = '#ffd98a';
        c.fillText(voteLine, cx, 398);
      });
      /* 각 칸 하단의 대표 사진 카드 (머리색 투표판과 같은 3:4 폴라로이드) */
      if (SHOW_PHOTOS) drawPhotoCards(c, x0, colW);
      texV.needsUpdate = true;
    }

    /* 칸 위쪽 "0표 (0%)"(398px) 바로 아래에 붙는 3:4 폴라로이드 카드
       (am29 2026-12-26 윤승 님 "사진 좀 위로 올려" — 카드 430~698px, 스티커는 카드 아래 약 717~953px) */
    function drawPhotoCards(c, x0, colW) {
      const CARD_W = 204, CARD_H = 266, CARD_TOP = 430;
      VOTE_OPTS.forEach((op, i) => {
        const cx = x0 + colW * (i + 0.5);
        const x = cx - CARD_W / 2, y = CARD_TOP;
        c.save();
        c.shadowColor = 'rgba(0,0,0,0.42)';
        c.shadowBlur = 16; c.shadowOffsetY = 7;
        c.fillStyle = '#f6ecda';
        voteRoundRect(c, x, y, CARD_W, CARD_H, 12);
        c.fill();
        c.restore();
        const ix = x + 9, iy = y + 9, iw = CARD_W - 18, ih = CARD_H - 18;
        const img = votePhotoImgs[op.key];
        c.save();
        voteRoundRect(c, ix, iy, iw, ih, 7);
        c.clip();
        if (img && img.complete && img.naturalWidth > 0) {
          /* 살짝 확대(1.04) + 위쪽 정렬 — 얼굴은 크게, 머리 상단 여유는 남기고 아래만 조금 잘라 낸다 */
          const s = Math.max(iw / img.naturalWidth, ih / img.naturalHeight) * 1.04;
          const dw = img.naturalWidth * s, dh = img.naturalHeight * s;
          c.drawImage(img, ix + (iw - dw) / 2, iy + (ih - dh) * 0.06, dw, dh);
        } else {
          /* 아직 도착하지 않은 사진 자리 — 빈 카드로 두고 도착하면 다시 그린다 */
          c.fillStyle = '#e7d9c2';
          c.fillRect(ix, iy, iw, ih);
        }
        c.restore();
      });
    }
    function voteRoundRect(c, x, y, w, h, r) {
      c.beginPath();
      c.moveTo(x + r, y);
      c.arcTo(x + w, y, x + w, y + h, r);
      c.arcTo(x + w, y + h, x, y + h, r);
      c.arcTo(x, y + h, x, y, r);
      c.arcTo(x, y, x + w, y, r);
      c.closePath();
    }
    drawBoard({});
    /* 사진은 필요할 때(투표판 근처에 갈 때·창을 열 때) 비동기로 받는다 — 도착하는 대로 판을 다시 그린다 */
    let votePhotosLoaded = false;
    world.loadVotePhotos = () => {
      if (votePhotosLoaded || !SHOW_PHOTOS) return;
      votePhotosLoaded = true;
      VOTE_OPTS.forEach((op) => {
        const img = new Image();
        img.onload = () => { try { drawBoard(voteLastCounts); } catch (e) {} };
        img.onerror = () => {};
        img.src = votePhotoPick[op.key];         // am29 — 이번 접속에 뽑힌 사진 1장
        votePhotoImgs[op.key] = img;
      });
      /* 뒷면 머리색 판 대표 사진 5종도 같은 타이밍에 함께 받는다 */
      HAIR_OPTS.forEach((op) => {
        const img = new Image();
        img.onload = () => { try { drawHairBoard(hairLastCounts); } catch (e) {} };
        img.onerror = () => {};
        img.src = HAIR_PHOTOS[op.key];
        hairPhotoImgs[op.key] = img;
      });
    };

    const face = new THREE.Mesh(
      new THREE.PlaneGeometry(BOARD_W, BOARD_H),
      /* am29 (2026-12-26) 윤승 님 "사진에 필터 있는 거 같은데 없애 줘" — ACES 톤매핑·안개 영향을 끄고
         캔버스에 그린 원본 색감 그대로(사진 포함) 보여 준다. */
      new THREE.MeshBasicMaterial({ map: texV, toneMapped: false, fog: false })
    );
    face.position.set(0, BOARD_CY, 0.185);
    boardGrp.add(face);

    /* 스티커 — 득표수만큼 판에 붙는다. am29: 사진 카드가 위로 올라가 스티커는 카드 아래(약 717~953px)에 붙는다 */
    const stickerLayer = new THREE.Group();
    stickerLayer.position.set(0, BOARD_CY, 0.21);
    boardGrp.add(stickerLayer);
    function stickerTex(color) {
      const sc = document.createElement('canvas');
      sc.width = sc.height = 128;
      const g = sc.getContext('2d');
      g.beginPath(); g.arc(64, 64, 56, 0, Math.PI * 2);
      g.fillStyle = '#ffffff'; g.fill();
      g.beginPath(); g.arc(64, 64, 48, 0, Math.PI * 2);
      g.fillStyle = color; g.fill();
      g.fillStyle = 'rgba(255,255,255,0.92)';
      g.beginPath();
      for (let k = 0; k < 5; k++) {
        const a1 = -Math.PI / 2 + (k * 2 * Math.PI) / 5;
        const a2 = a1 + Math.PI / 5;
        g.lineTo(64 + Math.cos(a1) * 26, 64 + Math.sin(a1) * 26);
        g.lineTo(64 + Math.cos(a2) * 11, 64 + Math.sin(a2) * 11);
      }
      g.closePath(); g.fill();
      const t = new THREE.CanvasTexture(sc);
      t.colorSpace = THREE.SRGBColorSpace;
      return t;
    }
    const stickerMats = {};
    const stickerGeo = new THREE.PlaneGeometry(0.24, 0.24);
    const COLS = 8, ROWS = 11;
    const colStepX = 2.0 / COLS, rowStepY = 0.268;
    const areaTopY = -1.16;   // 판 중앙 기준 스티커 영역 위쪽 (am29: 사진 카드 아래부터 · 5줄 40개)
    const colCenterX = (i) => -BOARD_W / 2 + (BOARD_W / 5) * (i + 0.5);
    function renderStickers(counts) {
      while (stickerLayer.children.length) stickerLayer.remove(stickerLayer.children[0]);
      VOTE_OPTS.forEach((op, i) => {
        if (!stickerMats[op.key]) stickerMats[op.key] = new THREE.MeshBasicMaterial({ map: stickerTex(op.color), transparent: true });
        const maxRows = SHOW_PHOTOS ? 5 : ROWS;
        const n = Math.min(counts && counts[op.key] ? counts[op.key] : 0, COLS * maxRows);
        const cx = colCenterX(i);
        for (let k = 0; k < n; k++) {
          const cc = k % COLS, rr = Math.floor(k / COLS);
          const st = new THREE.Mesh(stickerGeo, stickerMats[op.key]);
          st.position.set(cx - 1.0 + cc * colStepX + colStepX * 0.5, areaTopY - rr * rowStepY - rowStepY * 0.5, 0);
          st.rotation.z = ((k * 37) % 13 - 6) * 0.05;
          stickerLayer.add(st);
        }
      });
    }
    renderStickers({});

    /* ============ 뒷면: 기존「한음이 머리색 취향 투표」판 (am29 양면 게시판) ============
       2026-12-26 윤승 님 — "한음이는 어떤 동물일까?" 판 바로 반대편(뒷면)에 기존 머리색 투표판.
       같은 판·기둥을 함께 쓰고, 뒷면 그림·스티커·사진은 local z<0 에 180° 돌려 붙인다. */
    const HAIR_OPTS = [
      { key: 'blonde', label: '금발', color: '#f2c85a' },
      { key: 'silver', label: '은발', color: '#cfd8ea' },
      { key: 'brown', label: '갈발', color: '#8a5a34' },
      { key: 'black', label: '흑발', color: '#2b2530' },
      { key: 'pink', label: '핑크', color: '#ff8fc0' },
    ];
    const HAIR_PHOTOS = {
      blonde: './assets/solo_006.jpg',
      silver: './assets/vote_silver.jpg',
      brown: './assets/vote_brown.jpg',
      black: './assets/top_12.jpg',
      pink: './assets/vote_pink.jpg',
    };
    const hairPhotoImgs = {};
    let hairLastCounts = {};
    const hcv = document.createElement('canvas');
    hcv.width = VOTE_TEX_W; hcv.height = VOTE_TEX_H;
    const hctx2d = hcv.getContext('2d');
    const texH = new THREE.CanvasTexture(hcv);
    texH.colorSpace = THREE.SRGBColorSpace;
    texH.anisotropy = 4;

    function drawHairBoard(counts) {
      const c = hctx2d;
      c.setTransform(VOTE_TEX_K, 0, 0, VOTE_TEX_K, 0, 0);
      hairLastCounts = counts || {};
      c.fillStyle = '#6c4526'; c.fillRect(0, 0, 2048, 1024);
      for (let i = 0; i < 70; i++) {
        c.strokeStyle = `rgba(0,0,0,${0.03 + (i % 5) * 0.012})`;
        c.lineWidth = 1 + (i % 3);
        const y = i * 15 + 4;
        c.beginPath(); c.moveTo(0, y); c.bezierCurveTo(600, y + 6, 1400, y - 6, 2048, y + 3); c.stroke();
      }
      c.fillStyle = '#7d5330'; c.fillRect(26, 26, 1996, 972);
      c.strokeStyle = '#3f2614'; c.lineWidth = 10; c.strokeRect(26, 26, 1996, 972);
      c.strokeStyle = 'rgba(255,226,180,0.35)'; c.lineWidth = 3; c.strokeRect(44, 44, 1960, 936);

      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillStyle = '#ffe9c2';
      c.font = `bold 86px ${VOTE_FONT}`;
      c.fillText('한음이 머리색 취향 투표', 1024, 106);
      c.font = `30px ${VOTE_FONT}`;
      c.fillStyle = '#f0d3a8';
      c.fillText('마음에 드는 머리색에 스티커 1개씩!  ·  다시 누르면 바뀌어요', 1024, 180);

      const colW = 1996 / 5, x0 = 26;
      const totalVotes = HAIR_OPTS.reduce((a, op) => a + (counts && counts[op.key] ? counts[op.key] : 0), 0);
      HAIR_OPTS.forEach((op, i) => {
        const cx = x0 + colW * (i + 0.5);
        const n = counts && counts[op.key] ? counts[op.key] : 0;
        const pct = totalVotes ? Math.round((n / totalVotes) * 100) : 0;
        if (i > 0) {
          c.strokeStyle = 'rgba(63,38,20,0.55)'; c.lineWidth = 6;
          c.beginPath(); c.moveTo(x0 + colW * i, 224); c.lineTo(x0 + colW * i, 968); c.stroke();
        }
        // 머리색 견본 공
        c.beginPath(); c.arc(cx - 112, 306, 54, 0, Math.PI * 2);
        c.fillStyle = op.color; c.fill();
        c.lineWidth = 6; c.strokeStyle = '#3f2614'; c.stroke();
        c.fillStyle = '#fff6e2';
        c.font = `bold 58px ${VOTE_FONT}`;
        c.textAlign = 'left';
        c.fillText(op.label, cx - 42, 308);
        c.textAlign = 'center';
        // '15표 (41%)' — am29: 살짝 작게(46→36)
        const voteLine = `${n}표 (${pct}%)`;
        let voteFs = 36;
        c.font = `bold ${voteFs}px ${VOTE_FONT}`;
        while (voteFs > 22 && c.measureText(voteLine).width > colW - 36) {
          voteFs -= 2;
          c.font = `bold ${voteFs}px ${VOTE_FONT}`;
        }
        c.fillStyle = '#ffd98a';
        c.fillText(voteLine, cx, 398);
      });
      drawHairPhotoCards(c, x0, colW);
      texH.needsUpdate = true;
    }
    /* 앞면과 같은 자리 — "N표 (N%)" 바로 아래(430~698px) 3:4 폴라로이드 */
    function drawHairPhotoCards(c, x0, colW) {
      const CARD_W = 204, CARD_H = 266, CARD_TOP = 430;
      HAIR_OPTS.forEach((op, i) => {
        const cx = x0 + colW * (i + 0.5);
        const x = cx - CARD_W / 2, y = CARD_TOP;
        c.save();
        c.shadowColor = 'rgba(0,0,0,0.42)';
        c.shadowBlur = 16; c.shadowOffsetY = 7;
        c.fillStyle = '#f6ecda';
        voteRoundRect(c, x, y, CARD_W, CARD_H, 12);
        c.fill();
        c.restore();
        const ix = x + 9, iy = y + 9, iw = CARD_W - 18, ih = CARD_H - 18;
        const img = hairPhotoImgs[op.key];
        c.save();
        voteRoundRect(c, ix, iy, iw, ih, 7);
        c.clip();
        if (img && img.complete && img.naturalWidth > 0) {
          const s = Math.max(iw / img.naturalWidth, ih / img.naturalHeight) * 1.04;
          const dw = img.naturalWidth * s, dh = img.naturalHeight * s;
          c.drawImage(img, ix + (iw - dw) / 2, iy + (ih - dh) * 0.06, dw, dh);
        } else {
          c.fillStyle = '#e7d9c2';
          c.fillRect(ix, iy, iw, ih);
        }
        c.restore();
      });
    }
    drawHairBoard({});

    const hairFace = new THREE.Mesh(
      new THREE.PlaneGeometry(BOARD_W, BOARD_H),
      new THREE.MeshBasicMaterial({ map: texH, toneMapped: false, fog: false })
    );
    hairFace.position.set(0, BOARD_CY, -0.185);
    hairFace.rotation.y = Math.PI;
    boardGrp.add(hairFace);

    /* 뒷면 스티커 — 앞면과 같은 자리(사진 카드 아래)에서 반대쪽을 본다 */
    const hairStickerLayer = new THREE.Group();
    hairStickerLayer.position.set(0, BOARD_CY, -0.21);
    hairStickerLayer.rotation.y = Math.PI;
    boardGrp.add(hairStickerLayer);
    const hairStickerMats = {};
    function renderHairStickers(counts) {
      while (hairStickerLayer.children.length) hairStickerLayer.remove(hairStickerLayer.children[0]);
      HAIR_OPTS.forEach((op, i) => {
        if (!hairStickerMats[op.key]) hairStickerMats[op.key] = new THREE.MeshBasicMaterial({ map: stickerTex(op.color), transparent: true });
        const maxRows = SHOW_PHOTOS ? 5 : ROWS;
        const n = Math.min(counts && counts[op.key] ? counts[op.key] : 0, COLS * maxRows);
        const cx = colCenterX(i);
        for (let k = 0; k < n; k++) {
          const cc = k % COLS, rr = Math.floor(k / COLS);
          const st = new THREE.Mesh(stickerGeo, hairStickerMats[op.key]);
          st.position.set(cx - 1.0 + cc * colStepX + colStepX * 0.5, areaTopY - rr * rowStepY - rowStepY * 0.5, 0);
          st.rotation.z = ((k * 37) % 13 - 6) * 0.05;
          hairStickerLayer.add(st);
        }
      });
    }
    renderHairStickers({});

    const hairRef = {
      group: boardGrp,
      pos: new THREE.Vector3(VX, vy, VZ),
      yaw: yaw + Math.PI,          // 뒷면이 바라보는 방향 (광장 반대쪽)
      options: HAIR_OPTS,
      counts: {},
      canvas: hcv,
      face: hairFace,
      render(counts) {
        this.counts = counts || {};
        drawHairBoard(this.counts);
        renderHairStickers(this.counts);
      },
    };
    world.hairVoteBoard = hairRef;

    const boardRef = {
      group: boardGrp,
      pos: new THREE.Vector3(VX, vy, VZ),
      yaw,
      options: VOTE_OPTS,
      counts: {},
      canvas: cv,
      render(counts) {
        this.counts = counts || {};
        drawBoard(this.counts);
        renderStickers(this.counts);
      },
    };
    boardRef.obb = {
      cx: VX, cy: vy + BOARD_CY, cz: VZ,
      hx: BOARD_W / 2 + 0.7,
      hy: (BOARD_H + 0.7) / 2 + 0.15,
      hz: 0.85,
      yaw,
      frontZ: 0.185,
    };
    Object.defineProperty(boardRef, 'visible', {
      get() { return boardGrp.visible; },
      set(v) { boardGrp.visible = !!v; },
      enumerable: true,
      configurable: true,
    });
    world.voteBoard = boardRef;
    /* Jua 폰트가 늦게 도착하면 글자가 기본 폰트로 굳는다 — 준비되면 다시 그린다 */
    try {
      if (document.fonts) {
        document.fonts.load('bold 86px Jua').then(() => { boardRef.render(boardRef.counts); hairRef.render(hairRef.counts); }).catch(() => {});
        document.fonts.ready.then(() => { boardRef.render(boardRef.counts); hairRef.render(hairRef.counts); }).catch(() => {});
      }
    } catch (err) {}
    boardGrp.userData.voteBoard = true;
    boardGrp.userData.hairVoteBoard = true;
    world.colliders.push({ type: 'box', x: VX, z: VZ, hw: BOARD_W / 2 + 0.7, hd: 0.45, rot: yaw });
  }

    /* ---------------------------------------------------- 한음이 최애곡 투표판 (전체 공개, 머리색 투표판 바로 왼쪽) */
  {
    const SVX = 6.2, SVZ = 56.5;
    const svy = groundHeight(SVX, SVZ);
    const sBoardGrp = new THREE.Group();
    sBoardGrp.position.set(SVX, svy, SVZ);
    const sYaw = Math.atan2(CAMP_FIRE_X - SVX, CAMP_FIRE_Z - SVZ);
    sBoardGrp.rotation.y = sYaw;
    scene.add(sBoardGrp);

    const SONG_OPTS = [
      { key: 'daydream', label: 'Daydream', color: '#f4b8ff' },
      { key: 'kingdom', label: 'Kingdom Come', color: '#d4a8ff' },
      { key: 'midsummer', label: 'MidsummerNight', color: '#9ff0d3' },
      { key: 'after_dream', label: 'After the dream', color: '#8ee6ff' },
      { key: 'omnibus', label: 'Omnibus', color: '#ffd36e' },
      { key: 'shine', label: 'SHINE', color: '#ff9fd0' },
      { key: 'star', label: '별자리', color: '#9ec2ff' },
      { key: 'imperfect', label: 'Imperfect', color: '#b7f5a3' },
      { key: 'other', label: '기타 (주관식)', color: '#d8d4c8' },
    ];

    const SB_W = 12.2, SB_H = 6.0, SB_CY = 4.45;
    const sPostMat = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.95 });
    const SB_TOP = SB_CY + (SB_H + 0.7) / 2;
    for (const px of [-(SB_W / 2 + 0.62), SB_W / 2 + 0.62]) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.32, SB_TOP + 0.15, 10), sPostMat);
      post.position.set(px, (SB_TOP + 0.15) / 2, -0.16);
      post.castShadow = true; post.receiveShadow = true;
      sBoardGrp.add(post);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.3, 8, 6), matSnowFlat);
      cap.position.set(px, SB_TOP + 0.15, -0.16);
      cap.scale.y = 0.5;
      sBoardGrp.add(cap);
    }
    const sSlab = new THREE.Mesh(new THREE.BoxGeometry(SB_W + 0.7, SB_H + 0.7, 0.34), sPostMat);
    sSlab.position.set(0, SB_CY, 0);
    sSlab.castShadow = true; sSlab.receiveShadow = true;
    sBoardGrp.add(sSlab);
    const sSnowTop = new THREE.Mesh(new THREE.BoxGeometry(SB_W + 0.9, 0.16, 0.5), matSnowFlat);
    sSnowTop.position.set(0, SB_CY + (SB_H + 0.7) / 2, 0.02);
    sBoardGrp.add(sSnowTop);

    const scv = document.createElement('canvas');
    /* 2026-12-17 경량화 — 머리색 투표판과 같은 방식으로 1536×768 (2048×1024 좌표 그대로) */
    const SONG_TEX_W = 1536, SONG_TEX_H = 768;
    const SONG_TEX_K = SONG_TEX_W / 2048;
    scv.width = SONG_TEX_W; scv.height = SONG_TEX_H;
    const sctx = scv.getContext('2d');
    const sTex = new THREE.CanvasTexture(scv);
    sTex.colorSpace = THREE.SRGBColorSpace;
    sTex.anisotropy = 4;

    function sRoundRect(c, x, y, w, h, r) {
      c.beginPath();
      c.moveTo(x + r, y);
      c.arcTo(x + w, y, x + w, y + h, r);
      c.arcTo(x + w, y + h, x, y + h, r);
      c.arcTo(x, y + h, x, y, r);
      c.arcTo(x, y, x + w, y, r);
      c.closePath();
    }

    function drawSongBoard(counts) {
      const c = sctx;
      c.setTransform(SONG_TEX_K, 0, 0, SONG_TEX_K, 0, 0);
      c.fillStyle = '#684225'; c.fillRect(0, 0, 2048, 1024);
      c.fillStyle = '#7d5330'; c.fillRect(26, 26, 1996, 972);
      c.strokeStyle = '#3f2614'; c.lineWidth = 10; c.strokeRect(26, 26, 1996, 972);
      c.strokeStyle = 'rgba(255,226,180,0.35)'; c.lineWidth = 3; c.strokeRect(44, 44, 1960, 936);

      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillStyle = '#ffe9c2';
      c.font = 'bold 78px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
      c.fillText('🎵 한음이 최애곡 투표', 1024, 106);
      c.font = '32px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
      c.fillStyle = '#f0d3a8';
      c.fillText('1인당 1회 투표 가능  ·  가까이서 10초 하이라이트 미리듣고 골라 주세요!', 1024, 174);

      const totalVotes = SONG_OPTS.reduce((a, op) => a + (counts && counts[op.key] ? counts[op.key] : 0), 0);
      const cols = 3, rows = 3;
      const gx0 = 64, gy0 = 222, gw = 1920, gh = 732;
      const gapX = 28, gapY = 24;
      const cellW = (gw - gapX * (cols - 1)) / cols;
      const cellH = (gh - gapY * (rows - 1)) / rows;

      SONG_OPTS.forEach((op, i) => {
        const col = i % cols, row = Math.floor(i / cols);
        const x = gx0 + col * (cellW + gapX);
        const y = gy0 + row * (cellH + gapY);
        const n = counts && counts[op.key] ? counts[op.key] : 0;
        const pct = totalVotes ? Math.round((n / totalVotes) * 100) : 0;

        c.fillStyle = 'rgba(42,24,12,0.56)';
        sRoundRect(c, x, y, cellW, cellH, 22);
        c.fill();
        c.strokeStyle = 'rgba(255,220,168,0.28)';
        c.lineWidth = 3;
        c.stroke();

        // 음표 색상 원
        c.beginPath(); c.arc(x + 48, y + 66, 26, 0, Math.PI * 2);
        c.fillStyle = op.color; c.fill();
        c.lineWidth = 4; c.strokeStyle = '#3f2614'; c.stroke();
        c.fillStyle = '#2b180c';
        c.font = 'bold 26px sans-serif';
        c.textAlign = 'center';
        c.fillText('♪', x + 48, y + 68);

        // 곡명
        c.fillStyle = '#fff6e2';
        c.textAlign = 'left';
        let fs = 44;
        c.font = `bold ${fs}px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif`;
        while (fs > 28 && c.measureText(op.label).width > cellW - 110) {
          fs -= 2;
          c.font = `bold ${fs}px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif`;
        }
        c.fillText(op.label, x + 92, y + 68);

        // 득표수 + %
        c.fillStyle = '#ffd98a';
        c.font = 'bold 36px Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
        c.fillText(`${n}표 (${pct}%)`, x + 32, y + 142);

        // 게이지 바
        const bx = x + 32, by = y + 182, bw = cellW - 64, bh = 22;
        c.fillStyle = 'rgba(255,255,255,0.12)';
        sRoundRect(c, bx, by, bw, bh, 11);
        c.fill();
        if (pct > 0) {
          c.fillStyle = op.color;
          sRoundRect(c, bx, by, Math.max(22, bw * (pct / 100)), bh, 11);
          c.fill();
        }
      });
      sTex.needsUpdate = true;
    }
    drawSongBoard({});

    const sFace = new THREE.Mesh(
      new THREE.PlaneGeometry(SB_W, SB_H),
      new THREE.MeshBasicMaterial({ map: sTex })
    );
    sFace.position.set(0, SB_CY, 0.185);
    sBoardGrp.add(sFace);

    const sBoardRef = {
      group: sBoardGrp,
      pos: new THREE.Vector3(SVX, svy, SVZ),
      yaw: sYaw,
      options: SONG_OPTS,
      counts: {},
      render(counts) {
        this.counts = counts || {};
        drawSongBoard(this.counts);
      },
    };
    Object.defineProperty(sBoardRef, 'visible', {
      get() { return sBoardGrp.visible; },
      set(v) { sBoardGrp.visible = !!v; },
      enumerable: true,
      configurable: true,
    });
    world.songVoteBoard = sBoardRef;
    try {
      if (document.fonts) {
        document.fonts.load('bold 78px Jua').then(() => sBoardRef.render(sBoardRef.counts)).catch(() => {});
        document.fonts.ready.then(() => sBoardRef.render(sBoardRef.counts)).catch(() => {});
      }
    } catch (err) {}
    sBoardGrp.userData.songVoteBoard = true;
    world.colliders.push({ type: 'box', x: SVX, z: SVZ, hw: SB_W / 2 + 0.7, hd: 0.45, rot: sYaw });
  }

  /* ---------------------------------- 장한음 TV 전광판 (-2, 44) — MP4 직접 재생
     2026-12-11 윤승 님 지시: 유튜브 iframe 창 대신 진짜 3D 전광판 화면에 MP4 를
     THREE.VideoTexture 로 입혀 광장 안에서 그대로 재생한다(폴라로이드 사진에도 찍힌다).
     옵션 opts.tvChannels([{ n, title, sub, src, poster }]) 를 받는다(예전 이름 billboard·tiktok 호환).
     · 화면은 처음엔 채널 카드(캔버스), 재생이 시작되면 main.js 가 VideoTexture 로 갈아 끼운다
     · 기둥 양옆에 ◀ ▶ 화살표 판을 세워 둔다 — main.js 가 클릭·채널 전환을 맡는다
     (전광판을 다시 감출 때는 main.js 의 buildWorld 호출에서 tvChannels 를 빼면 된다) */
  const TKX = -2, TKZ = 44;                     // 전광판 중심 — 관람용 소파도 이 기준으로 놓는다
  const TK_YAW = Math.atan2(0 - TKX, -4 - TKZ); // 광장 중심(0, -4) 쪽을 정면으로 바라본다
  const BILLBOARD_LIST = opts.tvChannels || opts.billboard || opts.tiktok;
  if (Array.isArray(BILLBOARD_LIST) && BILLBOARD_LIST.length) {
    const TK_LIST = BILLBOARD_LIST;
    const TX = TKX, TZ = TKZ;   // 투표판(20,53) 옆 · 모닥불(10,35) 뒤쪽 평지
    const ty = groundHeight(TX, TZ);
    const tkGrp = new THREE.Group();
    tkGrp.position.set(TX, ty, TZ);
    const tkYaw = TK_YAW;
    tkGrp.rotation.y = tkYaw;
    scene.add(tkGrp);

    const FONT = 'Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
    const SW = 1536, SH = 864;
    const SCREEN_W = 13.6, SCREEN_H = 7.65, SCREEN_CY = 5.75;   // 16:9 — 조금 더 크고 높게 (2026-12-13)

    function roundRect(c, x, y, w, h, r) {
      c.beginPath();
      c.moveTo(x + r, y);
      c.arcTo(x + w, y, x + w, y + h, r);
      c.arcTo(x + w, y + h, x, y + h, r);
      c.arcTo(x, y + h, x, y, r);
      c.arcTo(x, y, x + w, y, r);
      c.closePath();
    }
    /* 칸 너비에 맞춰 글자를 줄인다 */
    function fitFont(c, text, maxW, weight, size, min = 16) {
      let s = size;
      do {
        c.font = `${weight} ${s}px ${FONT}`;
        if (c.measureText(text).width <= maxW) break;
        s -= 2;
      } while (s > min);
      return s;
    }

    /* --------- LED 판 바탕 (헤더·꼬리말·점 격자는 한 번만 그리고 매번 복사한다) */
    const baseCv = makeCanvas(SW, SH);
    const bctx = baseCv.getContext('2d');
    function buildBase() {
      const c = bctx;
      c.clearRect(0, 0, SW, SH);
      const bg = c.createLinearGradient(0, 0, 0, SH);
      bg.addColorStop(0, '#0a1730');
      bg.addColorStop(0.55, '#0b1b38');
      bg.addColorStop(1, '#050e20');
      c.fillStyle = bg;
      c.fillRect(0, 0, SW, SH);
      /* 스카이블루 LED 안쪽 테두리 */
      c.strokeStyle = 'rgba(96,214,255,.78)'; c.lineWidth = 9;
      c.strokeRect(14, 14, SW - 28, SH - 28);
      c.strokeStyle = 'rgba(52,132,220,.42)'; c.lineWidth = 2;
      c.strokeRect(32, 32, SW - 64, SH - 64);

      /* 헤더 — 채널 · ON AIR · HANEUM TV */
      c.textBaseline = 'middle';
      c.textAlign = 'left';
      c.fillStyle = '#7fe3ff';
      fitFont(c, 'HANEUM TV', 640, 700, 54);
      c.fillText('HANEUM TV', 62, 94);
      const handleW = c.measureText('HANEUM TV').width;
      c.font = `700 30px ${FONT}`;
      c.fillStyle = '#ff2f4a';
      roundRect(c, 62 + handleW + 22, 70, 136, 46, 23);
      c.fill();
      c.fillStyle = '#fff';
      c.fillText('ON AIR', 62 + handleW + 44, 94);
      c.textAlign = 'right';
      c.fillStyle = '#ff5a6e';
      c.font = `700 46px ${FONT}`;
      c.fillText('LIVE ▶', SW - 64, 94);
      c.fillStyle = 'rgba(96,214,255,.38)';
      c.fillRect(62, 140, SW - 124, 3);

      /* 꼬리말 */
      c.textAlign = 'center';
      c.fillStyle = '#9fd8ff';
      fitFont(c, `화면 왼쪽·오른쪽을 누르면 채널 전환 · 채널 ${TK_LIST.length}개`, SW - 200, 400, 34);
      c.fillText(`화면 왼쪽·오른쪽을 누르면 채널 전환 · 채널 ${TK_LIST.length}개`, SW / 2, SH - 46);

      /* LED 점 격자 */
      c.fillStyle = 'rgba(140,225,255,.10)';
      for (let y = 10; y < SH; y += 12) {
        for (let x = 10; x < SW; x += 12) {
          c.beginPath(); c.arc(x, y, 1.7, 0, Math.PI * 2); c.fill();
        }
      }
    }

    /* --------- 채널 포스터 (assets/tv_ch0N_poster.jpg) — 대기 화면 카드에 쓴다
       2026-12-11 로딩 최적화: 처음에는 지금 채널 것만 받고, 나머지 8장은
       채널을 넘길 때·목록 창을 열 때 받는다(광장 첫 화면에서 9장을 한꺼번에 받지 않게) */
    const posterImgs = new Array(TK_LIST.length).fill(null);
    function posterImgFor(i) {
      const k = Math.max(0, Math.min(TK_LIST.length - 1, Number(i) || 0));
      if (posterImgs[k]) return posterImgs[k];
      const ch = TK_LIST[k];
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => { try { if (lastIdle === k) drawIdle(k); } catch (err) {} };
      img.onerror = () => {};
      img.src = (ch && ch.poster) || '';
      posterImgs[k] = img;
      return img;
    }
    function warmTvPosters() {
      for (let k = 0; k < TK_LIST.length; k++) posterImgFor(k);
    }

    /* --------- 대기 화면 (아직 영상이 올라오기 전 / 재생이 멈춘 채 처음 열었을 때)
       지금 채널의 포스터를 크게 깔고 [▶ ] 와 채널 이름을 얹는다. */
    const scrCv = makeCanvas(SW, SH);
    const sctx = scrCv.getContext('2d');
    const scrTex = tex(scrCv);
    scrTex.anisotropy = 8;
    let lastIdle = 0;                   // 지금 카드로 그려 둔 채널 번호

    function drawIdle(i) {
      lastIdle = Math.max(0, Number(i) || 0);
      const ch = TK_LIST[lastIdle] || TK_LIST[0];
      const c = sctx;
      c.clearRect(0, 0, SW, SH);
      c.drawImage(baseCv, 0, 0);

      const padX = 62, padY = 168;
      const cardW = SW - padX * 2, cardH = SH - padY - 100;
      const cx = padX, cy = padY;
      const img = posterImgFor(lastIdle);

      /* 카드 바탕 */
      const g = c.createLinearGradient(cx, cy, cx + cardW, cy + cardH);
      g.addColorStop(0, '#173a6e'); g.addColorStop(1, '#0b1b38');
      roundRect(c, cx, cy, cardW, cardH, 26);
      c.fillStyle = g; c.fill();

      /* 포스터 — 비율 유지 · 가운데 크롭 */
      if (img && img.complete && img.naturalWidth > 0) {
        c.save();
        roundRect(c, cx, cy, cardW, cardH, 26);
        c.clip();
        const iw = img.naturalWidth, ih = img.naturalHeight;
        const sc = Math.max(cardW / iw, cardH / ih);
        const dw = iw * sc, dh = ih * sc;
        c.drawImage(img, cx + (cardW - dw) / 2, cy + (cardH - dh) / 2, dw, dh);
        c.restore();
      }

      /* 아래쪽을 어둡게 — 채널 이름 가독성 */
      c.save();
      roundRect(c, cx, cy, cardW, cardH, 26);
      c.clip();
      const sh = c.createLinearGradient(cx, cy + cardH * 0.45, cx, cy + cardH);
      sh.addColorStop(0, 'rgba(4,10,22,0)');
      sh.addColorStop(1, 'rgba(4,10,22,.86)');
      c.fillStyle = sh;
      c.fillRect(cx, cy + cardH * 0.45, cardW, cardH * 0.55);
      c.restore();

      /* 테두리 */
      roundRect(c, cx, cy, cardW, cardH, 26);
      c.lineWidth = 6;
      c.strokeStyle = 'rgba(160,225,255,.5)';
      c.stroke();

      /* ▶ 재생 배지 — 가운데 */
      const pr = 74, px = cx + cardW / 2, py = cy + cardH * 0.44;
      c.beginPath(); c.arc(px, py, pr, 0, Math.PI * 2);
      c.fillStyle = 'rgba(6,14,28,.55)';
      c.fill();
      c.lineWidth = 5; c.strokeStyle = 'rgba(255,224,102,.9)'; c.stroke();
      c.beginPath();
      c.moveTo(px - 18, py - 30);
      c.lineTo(px + 32, py);
      c.lineTo(px - 18, py + 30);
      c.closePath();
      c.fillStyle = '#ffe066';
      c.fill();

      /* 채널 이름 */
      c.textAlign = 'left'; c.textBaseline = 'middle';
      const numTxt = `CH ${String((ch && ch.n) || lastIdle + 1).padStart(2, '0')}`;
      c.font = `700 34px ${FONT}`;
      const nw = c.measureText(numTxt).width;
      roundRect(c, cx + 26, cy + cardH - 92, nw + 30, 54, 14);
      c.fillStyle = '#ffe066';
      c.fill();
      c.fillStyle = '#0b1730';
      c.fillText(numTxt, cx + 41, cy + cardH - 64);

      fitFont(c, String((ch && ch.title) || ''), cardW - 60 - nw - 40, 700, 40, 20);
      c.fillStyle = '#ffffff';
      c.fillText(String((ch && ch.title) || ''), cx + 26 + nw + 40, cy + cardH - 64);
      if (ch && ch.sub) {
        c.font = `400 26px ${FONT}`;
        c.fillStyle = '#9fd8ff';
        c.fillText(String(ch.sub), cx + 26, cy + cardH - 24);
      }
      scrTex.needsUpdate = true;
    }

    /* --------- 틀 · 테두리 · 발광 */
    const bezel = new THREE.Mesh(
      new THREE.BoxGeometry(SCREEN_W + 0.9, SCREEN_H + 0.9, 0.44),
      new THREE.MeshStandardMaterial({ color: 0x132444, roughness: 0.5, metalness: 0.4, emissive: 0x0a1d3a, emissiveIntensity: 1.0 })
    );
    bezel.position.set(0, SCREEN_CY, 0);
    bezel.castShadow = true; bezel.receiveShadow = true;
    tkGrp.add(bezel);

    const ledMat = new THREE.MeshBasicMaterial({ color: 0x67d8ff });
    const barT = 0.14;
    const ledBars = [
      [SCREEN_W + 0.24, barT, 0, SCREEN_CY + SCREEN_H / 2 + 0.16],
      [SCREEN_W + 0.24, barT, 0, SCREEN_CY - SCREEN_H / 2 - 0.16],
      [barT, SCREEN_H + 0.24, -(SCREEN_W / 2 + 0.16), SCREEN_CY],
      [barT, SCREEN_H + 0.24, SCREEN_W / 2 + 0.16, SCREEN_CY],
    ];
    ledBars.forEach(([w, h, x, y]) => {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.06), ledMat);
      bar.position.set(x, y, 0.23);
      tkGrp.add(bar);
    });

    const glowMat = new THREE.MeshBasicMaterial({
      map: glowTex, color: 0x4fb8ff, transparent: true, opacity: 0.26,
      blending: THREE.AdditiveBlending, depthWrite: false, fog: false,
    });
    const halo = new THREE.Mesh(new THREE.PlaneGeometry(SCREEN_W + 4.4, SCREEN_H + 4.4), glowMat);
    halo.position.set(0, SCREEN_CY, -0.34);
    tkGrp.add(halo);

    /* 화면 — 처음엔 채널 카드 캔버스, 재생이 시작되면 VideoTexture 로 갈아 끼운다 */
    buildBase();
    /* toneMapped:false — 영상이 ACES 톤매핑(exposure 1.15)에 함께 걸리면 밝은 무대가 하얗게 날아간다.
       2026-12-23 윤승 님 — "영상화질 최댜한 좋게 원본이랑 최대한 색감똑같게": color 0xffffff · fog:false 로 원본 색 그대로. */
    const screenMat = new THREE.MeshBasicMaterial({ map: scrTex, color: 0xffffff, toneMapped: false, fog: false });
    /* am20 — 윤승 님 "이거 비율이 블러로 맞출 수 없는 거야, 양쪽?": 비-16:9 영상(4:3 elv 14편 등)을
       '가운데 contain(원본 비율 유지·선명) + 양쪽은 같은 영상 cover·가우시안 블러·살짝 어둡게'로 그린다.
       영상 파일 재인코딩 없이 GPU 셰이더(map_fragment 교체)로 처리 — 비율이 16:9 와 3% 안이면 예전처럼 그대로 직결.
       색 공간: map_fragment 가 하던 VideoTexture sRGB 디코드(DECODE_VIDEO_TEXTURE)를 tvSample() 안에서 그대로 해 준다. */
    const tkScreenAspect = SCREEN_W / SCREEN_H;
    const tkFit = {
      tvFitOn: { value: 0 },        // 1 = contain + 블러 사이드, 0 = 그대로 꽉 채우기
      tvVideoAspect: { value: tkScreenAspect },
      tvScreenAspect: { value: tkScreenAspect },
    };
    screenMat.onBeforeCompile = (shader) => {
      shader.uniforms.tvFitOn = tkFit.tvFitOn;
      shader.uniforms.tvVideoAspect = tkFit.tvVideoAspect;
      shader.uniforms.tvScreenAspect = tkFit.tvScreenAspect;
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <map_pars_fragment>', `#include <map_pars_fragment>
uniform float tvFitOn;
uniform float tvVideoAspect;
uniform float tvScreenAspect;
vec4 tvSample( vec2 uv ) {
	vec4 c = texture2D( map, clamp( uv, vec2( 0.0 ), vec2( 1.0 ) ) );
	#ifdef DECODE_VIDEO_TEXTURE
		c = vec4( mix( pow( c.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), c.rgb * 0.0773993808, vec3( lessThanEqual( c.rgb, vec3( 0.04045 ) ) ) ), c.w );
	#endif
	return c;
}
vec3 tvBlur( vec2 uv ) {
	vec3 c = tvSample( uv ).rgb * 0.121;
	c += tvSample( uv + vec2( 0.010, 0.0 ) ).rgb * 0.0856;
	c += tvSample( uv - vec2( 0.010, 0.0 ) ).rgb * 0.0856;
	c += tvSample( uv + vec2( 0.0, 0.010 ) ).rgb * 0.0856;
	c += tvSample( uv - vec2( 0.0, 0.010 ) ).rgb * 0.0856;
	c += tvSample( uv + vec2( 0.0071, 0.0071 ) ).rgb * 0.0856;
	c += tvSample( uv - vec2( 0.0071, 0.0071 ) ).rgb * 0.0856;
	c += tvSample( uv + vec2( 0.0071, -0.0071 ) ).rgb * 0.0856;
	c += tvSample( uv - vec2( 0.0071, -0.0071 ) ).rgb * 0.0856;
	c += tvSample( uv + vec2( 0.020, 0.0 ) ).rgb * 0.0301;
	c += tvSample( uv - vec2( 0.020, 0.0 ) ).rgb * 0.0301;
	c += tvSample( uv + vec2( 0.0, 0.020 ) ).rgb * 0.0301;
	c += tvSample( uv - vec2( 0.0, 0.020 ) ).rgb * 0.0301;
	c += tvSample( uv + vec2( 0.0165, 0.0165 ) ).rgb * 0.0184;
	c += tvSample( uv - vec2( 0.0165, 0.0165 ) ).rgb * 0.0184;
	c += tvSample( uv + vec2( 0.0165, -0.0165 ) ).rgb * 0.0184;
	c += tvSample( uv - vec2( 0.0165, -0.0165 ) ).rgb * 0.0184;
	return c;
}`)
        .replace('#include <map_fragment>', `#ifdef USE_MAP
	vec4 sampledDiffuseColor;
	if ( tvFitOn > 0.5 ) {
		float fa = max( 0.05, tvVideoAspect ), sa = max( 0.05, tvScreenAspect );
		vec2 uv = vMapUv;
		vec2 bgUv;
		float fgMask;
		vec3 fg;
		if ( fa < sa ) {
			/* 4:3·세로 — 좌우에 블러 배경, 가운데는 높이를 꽉 채운 원본 */
			bgUv = vec2( uv.x, 0.5 + ( uv.y - 0.5 ) * ( fa / sa ) );
			float f = fa / sa;
			float c0 = 0.5 - f * 0.5;
			fgMask = smoothstep( c0 - 0.0016, c0 + 0.0016, uv.x ) * ( 1.0 - smoothstep( 1.0 - c0 - 0.0016, 1.0 - c0 + 0.0016, uv.x ) );
			fg = tvSample( vec2( ( uv.x - c0 ) / f, uv.y ) ).rgb;
		} else {
			/* 16:9 보다 넓은 영상 — 위아래 블러 배경, 가운데는 너비를 꽉 채운 원본 */
			bgUv = vec2( 0.5 + ( uv.x - 0.5 ) * ( sa / fa ), uv.y );
			float f = sa / fa;
			float c0 = 0.5 - f * 0.5;
			fgMask = smoothstep( c0 - 0.0016, c0 + 0.0016, uv.y ) * ( 1.0 - smoothstep( 1.0 - c0 - 0.0016, 1.0 - c0 + 0.0016, uv.y ) );
			fg = tvSample( vec2( uv.x, ( uv.y - c0 ) / f ) ).rgb;
		}
		vec3 bg = tvBlur( bgUv ) * 0.42;
		sampledDiffuseColor = vec4( mix( bg, fg, fgMask ), 1.0 );
	} else {
		sampledDiffuseColor = tvSample( vMapUv );
	}
	diffuseColor *= sampledDiffuseColor;
#endif`);
    };
    screenMat.customProgramCacheKey = () => 'tk-screen-fit-v1';
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(SCREEN_W, SCREEN_H), screenMat);
    screen.position.set(0, SCREEN_CY, 0.235);
    screen.receiveShadow = false;
    screen.castShadow = false;
    screen.userData.isTvScreen = true;
    tkGrp.add(screen);

    /* 설원에 비치는 화면 빛 */
    const spill = new THREE.Mesh(
      new THREE.PlaneGeometry(SCREEN_W + 3.0, 7.4),
      new THREE.MeshBasicMaterial({ map: glowTex, color: 0x2f8fe0, transparent: true, opacity: 0.2, blending: THREE.AdditiveBlending, depthWrite: false })
    );
    spill.rotation.x = -Math.PI / 2;
    spill.position.set(0, 0.06, 4.0);
    tkGrp.add(spill);

    /* --------- 기둥은 화면 좌우 바깥에 세운다 (화면을 절대 가리지 않게) */
    const postMat = new THREE.MeshStandardMaterial({ color: 0x22314f, roughness: 0.58, metalness: 0.45 });
    const TOP_EDGE = SCREEN_CY + SCREEN_H / 2;
    const POST_TOP = TOP_EDGE + 0.85, POST_X = SCREEN_W / 2 + 1.15;
    for (const px of [-POST_X, POST_X]) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.32, POST_TOP, 12), postMat);
      post.position.set(px, POST_TOP / 2, -0.24);
      post.castShadow = true; post.receiveShadow = true;
      tkGrp.add(post);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.32, 10, 8), matSnowFlat);
      cap.position.set(px, POST_TOP, -0.24);
      cap.scale.y = 0.5;
      tkGrp.add(cap);
      /* 눈더미 받침 */
      const foot = new THREE.Mesh(new THREE.SphereGeometry(0.78, 12, 8), matSnowFlat);
      foot.position.set(px, 0.06, -0.18);
      foot.scale.set(1.15, 0.34, 1.15);
      foot.receiveShadow = true;
      tkGrp.add(foot);
    }
    const beam = new THREE.Mesh(new THREE.BoxGeometry(POST_X * 2, 0.3, 0.34), postMat);
    beam.position.set(0, TOP_EDGE + 0.60, -0.16);
    beam.castShadow = true;
    tkGrp.add(beam);
    const snowTop = new THREE.Mesh(new THREE.BoxGeometry(SCREEN_W + 1.1, 0.14, 0.52), matSnowFlat);
    snowTop.position.set(0, SCREEN_CY + (SCREEN_H + 0.9) / 2 + 0.05, 0.0);
    tkGrp.add(snowTop);

    /* --------- 상단 노란 간판 HANEUM TV ON AIR */
    const signCv = makeCanvas(1280, 220);
    const gctx = signCv.getContext('2d');
    let signTexLive = null;                 // 간판 텍스처 (다시 그리면 needsUpdate)
    /* 간판 오른쪽에 지금 채널(CH 01)을 작게 — 군중에 가려지지 않게 */
    function drawSign(ch) {
      const c = gctx;
      c.clearRect(0, 0, 1280, 220);
      roundRect(c, 10, 10, 1260, 200, 30);
      c.fillStyle = '#0a1430';
      c.fill();
      c.lineWidth = 9;
      c.strokeStyle = '#ffe066';
      c.stroke();
      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillStyle = '#ffe066';
      c.shadowColor = 'rgba(255,208,56,.9)';
      c.shadowBlur = 30;
      fitFont(c, 'HANEUM TV ON AIR', 880, 700, 92, 40);
      c.fillText('HANEUM TV ON AIR', 560, 112);
      c.shadowBlur = 0;
      if (ch) {
        const label = `CH ${String(ch.n).padStart(2, '0')}`;
        c.font = `700 44px ${FONT}`;
        const lw = c.measureText(label).width + 40;
        roundRect(c, 1270 - 60 - lw, 70, lw, 80, 20);
        c.fillStyle = '#ffe066';
        c.fill();
        c.fillStyle = '#0b1730';
        c.fillText(label, 1270 - 60 - lw / 2, 112);
      }
      if (signTexLive) signTexLive.needsUpdate = true;
    }
    const signTex = tex(signCv);
    signTexLive = signTex;
    drawSign(TK_LIST[0]);
    const SIGN_Y = TOP_EDGE + 1.45;
    const signBody = new THREE.Mesh(
      new THREE.BoxGeometry(7.9, 1.36, 0.16),
      new THREE.MeshStandardMaterial({ color: 0x0b1730, roughness: 0.55, metalness: 0.35, emissive: 0x1a2b50, emissiveIntensity: 0.8 })
    );
    signBody.position.set(0, SIGN_Y, 0.02);
    signBody.castShadow = true;
    tkGrp.add(signBody);
    const signFace = new THREE.Mesh(
      new THREE.PlaneGeometry(7.9, 1.36),
      new THREE.MeshBasicMaterial({ map: signTex, transparent: true })
    );
    signFace.position.set(0, SIGN_Y, 0.11);
    tkGrp.add(signFace);
    /* ON AIR 빨간 램프 */
    const bulbMat = new THREE.MeshBasicMaterial({ color: 0xff4d5e });
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 8), bulbMat);
    bulb.position.set(-4.32, SIGN_Y, 0.2);
    tkGrp.add(bulb);

    const tkRef = {
      group: tkGrp,
      pos: new THREE.Vector3(TX, ty, TZ),
      yaw: tkYaw,
      playlist: TK_LIST,
      active: 0,
      pinActive: false,
      _swap: 0,
      screenTex: scrTex,
      screenMesh: screen,    // main.js가 '전광판 화면을 눌렀는지' 판별할 때 쓴다
      screenMaterial: screenMat,   // am38 — 다락방 가로형 TV 가 같은 소재(같은 채널·영상 상태)를 공유한다
      screenFit: tkFit,
      drawScreen: drawIdle,
      arrows: null,
      ledMat,
      glowMat,
      bulbMat,
      videoOn: false,        // 지금 화면에 영상이 올라가 있는지 (main.js 가 관리)
      /* MP4 프레임(VideoTexture)을 전광판 화면에 입힌다 — videoAspect(w/h)가 16:9 와 3% 넘게 다르면
         contain + 블러 사이드 피팅(am20). 비율 인자가 없으면 예전처럼 그대로 입힌다. */
      setVideoTexture(texture, ch, videoAspect) {
        if (!texture) return;
        const va = (Number(videoAspect) > 0.05) ? Number(videoAspect) : tkScreenAspect;
        tkFit.tvVideoAspect.value = va;
        tkFit.tvFitOn.value = (Math.abs(va / tkScreenAspect - 1) > 0.03) ? 1 : 0;
        screenMat.map = texture;
        screenMat.toneMapped = false;            // 영상은 톤매핑 없이 원본 색·명암 그대로
        screenMat.fog = false;
        screenMat.color.setHex(0xffffff);        // 2026-12-23 — 어두운 필터 제거: 원본 색감 그대로
        screenMat.needsUpdate = true;
        tkRef.videoOn = true;
        if (ch) { tkRef.active = Math.max(0, (Number(ch.n) || 1) - 1); drawSign(ch); }
      },
      /* 영상이 없을 때(대기·정지) 채널 카드로 되돌린다 */
      useIdleScreen(i) {
        tkFit.tvFitOn.value = 0;
        screenMat.map = scrTex;
        screenMat.toneMapped = true;             // 채널 카드(캔버스)는 지금까지 보던 밝기 그대로
        screenMat.color.setHex(0xffffff);
        screenMat.needsUpdate = true;
        tkRef.videoOn = false;
        drawIdle(i == null ? tkRef.active : i);
      },
      setChannelPlate(ch) { drawSign(ch); },
      /* am20 — 전광판 피팅 상태(검증용): fitOn=1 이면 4:3 등 비-16:9 영상을 블러 사이드로 피팅 중 */
      videoFit: () => ({ fitOn: tkFit.tvFitOn.value === 1, videoAspect: +tkFit.tvVideoAspect.value.toFixed(4), screenAspect: +tkScreenAspect.toFixed(4) }),
      warmPosters: warmTvPosters,
      posterFor: posterImgFor,
    };

    /* --------- 화면 → 채널 카드 매핑
       대기 화면에서는 화면 어디를 눌러도 그 채널 카드를 고른 것으로 본다.
       (재생 중에는 main.js 가 '재생/일시정지'로 처리한다) */
    tkRef.tileRects = [{ i: 0, left: 0, top: 0, right: SW, bottom: SH, u0: 0, u1: 1, v0: 0, v1: 1 }];
    tkRef.tileAtUV = (u, v) => {
      if (typeof u !== 'number' || typeof v !== 'number' || !isFinite(u) || !isFinite(v)) return -1;
      if (u < 0 || u > 1 || v < 0 || v > 1) return -1;
      return tkRef.active || 0;
    };
    /* 화면 한가운데의 월드 좌표 — 검증·테스트에서 화면 좌표를 계산할 때 */
    tkRef.tileCenterWorld = () => tkGrp.localToWorld(new THREE.Vector3(0, SCREEN_CY, 0.235));
    /* 화면(영상이 그려지는 판)의 네 꼭짓점 — 좌상·우상·우하·좌하 순서의 월드 좌표.
       main.js가 카메라로 투영해 화살표·소리 버튼을 전광판 양옆에 붙인다. */
    tkRef.screenQuadWorld = () => {
      const hw = SCREEN_W / 2, hh = SCREEN_H / 2;
      return [
        [-hw, SCREEN_CY + hh], [hw, SCREEN_CY + hh],
        [hw, SCREEN_CY - hh], [-hw, SCREEN_CY - hh],
      ].map(([x, y]) => tkGrp.localToWorld(new THREE.Vector3(x, y, 0.235)));
    };
    tkRef.screenWorldSize = { w: SCREEN_W, h: SCREEN_H, cy: SCREEN_CY };
    /* 화살표 판의 월드 좌표 — DOM 버튼 위치 검증용 */
    tkRef.arrowWorld = (dir) => tkGrp.localToWorld(new THREE.Vector3(dir < 0 ? -POST_X : POST_X, SCREEN_CY, 0.1));
    world.tiktokBoard = tkRef;
    world.colliders.push({ type: 'box', x: TX, z: TZ, hw: SCREEN_W / 2 + 0.85, hd: 0.55, rot: tkYaw });

    /* am38 — 🏠 2층 다락방 쉼터의 가로형 TV 1대 — 벽걸이가 아닌 '독립형 TV 스탠드 가구'.
       메인 광장 전광판과 '같은 소재(screenMat)·같은 텍스처(scrTex)·같은 피팅(tkFit)'을 그대로 공유한다 →
       채널·영상·플레이리스트·재생 상태가 언제나 메인 전광판과 100% 동일하고, 추가 디코더/메모리도 없다. */
    if (world.atticRoom && world.atticTvMount) {
      try {
        const M = world.atticTvMount;
        const attic = world.atticRoom;
        /* ---- 스탠드 가구: 바닥 받침 + 낮은 수납장 + 두 기둥 + 상단 가로대 ---- */
        const stand = new THREE.Group(); stand.position.set(M.x, 0, M.z); stand.name = 'atticTvStand';
        const mDarkWood = new THREE.MeshStandardMaterial({ color: 0x3b2a1e, roughness: 0.78 });
        const mWood = new THREE.MeshStandardMaterial({ color: 0x7a5333, roughness: 0.7 });
        const mWoodLight = new THREE.MeshStandardMaterial({ color: 0xa5744a, roughness: 0.72 });
        const mGoldT = new THREE.MeshStandardMaterial({ color: 0xe3be58, roughness: 0.34, metalness: 0.6 });
        const base = new THREE.Mesh(new THREE.BoxGeometry(7.3, 0.14, 1.95), mDarkWood); base.position.set(0, 0.07, 0); stand.add(base);
        const cab = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.56, 1.28), mWood); cab.position.set(0, 0.42, 0.12); stand.add(cab);
        const cabTop = new THREE.Mesh(new THREE.BoxGeometry(7.05, 0.09, 1.46), mWoodLight); cabTop.position.set(0, 0.745, 0.12); stand.add(cabTop);
        for (const sx of [-1.72, 1.72]) {
          const panel = new THREE.Mesh(new THREE.BoxGeometry(2.9, 0.46, 0.05), new THREE.MeshStandardMaterial({ color: 0x6a462a, roughness: 0.72 }));
          panel.position.set(sx, 0.43, 0.78); stand.add(panel);
          const knob = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 8), mGoldT); knob.position.set(sx + (sx < 0 ? 1.1 : -1.1), 0.43, 0.83); stand.add(knob);
        }
        const shelfIn = new THREE.Mesh(new THREE.BoxGeometry(2.7, 0.36, 0.04), new THREE.MeshBasicMaterial({ color: 0x1d140c })); shelfIn.position.set(0, 0.43, 0.79); stand.add(shelfIn);
        const boxOnShelf = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.2, 0.3), new THREE.MeshStandardMaterial({ color: 0xd9c39a, roughness: 0.85 })); boxOnShelf.position.set(0.1, 0.35, 0.48); stand.add(boxOnShelf);
        /* 두 기둥 + 가로대 (TV를 스탠드에 고정) */
        for (const sx of [-3.12, 3.12]) {
          const post = new THREE.Mesh(new THREE.BoxGeometry(0.2, 3.0, 0.24), mDarkWood); post.position.set(sx, 0.79 + 1.5, -0.12); stand.add(post);
          const cap = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), mGoldT); cap.position.set(sx, 3.85, -0.12); stand.add(cap);
        }
        const cross = new THREE.Mesh(new THREE.BoxGeometry(6.45, 0.16, 0.26), mDarkWood); cross.position.set(0, 3.78, -0.12); stand.add(cross);
        /* TV 본체(베젤·금테) — 화면 높이 M.y */
        const bezel = new THREE.Mesh(new THREE.BoxGeometry(M.w + 0.6, M.h + 0.6, 0.26), new THREE.MeshStandardMaterial({ color: 0x141b2b, roughness: 0.5, metalness: 0.35 })); bezel.position.set(0, M.y, -0.18); stand.add(bezel);
        const trim = new THREE.Mesh(new THREE.BoxGeometry(M.w + 0.34, M.h + 0.34, 0.28), mGoldT); trim.position.set(0, M.y, -0.16); stand.add(trim);
        attic.add(stand);

        /* ---- 화면 + LED 테두리 (메인 전광판과 같은 재질 공유) ---- */
        const tvGrp = new THREE.Group();
        tvGrp.position.set(M.x, M.y, M.z + 0.06);
        tvGrp.name = 'atticTv';
        const tvScreen = new THREE.Mesh(new THREE.PlaneGeometry(M.w, M.h), screenMat);
        tvScreen.position.z = 0.06;
        tvScreen.receiveShadow = false; tvScreen.castShadow = false;
        tvScreen.userData.isAtticTv = true;
        tvGrp.add(tvScreen);
        const ledMat = new THREE.MeshBasicMaterial({ color: 0x5fc8ff });
        const barT = 0.07;
        const bars = [
          [M.w + 0.12, barT, 0, M.h / 2 + 0.09], [M.w + 0.12, barT, 0, -M.h / 2 - 0.09],
          [barT, M.h + 0.12, -(M.w / 2 + 0.09), 0], [barT, M.h + 0.12, M.w / 2 + 0.09, 0],
        ];
        bars.forEach(([bw, bh, bx, by]) => {
          const bar = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, 0.05), ledMat);
          bar.position.set(bx, by, 0.085); tvGrp.add(bar);
        });
        attic.add(tvGrp);
        world.atticTv = {
          group: tvGrp, standGroup: stand, mesh: tvScreen, width: M.w, height: M.h,
          center: new THREE.Vector3(M.x, M.y, M.z + 0.06), stand: true,
          sharesMainMaterial: screenMat === world.tiktokBoard.screenMaterial, ledMat,
        };
      } catch (e) { world.atticTv = null; }
    }

    /* Jua 폰트가 늦게 도착하면 글자가 기본 폰트로 굳는다 — 준비되면 다시 그린다 */
    const redrawAll = () => {
      try { buildBase(); drawSign(TK_LIST[tkRef.active] || TK_LIST[0]); if (!tkRef.videoOn) drawIdle(tkRef.active); } catch (err) {}
    };
    redrawAll();
    try {
      if (document.fonts) {
        document.fonts.load('700 54px Jua').then(redrawAll).catch(() => {});
        document.fonts.ready.then(redrawAll).catch(() => {});
      }
    } catch (err) {}
  }

  /* ============================================================ 🧧 am93 — 2027 새해 소원 빌기: 금빛 복주머니 거치대
     윤승 님 (2027-01-01): "뭔가 새해 소원 비는 것도 광장이 있었으면 좋겠어. 뭔가 복주머니 같은 것도 있고.
     제일 많이 보이는 전광판 쪽으로 해 놓을까? 썰, 전광판 오른쪽." · "나무가 너무 많나? 근데 참여하는 사람이
     한 30명쯤 안 될 것 같아서, 너무 크진 않았으면 좋겠어."
     · 자리: 광장 전광판(-2, 44)의 오른쪽(관람자 기준 = 판 로컬 +x) 빈 설원 — 오른쪽 기둥(-9.95, 43.9) 바로 오른쪽
       살짝 앞. 전광판 로컬 (9.95, 1.15) → 월드 (-11.89, 42.44). 뒤쪽 전나무(-14.27, 46.72)와 4m 이상 떨어짐.
     · 크기: 가로 3.06m · 높이 2.15m(전광판 9.6m 보다 훨씬 아담) · 금빛 기둥 2개 + 3단 가로 봉
       (위 12 · 가운데 10 · 아래 8 = 최대 30개 복주머니). 복주머니는 main.js가 world.wishRack.setWishes([{id,color}])로 건다.
     · 빈 자리엔 작은 금빛 고리만 — 0개일 때도 깔끔. 오른쪽 옆에 '2027 새해 소원' 팻말 · 왼쪽 기둥에 미니 초롱불 1개
     · 위에 3D 라벨 '🧧 새해 소원 빌기' (스프라이트) */
  {
    const WR_LX = 9.95, WR_LZ = 1.15;                       // 전광판 로컬 좌표: +x = 관람자 오른쪽 · +z = 판 앞쪽
    const WR_CS = Math.cos(TK_YAW), WR_SN = Math.sin(TK_YAW);
    const WR_X = TKX + WR_LX * WR_CS + WR_LZ * WR_SN;
    const WR_Z = TKZ - WR_LX * WR_SN + WR_LZ * WR_CS;
    const WR_Y = groundHeight(WR_X, WR_Z);
    const wrGrp = new THREE.Group();
    wrGrp.position.set(WR_X, WR_Y, WR_Z);
    wrGrp.rotation.y = TK_YAW;
    wrGrp.name = 'wishRack';
    scene.add(wrGrp);

    const mWrGold = new THREE.MeshStandardMaterial({ color: 0xf2c45c, roughness: 0.32, metalness: 0.66, emissive: 0x3a2a07, emissiveIntensity: 0.34 });
    const mWrGoldDeep = new THREE.MeshStandardMaterial({ color: 0xc8963a, roughness: 0.42, metalness: 0.6, emissive: 0x2a1c04, emissiveIntensity: 0.24 });
    const mWrLacquer = new THREE.MeshStandardMaterial({ color: 0x641c26, roughness: 0.5, metalness: 0.15, emissive: 0x1c0508, emissiveIntensity: 0.3 });
    const mWrLacquerDark = new THREE.MeshStandardMaterial({ color: 0x40131a, roughness: 0.62, metalness: 0.1 });

    /* ---- 받침대(붉은 옻칠 + 금테 + 눈) ---- */
    const wrBase = new THREE.Mesh(new THREE.BoxGeometry(3.06, 0.12, 0.52), mWrLacquer);
    wrBase.position.set(0, 0.06, 0); wrBase.castShadow = true; wrBase.receiveShadow = true; wrGrp.add(wrBase);
    const wrSnowBase = new THREE.Mesh(new THREE.BoxGeometry(3.14, 0.05, 0.60), matSnowFlat);
    wrSnowBase.position.set(0, 0.145, 0); wrSnowBase.receiveShadow = true; wrGrp.add(wrSnowBase);
    for (const zz of [-0.265, 0.265]) {
      const trim = new THREE.Mesh(new THREE.BoxGeometry(3.08, 0.032, 0.028), mWrGold);
      trim.position.set(0, 0.124, zz); wrGrp.add(trim);
    }
    for (const sx of [-1.42, 1.42]) for (const sz of [-0.2, 0.2]) {
      const foot = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 8), mWrGoldDeep);
      foot.position.set(sx, 0.06, sz); wrGrp.add(foot);
    }

    /* ---- 양쪽 금빛 기둥 + 꼭지 ---- */
    const WR_POST_X = 1.34, WR_POST_TOP = 1.94;
    for (const sx of [-WR_POST_X, WR_POST_X]) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.056, WR_POST_TOP - 0.12, 14), mWrGold);
      post.position.set(sx, 0.12 + (WR_POST_TOP - 0.12) / 2, 0); post.castShadow = true; wrGrp.add(post);
      const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.088, 0.07, 14), mWrGoldDeep);
      collar.position.set(sx, 0.205, 0); wrGrp.add(collar);
      const collar2 = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.05, 14), mWrGoldDeep);
      collar2.position.set(sx, WR_POST_TOP - 0.05, 0); wrGrp.add(collar2);
      const fin = new THREE.Mesh(new THREE.SphereGeometry(0.086, 14, 10), mWrGold);
      fin.position.set(sx, WR_POST_TOP + 0.065, 0); wrGrp.add(fin);
      const fin2 = new THREE.Mesh(new THREE.ConeGeometry(0.036, 0.1, 10), mWrGoldDeep);
      fin2.position.set(sx, WR_POST_TOP + 0.19, 0); wrGrp.add(fin2);
    }

    /* ---- 3단 가로 봉 (위 12 · 가운데 10 · 아래 8 = 30칸) ---- */
    const WR_ROWS = [
      { y: 1.80, n: 12, span: 2.56 },   // 위 — 12개가 서로 살짝 맞닿는 촘촘한 한 줄
      { y: 1.31, n: 10, span: 2.40 },
      { y: 0.82, n: 8, span: 2.24 },
    ];
    for (const row of WR_ROWS) {
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 2.74, 12), mWrGold);
      bar.rotation.z = Math.PI / 2; bar.position.set(0, row.y, 0); bar.castShadow = true; wrGrp.add(bar);
      for (const sx of [-1.36, 1.36]) {
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.052, 10, 8), mWrGoldDeep);
        cap.position.set(sx, row.y, 0); wrGrp.add(cap);
      }
    }
    /* 칸 순서 — 각 줄 가운데에서 바깥으로 채운다 (소원이 적어도 가운데가 풍성해 보이게) */
    const wrSlots = [];
    for (let ri = 0; ri < WR_ROWS.length; ri++) {
      const row = WR_ROWS[ri], n = row.n, c = (n - 1) / 2;
      const cols = [];
      for (let k = 0; k < n; k++) cols.push(k);
      cols.sort((a, b) => (Math.abs(a - c) - Math.abs(b - c)) || (a - b));
      for (const col of cols) wrSlots.push({ x: (col - c) * (row.span / (n - 1)), y: row.y, row: ri, col });
    }

    /* ---- 복주머니 (칸마다 미리 만들어 두고 setWishes 가 켠다) ---- */
    const wrColMats = {
      red: new THREE.MeshStandardMaterial({ color: 0xd4343c, roughness: 0.48, metalness: 0.05, emissive: 0x3a0508, emissiveIntensity: 0.4 }),
      gold: new THREE.MeshStandardMaterial({ color: 0xf0b23e, roughness: 0.4, metalness: 0.25, emissive: 0x4a2e04, emissiveIntensity: 0.42 }),
      pink: new THREE.MeshStandardMaterial({ color: 0xf58fbb, roughness: 0.48, metalness: 0.05, emissive: 0x3c1226, emissiveIntensity: 0.36 }),
      lavender: new THREE.MeshStandardMaterial({ color: 0xb59cf0, roughness: 0.48, metalness: 0.05, emissive: 0x241a40, emissiveIntensity: 0.36 }),
    };
    const wrRingGeo = new THREE.TorusGeometry(0.03, 0.007, 6, 12);
    const wrStringGeo = new THREE.CylinderGeometry(0.006, 0.006, 0.10, 6);
    const wrBandGeo = new THREE.CylinderGeometry(0.038, 0.05, 0.05, 12);
    const wrBodyGeo = new THREE.SphereGeometry(0.115, 14, 12); wrBodyGeo.scale(1, 1.05, 0.86);
    const wrTasselGeo = new THREE.CylinderGeometry(0.012, 0.03, 0.11, 8);
    const wrPouches = [];
    for (let i = 0; i < wrSlots.length; i++) {
      const sl = wrSlots[i];
      const sg = new THREE.Group(); sg.position.set(sl.x, sl.y, 0); wrGrp.add(sg);
      const ring = new THREE.Mesh(wrRingGeo, mWrGoldDeep); ring.position.y = -0.03; sg.add(ring);
      const pg = new THREE.Group(); pg.position.y = -0.06; pg.visible = false; sg.add(pg);
      const str = new THREE.Mesh(wrStringGeo, mWrGoldDeep); str.position.y = -0.05; pg.add(str);
      const band = new THREE.Mesh(wrBandGeo, mWrGold); band.position.y = -0.125; pg.add(band);
      const body = new THREE.Mesh(wrBodyGeo, wrColMats.red); body.position.y = -0.26; body.castShadow = true; pg.add(body);
      const tassel = new THREE.Mesh(wrTasselGeo, mWrGold); tassel.position.y = -0.425; pg.add(tassel);
      wrPouches.push({ sg, pg, body, ph: (i * 0.77) % 6.283, pop: 0, on: false, color: 'red', wishId: '' });
    }

    /* ---- 오른쪽 옆 '2027 새해 소원' 팻말 ---- */
    function wrRR(c, x, y, w, h, r) {
      c.beginPath(); c.moveTo(x + r, y);
      c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
      c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath();
    }
    const wsCv = makeCanvas(512, 240), wsCtx = wsCv.getContext('2d');
    const wsTex = tex(wsCv);
    function drawWishSign() {
      const c = wsCtx, W = 512, H = 240;
      c.clearRect(0, 0, W, H);
      const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#82202d'); g.addColorStop(1, '#5b141f');
      wrRR(c, 6, 6, W - 12, H - 12, 30); c.fillStyle = g; c.fill();
      c.lineWidth = 8; c.strokeStyle = '#f6c65c'; c.stroke();
      wrRR(c, 22, 22, W - 44, H - 44, 18); c.lineWidth = 2; c.strokeStyle = 'rgba(255,228,166,.6)'; c.stroke();
      c.textAlign = 'center'; c.textBaseline = 'middle';
      const F = 'Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
      c.font = '700 92px ' + F; c.fillStyle = '#ffd978';
      c.fillText('2027', W / 2, 84);
      c.font = '700 76px ' + F; c.fillStyle = '#fff3d6';
      c.fillText('새해 소원', W / 2, 172);
      wsTex.needsUpdate = true;
    }
    drawWishSign();
    const WR_SIGN_X = 2.04;
    const wspPost = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.62, 0.07), mWrLacquerDark);
    wspPost.position.set(WR_SIGN_X, 0.46, 0.08); wspPost.castShadow = true; wrGrp.add(wspPost);
    const wspBoard = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.48, 0.06), mWrLacquer);
    wspBoard.position.set(WR_SIGN_X, 0.93, 0.08); wspBoard.castShadow = true; wrGrp.add(wspBoard);
    const wspFace = new THREE.Mesh(new THREE.PlaneGeometry(0.96, 0.45), new THREE.MeshBasicMaterial({ map: wsTex, transparent: true }));
    wspFace.position.set(WR_SIGN_X, 0.93, 0.115); wrGrp.add(wspFace);
    const wspSnow = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.05, 0.12), matSnowFlat);
    wspSnow.position.set(WR_SIGN_X, 1.195, 0.08); wrGrp.add(wspSnow);

    /* ---- 왼쪽 기둥에 매단 미니 초롱불 1개 ---- */
    const wrArm = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.40, 8), mWrGoldDeep);
    wrArm.rotation.z = Math.PI / 2; wrArm.position.set(-1.54, 1.86, 0); wrGrp.add(wrArm);
    const wrHook = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.10, 6), mWrGoldDeep);
    wrHook.position.set(-1.72, 1.80, 0); wrGrp.add(wrHook);
    const mWrLantern = new THREE.MeshStandardMaterial({ color: 0xe0412f, roughness: 0.45, emissive: 0xff5a2a, emissiveIntensity: 1.3 });
    const wrLantTop = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.086, 0.04, 12), mWrGold);
    wrLantTop.position.set(-1.72, 1.72, 0); wrGrp.add(wrLantTop);
    const wrLantBody = new THREE.Mesh(new THREE.CylinderGeometry(0.094, 0.094, 0.19, 14), mWrLantern);
    wrLantBody.position.set(-1.72, 1.605, 0); wrGrp.add(wrLantBody);
    const wrLantBot = new THREE.Mesh(new THREE.CylinderGeometry(0.078, 0.062, 0.035, 12), mWrGold);
    wrLantBot.position.set(-1.72, 1.492, 0); wrGrp.add(wrLantBot);
    const wrLantTassel = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.02, 0.09, 8), mWrGoldDeep);
    wrLantTassel.position.set(-1.72, 1.43, 0); wrGrp.add(wrLantTassel);
    const wrGlowMat = new THREE.SpriteMaterial({ map: glowTex, color: 0xffa24a, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false });
    const wrLantGlow = new THREE.Sprite(wrGlowMat);
    wrLantGlow.position.set(-1.72, 1.605, 0.02); wrLantGlow.scale.set(1.05, 1.05, 1); wrGrp.add(wrLantGlow);

    /* ---- 위 3D 라벨 '🧧 새해 소원 빌기' ---- */
    const wlCv = makeCanvas(768, 172), wlCtx = wlCv.getContext('2d');
    const wlTex = tex(wlCv);
    function drawWishLabel() {
      const c = wlCtx, W = 768, H = 172;
      c.clearRect(0, 0, W, H);
      wrRR(c, 8, 10, W - 16, H - 20, 72); c.fillStyle = 'rgba(46,12,20,.84)'; c.fill();
      c.lineWidth = 7; c.strokeStyle = 'rgba(255,214,120,.92)'; c.stroke();
      c.textAlign = 'center'; c.textBaseline = 'middle';
      const F = 'Jua, Gaegu, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
      c.font = '700 64px ' + F;
      c.fillStyle = '#ffeab4';
      c.fillText('🧧 새해 소원 빌기', W / 2, H / 2 + 4);
      wlTex.needsUpdate = true;
    }
    drawWishLabel();
    const wlSp = new THREE.Sprite(new THREE.SpriteMaterial({ map: wlTex, transparent: true, depthWrite: false, fog: false }));
    wlSp.position.set(0, 2.55, 0); wlSp.scale.set(3.0, 0.67, 1); wrGrp.add(wlSp);
    try {
      if (document.fonts) {
        document.fonts.load('700 92px Jua').then(() => { try { drawWishSign(); drawWishLabel(); } catch (e) {} }).catch(() => {});
        document.fonts.ready.then(() => { try { drawWishSign(); drawWishLabel(); } catch (e) {} }).catch(() => {});
      }
    } catch (e) {}

    /* ---- am95 — 윤승 님 IMG_7364 "이 근처 누르면 소원뜨게해줘 다음빌드에서":
       거치대 전체(기둥·3단 봉·빈 공간·걸린 복주머니) + 위 3D 라벨 '🧧 새해 소원 빌기' + 오른쪽 '2027 새해 소원' 팻말 + 바로 앞 바닥까지
       한 덩어리로 덮는 보이지 않는 넉넉한 투명 히트박스 (raycast 전용 · 화면에는 그리지 않음).
       · 로컬 x: 왼쪽 초롱불(-1.72) 바깥 -2.30 ~ 팻말 오른끝(+2.04+0.5) 바깥 +2.72 (전광판 화면 오른끝 6.8 보다 0.85m 이상 떨어짐)
       · y: 바닥 0 ~ 라벨 꼭대기(2.55+0.335) 위 3.22 · z: 뒤 -0.62 ~ 앞 +0.86 (깊이 1.48m) */
    const WR_HIT = { x0: -2.30, x1: 2.72, y0: 0.0, y1: 3.22, z0: -0.62, z1: 0.86 };
    const wrHitMat = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, colorWrite: false });
    const wrHit = new THREE.Mesh(new THREE.BoxGeometry(WR_HIT.x1 - WR_HIT.x0, WR_HIT.y1 - WR_HIT.y0, WR_HIT.z1 - WR_HIT.z0), wrHitMat);
    wrHit.name = 'wishHitbox';
    wrHit.position.set((WR_HIT.x0 + WR_HIT.x1) / 2, (WR_HIT.y0 + WR_HIT.y1) / 2, (WR_HIT.z0 + WR_HIT.z1) / 2);
    wrHit.renderOrder = -1;
    wrHit.userData.wishHitbox = true;
    wrGrp.add(wrHit);

    /* 월드 좌표 계산 도우미 (충돌·검증용) */
    const wrWorld = (lx, lz) => new THREE.Vector3(WR_X + lx * WR_CS + lz * WR_SN, WR_Y, WR_Z - lx * WR_SN + lz * WR_CS);
    const wrSignW = wrWorld(WR_SIGN_X, 0.08);
    const wrLantW = wrWorld(-1.72, 0);

    const wrRef = {
      group: wrGrp, name: 'wishRack',
      pos: new THREE.Vector3(WR_X, WR_Y, WR_Z),
      interact: new THREE.Vector3(WR_X, WR_Y + 1.35, WR_Z),
      width: 3.06, height: 2.15, max: wrSlots.length,
      rows: WR_ROWS.map((r) => r.n),
      slots: wrSlots.map((sl) => ({ x: +sl.x.toFixed(3), y: sl.y, row: sl.row, col: sl.col })),
      colors: ['red', 'gold', 'pink', 'lavender'],
      label: '🧧 새해 소원 빌기', signText: '2027 새해 소원',
      hitbox: wrHit, hitboxLocal: { x0: WR_HIT.x0, x1: WR_HIT.x1, y0: WR_HIT.y0, y1: WR_HIT.y1, z0: WR_HIT.z0, z1: WR_HIT.z1 },
      labelSprite: wlSp,
      plaquePos: new THREE.Vector3(wrSignW.x, WR_Y, wrSignW.z),
      lanternPos: new THREE.Vector3(wrLantW.x, WR_Y, wrLantW.z),
      _pouches: wrPouches, _glowMat: wrGlowMat, _lanternMat: mWrLantern, _count: 0,
      setWishes(list) {
        const arr = Array.isArray(list) ? list.slice(0, wrSlots.length) : [];
        wrRef._count = arr.length;
        for (let i = 0; i < wrPouches.length; i++) {
          const p = wrPouches[i], w = arr[i];
          if (w) {
            const col = wrColMats[w.color] ? w.color : 'red';
            p.color = col; p.wishId = String(w.id == null ? '' : w.id);
            if (p.body.material !== wrColMats[col]) p.body.material = wrColMats[col];
            p.pg.visible = true;
            if (!p.on) { p.on = true; p.pop = 1; }
          } else {
            p.on = false; p.pop = 0; p.pg.visible = false; p.wishId = ''; p.pg.scale.setScalar(1);
          }
        }
        return wrRef._count;
      },
      state() {
        const vis = wrPouches.filter((p) => p.pg.visible);
        return {
          count: wrRef._count, visible: vis.length, max: wrSlots.length,
          rows: WR_ROWS.map((r) => r.n), colors: vis.map((p) => p.color), ids: vis.map((p) => p.wishId),
          pos: [+WR_X.toFixed(2), +WR_Y.toFixed(3), +WR_Z.toFixed(2)], yaw: +TK_YAW.toFixed(4),
          width: 3.06, height: 2.15, labelY: 2.55, label: '🧧 새해 소원 빌기', signText: '2027 새해 소원',
          plaque: [+wrSignW.x.toFixed(2), +wrSignW.z.toFixed(2)], lantern: [+wrLantW.x.toFixed(2), +wrLantW.z.toFixed(2)],
          slotXs: wrSlots.map((sl) => +sl.x.toFixed(3)), slotYs: wrSlots.map((sl) => sl.y),
          rings: wrPouches.length,
          hitbox: { local: { x0: WR_HIT.x0, x1: WR_HIT.x1, y0: WR_HIT.y0, y1: WR_HIT.y1, z0: WR_HIT.z0, z1: WR_HIT.z1 }, name: wrHit.name, inGroup: wrHit.parent === wrGrp, visible: wrHit.visible, opacity: wrHitMat.opacity, transparent: wrHitMat.transparent, depthWrite: wrHitMat.depthWrite }, 
        };
      },
    };
    world.wishRack = wrRef;
    world.colliders.push({ type: 'box', x: WR_X, z: WR_Z, hw: 1.56, hd: 0.34, rot: TK_YAW });
    world.colliders.push({ type: 'circle', x: wrSignW.x, z: wrSignW.z, r: 0.3 });
  }

  /* ============================================================ 🧧 am101 #7 — 새해 소원 나무 2곳 추가 (투표함 왼쪽 · 케이크 계단 왼쪽)
     기존 광장 거치대(world.wishRack) · 오두막 1층 나무(world.cabinWishTree)와 함께 총 4곳 —
     main.js wishApplyRack 이 네 곳 모두에 '같은 소원 목록(개수·색·id)'을 건다. */
  world.wishTreeVoteLeft = null; world.wishTreeCakeLeft = null;
  try {
    /* ① 투표함(양면 투표판 20,53) 왼쪽 — 판 정면(모닥불 쪽)에서 바라볼 때 왼쪽 = 판 로컬 -x */
    const VX = 20, VZ = 53;
    const vyaw = Math.atan2(CAMP_FIRE_X - VX, CAMP_FIRE_Z - VZ);
    const vcs = Math.cos(vyaw), vsn = Math.sin(vyaw);
    const vlx = -8.4, vlz = 1.6;
    const vx = VX + vlx * vcs + vlz * vsn, vz = VZ - vlx * vsn + vlz * vcs;
    const vy2 = groundHeight(vx, vz);
    world.wishTreeVoteLeft = world._makeWishTree({ name: 'wishTreeVoteLeft', x: vx, y: vy2, z: vz, rotY: vyaw, scale: 1.5, hitName: 'wishTreeVoteLeftHitbox' });
    world.colliders.push({ type: 'circle', x: vx, z: vz, r: 0.72 });
    world.wishTreeVoteLeft.meta = { tag: 'voteLeft', x: +vx.toFixed(2), z: +vz.toFixed(2) };
  } catch (e) { world.wishTreeVoteLeft = null; }
  try {
    /* ② 케이크 계단 왼쪽 — 계단을 올라가며 케이크를 바라볼 때 왼쪽 (계단 바깥 끝 옆) */
    const CAKE_X = 64, CAKE_Z = -37;
    const STAIR_ANG2 = Math.atan2(-CAKE_X, -CAKE_Z) + 0.51;
    const ux = Math.sin(STAIR_ANG2), uz = Math.cos(STAIR_ANG2);          // 계단이 뻗는 방향 (케이크 → 바깥)
    const ox = CAKE_X + ux * 19.4, oz = CAKE_Z + uz * 19.4;             // 바깥(아래) 계단 끝 옆
    const Fx = -ux, Fz = -uz;                                           // 올라가는 방향
    const Lx = Fz, Lz = -Fx;                                            // 그 방향의 왼쪽
    /* ⛄ am102 #19 — 윤승 님 "나무 흰색으로 그리소 좀더 안쪽으로": 계단에 겹치던 자리에서 화살표(왼쪽 · 케이크 앞 안쪽 눈밭)로 이동
       · 옆(왼쪽) 4.8 → 8.8m · 계단 바깥 끝 19.4 → 18.6 (조금 안쪽) → HANEUM_WT_TREE_CAKELEFT 로 한 곳에서 조정 */
    const CL_SIDE = 4.9, CL_ALONG = 15.2;   // 🧧 am103 #11 — 윤승 님 "좀 더 케이크쪽으로 당겨줘": 계단 왼쪽(4.9m)·케이크 쪽으로 당김(18.6→15.2)
    const ox2 = CAKE_X + ux * CL_ALONG, oz2 = CAKE_Z + uz * CL_ALONG;
    const cx = ox2 + Lx * CL_SIDE, cz = oz2 + Lz * CL_SIDE;
    const cy2 = groundHeight(cx, cz);
    world.wishTreeCakeLeft = world._makeWishTree({ name: 'wishTreeCakeLeft', x: cx, y: cy2, z: cz, rotY: STAIR_ANG2, scale: 1.5, hitName: 'wishTreeCakeLeftHitbox', white: true });
    world.colliders.push({ type: 'circle', x: cx, z: cz, r: 0.72 });
    world.wishTreeCakeLeft.meta = { tag: 'cakeLeft', x: +cx.toFixed(2), z: +cz.toFixed(2) };
  } catch (e) { world.wishTreeCakeLeft = null; }

  /* ---------------------- 전광판 앞 관람용 긴 소파 3줄 · 35좌석
     (1열 2026-12-10 / 2열 2026-12-11 / 3열 2026-12-11 윤승 님 지시 "소파 뒤로 더 놓아줘"
      → 2026-12-11 "[#81288] 전광판 소파 길게 이어서 여러개로" — 줄마다 길게 이어진 소파 하나로
      → 2026-12-11 "소파 조금만 더 길게" — 1열 9인 · 2열 12인 · 3열 14인으로 한 칸 반씩 더 늘렸다)
     전광판 화면(-2, 44)을 바라보는 완만한 호 3줄(1열 9인 · 2열 12인 · 3열 14인). 모닥불(13,32)
     통나무 의자(반경 5.8m)와 투표판(20,53)·광장 동선을 비켜 앉힌다. 자리마다 world.sofaSeats 에
     좌석 좌표·방향을 남겨 두고 main.js 가 앉기·일어서기·다른 밤비 동기화를 맡는다. */
  {
    const RX = Math.cos(TK_YAW), RZ = -Math.sin(TK_YAW);   // 전광판 로컬 +x (판의 오른쪽)
    const NX = Math.sin(TK_YAW), NZ = Math.cos(TK_YAW);    // 전광판 정면 방향
    /* 부채꼴 배치 — deg 는 판 오른쪽(+)~왼쪽(-) 각도, d 는 판에서의 거리(m)
       2026-12-11 "[#81288] 전광판 소파 길게 이어서 여러개로" 윤승 님 지시 —
       짧은 3인용 소파를 띄엄띄엄 두지 않고, 줄마다 '양 끝에만 팔걸이가 있는 긴 소파 한 줄'로 바꿨다.
       1열 9인 · 2열 12인 · 3열 14인. 줄은 전광판을 중심으로 완만한 호를 그려 좌석마다 전광판을
       정면으로 바라보고, 앞뒤 줄 사이는 3.2m 이상 띄워 걸어 다닐 통로를 남긴다.
       d 는 전광판 화면에서 줄 좌석 중심까지의 거리(m), deg 는 판 오른쪽(+)~왼쪽(-) 각도.
       모닥불(13,32) 통나무 의자(반경 5.8m)·투표판(20,53)과 겹치지 않게 오른쪽(동쪽)은 비켜 놓았다. */
    const SOFA_ROWS = [
      { deg: 3.5, d: 7.4, seats: 11, theme: 0 },   // 1열 (앞줄) · 11인
      { deg: 6.0, d: 10.6, seats: 14, theme: 1 },  // 2열 · 14인
      { deg: 6.0, d: 13.8, seats: 16, theme: 2 },  // 3열 · 16인
      { deg: 6.0, d: 17.0, seats: 18, theme: 3 },  // 4열 (뒷줄) · 18인
    ];
    const THEMES = [
      { body: 0x9c3542, cushion: 0xab4350, throw: 0xf1e3ca, leg: 0x4a2c1b },   // 베리 레드
      { body: 0xe3d3b6, cushion: 0xefe3cd, throw: 0xa83a49, leg: 0x5a3a22 },   // 크림
      { body: 0x35604f, cushion: 0x44705e, throw: 0xf1e3ca, leg: 0x3f2a19 },   // 파인 그린
      { body: 0x2b4166, cushion: 0x39527a, throw: 0xf1e3ca, leg: 0x2d2219 },   // 미드나잇 블루
    ];
    const SNOW_D = 0.94;        // 소파 깊이 (로컬 단위 — 그룹 배율 1.15 로 광장 스케일에 맞춤)
    const SOFA_SCALE = 1.15;
    const SEAT_W = 0.85;        // 좌석 간격 (월드 m) — 길게 이어진 소파 위에 촘촘히
    world.sofas = [];
    world.sofaSeats = [];
    SOFA_ROWS.forEach((row, si) => {
      const aC = row.deg * Math.PI / 180;
      /* 줄 중심(월드) — 예전 소파와 같은 공식 */
      const glx = Math.sin(aC) * row.d, glz = Math.cos(aC) * row.d;
      const sx = TKX + RX * glx + NX * glz;
      const sz = TKZ + RZ * glx + NZ * glz;
      const sy = groundHeight(sx, sz);
      const yaw = Math.atan2(TKX - sx, TKZ - sz);          // 줄 중심이 전광판을 바라본다
      const cosY = Math.cos(yaw), sinY = Math.sin(yaw);
      /* 호 위의 한 점(t = 줄 중심 기준 각도, toward = +면 전광판 쪽으로 그만큼) → 월드 좌표 */
      const arcWorld = (t, toward = 0) => {
        const a = aC + t, r = row.d - toward;
        const wx = TKX + RX * (Math.sin(a) * r) + NX * (Math.cos(a) * r);
        const wz = TKZ + RZ * (Math.sin(a) * r) + NZ * (Math.cos(a) * r);
        return [wx, wz];
      };
      /* 줄 그룹 로컬 좌표 (그룹은 1.15 배율) */
      const arcLocal = (t, toward = 0) => {
        const [wx, wz] = arcWorld(t, toward);
        const dx = wx - sx, dz = wz - sz;
        return [(dx * cosY - dz * sinY) / SOFA_SCALE, (dx * sinY + dz * cosY) / SOFA_SCALE];
      };
      const spanRad = (row.seats * SEAT_W) / row.d;        // 줄 전체 호 각도
      const tSeat = (i) => ((i + 0.5) / row.seats - 0.5) * spanRad;
      const th = THEMES[row.theme % THEMES.length];

      const grp = new THREE.Group();
      grp.position.set(sx, sy, sz);
      grp.rotation.y = yaw;
      grp.scale.setScalar(SOFA_SCALE);
      grp.userData.sofaIdx = si;
      scene.add(grp);

      const bodyMat = new THREE.MeshStandardMaterial({ color: th.body, roughness: 0.94 });
      const cushMat = new THREE.MeshStandardMaterial({ color: th.cushion, roughness: 0.98 });
      const legMat = new THREE.MeshStandardMaterial({ color: th.leg, roughness: 0.95 });
      const throwMat = new THREE.MeshStandardMaterial({ color: th.throw, roughness: 1.0 });
      const skirtMat = new THREE.MeshStandardMaterial({ color: new THREE.Color(th.body).multiplyScalar(0.82), roughness: 0.96 });

      const segW = SEAT_W / SOFA_SCALE + 0.07;   // 조각 폭(로컬) — 0.07 겹쳐 이음매를 감춘다
      const legGeo = new THREE.CylinderGeometry(0.065, 0.075, 0.16, 7);
      const cushGeo = new THREE.SphereGeometry(1, 16, 12);
      const seatIdx = [];

      /* 좌석 수만큼 조각을 이어 붙여 '빈틈없는 긴 소파 한 줄'을 만든다 */
      for (let i = 0; i < row.seats; i++) {
        const t = tSeat(i);
        const [lx, lz] = arcLocal(t, 0.06);
        const seg = new THREE.Group();
        seg.position.set(lx, 0, lz);
        seg.rotation.y = t;                       // 호를 따라 조금씩 돌려 붙인다
        grp.add(seg);

        /* 다리 4개 */
        for (const [lx2, lz2] of [[-segW / 2 + 0.12, -0.34], [segW / 2 - 0.12, -0.34], [-segW / 2 + 0.12, 0.34], [segW / 2 - 0.12, 0.34]]) {
          const leg = new THREE.Mesh(legGeo, legMat);
          leg.position.set(lx2, 0.08, lz2);
          leg.castShadow = true;
          seg.add(leg);
        }
        /* 좌판 받침 */
        const skirt = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.30, SNOW_D), skirtMat);
        skirt.position.set(0, 0.30, 0.02);
        skirt.castShadow = true; skirt.receiveShadow = true;
        seg.add(skirt);
        const base = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.10, SNOW_D - 0.08), bodyMat);
        base.position.set(0, 0.46, 0.04);
        base.receiveShadow = true;
        seg.add(base);
        /* 등받이 — 조각마다 겹쳐 줄 전체가 하나로 이어진다 */
        const back = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.56, 0.22), bodyMat);
        back.position.set(0, 0.60, -0.40);
        back.rotation.x = -0.11;
        back.castShadow = true; back.receiveShadow = true;
        seg.add(back);
        /* 등받이 윗 레일 — 가로로 누운 나무 원기둥이라 조각 이음매가 드러나지 않는다 */
        const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, segW + 0.02, 12), legMat);
        rail.rotation.z = Math.PI / 2;
        rail.position.set(0, 0.885, -0.44);
        rail.castShadow = true;
        seg.add(rail);
        /* 등받이 위 눈 */
        const snowBack = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.05, 0.22), matSnowFlat);
        snowBack.position.set(0, 0.985, -0.44);
        snowBack.rotation.x = -0.11;
        seg.add(snowBack);
        /* 발밑 눈더미 — 조각을 이어 붙여 줄 전체가 한 줄의 눈더미가 되게 */
        const mound = new THREE.Mesh(new THREE.BoxGeometry(segW + 0.04, 0.12, SNOW_D * 0.96), matSnowFlat);
        mound.position.set(0, -0.01, 0.05);
        mound.receiveShadow = true;
        seg.add(mound);

        /* 방석·등쿠션 */
        const seatGrp = new THREE.Group();
        seatGrp.position.set(lx, 0, lz);
        seatGrp.rotation.y = t;
        grp.add(seatGrp);
        const cush = new THREE.Mesh(cushGeo, cushMat);
        cush.position.set(0, 0.51, 0.0);
        cush.scale.set(0.335, 0.135, 0.40);
        cush.castShadow = true; cush.receiveShadow = true;
        seatGrp.add(cush);
        const bk = new THREE.Mesh(cushGeo, cushMat);
        bk.position.set(0, 0.70, -0.26);
        bk.scale.set(0.32, 0.20, 0.11);
        bk.rotation.x = -0.13;
        bk.castShadow = true;
        seatGrp.add(bk);
        /* 쿠션 하나는 가끔 기대 둔다 */
        if (i === Math.floor(row.seats / 3) || i === Math.floor(row.seats * 2 / 3)) {
          const pil = new THREE.Mesh(cushGeo, throwMat);
          pil.position.set(0.16, 0.72, -0.14);
          pil.scale.set(0.18, 0.18, 0.12);
          pil.rotation.set(-0.2, 0, 0.15);
          pil.castShadow = true;
          seatGrp.add(pil);
        }

        /* 앉을 자리 — 좌석마다 전광판 화면 중심을 똑바로 바라본다 */
        const [wx, wz] = arcWorld(t, 0.06);
        const wy = groundHeight(wx, wz);
        const seatYaw = Math.atan2(TKX - wx, TKZ - wz);
        seatIdx.push(world.sofaSeats.length);
        world.sofaSeats.push({
          pos: new THREE.Vector3(wx, wy, wz),
          sitY: wy + 0.62 * SOFA_SCALE,     // 앉았을 때 캐릭터 원점 높이 (방석 위)
          yaw: seatYaw,
          sofa: si,
          seat: i,
        });

        /* 몸통 충돌 — 조각마다. 좌판 깊이만큼만 막아 앞뒤로 걸어 다닐 틈을 남긴다 */
        const [cx, cz] = arcWorld(t, 0.06);
        world.colliders.push({ type: 'box', x: cx, z: cz, hw: (segW * SOFA_SCALE) / 2, hd: (SNOW_D / 2 - 0.06) * SOFA_SCALE, rot: yaw + t, clear: 0.45 });
      }

      /* 팔걸이 — 줄 양 끝에만 하나씩 (가운데는 이어져 있다) */
      for (const side of [-1, 1]) {
        const t = side * (spanRad / 2);
        const [lx, lz] = arcLocal(t, 0.02);
        const arm = new THREE.Group();
        arm.position.set(lx, 0, lz);
        arm.rotation.y = t;
        grp.add(arm);
        const armBody = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.46, SNOW_D), bodyMat);
        armBody.position.set(0, 0.58, 0.02);
        armBody.castShadow = true; armBody.receiveShadow = true;
        arm.add(armBody);
        const armCap = new THREE.Mesh(new THREE.SphereGeometry(1, 12, 8), bodyMat);
        armCap.position.set(0, 0.80, 0.02);
        armCap.scale.set(0.13, 0.06, SNOW_D * 0.5);
        armCap.castShadow = true;
        arm.add(armCap);
        const snowArm = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.05, SNOW_D - 0.10), matSnowFlat);
        snowArm.position.set(0, 0.845, 0.02);
        arm.add(snowArm);
        /* 접어 둔 담요 — 한쪽 끝 팔걸이에만 */
        if (side < 0) {
          /* 방석 위에 가지런히 접어 둔 담요 (두 겹) */
          const throwA = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.09, 0.56), throwMat);
          throwA.position.set(0.26, 0.585, 0.02);
          throwA.castShadow = true;
          arm.add(throwA);
          const throwB = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.07, 0.46), throwMat);
          throwB.position.set(0.24, 0.655, 0.02);
          throwB.castShadow = true;
          arm.add(throwB);
        }
      }

      world.sofas.push({ group: grp, pos: new THREE.Vector3(sx, sy, sz), yaw, seats: seatIdx });
    });

    /* 3번째 소파 뒤쪽 관람석 차단봉 (금빛 기둥 + 버건디 벨벳 로프) —
       뒤쪽에 눈사람이 세워져 3열 카메라 시야를 가리는 걸 막는 경계 */
    {
      const BAR_D = 20.1;
      const BAR_DEG = 8.0 * Math.PI / 180;
      const BAR_SPAN = (14 * SEAT_W * 1.04) / BAR_D;
      const POST_CNT = 7;
      const postPts = [];
      for (let i = 0; i < POST_CNT; i++) {
        const t = (i / (POST_CNT - 1) - 0.5) * BAR_SPAN;
        const a = BAR_DEG + t;
        const wx = TKX + RX * (Math.sin(a) * BAR_D) + NX * (Math.cos(a) * BAR_D);
        const wz = TKZ + RZ * (Math.sin(a) * BAR_D) + NZ * (Math.cos(a) * BAR_D);
        postPts.push(new THREE.Vector3(wx, groundHeight(wx, wz), wz));
      }
      const brassMat = new THREE.MeshStandardMaterial({ color: 0xd8b15a, roughness: 0.35, metalness: 0.72 });
      const ropeMat = new THREE.MeshStandardMaterial({ color: 0x8f2234, roughness: 0.85 });
      const barGrp = new THREE.Group();
      scene.add(barGrp);
      const baseGeo = new THREE.CylinderGeometry(0.14, 0.16, 0.05, 14);
      const poleGeo = new THREE.CylinderGeometry(0.032, 0.036, 0.76, 10);
      const finialGeo = new THREE.SphereGeometry(0.055, 12, 10);
      for (const pt of postPts) {
        const post = new THREE.Group();
        post.position.copy(pt);
        const b = new THREE.Mesh(baseGeo, brassMat); b.position.y = 0.025; b.castShadow = true; post.add(b);
        const p = new THREE.Mesh(poleGeo, brassMat); p.position.y = 0.40; p.castShadow = true; post.add(p);
        const f = new THREE.Mesh(finialGeo, brassMat); f.position.y = 0.81; f.castShadow = true; post.add(f);
        barGrp.add(post);
      }
      for (let i = 0; i < postPts.length - 1; i++) {
        const a = postPts[i], b = postPts[i + 1];
        const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
        const curve = new THREE.QuadraticBezierCurve3(
          new THREE.Vector3(a.x, a.y + 0.70, a.z),
          new THREE.Vector3(mid.x, mid.y + 0.52, mid.z),
          new THREE.Vector3(b.x, b.y + 0.70, b.z)
        );
        const rope = new THREE.Mesh(new THREE.TubeGeometry(curve, 12, 0.024, 8, false), ropeMat);
        rope.castShadow = true;
        barGrp.add(rope);
      }
      world.tvNoSnowZone = {
        tkx: TKX, tkz: TKZ, rx: RX, rz: RZ, nx: NX, nz: NZ,
        minD: 1.5, maxD: 21.8, centerAng: BAR_DEG, halfAngle: BAR_SPAN * 0.56,
      };
    }
  }

  /* ================================================================ 12/21 생일 파티
     2026-12-14 윤승 님 — "관리자 모드에서만 광장 한가운데에 초대형 생일 케이크 배치한 게 보이게,
     실제로 ON 하면 오픈 링크에서도 볼 수 있게". 그래서 기본은 hidden, 스위치로만 보인다. */
  /* 2026-12-14 윤승 님 — "일단 지금 크기를 엄청나게 키워 줘. 한 5배 정도?"
   * · 받침 반지름 3.95m × 5 = 반지름 약 20m · 높이 약 31m (지름 40m)짜리 초대형 케이크.
   * · 12/21 에는 원래 콘서트장 자리로 옮길 예정. 지금 자리(15.2, -2.4)는 반지름 4m 짜리라
   *   모닥불·제2의 마을과 딱 붙어 있어서 5배가 안 들어간다 → 광장 큰 트리 뒤 남쪽 빈 눈밭
   *   (8, -24)로 옮겼다. 여기가 광장 안에서 반경 20m 원을 겹침 없이 그릴 수 있는 자리다
   *   (충돌은 받침 바로 바깥까지 — 캐릭터는 케이크에 끼지 않고 둘레로만 다닌다).
   * · CAKE.scale 하나로 등장 팝·충돌 반경·명판 크기가 모두 따라간다. */
  /* 2026-12-14 윤승 님 — "케이크에 잘 안올라가지네 크기를 줄이고 점프한번해서 올라갈수잇게해줘 / 눈사람도 안피묻히게"
     CAKE.scale = 1.15(지름 약 9m)로 줄여 주변 눈사람이 파묻히지 않게 하고,
     각 단 높이도 한 번의 점프(~1.3m)로 1단→2단→3단까지 가뿐히 올라갈 수 있게 맞춘다. */
  /* 2026-12-18 윤승 님(IMG_5642) — "위치는 여기에둘까? 콘서트장이랑 동시에보여도되게"
     케이크를 콘서트장 자리(61,27)에서 스케이트장 너머 북쪽 빈 눈밭(64,-37)으로 옮겼다.
     · 콘서트장 마당(61,27 · 반경 24.2m)과 40m 이상 떨어져 있어 함께 켜도 겹치지 않는다.
     · 가장 가까운 얼음길(SK_EAST)까지 21.6m · 빙판·나무·가로등과도 20m 이상 떨어져 받침(16.85m)과 계단(18.6m)이 걸치지 않는다.
     · 계단은 기존과 같이 광장 중심 쪽(남남서)으로 내려온다(STAIR_ANG 자동 계산). */
  const CAKE = { x: 64, z: -37, scale: 4.2 };
  {
    const gy = groundHeight(CAKE.x, CAKE.z);
    const cake = new THREE.Group();
    cake.position.set(CAKE.x, gy, CAKE.z);
    cake.visible = false;
    cake.name = 'birthdayCake';
    scene.add(cake);

    const matCream = new THREE.MeshStandardMaterial({ color: 0xfff6e8, roughness: 0.82, metalness: 0.02 });
    const matCream2 = new THREE.MeshStandardMaterial({ color: 0xfdeedd, roughness: 0.85 });
    const matPink = new THREE.MeshStandardMaterial({ color: 0x8fd3ff, roughness: 0.78 });
    const matBerry = new THREE.MeshStandardMaterial({ color: 0xd93a4a, roughness: 0.42, metalness: 0.05 });
    const matLeaf = new THREE.MeshStandardMaterial({ color: 0x3f8a58, roughness: 0.7 });
    const matGoldCake = new THREE.MeshStandardMaterial({ color: 0xf1cf87, metalness: 0.92, roughness: 0.24, emissive: 0x7a5410, emissiveIntensity: 0.35 });

    /* 🎁 2026-12-24 pm20 — 흰 케이크 몸체(받침·3단·딸기)는 whiteBody 그룹에 담아 두고,
       크리스마스 기간(isChristmasDate → world.setChristmasMode)에는 world.setXmasCakeMode(true) 로
       이 그룹을 숨기고 같은 자리·같은 반지름의 '레드벨벳 선물상자' xmasGift 그룹을 보여 준다.
       (촛불·불꽃·광원·계단·충돌체는 두 디자인이 그대로 함께 쓴다 — 기존 케이크 코드는 지우지 않는다) */
    const whiteBody = new THREE.Group();
    whiteBody.name = 'cakeWhiteBody';
    cake.add(whiteBody);

    /* 케이크 받침 — 금테 두른 흰 원판 + 짧은 기둥 */
    /* 받침은 케이크 전체 크기에 함께 커진다 — 충돌 반경도 이 받침(3.95×scale) 기준 */
    const board = new THREE.Mesh(new THREE.CylinderGeometry(3.85, 3.95, 0.34, 40), matCream2);
    board.position.y = 0.17;
    whiteBody.add(board);
    const boardRim = new THREE.Mesh(new THREE.TorusGeometry(3.86, 0.075, 10, 60), matGoldCake);
    boardRim.rotation.x = Math.PI / 2;
    boardRim.position.y = 0.34;
    whiteBody.add(boardRim);

    /* 3단 — 아래로 갈수록 넓은 크림 케이크 (단별 높이 차 ~1.0m로 점프 한 번에 쏙 올라갈 수 있는 비율) */
    const tiers = [
      { r: 3.10, h: 1.05, y: 0.34 },
      { r: 2.34, h: 0.95, y: 1.39 },
      { r: 1.58, h: 0.85, y: 2.34 },
    ];
    const tierTops = [];
    tiers.forEach((t, i) => {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(t.r, t.r * 1.012, t.h, 48), i % 2 ? matCream2 : matCream);
      body.position.y = t.y + t.h / 2;
      whiteBody.add(body);
      /* 윗면 크림 */
      const top = new THREE.Mesh(new THREE.CylinderGeometry(t.r * 0.995, t.r * 0.995, 0.1, 48), matCream);
      top.position.y = t.y + t.h;
      whiteBody.add(top);
      tierTops.push({ y: t.y + t.h, r: t.r });
      /* 아래로 흘러내리는 크림 물결 */
      const drip = new THREE.Mesh(new THREE.TorusGeometry(t.r * 0.995, 0.115, 8, 56), matCream);
      drip.rotation.x = Math.PI / 2;
      drip.position.y = t.y + t.h - 0.06;
      whiteBody.add(drip);
      /* 분홍 크림 띠 */
      const band = new THREE.Mesh(new THREE.TorusGeometry(t.r * 0.998, 0.072, 8, 56), matPink);
      band.rotation.x = Math.PI / 2;
      band.position.y = t.y + 0.16;
      whiteBody.add(band);
      /* 금 장식 점 */
      const dots = 9 + i * 2;
      for (let k = 0; k < dots; k++) {
        const a = (k / dots) * Math.PI * 2 + i * 0.3;
        const d = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 6), matGoldCake);
        d.position.set(Math.cos(a) * t.r * 0.995, t.y + t.h * 0.55, Math.sin(a) * t.r * 0.995);
        whiteBody.add(d);
      }
      /* 윗면을 따라 놓인 딸기 — 단 위에 바로 윗단이 덮는 자리(1단 딸기)에는 놓지 않는다.
         2026-12-19 윤승 님(IMG_5695) — 1단 딸기(rr = 3.10×0.72 = 2.232)는 위 2단 몸통(밑동 r≈2.368) 안에
         파묻혀 보이지 않아야 할 자리인데, 원뿔 어깨(반지름 0.135)가 2.232+0.135=2.367 로 2단 벽을 살짝
         뚫고 나와 2단 앞면 촛불 사이에 빨간 점·선(-)으로 비쳤다. */
      const upperTier = tiers[i + 1];
      const coveredR = upperTier ? upperTier.r * 1.012 : 0;   // 위 단 밑동 반지름
      const berries = 8 - i * 2;
      for (let k = 0; k < berries; k++) {
        const a = (k / berries) * Math.PI * 2 + 0.4 + i * 0.5;
        const rr = t.r * 0.72;
        if (coveredR && rr + 0.135 <= coveredR + 0.02) continue;   // 위 단에 덮여 뚫고 나올 자리
        const berry = new THREE.Group();
        const body2 = new THREE.Mesh(new THREE.ConeGeometry(0.135, 0.3, 10), matBerry);
        body2.position.y = 0.13;
        body2.rotation.x = Math.PI;
        berry.add(body2);
        const leaf = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.1, 7), matLeaf);
        leaf.position.y = 0.3;
        berry.add(leaf);
        berry.position.set(Math.cos(a) * rr, t.y + t.h + 0.04, Math.sin(a) * rr);
        whiteBody.add(berry);
      }
    });

    /* 초 — 계단 통로(perp <= 3.15)는 비워 두고 1·2·3단에 배치 */
    const STAIR_ANG_C = Math.atan2(-CAKE.x, -CAKE.z) + 0.51;
    const STAIR_UX_C = Math.sin(STAIR_ANG_C);
    const STAIR_UZ_C = Math.cos(STAIR_ANG_C);
    {
      const flames = [];
      /* 2026-12-18 — 🕯️ 촛불 디자인 교체.
         새벽 채팅 피드백: "파란색 테두리가 너무 필터 같아서 담배 같다" — 흰 기둥 + 파란 띠(필터) 조합을
         버리고, 따뜻한 크림 바탕에 파스텔 사선 줄무늬가 감기는 생일 초로 바꿨다.
         · 초 하나에 메시 1개(기존엔 몸통+파란 띠 2개) — 드로우콜도 72개 줄었다.
         · 불꽃은 전용 텍스처에 심지(갈색 짧은 선)와 밝은 크림 심을 그려 자연스럽게 이어 보이게 했다. */
      const cakeFlameTex = (() => {
        const c = makeCanvas(96, 192), g = c.getContext('2d');
        g.clearRect(0, 0, 96, 192);
        /* 심지 — 아래 가운데 짧은 갈색 선 */
        g.strokeStyle = 'rgba(96,58,30,.96)';
        g.lineWidth = 6; g.lineCap = 'round';
        g.beginPath(); g.moveTo(48, 188); g.lineTo(48, 150); g.stroke();
        /* 바깥 불꽃 — 따뜻한 귤빛 물방울 */
        /* 2026-12-19 윤승 님 "촛불너무가짜같아" — 윤곽선·진한 주황을 걷어내고
           이전(8ea7a8c)의 은은한 자연 불꽃 텍스처 그대로 되돌렸다. */
        const outer = g.createLinearGradient(0, 14, 0, 178);
        outer.addColorStop(0.0, 'rgba(255,160,48,0.0)');
        outer.addColorStop(0.25, 'rgba(255,150,42,0.72)');
        outer.addColorStop(0.62, 'rgba(255,186,72,0.92)');
        outer.addColorStop(1.0, 'rgba(255,214,120,0.96)');
        g.fillStyle = outer;
        g.beginPath();
        g.moveTo(48, 12);
        g.bezierCurveTo(80, 70, 84, 142, 48, 172);
        g.bezierCurveTo(12, 142, 16, 70, 48, 12);
        g.closePath(); g.fill();
        /* 안쪽 심 — 밝은 크림빛 */
        const inner = g.createLinearGradient(0, 70, 0, 168);
        inner.addColorStop(0, 'rgba(255,244,198,0.55)');
        inner.addColorStop(1, 'rgba(255,250,224,0.98)');
        g.fillStyle = inner;
        g.beginPath();
        g.moveTo(48, 74);
        g.bezierCurveTo(64, 108, 66, 148, 48, 164);
        g.bezierCurveTo(30, 148, 32, 108, 48, 74);
        g.closePath(); g.fill();
        return tex(c);
      })();
      /* am47 — 초 사탕 줄무늬 재질을 팔레트 묶음별로 만드는 함수로 빼서
         생일 케이크용(분홍·골드·라일락)과 새해 케이크용(파스텔 블루·실버블루)을 따로 둔다 */
      const makeCandleMats = (palettes) => {
        const mats = [];
        for (const pal of palettes) {
          const c = makeCanvas(128, 128), g = c.getContext('2d');
          g.fillStyle = pal[0]; g.fillRect(0, 0, 128, 128);
          /* 대각선 사탕 줄무늬 — 둘레(가로)로 이어 붙어도 끊기지 않게 넉넉히 넘쳐 그린다 */
          for (let k = -4; k < 5; k++) {
            const x0 = k * 44;
            g.strokeStyle = pal[1]; g.lineWidth = 15;
            g.beginPath(); g.moveTo(x0, 132); g.lineTo(x0 + 132, 0); g.stroke();
            g.strokeStyle = pal[2]; g.lineWidth = 6;
            g.beginPath(); g.moveTo(x0 + 24, 132); g.lineTo(x0 + 156, 0); g.stroke();
          }
          /* 원통 입체감 — 한쪽은 살짝 그늘, 가운데는 밝게 */
          const sh = g.createLinearGradient(0, 0, 128, 0);
          sh.addColorStop(0, 'rgba(92,42,20,.20)');
          sh.addColorStop(0.42, 'rgba(255,255,255,.18)');
          sh.addColorStop(1, 'rgba(78,34,16,.24)');
          g.fillStyle = sh; g.fillRect(0, 0, 128, 128);
          const tx = tex(c);
          tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
          tx.repeat.set(2, 1);
          mats.push(new THREE.MeshStandardMaterial({
            map: tx, color: 0xffffff, roughness: 0.5,
            emissive: 0xffc98a, emissiveIntensity: 0.16,
          }));
        }
        return mats;
      };
      const cakeCandleMats = makeCandleMats([
        ['#fff8ec', '#ffb6cb', '#ffd78a'],   // 크림 + 딸기핑크 + 버터골드
        ['#fff8ec', '#ffcf78', '#ffc0d2'],   // 크림 + 골드 + 핑크
        ['#fff8ec', '#d9c4ff', '#ffd78a'],   // 크림 + 라일락 + 골드
      ]);
      /* 🎂 am47 — 새해(Happy New Year) 케이크용 초: 크림 + 파스텔 블루 + 실버블루 */
      const nyCandleMats = makeCandleMats([
        ['#fffaf0', '#a9d6f4', '#dbeaf7'],
        ['#fffaf0', '#c6def2', '#8fc8f0'],
        ['#fffaf0', '#b7cbe6', '#9ed6f5'],
      ]);
      const candleMeshes = [];
      const cakeCandleGeo = new THREE.CylinderGeometry(0.05, 0.058, 0.5, 12);
      const candleRings = [
        { top: tierTops[0], count: 28, ratio: 0.88 },
        { top: tierTops[1], count: 22, ratio: 0.84 },
        { top: tierTops[2], count: 14, ratio: 0.78 },
        { top: tierTops[2], count: 8, ratio: 0.44 },
      ];
      let cIdx = 0;
      for (const ring of candleRings) {
        const top = ring.top;
        for (let k = 0; k < ring.count; k++) {
          const a = (k / ring.count) * Math.PI * 2 + (ring === candleRings[0] ? 0.15 : 0);
          const rr = top.r * ring.ratio;
          const cx = Math.cos(a) * rr, cz = Math.sin(a) * rr;
          const wx = cx * CAKE.scale, wz = cz * CAKE.scale;
          const alongC = wx * STAIR_UX_C + wz * STAIR_UZ_C;
          const perpC = Math.abs(-wx * STAIR_UZ_C + wz * STAIR_UX_C);
          if (alongC > 0 && perpC <= 3.15) continue;
          const candle = new THREE.Mesh(cakeCandleGeo, cakeCandleMats[cIdx % cakeCandleMats.length]);
          /* 2026-12-18 — 초 밑동을 크림 윗면(두께 0.1 → 윗표면 top.y+0.05) 속에 0.08 더 묻히게 내려
             공중에 뜬 느낌 없이 케이크에 딱 꽂힌 모양으로. (윗면 위로 0.47만 나온다) */
          candle.position.set(cx, top.y + 0.22, cz);
          cake.add(candle);
          candleMeshes.push(candle);
          /* 2026-12-19 윤승 님 "촛불너무가짜같아" — 불꽃 크기·불투명도와
             AdditiveBlending 글로우를 이전(8ea7a8c) 그대로 되돌린다. */
          const fl = new THREE.Sprite(new THREE.SpriteMaterial({
            map: cakeFlameTex, color: 0xffffff, transparent: true, opacity: 0.96,
            blending: THREE.NormalBlending, depthWrite: false,
          }));
          fl.position.set(cx, top.y + 0.62, cz);
          fl.scale.set(0.24, 0.40, 1);
          fl.visible = false;
          cake.add(fl);
          const gw = new THREE.Sprite(new THREE.SpriteMaterial({
            map: glowTex, color: 0xffb45a, transparent: true, opacity: 0.22,
            blending: THREE.AdditiveBlending, depthWrite: false,
          }));
          gw.position.set(cx, top.y + 0.62, cz);
          gw.scale.set(0.68, 0.68, 1);
          gw.visible = false;
          cake.add(gw);
          flames.push({ sprite: fl, glow: gw, ph: cIdx * 1.37 });
          cIdx++;
        }
      }
      const top = tierTops[2];
      /* 촛불이 만드는 따뜻한 빛 — 켜진 초 개수(0~72)에 비례해서 밝아진다.
         2026-12-19 윤승 님 "촛불너무가짜같아 아까보다 밝기만 조금내려줘":
         · 예전엔 사실상 늘 30(lightBase 버그)이라 72개를 켜면 케이크·눈밭이 하얗게 날아갔다.
         · 최대 강도를 CANDLE_LIGHT_MAX 배로 낮춰, 72개 만점·생일 낮 기준 실제 intensity ≈ 10
           (52.9 × brightGain 0.1904 ≈ 10.1, 깜빡임 포함 8~12) 으로 은은하고 자연스럽다.
           밤(생일 파스텔 밤하늘)에는 brightGain ≈ 0.296 이라 15 안팎으로 조금 더 따뜻하다. */
      const CANDLE_LIGHT_MAX = 9;
      const candleLight = new THREE.PointLight(0xffb057, CANDLE_LIGHT_MAX * Math.min(9, CAKE.scale * 1.4), 16 * Math.min(6, CAKE.scale), 2);
      candleLight.userData.baseIntensity = candleLight.intensity;
      candleLight.intensity = 0;
      candleLight.visible = false;
      candleLight.position.set(0, top.y + 1.1, 0);
      cake.add(candleLight);

      /* 꼭대기 금별 토퍼 */
      const topper = new THREE.Group();
      const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 1.15, 6), matGoldCake);
      stick.position.y = 0.58;
      topper.add(stick);
      const starShape = new THREE.Shape();
      for (let i = 0; i < 10; i++) {
        const a = -Math.PI / 2 + (i * Math.PI) / 5;
        const rr = i % 2 ? 0.17 : 0.4;
        const px = Math.cos(a) * rr, py = Math.sin(a) * rr;
        if (i === 0) starShape.moveTo(px, py); else starShape.lineTo(px, py);
      }
      starShape.closePath();
      const starTop = new THREE.Mesh(
        new THREE.ExtrudeGeometry(starShape, { depth: 0.07, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 1 }),
        new THREE.MeshStandardMaterial({ color: 0xffe9ae, metalness: 0.95, roughness: 0.18, emissive: 0xcf9327, emissiveIntensity: 0.75 })
      );
      starTop.position.y = 1.35;
      topper.add(starTop);
      const starGlow = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xffd889, transparent: true, opacity: 0.3,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      starGlow.position.y = 1.35;
      starGlow.scale.set(2.0, 2.0, 1);
      topper.add(starGlow);
      /* 2026-12-18 — 윤승 님 "별 초가 공중에떠닛어": 토퍼 막대 밑동이 꼭대기 크림 윗면(top.y+0.05)보다
         0.5(×4.2 = 2.1m)나 위에서 시작해 별이 케이크 위에 둥둥 떠 보였다.
         막대를 top.y-0.10 에서 시작하게 내려 윗면 아래 0.145(약 0.6m)까지 푹 꽂히게 한다. */
      topper.position.set(0, top.y - 0.10, 0);
      cake.add(topper);
      /* 2026-12-19 — lightBase 는 초기 광원 강도(userData.baseIntensity)를 그대로 기억한다.
         (예전에는 intensity 를 0으로 끈 뒤의 값을 저장해 lightBase 가 0이었고, update() 의
          `fx.lightBase || 30` 이 늘 30을 촛불 수와 상관없이 쓰고 있었다.) */
      world.cakeFx = { flames, candleLight, lightBase: candleLight.userData.baseIntensity, starTop, starGlow, topper };
      /* 🎂 am47 — 모드 전환 때 초 색(줄무늬)만 바꿔 끼우기 위한 참조 */
      world.cakeCandleSwap = { meshes: candleMeshes, bday: cakeCandleMats, ny: nyCandleMats };
      /* 2026-12-14 윤승 님 — "초도 하나씩 켤수있게 총 24개"
         main.js 가 setCakeCandles(count: 0~24) 로 제어하며, count 에 따라 flames[0...count-1] 만 켜진다. */
      world.cakeCandlesCount = 0;
      world.setCakeCandles = (val) => {
        let cnt = 0;
        if (typeof val === 'number') cnt = Math.max(0, Math.min(flames.length, val));
        else cnt = val ? flames.length : 0;
        world.cakeCandlesCount = cnt;
        world.cakeFx.lit = cnt > 0;
        world.cakeFx.candleCount = cnt;
        flames.forEach((f, idx) => {
          const on = idx < cnt;
          if (f.sprite) f.sprite.visible = on;
          if (f.glow) f.glow.visible = on;
        });
        candleLight.intensity = (cnt / Math.max(1, flames.length)) * world.cakeFx.lightBase * (0.12 + 0.88 * skyNightLevel);
        /* 2026-12-17 경량화 — 촛불이 꺼져 있으면 광원 목록에서 빠지게 visible 도 같이 끈다 */
        candleLight.visible = cnt > 0;
      };
      world.setCakeCandles(flames.length);   /* 🔥 am102 #24 — 케이크 촛불 72개 전부 항상 ON */
    }

    /* 🎁 pm20 — 명패 텍스처를 원래(생일)·크리스마스 두 벌로 바꿔 끼우기 위한 자리 */
    const plaqueOut = { mesh: null, bdayTex: null, xmasTex: null };
    /* 앞면 1221 명패
       2026-12-14 윤승 님 — "중간에디자인 잘렸어"
       1단 케이크 곡면(r=3.10)에 평면(PlaneGeometry) 명판이 파묻혀 양끝만 보이고 가운데가 잘리던 문제 해결!
       곡면을 따라 자연스럽게 휘어지는 원호 메쉬로 바꾸고 반경 r=3.16으로 곡면 앞 6cm 앞으로 띄워 글자가 온전히 드러나게 한다. */
    {
      /* 2026-12-18 — 윤승 님 "이거안겹치게해줘 바탕색은 다르게못하나":
         · 바탕을 칙칙한 남보라(#2a1f39→#171129)에서 케이크·생일 하늘에 어울리는 밝은 라벤더 크림→파스텔 스카이 그라데이션으로,
           글씨는 진한 인디고·코발트(가독성 유지), 테두리는 골드로 바꿨다.
         · 명판이 계단 통로(STAIR_ANG ± 약 0.22rad)와 겹쳐 'HAPPY'의 H가 계단 난간에 가리던 문제 —
           명판 중심을 계단 반대쪽(보는 사람 기준 오른쪽)으로 0.76rad 돌려 폭 2.6(±0.40rad)이 계단·난간과
           0.14rad 이상 떨어지게 했다. */
      const c = makeCanvas(512, 192);
      const g = c.getContext('2d');
      /* 2026-12-18 윤승 님 선택 — "2번 · 스트로베리 크림 · 케이크 필기체 (Great Vibes)":
         딸기 크림처럼 부드러운 핑크빛 바탕 + 골드 테두리, 날짜는 Playfair Display 이탤릭,
         문구는 Great Vibes 필기체. (앞선 라벤더 크림 · 남색 글씨는 "남색이 좀 튀고 폰트도 맘에 안 듦" 피드백으로 교체) */
      const drawPlaque = () => {
        g.clearRect(0, 0, 512, 192);
        const grd = g.createLinearGradient(0, 0, 0, 192);
        grd.addColorStop(0, '#fff9fb'); grd.addColorStop(0.55, '#ffeaf2'); grd.addColorStop(1, '#ffe0ec');
        g.fillStyle = grd;
        g.beginPath(); g.roundRect(8, 8, 496, 176, 26); g.fill();
        /* 위쪽 은은한 흰 하이라이트 */
        const hi = g.createLinearGradient(0, 10, 0, 80);
        hi.addColorStop(0, 'rgba(255,255,255,.8)'); hi.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = hi;
        g.beginPath(); g.roundRect(14, 14, 484, 70, 20); g.fill();
        g.strokeStyle = '#eab968'; g.lineWidth = 8;
        g.beginPath(); g.roundRect(8, 8, 496, 176, 26); g.stroke();
        g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = 3;
        g.beginPath(); g.roundRect(17, 17, 478, 158, 19); g.stroke();
        g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillStyle = '#8c4a5e';
        g.font = 'italic 700 78px "Playfair Display", serif';
        g.fillText('12 · 21', 256, 70);
        g.fillStyle = '#b35675';
        g.font = '400 42px "Great Vibes", cursive';
        g.fillText('Happy Birthday Haneum', 256, 140);
      };
      drawPlaque();
      const t = tex(c);
      /* Three.js CanvasTexture 는 한 번 그린 캔버스를 그대로 굽는다 — 페이지 로드 직후
         Google Fonts(Playfair Display · Great Vibes)가 아직 다운로드 전이면 폴백 글꼴로
         그려질 수 있으므로, 두 글꼴을 불러오고 document.fonts.ready 가 끝나면 명판을 한 번
         다시 그려 텍스처를 갱신한다. */
      if (document.fonts) {
        try {
          const loads = [];
          if (document.fonts.load) {
            loads.push(document.fonts.load('italic 700 78px "Playfair Display"'));
            loads.push(document.fonts.load('400 42px "Great Vibes"'));
          }
          Promise.all(loads).catch(() => {}).then(() => document.fonts.ready).then(() => {
            try { drawPlaque(); t.needsUpdate = true; } catch (e) {}
          }).catch(() => {});
        } catch (e) {}
      }
      const PW = 2.6, PH = 0.92, PR = 3.24;/* 2026-12-18 — 계단 반대쪽(+x, 보는 사람 오른쪽)으로 회전 */
      const PLAQUE_ANG = Math.atan2(-CAKE.x, -CAKE.z) + 0.51 + 0.76;
      plaqueOut.mesh = null;   // 아래에서 채운다
      const pGeo = new THREE.PlaneGeometry(PW, PH, 24, 1);
      const pos = pGeo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const px = pos.getX(i);
        const a = px / PR;
        pos.setXYZ(i, Math.sin(a) * PR, pos.getY(i), Math.cos(a) * PR);
      }
      pos.needsUpdate = true;
      pGeo.computeVertexNormals();
      const plaque = new THREE.Mesh(
        pGeo,
        new THREE.MeshBasicMaterial({ map: t, transparent: true })
      );
      plaque.position.set(0, 0.92, 0);
      plaque.rotation.y = PLAQUE_ANG;
      cake.add(plaque);
      plaqueOut.mesh = plaque;
      plaqueOut.bdayTex = t;
      plaqueOut.ang = PLAQUE_ANG;
      plaqueOut.pw = PW; plaqueOut.ph = PH; plaqueOut.pr = PR;

      /* 🎂 am47 (2026-12-28) — 새해 기간에 바뀌는 명패 (2번 시안: downloads/newyear_cake_2_ivory_blue.png)
         · 아이스 블루 그라데이션 바탕 + 실버 블루 테두리 + 네 모서리 소용돌이 장식
         · 진한 네이비 블루 필기체 "Happy New Year" (Great Vibes) + "2 0 2 7" (Playfair Display italic) */
      const c2 = makeCanvas(512, 192);
      const g2 = c2.getContext('2d');
      const drawXmasPlaque = () => {
        g2.clearRect(0, 0, 512, 192);
        const grd2 = g2.createLinearGradient(0, 0, 0, 192);
        grd2.addColorStop(0, '#f4f9ff'); grd2.addColorStop(0.52, '#dcecfb'); grd2.addColorStop(1, '#b9d6f0');
        g2.fillStyle = grd2;
        g2.beginPath(); g2.roundRect(8, 8, 496, 176, 26); g2.fill();
        const hi2 = g2.createLinearGradient(0, 10, 0, 84);
        hi2.addColorStop(0, 'rgba(255,255,255,.85)'); hi2.addColorStop(1, 'rgba(255,255,255,0)');
        g2.fillStyle = hi2;
        g2.beginPath(); g2.roundRect(14, 14, 484, 72, 20); g2.fill();
        /* 실버 블루 테두리 — 바깥 굵은 선 → 흰 선 → 가는 블루 선 */
        g2.strokeStyle = '#8ea9c8'; g2.lineWidth = 9;
        g2.beginPath(); g2.roundRect(8, 8, 496, 176, 26); g2.stroke();
        g2.strokeStyle = 'rgba(255,255,255,.92)'; g2.lineWidth = 3;
        g2.beginPath(); g2.roundRect(18, 18, 476, 156, 19); g2.stroke();
        g2.strokeStyle = 'rgba(142,169,200,.78)'; g2.lineWidth = 2;
        g2.beginPath(); g2.roundRect(24, 24, 464, 144, 15); g2.stroke();
        /* 네 모서리 소용돌이 장식 (시안 2번 명패의 코너 무늬) */
        const corner = (cx, cy, fx, fy) => {
          g2.save();
          g2.translate(cx, cy); g2.scale(fx, fy);
          g2.strokeStyle = 'rgba(128,158,196,.85)'; g2.lineWidth = 2.4; g2.lineCap = 'round';
          g2.beginPath(); g2.moveTo(2, 28); g2.quadraticCurveTo(2, 2, 28, 2); g2.stroke();
          g2.beginPath(); g2.arc(15, 15, 7.5, Math.PI * 0.12, Math.PI * 1.5); g2.stroke();
          g2.beginPath(); g2.arc(15, 15, 3, 0, Math.PI * 1.55); g2.stroke();
          g2.beginPath(); g2.arc(31, 9, 2.4, 0, Math.PI * 2); g2.stroke();
          g2.beginPath(); g2.arc(9, 31, 2.4, 0, Math.PI * 2); g2.stroke();
          g2.restore();
        };
        corner(36, 36, 1, 1); corner(476, 36, -1, 1); corner(36, 156, 1, -1); corner(476, 156, -1, -1);
        g2.textAlign = 'center'; g2.textBaseline = 'middle';
        g2.fillStyle = '#2b3f6b';
        g2.font = '400 62px "Great Vibes", cursive';
        g2.fillText('Happy New Year', 256, 84);
        g2.fillStyle = '#223658';
        g2.font = 'italic 700 36px "Playfair Display", serif';
        g2.fillText('2 0 2 7', 256, 148);
      };
      drawXmasPlaque();
      const tx2 = tex(c2);
      if (document.fonts) {
        try {
          const loads2 = [];
          if (document.fonts.load) {
            loads2.push(document.fonts.load('italic 700 36px "Playfair Display"'));
            loads2.push(document.fonts.load('400 62px "Great Vibes"'));
          }
          Promise.all(loads2).catch(() => {}).then(() => document.fonts.ready).then(() => {
            try { drawXmasPlaque(); tx2.needsUpdate = true; } catch (e) {}
          }).catch(() => {});
        } catch (e) {}
      }
      plaqueOut.xmasTex = tx2;
    }

    /* 🎂 am47 (2026-12-28) — 새해 케이크 "Snow Ivory & Pastel Blue" (downloads/newyear_cake_2_ivory_blue.png · 2번 시안)
       기존 Merry Christmas 레드벨벳 선물상자 케이크 자리를 그대로 물려받는다(그룹 이름 cakeXmasGift 유지).
       · 스노우 아이보리 3단 몸체 (반지름·높이는 기존 tiers 와 똑같아 계단·충돌·촛불이 그대로 맞는다)
       · 흰 크림 스캘럽 파이핑 + 파스텔 블루·실버 사틴 리본(가로띠 · 세로 파스텔 블루 띠 · 사선 줄무늬 띠)
       · 호랑가시나무 잎·빨간 열매 대신 파스텔 블루·실버 별과 진주(펄) 장식
       · 꼭대기 은실버 리본 매듭 + 명패는 아이스 블루 "Happy New Year 2027" */
    const xmasGift = new THREE.Group();
    xmasGift.name = 'cakeXmasGift';
    xmasGift.visible = false;
    cake.add(xmasGift);
    {
      const matIvory = new THREE.MeshStandardMaterial({ color: 0xf5eedc, roughness: 0.84, metalness: 0.02 });
      const matIvoryTop = new THREE.MeshStandardMaterial({ color: 0xfdf8ec, roughness: 0.78, metalness: 0.02 });
      const matCreamPip = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5, metalness: 0.02 });
      const matPearl = new THREE.MeshStandardMaterial({ color: 0xf8f1e3, roughness: 0.2, metalness: 0.12, emissive: 0x2b261b, emissiveIntensity: 0.1 });
      /* 파스텔 블루 사틴 리본 — 금속성 금빛 대신 부드러운 천 질감의 파스텔 스카이 블루 */
      const matRibBlue = new THREE.MeshStandardMaterial({ color: 0xa6d4f3, roughness: 0.5, metalness: 0.14, emissive: 0x17324a, emissiveIntensity: 0.1 });
      const matRibBlueDeep = new THREE.MeshStandardMaterial({ color: 0x8ac3ec, roughness: 0.56, metalness: 0.12, emissive: 0x122a40, emissiveIntensity: 0.08 });
      /* 실버 사틴 — 가로띠·꼭대기 리본 매듭·윗면 십자 띠 */
      const matSilver = new THREE.MeshStandardMaterial({ color: 0xcdd5e3, roughness: 0.36, metalness: 0.58, emissive: 0x1a2230, emissiveIntensity: 0.08 });
      const matSilverDeep = new THREE.MeshStandardMaterial({ color: 0xb8c2d4, roughness: 0.42, metalness: 0.54, emissive: 0x151c28, emissiveIntensity: 0.06 });
      const matStarBlue = new THREE.MeshStandardMaterial({ color: 0x9ccff1, roughness: 0.34, metalness: 0.3, emissive: 0x1c3e5c, emissiveIntensity: 0.2 });
      const matStarSilver = new THREE.MeshStandardMaterial({ color: 0xccd3e0, roughness: 0.28, metalness: 0.65, emissive: 0x2a3242, emissiveIntensity: 0.18 });

      /* 크림 + 파스텔 블루 사선 줄무늬 얇은 리본 (시안 2번의 캔디 스트라이프 세로띠) */
      const stripeTex = (() => {
        const c = makeCanvas(64, 64), g = c.getContext('2d');
        g.fillStyle = '#fffaf1'; g.fillRect(0, 0, 64, 64);
        g.strokeStyle = '#a9d6f4'; g.lineWidth = 11;
        for (let k = -2; k < 4; k++) { g.beginPath(); g.moveTo(k * 26, 70); g.lineTo(k * 26 + 70, 0); g.stroke(); }
        g.strokeStyle = '#d3e9fb'; g.lineWidth = 4;
        for (let k = -2; k < 4; k++) { g.beginPath(); g.moveTo(k * 26 + 13, 70); g.lineTo(k * 26 + 83, 0); g.stroke(); }
        const tx = tex(c);
        tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
        tx.repeat.set(1, 1.6);
        return tx;
      })();
      const matStripe = new THREE.MeshStandardMaterial({ map: stripeTex, color: 0xffffff, roughness: 0.56, metalness: 0.04, emissive: 0x1c2c3c, emissiveIntensity: 0.05 });

      /* 별 모양(한 꼭짓점이 위로) — 윗둘레 장식용 */
      const nyStarShape = new THREE.Shape();
      for (let i = 0; i < 10; i++) {
        const a = Math.PI / 2 + (i * Math.PI) / 5;
        const rr = i % 2 ? 0.085 : 0.2;
        const px = Math.cos(a) * rr, py = Math.sin(a) * rr;
        if (i === 0) nyStarShape.moveTo(px, py); else nyStarShape.lineTo(px, py);
      }
      nyStarShape.closePath();
      const nyStarGeo = new THREE.ExtrudeGeometry(nyStarShape, { depth: 0.05, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 1 });
      nyStarGeo.center();

      /* 1) 스노우 아이보리 3단 몸체 + 흰 크림 파이핑 + 파스텔 블루/실버 리본 + 별·진주 */
      const RIB_ANGLES = [Math.PI * 0.25, Math.PI * 0.75, Math.PI * 1.25, Math.PI * 1.75];
      tiers.forEach((t, i) => {
        const bodyX = new THREE.Mesh(new THREE.CylinderGeometry(t.r * 1.004, t.r * 1.012, t.h, 48), matIvory);
        bodyX.position.y = t.y + t.h / 2;
        xmasGift.add(bodyX);
        const topX = new THREE.Mesh(new THREE.CylinderGeometry(t.r * 1.006, t.r * 1.006, 0.1, 48), matIvoryTop);
        topX.position.y = t.y + t.h;
        xmasGift.add(topX);
        /* 윗둘레 흰 크림 파이핑 — 매끈한 링 + 둘레를 따라 도는 스캘럽 구슬 */
        const pipeTop = new THREE.Mesh(new THREE.TorusGeometry(t.r * 1.0, 0.085, 8, 56), matCreamPip);
        pipeTop.rotation.x = Math.PI / 2;
        pipeTop.position.y = t.y + t.h - 0.01;
        xmasGift.add(pipeTop);
        const scallops = Math.max(18, Math.round(t.r * 15));
        for (let k = 0; k < scallops; k++) {
          const a = (k / scallops) * Math.PI * 2;
          const sc = new THREE.Mesh(new THREE.SphereGeometry(0.115, 8, 6), matCreamPip);
          sc.position.set(Math.cos(a) * t.r * 1.012, t.y + t.h - 0.07, Math.sin(a) * t.r * 1.012);
          sc.scale.set(1, 0.82, 1);
          xmasGift.add(sc);
        }
        /* 아랫둘레 흰 크림 파이핑 */
        const pipeBot = new THREE.Mesh(new THREE.TorusGeometry(t.r * 1.01, 0.09, 8, 56), matCreamPip);
        pipeBot.rotation.x = Math.PI / 2;
        pipeBot.position.y = t.y + 0.09;
        xmasGift.add(pipeBot);
        const scallops2 = Math.max(16, Math.round(t.r * 12));
        for (let k = 0; k < scallops2; k++) {
          const a = (k / scallops2) * Math.PI * 2 + 0.1;
          const sc = new THREE.Mesh(new THREE.SphereGeometry(0.105, 8, 6), matCreamPip);
          sc.position.set(Math.cos(a) * t.r * 1.012, t.y + 0.04, Math.sin(a) * t.r * 1.012);
          sc.scale.set(1, 0.8, 1);
          xmasGift.add(sc);
        }
        /* 가로 사틴 리본 띠 — 윗둘레 스캘럽 바로 아래를 한 바퀴 (시안 2번의 블루-실버 가로띠) */
        const hband = new THREE.Mesh(new THREE.TorusGeometry(t.r * 1.016, 0.07, 10, 64), i === 1 ? matSilver : matRibBlue);
        hband.rotation.x = Math.PI / 2;
        hband.position.y = t.y + t.h * 0.70;
        hband.scale.set(1, 1, 0.84);
        xmasGift.add(hband);
        /* 세로 리본 — 파스텔 블루 넓은 띠 4줄(대각선) + 크림·블루 사선 줄무늬 얇은 띠 8줄 */
        for (const ra of RIB_ANGLES) {
          const strip = new THREE.Mesh(new THREE.BoxGeometry(0.3, t.h + 0.02, 0.07), matRibBlue);
          strip.position.set(Math.cos(ra) * t.r * 1.016, t.y + t.h / 2, Math.sin(ra) * t.r * 1.016);
          strip.rotation.y = Math.PI / 2 - ra;
          xmasGift.add(strip);
        }
        for (let k = 0; k < 8; k++) {
          const ra = (k + 0.5) * Math.PI / 4;
          const stripS = new THREE.Mesh(new THREE.BoxGeometry(0.19, t.h + 0.02, 0.06), matStripe);
          stripS.position.set(Math.cos(ra) * t.r * 1.016, t.y + t.h / 2, Math.sin(ra) * t.r * 1.016);
          stripS.rotation.y = Math.PI / 2 - ra;
          xmasGift.add(stripS);
        }
        /* 윗둘레 장식 — 진주(펄) 구슬 8개 + 파스텔 블루/실버 별 4개 (별은 정면 좌우로 비껴 30°·120°·210°·300°) */
        for (let k = 0; k < 8; k++) {
          const a = (k / 8) * Math.PI * 2 + Math.PI / 8;
          const pearl = new THREE.Mesh(new THREE.SphereGeometry(0.105, 12, 10), matPearl);
          pearl.position.set(Math.cos(a) * t.r * 0.985, t.y + t.h + 0.085, Math.sin(a) * t.r * 0.985);
          xmasGift.add(pearl);
        }
        for (let k = 0; k < 4; k++) {
          const a = Math.PI / 6 + (k * Math.PI) / 2;
          const st = new THREE.Mesh(nyStarGeo, k % 2 ? matStarSilver : matStarBlue);
          st.position.set(Math.cos(a) * t.r * 1.0, t.y + t.h + 0.15, Math.sin(a) * t.r * 1.0);
          st.rotation.y = Math.PI / 2 - a;
          xmasGift.add(st);
        }
      });

      /* 2) 꼭대기 — 십자 리본 + 은실버 리본 매듭 */
      const tyTop = tierTops[2].y + 0.07;
      const r3 = tiers[2].r;
      const topBandA = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.06, r3 * 2.02), matRibBlue);
      topBandA.position.set(0, tyTop, 0);
      xmasGift.add(topBandA);
      const topBandB = new THREE.Mesh(new THREE.BoxGeometry(r3 * 2.02, 0.06, 0.3), matSilver);
      topBandB.position.set(0, tyTop + 0.004, 0);
      xmasGift.add(topBandB);
      /* 🎀 2026-12-24 am5 — 윤승 님 "리본 자체는 예쁜데 ... 게임이 구현됐을 때 너무 납작한 가짜 같아서.
         90° 로 세워져 있지 않고 바닥에 붙어 있는 것 같아. 일단 지금 그대로 입체만 세워 주되, 최대한 진짜 리본처럼 다듬어 줘."
         · 기존: 납작한 토러스 고리 2개 + 바닥에 누운 상자 꼬리 2개(베개 모양 토퍼 위에 눌어붙어 보였다).
         · 지금: 커브를 따라 폭·두께가 흐르는 곡면 리본 띠(ribbonBand)로 다시 만든 진짜 입체 리본.
            ① 위로 크게 선 고리 2개(왼·오른) ② 옆·앞으로 누운 작은 고리 2개(45°·135°)
            ③ 뒤로 젖힌 고리 2개 ④ 볼륨 있는 매듭(둥근 덩어리 + 감은 띠)
            ⑤ 매듭에서 앞(+z, 계단 쪽)으로 흘러내리는 꼬리 2갈래(끝이 살짝 들림)
         · am47 — 골드 샴페인 대신 은실버 사틴(파스텔 블루와 어울리는 시안 2번 톤). 안쪽 촛불 고리(r 0.70)·바깥 촛불 고리(r 1.23)와 겹치지 않게
           높이·반지름을 맞췄다(고리 띠는 r 0.7 부근에서 이미 불꽃 높이 위, 꼬리는 안쪽 촛불 안쪽에서 끝난다). */
      /* am6 — 윗면 리본도 매트~새틴 패브릭. am47 — 색만 은실버로 교체 */
      const matRibSat = new THREE.MeshStandardMaterial({ color: 0xcfd4e6, roughness: 0.48, metalness: 0.22, emissive: 0x1b2030, emissiveIntensity: 0.10, side: THREE.DoubleSide });
      const matRibSatD = new THREE.MeshStandardMaterial({ color: 0xbac2d8, roughness: 0.54, metalness: 0.20, emissive: 0x151a28, emissiveIntensity: 0.08, side: THREE.DoubleSide });
      /* 커브를 따라 폭·두께가 있는 리본 띠 (8각 단면 → 새틴처럼 모서리가 부드럽다) */
      const ribbonBand = (pts, width, thick, opt) => {
        const o = opt || {};
        const upArr = o.up || [0, 0, 1];
        const upV = new THREE.Vector3(upArr[0], upArr[1], upArr[2]).normalize();
        const curve = new THREE.CatmullRomCurve3(pts.map((q) => new THREE.Vector3(q[0], q[1], q[2])), false, 'catmullrom', 0.5);
        const segs = o.segs || 44;
        const pos = [], idx = [];
        const P = new THREE.Vector3(), Tn = new THREE.Vector3(), Wv = new THREE.Vector3(), Nv = new THREE.Vector3();
        const wf = o.widthFn || ((t) => width * (0.86 + 0.26 * Math.sin(Math.PI * Math.min(1, t))));
        for (let i = 0; i <= segs; i++) {
          const t = i / segs;
          curve.getPointAt(t, P); curve.getTangentAt(t, Tn);
          Wv.crossVectors(Tn, upV);
          if (Wv.lengthSq() < 1e-8) Wv.set(1, 0, 0); else Wv.normalize();
          Nv.crossVectors(Wv, Tn).normalize();
          const hw = Math.max(0.01, wf(t)) * 0.5, ht = Math.max(0.012, thick) * 0.5;
          for (let k = 0; k < 8; k++) {
            const a = (k / 8) * Math.PI * 2 + Math.PI / 8;
            const cw = Math.cos(a) * hw, sn = Math.sin(a) * ht;
            pos.push(P.x + Wv.x * cw + Nv.x * sn, P.y + Wv.y * cw + Nv.y * sn, P.z + Wv.z * cw + Nv.z * sn);
          }
          if (i < segs) {
            const a0 = i * 8, b0 = (i + 1) * 8;
            for (let k = 0; k < 8; k++) {
              const k2 = (k + 1) % 8;
              idx.push(a0 + k, b0 + k, b0 + k2, a0 + k, b0 + k2, a0 + k2);
            }
          }
        }
        /* 양 끝 마감 (꼬리 끝이 뚫려 보이지 않게) */
        const e0 = 0, e1 = segs * 8;
        for (let k = 1; k < 7; k++) { idx.push(e0, e0 + k, e0 + k + 1); idx.push(e1, e1 + k + 1, e1 + k); }
        const geo = new THREE.BufferGeometry();
        geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        geo.setIndex(idx);
        geo.computeVertexNormals();
        return new THREE.Mesh(geo, o.mat || matRibSat);
      };

      const bow = new THREE.Group();
      bow.name = 'ribbonBow';
      bow.position.set(0, tyTop + 0.06, 0);
      /* 🎀 2026-12-24 am6 — 윤승 님 "너무 큰 것 같긴 해. 맨 위에 있는 게. 왜냐하면 맨 위에 사람들이 좀 서야 하는데"
         윗면 리본 장식을 기존의 46%(0.46배)로 줄인다 — 최대 반경 ≈1.3→0.60(로컬, 실측 0.605), 높이 1.09→0.50.
         안쪽 촛불 고리(r 0.695) 안에 들어와 촛불과 최소 0.047(로컬 ≈ 0.2m) 여유로 겹치지 않고, 3단 윗면(r 1.58) 둘레에
         사람이 설 자리가 넉넉해진다. */
      bow.scale.setScalar(0.46);
      /* 매듭 — 둥근 덩어리 + 가운데를 감은 띠 */
      const knot = new THREE.Mesh(new THREE.SphereGeometry(0.27, 20, 14), matRibSatD);
      knot.scale.set(1.02, 0.92, 0.94);
      knot.position.set(0, 0.22, 0);
      bow.add(knot);
      const knotBand = new THREE.Mesh(new THREE.TorusGeometry(0.262, 0.055, 10, 26), matRibSat);
      knotBand.rotation.y = Math.PI / 2;
      knotBand.scale.set(1.0, 0.92, 0.95);
      knotBand.position.set(0, 0.22, 0);
      bow.add(knotBand);

      const addLoop = (pts, width, thick, ry, rx, mat) => {
        const g = new THREE.Group();
        g.rotation.order = 'YXZ';
        g.rotation.y = ry || 0; g.rotation.x = rx || 0;
        g.add(ribbonBand(pts, width, thick, { up: [0, 0, 1], segs: 46, mat: mat || matRibSat }));
        bow.add(g);
        return g;
      };
      /* ① 위로 크게 선 두 고리 — 케이크 윗면에서 거의 90° 로 봉긋이 */
      for (const sgn of [-1, 1]) {
        addLoop([
          [sgn * 0.10, 0.20, 0.00], [sgn * 0.34, 0.70, -0.04], [sgn * 0.68, 1.02, -0.10], [sgn * 0.98, 1.08, -0.16],
          [sgn * 1.12, 0.90, -0.14], [sgn * 0.98, 0.74, -0.08], [sgn * 0.74, 0.64, -0.02], [sgn * 0.44, 0.50, 0.00], [sgn * 0.14, 0.24, 0.02],
        ], 0.36, 0.075, sgn * -0.20, 0, matRibSat);
      }
      /* ② 옆·앞으로 누운 작은 고리 두 개 (45°·135° — 촛불 없는 사이로) */
      addLoop([[0.10, 0.16, 0], [0.42, 0.48, 0], [0.78, 0.54, 0], [0.96, 0.40, 0], [0.78, 0.24, 0], [0.14, 0.10, 0]], 0.30, 0.06, -0.785, 0, matRibSatD);
      addLoop([[-0.10, 0.16, 0], [-0.42, 0.48, 0], [-0.78, 0.54, 0], [-0.96, 0.40, 0], [-0.78, 0.24, 0], [-0.14, 0.10, 0]], 0.30, 0.06, 0.785, 0, matRibSatD);
      /* ③ 뒤로 젖힌 고리 두 개 — 위에서 내려다볼 때도 볼륨이 살아나게 */
      addLoop([[0.08, 0.26, 0], [0.22, 0.66, -0.08], [0.42, 0.94, -0.22], [0.58, 0.97, -0.30], [0.50, 0.74, -0.22], [0.10, 0.20, -0.06]], 0.32, 0.06, 0.26, -0.30, matRibSat);
      addLoop([[-0.08, 0.26, 0], [-0.22, 0.66, -0.08], [-0.42, 0.94, -0.22], [-0.58, 0.97, -0.30], [-0.50, 0.74, -0.22], [-0.10, 0.20, -0.06]], 0.32, 0.06, -0.26, -0.30, matRibSat);
      /* ④ 꼬리 두 갈래 — 매듭에서 앞(+z, 계단 쪽)으로 흘러내리며 끝이 살짝 들린다 */
      bow.add(ribbonBand([[0.08, 0.17, 0.06], [0.15, 0.11, 0.22], [0.18, 0.055, 0.40], [0.18, 0.035, 0.58]], 0.32, 0.055, { up: [0, 1, 0], segs: 26, mat: matRibSat, widthFn: (t) => 0.22 + 0.12 * t }));
      bow.add(ribbonBand([[-0.08, 0.17, 0.06], [-0.15, 0.11, 0.22], [-0.18, 0.055, 0.40], [-0.17, 0.035, 0.55]], 0.32, 0.055, { up: [0, 1, 0], segs: 26, mat: matRibSatD, widthFn: (t) => 0.22 + 0.12 * t }));
      xmasGift.add(bow);
    }

    /* 크리스마스 ↔ 원래(흰 케이크) 전환 — 같은 cake 그룹 안에서 몸체·명패·별토퍼만 바꾼다 */
    world.setXmasCakeMode = (on) => {
      const v = !!on;
      world.cakeXmasOn = v;
      try {
        whiteBody.visible = !v;
        xmasGift.visible = v;
        if (plaqueOut.mesh) {
          const txWant = v ? plaqueOut.xmasTex : plaqueOut.bdayTex;
          if (txWant && plaqueOut.mesh.material.map !== txWant) {
            plaqueOut.mesh.material.map = txWant;
            plaqueOut.mesh.material.needsUpdate = true;
          }
        }
        /* 계단 난간(matPink) — 새해 케이크(2번 시안)에서는 아이시 파스텔 블루로 */
        matPink.color.setHex(v ? 0x9ad3f3 : 0x8fd3ff);
        /* am47 — 새해 케이크 동안 초도 크림+파스텔 블루 줄무늬로 (생일 케이크로 돌아가면 원래 핑크·골드 초) */
        const cs = world.cakeCandleSwap;
        if (cs && cs.meshes) {
          cs.meshes.forEach((m, idx) => {
            m.material = v ? cs.ny[idx % cs.ny.length] : cs.bday[idx % cs.bday.length];
          });
        }
        /* 꼭대기 금별 토퍼는 리본 매듭이 대신한다 */
        if (world.cakeFx && world.cakeFx.topper) world.cakeFx.topper.visible = !v;
      } catch (e) {}
    };

    /* 바닥 은은한 빛무리 */
    const floorGlow = new THREE.Mesh(
      new THREE.CircleGeometry(6.4, 40),
      new THREE.MeshBasicMaterial({ map: glowTex, color: 0xffcf90, transparent: true, opacity: 0.22, depthWrite: false, blending: THREE.AdditiveBlending })
    );
    floorGlow.rotation.x = -Math.PI / 2;
    floorGlow.position.y = 0.04;
    cake.add(floorGlow);

    /* 📸 4단(꼭대기) 생일 포토존 링 (2026-12-15 윤승 님)
       🚫 2026-12-24 am6 — 윤승 님 "생일포토존 찍기도 없어도 될 듯": 버튼과 함께 케이크 위 포토존 표시(보라 링·글로우)도
       숨긴다. 기하·함수는 되돌릴 수 있게 그대로 두고 visible 만 끈다. */
    const topPhotoY = tiers[2].y + tiers[2].h + 0.025;
    const photoSpotRing = new THREE.Mesh(
      new THREE.RingGeometry(0.62, 0.80, 36),
      new THREE.MeshBasicMaterial({ color: 0xe6b8ff, transparent: true, opacity: 0.88, side: THREE.DoubleSide })
    );
    photoSpotRing.rotation.x = -Math.PI / 2;
    photoSpotRing.position.set(0, topPhotoY, 0);
    photoSpotRing.visible = false;
    photoSpotRing.name = 'cakePhotoSpotRing';
    cake.add(photoSpotRing);
    const photoSpotGlow = new THREE.Mesh(
      new THREE.CircleGeometry(0.95, 32),
      new THREE.MeshBasicMaterial({ map: glowTex, color: 0xd99eff, transparent: true, opacity: 0.35, depthWrite: false, blending: THREE.AdditiveBlending })
    );
    photoSpotGlow.rotation.x = -Math.PI / 2;
    photoSpotGlow.position.set(0, topPhotoY - 0.005, 0);
    photoSpotGlow.visible = false;
    photoSpotGlow.name = 'cakePhotoSpotGlow';
    cake.add(photoSpotGlow);
    world.nearCakePhotoSpot = (px, pz, py) => {
      if (!world.birthdayCakeOn) return false;
      const dx = px - CAKE.x;
      const dz = pz - CAKE.z;
      return Math.hypot(dx, dz) <= 4.2 && (py || 0) >= (tiers[2].y + tiers[2].h + 0.05) * CAKE.scale - 0.8;
    };

    /* 2026-12-15 윤승 님 — 콘서트장 자리 4배 거대 케이크용 넓은 크림·골드 계단 (폭 5.4m, 24단)
       광장 중심(0,0)을 향해 뻗어 있어 누구나 걸어서 3단 꼭대기까지 편안하게 올라갈 수 있다 */
    const STAIR_ANG = Math.atan2(-CAKE.x, -CAKE.z) + 0.51;
    const STAIR_UX = Math.sin(STAIR_ANG);
    const STAIR_UZ = Math.cos(STAIR_ANG);
    const STAIR_R_OUT = 18.6;
    const STAIR_R_IN = 5.6;
    const STAIR_HALF_W = 2.75;
    const stairGroup = new THREE.Group();
    stairGroup.rotation.y = STAIR_ANG;
    const nSteps = 24;
    const stepW = (STAIR_HALF_W * 2) / CAKE.scale;
    const rOutLoc = STAIR_R_OUT / CAKE.scale;
    const rInLoc = STAIR_R_IN / CAKE.scale;
    /* 2026-12-20 윤승 님 — "케이크 중앙에 올라가면 다리가 사라진다"
       각 단 윗면 크림 실린더(높이 0.1)의 윗면은 (t.y + t.h + 0.05) 로컬이다.
       계단 꼭대기 높이를 3단 크림 윗면(3.19 + 0.05 = 3.24)과 맞춰 발이 크림에 파묻히지 않게 한다. */
    const CREAM_TOP = 0.05;                        // 윗면 크림 실린더 두께(0.1)의 절반
    const topYLoc = tiers[2].y + tiers[2].h + CREAM_TOP;   // 3.24 = 3단 크림 윗면
    for (let si = 0; si < nSteps; si++) {
      const f0 = si / nSteps;
      const f1 = (si + 1) / nSteps;
      const zMid = rOutLoc + (rInLoc - rOutLoc) * ((f0 + f1) * 0.5);
      const stepD = Math.abs(rOutLoc - rInLoc) / nSteps * 1.18;
      const hStep = topYLoc * f1;
      const st = new THREE.Mesh(
        new THREE.BoxGeometry(stepW, hStep, stepD),
        si % 2 ? matCream2 : matCream
      );
      st.position.set(0, hStep * 0.5, zMid);
      stairGroup.add(st);
      const trim = new THREE.Mesh(
        new THREE.BoxGeometry(stepW * 1.01, 0.035, 0.06),
        matGoldCake
      );
      trim.position.set(0, hStep + 0.015, zMid + stepD * 0.42);
      stairGroup.add(trim);
    }
    for (const side of [-1, 1]) {
      const rail = new THREE.Mesh(
        new THREE.BoxGeometry(0.11, 0.14, Math.hypot(rOutLoc - rInLoc, topYLoc)),
        matPink
      );
      rail.position.set(side * (stepW * 0.5 + 0.05), topYLoc * 0.5 + 0.12, (rOutLoc + rInLoc) * 0.5);
      rail.rotation.x = Math.atan2(topYLoc, rOutLoc - rInLoc);
      stairGroup.add(rail);
    }
    cake.add(stairGroup);

    world.birthdayCake = cake;
    world.birthdayCakePos = new THREE.Vector3(CAKE.x, gy, CAKE.z);
    world.inCakeStairZone = (px, pz) => {
      const dx = px - CAKE.x;
      const dz = pz - CAKE.z;
      const along = dx * STAIR_UX + dz * STAIR_UZ;
      const perp = Math.abs(-dx * STAIR_UZ + dz * STAIR_UX);
      return perp <= STAIR_HALF_W + 0.45 && along >= STAIR_R_IN - 0.8 && along <= STAIR_R_OUT + 1.2;
    };
    world.cakeHeightAt = (px, pz) => {
      const dx = px - CAKE.x;
      const dz = pz - CAKE.z;
      const along = dx * STAIR_UX + dz * STAIR_UZ;
      const perp = Math.abs(-dx * STAIR_UZ + dz * STAIR_UX);
      if (perp <= STAIR_HALF_W + 0.35 && along >= STAIR_R_IN - 0.4 && along <= STAIR_R_OUT + 0.8) {
        if (along > STAIR_R_OUT) {
          const ramp = Math.max(0, 1 - (along - STAIR_R_OUT) / 0.8);
          return ramp * ((1 / nSteps) * (topYLoc * CAKE.scale) + 0.04);
        }
        const k = Math.max(0, Math.min(1, (STAIR_R_OUT - along) / (STAIR_R_OUT - STAIR_R_IN)));
        const stepTop = (Math.min(nSteps, Math.floor(k * nSteps) + 1) / nSteps) * (topYLoc * CAKE.scale) + 0.04;
        return Math.min(topYLoc * CAKE.scale, stepTop);
      }
      const cd = Math.hypot(dx, dz);
      /* 2026-12-20 — 각 단 윗면 크림 실린더의 실제 윗면(t.y + t.h + 0.05)에 발을 딛게 한다 */
      if (cd <= tiers[2].r * CAKE.scale) return (tiers[2].y + tiers[2].h + CREAM_TOP) * CAKE.scale;
      if (cd <= tiers[1].r * CAKE.scale) return (tiers[1].y + tiers[1].h + CREAM_TOP) * CAKE.scale;
      if (cd <= tiers[0].r * CAKE.scale) return (tiers[0].y + tiers[0].h + CREAM_TOP) * CAKE.scale;
      if (cd <= 3.95 * CAKE.scale) return 0.34 * CAKE.scale;
      return 0;
    };
    /* 2026-12-18 — 🎢 케이크 계단 미끄럼틀(내려갈 때)용 정보.
       계단 구역의 축(along: 0=중심 쪽 꼭대기 → 커질수록 아래)과 옆 거리(perp, 부호 있음),
       그리고 계단 단을 무시한 매끄러운 경사 높이(미끄러질 때만 쓴다 — 걸어 올라갈 때는 기존 단 높이 그대로). */
    world.cakeStairInfo = (px, pz) => {
      const dx = px - CAKE.x, dz = pz - CAKE.z;
      const along = dx * STAIR_UX + dz * STAIR_UZ;
      const perp = -dx * STAIR_UZ + dz * STAIR_UX;
      const inZone = Math.abs(perp) <= STAIR_HALF_W + 0.35 && along >= STAIR_R_IN - 0.4 && along <= STAIR_R_OUT + 0.8;
      return {
        inZone, along, perp,
        ux: STAIR_UX, uz: STAIR_UZ,
        rIn: STAIR_R_IN, rOut: STAIR_R_OUT, halfW: STAIR_HALF_W,
        topY: topYLoc * CAKE.scale,
      };
    };
    world.cakeSlideHeightAt = (px, pz) => {
      const dx = px - CAKE.x, dz = pz - CAKE.z;
      const along = dx * STAIR_UX + dz * STAIR_UZ;
      const k = Math.max(0, Math.min(1, (STAIR_R_OUT - along) / (STAIR_R_OUT - STAIR_R_IN)));
      return k > 0 ? k * topYLoc * CAKE.scale + 0.04 : 0;
    };
    /* 2026-12-14 윤승 님 — "케이크위에 올라갈수있게 해주고 ㅎㅎ"
       케이크를 3단 원형 계단 충돌체(clear 높이 1단 1.96m, 2단 3.30m, 3단 4.44m × CAKE.scale)로 구성하여
       걸어가면 단상에 부딪혀 막히고, 점프(space/버튼)로 단마다 톡톡 뛰어올라갈 수 있게 한다! */
    world.cakeTiers = tiers.map((t, idx) => ({
      r: t.r * CAKE.scale,
      topY: (t.y + t.h + CREAM_TOP) * CAKE.scale,      // 실제 윗면 크림 윗면까지(2026-12-20)
      clearY: (idx === 0 ? 0.55 : t.y * CAKE.scale + 0.35),
    }));
    /* 받침 바로 바깥까지 막는다 — 점프하지 않고 걸어서 케이크 내부로 빨려 들어가지 않게 기본 턱 */
    world.cakeColliderR = 3.95 * CAKE.scale + 0.25;
    /* 케이크 가까이 왔는지 판단하는 거리 (main.js 안내 문구용) */
    world.cakeNearR = 3.95 * CAKE.scale + 6.5;
    world.cakeScale = CAKE.scale;
    world.birthdayCakeOn = false;
    world.setBirthdayCake = (on) => {
      const v = !!on;
      world.birthdayCakeOn = v;
      if (on) {
        cake.visible = true;
        cake.scale.setScalar(CAKE.scale * 0.86);
        cake.userData.popT = 0;
        /* 콘서트장 잔여 충돌체가 케이크 주변에 남지 않도록 함께 청소 */
        world.colliders = world.colliders.filter((c2) => !c2.cake && !c2.hall);
        /* 1단~3단 원형 계단 충돌체 (점프로 각 단마다 밟고 올라설 수 있도록 clear 부여) */
        world.colliders.push({
          type: 'circle',
          x: CAKE.x,
          z: CAKE.z,
          r: 3.10 * CAKE.scale + 0.15,
          cake: true,
          clear: 0.85,
        });
        world.colliders.push({
          type: 'circle',
          x: CAKE.x,
          z: CAKE.z,
          r: 2.34 * CAKE.scale + 0.15,
          cake: true,
          clear: 1.96 * CAKE.scale * 0.55,
        });
        world.colliders.push({
          type: 'circle',
          x: CAKE.x,
          z: CAKE.z,
          r: 1.58 * CAKE.scale + 0.15,
          cake: true,
          clear: 3.30 * CAKE.scale * 0.65,
        });
      } else {
        cake.visible = false;
        world.colliders = world.colliders.filter((c2) => !c2.cake);
      }
    };
  }

  /* ================================================================ 12/19~ 팬콘 떼창 연습 콘서트장
     광장과 떨어진 곳(58,30)에 따로 지어 두고, 초대 링크에서 들어갈 때만 보인다.
     무대 위 장한음 NPC 의 노래·춤과 음원 재생은 main.js 가 맡는다.
     2026-12-14 윤승 님 — "팬 콘서트장 입구를 왼쪽으로 조금 더 돌려 줘. 좀 더 접속하기 편하게."
     → 입구(마당 +z 쪽)가 광장 쪽(남서)을 향하도록 HALL.yaw 만큼 돌렸다. 무대·입장 좌표·
       둘레 충돌·객석이 모두 같은 회전을 따라가도록 hallWorld() 하나로 계산한다. */
  /* 2026-12-14 윤승 님 — "입구는 더 돌려줘" (IMG_5275: 광장에서 보면 왼쪽 별빛 벽이 무대·전광판을 가림)
     광장(−x·−z 쪽)에서 무대·전광판·한음이·밴드 세션이 가림막 없이 정면으로 보이도록 입구를 광장 쪽으로
     더 돌린다(약 66° → 약 117°). 배경 별빛 벽은 무대 뒤로 옮겨 좌우 시야를 가리지 않게 했다. */
  const HALL = { x: 61, z: 27, yaw: -2.05 };
  {
    const hy = groundHeight(HALL.x, HALL.z);
    const HALL_C = Math.cos(HALL.yaw), HALL_S = Math.sin(HALL.yaw);
    /* 콘서트장 로컬 좌표 → 월드 좌표 (Three.js Y축 회전과 같은 식) */
    const hallWorld = (lx, lz) => [HALL.x + lx * HALL_C + lz * HALL_S, HALL.z - lx * HALL_S + lz * HALL_C];
    const hall = new THREE.Group();
    hall.position.set(HALL.x, hy, HALL.z);
    hall.rotation.y = HALL.yaw;
    hall.scale.setScalar(0.88);
    hall.visible = false;
    hall.name = 'concertHall';
    scene.add(hall);

    const matDeck = new THREE.MeshStandardMaterial({ color: 0xeef4ff, roughness: 0.9, emissive: 0x1b2740, emissiveIntensity: 0.42 });
    const matGoldHall = new THREE.MeshStandardMaterial({ color: 0xf1cf87, metalness: 0.9, roughness: 0.26, emissive: 0x9a6c18, emissiveIntensity: 0.66 });
    const matNight = new THREE.MeshStandardMaterial({ color: 0x1b1f3f, roughness: 0.9 });
    const matStage = new THREE.MeshStandardMaterial({ color: 0x2a2f52, roughness: 0.72 });
    const matVelvet = new THREE.MeshStandardMaterial({ color: 0x8e2338, roughness: 0.86, emissive: 0x350a14, emissiveIntensity: 0.55 });
    const matTruss = new THREE.MeshStandardMaterial({ color: 0x30364a, roughness: 0.55, metalness: 0.45 });
    const matFloor = new THREE.MeshStandardMaterial({ color: 0xdfe9f8, roughness: 0.55, metalness: 0.05 });

    /* 원형 마당 — 눈 위에 놓인 흰 원판
       2026-12-14 윤승 님: "응원장은 관객석을 좀더 넓혀줘"
       반경 22.6m -> 27.5m 로 시원하게 넓혀 객석 벤치와 관객석 공간을 확장 */
    const deck = new THREE.Mesh(new THREE.CylinderGeometry(27.5, 28.2, 0.5, 64), matDeck);
    deck.position.y = 0.25;
    hall.add(deck);
    const deckRim = new THREE.Mesh(new THREE.TorusGeometry(27.6, 0.16, 10, 96), matGoldHall);
    deckRim.rotation.x = Math.PI / 2;
    deckRim.position.y = 0.5;
    hall.add(deckRim);
    /* 바닥 타일 링 */
    for (let i = 1; i <= 4; i++) {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(8 + i * 4.6, 0.05, 6, 80), new THREE.MeshStandardMaterial({ color: 0xbcccec, roughness: 0.7 }));
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.52;
      hall.add(ring);
    }

    /* 무대 — 마당 북쪽(로컬 -z), 관객은 +z 쪽
       2026-12-14 윤승 님 — "무대는 조금 키우고" · "무대높이도 좀 키워줘"
       · 반지름 8.6 → 9.8m, 높이 1.1 → 1.75m (객석에서 올려다보이게)
       · 앞 계단은 4단으로 늘려 단높이를 0.35m 씩 맞췄다(계단이 어색하지 않게) */
    const STAGE_Z = -8.7;
    const STAGE_R = 11.3;
    const STAGE_H = 1.85;
    const stage = new THREE.Mesh(new THREE.CylinderGeometry(STAGE_R, STAGE_R + 0.4, STAGE_H, 56), matStage);
    stage.position.set(0, STAGE_H / 2, STAGE_Z);
    hall.add(stage);
    const stageTopMat = new THREE.MeshStandardMaterial({ color: 0x3a3f66, roughness: 0.42, metalness: 0.12 });
    const stageTop = new THREE.Mesh(new THREE.CylinderGeometry(STAGE_R - 0.05, STAGE_R - 0.05, 0.08, 56), stageTopMat);
    stageTop.position.set(0, STAGE_H - 0.03, STAGE_Z);
    hall.add(stageTop);
    /* 무대 위 벨벳 카펫 + 2중 금색 테두리 (2026-12-14 윤승 님 요청) */
    const stageCarpet = new THREE.Mesh(
      new THREE.CylinderGeometry(STAGE_R - 0.72, STAGE_R - 0.72, 0.06, 60),
      new THREE.MeshStandardMaterial({ color: 0xa11632, roughness: 0.90 })
    );
    stageCarpet.position.set(0, STAGE_H + 0.025, STAGE_Z);
    hall.add(stageCarpet);
    const stageCarpetRim = new THREE.Mesh(
      new THREE.TorusGeometry(STAGE_R - 0.72, 0.065, 10, 64),
      new THREE.MeshStandardMaterial({ color: 0xe8c266, metalness: 0.80, roughness: 0.28 })
    );
    stageCarpetRim.rotation.x = Math.PI / 2;
    stageCarpetRim.position.set(0, STAGE_H + 0.055, STAGE_Z);
    hall.add(stageCarpetRim);
    const stageCarpetInner = new THREE.Mesh(
      new THREE.TorusGeometry(STAGE_R - 1.35, 0.032, 8, 60),
      new THREE.MeshStandardMaterial({ color: 0xd9ae54, metalness: 0.75, roughness: 0.34 })
    );
    stageCarpetInner.rotation.x = Math.PI / 2;
    stageCarpetInner.position.set(0, STAGE_H + 0.055, STAGE_Z);
    hall.add(stageCarpetInner);
    const stageRim = new THREE.Mesh(new THREE.TorusGeometry(STAGE_R - 0.02, 0.13, 10, 80), matGoldHall);
    stageRim.rotation.x = Math.PI / 2;
    stageRim.position.set(0, STAGE_H + 0.02, STAGE_Z);
    hall.add(stageRim);
    /* 앞 계단 4단 — 무대 높이(1.75m)를 0.35m 씩 나눈다 */
    {
      const STEP_H = STAGE_H / 5;
      for (let i = 0; i < 4; i++) {
        const rr = STAGE_R + 0.3 + i * 0.34;
        const st = new THREE.Mesh(new THREE.CylinderGeometry(rr, rr + 0.22, STEP_H, 48, 1, false, Math.PI * 0.40, Math.PI * 0.62), matStage);
        st.position.set(0, STAGE_H - (i + 1) * STEP_H + STEP_H / 2, STAGE_Z);
        hall.add(st);
      }
    }

    /* 배경 — 별이 박힌 밤하늘 반원 벽 */
    {
      const c = makeCanvas(1024, 512);
      const g = c.getContext('2d');
      const grd = g.createLinearGradient(0, 0, 0, 512);
      /* 2026-12-17 pm5 윤승 님 "공연장 멀리서봐도 좀더 잘보이게" — 밤하늘 반원 벽이 어두운 밤하늘에
         묻히지 않도록 바탕(남보라·보랏빛)을 한 단계 환하게, 별 밀도·밝기도 살짝 올렸다. */
      grd.addColorStop(0, '#252d5c'); grd.addColorStop(0.6, '#34306e'); grd.addColorStop(1, '#4b3569');
      g.fillStyle = grd; g.fillRect(0, 0, 1024, 512);
      const R = mulberry32(2026);
      for (let i = 0; i < 300; i++) {
        const x = R() * 1024, y = R() * 512;
        const r = 0.8 + R() * 2.1;
        g.fillStyle = `rgba(255,${210 + Math.floor(R() * 45)},${170 + Math.floor(R() * 70)},${0.45 + R() * 0.55})`;
        g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
      }
      /* 큰 별 몇 개 */
      for (let i = 0; i < 14; i++) {
        const x = 60 + R() * 900, y = 40 + R() * 320, r = 5 + R() * 7;
        g.fillStyle = 'rgba(255,236,180,0.9)';
        g.beginPath();
        for (let k = 0; k < 10; k++) {
          const a = -Math.PI / 2 + (k * Math.PI) / 5;
          const rr = k % 2 ? r * 0.4 : r;
          const px = x + Math.cos(a) * rr, py = y + Math.sin(a) * rr;
          if (k === 0) g.moveTo(px, py); else g.lineTo(px, py);
        }
        g.closePath(); g.fill();
      }
      const t = tex(c);
      /* 무대 뒤쪽만 감싸는 반원 배경 (관객 쪽은 열린다) — 전광판을 키우면서 높이도 9.6 → 11.2m */
      const wallArc = 2.4;
      const wall = new THREE.Mesh(
        new THREE.CylinderGeometry(15.2, 15.2, 12.4, 48, 1, true, Math.PI - wallArc / 2, wallArc),
        new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide })
      );
      wall.position.set(0, 6.4, STAGE_Z);
      hall.add(wall);
      world.hallWall = wall;

      /* 2026-12-17 pm5 — 별빛 벽 상단 금빛 네온 라인 + 벽 뒤 은은한 글로우.
         밤에 멀리서 바라볼 때 공연장 윤곽(지붕선)이 한눈에 읽히게 하는 장치다.
         둘 다 조명이 아니라 emissive·스프라이트라 드로우콜만 +2, 조명 비용은 0. */
      const wallBand = new THREE.Mesh(
        new THREE.CylinderGeometry(15.24, 15.24, 0.36, 48, 1, true, Math.PI - wallArc / 2, wallArc),
        new THREE.MeshBasicMaterial({
          color: 0xffd489, transparent: true, opacity: 0.92,
          side: THREE.DoubleSide, toneMapped: false, depthWrite: false,
        })
      );
      wallBand.position.set(0, 12.28, STAGE_Z);
      hall.add(wallBand);
      /* 벽 바깥(무대 뒤)에 깔아 두는 따뜻한 헤일로 — 불투명한 벽이 가운데를 가려, 멀리서는
         공연장 실루엣 주변으로 번지는 빛무리로만 보인다(무대·전광판은 가리지 않는다). */
      const hallHalo = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTex, color: 0xffc98a, transparent: true, opacity: 0.5,
        blending: THREE.AdditiveBlending, depthWrite: false,
      }));
      hallHalo.position.set(0, 8.6, STAGE_Z - 16.8);
      hallHalo.scale.set(52, 34, 1);
      hall.add(hallHalo);
      world.hallHalo = hallHalo;
    }

    /* 양옆 벨벳 커튼 — 전광판 바깥쪽으로 넓혀 가리지 않게 */
    for (const s of [-1, 1]) {
      const cur = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.25, 8.8, 16, 1, true, 0, Math.PI * 1.2), matVelvet);
      cur.position.set(s * 12.6, 5.0, STAGE_Z - 3.0);
      cur.rotation.y = s * 0.6;
      hall.add(cur);
    }

    /* ---------- 무대 뒤 대형 LED 스크린 — 콘서트장 전용 (2026-12-14 윤승 님)
       "뒤에 전광판, 콘서트장 뒤에도 전광판 두어서 그 영상들 나오게 할 거야."
       · 광장 전광판(TV_CHANNELS)과는 완전히 별개 — 콘서트장 전용 화면이다.
       · 영상은 world.setConcertScreenSource('...mp4') 로 따로 지정한다(무음·반복 재생).
         → main.js 의 CONCERT_SCREEN_SRC 한 줄만 채우면 그 영상이 올라간다.
       · 아직 영상이 없으면 기본 무대 그래픽(12·21 HANEUM BIRTHDAY · 이퀄라이저)이 계속 흐른다.
       · 무대를 감싸는 곡면 — 2026-12-14 윤승 님 "전광판도 크게"로 폭 15.8m · 높이 8.9m,
         반지름 10.2m(별하늘 벽 10.4m 안쪽)으로 키웠다. 별이 테두리처럼 남는다.
         소리는 내지 않는다(광장 BGM·떼창과 겹치지 않게). */
    {
      const SW2 = 1024, SH2 = 576;
      const scrC = makeCanvas(SW2, SH2);
      const sg = scrC.getContext('2d');
      const R2 = mulberry32(20261221);
      const stars2 = [];
      for (let i = 0; i < 90; i++) stars2.push({ x: R2(), y: R2() * 0.8, r: 0.6 + R2() * 1.9, ph: R2() * 6.283, sp: 0.35 + R2() * 1.3 });
      const BARS = 36;
      const drawConcertIdle = (tt = 0) => {
        sg.clearRect(0, 0, SW2, SH2);
        const grd = sg.createLinearGradient(0, 0, 0, SH2);
        grd.addColorStop(0, '#0b1030'); grd.addColorStop(0.55, '#1a1447'); grd.addColorStop(1, '#2a1236');
        sg.fillStyle = grd; sg.fillRect(0, 0, SW2, SH2);
        /* 별이 천천히 깜빡인다 */
        for (const s2 of stars2) {
          const a = 0.20 + 0.75 * Math.abs(Math.sin(tt * s2.sp + s2.ph));
          sg.fillStyle = `rgba(255,236,190,${a.toFixed(3)})`;
          sg.beginPath(); sg.arc(s2.x * SW2, s2.y * SH2, s2.r, 0, 6.283); sg.fill();
        }
        /* 위에서 내려오는 조명 기둥 */
        for (let i = 0; i < 5; i++) {
          const x = ((i + 0.5) / 5) * SW2 + Math.sin(tt * 0.5 + i * 1.3) * 70;
          const g2 = sg.createLinearGradient(x, 0, x, SH2);
          g2.addColorStop(0, 'rgba(255,214,150,0.20)');
          g2.addColorStop(1, 'rgba(255,214,150,0)');
          sg.fillStyle = g2;
          sg.beginPath(); sg.moveTo(x - 24, 0); sg.lineTo(x + 24, 0); sg.lineTo(x + 120, SH2); sg.lineTo(x - 120, SH2); sg.closePath(); sg.fill();
        }
        /* 가운데 문구 — 무대 이름만 (2026-12-14 윤승 님 "크기 10%만 줄이고 좀 더 가운데로 옮겨줘") */
        sg.textAlign = 'center'; sg.textBaseline = 'middle';
        sg.fillStyle = 'rgba(255,230,176,0.97)';
        let fs2 = 92;
        sg.font = `bold ${fs2}px "Noto Sans KR", sans-serif`;
        while (fs2 > 36 && sg.measureText('HANEUM BIRTHDAY DREAM').width > SW2 * 0.78) {
          fs2 -= 3;
          sg.font = `bold ${fs2}px "Noto Sans KR", sans-serif`;
        }
        sg.shadowColor = 'rgba(255,214,140,0.55)';
        sg.shadowBlur = 24;
        sg.fillText('HANEUM BIRTHDAY DREAM', SW2 / 2, SH2 * 0.48);
        sg.shadowBlur = 0;
        /* 아래 이퀄라이저 */
        const bw = SW2 / BARS;
        for (let i = 0; i < BARS; i++) {
          const k = Math.abs(Math.sin(tt * 2.1 + i * 0.55)) * 0.6 + Math.abs(Math.sin(tt * 3.7 + i * 0.21)) * 0.4;
          const h = 12 + k * SH2 * 0.24;
          sg.fillStyle = `rgba(${200 + i * 1.4},${150 + i},${255 - i * 2},0.70)`;
          sg.fillRect(i * bw + 2, SH2 - h, bw - 4, h);
        }
      };
      drawConcertIdle(0);
      const scrTex2 = new THREE.CanvasTexture(scrC);
      scrTex2.colorSpace = THREE.SRGBColorSpace;
      scrTex2.needsUpdate = true;

      const SCR_W = 20.2, SCR_H = 11.2, SCR_R = 26.0, SCR_CY = 7.4;
      const scrGeo = new THREE.PlaneGeometry(SCR_W, SCR_H, 40, 1);
      {
        /* 판을 무대 뒤쪽에서 완만한 곡선으로 휜다 (중심은 -10.5, 별하늘 벽 r=15.2 보다 항상 앞쪽에 놓여 양옆이 절대 안 잘린다) */
        const pos = scrGeo.attributes.position;
        for (let i = 0; i < pos.count; i++) {
          const px = pos.getX(i);
          const a = px / SCR_R;
          pos.setXYZ(i, Math.sin(a) * SCR_R, pos.getY(i), (1 - Math.cos(a)) * SCR_R - 10.5);
        }
        pos.needsUpdate = true;
        scrGeo.computeVertexNormals();
      }
      const scrMat2 = new THREE.MeshBasicMaterial({ map: scrTex2, color: 0xffffff, toneMapped: false, fog: false });
      /* am28 — 2026-12-26 윤승 님 "콘서트장 전광판에도 비율에 맞게 임의로 자르지 말고 그 빈 구간, 빈 부분 넣어 줘. 지금 비율, 그 블러 부분 안 돼서 좀 찌그러진 것 같아."
         광장 전광판(am20)과 같은 GPU 셰이더 contain + 블러 여백 피팅. 영상 비율(4:3·3:2·세로형 등)이 이 화면 비율(20.2 : 11.2 ≈ 16:9)과 3% 넘게 다르면
         원본은 절대 자르지 않고 가운데 contain, 남는 좌우/상하 칸은 같은 영상 프레임을 부드럽게 블러·어둡게 깐 배경으로 채운다.
         16:9 영상과 기본 무대 그래픽(idle)은 예전처럼 꽉 채운다(fitOn=0). 색 공간: map_fragment 의 VideoTexture sRGB 디코드(DECODE_VIDEO_TEXTURE)를 csSample 안에서 그대로 해 준다. */
      const csScreenAspect = SCR_W / SCR_H;
      const csFit = {
        tvFitOn: { value: 0 },        // 1 = contain + 블러 사이드, 0 = 그대로 꽉 채우기
        tvVideoAspect: { value: csScreenAspect },
        tvScreenAspect: { value: csScreenAspect },
      };
      scrMat2.onBeforeCompile = (shader) => {
        shader.uniforms.tvFitOn = csFit.tvFitOn;
        shader.uniforms.tvVideoAspect = csFit.tvVideoAspect;
        shader.uniforms.tvScreenAspect = csFit.tvScreenAspect;
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <map_pars_fragment>', `#include <map_pars_fragment>
uniform float tvFitOn;
uniform float tvVideoAspect;
uniform float tvScreenAspect;
vec4 csSample( vec2 uv ) {
	vec4 c = texture2D( map, clamp( uv, vec2( 0.0 ), vec2( 1.0 ) ) );
	#ifdef DECODE_VIDEO_TEXTURE
		c = vec4( mix( pow( c.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), c.rgb * 0.0773993808, vec3( lessThanEqual( c.rgb, vec3( 0.04045 ) ) ) ), c.w );
	#endif
	return c;
}
vec3 csBlur( vec2 uv ) {
	vec3 c = csSample( uv ).rgb * 0.121;
	c += csSample( uv + vec2( 0.010, 0.0 ) ).rgb * 0.0856;
	c += csSample( uv - vec2( 0.010, 0.0 ) ).rgb * 0.0856;
	c += csSample( uv + vec2( 0.0, 0.010 ) ).rgb * 0.0856;
	c += csSample( uv - vec2( 0.0, 0.010 ) ).rgb * 0.0856;
	c += csSample( uv + vec2( 0.0071, 0.0071 ) ).rgb * 0.0856;
	c += csSample( uv - vec2( 0.0071, 0.0071 ) ).rgb * 0.0856;
	c += csSample( uv + vec2( 0.0071, -0.0071 ) ).rgb * 0.0856;
	c += csSample( uv - vec2( 0.0071, -0.0071 ) ).rgb * 0.0856;
	c += csSample( uv + vec2( 0.020, 0.0 ) ).rgb * 0.0301;
	c += csSample( uv - vec2( 0.020, 0.0 ) ).rgb * 0.0301;
	c += csSample( uv + vec2( 0.0, 0.020 ) ).rgb * 0.0301;
	c += csSample( uv - vec2( 0.0, 0.020 ) ).rgb * 0.0301;
	c += csSample( uv + vec2( 0.0165, 0.0165 ) ).rgb * 0.0184;
	c += csSample( uv - vec2( 0.0165, 0.0165 ) ).rgb * 0.0184;
	c += csSample( uv + vec2( 0.0165, -0.0165 ) ).rgb * 0.0184;
	c += csSample( uv - vec2( 0.0165, -0.0165 ) ).rgb * 0.0184;
	return c;
}`)
          .replace('#include <map_fragment>', `#ifdef USE_MAP
	vec4 sampledDiffuseColor;
	if ( tvFitOn > 0.5 ) {
		float fa = max( 0.05, tvVideoAspect ), sa = max( 0.05, tvScreenAspect );
		vec2 uv = vMapUv;
		vec2 bgUv;
		float fgMask;
		vec3 fg;
		if ( fa < sa ) {
			/* 4:3·3:2·세로 — 좌우에 블러 배경, 가운데는 높이를 꽉 채운 원본 */
			bgUv = vec2( uv.x, 0.5 + ( uv.y - 0.5 ) * ( fa / sa ) );
			float f = fa / sa;
			float c0 = 0.5 - f * 0.5;
			fgMask = smoothstep( c0 - 0.0016, c0 + 0.0016, uv.x ) * ( 1.0 - smoothstep( 1.0 - c0 - 0.0016, 1.0 - c0 + 0.0016, uv.x ) );
			fg = csSample( vec2( ( uv.x - c0 ) / f, uv.y ) ).rgb;
		} else {
			/* 이 화면(≈16:9)보다 넓은 영상 — 위아래 블러 배경, 가운데는 너비를 꽉 채운 원본 */
			bgUv = vec2( 0.5 + ( uv.x - 0.5 ) * ( sa / fa ), uv.y );
			float f = sa / fa;
			float c0 = 0.5 - f * 0.5;
			fgMask = smoothstep( c0 - 0.0016, c0 + 0.0016, uv.y ) * ( 1.0 - smoothstep( 1.0 - c0 - 0.0016, 1.0 - c0 + 0.0016, uv.y ) );
			fg = csSample( vec2( uv.x, ( uv.y - c0 ) / f ) ).rgb;
		}
		vec3 bg = csBlur( bgUv ) * 0.42;
		sampledDiffuseColor = vec4( mix( bg, fg, fgMask ), 1.0 );
	} else {
		sampledDiffuseColor = csSample( vMapUv );
	}
	diffuseColor *= sampledDiffuseColor;
#endif`);
      };
      scrMat2.customProgramCacheKey = () => 'concert-screen-fit-v1';
      const scrMesh = new THREE.Mesh(scrGeo, scrMat2);
      scrMesh.position.set(0, SCR_CY, STAGE_Z);
      scrMesh.receiveShadow = false;
      scrMesh.castShadow = false;
      scrMesh.name = 'concertStageScreen';
      hall.add(scrMesh);

      /* 2026-12-24 am7 — 콘서트장 영상 '끊김' 완화: 다음 편을 미리 버퍼링해 두는 숨은 <video> 1개.
         현재 영상이 끝나면(onEnded → setIndex) 미리 받아 둔 요소를 그대로 갈아끼워 로딩 공백을 줄인다. */
      let stageAniso = 8;
      try { stageAniso = Math.min(8, (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) ? renderer.capabilities.getMaxAnisotropy() : 8); } catch (e) {}
      /* am28 — 지금 올라온 영상의 실제 비율(videoWidth / videoHeight)이 화면 비율과 3% 넘게 다르면 contain + 블러 여백 피팅을 켠다.
         메타데이터 로드 · 첫 프레임(loadeddata) · 프리로드 <video> 교체 · 영상 크기 변경(resize) 때마다 갱신한다. */
      const updateStageFit = (v) => {
        try {
          const vw = Number(v && v.videoWidth) || 0, vh = Number(v && v.videoHeight) || 0;
          if (!(vw > 0 && vh > 0)) return;
          const va = vw / vh;
          csFit.tvVideoAspect.value = va;
          csFit.tvFitOn.value = (Math.abs(va / csScreenAspect - 1) > 0.03) ? 1 : 0;
        } catch (e) {}
      };
      const attachStageTex = (v) => {
        updateStageFit(v);
        if (scrRef.videoTex) { try { scrRef.videoTex.dispose(); } catch (e) {} scrRef.videoTex = null; }
        const vt = new THREE.VideoTexture(v);
        vt.colorSpace = THREE.SRGBColorSpace;
        vt.minFilter = THREE.LinearFilter;
        vt.magFilter = THREE.LinearFilter;
        vt.anisotropy = stageAniso;
        vt.generateMipmaps = false;
        scrRef.videoTex = vt;
        updateStageFit(v);
        scrMat2.map = vt;
        scrMat2.color.setHex(0xffffff);
        scrMat2.toneMapped = false;
        scrMat2.fog = false;
        scrMat2.needsUpdate = true;
        scrRef.usingVideo = true;
      };
      const makeStageVideo = (src) => {
        const v = document.createElement('video');
        v.src = src;
        v.loop = false;
        v.muted = true;
        v.defaultMuted = true;
        v.volume = 0;
        v.playsInline = true;
        v.setAttribute('playsinline', '');
        v.setAttribute('webkit-playsinline', '');
        v.setAttribute('aria-hidden', 'true');
        v.setAttribute('preload', 'auto');
        v.crossOrigin = 'anonymous';
        /* 🎚️ 2026-12-19 — "가끔 전광판 소리가 피치가 이상해" 대응: 항상 1배속·피치 보존. */
        try {
          v.defaultPlaybackRate = 1;
          v.playbackRate = 1;
          v.preservesPitch = true;
          if ('webkitPreservesPitch' in v) v.webkitPreservesPitch = true;
        } catch (e) {}
        v.addEventListener('ratechange', () => {
          try {
            if (v.playbackRate !== 1) v.playbackRate = 1;
            if (!v.preservesPitch) v.preservesPitch = true;
            if ('webkitPreservesPitch' in v && !v.webkitPreservesPitch) v.webkitPreservesPitch = true;
          } catch (e) {}
        });
        /* iOS 사파리는 뷰포트 밖 비디오를 저전력 쓰로틀하므로 뷰포트 안 2x2px 로 유지 */
        v.style.cssText = 'position:fixed;left:0;top:0;width:2px;height:2px;opacity:0.001;pointer-events:none;z-index:-1;';
        document.body.appendChild(v);
        v.addEventListener('loadeddata', () => {
          if (scrRef.video !== v) return;
          attachStageTex(v);
        });
        /* am28 — 메타데이터만 먼저 온 순간과 영상 해상도가 바뀐 순간에도 비율 피팅을 즉시 맞춘다 */
        v.addEventListener('loadedmetadata', () => {
          if (scrRef.video === v) updateStageFit(v);
        });
        v.addEventListener('resize', () => {
          if (scrRef.video === v) updateStageFit(v);
        });
        /* 조각/목록 재생 — 끝나면 자동으로 다음 영상으로 넘어가고 UI 도 갱신 */
        v.addEventListener('ended', () => {
          if (scrRef.video !== v) return;
          scrRef.startedAt = Date.now();
          /* 2026-12-23 — main.js 가 UTC 시계 동기화(onEnded)를 걸어 두면 그쪽이 다음 장면을 정한다 */
          if (typeof scrRef.onEnded === 'function') { try { scrRef.onEnded(); } catch (e) {} return; }
          if (scrRef.playlist && scrRef.playlist.length > 1) {
            const next = (scrRef.plIdx + 1) % scrRef.playlist.length;
            scrRef.plIdx = next;
            scrRef.setVideoSource(scrRef.playlist[next], Object.assign({}, scrRef.plOpts, { loop: false, startedAt: scrRef.startedAt }));
            if (scrRef.onChange) try { scrRef.onChange(); } catch (e) {}
          } else {
            try { v.currentTime = 0; v.play().catch(() => {}); } catch (e) {}
          }
        });
        return v;
      };
      /* 다음 편 미리 버퍼링 (재생은 하지 않는다 — 조용히 데이터만 받아 둔다) */
      const preloadStageNext = () => {
        try {
          const pl = scrRef.playlist || [];
          if (pl.length < 2 || scrRef.plIdx < 0) return;
          const nxt = (scrRef.plIdx + 1) % pl.length;
          const src = pl[nxt];
          if (src === scrRef.videoSrc) return;
          if (scrRef._pre && scrRef._pre.src === src) return;
          if (scrRef._pre) {
            try { scrRef._pre.v.pause(); } catch (e) {}
            if (scrRef._pre.v.parentNode) scrRef._pre.v.parentNode.removeChild(scrRef._pre.v);
            scrRef._pre = null;
          }
          const v = makeStageVideo(src);
          v.preload = 'auto';
          v.muted = true;
          v.volume = 0;
          try { v.load(); } catch (e) {}
          scrRef._pre = { src, idx: nxt, v };
        } catch (e) { scrRef._pre = null; }
      };
      const scrRef = {
        mesh: scrMesh, mat: scrMat2, canvas: scrC, ctx: sg, tex: scrTex2,
        draw: drawConcertIdle, lastDraw: -1, usingVideo: false, video: null, videoTex: null, videoSrc: '',
        playlist: [], plIdx: -1, plOpts: null, muted: true, onChange: null, onEnded: null, startedAt: 0, _pre: null,
        /* am28 — 콘서트장 무대 전광판 피팅 상태(검증용): fitOn=1 이면 4:3 등 비-16:9 영상을 원본 비율 그대로 + 블러 여백으로 표시 중 */
        videoFit: () => ({
          fitOn: csFit.tvFitOn.value === 1,
          videoAspect: +csFit.tvVideoAspect.value.toFixed(4),
          screenAspect: +csScreenAspect.toFixed(4),
          videoWidth: (scrRef.video && scrRef.video.videoWidth) || 0,
          videoHeight: (scrRef.video && scrRef.video.videoHeight) || 0,
        }),
        setMuted(m) {
          scrRef.muted = !!m;
          if (scrRef.video) {
            scrRef.video.muted = scrRef.muted;
            scrRef.video.defaultMuted = scrRef.muted;
            scrRef.video.volume = scrRef.muted ? 0 : 0.60;
            if (!scrRef.muted && scrRef.video.paused) { try { scrRef.video.play().catch(() => {}); } catch (e) {} }
          }
          if (scrRef.onChange) try { scrRef.onChange(); } catch (e) {}
        },
        setIndex(idx, startedAt = Date.now()) {
          const n = scrRef.playlist ? scrRef.playlist.length : 0;
          if (!n) return false;
          const next = ((idx % n) + n) % n;
          scrRef.plIdx = next;
          scrRef.startedAt = Number(startedAt) || Date.now();
          const ok = scrRef.setVideoSource(scrRef.playlist[next], Object.assign({}, scrRef.plOpts, { loop: n === 1, startedAt: scrRef.startedAt }));
          if (scrRef.onChange) try { scrRef.onChange(); } catch (e) {}
          return ok;
        },
        step(dir) { return scrRef.setIndex((scrRef.plIdx >= 0 ? scrRef.plIdx : 0) + (dir || 1)); },
        /* 🎚️ am61 — WebAudio(MediaElementSource) 재묶기용: 같은 소스·같은 UTC 위치로 새 <video> 요소를 만든다.
           MediaElementSource 는 한 엘리먼트당 한 번만 묶을 수 있어, AudioContext 를 새로 만들면(main.js rebuildAudioPipeline)
           이미 묶인 영상은 새 엘리먼트로 갈아끼운 뒤 새 컨텍스트에 다시 묶어야 한다. */
        rebuildVideo() {
          const src = scrRef.videoSrc;
          if (!src) return false;
          const wasLoop = !!(scrRef.video && scrRef.video.loop);
          const n = scrRef.playlist ? scrRef.playlist.length : 0;
          const loopOpt = n >= 1 ? (n === 1) : wasLoop;
          const opts = Object.assign({}, scrRef.plOpts || {}, { loop: loopOpt, startedAt: scrRef.startedAt || Date.now(), forceNew: true });
          return scrRef.setVideoSource(src, opts);
        },
        /* 여러 편을 순서대로 반복 — 채널 전환·음소거 해제 지원 */
        setPlaylist(list, opts) {
          const arr = (list || []).filter(Boolean);
          if (!arr.length) return false;
          scrRef.playlist = arr.slice();
          scrRef.plOpts = opts || {};
          if (opts && typeof opts.muted === 'boolean') scrRef.muted = opts.muted;
          scrRef.plIdx = 0;
          scrRef.startedAt = Date.now();
          const ok = scrRef.setVideoSource(arr[0], Object.assign({}, scrRef.plOpts, { loop: arr.length === 1 }));
          if (scrRef.onChange) try { scrRef.onChange(); } catch (e) {}
          return ok;
        },
        /* 콘서트장 전용 영상 올리기 — 광장 전광판과 상태를 섞지 않는다 */
        setVideoSource(src, opts) {
          const o = opts || {};
          if (!src) return false;
          /* 🎚️ am61 — forceNew: MediaElementSource 로 묶인 옛 엘리먼트를 버리고 새 <video> 를 만든다(같은 src·같은 위치로 이어 재생) */
          if (o.forceNew && scrRef.video) {
            const oldF = scrRef.video;
            try { oldF.pause(); } catch (e) {}
            if (oldF.parentNode) oldF.parentNode.removeChild(oldF);
            scrRef.video = null; scrRef.videoSrc = ''; scrRef.usingVideo = false;
          }
          const seekOff = o.startedAt ? Math.max(0, (Date.now() - o.startedAt) / 1000) : 0;
          if (scrRef.video && scrRef.videoSrc === src) {
            scrRef.video.muted = scrRef.muted;
            scrRef.video.volume = scrRef.muted ? 0 : 0.60;
            try { scrRef.video.playbackRate = 1; scrRef.video.defaultPlaybackRate = 1; scrRef.video.preservesPitch = true; if ('webkitPreservesPitch' in scrRef.video) scrRef.video.webkitPreservesPitch = true; } catch (e) {}
            if (seekOff > 1 && isFinite(scrRef.video.duration) && scrRef.video.duration > 0) {
              try { scrRef.video.currentTime = seekOff % scrRef.video.duration; } catch (e) {}
            }
            try { scrRef.video.play().catch(() => {}); } catch (e) {}
            return true;
          }
          const old = scrRef.video;
          let v = null, fromPre = false;
          const pre = scrRef._pre;
          if (pre && pre.src === src && pre.v && !pre.v.error) {
            v = pre.v; fromPre = true;
            scrRef._pre = null;
          } else {
            if (pre) {
              try { pre.v.pause(); } catch (e) {}
              if (pre.v.parentNode) pre.v.parentNode.removeChild(pre.v);
              scrRef._pre = null;
            }
            v = makeStageVideo(src);
          }
          v.loop = o.loop !== false;
          v.muted = scrRef.muted;
          v.defaultMuted = scrRef.muted;
          v.volume = scrRef.muted ? 0 : 0.60;
          try { v.playbackRate = 1; v.preservesPitch = true; if ('webkitPreservesPitch' in v) v.webkitPreservesPitch = true; } catch (e) {}
          if (fromPre) {
            /* 미리 받아 둔 영상 — 메타데이터가 이미 있으니 바로 시작 지점만 맞춘다 */
            if (seekOff > 1 && isFinite(v.duration) && v.duration > 0) {
              try { v.currentTime = seekOff % v.duration; } catch (e) {}
            }
          } else {
            v.addEventListener('loadedmetadata', () => {
              if (scrRef.video !== v) return;
              const so = scrRef.startedAt ? Math.max(0, (Date.now() - scrRef.startedAt) / 1000) : seekOff;
              if (so > 1 && isFinite(v.duration) && v.duration > 0) {
                try { v.currentTime = so % v.duration; } catch (e) {}
              }
            });
          }
          scrRef.video = v;
          scrRef.videoSrc = src;
          scrRef.usingVideo = false;              // 첫 프레임이 올 때까지는 기본 그래픽
          if (v.readyState >= 2) attachStageTex(v);   // 미리 받아 둔 영상은 첫 프레임이 이미 준비됨
          try { v.play().catch(() => {}); } catch (e) {}
          if (old && old !== v) { try { old.pause(); } catch (e) {} if (old.parentNode) old.parentNode.removeChild(old); }
          preloadStageNext();
          return true;
        },
        useIdle() {
          if (scrRef.video) { try { scrRef.video.pause(); } catch (e) {} if (scrRef.video.parentNode) scrRef.video.parentNode.removeChild(scrRef.video); }
          if (scrRef._pre) { try { scrRef._pre.v.pause(); } catch (e) {} if (scrRef._pre.v.parentNode) scrRef._pre.v.parentNode.removeChild(scrRef._pre.v); scrRef._pre = null; }
          scrRef.video = null; scrRef.videoSrc = ''; scrRef.usingVideo = false;
          csFit.tvFitOn.value = 0;                 // am28 — 기본 무대 그래픽은 예전처럼 꽉 차게
          csFit.tvVideoAspect.value = csScreenAspect;
          scrMat2.map = scrTex2;
          scrMat2.needsUpdate = true;
          drawConcertIdle(0);
          scrTex2.needsUpdate = true;
        },
      };

      world.concertScreen = scrRef;
      world.setConcertScreenSource = (src, opts) => scrRef.setVideoSource(src, opts);
      world.setConcertScreenPlaylist = (list, opts) => scrRef.setPlaylist(list, opts);
      world.clearConcertScreenSource = () => scrRef.useIdle();
    }

    /* 무대 위 곡 제목 판은 걷어냈다 (2026-12-14 윤승 님 — "무대 이름은 HANEUM BIRTHDAY DREAM 으로만").
       지금 부르는 곡은 떼창 곡 시트(UI)에서만 보여 준다. main.js 가 부르는 setConcertSong 은
       오류 없이 받아 두기만 한다(무대 전광판은 무대 이름 전용). */
    world.setConcertSong = (title, sub) => { world.concertSongNow = { title, sub }; };

    /* 스피커 스택 — 무대 양옆 */
    for (const s of [-1, 1]) {
      for (let k = 0; k < 2; k++) {
        const box = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.9, 1.3), new THREE.MeshStandardMaterial({ color: 0x1a1c26, roughness: 0.65 }));
        box.position.set(s * 12.5, 1.9 + k * 2.0, STAGE_Z + 1.2);
        hall.add(box);
        const cone = new THREE.Mesh(new THREE.CircleGeometry(0.5, 20), new THREE.MeshStandardMaterial({ color: 0x33384a, roughness: 0.5 }));
        cone.position.set(s * 12.5, 1.9 + k * 2.0, STAGE_Z + 1.87);
        hall.add(cone);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.05, 6, 20), matGoldHall);
        ring.position.set(s * 12.5, 1.9 + k * 2.0, STAGE_Z + 1.88);
        hall.add(ring);
      }
    }

    /* 무대 위 조명 트러스 + 스포트라이트 빔 (2026-12-14 윤승 님: 커진 전광판 윗부분 자막을 가리지 않게 y=13.6 으로 올림) */
    const beams = [];
    {
      const trussY = 13.6;
      const bar = new THREE.Mesh(new THREE.BoxGeometry(20.4, 0.28, 0.28), matTruss);
      bar.position.set(0, trussY, STAGE_Z + 1.6);
      hall.add(bar);
      /* 2026-12-17 pm5 — 조명 트러스 앞면 은은한 LED 라인. 밤에 멀리서 바라볼 때
         공연장 위쪽 윤곽을 잡아 주는 가장 큰 금빛 선이다(조명이 아니라 MeshBasic 1콜). */
      const trussLed = new THREE.Mesh(
        new THREE.BoxGeometry(20.4, 0.075, 0.075),
        new THREE.MeshBasicMaterial({ color: 0xfff0c4, toneMapped: false })
      );
      trussLed.position.set(0, trussY - 0.20, STAGE_Z + 1.77);
      hall.add(trussLed);
      const bar2 = new THREE.Mesh(new THREE.BoxGeometry(20.4, 0.28, 0.28), matTruss);
      bar2.position.set(0, trussY, STAGE_Z - 3.2);
      hall.add(bar2);
      const beamMat = new THREE.MeshBasicMaterial({
        map: glowTex, color: 0xffe3a8, transparent: true, opacity: 0.3,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
      });
      const spots = [
        [-6.2, 0xffd9a0], [-2.2, 0xd9c2ff], [2.2, 0xffc7dd], [6.2, 0xffe3b0],
      ];
      spots.forEach(([x, col], i) => {
        const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.38, 0.62, 12), matTruss);
        lamp.position.set(x, trussY - 0.35, STAGE_Z + 1.6);
        lamp.rotation.x = -0.28;
        hall.add(lamp);
        const gear = new THREE.Mesh(new THREE.SphereGeometry(0.42, 14, 10), new THREE.MeshStandardMaterial({ color: 0xfff4d8, emissive: col, emissiveIntensity: 1.5, roughness: 0.4 }));
        gear.position.set(x, trussY - 0.6, STAGE_Z + 1.72);
        hall.add(gear);
        /* 빛줄기 원뿔(beam)은 무대 전광판 화면을 가려서 제거함 (2026-12-14 윤승 님 요청) */
      });
      /* 무대·객석 따뜻한 조명 — 2026-12-16 렉 최적화로 5개 → 3개(무대 1 + 객석 2).
         나머지 무대 네온·램프는 emissive 라서 콘서트장 분위기는 그대로다. */
      const l1 = new THREE.PointLight(0xffd9a0, 46, 30, 2);
      l1.position.set(-1.0, 8.8, STAGE_Z + 2.4);
      hall.add(l1);
      /* 객석 조명 — 12/21 밤 콘서트에서도 밤비즈 얼굴과 옷이 보이도록 (밤하늘 사이클과 무관하게) */
      const a1 = new THREE.PointLight(0xffe2b8, 66, 40, 2);
      a1.position.set(0, 9.6, STAGE_Z + 12.0);
      hall.add(a1);
      const a2 = new THREE.PointLight(0xffd9c0, 56, 36, 2);
      a2.position.set(0, 8.6, STAGE_Z + 20.0);
      hall.add(a2);
    }

    /* 무대 위 마이크 스탠드 + 바닥 무대 조명(스포트라이트 & 네온 엣지) */
    {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 1.5, 8), matTruss);
      pole.position.set(0, 2.35, STAGE_Z + 1.6);
      hall.add(pole);
      const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.5, 8), matTruss);
      arm.position.set(0, 3.05, STAGE_Z + 1.8);
      arm.rotation.x = Math.PI / 2 - 0.3;
      hall.add(arm);
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), new THREE.MeshStandardMaterial({ color: 0xd8dce8, metalness: 0.8, roughness: 0.3 }));
      head.position.set(0, 3.14, STAGE_Z + 2.05);
      hall.add(head);

      const floorSpotCols = [0xffd9a0, 0xd9c2ff, 0xffc7dd, 0x9fe6ff];
      [-6.4, -2.4, 2.4, 6.4].forEach((sx, si) => {
        const fBase = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 0.14, 12), matTruss);
        fBase.position.set(sx, STAGE_H + 0.08, STAGE_Z + 8.6);
        hall.add(fBase);
        const fLens = new THREE.Mesh(
          new THREE.SphereGeometry(0.18, 12, 10),
          new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: floorSpotCols[si % floorSpotCols.length], emissiveIntensity: 1.8, roughness: 0.2 })
        );
        fLens.position.set(sx, STAGE_H + 0.18, STAGE_Z + 8.5);
        hall.add(fLens);
      });
      for (let li = -4; li <= 4; li++) {
        const ang = li * 0.24;
        const lx = Math.sin(ang) * (STAGE_R - 0.18);
        const lz = STAGE_Z + Math.cos(ang) * (STAGE_R - 0.18);
        const led = new THREE.Mesh(
          new THREE.SphereGeometry(0.11, 8, 8),
          new THREE.MeshStandardMaterial({ color: 0xffeaa7, emissive: 0xffd269, emissiveIntensity: 1.6, roughness: 0.25 })
        );
        led.position.set(lx, STAGE_H + 0.06, lz);
        hall.add(led);
      }
    }

    /* 관객석 — 1~3열은 스탠딩 벤치(3겹 원호), 4열(뒤쪽 열)은 서로 다닥다닥 이어진 고급 벨벳 소파석 (2026-12-14 윤승 님 요청) */
    const concertChairGrp = new THREE.Group();
    const concertSofaIdx = world.sofas.length;
    concertChairGrp.userData.sofaIdx = concertSofaIdx;
    const concertSeatIndices = [];
    hall.add(concertChairGrp);
    const [stageWx, stageWz] = hallWorld(0, STAGE_Z * 0.88);

    /* 1·2·3열 (스탠딩/벤치 구역 — 3겹) */
    for (let row = 0; row < 3; row++) {
      const rad = 13.5 + row * 3.7;               // 1열: 13.5m, 2열: 17.2m, 3열: 20.9m
      const arcLen = Math.PI * 0.75;
      const benchMat = new THREE.MeshStandardMaterial({ color: row % 2 ? 0xe9f0fb : 0xdae6f8, roughness: 0.78 });
      const bench = new THREE.Mesh(new THREE.TorusGeometry(rad, 0.34, 10, 64, arcLen), benchMat);
      bench.rotation.x = Math.PI / 2;
      bench.rotation.z = Math.PI * 0.5 - arcLen * 0.5;
      bench.position.set(0, 0.86 + row * 0.04, STAGE_Z);
      hall.add(bench);
      const bRim = new THREE.Mesh(new THREE.TorusGeometry(rad, 0.055, 6, 64, arcLen), matGoldHall);
      bRim.rotation.x = Math.PI / 2;
      bRim.rotation.z = Math.PI * 0.5 - arcLen * 0.5;
      bRim.position.set(0, 1.2 + row * 0.04, STAGE_Z);
      hall.add(bRim);
      /* 벤치 다리 */
      for (let k = 0; k <= 5; k++) {
        const aa = (Math.PI * 0.5 - arcLen * 0.5) + (k / 5) * arcLen;
        const lx = Math.cos(aa) * rad, lz = Math.sin(aa) * rad;
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, 0.5, 6), matTruss);
        leg.position.set(lx, 0.62, STAGE_Z + lz);
        hall.add(leg);
      }
    }

    /* 4열 (뒤로 한 줄 더 뺀 의자석 · 서로 다닥다닥 이어진 32석 원호 벨벳 소파 형태) */
    {
      const rad4 = 24.6;                          // 3열(20.9m)보다 한 줄 뒤로(24.6m, 마당 27.5m 안쪽)
      const seatCount = 32;
      const seatW = 0.94;                         // 좌석 1개 폭 (m)
      const spanRad = (seatCount * seatW) / rad4; // 중앙 기준 호 각도 (약 70도)
      const sofaBaseMat = new THREE.MeshStandardMaterial({ color: 0x5a1122, roughness: 0.92 });
      const sofaCushMat = new THREE.MeshStandardMaterial({ color: 0x9b1d34, roughness: 0.88 });
      const sofaBackMat = new THREE.MeshStandardMaterial({ color: 0x82162a, roughness: 0.86 });

      for (let ci = 0; ci < seatCount; ci++) {
        const aa = (Math.PI * 0.5 - spanRad * 0.5) + ((ci + 0.5) / seatCount) * spanRad;
        const lx = Math.cos(aa) * rad4, lz = Math.sin(aa) * rad4;
        const seg = new THREE.Group();
        seg.position.set(lx, 0.50, STAGE_Z + lz);
        seg.rotation.y = Math.atan2(-lx, -lz);
        seg.userData.sofaIdx = concertSofaIdx;

        /* 다리 4개 */
        for (const [dx, dz] of [[-0.40, -0.32], [0.40, -0.32], [-0.40, 0.32], [0.40, 0.32]]) {
          const cLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.32, 6), matTruss);
          cLeg.position.set(dx, 0.16, dz);
          seg.add(cLeg);
        }
        /* 좌판 하부 베이스 (서로 빈틈없이 맞닿아 이어진다) */
        const sBase = new THREE.Mesh(new THREE.BoxGeometry(seatW + 0.04, 0.24, 0.86), sofaBaseMat);
        sBase.position.set(0, 0.40, 0.02);
        seg.add(sBase);
        /* 푹신한 벨벳 방석 쿠션 (도톰하고 부드러운 라운딩) */
        const sCush = new THREE.Mesh(new THREE.BoxGeometry(seatW - 0.02, 0.18, 0.82), sofaCushMat);
        sCush.position.set(0, 0.57, 0.03);
        seg.add(sCush);
        /* 등받이 (연속된 고급 영화관·오페라 극장 소파) */
        const sBack = new THREE.Mesh(new THREE.BoxGeometry(seatW + 0.04, 0.86, 0.20), sofaBackMat);
        sBack.position.set(0, 1.02, -0.34);
        seg.add(sBack);
        /* 등받이 상단 골드 라인 */
        const sTopRim = new THREE.Mesh(new THREE.BoxGeometry(seatW + 0.05, 0.06, 0.22), matGoldHall);
        sTopRim.position.set(0, 1.46, -0.34);
        seg.add(sTopRim);

        /* 양쪽 끝자리(0번·마지막 번)에만 우아한 소파 엔드 팔걸이 */
        if (ci === 0 || ci === seatCount - 1) {
          const side = ci === 0 ? -1 : 1;
          const arm = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.32, 0.84), sofaBackMat);
          arm.position.set(side * (seatW * 0.5 - 0.02), 0.76, 0.02);
          seg.add(arm);
          const armGold = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.05, 0.86), matGoldHall);
          armGold.position.set(side * (seatW * 0.5 - 0.02), 0.93, 0.02);
          seg.add(armGold);
        } else {
          /* 좌석 사이 콤팩트 미니 팔걸이(골드 팁) */
          const armMid = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.16, 0.44), matGoldHall);
          armMid.position.set(seatW * 0.5, 0.68, 0.04);
          seg.add(armMid);
        }

        concertChairGrp.add(seg);

        const [wx, wz] = hallWorld(lx * 0.88, (STAGE_Z + lz) * 0.88);
        const seatYaw = Math.atan2(stageWx - wx, stageWz - wz);
        const idx = world.sofaSeats.length;
        world.sofaSeats.push({
          sofa: concertSofaIdx,
          seat: ci,
          pos: new THREE.Vector3(wx, hy + 0.48 * 0.88, wz),
          sitY: hy + 1.10 * 0.88,
          yaw: seatYaw,
          concert: true,
        });
        concertSeatIndices.push(idx);
      }
      world.sofas.push({
        group: concertChairGrp,
        pos: new THREE.Vector3(stageWx, hy, stageWz),
        yaw: HALL.yaw + Math.PI,
        seats: concertSeatIndices,
        concert: true,
      });
      world.concertSofaSeatCount = seatCount;
      world.concertSofaSpanRad = spanRad;
    }

    /* 입구 쪽 금빛 기둥 + 객석 위로 걸린 현수막 (가운데 시야는 비워 둔다) */
    {
      const BZ = 17.5, BX = 18.5;
      for (const sx of [-1, 1]) {
        const pil = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 7.2, 14), matDeck);
        pil.position.set(sx * BX, 3.6, BZ);
        hall.add(pil);
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.42, 14, 10), matGoldHall);
        cap.position.set(sx * BX, 7.26, BZ);
        hall.add(cap);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.05, 6, 20), matGoldHall);
        ring.rotation.x = Math.PI / 2;
        ring.position.set(sx * BX, 6.8, BZ);
        hall.add(ring);
      }

      const c = makeCanvas(1024, 200);
      const g = c.getContext('2d');
      const signTex = tex(c);
      function drawConcertBanner(titleText, chNum) {
        g.clearRect(0, 0, 1024, 200);
        /* 네이비 밤하늘 그라데이션 바탕 */
        const bgGrad = g.createLinearGradient(0, 0, 0, 200);
        bgGrad.addColorStop(0, '#0d1832');
        bgGrad.addColorStop(1, '#060a14');
        g.fillStyle = bgGrad;
        g.beginPath(); g.roundRect(6, 6, 1012, 188, 24); g.fill();
        g.strokeStyle = 'rgba(255,230,160,0.85)'; g.lineWidth = 4;
        g.beginPath(); g.roundRect(6, 6, 1012, 188, 24); g.stroke();

        /* 반짝이는 별가루 · 눈송이 */
        g.fillStyle = 'rgba(255,255,255,0.7)';
        [[42, 40, 3], [82, 140, 2], [140, 60, 4], [880, 50, 3], [940, 130, 4], [970, 70, 2]].forEach(([x, y, r]) => {
          g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
        });
        /* ✦ 심볼 */
        g.fillStyle = '#ffeaa7';
        g.font = '22px sans-serif';
        g.textAlign = 'center';
        g.textBaseline = 'middle';
        g.fillText('✦', 110, 120);
        g.fillText('✦', 910, 80);

        /* 공식 타이틀: Haneum\'s (필기체) + Birthday Dream (클래식 세리프) */
        g.textAlign = 'center';
        g.fillStyle = '#ffffff';
        g.shadowColor = 'rgba(255, 255, 255, 0.75)';
        g.shadowBlur = 14;

        /* Haneum\'s */
        g.font = 'italic 400 68px "Great Vibes", cursive, serif';
        g.fillText("Haneum's", 512, 70);

        /* Birthday Dream */
        g.font = 'bold 52px "Playfair Display", Georgia, serif';
        g.fillText('Birthday Dream', 512, 138);

        g.shadowBlur = 0; // 그림자 초기화

        /* 작은 날짜 서브텍스트 */
        g.font = '600 13px "Noto Sans KR", sans-serif';
        g.fillStyle = 'rgba(255, 235, 180, 0.88)';
        g.letterSpacing = '3px';
        g.fillText('2026 JANG HANEUM FAN-CON · 12.20', 512, 178);
        g.letterSpacing = '0px';

        /* CH 번호가 있으면 우측 상단에 콤팩트한 골드 뱃지 */
        if (chNum) {
          g.fillStyle = '#ffe066';
          g.beginPath(); g.roundRect(836, 18, 140, 44, 12); g.fill();
          g.fillStyle = '#0b1730';
          g.textAlign = 'center';
          g.font = 'bold 22px "Noto Sans KR", sans-serif';
          g.fillText(String(chNum), 906, 40);
        }
        signTex.needsUpdate = true;
      }
      drawConcertBanner('HANEUM BIRTHDAY DREAM', '');
      world.setConcertBanner = drawConcertBanner;
      /* 현수막은 무대 위 높이 — 조명 트러스 위쪽(y=14.5)으로 올려 시야와 겹치지 않게 */
      const sign = new THREE.Mesh(new THREE.PlaneGeometry(13.5, 2.65), new THREE.MeshBasicMaterial({ map: signTex, transparent: true, toneMapped: false, depthWrite: false }));
      sign.position.set(0, 14.5, STAGE_Z + 4.6);
      sign.renderOrder = 4;
      hall.add(sign);
      const hang1 = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.6, 6), matTruss);
      hang1.position.set(-5.9, 15.3, STAGE_Z + 4.6);
      hall.add(hang1);
      const hang2 = hang1.clone();
      hang2.position.x = 5.9;
      hall.add(hang2);
    }

    /* 마당 둘레 램프 6개 */
    for (let i = 0; i < 6; i++) {
      /* 입구(로컬 +z, 각도 π/2) 정면에 램프 기둥이 서지 않도록 살짝 돌린다 (2026-12-14) */
      const a = (i / 6) * Math.PI * 2 + 1.05;
      const px = Math.cos(a) * 21.2, pz = Math.sin(a) * 21.2;
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 2.6, 8), matLog);
      post.position.set(px, 1.3, pz);
      hall.add(post);
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 10), new THREE.MeshStandardMaterial({ color: 0xfff1cf, emissive: 0xffc978, emissiveIntensity: 2.5 }));
      lamp.position.set(px, 2.72, pz);
      hall.add(lamp);
      const gw = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xffcf90, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false }));
      gw.position.set(px, 2.72, pz);
      gw.scale.set(2.1, 2.1, 1);
      hall.add(gw);
    }

    world.concertHall = hall;
    /* 무대 로컬 좌표 프레임 — hall 의 자식(밴드 세션)은 hall.scale(0.88) 이 자동 적용되므로 unscaled 로컬 좌표를 넘긴다 */
    world.concertStageLocal = { x: 0, z: STAGE_Z, y: STAGE_H + 0.05, r: STAGE_R };
    world.concertStageR = STAGE_R * 0.88;
    world.concertHallPos = new THREE.Vector3(HALL.x, hy, HALL.z);
    world.concertYaw = HALL.yaw;
    /* 입구에서 무대로 향하는 방향 (main.js 가 플레이어·카메라 방향을 이 값으로 맞춘다) */
    world.concertFacingYaw = HALL.yaw + Math.PI;
    /* 마당 원판 — 이 반경 안은 원판 위(0.48m 높이)를 걷고, 이 반경 밖은 눈 위를 걷는다 */
    world.concertDeckR = 27.5 * 0.88;
    world.concertDeckH = 0.48 * 0.88;
    {
      const [sx, sz] = hallWorld(0, STAGE_Z * 0.88);
      world.concertStagePos = new THREE.Vector3(sx, hy + STAGE_H * 0.88 + 0.02, sz);
      const [ex, ez] = hallWorld(0, 20.5 * 0.88);   // 무대 앞 객석(최대 z 13.0) 뒤 — 입구에서 무대가 한눈에 보이는 자리
      world.concertEntryPos = new THREE.Vector3(ex, hy, ez);
    }
    world.concertExitPos = new THREE.Vector3(2.0, groundHeight(2.0, 10.2), 10.2);
    world.concertOn = false;
    world.concertBeams = beams;
    world.setConcertMode = (on) => {
      const v = !!on;
      /* 콘서트장이 켜지면 자리가 겹치는 눈오리 경기장 표식을 잠시 숨긴다 (2026-12-14) */
      if (world.setDuckArenaVisible) world.setDuckArenaVisible(!v);
      if (v === world.concertOn) { hall.visible = v; return; }
      world.concertOn = v;
      hall.visible = v;
      world.colliders = world.colliders.filter((c2) => !c2.hall);
      if (v) {
        /* 무대 위로는 올라가지 않는다 — 무대 원판(r 11.3) + 여유.
           2026-12-14 윤승 님 — "여기 안뚫리게 충돌방지해줘 점프해서 넘어가게"
           단상 턱(clear: 0.85m)에 충돌을 걸어, 걸어갈 때는 몸이 안 뚫리고
           스페이스바/점프로 발이 단상 위로 훌쩍 뜰 때만 무대로 넘어갈 수 있게 한다. */
        world.colliders.push({
          type: 'circle',
          x: world.concertStagePos.x,
          z: world.concertStagePos.z,
          r: (world.concertStageLocal ? world.concertStageLocal.r : 11.3) + 0.15,
          hall: true,
          clear: 0.85,
        });
        /* 3겹 객석 벤치 — 걸어가면 뚫리지 않고, 점프(clear: 0.45m)로 뛰어넘을 수 있다 */
        for (let row = 0; row < 3; row++) {
          const rad = (13.5 + row * 3.7) * 0.88;
          const arcLen = Math.PI * 0.75;
          const segs = 14;
          const segLen = (rad * arcLen) / segs;
          for (let k = 0; k < segs; k++) {
            const aa = (Math.PI * 0.5 - arcLen * 0.5) + ((k + 0.5) / segs) * arcLen;
            const lx = Math.cos(aa) * rad;
            const lz = STAGE_Z * 0.88 + Math.sin(aa) * rad;
            const [wx, wz] = hallWorld(lx, lz);
            world.colliders.push({
              type: 'box',
              x: wx,
              z: wz,
              hw: segLen * 0.54,
              hd: 0.42 * 0.88,
              rot: HALL.yaw + (aa - Math.PI * 0.5),
              hall: true,
              clear: 0.45,
            });
          }
        }
        /* 4열 벨벳 소파석 — 걸어가면 뚫리지 않고, 점프(clear: 0.45m)로 뛰어넘을 수 있다 */
        {
          const rad4 = 24.6 * 0.88;
          const spanRad4 = world.concertSofaSpanRad || ((32 * 0.94) / 24.6);
          const segs4 = 16;
          const segLen4 = (rad4 * spanRad4) / segs4;
          for (let k = 0; k < segs4; k++) {
            const aa = (Math.PI * 0.5 - spanRad4 * 0.5) + ((k + 0.5) / segs4) * spanRad4;
            const lx = Math.cos(aa) * rad4;
            const lz = STAGE_Z * 0.88 + Math.sin(aa) * rad4;
            const [wx, wz] = hallWorld(lx, lz);
            world.colliders.push({
              type: 'box',
              x: wx,
              z: wz,
              hw: segLen4 * 0.54,
              hd: 0.52 * 0.88,
              rot: HALL.yaw + (aa - Math.PI * 0.5),
              hall: true,
              clear: 0.45,
            });
          }
        }
        /* 2026-12-14 윤승 님 — "공연장 바깥으로 안나가지네"
           탁 트인 야외 공연장 마당이므로 보이지 않는 둘레 벽(RING_N)은 두지 않고 어느 방향으로든 자유롭게 드나들 수 있게 한다.
           무대 뒤쪽 반원 벽 뒤로만 빠져나가지 않도록 무대 뒤쪽만 막아 둔다. */
      }
    };
  }

  /* ============================================================ 🦌🎁 크리스마스 루돌프 & 하늘 썰매 (2026-12-24~25 자동)
     윤승 님: "크리스마스에는 산타돌아다니게하자 / 선물 가득 실은 루돌프 돌아다니고 날아타니구"
     1) 하늘: 트리 상공(y=21.5)을 선회 비행하는 산타 + 선물 한가득 루돌프 썰매 + 금빛 별가루 트레일
     2) 땅: 광장 눈밭을 아장아장 산책하는 선물 상자 가득 실은 루돌프 */
  world.xmasOn = false;
  const xmasGroup = new THREE.Group();
  xmasGroup.visible = false;
  scene.add(xmasGroup);

  function buildGiftPile(count, spread, baseH) {
    const gp = new THREE.Group();
    const boxCols = [0xe63946, 0x2a9d8f, 0xf4a261, 0x457b9d, 0xe9c46a, 0xc77dff, 0xff758f];
    const ribMat = new THREE.MeshStandardMaterial({ color: 0xffe066, metalness: 0.7, roughness: 0.25 });
    for (let i = 0; i < count; i++) {
      const w = 0.28 + (i % 3) * 0.08;
      const h = 0.22 + ((i + 1) % 3) * 0.07;
      const d = 0.28 + ((i + 2) % 3) * 0.07;
      const box = new THREE.Group();
      const bMesh = new THREE.Mesh(
        new THREE.BoxGeometry(w, h, d),
        new THREE.MeshStandardMaterial({ color: boxCols[i % boxCols.length], roughness: 0.55 })
      );
      bMesh.castShadow = true;
      box.add(bMesh);
      const r1 = new THREE.Mesh(new THREE.BoxGeometry(w + 0.02, h + 0.02, 0.045), ribMat);
      const r2 = new THREE.Mesh(new THREE.BoxGeometry(0.045, h + 0.02, d + 0.02), ribMat);
      box.add(r1, r2);
      const ang = (i / count) * Math.PI * 2 + i * 0.4;
      const rr = (i % 2 === 0 ? 0.45 : 0.9) * spread;
      const layer = Math.floor(i / 5);
      box.position.set(Math.cos(ang) * rr * 0.65, baseH + layer * 0.26 + h / 2, Math.sin(ang) * rr * 0.75);
      box.rotation.set((i % 3 - 1) * 0.08, ang, ((i + 1) % 3 - 1) * 0.08);
      gp.add(box);
    }
    return gp;
  }

  function buildCuteRudolph(scaleVal = 1.0) {
    const rudolph = new THREE.Group();
    const rFur = new THREE.MeshStandardMaterial({ color: 0x824c2b, roughness: 0.72 });
    const rBelly = new THREE.MeshStandardMaterial({ color: 0xe8cfb4, roughness: 0.8 });
    const rHoof = new THREE.MeshStandardMaterial({ color: 0x1e1815, roughness: 0.5 });
    const rHarness = new THREE.MeshStandardMaterial({ color: 0xb81d2a, roughness: 0.48 });
    const rGold = new THREE.MeshStandardMaterial({ color: 0xffd25a, metalness: 0.85, roughness: 0.22 });
    const rNose = new THREE.MeshStandardMaterial({ color: 0xff2233, emissive: 0xff1122, emissiveIntensity: 1.5, roughness: 0.2 });

    const rTorso = new THREE.Mesh(new THREE.CapsuleGeometry(0.28, 0.56, 6, 12), rFur);
    rTorso.rotation.x = Math.PI / 2;
    rTorso.position.set(0, 0.68, -0.04);
    rTorso.castShadow = true;
    rudolph.add(rTorso);

    const rBel = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 8), rBelly);
    rBel.scale.set(0.82, 0.72, 1.45);
    rBel.position.set(0, 0.58, 0.02);
    rudolph.add(rBel);

    const rNeck = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.24, 0.5, 10), rFur);
    rNeck.position.set(0, 0.96, 0.36);
    rNeck.rotation.x = 0.42;
    rNeck.castShadow = true;
    rudolph.add(rNeck);

    const rLegs = [];
    for (const lx of [-0.17, 0.17]) {
      for (const lz of [-0.28, 0.24]) {
        const legPivot = new THREE.Group();
        legPivot.position.set(lx, 0.54, lz);
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.052, 0.48, 8), rFur);
        leg.position.y = -0.24;
        leg.castShadow = true;
        legPivot.add(leg);
        const hoof = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.06, 0.07, 8), rHoof);
        hoof.position.y = -0.5;
        legPivot.add(hoof);
        rudolph.add(legPivot);
        rLegs.push({ mesh: legPivot, phase: (lz > 0 ? 0 : Math.PI) + (lx > 0 ? 0 : Math.PI * 0.5) });
      }
    }

    const rHead = new THREE.Group();
    rHead.position.set(0, 1.22, 0.5);
    const headMesh = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 10), rFur);
    headMesh.scale.set(0.92, 0.96, 1.18);
    rHead.add(headMesh);
    const snout = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), rBelly);
    snout.position.set(0, -0.04, 0.22);
    rHead.add(snout);
    const nose = new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 10), rNose);
    nose.position.set(0, 0.01, 0.34);
    rHead.add(nose);
    const eyeMat = new THREE.MeshBasicMaterial({ color: 0x111111 });
    for (const side of [-1, 1]) {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.036, 8, 8), eyeMat);
      eye.position.set(side * 0.13, 0.07, 0.19);
      rHead.add(eye);
      const ear = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.18, 7), rFur);
      ear.position.set(side * 0.21, 0.12, -0.02);
      ear.rotation.z = -side * 0.85;
      rHead.add(ear);
      const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.03, 0.44, 6), rGold);
      ant.position.set(side * 0.14, 0.36, -0.02);
      ant.rotation.z = -side * 0.35;
      rHead.add(ant);
      const antB = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.02, 0.22, 6), rGold);
      antB.position.set(side * 0.22, 0.45, 0.04);
      antB.rotation.z = -side * 0.75;
      rHead.add(antB);
    }
    rudolph.add(rHead);

    const collar = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.048, 8, 18), rHarness);
    collar.rotation.x = Math.PI / 2 + 0.32;
    collar.position.set(0, 0.82, 0.28);
    rudolph.add(collar);
    const bell = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 8), rGold);
    bell.position.set(0, 0.72, 0.48);
    rudolph.add(bell);

    const saddle = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.12, 0.48), rHarness);
    saddle.position.set(0, 0.92, -0.06);
    rudolph.add(saddle);

    rudolph.scale.setScalar(scaleVal);
    return { group: rudolph, legs: rLegs, head: rHead, nose };
  }

  /* 1) 하늘 산타 루돌프 썰매 */
  const skySledGroup = new THREE.Group();
  const skySledMatRed = new THREE.MeshStandardMaterial({ color: 0xc1121f, roughness: 0.4, metalness: 0.15 });
  const skySledMatGold = new THREE.MeshStandardMaterial({ color: 0xffd166, metalness: 0.85, roughness: 0.2 });
  const sledBody = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.55, 2.2), skySledMatRed);
  sledBody.position.set(0, 0.45, -1.2);
  skySledGroup.add(sledBody);
  for (const sx of [-0.62, 0.62]) {
    const runner = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 2.8, 8), skySledMatGold);
    runner.rotation.x = Math.PI / 2;
    runner.position.set(sx, 0.05, -1.1);
    skySledGroup.add(runner);
  }
  const santa = new THREE.Group();
  santa.position.set(0, 0.75, -0.75);
  const sCoat = new THREE.Mesh(new THREE.ConeGeometry(0.36, 0.72, 12), skySledMatRed);
  sCoat.position.y = 0.36;
  santa.add(sCoat);
  const sHead = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 10), new THREE.MeshStandardMaterial({ color: 0xffd6ba, roughness: 0.7 }));
  sHead.position.y = 0.82;
  santa.add(sHead);
  const sBeard = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.32, 10), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 }));
  sBeard.rotation.x = Math.PI;
  sBeard.position.set(0, 0.68, 0.14);
  santa.add(sBeard);
  const sHat = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.42, 12), skySledMatRed);
  sHat.position.set(0, 1.08, -0.02);
  sHat.rotation.x = -0.22;
  santa.add(sHat);
  const sPom = new THREE.Mesh(new THREE.SphereGeometry(0.07, 8, 8), new THREE.MeshStandardMaterial({ color: 0xffffff }));
  sPom.position.set(0, 1.26, -0.07);
  santa.add(sPom);
  skySledGroup.add(santa);

  const skyGifts = buildGiftPile(10, 0.55, 0.72);
  skyGifts.position.set(0, 0, -1.65);
  skySledGroup.add(skyGifts);

  const skyRud1 = buildCuteRudolph(0.95);
  skyRud1.group.position.set(-0.55, 0, 1.4);
  const skyRud2 = buildCuteRudolph(0.95);
  skyRud2.group.position.set(0.55, 0, 1.4);
  skySledGroup.add(skyRud1.group, skyRud2.group);

  skySledGroup.scale.setScalar(1.35);
  xmasGroup.add(skySledGroup);

  const skyTrail = [];
  for (let i = 0; i < 16; i++) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({
      color: i % 2 === 0 ? 0xffe066 : 0xff99cc,
      transparent: true,
      opacity: 0,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }));
    sp.scale.setScalar(0.8);
    xmasGroup.add(sp);
    skyTrail.push({ sp, life: i * 0.1, max: 1.6 });
  }

  /* 2) 땅(눈밭) 산책 선물 가득 루돌프 */
  const gRud = buildCuteRudolph(1.38);
  const gGifts = buildGiftPile(7, 0.34, 0.96);
  gGifts.position.set(0, 0, -0.1);
  gRud.group.add(gGifts);
  const xmasGroundPos = new THREE.Vector3(12, 0, 14);
  gRud.group.position.copy(xmasGroundPos);
  xmasGroup.add(gRud.group);

  world.xmasRudolph = gRud.group;
  world.xmasGroundPos = xmasGroundPos;
  world.xmasSkySled = skySledGroup;
  /* 2026-12-23 pm4 윤승 님 — "루돌프썰매 하늘에 돌게" · "루돌프는 안걸어다녀도될듯":
     하늘 산타 루돌프 썰매(skySledGroup)는 그대로 ON 유지, 땅에서 걸어다니던 루돌프(gRud)만 숨긴다. */
  world.xmasGroundRudolphOn = false;
  gRud.group.visible = false;

  /* 2026-12-23 pm4 윤승 님 — "날아다니는 루돌프 썰매에서 선물도 떨어지게":
     하늘 썰매가 날아다니는 동안 1.8~2.6초마다 알록달록한 선물상자를 아래로 떨어뜨린다.
     바닥에 닿으면 한 번 통통 본스 → 2.4초 머물다 작아지며 사라짐. 풀 14개를 돌려쓴다(생성·삭제 없음). */
  /* 2026-12-23 pm5 윤승 님 — "선물은 떨어지고 30초뒤에 스르륵없어지게": 30초 머무는 동안 쌓이므로 풀을 24개로 */
  const XMAS_DROP_POOL = 24;
  const xmasDrops = [];
  const xmasDropWrapCols = [0xd93848, 0x2f7a49, 0x2f6fb5, 0xe8b948, 0xe87b9e];
  {
    const dBox = new THREE.BoxGeometry(0.42, 0.36, 0.42);
    const dLid = new THREE.BoxGeometry(0.46, 0.1, 0.46);
    const dRib1 = new THREE.BoxGeometry(0.47, 0.38, 0.07);
    const dRib2 = new THREE.BoxGeometry(0.07, 0.38, 0.47);
    const dRibbonMat = new THREE.MeshStandardMaterial({ color: 0xffd45e, roughness: 0.4, metalness: 0.3 });
    for (let i = 0; i < XMAS_DROP_POOL; i++) {
      const grp = new THREE.Group();
      /* 2026-12-23 pm5 — 스르륵 페이드아웃(투명도)을 위해 선물마다 자기 재질을 따로 쓴다 */
      const wrapMat = new THREE.MeshStandardMaterial({ color: xmasDropWrapCols[i % xmasDropWrapCols.length], roughness: 0.6, transparent: true });
      const lidMat = new THREE.MeshStandardMaterial({ color: 0xfff4e2, roughness: 0.5, transparent: true });
      const ribMat = dRibbonMat.clone(); ribMat.transparent = true;
      const wrap = new THREE.Mesh(dBox, wrapMat);
      const lid = new THREE.Mesh(dLid, lidMat);
      lid.position.y = 0.21;
      const r1 = new THREE.Mesh(dRib1, ribMat);
      const r2 = new THREE.Mesh(dRib2, ribMat);
      grp.add(wrap, lid, r1, r2);
      grp.visible = false;
      xmasGroup.add(grp);
      xmasDrops.push({ grp, mats: [wrapMat, lidMat, ribMat], active: false, landed: false, bounced: false, x: 0, y: 0, z: 0, vy: 0, spin: 0, restY: 0.2, restT: 0 });
    }
  }
  world.xmasDropCount = () => xmasDrops.filter((d) => d.active).length;
  let xmasDropT = 1.2;

  world.setChristmasMode = (on) => {
    const v = !!on;
    world.xmasOn = v;
    xmasGroup.visible = v;
    /* 🎁 pm20 — 크리스마스 기간에는 광장 케이크를 레드벨벳 선물상자로 (끄면 원래 흰 케이크로 복구) */
    try { if (world.setXmasCakeMode) world.setXmasCakeMode(v); } catch (e) {}
  };

  /* ================================================================ 🎄 2026-12-24 am7 — 크리스마스 분위기 장치 3종
     ① 광장 가로등·울타리에 빨간 리본 + 호랑가시 가랜드
     ② 광장 중앙 ↔ 오두막 ↔ 콘서트장 길목 따뜻한 스트링 라이트(전구줄)
     ③ 하늘에 은은하게 떠다니는 반짝이 금색/빨강 별가루
     전부 InstancedMesh / Points / Line 으로 묶어 드로우콜 증가를 최소화한다. */
  const festiveInfo = { bows: 0, holly: 0, berries: 0, stringPoles: 0, stringBulbs: 0, stardust: 0 };
  {
    const R = mulberry32(20261224);
    const _fd = new THREE.Object3D();

    /* ---------- ① 리본·호랑가시 가랜드 ---------- */
    const redMat = new THREE.MeshStandardMaterial({ color: 0xc9182b, roughness: 0.55, metalness: 0.04 });
    const goldMat = new THREE.MeshStandardMaterial({ color: 0xf3c64e, roughness: 0.35, metalness: 0.5 });
    const hollyMat = new THREE.MeshStandardMaterial({ color: 0x1e6b3a, roughness: 0.78, flatShading: true, emissive: 0x0a2412, emissiveIntensity: 0.5 });
    const berryMat = new THREE.MeshStandardMaterial({ color: 0xe0243a, roughness: 0.4, emissive: 0x5a0812, emissiveIntensity: 0.6 });

    const bowSpots = [];          // { x, y, z, yaw, s }
    const holly = [];             // { x, y, z, s, ry }
    const berries = [];           // { x, y, z, s }
    const bandSpots = [];         // 램프 기둥 리본 띠

    (world.plazaLamps || []).forEach((L) => {
      const topY = L.y + 1.98;
      bandSpots.push({ x: L.x, y: topY, z: L.z });
      const yaw = Math.atan2(0 - L.x, -4 - L.z);       // 광장 중앙(0,-4) 쪽을 바라보게
      bowSpots.push({ x: L.x + Math.sin(yaw) * 0.14, y: topY + 0.12, z: L.z + Math.cos(yaw) * 0.14, yaw, s: 1.3 });
      /* 기둥에 호랑가시 잔가지 스웨그 */
      for (let k = 0; k < 6; k++) {
        const a = yaw + (k - 2.5) * 0.5;
        holly.push({ x: L.x + Math.sin(a) * 0.18, y: topY - 0.16 - (k % 2) * 0.06, z: L.z + Math.cos(a) * 0.18, s: 1.2 + (k % 3) * 0.12, ry: a });
        if (k % 2 === 0) berries.push({ x: L.x + Math.sin(a) * 0.21, y: topY - 0.12 - (k % 3) * 0.04, z: L.z + Math.cos(a) * 0.21, s: 1.0 });
      }
    });
    (world.plazaFence ? world.plazaFence.rails : []).forEach((r) => {
      const dx = r.bx - r.ax, dz = r.bz - r.az;
      const L = Math.hypot(dx, dz);
      if (L < 0.2 || L > 6.5) return;
      const n = Math.max(2, Math.round(L / 0.5));
      const yaw = Math.atan2(dx, dz);
      for (let k = 0; k <= n; k++) {
        const t = k / n;
        const x = r.ax + dx * t, z = r.az + dz * t;
        const y = r.ay + (r.by - r.ay) * t + 0.93 - Math.sin(Math.PI * t) * 0.05;
        holly.push({ x, y, z, s: 1.0 + R() * 0.35, ry: yaw + R() * 1.2 });
        if (R() < 0.6) berries.push({ x: x + (R() - 0.5) * 0.16, y: y + 0.05, z: z + (R() - 0.5) * 0.16, s: 0.9 + R() * 0.3 });
      }
    });
    (world.plazaFence ? world.plazaFence.posts : []).forEach((p, i) => {
      if (i % 2 !== 0) return;
      const yaw = Math.atan2(0 - p.x, -4 - p.z);
      bowSpots.push({ x: p.x + Math.sin(yaw) * 0.1, y: p.y + 1.0, z: p.z + Math.cos(yaw) * 0.1, yaw, s: 0.9 });
    });

    if (bandSpots.length) {
      const bandGeo = new THREE.TorusGeometry(0.135, 0.038, 6, 14);
      const bandInst = new THREE.InstancedMesh(bandGeo, redMat, bandSpots.length);
      bandInst.name = 'xmasLampRibbon';
      bandSpots.forEach((b, i) => {
        _fd.position.set(b.x, b.y, b.z); _fd.rotation.set(Math.PI / 2, 0, 0.3); _fd.scale.setScalar(1.0); _fd.updateMatrix();
        bandInst.setMatrixAt(i, _fd.matrix);
      });
      bandInst.frustumCulled = false; bandInst.castShadow = false;
      scene.add(bandInst);
    }
    if (bowSpots.length) {
      const loopGeo = new THREE.SphereGeometry(1, 8, 6);
      const loopInst = new THREE.InstancedMesh(loopGeo, redMat, bowSpots.length * 2);
      const knotInst = new THREE.InstancedMesh(loopGeo, goldMat, bowSpots.length);
      loopInst.name = 'xmasRibbonBow'; knotInst.name = 'xmasRibbonKnot';
      bowSpots.forEach((b, i) => {
        for (let sgn = -1; sgn <= 1; sgn += 2) {
          const lx = b.x + Math.cos(b.yaw) * sgn * 0.105 * b.s;
          const lz = b.z - Math.sin(b.yaw) * sgn * 0.105 * b.s;
          _fd.position.set(lx, b.y, lz);
          _fd.rotation.set(0, b.yaw, sgn * 0.42);
          _fd.scale.set(0.115 * b.s, 0.072 * b.s, 0.04 * b.s);
          _fd.updateMatrix();
          loopInst.setMatrixAt(i * 2 + (sgn > 0 ? 1 : 0), _fd.matrix);
        }
        _fd.position.set(b.x, b.y - 0.005, b.z);
        _fd.rotation.set(0, b.yaw, 0);
        _fd.scale.set(0.05 * b.s, 0.05 * b.s, 0.045 * b.s);
        _fd.updateMatrix();
        knotInst.setMatrixAt(i, _fd.matrix);
      });
      loopInst.frustumCulled = false; knotInst.frustumCulled = false;
      scene.add(loopInst, knotInst);
    }
    if (holly.length) {
      const leafGeo = new THREE.IcosahedronGeometry(1, 0);
      const leafInst = new THREE.InstancedMesh(leafGeo, hollyMat, holly.length);
      const berryGeo = new THREE.SphereGeometry(1, 6, 5);
      const berryInst = new THREE.InstancedMesh(berryGeo, berryMat, Math.max(1, berries.length));
      leafInst.name = 'xmasHollyGarland'; berryInst.name = 'xmasHollyBerry';
      holly.forEach((h, i) => {
        _fd.position.set(h.x, h.y, h.z);
        _fd.rotation.set(0, h.ry, 0.2);
        _fd.scale.set(0.15 * h.s, 0.075 * h.s, 0.11 * h.s);
        _fd.updateMatrix(); leafInst.setMatrixAt(i, _fd.matrix);
      });
      berries.forEach((b, i) => {
        _fd.position.set(b.x, b.y, b.z); _fd.rotation.set(0, 0, 0); _fd.scale.setScalar(0.042 * b.s);
        _fd.updateMatrix(); berryInst.setMatrixAt(i, _fd.matrix);
      });
      leafInst.frustumCulled = false; berryInst.frustumCulled = false;
      scene.add(leafInst, berryInst);
    }
    festiveInfo.bows = bowSpots.length; festiveInfo.holly = holly.length; festiveInfo.berries = berries.length;

    /* ---------- ② 광장 중앙 ↔ 콘서트장 길목 스트링 라이트 ----------
       2026-12-26 am31 — 윤승 님 [#146435] "오두막 앞에 있는 이 장식 빼주라":
       오두막 앞 처마(앵커)로 이어지던 전구줄 체인과 그 기둥 3개를 제거했다. 광장 ↔ 콘서트장 전구줄(legB)은 그대로. */
    const legB = [
      { x: 5.2, z: 9.0 },
      { x: 13.0, z: 11.6 },
      { x: 21.5, z: 13.2 },
      { x: 30.0, z: 14.2 },
      { x: 34.6, z: 14.9 },
      { x: 38.8, z: 15.6 },
    ];
    const chainPts = (leg) => leg.map((p) => ({ x: p.x, z: p.z, y: p.y != null ? p.y : groundHeight(p.x, p.z) + 4.05, anchor: !!p.anchor }));
    const chains = [chainPts(legB)];
    const polePts = [];
    const bulbPts2 = [];
    const wireVerts = [];
    const SCOL = [0xffd27a, 0xffb347, 0xfff0c8, 0xff6b5a, 0x6ee7a0];
    chains.forEach((ch) => {
      for (let i = 0; i < ch.length; i++) {
        if (!ch[i].anchor) polePts.push(ch[i]);
        if (i === 0) continue;
        const a = ch[i - 1], b = ch[i];
        const L = Math.hypot(b.x - a.x, b.z - a.z);
        const sag = Math.min(1.15, 0.045 * L + 0.18);
        const SEG = Math.max(8, Math.round(L / 0.6));
        for (let k = 0; k <= SEG; k++) {
          const t = k / SEG;
          const x = a.x + (b.x - a.x) * t, z = a.z + (b.z - a.z) * t;
          const y = a.y + (b.y - a.y) * t - Math.sin(Math.PI * t) * sag;
          if (k < SEG) wireVerts.push(x, y, z);
          if (k > 0 && k < SEG) {
            const y2 = a.y + (b.y - a.y) * ((k + 0.0) / SEG) - Math.sin(Math.PI * (k / SEG)) * sag;
            bulbPts2.push({ x, y: y - 0.085, z, c: SCOL[(bulbPts2.length + k) % SCOL.length] });
          }
          if (k < SEG) {
            const t2 = (k + 1) / SEG;
            wireVerts.push(a.x + (b.x - a.x) * t2, a.y + (b.y - a.y) * t2 - Math.sin(Math.PI * t2) * sag, a.z + (b.z - a.z) * t2);
          }
        }
      }
    });
    if (polePts.length) {
      const poleGeo = new THREE.CylinderGeometry(0.055, 0.085, 4.35, 6);
      const poleMat = new THREE.MeshStandardMaterial({ color: 0x4a3020, roughness: 0.9 });
      const poleInst = new THREE.InstancedMesh(poleGeo, poleMat, polePts.length);
      poleInst.name = 'xmasStringPole';
      polePts.forEach((p, i) => {
        _fd.position.set(p.x, p.y - 4.05 + 2.175, p.z); _fd.rotation.set(0, 0, 0); _fd.scale.set(1, 1, 1); _fd.updateMatrix();
        poleInst.setMatrixAt(i, _fd.matrix);
      });
      poleInst.frustumCulled = false; poleInst.castShadow = false;
      scene.add(poleInst);
    }
    if (wireVerts.length) {
      const wg = new THREE.BufferGeometry();
      wg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(wireVerts), 3));
      const wire = new THREE.LineSegments(wg, new THREE.LineBasicMaterial({ color: 0x2e241c, transparent: true, opacity: 0.85 }));
      wire.name = 'xmasStringWire'; wire.frustumCulled = false;
      scene.add(wire);
    }
    if (bulbPts2.length) {
      const bGeo = new THREE.SphereGeometry(0.062, 6, 5);
      const bMat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, fog: false });
      const bInst = new THREE.InstancedMesh(bGeo, bMat, bulbPts2.length);
      bInst.name = 'xmasStringBulb';
      const cTmp = new THREE.Color();
      const hp = new Float32Array(bulbPts2.length * 3), hc = new Float32Array(bulbPts2.length * 3);
      bulbPts2.forEach((p, i) => {
        _fd.position.set(p.x, p.y, p.z); _fd.rotation.set(0, 0, 0); _fd.scale.setScalar(1); _fd.updateMatrix();
        bInst.setMatrixAt(i, _fd.matrix);
        cTmp.setHex(p.c); bInst.setColorAt(i, cTmp);
        hp[i * 3] = p.x; hp[i * 3 + 1] = p.y; hp[i * 3 + 2] = p.z;
        hc[i * 3] = cTmp.r; hc[i * 3 + 1] = cTmp.g; hc[i * 3 + 2] = cTmp.b;
      });
      if (bInst.instanceColor) bInst.instanceColor.needsUpdate = true;
      bInst.frustumCulled = false;
      scene.add(bInst);
      const hg = new THREE.BufferGeometry();
      hg.setAttribute('position', new THREE.BufferAttribute(hp, 3));
      hg.setAttribute('color', new THREE.BufferAttribute(hc, 3));
      const hm = new THREE.PointsMaterial({
        map: glowTex, size: 0.62, sizeAttenuation: true, vertexColors: true,
        transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false, fog: false,
      });
      const hpts = new THREE.Points(hg, hm);
      hpts.name = 'xmasStringHalo'; hpts.frustumCulled = false;
      scene.add(hpts);
      world.stringLights = { bulbMat: bMat, haloMat: hm, count: bulbPts2.length };
    }
    festiveInfo.stringPoles = polePts.length; festiveInfo.stringBulbs = bulbPts2.length;

    /* ---------- ③ 하늘에 은은하게 떠다니는 반짝이 금색/빨강 별가루 ---------- */
    {
      const N = 300;
      const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), ph = new Float32Array(N), spd = new Float32Array(N);
      const R2 = mulberry32(202612243);
      const cGold = new THREE.Color(0xffd98a), cRed = new THREE.Color(0xff7b7b), cWarm = new THREE.Color(0xfff1c9);
      for (let i = 0; i < N; i++) {
        pos[i * 3] = -34 + R2() * 84;            // x -34..50
        pos[i * 3 + 1] = 5.5 + R2() * 21;        // y 5.5..26.5
        pos[i * 3 + 2] = -30 + R2() * 78;        // z -30..48
        const pick = R2();
        const c = pick < 0.55 ? cGold : pick < 0.85 ? cWarm : cRed;
        const b = 0.75 + R2() * 0.45;
        col[i * 3] = c.r * b; col[i * 3 + 1] = c.g * b; col[i * 3 + 2] = c.b * b;
        ph[i] = R2() * Math.PI * 2;
        spd[i] = 0.12 + R2() * 0.25;
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      g.setAttribute('color', new THREE.BufferAttribute(col, 3));
      const m = new THREE.PointsMaterial({
        map: glowTex, size: 0.85, sizeAttenuation: true, vertexColors: true,
        transparent: true, opacity: 0.72, blending: THREE.AdditiveBlending, depthWrite: false, fog: false,
      });
      const pts = new THREE.Points(g, m);
      pts.name = 'xmasStardust'; pts.frustumCulled = false;
      scene.add(pts);
      world.stardust = { points: pts, mat: m, pos, ph, spd, N };
      festiveInfo.stardust = N;
    }
    world.festiveDeco = festiveInfo;
  }

  world.update = (dt, t, playerPos, cameraPos) => {
    /* am32 — 오두막 실내 창문 창밖 눈송이 (방이 보일 때만) */
    if (world.updateCabinWindows) world.updateCabinWindows(dt, t);
    /* 🫏 am52 #1 — 1층 태양이 장난감 구석 동키 인형: 잔잔한 숨쉬기 + 톡(tapT)하면 말랑 말랑 "삑" 튐 */
    if (world.donkeyToy && world.donkeyToy.group && world.cabinRoom && world.cabinRoom.visible) {
      const dt2 = world.donkeyToy; const g2 = dt2.group;
      if (dt2.tapT > 0) dt2.tapT = Math.max(0, dt2.tapT - dt);
      const sq = dt2.tapT > 0 ? Math.sin((dt2.tapT / 0.55) * Math.PI) * 0.14 : 0;
      g2.scale.set(1 + sq * 0.55, 1 - sq + Math.sin(t * 1.5) * 0.011, 1 + sq * 0.55);
      g2.rotation.z = Math.sin(t * 0.75) * 0.012;
    }
    /* ♨️ am54 #2 — 1층 오두막 아늑화: 해먹 살랑 · 벽난로 잔불 글로우 · 꼬마전구 반짝 (방이 보일 때만) */
    if (world.cabinRoom && world.cabinRoom.visible) {
      /* 🌙 am54 #2 → am62 — 1층 해먹 4개: 잔잔한 살랑임(해먹별 위상) + 흔들기 진자각(_theta) 합성 */
      if (world.cabinHammocks) {
        for (const _ch of world.cabinHammocks) {
          if (_ch && _ch.swing) _ch.swing.rotation.z = (_ch._theta || 0) + Math.sin(t * 1.1 + (_ch.idx || 0) * 1.7) * 0.042;
        }
      } else if (world.cabinHammock && world.cabinHammock.swing) world.cabinHammock.swing.rotation.z = Math.sin(t * 1.1) * 0.042;
      if (world.cabinHearthFx) {
        const f = world.cabinHearthFx;
        const pulse = 0.5 + 0.5 * Math.sin(t * 3.1);
        f.glow1.material.opacity = 0.42 + 0.14 * pulse + 0.05 * Math.sin(t * 7.3);
        f.glow2.material.opacity = 0.28 + 0.12 * pulse;
        f.floorGlow.material.opacity = (world.roomFireOn ? 0.5 : 0.34) + 0.06 * Math.sin(t * 2.2);
        for (const e of f.embers) e.m.material.opacity = 1;
        const ep = f.epGeo.attributes.position.array;
        for (let i = 0; i < ep.length / 3; i++) {
          const b = f.basePos;
          ep[i * 3] = b[i * 3] + Math.sin(t * 1.6 + i) * 0.08;
          ep[i * 3 + 1] = b[i * 3 + 1] + ((t * 0.35 + i * 0.17) % 1) * 0.7;
          ep[i * 3 + 2] = b[i * 3 + 2] + Math.cos(t * 1.3 + i) * 0.04;
        }
        f.epGeo.attributes.position.needsUpdate = true;
        f.epMat.opacity = 0.55 + 0.25 * pulse;
      }
      if (world.cabinFairy) {
        const fa = world.cabinFairy;
        fa.gpMat.opacity = 0.52 + 0.14 * Math.sin(t * 1.7) + 0.04 * Math.sin(t * 5.1);
        fa.gpts.rotation.z = 0;
      }
    }
    /* ---- 12/21 생일 케이크 : 촛불 일렁임 · 토퍼 반짝 · 등장 팝 ---- */
    if (world.birthdayCake && world.birthdayCake.visible) {
      const fx = world.cakeFx;
      const ck = world.birthdayCake;
      if (ck.userData.popT != null && ck.userData.popT < 1) {
        ck.userData.popT = Math.min(1, ck.userData.popT + dt * 2.2);
        const e = 1 - Math.pow(1 - ck.userData.popT, 3);
        ck.scale.setScalar((world.cakeScale || 1) * (0.86 + 0.14 * e + 0.035 * Math.sin(ck.userData.popT * Math.PI)));
      }
      if (fx) {
        /* 2026-12-19 윤승 님 — "촛불너무가짜같아 아까보다 밝기만 조금내려줘":
           · 불꽃 스프라이트·글로우는 이전(8ea7a8c)의 자연스러운 모양·크기·불투명도 그대로.
           · 오직 촛불 광원(PointLight) 세기만 brightGain(생일 낮 0.19 ~ 생일 밤 0.30)으로
             조절해 72개를 켜도 화면이 하얗게 날아가지 않게 한다. */
        const brightGain = 0.12 + 0.88 * skyNightLevel;
        if (fx.lit) for (const f of fx.flames) {
          const k = 0.78 + Math.sin(t * 8.4 + f.ph) * 0.16 + Math.sin(t * 17.3 + f.ph * 2.1) * 0.06;
          if (f.sprite) {
            f.sprite.scale.set(0.2 * (0.92 + k * 0.12), 0.34 * k, 1);
            f.sprite.material.opacity = 0.78 + 0.2 * k;
          }
          if (f.glow) {
            f.glow.material.opacity = 0.32 + 0.26 * k;
            f.glow.scale.setScalar(0.7 + 0.22 * k);
          }
        }
        if (fx.candleLight && fx.lit) {
          const lb = (fx.lightBase || 0) * brightGain * (fx.candleCount / Math.max(1, fx.flames.length));
          fx.candleLight.intensity = lb * (1 + Math.sin(t * 8.1) * 0.14 + Math.sin(t * 19.7) * 0.08);
        }
        if (fx.starGlow) {
          const p = 0.5 + 0.5 * Math.sin(t * 2.4);
          fx.starGlow.scale.set(1.7 + p * 0.7, 1.7 + p * 0.7, 1);
          fx.starGlow.material.opacity = 0.35 + p * 0.4;
        }
      }
    }
    /* ---- 콘서트장 : 스포트라이트 빔 흔들림 · 무대 조명 숨쉬기 ---- */
    if (world.concertOn && world.concertBeams) {
      for (const b of world.concertBeams) {
        const s2 = 0.5 + 0.5 * Math.sin(t * 0.7 + b.ph);
        b.mesh.material.opacity = b.base * (0.7 + 0.6 * s2);
        b.mesh.rotation.z = -b.x * 0.012 + Math.sin(t * 0.55 + b.ph) * 0.05;
        b.mesh.rotation.x = Math.PI + Math.sin(t * 0.42 + b.ph) * 0.035;
      }
    }
    /* ---- 콘서트장 무대 뒤 LED : 기본 무대 그래픽 (전용 영상이 올라가기 전까지, 약 10fps) ---- */
    if (world.concertOn && world.concertScreen && !world.concertScreen.usingVideo) {
      const cs = world.concertScreen;
      if (t - cs.lastDraw > 0.1) {
        cs.lastDraw = t;
        cs.draw(t);
        cs.tex.needsUpdate = true;
      }
    }

    /* 장한음 TV 전광판 — LED 깜빡임 + 양옆 ◀ ▶ 표지판이 살아 있는 듯 은은하게 숨쉬기 */
    if (world.tiktokBoard) {
      const tb = world.tiktokBoard;
      const pulse = 0.7 + 0.3 * Math.sin(t * 2.6);
      if (tb.ledMat) tb.ledMat.color.setRGB(0.30 * pulse + 0.22, 0.72 * pulse + 0.16, 0.95 * pulse + 0.05);
      if (tb.glowMat) tb.glowMat.opacity = 0.22 + 0.07 * Math.sin(t * 2.2);
      if (tb.bulbMat) tb.bulbMat.color.setHex(Math.sin(t * 3.4) > -0.3 ? 0xff4d5e : 0x4a1a24);
      if (tb.arrows) {
        const k = 1 + Math.sin(t * 2.4) * 0.045;
        for (const key of ['prev', 'next']) {
          const a = tb.arrows[key];
          if (!a) continue;
          a.scale.setScalar(k);
          if (a.material) a.material.opacity = 0.82 + 0.18 * Math.sin(t * 2.4 + 0.6);
        }
      }
    }
    /* 🧧 am93 — 새해 소원 복주머니 거치대: 복주머니 살랑임 · 새로 걸린 복주머니 톡 튀어오름 · 미니 초롱불 숨쉬기 */
    if (world.wishRack) {
      const wr = world.wishRack;
      const pcs = wr._pouches || [];
      for (const p of pcs) {
        if (!p.pg || !p.pg.visible) continue;
        if (p.pop > 0) {
          p.pop = Math.max(0, p.pop - dt * 2.0);
          const e = 1 - p.pop;
          const sc = 0.35 + 0.65 * (1 - Math.pow(1 - e, 3)) + Math.sin(e * Math.PI) * 0.12;
          p.pg.scale.setScalar(sc);
        } else if (p.pg.scale.x !== 1) p.pg.scale.setScalar(1);
        p.sg.rotation.z = Math.sin(t * 1.5 + p.ph) * 0.055;
        p.sg.rotation.x = Math.sin(t * 1.15 + p.ph * 1.7) * 0.03;
      }
      if (wr._glowMat) wr._glowMat.opacity = 0.46 + 0.16 * Math.sin(t * 2.0);
      if (wr._lanternMat) wr._lanternMat.emissiveIntensity = 1.15 + 0.28 * Math.sin(t * 2.2 + 0.6);
    }
    /* 🧧 am100 #20 — 오두막 1층 실내 복주머니 소원나무: 방이 보일 때만 복주머니 살랑임 */
    if (world.cabinWishTree && world.cabinRoom && world.cabinRoom.visible) {
      const wt = world.cabinWishTree;
      for (const p of (wt._pouches || [])) {
        if (!p.pg || !p.pg.visible) continue;
        if (p.pop > 0) {
          p.pop = Math.max(0, p.pop - dt * 2.0);
          const e = 1 - p.pop;
          const sc = 0.35 + 0.65 * (1 - Math.pow(1 - e, 3)) + Math.sin(e * Math.PI) * 0.12;
          p.pg.scale.setScalar(sc);
        } else if (p.pg.scale.x !== 1) p.pg.scale.setScalar(1);
        p.sg.rotation.z = Math.sin(t * 1.5 + p.ph) * 0.05;
        p.sg.rotation.x = Math.sin(t * 1.15 + p.ph * 1.7) * 0.03;
      }
    }
    if (world.arena && world.arena.bots) {
      for (const b of world.arena.bots) {
        /* am22 — 봇 대결 중에는 main.js(sfBotUpdate)가 위치를 몬다. 평소엔 기존 좌우 스웨이 그대로. */
        if (!b.aiOn) {
          const sway = Math.sin(t * 1.45 + b.phase) * 1.8;
          b.root.position.z = b.baseZ + sway;
        }
        if (b.hitShake > 0) {
          b.hitShake = Math.max(0, b.hitShake - dt * 3.5);
          b.root.rotation.z = Math.sin(t * 42) * 0.22 * b.hitShake;
        } else {
          b.root.rotation.z = 0;
        }
      }
    }
    /* ---- 북쪽 스케이트장 연말 장식 : 금빛 전구·별이 천천히 숨쉬듯 반짝인다 ---- */
    if (world.skateDeco) world.skateDeco.update(t);
    /* am7 — 배경 전나무 전구 반짝임 · 하늘 별가루 · 스트링 라이트 은은한 깜빡임 */
    if (world.firAccent) world.firAccent.haloMat.opacity = 0.30 + 0.16 * Math.sin(t * 1.8);
    if (world.stringLights) world.stringLights.haloMat.opacity = 0.44 + 0.18 * Math.sin(t * 2.1);
    if (world.stardust) {
      const sd = world.stardust; const arr = sd.pos;
      for (let i = 0; i < sd.N; i++) {
        arr[i * 3 + 1] += sd.spd[i] * dt * 0.6;
        arr[i * 3] += Math.sin(t * 0.55 + sd.ph[i]) * dt * 0.22;
        arr[i * 3 + 2] += Math.cos(t * 0.48 + sd.ph[i] * 1.3) * dt * 0.18;
        if (arr[i * 3 + 1] > 27.5) arr[i * 3 + 1] = 5.0;
      }
      sd.points.geometry.attributes.position.needsUpdate = true;
      sd.mat.opacity = 0.56 + 0.2 * Math.sin(t * 1.3) + 0.08 * Math.sin(t * 2.9);
    }
    updateSkyByTime();
    // 불꽃
    world.flames.forEach((f, i) => {
      const p = f.userData.phase;
      const b = f.userData.base;
      const k = 1 + Math.sin(t * (6.5 + i * 1.9) + p) * 0.07 + Math.sin(t * 13.3 + p * 2) * 0.035;
      f.scale.set(b.w * (1.06 - (k - 1) * 0.5), b.h * k, 1);
      f.position.x = Math.sin(t * 3.1 + p) * 0.05;
      f.material.opacity = b.o * (0.86 + Math.sin(t * 8.7 + p) * 0.12);
    });
    world.fireGlow.material.opacity = 0.40 + Math.sin(t * 6.4) * 0.06 + Math.sin(t * 11.7) * 0.03;
    if (world.fireLight) {
      world.fireLight.intensity = 24 + Math.sin(t * 8.3) * 2.8 + Math.sin(t * 19.1) * 1.8;
    }
    // 불티
    {
      const arr = world.embers.geometry.attributes.position.array;
      const sp = world.emberSpeeds;
      for (let i = 0; i < sp.length; i++) {
        arr[i * 3 + 1] += dt * (0.7 + sp[i] * 0.8);
        arr[i * 3] += Math.sin(t * 2 + i) * dt * 0.12;
        if (arr[i * 3 + 1] > 3.4) { arr[i * 3 + 1] = 0.3; arr[i * 3] = (Math.random() - 0.5) * 0.6; arr[i * 3 + 2] = (Math.random() - 0.5) * 0.6; }
      }
      world.embers.geometry.attributes.position.needsUpdate = true;
    }
    // 연기
    smokePuffs.forEach((sp, i) => {
      const u = sp.userData;
      const k = ((t * u.speed + u.seed) % 1);
      sp.position.y = 9.95 + k * 5.2;
      sp.position.x = -3.1 + Math.sin(k * 4 + u.seed * 6) * u.sway;
      sp.position.z = -2.6 + Math.cos(k * 3.2 + u.seed * 4) * u.sway * 0.5;
      const s = (0.5 + k * 1.9) * (0.8 + (i % 3) * 0.15);
      sp.scale.set(s, s, 1);
      sp.material.opacity = Math.sin(Math.min(1, k * 1.15) * Math.PI) * 0.55;
    });
    // 창문 불빛
    windowGlows.forEach((g, i) => {
      g.material.opacity = 0.42 + Math.sin(t * (2.1 + i * 0.7) + i) * 0.06;
    });
    if (world.cabinLight) {
      world.cabinLight.intensity = 26 + Math.sin(t * 3.1) * 2.2 + Math.sin(t * 7.7) * 1.2;
    }
    if (world.roomFireLight) {
      const on = !!world.roomFireOn;
      /* 꺼져 있으면 광원 목록에서 빠지게 visible 도 같이 끈다 */
      if (world.roomFireLight.visible !== on) world.roomFireLight.visible = on;
      world.roomFireLight.intensity = on ? (34 + Math.sin(t * 4.5) * 3.2 + Math.sin(t * 9.1) * 1.4) : 0;
    }
    /* am53 #6 — 벽난로 앞 잔불 온기: 불이 켜지면 살짝 줄고, 꺼져 있으면 은은하게 숨쉬는 호박빛 */
    if (world.roomHearthGlow) {
      const onH = !!world.roomFireOn;
      world.roomHearthGlow.intensity = (onH ? 8 : 19) + Math.sin(t * 2.3) * 1.6 + Math.sin(t * 5.7) * 0.9;   /* am100 #9 — 저녁 벽난로 무드 */
    }
    if (world.roomFlame) {
      world.roomFlame.scale.set(1 + Math.sin(t * 7) * 0.08, 1 + Math.sin(t * 9.3) * 0.14, 1);
    }
    if (world.mirrorBall) {
      world.mirrorBall.rotation.y = t * 0.9;
    }
    if (world.stageGlow) {
      const h = (t * 0.18) % 1;
      world.stageGlow.material.color.setHSL(h, 0.85, 0.65);
      world.stageGlow.material.opacity = 0.44 + Math.sin(t * 1.6) * 0.08;
    }
    // 트리 별
    if (world.treeStar) {
      world.treeStar.star.rotation.y += dt * 0.55;
      const pulse = 0.66 + Math.sin(t * 2.2) * 0.12;
      world.treeStar.halo.material.opacity = pulse;
      world.treeStar.halo.scale.setScalar(5.8 + Math.sin(t * 2.2) * 0.5);
      if (world.treeStar.light) world.treeStar.light.intensity = 22 + Math.sin(t * 2.4) * 5;
    }
    // 트리 전구 반짝임
    if (world.treeLights) {
      const L = world.treeLights;
      L.layerA.material.opacity = 0.72 + Math.sin(t * 2.1) * 0.22;
      L.layerB.material.opacity = 0.22 + Math.max(0, Math.sin(t * 1.15 + 1.2)) * 0.55;
      L.bulbs.material.emissiveIntensity = 1.9 + Math.sin(t * 3.1) * 0.7;
    }
    if (world.treeLight) world.treeLight.intensity = 44 + Math.sin(t * 1.7) * 5;
    if (world.tree2Light) world.tree2Light.intensity = 58 + Math.sin(t * 1.9 + 0.8) * 5;
    // 오너먼트 흔들림
    const showTags = cameraPos ? cameraPos.distanceTo(world.tree.pos) < 26 : true;
    if (ornHalo.dirty) rebuildOrnHalos();
    const posDirty = ornHalo.pools.map(() => false);
    world.tree.ornaments.forEach((o) => {
      const g = o.group;
      const ph = o.phase;
      if (g.userData.nameTag) g.userData.nameTag.visible = showTags;
      g.rotation.z = Math.sin(t * 1.15 + ph) * 0.09 + (g.userData.baseZ || 0);
      if (o.anim) {
        o.anim.t = Math.min(1, o.anim.t + dt * 1.5);
        const k = o.anim.t;
        const ease = 1 - Math.pow(1 - k, 3);
        g.position.lerpVectors(o.anim.from, new THREE.Vector3(o.slotX, o.slotY, o.slotZ), ease);
        g.scale.setScalar(ORN_SCALE * (0.2 + ease * 0.8));
        if (k >= 1) { o.anim = null; g.scale.setScalar(ORN_SCALE); }
      }
      /* 후광 — 예전 스프라이트 opacity 0.4±0.16 과 같은 밝기가 되도록 색에 곱한다 */
      if (o.haloPool && o.haloIdx != null) {
        const pool = o.haloPool;
        let k = 0.17 + Math.sin(t * 2.6 + ph) * 0.07;   // 🔅 am103 #18 — 후광(블룸) 대폭 완화(약 42%)
        /* 달려 내려오는 중이면 예전처럼 작게 시작해 커진다 */
        if (o.anim) k *= Math.max(0.02, g.scale.x / ORN_SCALE);
        const i3 = o.haloIdx * 3;
        const c = o.haloColor;
        pool.col[i3] = c.r * k;
        pool.col[i3 + 1] = c.g * k;
        pool.col[i3 + 2] = c.b * k;
        if (o.anim || o.hl) {
          pool.pos[i3] = g.position.x;
          pool.pos[i3 + 1] = g.position.y;
          pool.pos[i3 + 2] = g.position.z;
          if (o.haloPoolIdx != null) posDirty[o.haloPoolIdx] = true;
        }
      }

      /* 강조 모션 — 금빛으로 통통 튀며 매달리기 */
      if (o.hl) {
        const h = o.hl;
        h.t += dt;
        const ht = h.t - h.delay;
        if (ht >= h.dur) {
          world.clearOrnamentHighlight(o.data.id);
        } else if (ht > 0) {
          const k = Math.min(1, ht / h.dur);
          const fadeOut = 1 - smoothstep(0.66, 1, k);
          const amp = Math.exp(-ht * 0.8) * fadeOut;
          const beat = Math.sin(ht * 5.6);
          const bs = h.baseScale;
          // 위아래로 통통 튀며 크게 부풀었다 줄어든다
          g.position.set(o.slotX, o.slotY + Math.abs(beat) * 0.5 * amp, o.slotZ);
          const pop = bs * (1 + 0.45 * amp);
          g.scale.set(pop * (1 - 0.07 * beat * amp), pop * (1 + 0.11 * beat * amp), pop * (1 - 0.07 * beat * amp));
          g.rotation.z = h.baseRotZ + Math.sin(ht * 4.4) * 0.45 * amp;
          g.rotation.y = h.baseRotY + Math.sin(ht * 2.7) * 0.6 * (1 - Math.exp(-ht * 1.8)) * fadeOut;

          const fx = o.hlFx;
          if (fx) {
            for (let ri = 0; ri < fx.rings.length; ri++) {
              const sp = fx.rings[ri];
              const rt = (ht - ri * 0.26) / 0.95;
              if (rt > 0 && rt < 1) {
                const s = 0.55 + rt * 2.9;
                sp.scale.set(s, s, 1);
                sp.material.opacity = Math.pow(1 - rt, 1.5) * 0.9;
              } else if (rt >= 1 && sp.material.opacity !== 0) {
                sp.material.opacity = 0;
              }
            }
            const hp = 0.3 + 0.7 * amp;
            fx.halo.material.opacity = 0.62 * hp;
            const hs = 1.5 + 1.3 * (1 - amp);
            fx.halo.scale.set(hs, hs, 1);
            for (const sp of fx.sparks) {
              const st = ht - 0.12 - sp.userData.lag;
              if (st <= 0) continue;
              const span = 0.95;
              const p = Math.min(1, st / span);
              const dist = p * (1.05 + sp.userData.spd * 0.85);
              sp.position.copy(sp.userData.dir).multiplyScalar(dist);
              sp.position.y += Math.sin(p * Math.PI) * 0.18;
              const sc = 0.3 * (1 - p * 0.75) * (0.7 + sp.userData.spd * 0.5);
              sp.scale.set(sc, sc, 1);
              sp.material.rotation += sp.userData.spin * dt;
              sp.material.opacity = Math.sin(Math.min(1, p * 1.1) * Math.PI) * 0.95;
            }
            if (o.hlLight) o.hlLight.intensity = 15 * amp;
            if (o.haloPool && o.haloIdx != null) {
              /* 예전에는 후광 스프라이트를 opaque 1까지 밝히며 키웠다 — 점은 크기를 못 바꾸니
                 밝기를 1까지 올리고, 커지는 느낌은 강조 링·빛망울이 맡는다 */
              const pool = o.haloPool;
              const i3 = o.haloIdx * 3;
              const c = o.haloColor;
              const k2 = Math.min(1, 0.17 + 0.07 + 0.24 * amp);   // 🔅 am103 #18
              pool.col[i3] = c.r * k2;
              pool.col[i3 + 1] = c.g * k2;
              pool.col[i3 + 2] = c.b * k2;
            }
          }
        }
      }
    });
    /* 후광 점 버퍼 업로드 — 색은 매 프레임(깜빡임), 위치는 움직이는 오너먼트가 있을 때만 */
    ornHalo.pools.forEach(({ pool }, pi) => {
      const acc = pool.geo.attributes;
      if (!acc || !acc.color) return;
      acc.color.needsUpdate = true;
      if (posDirty[pi]) acc.position.needsUpdate = true;
    });
    // 눈사람
    world.snowmen.forEach((s) => {
      if (s.melting != null) {
        s.melting = Math.min(1, s.melting + dt * 1.9);
        const k = Math.max(0.001, 1 - s.melting);
        s.group.scale.setScalar(k);
        s.group.position.y = s.baseY - s.melting * 0.45;
        s.group.rotation.z = Math.sin(s.melting * 15) * 0.12 * k;
        if (s.melting >= 1) { scene.remove(s.group); s.dead = true; }
        return;
      }
      if (s.pop != null && s.pop < 1) {
        s.pop = Math.min(1, s.pop + dt * 2.6);
        const e = 1 - Math.pow(1 - s.pop, 3);
        s.group.scale.setScalar(Math.max(0.001, e * (1 + 0.16 * Math.sin(s.pop * Math.PI))));
      }
      if (s.cooldown > 0) s.cooldown -= dt;
      if (s.hitT > 0) {
        s.hitT -= dt;
        const k = Math.max(0, s.hitT) / 0.7;
        s.group.rotation.z = Math.sin(t * 34) * 0.16 * k;
        s.group.rotation.y = s.homeRot + Math.sin(t * 26) * 0.1 * k;
      } else {
        s.group.rotation.z *= 0.9;
        s.group.rotation.y = s.homeRot + Math.sin(t * 0.7 + s.phase) * 0.05;
      }
      const gs = s.group.userData && s.group.userData.goldSparkles;
      if (gs) {
        for (const sp of gs) {
          const k = 0.72 + Math.sin(t * 2.6 + sp.phase) * 0.28;
          sp.spr.material.opacity = 0.35 + 0.55 * Math.max(0, k);
          const sc = sp.base * (0.85 + 0.35 * k);
          sp.spr.scale.set(sc, sc, 1);
        }
      }
    });
    if (world.snowmen.some((s) => s.dead)) world.snowmen = world.snowmen.filter((s) => !s.dead);
    // 하늘색 선물상자 (정각 선물찾기)
    if (world.giftBoxes && world.giftBoxes.length) {
      world.giftBoxes.forEach((b) => {
        if (b.hidden) return;                       // 마감되어 숨긴 상자는 그리지 않는다
        if (b.taken) {
          b.pop = Math.min(1.4, b.pop + dt * 3.0);
          const k = Math.max(0.001, 1 - b.pop);
          b.group.scale.setScalar(k);
          b.group.position.y = b.baseY + b.pop * 1.0;
          b.group.rotation.y += dt * 9;
          if (b.glow) b.glow.material.opacity = Math.max(0, 0.5 * k);
          if (b.pop >= 1.2) { scene.remove(b.group); b.dead = true; }
          return;
        }
        b.group.position.y = b.baseY + 0.05 + Math.sin(t * 1.7 + b.phase) * 0.055;
        b.group.rotation.y = b.rot + Math.sin(t * 0.8 + b.phase) * 0.13;
        if (b.glow) b.glow.material.opacity = 0.3 + Math.sin(t * 2.1 + b.phase) * 0.13;
      });
      if (world.giftBoxes.some((b) => b.dead)) world.giftBoxes = world.giftBoxes.filter((b) => !b.dead);
    }
    // 눈오리
    world.ducks.forEach((d) => {
      if (d.melting != null) {
        d.melting = Math.min(1, d.melting + dt * 2.2);
        const k = Math.max(0.001, 1 - d.melting);
        d.group.scale.setScalar(k);
        d.group.position.y = d.baseY - d.melting * 0.22;
        d.group.rotation.z = Math.sin(d.melting * 16) * 0.16 * k;
        if (d.melting >= 1) { scene.remove(d.group); d.dead = true; }
        return;
      }
      if (d.pop != null && d.pop < 1) {
        d.pop = Math.min(1, d.pop + dt * 3.4);
        const e = 1 - Math.pow(1 - d.pop, 3);
        d.group.scale.setScalar(Math.max(0.001, e * (1 + 0.22 * Math.sin(d.pop * Math.PI))));
      }
      d.group.rotation.y = d.homeRot;
      d.group.rotation.z = Math.sin(t * 1.7 + d.phase) * 0.022;
      const dgs = d.group.userData && d.group.userData.goldSparkles;
      if (dgs) {
        for (const sp of dgs) {
          const k = 0.72 + Math.sin(t * 2.8 + sp.phase) * 0.28;
          sp.spr.material.opacity = 0.35 + 0.55 * Math.max(0, k);
          const sc = sp.base * (0.85 + 0.35 * k);
          sp.spr.scale.set(sc, sc, 1);
        }
      }
    });
    if (world.ducks.some((d) => d.dead)) world.ducks = world.ducks.filter((d) => !d.dead);
    // 크리스마스 루돌프 & 하늘 썰매 애니메이션
    if (world.xmasOn) {
      const sa = t * 0.24;
      const sx = Math.cos(sa) * 32;
      const sz = -4 + Math.sin(sa) * 28;
      const sy = 21.5 + Math.sin(t * 0.9) * 2.2;
      const nx = Math.cos(sa + 0.05) * 32;
      const nz = -4 + Math.sin(sa + 0.05) * 28;
      const ny = 21.5 + Math.sin((t + 0.2) * 0.9) * 2.2;
      skySledGroup.position.set(sx, sy, sz);
      skySledGroup.lookAt(nx, ny, nz);
      for (const r of [skyRud1, skyRud2]) {
        for (const lg of r.legs) lg.mesh.rotation.x = Math.sin(t * 9.5 + lg.phase) * 0.58;
        r.head.rotation.x = Math.sin(t * 4.2) * 0.08;
      }
      for (const tr of skyTrail) {
        tr.life += dt;
        if (tr.life >= tr.max) {
          tr.life = 0;
          const back = new THREE.Vector3(0, 0.6, -2.5).applyQuaternion(skySledGroup.quaternion).add(skySledGroup.position);
          tr.sp.position.set(back.x + (Math.random() - 0.5) * 1.1, back.y + (Math.random() - 0.5) * 0.8, back.z + (Math.random() - 0.5) * 1.1);
        }
        const p = tr.life / tr.max;
        tr.sp.material.opacity = (1 - p) * 0.85;
        const sc = (1 - p * 0.6) * 0.9;
        tr.sp.scale.set(sc, sc, 1);
      }

      /* --- 하늘 썰매에서 선물 떨어뜨리기 (야외 광장에서만: 오두막 실내 playerPos.y>50 이면 새로 떨어뜨리지 않음) --- */
      const outdoors = !(playerPos && playerPos.y > 50);
      xmasDropT -= dt;
      if (outdoors && xmasDropT <= 0) {
        xmasDropT = 1.8 + Math.random() * 0.8;
        const slot = xmasDrops.find((d) => !d.active);
        if (slot) {
          slot.active = true; slot.landed = false; slot.bounced = false; slot.restT = 0;
          slot.x = skySledGroup.position.x + (Math.random() - 0.5) * 1.3;
          slot.y = skySledGroup.position.y - 0.6;
          slot.z = skySledGroup.position.z + (Math.random() - 0.5) * 1.3;
          slot.vy = -2.2;
          slot.spin = (Math.random() < 0.5 ? -1 : 1) * (2.2 + Math.random() * 1.8);
          slot.restY = Math.max(0.2, groundHeight(slot.x, slot.z) + 0.2);
          slot.grp.visible = true;
          slot.grp.scale.setScalar(1);
          for (const m of slot.mats) m.opacity = 1;
          slot.grp.position.set(slot.x, slot.y, slot.z);
        } else {
          xmasDropT = 0.6;      // 풀이 꽉 찼으면 잠시 뒤
        }
      }
      for (const d of xmasDrops) {
        if (!d.active) continue;
        const g = d.grp;
        if (!d.landed) {
          d.vy -= 9.8 * dt;
          d.y += d.vy * dt;
          g.rotation.x += d.spin * dt;
          g.rotation.y += d.spin * 0.6 * dt;
          if (d.y <= d.restY) {
            d.y = d.restY;
            if (!d.bounced) { d.bounced = true; d.vy = 3.2; }      // 한 번 통통 본스
            else { d.vy = 0; d.landed = true; d.restT = 0; g.rotation.x = 0; g.rotation.z = 0; }
          }
        } else {
          d.restT += dt;
          /* 2026-12-23 pm5 윤승 님 — "선물은 떨어지고 30초뒤에 스르륵없어지게":
             바닥에 닿은 뒤 30초 동안 그대로 머물다가 2초 동안 스르륵 작아지며 투명해져 사라진다. */
          const hold = 30.0, fade = 2.0;
          if (d.restT >= hold + fade) { d.active = false; g.visible = false; continue; }
          if (d.restT > hold) {
            const k = Math.max(0, 1 - (d.restT - hold) / fade);
            const e = k * k * (3 - 2 * k);
            g.scale.setScalar(Math.max(0.02, e));
            for (const m of d.mats) m.opacity = e;
          }
        }
        g.position.set(d.x, d.y, d.z);
      }

      if (world.xmasGroundRudolphOn) {
        const ga = t * 0.14;
        const gx = Math.cos(ga) * 18.5 + Math.sin(t * 0.35) * 2.5;
        const gz = -4 + Math.sin(ga) * 17.5 + Math.cos(t * 0.28) * 2.2;
        const gy = groundHeight(gx, gz);
        const dx = gx - xmasGroundPos.x;
        const dz = gz - xmasGroundPos.z;
        if (dx * dx + dz * dz > 1e-6) {
          gRud.group.rotation.y = Math.atan2(dx, dz);
        }
        xmasGroundPos.set(gx, gy, gz);
        gRud.group.position.set(gx, gy, gz);
        for (const lg of gRud.legs) lg.mesh.rotation.x = Math.sin(t * 5.2 + lg.phase) * 0.42;
        gRud.head.rotation.x = Math.sin(t * 2.6) * 0.07;
        gRud.head.rotation.y = Math.sin(t * 1.4) * 0.15;
      }
    }

    // 축음기
    if (musicPlaying) world.gramophone.disc.rotation.y += dt * 4.2;
    // 오로라
    if (world.aurora) {
      /* 2026-12-23 pm5 윤승 님 — "이 각도에서 좀 불투명하자나 아예투명으로해줘":
         낮에는 오로라 막(200×48 반투명 평면)이 하늘에 뿌연 네모로 떠 보여서 아예 투명(안 보이게)으로 */
      world.aurora.material.map.offset.x = (t * 0.004) % 1;
      const auOp = (0.26 + Math.sin(t * 0.4) * 0.07) * Math.max(skyNightLevel, pinkSkyLevel * 0.55);
      world.aurora.material.opacity = auOp;
      world.aurora.visible = auOp > 0.01;
    }
    /* am7 — 핑크빛 하늘 동안 오로라 띠가 천천히 흐르며 번쩍인다 */
    if (world.pinkAurora) {
      if (pinkSkyLevel > 0.01) {
        world.pinkAurora.visible = true;
        world.pinkAurora.material.map.offset.x = (t * 0.012) % 1;
        /* am13 — pinkSkyLevel 최대 0.80 → pinkAurora opacity 최대 ≈0.624 (기존 1.0 기준 ≈0.78 의 ×0.80) */
        world.pinkAurora.material.opacity = pinkSkyLevel * (0.58 + 0.14 * Math.sin(t * 0.6) + 0.06 * Math.sin(t * 1.7));
      } else if (world.pinkAurora.visible) {
        world.pinkAurora.visible = false;
      }
    }
    // 눈
    {
      const arr = snow.pos;
      const cx = cameraPos.x, cz = cameraPos.z;
      const spMul = bdaySnowHeavy ? 2.15 : 1.0;
      for (let i = 0; i < snow.count; i++) {
        const iy = i * 3 + 1;
        arr[iy] -= dt * snow.speed[i] * spMul;
        arr[i * 3] += Math.sin(t * 0.6 + snow.phase[i]) * dt * 0.5;
        arr[i * 3 + 2] += Math.cos(t * 0.45 + snow.phase[i] * 1.3) * dt * 0.25;
        if (arr[iy] < -3) arr[iy] = 28;
        if (arr[i * 3] - cx > 33) arr[i * 3] -= 66;
        else if (arr[i * 3] - cx < -33) arr[i * 3] += 66;
        if (arr[i * 3 + 2] - cz > 33) arr[i * 3 + 2] -= 66;
        else if (arr[i * 3 + 2] - cz < -33) arr[i * 3 + 2] += 66;
      }
      snow.points.geometry.attributes.position.needsUpdate = true;
    }
  };

  world.snowResetScene = () => {};
  return world;
}
