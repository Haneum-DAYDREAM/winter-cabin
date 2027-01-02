/*
 * 캐릭터 — 밤비(아기사슴)·고양이·강아지·쥐양이·아기돼지 3D 모델과 애니메이션
 */
import * as THREE from './three.module.min.js';

/* ------------------------------------------------------------------ 캐릭터(밤비·고양이·강아지·쥐양이·아기돼지) */
export const SPECIES = ['deer', 'cat', 'dog', 'mouse', 'pig', 'sheep'];   // am101 #10 — 🐑 양 추가
export const SPECIES_LABEL = { deer: '밤비', cat: '고양이', dog: '강아지', mouse: '쥐양이', pig: '아기돼지', sheep: '양' };
export const SPECIES_EMOJI = { deer: '🦌', cat: '🐱', dog: '🐶', mouse: '🐭', pig: '🐷', sheep: '🐑' };
export const SPECIES_SCALE = { deer: 0.82, cat: 0.78, dog: 0.86, mouse: 0.72, pig: 0.78, sheep: 0.80 };

export const FUR_TONES = [
  { body: 0xbf8853, light: 0xf7e5cb, spot: 0xfff6e6, dark: 0xa06f41, name: '연갈색' },
  { body: 0x9d663a, light: 0xeed4b0, spot: 0xfff1dc, dark: 0x7d4d2a, name: '밤색' },
  { body: 0xe6d3b3, light: 0xfdf6e8, spot: 0xffffff, dark: 0xc9ae86, name: '크림' },
  { body: 0xc9c3bb, light: 0xf8f4ec, spot: 0xffffff, dark: 0xa9a29a, name: '회색' },
];
/* 아기돼지 털색 — 기본 0번이 확정 시안의 뽀얀 딸기우유빛(#fce2e6) */
export const PIG_TONES = [
  { body: 0xfce2e6, light: 0xfff2f4, spot: 0xfff8f9, dark: 0xf5ccd4, name: '딸기우유' },
  { body: 0xf7c9d3, light: 0xffeaf0, spot: 0xfff4f7, dark: 0xefb0bf, name: '분홍' },
  { body: 0xf8dfd2, light: 0xfff3ec, spot: 0xfffaf6, dark: 0xedc5b2, name: '살구우유' },
  { body: 0xe8d8ee, light: 0xf8eefc, spot: 0xfdf8ff, dark: 0xd6bfe0, name: '라벤더' },
];
/* 종마다 털색 팔레트가 다르다 — fur 인덱스는 어느 종에서든 0~3 그대로 쓴다 */
/* 🐑 am106 #26 — 양(sheep) 털은 크림·회색 2가지만 (FUR_TONES[2]=크림 · [3]=회색) */
export const SHEEP_TONES = [FUR_TONES[2], FUR_TONES[3]];
export function furTones(species) {
  if (species === 'pig') return PIG_TONES;
  if (species === 'sheep') return SHEEP_TONES;
  return FUR_TONES;
}
export const SCARF_COLORS = [0xc84a3e, 0x3d7c60, 0x40699e, 0xd98bb0, 0x8b6bb1, 0xd9a13f, 0x1f6b3d];
export const SCARF_NAMES = ['빨강', '초록', '파랑', '핑크', '보라', '노랑', '트리옷'];
export const HAT_TYPES = ['none', 'santa', 'beanie', 'earmuff', 'ribbon', 'rudolph', 'bokgeon', 'jobawi', 'gat', 'jokduri'];
/* am101 #4 — 전통 모자 4종 추가: 복건(검정 비단+금박) · 조바위(파스텔 겨울 모자) · 작은 갓(얇은 끈) · 꽃 족두리(파스텔 구슬·꽃) */
/* 🎀 am101 #24 — 산타모자·방울모자 탭 없앰 / 🎀 am102 #15 — 윤승 님 "조바위는 제외해줘": 프로필 꾸미기 선택지에서도 제외 */
export const HAT_HIDDEN = ['santa', 'beanie', 'jobawi'];
export const HAT_NAMES = { none: '민머리', santa: '산타모자', beanie: '방울모자', earmuff: '귀마개', ribbon: '리본', rudolph: '루돌프 코', bokgeon: '복건', jobawi: '조바위', gat: '작은 갓', jokduri: '꽃 족두리' };
export const HAT_NAMES_DEER = { none: '아기뿔', santa: '산타모자', beanie: '방울모자', earmuff: '귀마개', ribbon: '리본', rudolph: '루돌프 코', bokgeon: '복건', jobawi: '조바위', gat: '작은 갓', jokduri: '꽃 족두리' };
/* 🎀 am102 #13 — 윤승 님 "자동으로 족두리랑 갓 랜덤으로 씌워지게해줘 캐릭터들":
   별도 모자를 고르지 않은 캐릭터(hat 0 · hatPicked 없음)에게 꽃 족두리 / 작은 갓 중 하나를
   owner_id 기반 결정론적으로 자동 착용시킨다(같은 사람은 언제나 같은 모자). */
export const AUTO_HATS = ['gat', 'jokduri'];
export function autoHatIdxFor(key) {
  const s = String(key == null ? '' : key);
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0;
  return HAT_TYPES.indexOf(AUTO_HATS[h % AUTO_HATS.length]);
}
export function autoHatStyle(st, key) {
  if (!st) return st;
  if (st.hat === 0 && !st.hatPicked) st.hat = autoHatIdxFor(key);
  return st;
}

export function randomStyle(species) {
  /* am99 — 설날 한복 시즌: 무작위 모자에 산타모자(index 1)는 뽑지 않는다(직접 고르는 칩은 유지)
     am102 #15 — 숨김 모자(산타·방울·조바위)는 랜덤에서도 제외 */
  const hats = HAT_TYPES.map((h, i) => i).filter((i) => !HAT_HIDDEN.includes(HAT_TYPES[i]));
  return {
    species: species || SPECIES[Math.floor(Math.random() * SPECIES.length)],
    fur: (species === 'sheep') ? Math.floor(Math.random() * 2) : Math.floor(Math.random() * FUR_TONES.length),
    scarf: Math.floor(Math.random() * SCARF_COLORS.length),
    hat: hats[Math.floor(Math.random() * hats.length)],
  };
}
export function normalizeStyle(s, keyHint) {
  s = s || {};
  const mod = (v, n, d) => (Number.isFinite(v) ? ((Math.round(v) % n) + n) % n : d);
  let hat = mod(s.hat, HAT_TYPES.length, 0);
  if (HAT_HIDDEN.includes(HAT_TYPES[hat])) {
    /* 🎀 am102 #15 — 조바위 제거: 기존 저장값은 꽃 족두리 또는 작은 갓으로 폴백 (산타·방울은 기존대로 민머리) */
    if (HAT_TYPES[hat] === 'jobawi') hat = HAT_TYPES.indexOf(((mod(s.fur, 9, 0) + mod(s.scarf, 9, 0)) % 2) ? 'gat' : 'jokduri');
    else hat = 0;
  }
  const out = {
    species: SPECIES.includes(s.species) ? s.species : 'deer',
    fur: (s.species === 'sheep') ? (s.fur === 3 ? 1 : 0) : mod(s.fur, furTones(s.species).length, 0),   // 🐑 am106 #26 — 양은 크림(0)·회색(1)만, 다른 색은 크림으로 폴백
    scarf: mod(s.scarf, SCARF_COLORS.length, 0),
    hat,
  };
  if (s.hatPicked) out.hatPicked = true;                     // am102 #13 — 프로필에서 직접 고른 모자 (자동 착용 제외)
  if (keyHint != null) autoHatStyle(out, keyHint);            // am102 #13 — 안 고른 캐릭터에 꽃 족두리 / 작은 갓 자동
  return out;
}
export const styleKey = (s) => `${s.species}-${s.fur}-${s.scarf}-${s.hat}`;

export const PRESETS = [
  { species: 'deer', fur: 0, scarf: 0, hat: 0, label: '밤비' },
  { species: 'cat', fur: 2, scarf: 3, hat: 4, label: '고양이' },
  { species: 'dog', fur: 1, scarf: 2, hat: 3, label: '강아지' },   /* am101 #24 — 산타모자 제거 → 귀마개 */
  { species: 'mouse', fur: 3, scarf: 4, hat: 8, label: '쥐양이' },  /* am101 #24 — 방울모자 제거 → 조바위 · am102 #15 — 조바위 제외 → 작은 갓 */
  { species: 'pig', fur: 0, scarf: 3, hat: 0, label: '아기돼지' },
  { species: 'sheep', fur: 2, scarf: 4, hat: 9, label: '양' },
];

/* 마시멜로 김이·노릇 빛용 부드러운 원형 텍스처 */
const _puffTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 1, 32, 32, 31);
  gr.addColorStop(0, 'rgba(255,255,255,.95)');
  gr.addColorStop(0.42, 'rgba(255,247,236,.42)');
  gr.addColorStop(1, 'rgba(255,240,220,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();
const _warmTex = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 1, 32, 32, 31);
  gr.addColorStop(0, 'rgba(255,228,160,.85)');
  gr.addColorStop(0.35, 'rgba(255,186,92,.42)');
  gr.addColorStop(1, 'rgba(255,150,50,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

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
  const fur = furTones(species)[furIdx];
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

  // 밝은 얼굴 패치 (아기돼지는 경계선이 보이지 않게 피부색으로 부드럽게 이어 준다)
  const pg = g.createRadialGradient(cx, cy + 10, 20, cx, cy + 10, species === 'pig' ? 170 : 126);
  pg.addColorStop(0, hex(fur.light));
  pg.addColorStop(0.7, hex(fur.light));
  pg.addColorStop(1, species === 'pig' ? hex(fur.body) : 'rgba(0,0,0,0)');
  g.fillStyle = pg;
  g.beginPath();
  g.ellipse(cx, cy + 10, species === 'pig' ? 170 : 126, (species === 'pig' ? 170 : 118) * YS * 0.62, 0, 0, Math.PI * 2);
  g.fill();

  // 볼터치 (아기돼지는 확정 시안대로 발그레 없이 뽀얗게)
  if (species !== 'pig') for (const s2 of [-1, 1]) {
    const bx = cx + s2 * 86;
    const by = cy + 44;
    const bg = g.createRadialGradient(bx, by, 2, bx, by, 42);
    bg.addColorStop(0, 'rgba(246,160,174,0.55)');
    bg.addColorStop(0.62, 'rgba(246,160,174,0.26)');
    bg.addColorStop(1, 'rgba(246,160,174,0)');
    g.fillStyle = bg;
    g.beginPath();
    g.ellipse(bx, by, 42, 30 * YS * 0.7, 0, 0, Math.PI * 2);
    g.fill();
  }

  const eyeY = cy - 12;
  const gap = 46;
  const noseY = cy + 26;
  g.lineCap = 'round';

  // 입매 · 볼 · 점박이 · 수염만 텍스처로 (눈·코는 3D 구슬)
  if (species === 'pig') {
    /* 아기돼지 — 수염·점박이 없이 작은 미소 입매만 (돼지코는 3D) */
    g.strokeStyle = '#6b3e47';
    g.lineWidth = 4;
    g.beginPath();
    g.arc(cx, noseY + 30, 14, 0.15 * Math.PI, 0.85 * Math.PI);
    g.stroke();
  } else if (species === 'deer') {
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
    g.strokeStyle = 'rgba(255,252,244,0.92)';
    g.lineWidth = 2.8;
    for (const s2 of [-1, 1]) {
      for (let k = 0; k < 2; k++) {
        const y0 = noseY + 6 + k * 18;
        g.beginPath();
        g.moveTo(cx + s2 * 44, y0);
        g.quadraticCurveTo(cx + s2 * 92, y0 - 6 + k * 4, cx + s2 * 134, y0 - 10 + k * 8);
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
  } else if (species === 'sheep') {
    /* 🐑 am101 #10 — 양: 수염·점박이 없이 몽글몽글한 볼과 작은 미소 */
    g.strokeStyle = '#6a5548';
    g.lineWidth = 3.8;
    g.beginPath();
    g.arc(cx - 9, noseY + 26, 9, 0.05 * Math.PI, 0.95 * Math.PI);
    g.stroke();
    g.beginPath();
    g.arc(cx + 9, noseY + 26, 9, 0.05 * Math.PI, 0.95 * Math.PI);
    g.stroke();
    /* 🐑 am103 #15 — 얼굴에 있던 흰색 점 5개 제거 (윤승 님) */
  } else {
    g.strokeStyle = '#4a362a';
    g.lineWidth = 3.4;
    g.beginPath();
    g.arc(cx, noseY + 24, 10, 0.15 * Math.PI, 0.85 * Math.PI);
    g.stroke();
    g.strokeStyle = 'rgba(255,252,244,0.85)';
    g.lineWidth = 2.4;
    for (const s2 of [-1, 1]) {
      for (let k = 0; k < 2; k++) {
        const y0 = noseY + k * 16;
        g.beginPath();
        g.moveTo(cx + s2 * 42, y0);
        g.lineTo(cx + s2 * 106, y0 - 6 + k * 6);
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
  } else if (species === 'sheep') {
    /* 🐑 am101 #10 — 양: 몽글 크림 니트 */
    g.fillStyle = '#fbf6ec';
    g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgba(236,222,200,0.85)';
    for (let y = 20; y < H; y += 46) {
      for (let x = (Math.round(y / 46) % 2) * 26; x < W; x += 52) {
        g.beginPath(); g.arc(x, y, 10, 0, Math.PI * 2); g.fill();
      }
    }
    g.fillStyle = 'rgba(214,180,150,0.7)';
    g.fillRect(0, 0, W, 14);
    g.fillRect(0, H - 14, W, 14);
  } else if (species === 'pig') {
    // 아기돼지: 딸기우유 니트 — 크림 바탕에 연분홍 줄무니와 콩콩 점
    g.fillStyle = '#fdf1f4';
    g.fillRect(0, 0, W, H);
    g.fillStyle = '#f8d9e0';
    for (let y = 22; y < H; y += 56) g.fillRect(0, y, W, 14);
    g.fillStyle = 'rgba(240,170,186,0.8)';
    for (let y = 44; y < H; y += 56) {
      for (let x = (Math.round(y / 56) % 2) * 24; x < W; x += 48) {
        g.beginPath(); g.arc(x, y, 4.5, 0, Math.PI * 2); g.fill();
      }
    }
    g.fillStyle = 'rgba(241,157,171,0.55)';
    g.fillRect(0, 0, W, 12);
    g.fillRect(0, H - 12, W, 12);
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

/* ============================================================ 12/21 생일 파티 액세서리
   2026-12-14 윤승 님 — "모두 사슴 느낌의 가면무도회처럼 가면을 쓰고 싶은데" + "꽃깔(고깔) 모자 너무 귀엽겠다"
   · 🤍 화이트·골드 사슴 가면 : 아이보리 반가면 + 금빛 테두리·필리그리 + 눈 구멍 + 이마 별 + 작은 금빛 사슴 뿔
   · 🎉 생일 고깔모자 : 파스텔·골드 줄무늬 원뿔 + 금띠 + 꼭대기 폼폼이
   파티 모드(setPartyMode(true))면 buildPet 이 자동으로 붙이고, 이미 만든 캐릭터는 attachParty 로 붙였다 뗀다. */
let PARTY_LOOK = { mask: false, cone: false };
export function setPartyMode(opts) {
  if (typeof opts === 'boolean') {
    PARTY_LOOK = { mask: opts, cone: opts };
  } else if (opts) {
    PARTY_LOOK = { mask: !!opts.mask, cone: !!opts.cone };
  } else {
    PARTY_LOOK = { mask: false, cone: false };
  }
}
export function isPartyMode() { return PARTY_LOOK.mask || PARTY_LOOK.cone; }

const PARTY_GOLD = 0xe8bf70;
function partyGoldMat(emissive = 0.30) {
  return new THREE.MeshStandardMaterial({
    color: 0xf3d18b, metalness: 0.9, roughness: 0.26,
    emissive: 0x8a5f14, emissiveIntensity: emissive,
  });
}

/* --- 가면 텍스처 (아이보리 + 금 테두리 + 눈 구멍 + 이마 별) ---
   UV 를 쉘 지오메트리와 같은 식으로 계산해 눈 구멍이 눈 위에 정확히 오게 그린다.
   shell: phi [PI/2-0.98, +1.96], theta [1.00, +0.80]  (v=0 이 이마, v=1 이 눈 아래) */
const MASK_GEO = { phiStart: Math.PI / 2 - 0.76, phiLen: 1.52, thetaStart: 0.98, thetaLen: 0.86, R: 0.645 };
function maskUV(x, y) {
  const { R, phiStart, phiLen, thetaStart, thetaLen } = MASK_GEO;
  const theta = Math.acos(Math.max(-1, Math.min(1, y / R)));
  const z = Math.sqrt(Math.max(0, R * R - x * x - y * y));
  let phi = Math.atan2(z, -x);
  if (phi < 0) phi += Math.PI * 2;
  return { u: (phi - phiStart) / phiLen, v: (theta - thetaStart) / thetaLen };
}
let _maskTexCache = null;
const _maskTexVariants = {};
export function partyMaskTex(optVariant = 0) {
  if (!optVariant && _maskTexCache) return _maskTexCache;
  if (optVariant && _maskTexVariants[optVariant]) return _maskTexVariants[optVariant];
  const W = 640, H = 320;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  g.clearRect(0, 0, W, H);
  const eL = maskUV(-0.175, 0.02), eR = maskUV(0.175, 0.02);
  const ey = eL.v * H;                       // 가면 실루엣 기준 높이 (px)
  const ehL = maskUV(-0.175, -0.035);        // g.position.y = 0.055 올린 상태에서의 실제 눈 위치
  const eyHole = ehL.v * H;
  const xL = eL.u * W, xR = eR.u * W;        // 두 눈 (px)
  const cx = W / 2;

  /* 도미노 반가면 — 두 눈을 감싸고 콧대에서 살짝 내려오며, 양쪽 눈꼬리 위쪽에 뾰족한 날개 포인트(M자 크라운 팁)가 솟은 나비형 실루엣 */
  const sil = new Path2D();
  sil.moveTo(xL - 178, ey + 14);
  sil.lineTo(xL - 200, ey - 48);              // 바깥쪽 뾰족 팁 1
  sil.lineTo(xL - 156, ey - 32);              // 날개 사이 골
  sil.lineTo(xL - 144, ey - 108);             // 위쪽 뾰족 팁 2
  sil.bezierCurveTo(xL - 106, ey - 78, xL - 66, ey - 98, xL - 6, ey - 96);
  sil.bezierCurveTo(cx - 36, ey - 94, cx - 16, ey - 74, cx, ey - 74);
  sil.bezierCurveTo(cx + 16, ey - 74, cx + 36, ey - 94, cx + 46, ey - 96);
  sil.bezierCurveTo(xR + 66, ey - 98, xR + 106, ey - 78, xR + 144, ey - 108);
  sil.lineTo(xR + 156, ey - 32);              // 날개 사이 골
  sil.lineTo(xR + 200, ey - 48);              // 바깥쪽 뾰족 팁 1
  sil.lineTo(xR + 178, ey + 14);
  sil.bezierCurveTo(xR + 190, ey + 62, xR + 140, ey + 108, xR + 58, ey + 98);
  sil.bezierCurveTo(xR - 22, ey + 88, xR - 80, ey + 52, cx + 32, ey + 46);
  sil.bezierCurveTo(cx + 15, ey + 44, cx + 9, ey + 60, cx, ey + 60);
  sil.bezierCurveTo(cx - 9, ey + 60, cx - 15, ey + 44, cx - 32, ey + 46);
  sil.bezierCurveTo(cx - 80, ey + 52, xL + 22, ey + 88, xL - 58, ey + 98);
  sil.bezierCurveTo(xL - 140, ey + 108, xL - 190, ey + 62, xL - 178, ey + 14);
  sil.closePath();

  const fill = g.createLinearGradient(0, ey - 100, 0, ey + 90);
  fill.addColorStop(0, '#ffffff');
  fill.addColorStop(0.42, '#fdfaf2');
  fill.addColorStop(1, '#efe6d4');
  g.fillStyle = fill;
  g.fill(sil);

  /* 펄 하이라이트 */
  const glow = g.createRadialGradient(cx, ey - 10, 8, cx, ey - 10, 250);
  glow.addColorStop(0, 'rgba(255,255,255,0.92)');
  glow.addColorStop(1, 'rgba(255,255,255,0)');
  g.save(); g.clip(sil); g.globalAlpha = 0.55; g.fillStyle = glow; g.fillRect(0, 0, W, H); g.restore();

  /* 눈 구멍 — 실제 3D 눈 위치(eyHole)에 맞춰 큼직하게 투명으로 뚫는다 */
  const eyes = [[xL, eyHole], [xR, eyHole]];
  g.save();
  g.globalCompositeOperation = 'destination-out';
  for (const [hx, hy] of eyes) {
    g.beginPath(); g.ellipse(hx, hy, 64, 46, 0, 0, Math.PI * 2); g.fill();
  }
  g.restore();

  /* 눈 구멍 금테 — 가짜 속눈썹·깃털 선 없이 오직 깔끔하고 우아한 금빛 테두리만 */
  for (const [hx, hy] of eyes) {
    g.beginPath(); g.ellipse(hx, hy, 64, 46, 0, 0, Math.PI * 2);
    g.lineWidth = 7.5; g.strokeStyle = '#cf9f4d'; g.stroke();
    g.beginPath(); g.ellipse(hx, hy, 68, 50, 0, 0, Math.PI * 2);
    g.lineWidth = 2.4; g.strokeStyle = 'rgba(255,240,200,0.95)'; g.stroke();
  }

  /* 바깥 그림자선 + 금 테두리 (뾰족한 날개 끝이 살아나도록 miter 처리) */
  g.save();
  g.lineJoin = 'miter';
  g.miterLimit = 6;
  g.lineWidth = 16; g.strokeStyle = 'rgba(96,72,34,0.28)'; g.stroke(sil);
  g.lineWidth = 11; g.strokeStyle = '#c99b45'; g.stroke(sil);
  g.lineWidth = 5.0; g.strokeStyle = '#ffe7ad'; g.stroke(sil);
  g.restore();

  const star = (sx2, sy2, r, pts = 5) => {
    g.beginPath();
    for (let i = 0; i < pts * 2; i++) {
      const a = -Math.PI / 2 + (i * Math.PI) / pts;
      const rr = i % 2 ? r * 0.44 : r;
      const x = sx2 + Math.cos(a) * rr, y = sy2 + Math.sin(a) * rr;
      if (i === 0) g.moveTo(x, y); else g.lineTo(x, y);
    }
    g.closePath();
  };

  if (optVariant === 1) {
    /* 🌟 1안: 골드 스타 & 진주 비즈 (단정하고 클래식한 포인트) */
    star(cx, ey - 52, 22);
    g.fillStyle = '#f0c368'; g.fill();
    g.lineWidth = 2.5; g.strokeStyle = '#b98628'; g.stroke();
    star(cx, ey - 52, 10);
    g.fillStyle = '#fff9e6'; g.fill();
    /* 양쪽 눈꼬리 아래 영롱한 진주 3알씩 */
    for (const s of [-1, 1]) {
      const hx = s < 0 ? xL : xR;
      const pearls = [[hx + s * 78, ey + 28, 6.5], [hx + s * 64, ey + 48, 5.2], [hx + s * 46, ey + 60, 4.0]];
      for (const [px, py, pr] of pearls) {
        g.beginPath(); g.arc(px, py, pr, 0, Math.PI * 2);
        g.fillStyle = '#ffffff'; g.fill();
        g.lineWidth = 2.2; g.strokeStyle = '#cfa04c'; g.stroke();
      }
    }
  } else if (optVariant === 2) {
    /* 🎀 2안: 블러시 핑크 리본 & 골드 하트 (사랑스럽고 발랄한 포인트) */
    for (const s of [-1, 1]) {
      g.beginPath();
      g.moveTo(cx, ey - 50);
      g.bezierCurveTo(cx + s * 30, ey - 72, cx + s * 38, ey - 32, cx, ey - 50);
      g.fillStyle = '#f8a5bc'; g.fill();
      g.lineWidth = 2.8; g.strokeStyle = '#c9728c'; g.stroke();
      g.beginPath();
      g.moveTo(cx + s * 3, ey - 44);
      g.lineTo(cx + s * 18, ey - 22);
      g.lineWidth = 4.5; g.strokeStyle = '#f8a5bc'; g.stroke();
    }
    g.beginPath(); g.arc(cx, ey - 50, 7.5, 0, Math.PI * 2);
    g.fillStyle = '#ffd573'; g.fill();
    g.lineWidth = 2.2; g.strokeStyle = '#c49234'; g.stroke();
    /* 양쪽 볼 옆 작은 핑크 젬 포인트 */
    for (const s of [-1, 1]) {
      const hx = s < 0 ? xL : xR;
      g.beginPath(); g.arc(hx + s * 84, ey + 26, 6.5, 0, Math.PI * 2);
      g.fillStyle = '#f8a5bc'; g.fill();
      g.lineWidth = 2.2; g.strokeStyle = '#c49234'; g.stroke();
    }
  } else if (optVariant === 3) {
    /* 💎 3안: 아이스 블루 크리스탈 & 골드 윙 (우아한 겨울 왕실 포인트) */
    g.beginPath();
    g.moveTo(cx, ey - 74); g.lineTo(cx + 16, ey - 50); g.lineTo(cx, ey - 26); g.lineTo(cx - 16, ey - 50);
    g.closePath();
    g.fillStyle = '#8bd3ff'; g.fill();
    g.lineWidth = 3.2; g.strokeStyle = '#c49234'; g.stroke();
    star(cx, ey - 50, 9, 4);
    g.fillStyle = '#ffffff'; g.fill();
    /* 양쪽 눈꼬리 위로 뻗은 우아한 골드 윙 라인 + 작은 블루 보석 */
    for (const s of [-1, 1]) {
      const hx = s < 0 ? xL : xR;
      g.beginPath();
      g.moveTo(hx + s * 74, ey - 26);
      g.quadraticCurveTo(hx + s * 116, ey - 56, hx + s * 138, ey - 46);
      g.lineWidth = 5.5; g.strokeStyle = '#cf9f4d'; g.stroke();
      g.beginPath();
      g.moveTo(hx + s * 80, ey - 8);
      g.quadraticCurveTo(hx + s * 114, ey - 22, hx + s * 128, ey - 12);
      g.lineWidth = 4; g.strokeStyle = '#f0c368'; g.stroke();
      g.beginPath(); g.arc(hx + s * 96, ey + 20, 6.5, 0, Math.PI * 2);
      g.fillStyle = '#8bd3ff'; g.fill();
      g.lineWidth = 2.2; g.strokeStyle = '#c49234'; g.stroke();
    }
  } else {
    /* 기본 (1안 베이스) */
    star(cx, ey - 52, 19);
    g.fillStyle = '#f0c368'; g.fill();
    star(cx, ey - 52, 9);
    g.fillStyle = '#fff8e2'; g.fill();
  }

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  if (!optVariant) _maskTexCache = t;
  else _maskTexVariants[optVariant] = t;
  return t;
}

/* --- 고깔모자 텍스처 (아이보리·블러시·골드 사선 줄무늬) --- */
let _coneTexCache = null;
function partyConeTex() {
  if (_coneTexCache) return _coneTexCache;
  const W = 256, H = 256;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  g.fillStyle = '#fff8ee'; g.fillRect(0, 0, W, H);
  const bands = ['#f6becb', '#f0cd80', '#dce9f6', '#f6becb', '#f0cd80', '#dce9f6'];
  g.save();
  g.translate(-W, 0);
  for (let i = 0; i < 12; i++) {
    g.fillStyle = bands[i % bands.length];
    g.beginPath();
    const x = i * 64;
    g.moveTo(x, H); g.lineTo(x + 32, H); g.lineTo(x + 32 + H, 0); g.lineTo(x + H, 0);
    g.closePath(); g.fill();
  }
  g.restore();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(2, 1);
  _coneTexCache = t;
  return t;
}

/* --- 금빛 사슴 뿔 (한쪽) : 줄기 + 세 갈래 --- */
function partyAntler(side) {
  const g = new THREE.Group();
  const mat = partyGoldMat(0.34);
  const beam = (a, b, r1, r2) => {
    const av = new THREE.Vector3(...a), bv = new THREE.Vector3(...b);
    const dir = bv.clone().sub(av);
    const len = dir.length();
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r2, r1, len, 7), mat);
    m.position.copy(av).add(bv).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
    g.add(m);
    return m;
  };
  const s = side;
  /* 왕관 뒤쪽에서 돋아 고깔모자 옆으로 우아하게 뻗는 사슴 뿔 */
  beam([s * 0.175, 0.455, -0.055], [s * 0.285, 0.655, -0.085], 0.046, 0.034);
  beam([s * 0.285, 0.655, -0.085], [s * 0.355, 0.860, -0.115], 0.034, 0.013);
  /* 안쪽 갈래 */
  beam([s * 0.245, 0.585, -0.075], [s * 0.175, 0.760, -0.030], 0.026, 0.010);
  /* 바깥 갈래 */
  beam([s * 0.315, 0.715, -0.095], [s * 0.455, 0.790, -0.075], 0.022, 0.009);
  /* 끝 갈래 */
  beam([s * 0.345, 0.815, -0.110], [s * 0.390, 0.960, -0.140], 0.016, 0.007);
  return g;
}

/* --- 생일 고깔모자 : 원뿔 + 금띠 + 꼭대기 폼폼이 --- */
function partyConeHat() {
  const g = new THREE.Group();
  const cone = new THREE.Mesh(
    new THREE.ConeGeometry(0.335, 0.60, 30, 1, true),
    new THREE.MeshStandardMaterial({ map: partyConeTex(), roughness: 0.72, metalness: 0.05, side: THREE.DoubleSide })
  );
  cone.position.y = 0.30;
  g.add(cone);
  const gold = partyGoldMat(0.22);
  const band = new THREE.Mesh(new THREE.TorusGeometry(0.335, 0.026, 8, 34), gold);
  band.rotation.x = Math.PI / 2;
  band.position.y = 0.014;
  g.add(band);
  /* 폼폼이 — 폭신한 흰 공 여러 개 */
  const pomMat = new THREE.MeshStandardMaterial({ color: 0xfffdf8, roughness: 0.95 });
  const pom = new THREE.Group();
  pom.position.y = 0.612;
  for (const [x, y, z, r] of [[0, 0, 0, 0.072], [0.048, 0.03, 0.01, 0.05], [-0.046, 0.026, -0.012, 0.052], [0.012, -0.036, 0.038, 0.046], [-0.01, 0.045, -0.035, 0.044]]) {
    const b = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), pomMat);
    b.position.set(x, y, z);
    pom.add(b);
  }
  g.add(pom);
  /* 머리에 얹히는 각도 — 뒤로 살짝 젖혀 사슴 뿔과 겹치지 않게 */
  g.position.set(0, 0.455, -0.05);
  g.rotation.x = -0.12;
  g.rotation.z = 0.08;
  return g;
}

/* 2026-12-19 윤승 님 "눈사람에도 고깔모자씌우ㅜ줘" — 광장 눈사람 머리(반지름 0.58)에 맞춘 생일 고깔모자.
   밤비 머리(반지름 0.6) 기준으로 만든 partyConeHat 을 눈사람 머리 크기에 맞춰 살짝 줄여
   머리 중심(SNOWMAN_HEAD_Y)에 얹는다. 기본은 숨김 — 생일 모드(BDAY.applied)에서 보인다. */
export function buildSnowmanPartyHat() {
  const g = new THREE.Group();          // 눈사람 머리 중심 기준
  const hat = partyConeHat();
  const k = 0.58 / 0.60;                // 눈사람 머리 반지름 / 밤비 머리 반지름
  hat.scale.setScalar(k);
  hat.position.set(0, 0.455 * k, -0.02);
  hat.rotation.set(-0.10, 0, 0.06);
  g.add(hat);
  g.visible = false;
  return g;
}

/* 2026-12-23 pm6 윤승 님 — "눈사람들도 싼타모자쓰게해줘": 광장 눈사람 머리(반지름 0.58)에 맞춘 산타모자.
   밤비 캐릭터의 산타모자(hatType==='santa' · red 원뽐 + 흰 털 테두리 + 흰 폼폼)와 같은 비율·톤을
   머리 반지름 0.58 에 맞춰 살짝 줄여 쓴다.
   · 눈사람은 여러 개(유저가 만든 것 + 고정 + 왕눈사람)라서 Geometry/Material 은 한 번만 만들어
     모든 눈사람 산타모자가 나눠 쓴다 ( 메시 3개 · 새 Geometry 0개 ).
   · 기본은 숨김 — main.js 의 applySnowmanSantaHats(ALL_SANTA_DEFAULT) 가 켠다. */
const _snowSantaRes = (() => {
  let cache = null;
  return () => {
    if (cache) return cache;
    cache = {
      coneGeo: new THREE.ConeGeometry(0.38, 0.50, 16),
      brimGeo: new THREE.TorusGeometry(0.38, 0.075, 8, 22),
      pomGeo: new THREE.SphereGeometry(0.105, 12, 10),
      red: new THREE.MeshStandardMaterial({ color: 0xc9182b, roughness: 0.55, metalness: 0.02 }),
      white: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, metalness: 0.0 }),
    };
    for (const g of [cache.coneGeo, cache.brimGeo, cache.pomGeo, cache.red, cache.white]) g.userData.shared = true;   // am40
    return cache;
  };
})();
export function buildSnowmanSantaHat() {
  const R = _snowSantaRes();
  const g = new THREE.Group();          // 눈사람 머리 중심(SNOWMAN_HEAD_Y)에 붙인다
  const k = 0.58 / 0.60;                // 눈사람 머리 반지름 / 밤비 머리 반지름
  const cone = new THREE.Mesh(R.coneGeo, R.red);
  cone.position.set(0.02 * k, 0.72 * k, -0.05 * k);
  cone.rotation.z = 0.10;
  g.add(cone);
  const brim = new THREE.Mesh(R.brimGeo, R.white);
  brim.position.set(0, 0.55 * k, -0.04 * k);
  brim.rotation.x = Math.PI / 2;
  g.add(brim);
  const pom = new THREE.Mesh(R.pomGeo, R.white);
  pom.position.set(0.16 * k, 0.95 * k, -0.05 * k);
  g.add(pom);
  g.rotation.set(-0.06, 0, 0.04);       // 뒤로 살짝 젖히고 한쪽으로 기울여 자연스럽게
  g.visible = false;
  return g;
}

/* ============================================================ am101 #4 — 광장 눈사람 전원 '꽃 족두리' 통일
   윤승 님 — “광장 눈사람 5개는 전부 꽃 족두리로만 통일(기존 산타모자 없이 5개 모두 꽃 족두리!)”.
   캐릭터용 꽃 족두리(buildTraditionHat)를 그대로 나눠 쓰고, 눈사람 머리(반지름 0.58)에 맞춰 살짝 줄여 얹는다.
   · Geometry/Material 은 _hanbokPropRes 공용 캐시 그대로 (눈사람 수만큼 새 Geometry 0개) */
export function buildSnowmanTraditionHat(kind) {
  const g = new THREE.Group();
  const k2 = (kind === 'bokgeon' || kind === 'jobawi' || kind === 'gat') ? kind : 'jokduri';
  const hat = buildTraditionHat(k2);
  const k = 0.58 / 0.60;
  hat.scale.setScalar(k);
  hat.rotation.set(-0.06, 0, 0.04);
  g.add(hat);
  g.visible = false;
  g.userData.snowHatKind = k2;
  return g;
}
/* ⛄ am102 #9 — 윤승 님 "눈사람모자 바꾸고싶어 여러개로" → "골고루 ㄱㄱ": 복건 · 조바위 · 작은 갓 · 꽃 족두리 4종을 골고루
   (같은 공용 geo/mat · 호출부 main.js 가 눈사람마다 종류를 지정한다. 기존 이름은 호환용으로 남겨 둔다) */
export function buildSnowmanFlowerJokduri() {
  return buildSnowmanTraditionHat('jokduri');
}

/* --- 가면 (2안 블러시 핑크 리본 · 3안 아이스 블루 크리스탈 랜덤 배정) --- */
function partyMask() {
  const g = new THREE.Group();
  const { phiStart, phiLen, thetaStart, thetaLen, R } = MASK_GEO;
  const variant = Math.random() < 0.5 ? 2 : 3;
  const shell = new THREE.Mesh(
    new THREE.SphereGeometry(R, 48, 26, phiStart, phiLen, thetaStart, thetaLen),
    new THREE.MeshStandardMaterial({
      map: partyMaskTex(variant), transparent: true, alphaTest: 0.42,
      roughness: 0.38, metalness: 0.12, side: THREE.DoubleSide,
      emissive: 0x3b3222, emissiveIntensity: 0.16,
    })
  );
  g.add(shell);
  /* 2026-12-14 윤승 님 — "가면은 그냥 원래디자인에서 위로만 올라가게가 나은거같아ㅠ"
     + "2,3안 랜덤으로하고싶고" → 깔끔한 화이트·골드 가면 위에 2안(핑크 리본)·3안(블루 크리스탈) 랜덤 적용 */
  g.position.y = 0.055;
  return g;
}

function buildPartyAccessory() {
  const g = new THREE.Group();
  g.name = 'partyLook';
  const mask = partyMask();
  const antlerL = partyAntler(-1);
  const antlerR = partyAntler(1);
  const cone = partyConeHat();
  g.mask = mask;
  g.antlerL = antlerL;
  g.antlerR = antlerR;
  g.cone = cone;
  g.add(mask);
  g.add(antlerL);
  g.add(antlerR);
  g.add(cone);
  return g;
}

/* 2026-12-14 윤승 님: "응원봉모드할땐 가면 빼는게좋겟어 / 팝콘이랑 가면이 세트"
   가면(화이트·골드 사슴 가면 + 뿔)과 생일 고깔모자를 독립적으로 붙이고 뗀다. */
export function applyPartyLook(pet, { mask = false, cone = false } = {}) {
  if (!pet || !pet.head) return;
  if (!mask && !cone) {
    detachParty(pet);
    return;
  }
  if (!pet._party) {
    pet._party = buildPartyAccessory();
    pet.head.add(pet._party);
  }
  const p = pet._party;
  if (p.mask) p.mask.visible = !!mask;
  if (p.antlerL) p.antlerL.visible = !!mask;
  if (p.antlerR) p.antlerR.visible = !!mask;
  if (p.cone) p.cone.visible = !!cone;

  if (cone) {
    if (pet.hatGroup) {
      if (pet._hatWasVisible == null) pet._hatWasVisible = pet.hatGroup.visible;
      pet.hatGroup.visible = false;
    }
  } else {
    if (pet.hatGroup && pet._hatWasVisible != null) pet.hatGroup.visible = pet._hatWasVisible;
  }

  if (mask) {
    if (pet.antlers) {
      if (pet._antWasVisible == null) pet._antWasVisible = pet.antlers.visible;
      pet.antlers.visible = false;
    }
  } else {
    if (pet.antlers && pet._antWasVisible != null) pet.antlers.visible = pet._antWasVisible;
  }
}

/* 이미 만들어진 캐릭터에 파티 액세서리를 붙인다/뗀다 (모자·뿔은 잠시 숨김) */
export function attachParty(pet) {
  applyPartyLook(pet, { mask: true, cone: true });
}
export function detachParty(pet) {
  if (!pet || !pet._party) return;
  const g = pet._party;
  if (g.parent) g.parent.remove(g);
  pet._party = null;
  if (pet.hatGroup && pet._hatWasVisible != null) pet.hatGroup.visible = pet._hatWasVisible;
  if (pet.antlers && pet._antWasVisible != null) pet.antlers.visible = pet._antWasVisible;
}
export function applyParty(pet, on) {
  if (typeof on === 'object' && on !== null) {
    applyPartyLook(pet, on);
  } else if (on) {
    applyPartyLook(pet, { mask: true, cone: true });
  } else {
    detachParty(pet);
  }
}

/* 2026-12-14 윤승 님: "팬콘서트때 착장은 올화이트"
   스웨터·팔 슬리브·목도리·모자를 깨끗하고 포근한 순백 올화이트로 전환 */
const _whiteKnitMat = new THREE.MeshStandardMaterial({
  color: 0xffffff,
  roughness: 0.88,
  metalness: 0.02,
});
_whiteKnitMat.userData.shared = true;    // am40 — 캐릭터들이 나눠 쓰는 재질 (아바타 자원 반납 때 보호)
const _whiteScarfMat = new THREE.MeshStandardMaterial({
  color: 0xfafcff,
  roughness: 0.92,
  metalness: 0.01,
});
_whiteScarfMat.userData.shared = true;    // am40 — 공유 재질

export function applyAllWhite(pet, on = true) {
  if (!pet) return;
  const v = !!on;
  if (v) {
    if (!pet._origMats) {
      pet._origMats = {
        body: pet.body ? pet.body.material : null,
        sleeves: [],
        scarf: pet.scarf ? pet.scarf.material : null,
      };
      if (pet.arms) {
        for (const k of ['L', 'R']) {
          const arm = pet.arms[k];
          if (arm && arm.children && arm.children[0]) {
            pet._origMats.sleeves.push(arm.children[0].material);
          }
        }
      }
    }
    if (pet.body) pet.body.material = _whiteKnitMat;
    if (pet.arms) {
      for (const k of ['L', 'R']) {
        const arm = pet.arms[k];
        if (arm && arm.children && arm.children[0]) arm.children[0].material = _whiteKnitMat;
      }
    }
    if (pet.scarf) pet.scarf.material = _whiteScarfMat;
  } else if (pet._origMats) {
    if (pet.body && pet._origMats.body) pet.body.material = pet._origMats.body;
    if (pet.arms) {
      let idx = 0;
      for (const k of ['L', 'R']) {
        const arm = pet.arms[k];
        if (arm && arm.children && arm.children[idx]) {
          arm.children[0].material = pet._origMats.sleeves[idx] || pet._origMats.body;
        }
        idx++;
      }
    }
    if (pet.scarf && pet._origMats.scarf) pet.scarf.material = pet._origMats.scarf;
    pet._origMats = null;
  }
}

/* ============================================================ 🧧 am99 (#11) — 새해 한복 (산타복·산타모자 대체)
   윤승 님 — "산타복·산타모자 전부 빼고 한복으로 갈아입히자" · "은은한 연보라·연핑크·연하늘 톤으로" · "같은 색 말고 다양하게"
   · 저고리(윗옷) + 치마 + 흰 동정(깃) + 옷고름 + 노리개 — 저폴리 겹쳐 입기(스웨터·슬리브 위에 덮는다)
   · 팔레트 8종 — 메인: 연보라·연핑크·연하늘 / 보조: 옥색·크림·연살구·연노랑·백색회청 (진한 색·쨍한 원색 금지)
   · 배정: owner_id/닉네임 해시(hanbokIndexOf)로 결정론적 — 같은 사람은 같은 색 유지
   · NPC 한음(회색털)은 연하늘(index 2) 고정으로 청초하게 */
export const HANBOK_PALETTES = [
  /* am108 #34 — 윤승 님 "한복 너무 원색이야" → 우유 한 방울 탄 뽀얀 파스텔 팔레트로 전면 교체 (리본·치마도 더스티 톤) */
  { name: '밀크라벤더', top: 0xEAE0F6, skirt: 0xD6C8EE, ribbon: 0xB4A2D8, collar: 0xFFFDF8, band: 0xF3EDFB },
  { name: '베이비핑크', top: 0xFCE4EE, skirt: 0xF5CCDC, ribbon: 0xE3AAC2, collar: 0xFFFDF8, band: 0xFDF2F7 },
  { name: '밀키스카이', top: 0xDDEBF9, skirt: 0xC6DDF2, ribbon: 0xA5C2E3, collar: 0xFFFFFF, band: 0xEEF6FD },
  { name: '세이지크림', top: 0xE0F1E8, skirt: 0xC9E3D5, ribbon: 0xA4C9B5, collar: 0xFFFDF8, band: 0xF0F8F3 },
  { name: '소프트아이보리', top: 0xFCF4E0, skirt: 0xEFE4C8, ribbon: 0xD5C096, collar: 0xFFFFFF, band: 0xFDF9EE },
  { name: '살구크림',   top: 0xFCE9DB, skirt: 0xF6D6C2, ribbon: 0xE6B99E, collar: 0xFFFDF8, band: 0xFDF2EA },
  { name: '버터크림',   top: 0xFBF5D8, skirt: 0xEDE5BE, ribbon: 0xCEBF8F, collar: 0xFFFFFF, band: 0xFCF9E8 },
  { name: '포그블루',   top: 0xF0F3FB, skirt: 0xD8E0F1, ribbon: 0xB2C1E0, collar: 0xFFFFFF, band: 0xF5F7FC },
];
export function hanbokIndexOf(seed) {
  const s = String(seed == null ? '' : seed);
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return ((h >>> 0) % HANBOK_PALETTES.length);
}
/* ---------------------------------------------------------------- 🧵 am100 성능 최적화
   한복 메시가 캐릭터당 17개(재질 5개 새로 생성)라 다인원·콘서트에서 드로우콜이 크게 늘던 문제(2027-01-02 실기기 렉 제보):
   · 한복 몸통 전체(저고리·치마·허리띠·깃·고름·노리개·금박 장식)를 팔레트별 '병합 지오메트리 1개'로 캐시 → 모든 캐릭터가 공유
   · 소매(소매+커프+금박선)도 팔레트별 병합 지오메트리 1개 공유 (좌우 같은 메시)
   · 재질은 팔레트별 1개(vertexColors)만 전역 캐시 → 캐릭터당 새 재질 0개
   · frustumCulled 기본(true)으로 화면 밖이면 컷 · 그림자(castShadow/receiveShadow) 없음 유지
   · 콘서트 군중(관객·팬·공연자)은 소매 생략(simple) → 몸통 1메시
   → 캐릭터당 한복 드로우콜 17 → 3(일반) / 1(simple) */
const HB_GOLD = 0xF3E2BE;        // am108 #34 — 더 은은한 샴페인 골드
const HB_GOLD_DEEP = 0xE2C798;
let _hanbokGeoCache = {};
let _hanbokMatCache = {};
function _hbLathe(pts, seg) {
  return new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg);
}
/* 팔레트 1개의 한복 몸통(정적 파트) — 한 번 만들어 모든 아바타가 나눠 쓴다 */
function _hbBuildParts(pi, emblem) {
  const pal = HANBOK_PALETTES[((pi % HANBOK_PALETTES.length) + HANBOK_PALETTES.length) % HANBOK_PALETTES.length];
  const parts = [];
  /* ① 저고리 + ② 치마(밑단 물결) */
  const jeogori = _hbLathe([[0.512, 0.45], [0.527, 0.50], [0.531, 0.575], [0.517, 0.665], [0.482, 0.755], [0.421, 0.84], [0.341, 0.92], [0.272, 0.98], [0.20, 1.01]], 26);
  jeogori.userData._tmp = true; parts.push({ geo: jeogori, color: pal.top });
  const skirt = _hbLathe([[0.635, 0.175], [0.615, 0.235], [0.575, 0.31], [0.535, 0.39], [0.50, 0.46], [0.485, 0.505]], 40);
  {
    const p = skirt.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const r = Math.hypot(x, z);
      if (r < 1e-4) continue;
      const th = Math.atan2(z, x);
      const hem = Math.max(0, Math.min(1, (0.505 - y) / 0.33));
      const wave = Math.sin(th * 9 + 0.4) * hem * hem;
      const k = 1 + wave * 0.05;
      p.setX(i, x * k); p.setZ(i, z * k); p.setY(i, y - wave * 0.02);
    }
    skirt.computeVertexNormals();
  }
  skirt.userData._tmp = true; parts.push({ geo: skirt, color: pal.skirt });
  /* 허리 밴드 + 금박 얇은 선 */
  parts.push({ geo: new THREE.TorusGeometry(0.497, 0.033, 8, 30), pos: [0, 0.497, 0], rot: [Math.PI / 2, 0, 0], color: pal.collar, tmp: true });
  parts.push({ geo: new THREE.TorusGeometry(0.534, 0.0075, 6, 28), pos: [0, 0.497, 0], rot: [Math.PI / 2, 0, 0], color: HB_GOLD, tmp: true });
  /* ③ 깃(동정) — 흰 V자 두 줄 */
  const UP = new THREE.Vector3(0, 1, 0);
  const collarGeo = new THREE.CapsuleGeometry(0.032, 0.25, 6, 10); collarGeo.userData._tmp = true;
  for (const sx of [-1, 1]) {
    const A = new THREE.Vector3(sx * 0.175, 0.905, 0.335), B = new THREE.Vector3(sx * 0.015, 0.70, 0.512);
    const mid = A.clone().add(B).multiplyScalar(0.5);
    const q = new THREE.Quaternion().setFromUnitVectors(UP, B.clone().sub(A).normalize());
    parts.push({ geo: collarGeo, pos: [mid.x, mid.y, mid.z], quat: q, color: pal.collar });
  }
  /* ④ 옷고름 — 매듭 + 리본 두 줄 */
  const loopGeo = new THREE.TorusGeometry(0.05, 0.016, 8, 14); loopGeo.userData._tmp = true;
  for (const sx of [-1, 1]) parts.push({ geo: loopGeo, pos: [0.035 + sx * 0.05, 0.713, 0.515], rot: [0, 0, sx * 0.45], scl: [1, 0.8, 0.55], color: pal.ribbon });
  const knotGeo = new THREE.SphereGeometry(0.04, 12, 10); knotGeo.userData._tmp = true;
  parts.push({ geo: knotGeo, pos: [0.035, 0.713, 0.515], color: pal.ribbon });
  const ribGeo = new THREE.CapsuleGeometry(0.024, 0.14, 6, 8); ribGeo.userData._tmp = true;
  parts.push({ geo: ribGeo, pos: [0.02, 0.632, 0.518], rot: [-0.10, 0, 0], color: pal.ribbon });
  parts.push({ geo: ribGeo, pos: [-0.04, 0.645, 0.514], rot: [-0.10, 0, 0.16], scl: [0.65, 0.7, 0.65], color: pal.ribbon });
  /* ⑤ 노리개 — 매듭 + 술 (nk 그룹 rot.x -0.32 기준으로 미리 월드화) */
  const nq = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.32, 0, 0));
  const nkGeo = new THREE.SphereGeometry(0.03, 12, 10); nkGeo.userData._tmp = true;
  const ntailGeo = new THREE.CapsuleGeometry(0.016, 0.075, 5, 8); ntailGeo.userData._tmp = true;
  const nTasGeo = new THREE.CapsuleGeometry(0.028, 0.065, 6, 8); nTasGeo.userData._tmp = true;
  parts.push({ geo: nkGeo, pos: [-0.13, 0.445, 0.505], quat: nq, color: pal.ribbon });
  parts.push({ geo: ntailGeo, pos: [-0.13, 0.3786, 0.5270], quat: nq, color: pal.ribbon });
  parts.push({ geo: nTasGeo, pos: [-0.13, 0.3074, 0.5506], quat: nq, scl: [0.9, 1, 0.9], color: pal.band });
  /* ⑥ 금박 디테일 (#18 — 은은한 샴페인 골드): 치마 밑단 물결을 따라가는 작은 별 18개 · 고름 매듭 구슬 2개 · 노리개 구슬 */
  const starGeo = new THREE.OctahedronGeometry(0.018, 0); starGeo.userData._tmp = true;
  for (let k = 0; k < 18; k++) {
    const th = (k / 18) * Math.PI * 2, w = Math.sin(th * 9 + 0.4);
    const r = 0.640 * (1 + 0.05 * w), y = 0.181 - 0.02 * w;
    parts.push({ geo: starGeo, pos: [Math.cos(th) * r, y, Math.sin(th) * r], color: (k % 3 === 0) ? HB_GOLD_DEEP : HB_GOLD });
  }
  const beadGeo = new THREE.SphereGeometry(0.013, 8, 6); beadGeo.userData._tmp = true;
  parts.push({ geo: beadGeo, pos: [-0.015, 0.749, 0.522], color: HB_GOLD });
  parts.push({ geo: beadGeo, pos: [0.085, 0.749, 0.522], color: HB_GOLD });
  parts.push({ geo: new THREE.OctahedronGeometry(0.021, 0), pos: [-0.13, 0.474, 0.513], color: HB_GOLD_DEEP, tmp: true });
  /* ⑦ NPC 한음 가슴 중앙의 작고 귀여운 금박 원형 보 (#18 ③) */
  if (emblem) {
    const dome = new THREE.SphereGeometry(0.085, 16, 12); dome.userData._tmp = true;
    parts.push({ geo: dome, pos: [0, 0.79, 0.438], scl: [1, 1, 0.22], color: HB_GOLD });
    const ring = new THREE.TorusGeometry(0.056, 0.008, 6, 20); ring.userData._tmp = true;
    parts.push({ geo: ring, pos: [0, 0.79, 0.462], color: HB_GOLD_DEEP });
    const dot = new THREE.SphereGeometry(0.017, 8, 6); dot.userData._tmp = true;
    parts.push({ geo: dot, pos: [0, 0.79, 0.468], color: HB_GOLD_DEEP });
  }
  return parts;
}
function _hbBuildSleeveParts(pi) {
  const pal = HANBOK_PALETTES[((pi % HANBOK_PALETTES.length) + HANBOK_PALETTES.length) % HANBOK_PALETTES.length];
  return [
    { geo: new THREE.CapsuleGeometry(0.127, 0.17, 6, 14), pos: [0, -0.12, 0], color: pal.top, tmp: true },
    { geo: new THREE.TorusGeometry(0.104, 0.026, 8, 16), pos: [0, -0.243, 0.012], rot: [Math.PI / 2, 0, 0], color: pal.ribbon, tmp: true },
    { geo: new THREE.TorusGeometry(0.108, 0.008, 6, 16), pos: [0, -0.222, 0.012], rot: [Math.PI / 2, 0, 0], color: HB_GOLD, tmp: true },
  ];
}
/* 여러 파트 지오메트리를 하나로 병합(정점 색 포함). 파트 지오메트리는 임시라 병합 후 dispose */
function _hbMerge(parts) {
  const prepared = [];
  let vCount = 0;
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), E = new THREE.Euler(), C = new THREE.Color();
  for (const pt of parts) {
    let g = pt.geo.index ? pt.geo.toNonIndexed() : pt.geo.clone();
    Q.identity(); if (pt.quat) Q.copy(pt.quat); else if (pt.rot) Q.setFromEuler(E.set(pt.rot[0] || 0, pt.rot[1] || 0, pt.rot[2] || 0));
    M.compose(V.set(pt.pos ? pt.pos[0] : 0, pt.pos ? pt.pos[1] : 0, pt.pos ? pt.pos[2] : 0), Q, new THREE.Vector3(pt.scl ? pt.scl[0] : 1, pt.scl ? pt.scl[1] : 1, pt.scl ? pt.scl[2] : 1));
    g.applyMatrix4(M);
    const n = g.attributes.position.count;
    const col = new Float32Array(n * 3);
    C.set(pt.color); try { if (C.convertSRGBToLinear) C.convertSRGBToLinear(); } catch (e) {}
    for (let i = 0; i < n; i++) { col[i * 3] = C.r; col[i * 3 + 1] = C.g; col[i * 3 + 2] = C.b; }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    prepared.push(g); vCount += n;
  }
  const pos = new Float32Array(vCount * 3), nor = new Float32Array(vCount * 3), col = new Float32Array(vCount * 3);
  let o = 0;
  for (const g of prepared) {
    const n = g.attributes.position.count;
    pos.set(g.attributes.position.array, o * 3);
    nor.set(g.attributes.normal.array, o * 3);
    col.set(g.attributes.color.array, o * 3);
    o += n;
    g.dispose();
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  out.setAttribute('color', new THREE.BufferAttribute(col, 3));
  out.computeBoundingSphere(); out.computeBoundingBox();
  out.userData.shared = true;
  return out;
}
function _hbDisposeTmp(parts) {
  for (const pt of parts) { if (pt.tmp && pt.geo && pt.geo.dispose) pt.geo.dispose(); }
}
function hanbokGeoFor(pi, emblem) {
  const key = pi + (emblem ? 'e' : '');
  if (_hanbokGeoCache[key]) return _hanbokGeoCache[key];
  const parts = _hbBuildParts(pi, emblem);
  const body = _hbMerge(parts);
  _hbDisposeTmp(parts);
  _hanbokGeoCache[key] = body;
  return body;
}
function hanbokSleeveGeoFor(pi) {
  const key = 's' + pi;
  if (_hanbokGeoCache[key]) return _hanbokGeoCache[key];
  const parts = _hbBuildSleeveParts(pi);
  const sleeve = _hbMerge(parts);
  _hbDisposeTmp(parts);
  _hanbokGeoCache[key] = sleeve;
  return sleeve;
}
/* 팔레트별 공유 재질 1개 (vertexColors) — 비단 광택: 약한 metalness·낮춘 roughness + 미세 emissive 쉬머 */
function hanbokMatFor(pi) {
  if (_hanbokMatCache[pi]) return _hanbokMatCache[pi];
  const pal = HANBOK_PALETTES[((pi % HANBOK_PALETTES.length) + HANBOK_PALETTES.length) % HANBOK_PALETTES.length];
  const m = new THREE.MeshStandardMaterial({
    color: 0xffffff, vertexColors: true, roughness: 0.60, metalness: 0.16, side: THREE.DoubleSide,
    emissive: pal.top, emissiveIntensity: 0.035,   // am108 #34 — 은은하게 낮춤
  });
  m.userData.sharedMat = true;      // 투명인간(stealth)처럼 내 아바타 재질만 바꿔야 할 때는 복제해서 쓴다
  m.name = 'hanbokSilk_' + pal.name;
  _hanbokMatCache[pi] = m;
  return m;
}
export function hanbokShimmer(t) {
  /* 미세 실크 쉬머 — 팔레트 8개 공유 재질의 emissiveIntensity 만 천천히 숨쉬게 (프레임 비용 미미) */
  for (const k in _hanbokMatCache) {
    const m = _hanbokMatCache[k];
    const pi = Number(k.charAt(0)) || 0;
    m.emissiveIntensity = 0.032 + 0.010 * Math.sin((t || 0) * 1.7 + pi * 0.8);
  }
}
function buildHanbokFor(pet, pi, opts) {
  const emblem = !!(opts && opts.emblem);
  const simple = !!(opts && opts.simple);
  const pal = HANBOK_PALETTES[((pi % HANBOK_PALETTES.length) + HANBOK_PALETTES.length) % HANBOK_PALETTES.length];
  const mat = hanbokMatFor(pi);
  const g = new THREE.Group();
  g.name = 'hanbok';
  const bodyMesh = new THREE.Mesh(hanbokGeoFor(pi, emblem), mat);
  bodyMesh.castShadow = false; bodyMesh.receiveShadow = false;
  g.add(bodyMesh);
  g.traverse((o) => { if (o.isMesh && o.frustumCulled === false) o.frustumCulled = true; });
  pet.rig.add(g);
  const sleeves = [];
  if (pet.arms && !simple) {
    const sgeo = hanbokSleeveGeoFor(pi);
    for (const k of ['L', 'R']) {
      const arm = pet.arms[k]; if (!arm) continue;
      const sg = new THREE.Group(); sg.name = 'hanbokSleeve';
      const sm = new THREE.Mesh(sgeo, mat);
      sm.castShadow = false; sm.receiveShadow = false;
      sg.add(sm);
      arm.add(sg); sleeves.push(sg);
    }
  }
  return { group: g, sleeves, mats: null, pal, mat, pi, emblem, simple };
}
/* 한복 입히기/벗기기 — pet._hanbok 에 기억한다. on=false 면 원래 목도리·모자 상태로 되돌린다 */
export function applyHanbok(pet, on = true, paletteIdx, opts) {
  if (!pet || !pet.rig) return -1;
  const N = HANBOK_PALETTES.length;
  const pi = (paletteIdx == null) ? (pet._hanbokPi == null ? 0 : pet._hanbokPi) : (((Math.round(paletteIdx) % N) + N) % N);
  const emblem = !!(opts && opts.emblem);
  const simple = !!(opts && opts.simple);
  pet._hanbokPi = pi;
  if (!on) {
    if (pet._hanbok) { pet._hanbok.group.visible = false; for (const s of pet._hanbok.sleeves) s.visible = false; }
    if (pet.bokjumeoni) pet.bokjumeoni.visible = false;   // am101 #5 — 한복 벗으면 손 복주머니도 숨김
    if (pet._hanbokHid) {
      if (pet.scarf && pet._hanbokHid.scarf != null) pet.scarf.visible = pet._hanbokHid.scarf;
      if (pet.scarfKnot && pet._hanbokHid.knot != null) pet.scarfKnot.visible = pet._hanbokHid.knot;
      if (pet.hatGroup && pet._hanbokHid.hat != null) pet.hatGroup.visible = pet._hanbokHid.hat;
      pet._hanbokHid = null;
    }
    return pi;
  }
  const h = pet._hanbok;
  if (!h || h.group.parent !== pet.rig || h.pi !== pi || h.emblem !== emblem || h.simple !== simple) {
    if (h) {
      if (h.group.parent) h.group.parent.remove(h.group);
      for (const s of h.sleeves) if (s.parent) s.parent.remove(s);
    }
    pet._hanbok = buildHanbokFor(pet, pi, { emblem, simple });
  }
  pet._hanbok.group.visible = true;
  for (const s of pet._hanbok.sleeves) s.visible = true;
  if (pet.bokjumeoni) pet.bokjumeoni.visible = true;   // am101 #5 — 한복 착용 중 손 복주머니
  /* 한복을 입으면 knit 목도리·산타모자는 잠시 숨긴다 (벗으면 원래대로) */
  if (!pet._hanbokHid) pet._hanbokHid = { scarf: null, knot: null, hat: null };
  if (pet.scarf) { if (pet._hanbokHid.scarf == null) pet._hanbokHid.scarf = pet.scarf.visible; pet.scarf.visible = false; }
  if (pet.scarfKnot) { if (pet._hanbokHid.knot == null) pet._hanbokHid.knot = pet.scarfKnot.visible; pet.scarfKnot.visible = false; }
  if (pet.hatGroup && pet.style && HAT_TYPES[pet.style.hat] === 'santa') { if (pet._hanbokHid.hat == null) pet._hanbokHid.hat = pet.hatGroup.visible; pet.hatGroup.visible = false; }
  return pi;
}
export function hanbokStats() {
  let geos = 0, mats = 0;
  for (const k in _hanbokGeoCache) geos++;
  for (const k in _hanbokMatCache) mats++;
  return { geos, mats };
}

/* ============================================================ am101 #4·#5 — 전통 모자 4종 · 복주머니 손소품 공용 자원
   윤승 님 — “복건(검정 비단+금박) · 조바위(파스텔 겨울 모자) · 작은 갓(얇은 끈) · 꽃 족두리(파스텔 구슬·꽃)”,
   한복 캐릭터 손에 아담한 복주머니.
   모든 캐릭터가 같은 Geometry/Material 을 나눠 쓴다 (새 Geometry 0개 · 메모리 최소). */
const _hanbokPropRes = (() => {
  let c = null;
  return () => {
    if (c) return c;
    const G = {
      sphere: new THREE.SphereGeometry(1, 14, 10),
      sphereLo: new THREE.SphereGeometry(1, 10, 8),
      cone: new THREE.ConeGeometry(1, 1, 14),
      cyl: new THREE.CylinderGeometry(1, 1, 1, 14),
      cylTaper: new THREE.CylinderGeometry(1, 0.82, 1, 14),
      torus: new THREE.TorusGeometry(1, 0.085, 8, 22),
      box: new THREE.BoxGeometry(1, 1, 1),
      octa: new THREE.OctahedronGeometry(1, 0),
    };
    const mat = (color, o) => new THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.86, metalness: 0 }, o || {}));
    const M = {
      black: mat(0x1c1f2b, { roughness: 0.58, metalness: 0.1 }),
      blackSoft: mat(0x272b3a, { roughness: 0.72 }),
      gold: mat(0xe8bb4c, { roughness: 0.34, metalness: 0.72, emissive: 0x3a2a07, emissiveIntensity: 0.3 }),
      goldSoft: mat(0xf3d27a, { roughness: 0.5, metalness: 0.42 }),
      cream: mat(0xfff3e2, { roughness: 0.92 }),
      furWhite: mat(0xfffaf2, { roughness: 0.97 }),
      pink: mat(0xf6b3c6, { roughness: 0.84 }),
      pinkDeep: mat(0xec8fa9, { roughness: 0.8 }),
      mint: mat(0xb9e6d3, { roughness: 0.84 }),
      lavender: mat(0xcbb8f2, { roughness: 0.84 }),
      red: mat(0xd6353e, { roughness: 0.5, emissive: 0x3a0508, emissiveIntensity: 0.36 }),
      sky: mat(0xa9d8f5, { roughness: 0.84 }),
    };
    for (const g of Object.values(G)) g.userData.shared = true;
    for (const m of Object.values(M)) m.userData.shared = true;
    c = { G, M };
    return c;
  };
})();

/* am101 #4 — 전통 모자 4종을 head 로컬 좌표계에 만든다 (공용 geo/mat) */
function buildTraditionHat(kind) {
  const { G, M } = _hanbokPropRes();
  const g = new THREE.Group();
  const add = (geo, m, sx, sy, sz, x, y, z, rx = 0, ry = 0, rz = 0) => {
    const me = new THREE.Mesh(geo, m);
    me.scale.set(sx, sy, sz); me.position.set(x, y, z); me.rotation.set(rx, ry, rz);
    me.castShadow = false; me.receiveShadow = false; g.add(me);
    return me;
  };
  if (kind === 'bokgeon') {
    /* ① 복건 — 검정 비단 두건 + 금박 테두리·금박 무늬 (도령님) */
    add(G.sphere, M.black, 0.60, 0.46, 0.59, 0, 0.44, -0.02);
    add(G.torus, M.gold, 0.565, 0.565, 0.50, 0, 0.37, 0.02, Math.PI / 2, 0, 0);
    add(G.box, M.blackSoft, 0.52, 0.42, 0.07, 0, 0.22, -0.50, 0.16, 0, 0);   // 뒤로 떨어지는 두건 자락
    add(G.box, M.blackSoft, 0.055, 0.10, 0.62, 0, 0.88, -0.02);               // 꼭대기 능선
    add(G.octa, M.gold, 0.085, 0.085, 0.03, 0, 0.55, 0.535);                   // 이마 위 금박 문양
    add(G.octa, M.gold, 0.05, 0.05, 0.02, -0.3, 0.5, 0.45, 0, 0.5, 0);
    add(G.octa, M.gold, 0.05, 0.05, 0.02, 0.3, 0.5, 0.45, 0, -0.5, 0);
    add(G.sphereLo, M.gold, 0.055, 0.055, 0.05, 0, 0.95, -0.02);
  } else if (kind === 'jobawi') {
    /* ② 조바위 — 따뜻한 파스텔(분홍) 털 테두리 겨울 모자 + 앞 장식 */
    add(G.sphere, M.pink, 0.62, 0.50, 0.62, 0, 0.42, -0.02);
    add(G.torus, M.furWhite, 0.60, 0.60, 0.62, 0, 0.39, -0.02, Math.PI / 2, 0, 0);
    add(G.sphere, M.cream, 0.17, 0.24, 0.13, -0.52, 0.14, 0.02);
    add(G.sphere, M.cream, 0.17, 0.24, 0.13, 0.52, 0.14, 0.02);
    add(G.sphereLo, M.pinkDeep, 0.09, 0.09, 0.07, 0, 0.78, 0.16);
    add(G.sphereLo, M.goldSoft, 0.045, 0.045, 0.04, 0, 0.78, 0.235);
    add(G.sphereLo, M.furWhite, 0.065, 0.065, 0.06, 0, 0.97, 0.02);
    add(G.torus, M.cream, 0.42, 0.42, 0.32, 0, 0.55, -0.02, Math.PI / 2, 0, 0);
  } else if (kind === 'gat') {
    /* ③ 작은 갓 — 귀를 가리지 않는 아담한 챙 + 얇은 끈
       🎩 am103 #14 — 윤승 님 "갓이 머리 위에 둥둥 떠 보입니다": y 를 0.12 내려 머리에 자연스럽게 얹히게 (귀 안 뚫음 유지) */
    add(G.cyl, M.black, 0.74, 0.03, 0.74, 0, 0.48, -0.02);
    add(G.torus, M.blackSoft, 0.72, 0.72, 0.42, 0, 0.485, -0.02, Math.PI / 2, 0, 0);
    add(G.cylTaper, M.black, 0.27, 0.34, 0.27, 0, 0.64, -0.02);
    add(G.torus, M.goldSoft, 0.255, 0.255, 0.26, 0, 0.495, -0.02, Math.PI / 2, 0, 0);
    add(G.sphereLo, M.goldSoft, 0.04, 0.04, 0.04, 0.2, 0.78, -0.02);
    /* 얇은 턱끈 — 귀 안쪽을 따라 내려오는 가는 끈 */
    add(G.cyl, M.blackSoft, 0.014, 0.62, 0.014, -0.40, 0.22, 0.10, 0, 0, -0.22);
    add(G.cyl, M.blackSoft, 0.014, 0.62, 0.014, 0.40, 0.22, 0.10, 0, 0, 0.22);
    add(G.sphereLo, M.goldSoft, 0.035, 0.05, 0.03, 0, -0.10, 0.50);
  } else if (kind === 'jokduri') {
    /* ④ 꽃 족두리 — 파스텔 꽃 장식 · 구슬 · 금테의 작은 족두리 */
    add(G.cylTaper, M.pink, 0.34, 0.24, 0.32, 0, 0.64, -0.02);
    add(G.torus, M.gold, 0.33, 0.33, 0.30, 0, 0.77, -0.02, Math.PI / 2, 0, 0);
    add(G.torus, M.goldSoft, 0.345, 0.345, 0.30, 0, 0.535, -0.02, Math.PI / 2, 0, 0);
    /* 꽃잎 5장 + 꽃심 */
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2;
      add(G.sphereLo, i % 2 ? M.cream : M.pinkDeep, 0.085, 0.085, 0.055, Math.cos(a) * 0.16, 0.90, 0.03 + Math.sin(a) * 0.10);
    }
    add(G.sphereLo, M.goldSoft, 0.065, 0.065, 0.06, 0, 0.90, 0.06);
    for (const [bx, by, bz, m] of [[-0.30, 0.84, 0.08, M.mint], [0.30, 0.84, 0.08, M.lavender], [-0.22, 0.80, -0.28, M.sky], [0.22, 0.80, -0.28, M.mint], [0, 0.96, -0.24, M.lavender]]) {
      add(G.sphereLo, m, 0.055, 0.055, 0.055, bx, by, bz);
    }
    add(G.sphereLo, M.cream, 0.04, 0.04, 0.04, -0.12, 0.95, 0.16);
    add(G.sphereLo, M.cream, 0.04, 0.04, 0.04, 0.12, 0.95, 0.16);
    /* 옆으로 늘어뜨린 파스텔 구슬 끈 */
    add(G.cyl, M.goldSoft, 0.012, 0.16, 0.012, -0.36, 0.52, 0.04, 0, 0, -0.25);
    add(G.cyl, M.goldSoft, 0.012, 0.16, 0.012, 0.36, 0.52, 0.04, 0, 0, 0.25);
    add(G.sphereLo, M.pinkDeep, 0.04, 0.04, 0.04, -0.40, 0.44, 0.04);
    add(G.sphereLo, M.mint, 0.04, 0.04, 0.04, 0.40, 0.44, 0.04);
  }
  return g;
}

/* am101 #5 — 한복 캐릭터 손에 들고 다니는 아담한 복주머니 (공용 geo/mat) */
function buildBokjumeoniHand() {
  const { G, M } = _hanbokPropRes();
  const g = new THREE.Group();
  g.name = 'bokjumeoniHand';
  const add = (geo, m, sx, sy, sz, x, y, z) => {
    const me = new THREE.Mesh(geo, m);
    me.scale.set(sx, sy, sz); me.position.set(x, y, z);
    me.castShadow = false; me.receiveShadow = false; g.add(me); return me;
  };
  add(G.cyl, M.gold, 0.014, 0.07, 0.014, 0, -0.02, 0);          // 고리 끈
  add(G.cylTaper, M.gold, 0.055, 0.055, 0.05, 0, -0.08, 0);      // 금빛 주둥이
  add(G.sphere, M.red, 0.115, 0.125, 0.10, 0, -0.20, 0);        // 복주머니 몸통
  add(G.sphereLo, M.goldSoft, 0.038, 0.038, 0.03, 0, -0.185, 0.088);   // 금박 무늬
  add(G.cyl, M.gold, 0.022, 0.08, 0.022, 0, -0.345, 0);        // 금빛 술
  g.scale.setScalar(0.88);
  return g;
}

export function buildPet(style) {
  const st = normalizeStyle(style);
  const species = st.species;
  const fur = furTones(species)[st.fur];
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
  /* 아기돼지 전용 — 귀 안쪽·돼지코·콧구멍 (확정 시안 색) */
  const matEarIn = species === 'pig' ? soft(0xf19dab, 0.75) : matPink;
  const matSnout = soft(0xf6a6b6, 0.48);
  const matNostril = soft(0x5c2b35, 0.4);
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
  /* 🐑 am104 #54 — 얼굴 텍스처/머티리얼 안전 생성: 텍스처 생성이 실패해도(모바일 캔버스 한계 등) 검은 얼굴이 되지 않게
     밝은 털색(color: fur.light)으로 폴백하고, 양은 자체 발광(emissiveMap)을 살짝 더해 밤·그늘에서도 뽀얀 얼굴을 유지한다 */
  let _faceTex = null;
  try { _faceTex = faceTexture(species, st.fur); } catch (e) { _faceTex = null; }
  const _faceMat = new THREE.MeshStandardMaterial(_faceTex
    ? { map: _faceTex, roughness: 0.95, metalness: 0 }
    : { color: fur.light, roughness: 0.95, metalness: 0 });
  if (species === 'sheep') {
    if (_faceTex) { _faceMat.emissive = new THREE.Color(0xffffff); _faceMat.emissiveMap = _faceTex; _faceMat.emissiveIntensity = 0.26; }
    else { _faceMat.color = new THREE.Color(0xfdf6e8); _faceMat.emissive = new THREE.Color(0xfdf6e8); _faceMat.emissiveIntensity = 0.35; }
  }
  const headMesh = new THREE.Mesh(new THREE.SphereGeometry(0.6, 32, 24), _faceMat);
  headMesh.scale.set(1.04, 0.93, 1.0);
  headMesh.rotation.y = -Math.PI / 2;   // 텍스처 가운데(u=0.5)가 정면(+z)을 보게
  head.add(headMesh);

  const ears = [];
  const spots = [];
  let antlerGroup = null;

  // 반질반질 3D 구슬 눈 + 작은 하이라이트 2개
  const matEye = new THREE.MeshStandardMaterial({ color: 0x1b1512, roughness: 0.18, metalness: 0.05 });
  const matGlint = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const eyeGap = 0.175;
  for (const sx of [-1, 1]) {
    const eye = ball(0.105, matEye, sx * eyeGap, 0.02, 0.545, head, 20);
    eye.scale.set(1.0, 1.14, 0.7);
    const g1 = ball(0.03, matGlint, sx * eyeGap - 0.028, 0.062, 0.605, head, 10);
    g1.castShadow = false;
    const g2 = ball(0.015, matGlint, sx * eyeGap + 0.03, -0.028, 0.605, head, 8);
    g2.castShadow = false;
  }
  // 도톰한 볼살
  for (const sx of [-1, 1]) {
    const cheek = ball(0.2, matBody, sx * 0.3, -0.19, 0.27, head, 16);
    cheek.scale.set(1.0, 0.82, 0.7);
  }
  // 작은 주둥이 (아기돼지는 얼굴과 같은 뽀얀 피부색)
  const muzzle = ball(0.185, species === 'pig' ? matBody : matLight, 0, -0.165, 0.41, head, 18);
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
  const isRudolph = hatType === 'rudolph';
  const rudolphMat = isRudolph
    ? new THREE.MeshStandardMaterial({ color: 0xe6202a, emissive: 0xd91824, emissiveIntensity: 0.68, roughness: 0.22, metalness: 0.05 })
    : noseMat;
  if (species !== 'pig') {
    /* 아기돼지는 코 방울 대신 아래에서 만드는 둥근 돼지코가 달린다 */
    const noseBall = ball(isRudolph ? 0.088 : noseSpec.r, rudolphMat, 0, isRudolph ? -0.105 : noseSpec.y, isRudolph ? 0.635 : noseSpec.z, head, 16);
    noseBall.scale.set(isRudolph ? 1.05 : 1.25, isRudolph ? 1.0 : noseSpec.sy, isRudolph ? 1.0 : 0.7);
    if (isRudolph) {
      const ng = ball(0.022, new THREE.MeshBasicMaterial({ color: 0xffd6d8 }), -0.028, -0.075, 0.705, head, 8);
      ng.castShadow = false;
    }
  } else if (isRudolph) {
    /* 아기돼지 + 루돌프 코: 돼지코 앞에 작은 빨간 코 방울 */
    const rud = ball(0.082, rudolphMat, 0, -0.098, 0.705, head, 16);
    rud.scale.set(1.05, 1.0, 0.9);
    const rg = ball(0.02, new THREE.MeshBasicMaterial({ color: 0xffd6d8 }), -0.026, -0.07, 0.772, head, 8);
    rg.castShadow = false;
  }

  let tailKind = 'deer';

  if (species === 'pig') {
    /* 아기돼지(확정 시안) — 앞으로 살짝 접힌 넓은 귀 + 둥근 납작 돼지코 */
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.42, 0.36, 0.04);
      ear.rotation.z = sx * 0.46;
      ear.rotation.y = sx * -0.18;
      head.add(ear);
      const base = ball(0.24, matBody, 0, 0.08, 0, ear, 16);
      base.scale.set(0.95, 1.05, 0.30);
      const flap = ball(0.18, matBody, 0, 0.16, 0.10, ear, 14);
      flap.scale.set(0.92, 0.72, 0.28);
      flap.rotation.x = 0.85;
      const inner = ball(0.14, matEarIn, 0, 0.08, 0.045, ear, 14);
      inner.scale.set(0.85, 0.7, 0.16);
      ears.push(ear);
    }
    // 둥근 납작 타원 돼지코 + 세로 콧구멍 2개
    const snoutGroup = new THREE.Group();
    snoutGroup.position.set(0, -0.115, 0.595);
    head.add(snoutGroup);
    const snout = new THREE.Mesh(new THREE.SphereGeometry(0.155, 22, 16), matSnout);
    snout.scale.set(1.24, 0.84, 0.56);
    snoutGroup.add(snout);
    for (const sx of [-1, 1]) {
      const hole = new THREE.Mesh(new THREE.SphereGeometry(0.027, 12, 10), matNostril);
      hole.scale.set(0.75, 1.25, 0.6);
      hole.position.set(sx * 0.056, 0.004, 0.076);
      snoutGroup.add(hole);
    }
    tailKind = 'pig';
  } else if (species === 'deer') {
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
    antlerGroup = new THREE.Group();
    head.add(antlerGroup);
    for (const sx of [-1, 1]) {
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.038, 0.22, 7), matAntler);
      base.position.set(sx * 0.25, 0.5, -0.08);
      base.rotation.z = sx * 0.28;
      antlerGroup.add(base);
      const branch = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.026, 0.12, 6), matAntler);
      branch.position.set(sx * 0.32, 0.56, -0.08);
      branch.rotation.z = sx * 1.0;
      antlerGroup.add(branch);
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
  } else if (species === 'sheep') {
    /* 🐑 am101 #10 → am103 #39 → am104 #54·#59 — 윤승 님: "뿔 빼고 귀를 넣을까 양귀" · "너무 쥐 같은디" → "양 뿔 연한 회색으로 추가해줘":
       처진 도톰한 양 귀 2개 + 정수리·머리 옆 복슬복슬 양털 구름 뭉치(얼굴을 가리지 않게 앞쪽은 낮게)
       + 은은하고 귀여운 연한 회색 작은 뿔 2개 (0xd4d6dc) */
    for (const sx of [-1, 1]) {
      const ear = new THREE.Group();
      ear.position.set(sx * 0.50, 0.20, 0.02);
      ear.rotation.z = sx * 1.18;     // 옆·아래로 살짝 축 처진 양 귀
      ear.rotation.x = -0.10;
      head.add(ear);
      const outer = ball(0.18, matBody, 0, 0.12, 0, ear, 16);
      outer.scale.set(0.74, 1.08, 0.46);
      const inner = ball(0.12, matPink, 0, 0.13, 0.055, ear, 14);
      inner.scale.set(0.66, 0.98, 0.30);
      ears.push(ear);
    }
    /* 🐑 am104 #59 — 연한 회색 작은 뿔 2개 (정수리 양옆에서 동글게 살짝 말린 모양 · 공용 재질 1개) */
    try {
      const hornMat = new THREE.MeshStandardMaterial({ color: 0xd4d6dc, roughness: 0.55, metalness: 0.08, emissive: 0x3a3d45, emissiveIntensity: 0.30 });
      hornMat.userData.shared = true;
      /* am104 #59 보완 — "뿔 ㄱ왜케작아 처음 뿔정도도 괜찮아": am101 시절의 돌돌 말린 뿔 곡선을 연한 회색으로 넉넉하게 */
      const makeHorn = (sx) => {
        const curve = new THREE.CatmullRomCurve3([
          new THREE.Vector3(sx * 0.28, 0.44, 0.00),
          new THREE.Vector3(sx * 0.47, 0.54, -0.08),
          new THREE.Vector3(sx * 0.62, 0.42, -0.14),
          new THREE.Vector3(sx * 0.58, 0.24, -0.10),
          new THREE.Vector3(sx * 0.42, 0.24, -0.05),
          new THREE.Vector3(sx * 0.34, 0.34, -0.02),
        ]);
        const g = new THREE.TubeGeometry(curve, 16, 0.072, 9, false);
        g.userData.shared = true;
        return g;
      };
      for (const sx of [-1, 1]) {
        const hg = new THREE.Group();
        hg.position.set(0, 0, 0);
        const horn = new THREE.Mesh(makeHorn(sx), hornMat);
        horn.castShadow = false; horn.receiveShadow = false;
        hg.add(horn);
        const tip = new THREE.Mesh(new THREE.SphereGeometry(0.078, 10, 8), hornMat);
        tip.position.set(sx * 0.34, 0.34, -0.02); tip.castShadow = false; tip.receiveShadow = false;
        hg.add(tip);
        head.add(hg);
      }
    } catch (e) {}
    /* 복슬복슬 양털 구름 뭉치 — 정수리·머리 옆을 몽글몽글하게 덮는다 (공용 구형 1개 재사용)
       am104 #54 — 눈·얼굴 앞을 가리지 않게 앞쪽 뭉치는 살짝 뒤로·위로 올려 얼굴 전체가 보이게 하고,
       양털 재질에 은은한 자체 발광을 더해 밤·그늘에서도 까맣게 죽지 않게 한다 */
    const woolGeo = new THREE.SphereGeometry(1, 12, 9);
    woolGeo.userData.shared = true;
    /* am108 #26 — 뽀글털도 양 털색(크림/회색)에 맞춰 조화롭게 (크림=따뜻한 크림, 회색=회색 톤) */
    const woolCol = new THREE.Color(fur.light).lerp(new THREE.Color(fur.body), 0.34);
    const woolMat = new THREE.MeshStandardMaterial({ color: woolCol, roughness: 0.97, metalness: 0, emissive: woolCol.clone().multiplyScalar(0.3), emissiveIntensity: 0.30 });
    const WOOL = [
      [0, 0.47, -0.05, 0.32], [-0.27, 0.41, -0.07, 0.24], [0.27, 0.41, -0.07, 0.24],
      [-0.15, 0.53, 0.07, 0.22], [0.15, 0.53, 0.07, 0.22], [0, 0.43, 0.13, 0.19],
      [0, 0.50, -0.30, 0.24], [-0.34, 0.28, 0.04, 0.19], [0.34, 0.28, 0.04, 0.19],
      [-0.10, 0.60, -0.16, 0.17], [0.12, 0.60, -0.14, 0.16], [0, 0.58, 0.12, 0.15],
    ];
    for (const [wx, wy, wz, wr] of WOOL) {
      const w = new THREE.Mesh(woolGeo, woolMat);
      w.position.set(wx, wy, wz); w.scale.setScalar(wr); w.castShadow = false; w.receiveShadow = false;
      head.add(w);
    }
    tailKind = 'sheep';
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
    tailKind = 'cat';
  }

  // ---- 모자 ----
  const hatGroup = new THREE.Group();
  head.add(hatGroup);
  if (hatType !== 'none') {
    const hat = hatGroup;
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
    } else if (hatType === 'bokgeon' || hatType === 'jobawi' || hatType === 'gat' || hatType === 'jokduri') {
      /* am101 #4 — 전통 모자 4종 (공용 geo/mat) */
      hat.add(buildTraditionHat(hatType));
      /* 🎀 am102 #14 — 윤승 님 "귀가 갓 뚫고나오지 않게": 작은 갓을 쓰면 갓 챙 밖으로 귀가 튀어나오지 않게 귀를 살짝 접어 숨긴다 */
      if (hatType === 'gat') { for (const e of ears) e.visible = false; }
    }
  }

  // ---- 목도리 ----
  const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.33, 0.125, 10, 26), matScarf);
  scarf.position.set(0, 0.86, 0.02);
  scarf.rotation.x = Math.PI / 2 - 0.04;
  scarf.scale.set(1, 1, 1.12);
  rig.add(scarf);
  if (st.scarf === 6) {
    // 크리스마스 트리옷: 2단 트리 치마 + 알록달록 장식 + 골드 별 브로치
    const treeMat = new THREE.MeshStandardMaterial({ color: 0x1f6b3d, roughness: 0.85, flatShading: true });
    const treeMat2 = new THREE.MeshStandardMaterial({ color: 0x28824c, roughness: 0.85, flatShading: true });
    const skirt1 = new THREE.Mesh(new THREE.ConeGeometry(0.56, 0.56, 12), treeMat);
    skirt1.position.set(0, 0.42, 0.01); skirt1.castShadow = true;
    const skirt2 = new THREE.Mesh(new THREE.ConeGeometry(0.46, 0.46, 12), treeMat2);
    skirt2.position.set(0, 0.64, 0.01); skirt2.castShadow = true;
    rig.add(skirt1, skirt2);
    const decoCols = [0xff4d4d, 0xffd24d, 0x7fd4ff, 0xff85b8];
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + 0.2;
      const tier = i % 2;
      const rr = tier === 0 ? 0.43 : 0.35;
      const yy = tier === 0 ? 0.33 : 0.55;
      const bm = new THREE.MeshStandardMaterial({ color: decoCols[i % 4], emissive: decoCols[i % 4], emissiveIntensity: 0.55, roughness: 0.25 });
      ball(0.052, bm, Math.cos(a) * rr, yy, Math.sin(a) * rr + 0.01, rig, 8);
    }
    const starPin = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.085, 0),
      new THREE.MeshStandardMaterial({ color: 0xffe484, emissive: 0xffc845, emissiveIntensity: 0.75, roughness: 0.2 })
    );
    starPin.position.set(0, 0.78, 0.36); starPin.rotation.z = Math.PI / 4;
    rig.add(starPin);
  }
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
      new THREE.Vector3(0, 0.02, 0.12),
      new THREE.Vector3(0, 0.06, -0.02),
      new THREE.Vector3(0.02, 0.20, -0.14),
      new THREE.Vector3(0.06, 0.38, -0.24),
      new THREE.Vector3(0.11, 0.56, -0.33),
    ]);
    const t = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.066, 12, false), matBody);
    t.castShadow = true;
    tail.add(t);
    ball(0.068, matPink, 0.11, 0.56, -0.33, tail, 12);
  } else if (tailKind === 'pig') {
    /* 돌돌 말린 돼지 꼬리 — 스웨터 엉덩이 바같면에 닿도록 두고, 뒤에서 봐도(게임 카메라)
       링이 보이게 세운다. tail 그룹(0,0.42,-0.3) 안에서 월드 (0, 0.48, -0.505). */
    const curl = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.026, 10, 20, Math.PI * 1.65), matSnout);
    curl.position.set(0, 0.06, -0.205);
    curl.rotation.set(0.12, 0.38, -0.18);
    tail.add(curl);
  } else if (tailKind === 'sheep') {
    /* 🐑 am101 #10 — 양: 동글동글 몽글 솜털 꼬리 */
    const t1 = ball(0.14, matLight, 0, 0.05, -0.04, tail, 12);
    t1.scale.set(1.0, 1.0, 0.86);
    ball(0.085, matLight, 0.05, 0.16, -0.09, tail, 10);
    ball(0.075, matLight, -0.06, 0.10, -0.10, tail, 10);
  } else {
    const b = ball(0.115, matLight, 0, 0.02, -0.02, tail, 12);
    b.scale.set(1, 1, 0.78);
  }

  // ---- 손 소품 ----
  const hand = new THREE.Group();
  hand.position.set(0, -0.23, 0.03);
  arms.R.add(hand);
  /* 2026-12-14 — 왼손 소품 자리. 오른손은 팝콘 컵·마시멜로 꼬치가 쓰고 있어서
     응원봉처럼 같이 들어야 하는 소품은 왼손에 쥔다(buildLightstick). */
  const handL = new THREE.Group();
  handL.position.set(0, -0.23, 0.03);
  arms.L.add(handL);
  /* 🗑 am106 #25 — 윤승 님 "한복 손소품 복주머니 그냥 제거": 한복 손 복주머니를 만들지 않는다 (기존 코드는 남겨 두되 미사용) */
  let bokjumeoni = null;
  const snowInHand = ball(0.085, soft(0xfbfeff, 0.6), 0, -0.02, 0.06, hand, 10);
  snowInHand.visible = false;

  /* ---- 마시멜로 꼬치 ----
     손아귀에 쥔 나무 자루 + 통통한 캡슐 마시멜로 + 김이/노릇 빛.
     꼬치 방향(손 로컬): 위쪽으로 33도쯤 앞으로 뻗는다. */
  const skewer = new THREE.Group();
  hand.add(skewer);
  const UP_Y = new THREE.Vector3(0, 1, 0);
  const UP_Z = new THREE.Vector3(0, 0, 1);
  /* 굽는 자세(팔을 앞으로 -1.5rad)에서 꼬치가 몸 앞·위쪽(모닥불 쪽)을 향하도록
     손 좌표계로 되돌려 방향을 잡는다. 그냥 손 로컬 +y 로 두면 팔을 들 때
     마시멜로가 등 뒤로 넘어가 버린다. */
  const roastArmQ = new THREE.Quaternion().setFromEuler(new THREE.Euler(-1.5, 0, 0.32, 'XYZ'));
  const skewDir = new THREE.Vector3(0, 0.36, 0.93).normalize().applyQuaternion(roastArmQ.clone().invert());
  const skewBase = new THREE.Vector3(0, -0.02, 0.015);

  const stickMat = new THREE.MeshStandardMaterial({ color: 0xbf9160, roughness: 0.84, metalness: 0 });
  const stickLen = 1.3;
  const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.024, stickLen, 7), stickMat);
  stick.position.copy(skewBase).addScaledVector(skewDir, stickLen * 0.5);
  stick.quaternion.setFromUnitVectors(UP_Y, skewDir);
  skewer.add(stick);
  // 손아귀를 감싸는 자루 손잡이
  const grip = new THREE.Mesh(new THREE.CylinderGeometry(0.031, 0.033, 0.13, 8), stickMat);
  grip.position.copy(skewBase).addScaledVector(skewDir, 0.055);
  grip.quaternion.copy(stick.quaternion);
  skewer.add(grip);

  const marshMat = new THREE.MeshStandardMaterial({
    color: 0xfff6e8, roughness: 0.86, metalness: 0,
    emissive: 0xff8c2a, emissiveIntensity: 0,
  });
  const MARSH_R = 0.162;
  const marsh = new THREE.Mesh(new THREE.CapsuleGeometry(MARSH_R, 0.096, 8, 20), marshMat);
  marsh.position.copy(skewBase).addScaledVector(skewDir, 1.03);
  marsh.quaternion.copy(stick.quaternion);
  marsh.scale.set(1, 1, 0.94);
  skewer.add(marsh);
  // 마시멜로 허리 홈 (한 줄)
  const seam = new THREE.Mesh(
    new THREE.TorusGeometry(MARSH_R * 0.99, 0.011, 6, 22),
    new THREE.MeshStandardMaterial({ color: 0xf2e1c4, roughness: 0.9, metalness: 0 })
  );
  seam.position.copy(marsh.position);
  seam.quaternion.setFromUnitVectors(UP_Z, skewDir);
  skewer.add(seam);

  // 다 구워졌을 때 은은하게 빛나는 김/노릇 빛
  const marshGlow = new THREE.Sprite(new THREE.SpriteMaterial({
    map: _warmTex, color: 0xffd08a, transparent: true, opacity: 0,
    blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  marshGlow.position.copy(marsh.position);
  marshGlow.scale.set(0.8, 0.8, 1);
  skewer.add(marshGlow);

  // 피어오르는 김
  const steam = new THREE.Group();
  steam.position.copy(marsh.position);
  steam.quaternion.copy(roastArmQ.clone().invert());   // 김이 위로 피어오르게
  skewer.add(steam);
  const steamSprites = [];
  for (let i = 0; i < 4; i++) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({
      map: _puffTex, color: 0xffffff, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false,
    }));
    sp.userData.baseX = (i % 2 === 0 ? 1 : -1) * (0.03 + i * 0.012);
    sp.userData.baseY = 0.1 + i * 0.02;
    sp.position.set(sp.userData.baseX, sp.userData.baseY, 0.02);
    sp.scale.set(0.16, 0.16, 1);
    sp.visible = false;
    steam.add(sp);
    steamSprites.push(sp);
  }

  /* 냠냠 — 꼬치에서 입으로 옮겨 가는 마시멜로 (평소엔 숨김) */
  const eatMarsh = new THREE.Mesh(new THREE.CapsuleGeometry(MARSH_R, 0.096, 8, 20), marshMat.clone());
  eatMarsh.rotation.set(-0.85, 0, 0.18);
  eatMarsh.visible = false;
  rig.add(eatMarsh);

  skewer.visible = false;

  const _bs = SPECIES_SCALE[species] || 0.82;
  root.scale.setScalar(_bs);
  root.userData.baseScale = _bs;
  root.traverse((o) => { if (o.isMesh) o.castShadow = false; });
  const pet = {
    root, rig, body, head, ears, legs, arms, tail, tailKind, spots,
    antlers: antlerGroup, hatGroup, scarf, scarfKnot: knot, snowInHand, skewer, marsh, hand, handL, bokjumeoni,
    marshMat, seam, marshGlow, steam, steamSprites, eatMarsh, skewDir,
    style: st, species,
  };
  if (isPartyMode()) applyPartyLook(pet, PARTY_LOOK);
  return pet;
}


/* ============================================================ 🪄 팬콘 응원봉 (2026-12-14)
   윤승 님 — "팬콘모드에서는 응원봉을 들고잇어야대"
   공식 응원봉 디자인(attachments/2026-12-14/IMG_5277) 그대로:
     · 하얀 손잡이 — 아래로 갈수록 통통해지고, 맨 아래에 작은 모래시계 로고
     · 반투명 회색 테두리 배지 — 모래시계 모양으로 파인 X자 밴드 + "H Λ N E U M"
     · 모래시계 모양의 하얀 발광 헤드 (+ 빛 번짐)
   group 원점이 '손아귀'다 — 손잡이는 −y, 헤드는 +y 로 뻗는다.
   발광 색은 main.js 가 setColor 로 바꾼다(흔들 때마다 파스텔 색 순환). */
const LS_HEAD_Y = 0.415;          // 모래시계 발광 헤드 중심 (손아귀 기준)
const LS_BADGE_Y = 0.40;          // 반투명 배지 중심
const LS_BADGE_S = 0.268;         // 배지 한 변
const LS_GLOW_TEX = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0.5, 32, 32, 31);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.30, 'rgba(255,255,255,.62)');
  gr.addColorStop(0.62, 'rgba(255,255,255,.18)');
  gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
})();

/* 모래시계 모양으로 뚫린 반투명 회색 배지 + 아래 밴드의 "H Λ N E U M" */
const _lsBadgeTex = {};
function lightstickBadgeTex(mirror) {
  const key = mirror ? 'back' : 'front';
  if (_lsBadgeTex[key]) return _lsBadgeTex[key];
  if (mirror) {
    /* 뒤에서 봐도 글자가 바로 읽히게 — repeat.x 를 뒤집은 사본 */
    const t = lightstickBadgeTex(false).clone();
    t.needsUpdate = true;
    t.wrapS = THREE.RepeatWrapping;
    t.repeat.x = -1;
    t.offset.x = 1;
    _lsBadgeTex[key] = t;
    return t;
  }
  const S = 256;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d');
  const bowtie = (p) => {
    g.beginPath();
    g.moveTo(p[0][0], p[0][1]);
    for (let i = 1; i < p.length; i++) g.lineTo(p[i][0], p[i][1]);
    g.closePath();
  };
  /* 바깥 실루엣 — 모래시계(X) 프레임의 바깥쪽 모서리 */
  const outer = [[10, 16], [246, 16], [168, 126], [246, 240], [10, 240], [88, 126]];
  /* 안쪽 구멍 — 밴드 두께만큼 안으로. 아래 밴드는 글자가 들어가게 더 두껍게 */
  const inner = [[56, 62], [200, 62], [140, 126], [200, 170], [56, 170], [116, 126]];
  /* 2026-12-14 윤승 님 피드백(#106170):
     "아 회색부분은 응원봉 겉부분은 회색은 아니구 반투명하양이야"
     배경이 어두워 회색처럼 보였던 케이스는 반투명 하얀 아크릴(프로스티드 화이트).
     은은한 반투명 하양 바탕에 하얀 외곽 림, 안쪽 얇은 기하학 라인과 선명한 H Λ N E U M */
  g.lineJoin = 'round';
  g.lineWidth = 14;
  g.strokeStyle = 'rgba(255,255,255,0.92)';
  g.fillStyle = 'rgba(240,246,255,0.52)';
  bowtie(outer); g.fill(); g.stroke();

  g.globalCompositeOperation = 'destination-out';
  g.lineWidth = 8;
  g.strokeStyle = 'rgba(0,0,0,1)';
  g.fillStyle = 'rgba(0,0,0,1)';
  bowtie(inner); g.fill(); g.stroke();
  g.globalCompositeOperation = 'source-over';

  /* 안쪽 구멍 테두리도 깔끔한 반투명 하양 림 */
  g.lineJoin = 'round';
  g.lineWidth = 3.5;
  g.strokeStyle = 'rgba(255,255,255,0.85)';
  bowtie(inner); g.stroke();

  /* 모래시계 발광 헤드 위를 지나는 얇은 X 자·허리 선 — 공식 응원봉의 디테일
     (발광 헤드가 밝은 흰색이므로 미세한 다크그레이 라인으로 또렷하게) */
  g.save();
  bowtie(inner);
  g.clip();
  g.lineCap = 'round';
  g.strokeStyle = 'rgba(75,80,92,0.82)';
  g.lineWidth = 3.2;
  g.beginPath();
  g.moveTo(14, 20); g.lineTo(242, 236);
  g.moveTo(242, 20); g.lineTo(14, 236);
  g.moveTo(10, 126); g.lineTo(246, 126);
  g.stroke();
  g.restore();
  /* 아래 밴드의 H Λ N E U M — 반투명 하양 바탕 위에서 선명하도록 부드러운 음영과 순백 글자 */
  const letters = ['H', 'Λ', 'N', 'E', 'U', 'M'];
  g.font = '700 27px "Helvetica Neue", Arial, sans-serif';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  const step = 30;
  const x0 = 128 - step * (letters.length - 1) / 2;
  g.shadowColor = 'rgba(20,30,50,0.55)';
  g.shadowBlur = 6;
  g.fillStyle = 'rgba(255,255,255,1)';
  letters.forEach((ch, i) => g.fillText(ch, x0 + i * step, 205));
  g.shadowBlur = 0;
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  _lsBadgeTex[key] = t;
  return t;
}

/* 손잡이 맨 아래 작은 모래시계 로고 */
let _lsLogoTex = null;
function lightstickLogoTex() {
  if (_lsLogoTex) return _lsLogoTex;
  const W = 96, H = 64;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  g.fillStyle = 'rgba(198,164,168,.95)';
  g.beginPath();
  g.moveTo(28, 6); g.lineTo(68, 6); g.lineTo(50, 32); g.lineTo(68, 58); g.lineTo(28, 58); g.lineTo(46, 32);
  g.closePath();
  g.fill();
  g.fillStyle = 'rgba(232,214,216,.9)';      // 안쪽 빈 공간
  g.beginPath();
  g.moveTo(38, 16); g.lineTo(58, 16); g.lineTo(48, 30); g.lineTo(58, 48); g.lineTo(38, 48); g.lineTo(48, 34);
  g.closePath();
  g.fill();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  _lsLogoTex = t;
  return t;
}

export function buildLightstick() {
  const g = new THREE.Group();
  const matWhite = new THREE.MeshStandardMaterial({
    color: 0xffffff, roughness: 0.38, metalness: 0.03,
    emissive: 0x3a3d4c, emissiveIntensity: 0.34,
  });
  const matTransWhite = new THREE.MeshStandardMaterial({
    color: 0xffffff, roughness: 0.25, metalness: 0.04, transparent: true, opacity: 0.62,
  });

  /* ---- 하얀 손잡이 (아래로 갈수록 통통한 병 모양) ---- */
  const profile = [
    [0.000, -0.150], [0.024, -0.148], [0.044, -0.136], [0.054, -0.112],
    [0.055, -0.078], [0.051, -0.030], [0.044, 0.045], [0.040, 0.140],
    [0.039, 0.240], [0.040, 0.300], [0.000, 0.302],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const handle = new THREE.Mesh(new THREE.LatheGeometry(profile, 24), matWhite);
  g.add(handle);

  /* ---- 손잡이 맨 아래 작은 모래시계 로고 ---- */
  const logoMat = new THREE.MeshStandardMaterial({
    map: lightstickLogoTex(), transparent: true, roughness: 0.5, metalness: 0.1, side: THREE.DoubleSide,
  });
  for (const sx of [1, -1]) {
    const logo = new THREE.Mesh(new THREE.PlaneGeometry(0.046, 0.031), logoMat);
    logo.position.set(0, -0.096, sx * 0.047);
    if (sx < 0) logo.rotation.y = Math.PI;
    logo.scale.x = sx;                      // 뒤집힌 사본도 글자가 맞게
    g.add(logo);
  }

  /* ---- 배지와 손잡이를 잇는 반투명 하양 목(탭) ---- */
  const neck = new THREE.Mesh(new THREE.BoxGeometry(0.066, 0.072, 0.026), matTransWhite);
  neck.position.y = 0.226;
  g.add(neck);

  /* ---- 반투명 하양 테두리 배지 (모래시계 모양으로 뚫린 X 밴드 + H Λ N E U M) ---- */
  const badgeGeo = new THREE.PlaneGeometry(LS_BADGE_S, LS_BADGE_S);
  const badgeMatF = new THREE.MeshStandardMaterial({
    map: lightstickBadgeTex(false), transparent: true, opacity: 0.94, roughness: 0.30, metalness: 0.06,
    depthWrite: false, side: THREE.FrontSide,
  });
  const badgeMatB = new THREE.MeshStandardMaterial({
    map: lightstickBadgeTex(true), transparent: true, opacity: 0.94, roughness: 0.30, metalness: 0.06,
    depthWrite: false, side: THREE.FrontSide,
  });
  const badgeF = new THREE.Mesh(badgeGeo, badgeMatF);
  badgeF.position.set(0, LS_BADGE_Y, 0.006);
  g.add(badgeF);
  const badgeB = new THREE.Mesh(badgeGeo, badgeMatB);
  badgeB.position.set(0, LS_BADGE_Y, -0.006);
  badgeB.rotation.y = Math.PI;
  g.add(badgeB);

  /* ---- 모래시계 모양의 하얀 발광 헤드 (위아래 원뿔을 꼭짓점끼리) ---- */
  const headMat = new THREE.MeshStandardMaterial({
    color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 1.35,
    roughness: 0.28, metalness: 0.0,
  });
  const coneGeo = new THREE.ConeGeometry(0.072, 0.058, 20, 1, false);
  const coneTop = new THREE.Mesh(coneGeo, headMat);
  coneTop.rotation.x = Math.PI;             // 꼭짓점이 아래(허리)로
  coneTop.position.y = LS_HEAD_Y + 0.029;
  g.add(coneTop);
  const coneBot = new THREE.Mesh(coneGeo, headMat);
  coneBot.position.y = LS_HEAD_Y - 0.029;
  g.add(coneBot);

  /* ---- 빛 번짐 ---- */
  const glowMat = new THREE.SpriteMaterial({
    map: LS_GLOW_TEX, color: 0xffffff, transparent: true, opacity: 0.55,
    blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const glow = new THREE.Sprite(glowMat);
  glow.position.y = LS_HEAD_Y;
  glow.scale.set(0.30, 0.30, 1);
  g.add(glow);

  g.traverse((o) => {
    if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; o.frustumCulled = false; }
  });
  g.userData.headMat = headMat;
  g.userData.glowMat = glowMat;
  g.userData.glow = glow;
  /* 흔들 때 발광 색을 바꾼다 — 헤드·번짐 둘 다 같은 색 */
  g.userData.setColor = (hex, boost = 0) => {
    const col = new THREE.Color(hex);
    headMat.color.copy(col);
    headMat.emissive.copy(col);
    headMat.emissiveIntensity = 1.1 + boost;
    glowMat.color.copy(col);
    glowMat.opacity = 0.42 + boost * 0.28;
  };
  g.userData.setColor(0xffffff);
  /* 게임 화면에서는 캐릭터 키에 비해 작아 보여서 키운다 (기존 1.12 -> 1.55로 확대) */
  g.scale.setScalar(1.55);
  return g;
}

export function animateDeer(deer, dt, t, opts) {
  const moving = !!opts.moving;
  const speed = opts.speed || 0;
  const riding = !!opts.riding;
  /* 🦌 루돌프 등에 말타듯 걸터앉은 자세 (2026-12-17)
     썰매에 앉는 riding(무릎 앞으로)과 달리 다리를 양옆으로 벌려 등에 걸친다. */
  const straddle = !!opts.straddle;
  const sitting = !!opts.sitting;
  const roasting = !!opts.roasting;
  const throwing = opts.throwing || 0;
  const offering = opts.offering || 0;   // am43 — 간식 주기 '손 내밀기' 0~1
  const roastT = opts.roastT || 0;          // 0~1 (굽는 진행도)
  const golden = !!opts.golden;             // 노릇노릇 다 구워짐
  const eating = opts.eating || 0;          // 0~1 (냠냠 타임라인)
  /* 2026-12-14 윤승 님 — "팝콘이 손에 묻혀잇고 먹는모션도 어색해"
     같은 eating 값을 써도 팝콘은 컵을 든 팔을 얼굴 쪽으로 부드럽게 올렸다 내리는
     다른 동작이 어울린다(eatKind 'popcorn'). 마시멜로 냠냠은 기존 그대로. */
  const eatKind = opts.eatKind || '';
  /* 2026-12-19 — 응원봉 반대편(왼손)에 케이크 조각을 든 경우엔 왼팔로 먹는 모션 (eatKind 'popcorn') */
  const eatSide = opts.eatSide === 'L' ? 'L' : 'R';
  const waving = opts.waving || 0;          // 0~1 (👋 인사 — 0이면 평소)
  const bowing = opts.bowing || 0;          // 🙇 am102 #16 — 세배 모션 0~1 (넙죽 엎드려 절)
  const dancing = opts.dancing || 0;        // 0~1 (💃 춤 진행도)
  /* 0~1 — 진행도 대신 쓸 명시적 세기. 계속 이어 추는 춤(장한음 NPC)이 진행도 1 에서 세기가 0 으로
     떨어지지 않게, 세기는 이 값으로 따로 넘겨준다 (없으면 예전처럼 진행도로 오르내린다) */
  const danceAmt = (typeof opts.danceAmt === 'number') ? Math.max(0, Math.min(1, opts.danceAmt)) : null;
  const stickShake = opts.stickShake || 0;  // 0~1 (🪄 응원봉 흔들기 진행도)
  const stickSide = opts.stickSide === 'L' ? 'L' : 'R';   // 응원봉을 쥔 손
  const firework = opts.firework || 0;      // 0~1 (🎆 폭죽 발사 환호 — 0이면 평소)
  const hit = opts.hit || 0;                // 1~0 (❄️ 눈덩이 맞음 — 0이면 평소)
  const jumping = !!opts.jumping;
  const angel = !!opts.angel;           // ⬆️ 점프 중
  const crouch = opts.crouch || 0;      // 0~1 (🦆 눈오리 만들기 — 몸을 낮춰 눈을 다독인다)
  /* 2026-12-18 — 🎢 케이크 미끄럼틀 자세 · ⛸️ 스케이트 활주 자세 */
  const sliding = !!opts.sliding;
  const slideLean = opts.slideLean || 0;
  const skating = !!opts.skating;
  const skateLean = opts.skateLean || 0;
  const skateGlide = opts.skateGlide || 0;
  if (!deer._phase) deer._phase = 0;
  deer._phase += dt * (3.2 + speed * 1.6) * (moving ? 1 : 0.35);
  const ph = deer._phase;
  const sw = moving ? Math.sin(ph) : 0;
  const sw2 = moving ? Math.sin(ph + Math.PI) : 0;
  const smooth = (a, b, x) => {
    const k = Math.max(0, Math.min(1, (x - a) / (b - a)));
    return k * k * (3 - 2 * k);
  };

  // 아장아장 두 발 걷기
  if (riding && straddle) {
    deer.legs.L.rotation.x = -0.5;
    deer.legs.R.rotation.x = -0.5;
    deer.legs.L.rotation.z = 0.86;
    deer.legs.R.rotation.z = -0.86;
  } else if (riding) {
    deer.legs.L.rotation.x = -0.85;
    deer.legs.R.rotation.x = -0.85;
    deer.legs.L.rotation.z = 0.2;
    deer.legs.R.rotation.z = -0.2;
  } else if (sitting) {
    deer.legs.L.rotation.x = -1.35;
    deer.legs.R.rotation.x = -1.35;
    deer.legs.L.rotation.z = 0.14;
    deer.legs.R.rotation.z = -0.14;
  } else {
    deer.legs.L.rotation.x = sw * 0.55;
    deer.legs.R.rotation.x = sw2 * 0.55;
    deer.legs.L.rotation.z = 0;
    deer.legs.R.rotation.z = 0;
  }
  if (angel) {
    const fl = Math.sin(t * 7.5);
    deer.arms.L.rotation.x = 0;
    deer.arms.R.rotation.x = 0;
    deer.arms.L.rotation.z = -1.15 + fl * 0.62;
    deer.arms.R.rotation.z = 1.15 - fl * 0.62;
    deer.legs.L.rotation.x = 0;
    deer.legs.R.rotation.x = 0;
    deer.legs.L.rotation.z = 0.22 + (fl + 1) * 0.22;
    deer.legs.R.rotation.z = -0.22 - (fl + 1) * 0.22;
  } else {
    deer.arms.L.rotation.x = riding ? (straddle ? -0.82 : -0.5) : sw2 * 0.38;
    deer.arms.R.rotation.x = riding ? (straddle ? -0.82 : -0.5) : sw * 0.38;
    deer.arms.L.rotation.z = -0.22;
    deer.arms.R.rotation.z = 0.22;
  }

  if (eating > 0) {
    if (eatKind === 'popcorn') {
      /* 🍿 팝콘 냠냠 — 컵을 든 팔을 입을 뚫지 않게 입 바로 앞까지 들어 올려
         오물오물 먹는 모션. 2026-12-19 — 케이크 조각을 왼손에 들었으면(eatSide 'L') 왼팔로 같은 동작을
         거울 반전해서 한다. */
      const k = eating > 1 ? 1 : eating;
      const up = smooth(0, 0.34, k) * (1 - smooth(0.68, 1, k));
      const noms = up > 0.80 ? Math.sin((k - 0.34) * 34) * 0.07 : 0;
      if (eatSide === 'L') {
        deer.arms.L.rotation.x = -0.04 - 0.96 * up + noms;
        deer.arms.L.rotation.z = -0.22 + 0.32 * up;
        deer.arms.L.rotation.y = 0.26 * up;
        deer.arms.R.rotation.x = 0;
        deer.arms.R.rotation.z = 0.22;
        deer.arms.R.rotation.y = 0;
      } else {
        deer.arms.R.rotation.x = -0.04 - 0.96 * up + noms;
        deer.arms.R.rotation.z = 0.22 - 0.32 * up;
        deer.arms.R.rotation.y = -0.26 * up;
        deer.arms.L.rotation.x = 0;
        deer.arms.L.rotation.z = -0.22;
        deer.arms.L.rotation.y = 0;
      }
      deer._eatChew = up > 0.7 ? Math.sin(k * 62) * 0.5 : 0;
      deer._eatRaise = up;
      deer._eatKind = 'popcorn';
      deer._eatSide = eatSide;
    } else {
      /* 냠냠 — 팔을 입 쪽으로 올리고, 마시멜로를 입으로 가져가 오물오물 */
      const k = eating > 1 ? 1 : eating;
      const raise = smooth(0, 0.3, k);
      deer.arms.R.rotation.x = -1.5 * (1 - raise) + -0.66 * raise;
      deer.arms.R.rotation.z = 0.32 * (1 - raise) + 0.66 * raise;
      const chew = k > 0.3 && k < 0.86 ? Math.sin((k - 0.3) * 46) : 0;
      deer._eatChew = chew;
      deer._eatRaise = raise;
      deer._eatKind = '';
    }
  } else if (roasting) {
    deer.arms.R.rotation.x = -1.5 + Math.sin(t * 1.7) * 0.06;
    deer.arms.R.rotation.z = 0.32;
    deer.skewer.rotation.x = 0.05 + Math.sin(t * 1.3) * 0.02;
  } else if (throwing > 0) {
    const k = 1 - throwing / 0.34;
    deer.arms.R.rotation.x = -2.1 + k * 2.5;
    deer.arms.R.rotation.z = 0.4;
  } else if (offering > 0) {
    /* am43 — 간식 주기: 오른팔을 앞으로 쨩 내밀어 건네는 동작 */
    deer.arms.R.rotation.x = -0.04 - 1.02 * offering;
    deer.arms.R.rotation.z = 0.22 - 0.06 * offering;
    deer.arms.R.rotation.y = -0.20 * offering;
  } else if (deer.skewer) {
    deer.skewer.rotation.x = 0;
  }

  const bob = moving ? Math.abs(Math.sin(ph)) * 0.065 : Math.sin(t * 1.9 + (deer.style ? deer.style.fur : 0)) * 0.014;
  deer.rig.position.y = bob;
  deer.rig.rotation.z = moving ? Math.sin(ph) * 0.05 : 0;
  deer.rig.rotation.x = moving ? 0.03 : 0;
  deer.head.rotation.z = Math.sin(t * 1.15 + 0.4) * 0.045;
  deer.head.rotation.x = roasting ? 0.18 : Math.sin(t * 1.4) * 0.03;
  deer.head.rotation.y = moving ? Math.sin(ph * 0.5) * 0.06 : 0;

  /* ---- 🎢 케이크 미끄럼틀 자세 — 뒤로 기대며 다리는 앞으로, 양팔은 위로 · 좌우로 기운다 ---- */
  if (sliding) {
    const fl = Math.sin(t * 11) * 0.08;
    deer.legs.L.rotation.x = -1.02; deer.legs.R.rotation.x = -1.02;
    deer.legs.L.rotation.z = 0.26; deer.legs.R.rotation.z = -0.26;
    deer.arms.L.rotation.x = 0; deer.arms.R.rotation.x = 0;
    deer.arms.L.rotation.z = -1.95 + fl; deer.arms.R.rotation.z = 1.95 - fl;
    deer.rig.rotation.x = -0.4;
    deer.rig.rotation.z = slideLean * 0.32;
    deer.head.rotation.x = -0.12;
    deer.head.rotation.z = slideLean * 0.08;
  }
  /* ---- ⛸️ 스케이트 활주 자세 (NPC 장한음) — 무릎 살짝 굽히고 팔은 옆으로, 커브에서 몸을 기운다 ---- */
  if (skating) {
    const gl = skateGlide;
    const sway = Math.sin(t * 3.2);
    deer.legs.L.rotation.x = -0.16 - 0.1 * gl + sway * 0.04;
    deer.legs.R.rotation.x = 0.08 + 0.1 * gl - sway * 0.04;
    deer.legs.L.rotation.z = 0.15;
    deer.legs.R.rotation.z = -0.15;
    deer.arms.L.rotation.x = 0; deer.arms.R.rotation.x = 0;
    deer.arms.L.rotation.z = -0.58 - 0.3 * gl + sway * 0.06;
    deer.arms.R.rotation.z = 0.58 + 0.3 * gl - sway * 0.06;
    deer.rig.rotation.x = 0.05;
    deer.rig.rotation.z = -skateLean * 0.3;
    deer.head.rotation.x = -0.04;
  }

  /* 냠냠 — 고개를 살짝 들고 오물오물 (보브 위에 덮어쓴다) */
  if (eating > 0) {
    const raise = deer._eatRaise || 0;
    if (deer._eatKind === 'popcorn') {
      /* 팝콘은 고개를 숙이지 않고(눈 먹지 않게!) 입 쪽으로 온 손에 맞춰 살짝 젖힌다 */
      deer.head.rotation.x = -0.06 * raise + (deer._eatChew || 0) * 0.04;
      deer.head.rotation.z = (deer._eatSide === 'L' ? 0.04 : -0.04) * raise;
    } else {
      deer.head.rotation.x = 0.18 * (1 - raise) - 0.2 * raise + (deer._eatChew || 0) * 0.05;
    }
    deer.rig.position.y = bob + Math.abs(deer._eatChew || 0) * 0.02;
  }

  /* ---- 🎆 폭죽 발사 환호 — 하늘을 올려다보며 양팔 번쩍 들고 폴짝 ---- */
  if (firework > 0.001) {
    const up = Math.min(1, firework / 0.14, (1 - firework) / 0.16);
    const cheer = Math.sin(t * 13) * 0.18 * up;
    const hop = Math.abs(Math.sin(t * 8.5)) * 0.11 * up;
    deer.rig.position.y = bob + hop;
    deer.head.rotation.x = -0.34 * up;
    deer.head.rotation.z = Math.sin(t * 6.5) * 0.06 * up;
    deer.arms.L.rotation.z = -0.22 - 2.05 * up + cheer;
    deer.arms.R.rotation.z = 0.22 + 2.05 * up - cheer;
    deer.arms.L.rotation.x = -0.42 * up;
    deer.arms.R.rotation.x = -0.42 * up;
  }

  /* ---- 👋 인사 — 양팔을 신나게 올려 흔들흔들 (waving 0~1) ---- */
  if (waving > 0.002) {
    const up = smooth(0, 0.22, waving > 1 ? 1 : waving);
    const osc = Math.sin(t * 13.2);
    deer.arms.R.rotation.z = 0.22 + 2.20 * up + osc * 0.34 * up;
    deer.arms.R.rotation.x = -0.30 * up + Math.sin(t * 13.2 + 1.1) * 0.14 * up;
    deer.arms.L.rotation.z = -0.22 - 2.20 * up + osc * 0.34 * up;
    deer.arms.L.rotation.x = -0.30 * up - Math.sin(t * 13.2 + 1.1) * 0.14 * up;
    deer.rig.position.y = bob + Math.abs(Math.sin(t * 6.6)) * 0.05 * up;
    deer.rig.rotation.z = Math.sin(t * 6.6) * 0.04 * up;
    deer.head.rotation.z = Math.sin(t * 6.6 + 0.5) * 0.09 * up;
    deer.head.rotation.x = -0.05 * up;
  }

  /* ---- 🙇 am102 #16 — 세배: 넙죽 엎드려 절 (bowing 0~1) · 추가 메시 없이 기존 본/팔/머리 회전만 사용 ---- */
  if (bowing > 0.002) {
    const p = Math.max(0, Math.min(1, bowing));
    const k = p;                                     // 🎀 am104 #53 — bowing(bowAmountOf)이 이미 0→1→0 곡선이라 그대로 쓴다 (sin 중복 적용 시 두 번 연속 절하던 버그 수정)
    deer.rig.rotation.x = (deer.rig.rotation.x || 0) + 0.92 * k;
    deer.rig.position.y = bob - 0.08 * k;
    deer.arms.R.rotation.x = -1.25 * k; deer.arms.R.rotation.z = 0.30 + 0.18 * k;
    deer.arms.L.rotation.x = -1.25 * k; deer.arms.L.rotation.z = -0.30 - 0.18 * k;
    deer.head.rotation.x = (deer.head.rotation.x || 0) + 0.30 * k;
  }

  /* ---- 💃 춤 — 콩콩 리듬 타며 좌우로 흔들고 양팔 번갈아, 한 바퀴 빙그르르 ---- */
  if (dancing > 0.0001) {
    const up = danceAmt != null ? danceAmt : Math.min(1, dancing / 0.07, (1 - dancing) / 0.09);
    /* 💃 전원 군무(2026-12-21) — opts.danceT(공용 박자 초)가 있으면 모두 같은 박자로 흔들린다 */
    const bt = (typeof opts.danceT === 'number') ? opts.danceT : t;
    const beat = Math.sin(bt * 6.8);
    const sway = Math.sin(bt * 3.4);
    deer.rig.position.y = bob + Math.abs(beat) * 0.075 * up;
    deer.rig.rotation.z = sway * 0.18 * up;
    deer.rig.rotation.x = -0.05 * up;
    deer.arms.R.rotation.z = 0.22 + (1.35 + beat * 0.60) * up;
    deer.arms.L.rotation.z = -0.22 - (1.35 - beat * 0.60) * up;
    deer.arms.R.rotation.x = -0.50 * up + beat * 0.15 * up;
    deer.arms.L.rotation.x = -0.50 * up - beat * 0.15 * up;
    deer.head.rotation.z = sway * 0.11 * up;
    deer.head.rotation.y = sway * 0.18 * up;
    deer.head.rotation.x = -0.04 * up + beat * 0.03 * up;
    if (danceAmt == null) {
      const k = Math.max(0, Math.min(1, (dancing - 0.26) / 0.40));
      deer.rig.rotation.y = (k * k * (3 - 2 * k)) * Math.PI * 2;   // 중반에 빙그르르
    } else {
      /* 계속 이어 추는 춤은 몸통 회전을 main.js 가 따로 부드럽게 다룬다 */
      deer.rig.rotation.y = 0;
    }
  } else {
    deer.rig.rotation.y = 0;
  }

  /* ---- 🪄 응원봉 흔들기 — 응원봉을 든 팔을 신나게 위아래로 흔든다 ----
     main.js 가 0→1 로 넘겨 주는 진행도(stickShake)를 up 엔벨로프로 바꾼다.
     팔은 어깨 높이까지만 들어 올려(머리보다 크게 올리면 응원봉이 얼굴에 가린다) 빠르게 흔든다. */
  if (stickShake > 0.001) {
    const k = stickShake > 1 ? 1 : stickShake;
    const up = Math.min(1, k / 0.07, (1 - k) / 0.09);
    const dir = stickSide === 'L' ? -1 : 1;
    const arm = stickSide === 'L' ? deer.arms.L : deer.arms.R;
    const other = stickSide === 'L' ? deer.arms.R : deer.arms.L;
    const beat = Math.sin(t * 17.5);
    const hop = Math.abs(Math.sin(t * 8.6));
    arm.rotation.z = dir * (0.22 + (0.92 + beat * 0.52) * up);
    arm.rotation.x = -0.22 * up + Math.sin(t * 17.5 + 1.0) * 0.10 * up;
    arm.rotation.y = 0;
    other.rotation.z = -dir * (0.22 + 0.50 * up);      // 반대팔은 살짝 들고 박자 타기
    other.rotation.x = -0.18 * up;
    deer.rig.position.y = bob + hop * 0.055 * up;
    deer.rig.rotation.z = Math.sin(t * 8.6) * 0.055 * up;
    deer.head.rotation.z = Math.sin(t * 8.6 + 0.6) * 0.10 * up;
    deer.head.rotation.x = -0.10 * up;
    /* 팔을 흔들어도 응원봉은 손목에서 바깥·위로 선 채로 좌우로 흔들린다
       (팔 각도를 그대로 두면 봉이 머리 위로 넘어가 얼굴을 가린다) */
    const ls = deer.lightstick;
    if (ls && ls.visible) {
      ls.rotation.z = -dir * 0.46 - arm.rotation.z + beat * 0.14 * up;
      ls.rotation.x = -arm.rotation.x * 0.8;
    }
  } else if (deer.lightstick && deer.lightstick.visible && deer.lightstick.userData.homeRot) {
    const h = deer.lightstick.userData.homeRot;
    deer.lightstick.rotation.set(h[0], h[1], h[2]);
  }

  if (jumping && !riding) {
    deer.legs.L.rotation.x = -0.35;
    deer.legs.R.rotation.x = 0.28;
    deer.arms.L.rotation.z = -0.78;
    deer.arms.R.rotation.z = 0.78;
    deer.arms.L.rotation.x = -0.35;
    deer.arms.R.rotation.x = -0.35;
  }

  /* ---- ❄️ 눈덩이 맞음 — 깜짝 놀라 뒤로 젖히며 부르르 휘청 ---- */
  if (hit > 0.001) {
    const k = hit > 1 ? 1 : hit;
    const recoil = Math.sin(k * Math.PI);
    const shake = Math.sin(k * 34) * k;
    deer.rig.position.y = bob + recoil * 0.14;
    deer.rig.rotation.x = -0.34 * recoil;
    deer.rig.rotation.z = shake * 0.24;
    deer.head.rotation.x = -0.26 * recoil;
    deer.head.rotation.z = shake * 0.28;
    deer.arms.L.rotation.z = -0.22 - 1.3 * recoil;
    deer.arms.R.rotation.z = 0.22 + 1.3 * recoil;
    deer.arms.L.rotation.x = -0.42 * recoil;
    deer.arms.R.rotation.x = -0.42 * recoil;
  }

  /* ---- 🦆 눈오리 만들기 — 몸을 낮추고 앞으로 숙여 두 손으로 눈을 다독인다 (crouch 0~1) ---- */
  if (crouch > 0.001) {
    const c = Math.min(1, crouch);
    const work = Math.sin(t * 5.2) * 0.5 + 0.5;         // 눈을 조물조물 다독이는 손놀림
    deer.rig.position.y = bob - 0.27 * c;
    deer.rig.rotation.x = 0.34 * c;
    deer.rig.rotation.z = Math.sin(t * 2.6) * 0.03 * c;
    deer.legs.L.rotation.x = -1.02 * c;
    deer.legs.R.rotation.x = -1.02 * c;
    deer.legs.L.rotation.z = 0.16 * c;
    deer.legs.R.rotation.z = -0.16 * c;
    deer.arms.L.rotation.x = -0.82 * c + work * 0.30 * c;
    deer.arms.R.rotation.x = -0.82 * c + (1 - work) * 0.30 * c;
    deer.arms.L.rotation.z = -0.30 * c;
    deer.arms.R.rotation.z = 0.30 * c;
    deer.head.rotation.x = 0.20 * c + work * 0.05 * c;
    deer.head.rotation.z = Math.sin(t * 3.4) * 0.03 * c;
  }

  /* ---- 손에 든 마시멜로: 김 · 노릇 빛 · 냠냠 ---- */
  const heat = roasting ? Math.max(0, Math.min(1, (roastT - 0.22) / 0.34)) : 0;
  if (deer.steamSprites) {
    for (let i = 0; i < deer.steamSprites.length; i++) {
      const sp = deer.steamSprites[i];
      const cycle = (t * 0.5 + i * 0.27) % 1;
      sp.position.y = sp.userData.baseY + cycle * 0.4;
      sp.position.x = sp.userData.baseX + Math.sin((t * 1.1 + i * 0.9) * 1.6) * 0.04;
      const sc = 0.15 + cycle * 0.34;
      sp.scale.set(sc, sc, 1);
      sp.material.opacity = heat * Math.sin(cycle * Math.PI) * (0.52 - i * 0.07);
      sp.visible = sp.material.opacity > 0.012;
    }
  }
  if (deer.marshGlow) {
    const pulse = 0.5 + Math.sin(t * 5.4) * 0.5;
    deer.marshGlow.material.opacity = golden ? 0.26 + pulse * 0.42 : heat * 0.1;
    const gs = golden ? 0.92 + pulse * 0.2 : 0.72;
    deer.marshGlow.scale.set(gs, gs, 1);
    deer.marshGlow.visible = golden || heat > 0.05;
  }
  if (deer.marshMat) {
    deer.marshMat.emissiveIntensity = golden ? 0.16 + Math.sin(t * 5.4) * 0.08 : 0;
  }

  if (deer.eatMarsh) {
    if (eating > 0 && eatKind !== 'popcorn') {
      const k = eating > 1 ? 1 : eating;
      if (!deer._eatFrom) {
        deer.root.updateMatrixWorld(true);
        const wp = new THREE.Vector3();
        deer.marsh.getWorldPosition(wp);
        deer._eatFrom = deer.rig.worldToLocal(wp.clone());
        if (deer.eatMarsh.material && deer.marshMat) {
          deer.eatMarsh.material.color.copy(deer.marshMat.color);
          deer.eatMarsh.material.emissive.copy(deer.marshMat.emissive);
          deer.eatMarsh.material.emissiveIntensity = deer.marshMat.emissiveIntensity;
        }
      }
      const toMouth = smooth(0.02, 0.34, k);
      const mouth = new THREE.Vector3(0, 1.16, 0.54);
      const p = deer._eatFrom.clone().lerp(mouth, toMouth);
      p.y += Math.sin(toMouth * Math.PI) * 0.13;
      const chew = k > 0.34 && k < 0.86 ? Math.sin((k - 0.34) * 46) : 0;
      p.z += chew * 0.014;
      p.y += chew * 0.014;
      deer.eatMarsh.position.copy(p);
      const shrink = 1 - smooth(0.86, 0.99, k);
      const sq = 1 + 0.06 * chew;
      deer.eatMarsh.scale.set(sq * shrink, (1 - 0.09 * Math.abs(chew)) * shrink, sq * shrink);
      deer.eatMarsh.visible = k < 0.99;
      if (deer.marsh) deer.marsh.visible = false;
    } else {
      deer.eatMarsh.visible = false;
      deer._eatFrom = null;
      if (deer.marsh) deer.marsh.visible = true;
    }
  }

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
  } else if (kind === 'pig') {
    /* 돌돌 만 꼬리를 살랑살랑 — 좌우로 꼬리를 흔들며 살짝 감긴다 */
    deer.tail.rotation.z = Math.sin(t * 2.8 + ph * 0.6) * 0.30 * (moving ? 1.5 : 1);
    deer.tail.rotation.y = Math.sin(t * 1.9) * 0.10;
    deer.tail.rotation.x = 0;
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
    const base = deer.species === 'deer' ? 0.62 : deer.species === 'cat' ? 0.28 : deer.species === 'dog' ? 0.52 : deer.species === 'pig' ? 0.46 : deer.species === 'sheep' ? 1.05 : 0.2;
    const sgn = (deer.species === 'dog' || deer.species === 'sheep') ? -1 : 1;
    if (deer.species === 'pig') {
      /* 아기돼지 — 확정 시안의 좌우 대칭 접힌 귀(±0.46)를 그대로 두고 잔떨림만 */
      deer.ears[0].rotation.z = -base - twitch;
      deer.ears[1].rotation.z = base + twitch;
    } else {
      deer.ears[0].rotation.z = sgn * (base + twitch);
      deer.ears[1].rotation.z = -sgn * (base + twitch);
    }
  }
}
