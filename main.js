/*
 * 한음의 크리스마스 트리 — 조작 · 밤비 캐릭터 · 오너먼트/메모 · 실시간 함께 꾸미기
 */
import * as THREE from './three.module.min.js';
import {
  buildWorld, groundHeight, clamp, lerp, createOrnament,
  ORNAMENT_SHAPES, ORNAMENT_SHAPE_LABEL, ORNAMENT_COLORS, ORNAMENT_COLOR_LABEL,
  ORNAMENT_PATTERNS, ORNAMENT_PATTERN_LABEL,
} from './world.js';
import {
  SPECIES, SPECIES_LABEL, SPECIES_EMOJI, FUR_TONES, SCARF_COLORS, SCARF_NAMES,
  HAT_TYPES, HAT_NAMES, HAT_NAMES_DEER, PRESETS, randomStyle, normalizeStyle,
  styleKey, buildPet, animateDeer,
} from './characters.js';


/* ------------------------------------------------------------------ DOM */
const $ = (id) => document.getElementById(id);
const canvas = $('scene');
const hud = $('hud');
const introEl = $('intro');
const introBtn = $('intro-start');
const introNick = $('intro-nick');
const charRow = $('char-row');
const charShuffle = $('char-shuffle');
const toastEl = $('toast');
const floatersEl = $('floaters');
const stickEl = $('stick');
const knobEl = $('knob');
const actionsEl = $('actions');
const btnSnow = $('btn-snow');
const btnSound = $('btn-sound');
const btnTree = $('btn-tree');
const ctxFire = $('ctx-fire');
const ctxSled = $('ctx-sled');
const ctxSign = $('ctx-sign');
const ctxMusic = $('ctx-music');
const roastEl = $('roast');
const roastFill = $('roast-fill');
const roastStage = $('roast-stage');
const hintEl = $('hint');
const onlinePill = $('online-pill');
const onlineCount = $('online-count');
const ornPill = $('orn-pill');
const ornCountEl = $('orn-count');

const decoSheet = $('deco');
const decoClose = $('deco-close');
const decoPreview = $('orn-preview');
const decoCaption = $('preview-cap');
const shapeRow = $('shape-row');
const colorRow = $('color-row');
const patternRow = $('pattern-row');
const decoNick = $('deco-nick');
const decoMsg = $('deco-msg');
const decoNickCount = $('deco-nick-count');
const decoMsgCount = $('deco-msg-count');
const decoPin = $('deco-pin');
const decoSubmit = $('deco-submit');
const decoStatus = $('deco-status');
const decoCountLine = $('deco-count-line');

const listSheet = $('list');
const listClose = $('list-close');
const listBody = $('list-body');
const listSub = $('list-sub');

const memoPop = $('memo');
const memoBody = $('memo-body');

const whoSheet = $('who');
const whoClose = $('who-close');
const whoNick = $('who-nick');
const whoBody = $('who-body');
const whoSave = $('who-save');
const whoList = $('who-list');

/* ------------------------------------------------------------------ 렌더러 */
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'default' });
} catch (err) {
  try {
    renderer = new THREE.WebGLRenderer({ canvas });
  } catch (err2) {
    if (window.__wcShowFail) window.__wcShowFail('WebGL을 시작할 수 없어요: ' + (err2 && err2.message ? err2.message : err2));
    throw err2;
  }
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.02;
const QS = new URLSearchParams(location.search);
const NO_SHADOW = QS.get('noshadow') === '1';
const SKIP = new Set((QS.get('skip') || '').split(',').filter(Boolean));
const MAX_FRAMES = Number(QS.get('frames') || 0);
const STOP = Number(QS.get('stop') || 0);
const stopAt = (n) => { if (STOP && STOP <= n) throw new Error('STOP@' + n); };
let frameCount = 0;
renderer.shadowMap.enabled = false;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x17263f, 0.0105);

const camera = new THREE.PerspectiveCamera(56, window.innerWidth / window.innerHeight, 0.1, 480);

const world = buildWorld(scene, renderer);
stopAt(1);

/* 그림자는 큰 오브제(트리·오두막·눈사람)만 — 모바일에서도 가볍게 */
scene.traverse((o) => { if (o.isMesh) o.castShadow = false; });
const keepShadow = (root) => {
  if (!root) return;
  root.traverse((o) => { if (o.isMesh && !o.isInstancedMesh) o.castShadow = true; });
};
keepShadow(world.tree.group);
keepShadow(world.cabin);

const myStyle = (() => {
  try {
    const raw = localStorage.getItem('wt_style');
    if (raw) return normalizeStyle(JSON.parse(raw));
  } catch (e) {}
  const s = normalizeStyle(PRESETS[0]);
  try { localStorage.setItem('wt_style', JSON.stringify(s)); } catch (e) {}
  return s;
})();

const deer = buildPet(myStyle);
if (!SKIP.has('pet')) scene.add(deer.root);
stopAt(2);

/* ------------------------------------------------------------------ 상태 */
const player = {
  pos: new THREE.Vector3(0, 0, 12.5),
  yaw: Math.PI,
  targetYaw: Math.PI,
  speed: 0,
  moving: false,
  baseY: 0,
};
player.baseY = groundHeight(player.pos.x, player.pos.z);
player.pos.y = player.baseY;
deer.root.position.copy(player.pos);
deer.root.rotation.y = player.yaw;

const state = {
  intro: true,
  started: false,
  riding: false,
  mode: 'walk',
  throwT: 0,
  throwCooldown: 0,
  score: 0,
  firstHit: false,
};

const view = {
  yaw: 0,
  pitch: 0.22,
  dist: 12.5,
  target: new THREE.Vector3(0, 3.5, -4),
};
camera.position.set(0, 9, 30);
camera.lookAt(view.target);

/* ------------------------------------------------------------------ 이름 */
let myNick = (() => {
  try {
    const n = localStorage.getItem('wt_nick');
    if (n) return n;
  } catch (e) {}
  return '밤비 #' + (1000 + Math.floor(Math.random() * 9000));
})();

/* ------------------------------------------------------------------ 입력 */
const stick = { x: 0, y: 0, id: null };
const keys = { left: false, right: false, up: false, down: false };

function setStickFromEvent(e) {
  const r = stickEl.getBoundingClientRect();
  const cx = r.left + r.width / 2;
  const cy = r.top + r.height / 2;
  let dx = e.clientX - cx;
  let dy = e.clientY - cy;
  const max = r.width * 0.33;
  const len = Math.hypot(dx, dy);
  if (len > max) { dx *= max / len; dy *= max / len; }
  knobEl.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
  stick.x = dx / max;
  stick.y = dy / max;
}

stickEl.addEventListener('pointerdown', (e) => {
  if (stick.id !== null) return;
  stick.id = e.pointerId;
  stickEl.setPointerCapture(e.pointerId);
  setStickFromEvent(e);
  e.preventDefault();
});
stickEl.addEventListener('pointermove', (e) => {
  if (e.pointerId !== stick.id) return;
  setStickFromEvent(e);
  e.preventDefault();
});
const endStick = (e) => {
  if (e.pointerId !== stick.id) return;
  stick.id = null;
  stick.x = 0; stick.y = 0;
  knobEl.style.transform = 'translate(0px, 0px)';
};
stickEl.addEventListener('pointerup', endStick);
stickEl.addEventListener('pointercancel', endStick);

const pointers = new Map();
let dragMoved = 0;
let dragLast = { x: 0, y: 0 };
let pinchStart = 0;
let pinchDist = 0;
let tapStart = 0;

canvas.addEventListener('pointerdown', (e) => {
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 1) {
    dragMoved = 0;
    dragLast = { x: e.clientX, y: e.clientY };
    tapStart = performance.now();
  } else if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    pinchStart = Math.hypot(a.x - b.x, a.y - b.y);
    pinchDist = view.dist;
  }
});

canvas.addEventListener('pointermove', (e) => {
  if (!pointers.has(e.pointerId)) return;
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 1) {
    const dx = e.clientX - dragLast.x;
    const dy = e.clientY - dragLast.y;
    dragLast = { x: e.clientX, y: e.clientY };
    if (state.intro) return;
    view.yaw -= dx * 0.0062;
    view.pitch = clamp(view.pitch + dy * 0.0042, 0.02, 1.2);
    dragMoved += Math.abs(dx) + Math.abs(dy);
  } else if (pointers.size === 2 && pinchStart > 0) {
    const [a, b] = [...pointers.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y);
    if (d > 0) view.dist = clamp(pinchDist * (pinchStart / d), 5, 26);
  }
});

function endPointer(e) {
  const wasSingle = pointers.size === 1;
  pointers.delete(e.pointerId);
  if (pointers.size === 0) {
    if (wasSingle && !state.intro && dragMoved < 9 && performance.now() - tapStart < 420) {
      handleTap(e.clientX, e.clientY);
    }
    pinchStart = 0;
  } else {
    pinchStart = 0;
  }
}
canvas.addEventListener('pointerup', endPointer);
canvas.addEventListener('pointercancel', endPointer);

canvas.addEventListener('wheel', (e) => {
  if (state.intro) return;
  view.dist = clamp(view.dist + e.deltaY * 0.006, 5, 26);
  e.preventDefault();
}, { passive: false });

window.addEventListener('keydown', (e) => {
  if (state.intro) return;
  const k = e.key.toLowerCase();
  if (k === 'w' || k === 'arrowup') keys.up = true;
  else if (k === 's' || k === 'arrowdown') keys.down = true;
  else if (k === 'a' || k === 'arrowleft') keys.left = true;
  else if (k === 'd' || k === 'arrowright') keys.right = true;
  else if (k === ' ' || k === 'spacebar') { throwSnowball(); e.preventDefault(); }
  else if (k === 'e') { contextAction(); }
  else if (k === 'escape') {
    closeTopSheet();
  }
});
window.addEventListener('keyup', (e) => {
  const k = e.key.toLowerCase();
  if (k === 'w' || k === 'arrowup') keys.up = false;
  else if (k === 's' || k === 'arrowdown') keys.down = false;
  else if (k === 'a' || k === 'arrowleft') keys.left = false;
  else if (k === 'd' || k === 'arrowright') keys.right = false;
});

const raycaster = new THREE.Raycaster();
const ndc = new THREE.Vector2();
const dist2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

function handleTap(x, y) {
  ndc.set((x / window.innerWidth) * 2 - 1, -(y / window.innerHeight) * 2 + 1);
  raycaster.setFromCamera(ndc, camera);
  const targets = [world.tree.group];
  if (world.interactives.sign) targets.push(world.interactives.sign.board);
  if (world.gramophone) targets.push(world.gramophone.group);
  const hits = raycaster.intersectObjects(targets, true);
  if (!hits.length) return;
  const hit = hits[0].object;

  // 오너먼트인지 확인
  let o = hit, rec = null;
  while (o) {
    if (o.userData && o.userData.ornament) { rec = o.userData.ornament; break; }
    o = o.parent;
  }
  if (rec) {
    if (dist2(player.pos, world.tree.pos) < 20) openMemo(rec);
    else toast('트리 가까이 가서 오너먼트를 눌러 보세요 🎄');
    return;
  }

  const sign = world.interactives.sign;
  const isSign = hit === sign.board || (sign.board && sign.board.children && sign.board.children.includes(hit));
  if (isSign) {
    if (dist2(player.pos, sign.pos) < 7) openList();
    else toast('나무판에 조금 더 가까이 가 볼까요?');
    return;
  }
  if (world.gramophone && hit === world.gramophone.group) {
    if (dist2(player.pos, world.gramophone.pos) < 5.5) toggleMusic();
    return;
  }
  if (dist2(player.pos, world.tree.pos) < 19) openDeco();
  else toast('가운데 트리 쪽으로 조금 더 가까이 가 볼까요? 🎄');
}

/* ------------------------------------------------------------------ 토스트 */
let toastTimer = 0;
function toast(msg, ms = 2600) {
  toastEl.textContent = msg;
  toastEl.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove('show'), ms);
}

const tmpV = new THREE.Vector3();
function floatText(text, worldPos) {
  tmpV.copy(worldPos).project(camera);
  if (tmpV.z > 1) return;
  const x = (tmpV.x * 0.5 + 0.5) * window.innerWidth;
  const y = (-tmpV.y * 0.5 + 0.5) * window.innerHeight;
  const el = document.createElement('div');
  el.className = 'floater';
  el.textContent = text;
  el.style.left = x + 'px';
  el.style.top = y + 'px';
  floatersEl.appendChild(el);
  setTimeout(() => el.remove(), 1000);
}

/* ------------------------------------------------------------------ 눈덩이 */
const snowballGeo = new THREE.SphereGeometry(0.105, 12, 10);
const snowballMat = new THREE.MeshStandardMaterial({ color: 0xfcfdff, roughness: 0.55 });
const snowballs = [];
const throwDir = new THREE.Vector3();

function throwSnowball() {
  if (state.intro || state.riding || roast.active) return;
  if (state.throwCooldown > 0) return;
  state.throwCooldown = 0.34;
  state.throwT = 0.34;

  camera.getWorldDirection(throwDir);
  throwDir.y = clamp(throwDir.y, -0.08, 0.42);
  throwDir.y += 0.1;
  throwDir.normalize();

  player.targetYaw = Math.atan2(throwDir.x, throwDir.z);

  const start = player.pos.clone();
  start.y += 0.95;
  start.addScaledVector(throwDir, 0.5);

  const mesh = new THREE.Mesh(snowballGeo, snowballMat);
  mesh.position.copy(start);
  mesh.castShadow = true;
  scene.add(mesh);
  snowballs.push({ mesh, vel: throwDir.clone().multiplyScalar(17.5), life: 3.2 });
  if (snowballs.length > 14) {
    const old = snowballs.shift();
    scene.remove(old.mesh);
  }
  deer.snowInHand.visible = true;
  setTimeout(() => { if (!roast.active) deer.snowInHand.visible = false; }, 120);
}

/* ------------------------------------------------------------------ 파티클 */
const PMAX = 480;
const pPos = new Float32Array(PMAX * 3);
const pVel = new Float32Array(PMAX * 3);
const pLife = new Float32Array(PMAX);
for (let i = 0; i < PMAX; i++) pPos[i * 3 + 1] = -999;
const pGeo = new THREE.BufferGeometry();
pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
const pPoints = new THREE.Points(pGeo, new THREE.PointsMaterial({
  size: 0.13, map: flakeTexture(), color: 0xffffff, transparent: true, opacity: 0.95,
  depthWrite: false, blending: THREE.AdditiveBlending,
}));
pPoints.frustumCulled = false;
scene.add(pPoints);
let pHead = 0;

function flakeTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)');
  gr.addColorStop(0.5, 'rgba(235,245,255,.8)');
  gr.addColorStop(1, 'rgba(230,242,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function burst(pos, n = 16, spread = 3.2, up = 2.4) {
  for (let i = 0; i < n; i++) {
    const idx = pHead++ % PMAX;
    pPos[idx * 3] = pos.x;
    pPos[idx * 3 + 1] = pos.y;
    pPos[idx * 3 + 2] = pos.z;
    const th = Math.random() * Math.PI * 2;
    const ph = Math.random() * Math.PI;
    const sp = spread * (0.35 + Math.random() * 0.75);
    pVel[idx * 3] = Math.cos(th) * Math.sin(ph) * sp;
    pVel[idx * 3 + 1] = Math.abs(Math.cos(ph)) * sp * 0.7 + up * (0.3 + Math.random() * 0.7);
    pVel[idx * 3 + 2] = Math.sin(th) * Math.sin(ph) * sp;
    pLife[idx] = 0.5 + Math.random() * 0.6;
  }
}

function updateParticles(dt) {
  let any = false;
  for (let i = 0; i < PMAX; i++) {
    if (pLife[i] <= 0) continue;
    any = true;
    pLife[i] -= dt;
    pVel[i * 3 + 1] -= 7.5 * dt;
    pPos[i * 3] += pVel[i * 3] * dt;
    pPos[i * 3 + 1] += pVel[i * 3 + 1] * dt;
    pPos[i * 3 + 2] += pVel[i * 3 + 2] * dt;
    if (pLife[i] <= 0 || pPos[i * 3 + 1] < groundHeight(pPos[i * 3], pPos[i * 3 + 2]) - 0.2) {
      pLife[i] = 0;
      pPos[i * 3 + 1] = -999;
    }
  }
  if (any) pGeo.attributes.position.needsUpdate = true;
}

/* ------------------------------------------------------------------ 마시멜로 */
const roast = { active: false, t: 0, limit: 16 };
const C_WHITE = new THREE.Color(0xfff4e2);
const C_GOLD = new THREE.Color(0xe6b071);
const C_BROWN = new THREE.Color(0xac6427);
const C_DARK = new THREE.Color(0x5c3418);
const C_BURNT = new THREE.Color(0x201511);

function startRoast() {
  if (roast.active || state.riding) return;
  if (dist2(player.pos, world.firePos) > 5.4) return;
  roast.active = true;
  roast.t = 0;
  state.mode = 'roast';
  deer.skewer.visible = true;
  deer.snowInHand.visible = false;
  player.targetYaw = Math.atan2(world.firePos.x - player.pos.x, world.firePos.z - player.pos.z);
  roastEl.classList.add('show');
  hintEl.classList.remove('show');
  actionsEl.classList.add('roasting');
  ctxFire.querySelector('.lbl').textContent = '다 구웠어요';
  toast('모닥불 앞에서 마시멜로를 굽기 시작했어요 🔥', 2400);
}

function finishRoast(auto = false) {
  if (!roast.active) return;
  const t = roast.t;
  roast.active = false;
  state.mode = 'walk';
  deer.skewer.visible = false;
  roastEl.classList.remove('show');
  actionsEl.classList.remove('roasting');
  ctxFire.querySelector('.lbl').textContent = '마시멜로 굽기';

  let msg, pts = 0;
  if (t < 2.6) { msg = '아직 하얗고 딱딱해요… 조금만 더!'; }
  else if (t < 6.2) { msg = '촉촉하게 데워졌어요 🙂'; pts = 4; }
  else if (t < 10.2) { msg = '노릇노릇, 완벽하게 구웠어요! 🍡'; pts = 10; }
  else if (t < 13.6) { msg = '살짝 탔지만 바삭해요'; pts = 3; }
  else { msg = '숯덩이가 됐어요… 🥲'; }
  if (auto && pts === 0) msg = '마시멜로가 새까맣게 탔어요…';
  if (pts) { state.score += pts; }
  toast(msg, 3000);
  deer.marsh.material.color.copy(C_WHITE);
}

function updateRoast(dt) {
  if (!roast.active) return;
  roast.t += dt;
  const t = roast.t;
  const k = Math.min(t / roast.limit, 1);
  roastFill.style.width = (k * 100).toFixed(1) + '%';
  if (t < 2.6) roastStage.textContent = '하얀 마시멜로 · 지글지글';
  else if (t < 6.2) roastStage.textContent = '말랑말랑 · 조금 더!';
  else if (t < 10.2) roastStage.textContent = '노릇노릇 · 지금이 완벽해!';
  else if (t < 13.6) roastStage.textContent = '살짝 탄 향 · 서둘러요';
  else roastStage.textContent = '까맣게 타고 있어요…!';

  const mat = deer.marsh.material.color;
  if (t < 6.2) mat.lerpColors(C_WHITE, C_GOLD, clamp(t / 6.2, 0, 1));
  else if (t < 10.2) mat.lerpColors(C_GOLD, C_BROWN, (t - 6.2) / 4);
  else if (t < 13.6) mat.lerpColors(C_BROWN, C_DARK, (t - 10.2) / 3.4);
  else mat.lerpColors(C_DARK, C_BURNT, clamp((t - 13.6) / 2.4, 0, 1));

  if (t >= roast.limit) finishRoast(true);
}

/* ------------------------------------------------------------------ 썰매 */
const ride = { active: false, speed: 0, dir: new THREE.Vector3(), time: 0, spray: 0 };
let sledReturnTimer = 0;

function startSled() {
  if (ride.active || roast.active) return;
  if (!world.sled.group.visible) return;
  if (dist2(player.pos, world.sled.pos) > 4.2) return;

  ride.active = true;
  state.riding = true;
  state.mode = 'ride';
  ride.speed = 2.4;
  ride.time = 0;
  ride.dir.set(Math.sin(world.sled.homeRot), 0, Math.cos(world.sled.homeRot)).normalize();
  player.pos.copy(world.sled.group.position);
  player.pos.y = world.sled.group.position.y;
  player.yaw = Math.atan2(ride.dir.x, ride.dir.z);
  player.targetYaw = player.yaw;
  world.sled.group.position.copy(player.pos);
  world.sled.group.rotation.y = player.yaw;
  actionsEl.classList.add('riding');
  hideContexts();
  toast('썰매 출발! 발을 꼭 붙잡아요 🛷', 2400);
}

function endSled() {
  if (!ride.active) return;
  ride.active = false;
  state.riding = false;
  state.mode = 'walk';
  actionsEl.classList.remove('riding');
  player.pos.y = groundHeight(player.pos.x, player.pos.z);
  player.targetYaw = player.yaw;
  const g = world.sled.group;
  g.visible = false;
  clearTimeout(sledReturnTimer);
  sledReturnTimer = setTimeout(() => {
    g.position.copy(world.sled.home);
    g.rotation.y = world.sled.homeRot;
    g.visible = true;
    burst(world.sled.home.clone().add(new THREE.Vector3(0, 0.4, 0)), 18, 2.2, 1.6);
    toast('썰매가 다시 언덕 위로 올라갔어요', 2200);
  }, 2400);
  toast('썰매 한 번, 시원했어요! ❄️', 2600);
}

function updateRide(dt) {
  if (!ride.active) return;
  ride.time += dt;
  const eps = 0.8;
  const x = player.pos.x, z = player.pos.z;
  const gx = (groundHeight(x + eps, z) - groundHeight(x - eps, z)) / (2 * eps);
  const gz = (groundHeight(x, z + eps) - groundHeight(x, z - eps)) / (2 * eps);
  const slope = Math.hypot(gx, gz);

  if (slope > 0.02) {
    const down = new THREE.Vector3(-gx / slope, 0, -gz / slope);
    ride.dir.lerp(down, 1 - Math.exp(-3.0 * dt)).normalize();
  }
  ride.speed += (slope * 46 - ride.speed * 1.05) * dt;
  ride.speed = clamp(ride.speed, 1.6, 15.5);

  player.pos.x += ride.dir.x * ride.speed * dt;
  player.pos.z += ride.dir.z * ride.speed * dt;
  player.pos.y = groundHeight(player.pos.x, player.pos.z) + 0.28;

  player.yaw = Math.atan2(ride.dir.x, ride.dir.z);
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  deer.root.rotation.z = Math.sin(ride.time * 9) * 0.05;

  const sledG = world.sled.group;
  sledG.visible = true;
  sledG.position.set(player.pos.x, player.pos.y - 0.16, player.pos.z);
  sledG.rotation.y = player.yaw;
  sledG.rotation.z = Math.sin(ride.time * 9) * 0.05;

  ride.spray -= dt;
  if (ride.speed > 4 && ride.spray <= 0) {
    ride.spray = 0.045;
    const p = player.pos.clone();
    p.y -= 0.15;
    p.x -= ride.dir.x * 0.9;
    p.z -= ride.dir.z * 0.9;
    burst(p, 3, 1.4, 1.6);
  }

  const wantYaw = Math.atan2(-ride.dir.x, -ride.dir.z);
  view.yaw = angleLerp(view.yaw, wantYaw, 1 - Math.exp(-2.6 * dt));
  view.pitch = lerp(view.pitch, 0.34, 1 - Math.exp(-2 * dt));
  view.dist = lerp(view.dist, 10.5, 1 - Math.exp(-1.6 * dt));

  if (ride.time > 1.4 && ((slope < 0.035 && ride.speed < 4.2) || ride.time > 24)) endSled();
  if (Math.hypot(player.pos.x, player.pos.z + 4) > 48) endSled();
}

function angleLerp(a, b, t) {
  let d = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
}

/* ------------------------------------------------------------------ 음악 */
const audio = SKIP.has('audio') ? null : (() => { const a = new Audio(); return a; })();
if (audio) {
  audio.src = './bgm_minihome.mp3';
  audio.loop = true;
  audio.volume = 0.38;
  audio.preload = 'auto';
}
let musicOn = false;
let musicFailed = false;

function setMusic(on) {
  if (!audio) { musicOn = false; world.setMusicPlaying(false); paintSound(); return; }
  if (on && !musicFailed) {
    audio.play().then(() => {
      musicOn = true;
      world.setMusicPlaying(true);
    }).catch(() => {
      musicFailed = true;
      musicOn = false;
      world.setMusicPlaying(false);
      toast('노래 파일을 재생하지 못했어요', 2400);
      paintSound();
    });
  } else {
    audio.pause();
    musicOn = false;
    world.setMusicPlaying(false);
  }
  paintSound();
}

function paintSound() {
  btnSound.textContent = musicOn ? '🔊' : '🔇';
  btnSound.classList.toggle('off', !musicOn);
  if (ctxMusic) ctxMusic.querySelector('.lbl').textContent = musicOn ? '음악 끄기' : '축음기 켜기';
}

function toggleMusic() { setMusic(!musicOn); }

btnSound.addEventListener('click', (e) => { e.stopPropagation(); toggleMusic(); });
if (ctxMusic) ctxMusic.addEventListener('click', (e) => { e.stopPropagation(); toggleMusic(); });
if (audio) audio.addEventListener('error', () => { musicFailed = true; musicOn = false; paintSound(); });

/* ------------------------------------------------------------------ 공유 저장소 */
const SB_URL = 'https://poqisxptpkuurzfhsalm.supabase.co';
const SB_KEY = 'sb_publishable_1gnmXLFyKYTOwN3MdLoNzg_UYQqrilo';
const TABLE = 'winter_tree_ornaments';
const LS_KEY = 'haneum_winter_tree_ornaments_v1';
const LS_ONCE = 'haneum_winter_tree_saved_ids_v1';

const SB_HEADERS = {
  apikey: SB_KEY,
  Authorization: 'Bearer ' + SB_KEY,
  Accept: 'application/json',
  'Content-Type': 'application/json',
};

const SAMPLE_ORNAMENTS = [
  { id: 'sample-1', nickname: '첫눈밤비', message: '올해도 한음이랑 같이 크리스마스 🎄', shape: 'star', color: 'gold', pattern: 'glitter', slot_index: 4 },
  { id: 'sample-2', nickname: '달빛밤비', message: '트리에 소원 빌었어요. 무대에서 만나요!', shape: 'ball', color: 'red', pattern: 'stripe', slot_index: 18 },
  { id: 'sample-3', nickname: '눈송이밤비', message: '한음이 노래 들으면서 꾸미는 중 ❄️', shape: 'snow', color: 'sky', pattern: 'plain', slot_index: 33 },
  { id: 'sample-4', nickname: '딸기밤비', message: '우리 모두 메리 크리스마스 🤍', shape: 'ribbon', color: 'pink', pattern: 'glitter', slot_index: 47 },
  { id: 'sample-5', nickname: '사탕밤비', message: '지팡이사탕처럼 달콤한 하루 되세요', shape: 'candy', color: 'mint', pattern: 'stripe', slot_index: 58 },
  { id: 'sample-6', nickname: '별밤비', message: '트리 꼭대기 별처럼 반짝이길 ⭐', shape: 'bell', color: 'silver', pattern: 'plain', slot_index: 66 },
  { id: 'sample-7', nickname: '겨울밤비', message: '오두막에서 마시멜로 굽는 소리 들려요', shape: 'ball', color: 'mint', pattern: 'glitter', slot_index: 72 },
  { id: 'sample-8', nickname: '노래밤비', message: 'DAYDREAM 트랙처럼 포근한 겨울 되기를', shape: 'star', color: 'sky', pattern: 'plain', slot_index: 79 },
].map((o, i) => ({ ...o, created_at: new Date(Date.now() - (i + 1) * 3600 * 1000 * 7).toISOString() }));

let ornamentList = [];       // 화면에 달린 오너먼트(데이터)
let remoteOK = false;        // 테이블 읽기/쓰기 가능 여부
let loadingOrnaments = false;

const seenIds = new Set();

function readLocal() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return Array.isArray(arr) ? arr : [];
  } catch (e) { return []; }
}
function writeLocal(list) {
  try {
    const old = readLocal();
    const merged = [...list, ...old].slice(0, 120);
    localStorage.setItem(LS_KEY, JSON.stringify(merged));
  } catch (e) {}
}

function parseRow(r) {
  return {
    id: String(r.id != null ? r.id : 'row-' + Math.random().toString(36).slice(2)),
    nickname: String(r.nickname || '').slice(0, 12),
    message: String(r.message || '').slice(0, 90),
    shape: ORNAMENT_SHAPES.includes(r.shape) ? r.shape : 'ball',
    color: ORNAMENT_COLORS[r.color] ? r.color : 'red',
    pattern: ORNAMENT_PATTERNS.includes(r.pattern) ? r.pattern : 'plain',
    slot_index: Number.isFinite(r.slot_index) ? r.slot_index : 0,
    created_at: r.created_at || new Date().toISOString(),
    pin: r.pin != null ? String(r.pin).slice(0, 16) : '',
  };
}

function addToTree(item, animate) {
  if (!item || seenIds.has(item.id)) return null;
  seenIds.add(item.id);
  ornamentList.push(item);
  const rec = world.addOrnament(item, item.slot_index, animate);
  paintCounts();
  return rec;
}

function paintCounts() {
  const n = ornamentList.length;
  if (ornCountEl) ornCountEl.textContent = String(n);
  if (decoCountLine) decoCountLine.textContent = `지금 트리에 ${n}개의 오너먼트가 달려 있어요`;
  if (listSub) listSub.textContent = n ? `${n}개의 메모가 트리에 달려 있어요` : '아직 달린 메모가 없어요';
}

async function loadOrnaments() {
  if (loadingOrnaments) return;
  loadingOrnaments = true;
  let list = [];
  try {
    const res = await fetch(
      `${SB_URL}/rest/v1/${TABLE}?select=id,nickname,message,shape,color,pattern,slot_index,created_at&order=created_at.asc&limit=300`,
      { headers: SB_HEADERS, cache: 'no-store' }
    );
    if (!res.ok) throw new Error('status ' + res.status);
    const rows = await res.json();
    if (!Array.isArray(rows)) throw new Error('bad payload');
    remoteOK = true;
    list = rows.map(parseRow);
  } catch (err) {
    remoteOK = false;
    list = [...readLocal().map(parseRow), ...SAMPLE_ORNAMENTS];
  }
  // 중복 제거(로컬 + 원격)
  const uniq = [];
  const ids = new Set();
  for (const it of list) {
    if (ids.has(it.id)) continue;
    ids.add(it.id);
    uniq.push(it);
  }
  if (!uniq.length) uniq.push(...SAMPLE_ORNAMENTS);
  ornamentList = [];
  seenIds.clear();
  world.clearOrnaments();
  uniq.forEach((it) => addToTree(it, false));
  loadingOrnaments = false;
  paintCounts();
  if (!remoteOK) {
    // 테이블이 아직 없을 때 — 조용히 이 기기 저장으로 동작
    console.info('[winter-tree] 공유 저장소 대신 이 기기 저장 + 샘플 오너먼트로 동작합니다.');
  }
}

async function saveOrnament(data) {
  const slot = world.freeSlotIndex();
  const payload = { ...data, slot_index: slot };
  let saved = { ...payload, id: 'local-' + Date.now().toString(36), created_at: new Date().toISOString() };
  if (remoteOK) {
    try {
      const res = await fetch(`${SB_URL}/rest/v1/${TABLE}`, {
        method: 'POST',
        headers: { ...SB_HEADERS, Prefer: 'return=representation' },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error('status ' + res.status);
      const rows = await res.json();
      if (!Array.isArray(rows) || !rows.length) throw new Error('no row');
      saved = parseRow(rows[0]);
    } catch (err) {
      remoteOK = false;
      writeLocal([saved]);
    }
  } else {
    writeLocal([saved]);
  }
  return saved;
}

/* 오너먼트 삭제 — 비밀번호 확인 */
function removeFromTree(id) {
  const idx = ornamentList.findIndex((x) => String(x.id) === String(id));
  if (idx >= 0) ornamentList.splice(idx, 1);
  seenIds.delete(String(id));
  world.removeOrnament(id);
  paintCounts();
  if (listSheet.classList.contains('open')) paintList();
}

async function removeOrnament(rec, pin) {
  const id = rec && rec.id;
  if (id == null) return { ok: false, reason: 'error' };
  const isLocal = String(id).startsWith('local-') || !remoteOK;
  if (isLocal) {
    const list = readLocal();
    const target = list.find((x) => String(x.id) === String(id));
    if (!target) return { ok: false, reason: 'error' };
    if (String(target.pin || '') !== String(pin)) return { ok: false, reason: 'pin' };
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(list.filter((x) => String(x.id) !== String(id))));
    } catch (e) {}
    removeFromTree(id);
    broadcast('remove', { id });
    return { ok: true };
  }
  // 1) RPC (pin 확인 후 삭제) — 테이블 pin 컬럼을 외부에 노출하지 않는 안전한 길
  try {
    const res = await fetch(`${SB_URL}/rest/v1/rpc/delete_ornament`, {
      method: 'POST',
      headers: SB_HEADERS,
      body: JSON.stringify({ p_id: Number(id), p_pin: String(pin) }),
    });
    if (res.ok) {
      const val = await res.json().catch(() => null);
      const deleted = val === true
        || (Array.isArray(val) && val[0] === true)
        || (val && val.delete_ornament === true);
      if (deleted) {
        removeFromTree(id);
        broadcast('remove', { id });
        return { ok: true };
      }
      return { ok: false, reason: 'pin' };
    }
    if (res.status !== 404) return { ok: false, reason: 'error' };
  } catch (e) { /* RPC 없음 → 아래 REST 로 */ }
  // 2) REST DELETE + pin 필터
  try {
    const res = await fetch(`${SB_URL}/rest/v1/${TABLE}?id=eq.${encodeURIComponent(id)}&pin=eq.${encodeURIComponent(pin)}`, {
      method: 'DELETE',
      headers: { ...SB_HEADERS, Prefer: 'return=representation' },
    });
    if (!res.ok) throw new Error('status ' + res.status);
    const rows = await res.json().catch(() => []);
    if (Array.isArray(rows) && rows.length) {
      removeFromTree(id);
      broadcast('remove', { id });
      return { ok: true };
    }
    return { ok: false, reason: 'pin' };
  } catch (e) {
    return { ok: false, reason: 'error' };
  }
}

/* ------------------------------------------------------------------ 오너먼트 SVG */
let svgSeq = 0;
function starPoints(cx, cy, outer, inner) {
  const pts = [];
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i / 10) * Math.PI * 2;
    const r = i % 2 === 0 ? outer : inner;
    pts.push(`${(cx + Math.cos(a) * r).toFixed(1)},${(cy + Math.sin(a) * r).toFixed(1)}`);
  }
  return pts.join(' ');
}
function snowArms() {
  let out = '';
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * 360;
    out += `<line x1="50" y1="50" x2="50" y2="18" transform="rotate(${a} 50 50)"/>`;
    out += `<line x1="50" y1="28" x2="44" y2="22" transform="rotate(${a} 50 50)"/>`;
    out += `<line x1="50" y1="28" x2="56" y2="22" transform="rotate(${a} 50 50)"/>`;
  }
  return out;
}
function shapeMarkup(shape, paint, extra = '') {
  switch (shape) {
    case 'star':
      return `<polygon points="${starPoints(50, 52, 35, 15)}" fill="${paint}" ${extra}/>`;
    case 'ribbon':
      return `<path d="M50 84C20 62 20 26 50 42C80 26 80 62 50 84Z" fill="${paint}" ${extra}/>`;
    case 'candy':
      return `<path d="M36 86L36 42A12 12 0 0 1 60 42" fill="none" stroke="${paint}" stroke-width="13" stroke-linecap="round" ${extra}/>`;
    case 'snow':
      return `<g stroke="${paint}" stroke-width="6" stroke-linecap="round" ${extra}>${snowArms()}</g>`;
    case 'bell':
      return `<path d="M50 26C37 26 35 38 33 50C31 61 25 65 25 69L75 69C75 65 69 61 67 50C65 38 63 26 50 26Z" fill="${paint}" ${extra}/><circle cx="50" cy="76" r="6" fill="${paint}" ${extra}/>`;
    default:
      return `<circle cx="50" cy="53" r="30" fill="${paint}" ${extra}/>`;
  }
}
function ornamentSVG(shape, colorKey, pattern, opts = {}) {
  const hex = ORNAMENT_COLORS[colorKey] || '#d93a34';
  const id = 'p' + (++svgSeq);
  let defs = '';
  if (pattern === 'stripe') {
    defs = `<pattern id="${id}" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="11" height="11" fill="${hex}"/><rect width="5.2" height="11" fill="#fff7ea" opacity="0.92"/></pattern>`;
  } else if (pattern === 'glitter') {
    defs = `<pattern id="${id}" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="${hex}"/><circle cx="3" cy="4" r="1.5" fill="#fffdf5" opacity="0.9"/><circle cx="9" cy="9" r="1.1" fill="#fffdf5" opacity="0.75"/></pattern>`;
  }
  const paint2 = defs ? `url(#${id})` : null;
  const strokeShape = shape === 'candy' || shape === 'snow';
  let overlay = '';
  if (defs) {
    if (strokeShape) {
      overlay = shape === 'candy'
        ? `<path d="M36 86L36 42A12 12 0 0 1 60 42" fill="none" stroke="#fff7ea" stroke-width="6" stroke-linecap="round" stroke-dasharray="${pattern === 'stripe' ? '5 7' : '2 6'}"/>`
        : `<g stroke="#fff7ea" stroke-width="2.4" stroke-linecap="round" opacity=".85">${snowArms()}</g>`;
    } else {
      overlay = shapeMarkup(shape, paint2);
    }
  }
  const cap = shape === 'ribbon' || shape === 'star'
    ? `<circle cx="50" cy="19" r="2.6" fill="#e8c27a"/>`
    : `<rect x="45" y="18" width="10" height="7" rx="2" fill="#e8c27a"/>`;
  const shadow = `<ellipse cx="50" cy="93" rx="20" ry="3.6" fill="#0b1524" opacity="0.28"/>`;
  const size = opts.size || 100;
  return `<svg viewBox="0 0 100 100" width="${size}" height="${size}" aria-hidden="true">
    <defs>${defs}</defs>
    ${shadow}${cap}
    <line x1="50" y1="10" x2="50" y2="22" stroke="#e8d7ad" stroke-width="2"/>
    ${shapeMarkup(shape, hex)}${overlay}
  </svg>`;
}

/* ------------------------------------------------------------------ 꾸미기 모달 */
const pick = { shape: 'ball', color: 'red', pattern: 'plain' };

function buildPickers() {
  shapeRow.innerHTML = '';
  for (const s of ORNAMENT_SHAPES) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'pick shape-pick';
    b.dataset.shape = s;
    b.innerHTML = `${ornamentSVG(s, 'silver', 'plain', { size: 34 })}<span>${ORNAMENT_SHAPE_LABEL[s]}</span>`;
    b.addEventListener('click', () => { pick.shape = s; paintPicks(); });
    shapeRow.appendChild(b);
  }
  colorRow.innerHTML = '';
  for (const c of Object.keys(ORNAMENT_COLORS)) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'swatch';
    b.dataset.color = c;
    b.style.setProperty('--sw', ORNAMENT_COLORS[c]);
    b.setAttribute('aria-label', ORNAMENT_COLOR_LABEL[c]);
    b.title = ORNAMENT_COLOR_LABEL[c];
    b.addEventListener('click', () => { pick.color = c; paintPicks(); });
    colorRow.appendChild(b);
  }
  patternRow.innerHTML = '';
  for (const p of ORNAMENT_PATTERNS) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'chip-pick';
    b.dataset.pattern = p;
    b.textContent = ORNAMENT_PATTERN_LABEL[p];
    b.addEventListener('click', () => { pick.pattern = p; paintPicks(); });
    patternRow.appendChild(b);
  }
}

function paintPicks() {
  [...shapeRow.children].forEach((b) => b.classList.toggle('on', b.dataset.shape === pick.shape));
  [...colorRow.children].forEach((b) => b.classList.toggle('on', b.dataset.color === pick.color));
  [...patternRow.children].forEach((b) => b.classList.toggle('on', b.dataset.pattern === pick.pattern));
  decoPreview.innerHTML = ornamentSVG(pick.shape, pick.color, pick.pattern, { size: 116 });
  decoCaption.textContent = `${ORNAMENT_SHAPE_LABEL[pick.shape]} · ${ORNAMENT_COLOR_LABEL[pick.color]} · ${ORNAMENT_PATTERN_LABEL[pick.pattern]}`;
}

function openDeco() {
  if (decoSheet.classList.contains('open')) return;
  decoSheet.classList.add('open');
  if (decoNick) decoNick.value = myNick;
  if (decoMsg) decoMsg.value = '';
  decoNickCount.textContent = `${(decoNick.value || '').length}/12`;
  decoMsgCount.textContent = '0/90';
  if (decoPin) decoPin.value = '';
  decoStatus.textContent = remoteOK ? '' : '지금은 이 기기에 먼저 달아 둘게요';
  decoStatus.classList.remove('err');
  paintPicks();
  paintCounts();
  setTimeout(() => { try { decoNick.focus({ preventScroll: true }); } catch (e) {} }, 250);
}

function closeDeco() { decoSheet.classList.remove('open'); }

decoClose.addEventListener('click', closeDeco);
decoSheet.addEventListener('click', (e) => { if (e.target === decoSheet) closeDeco(); });
if (decoNick) decoNick.addEventListener('input', () => { decoNickCount.textContent = `${decoNick.value.length}/12`; });
if (decoMsg) decoMsg.addEventListener('input', () => { decoMsgCount.textContent = `${decoMsg.value.length}/90`; });

let submitting = false;
decoSubmit.addEventListener('click', async () => {
  if (submitting) return;
  const nick = (decoNick.value || '').trim().replace(/\s+/g, ' ');
  const msg = (decoMsg.value || '').trim().replace(/[ \t]+/g, ' ');
  const pin = (decoPin ? decoPin.value : '').trim().slice(0, 16);
  decoStatus.classList.remove('err');
  if (!nick) { decoStatus.textContent = '닉네임을 적어 주세요'; decoStatus.classList.add('err'); decoNick.focus(); return; }
  if (!msg) { decoStatus.textContent = '메모를 한 줄 적어 주세요'; decoStatus.classList.add('err'); decoMsg.focus(); return; }
  if (pin.length < 4) { decoStatus.textContent = '비밀번호를 4자 이상 정해 주세요 (삭제할 때 써요)'; decoStatus.classList.add('err'); decoPin.focus(); return; }
  myNick = nick.slice(0, 12);
  try { localStorage.setItem('wt_nick', myNick); } catch (e) {}
  submitting = true;
  decoSubmit.disabled = true;
  decoStatus.textContent = remoteOK ? '트리에 다는 중…' : '이 기기에 다는 중…';
  try {
    const saved = await saveOrnament({ nickname: myNick, message: msg.slice(0, 90), shape: pick.shape, color: pick.color, pattern: pick.pattern, pin });
    addToTree(saved, true);
    broadcast('ornament', saved);
    const rec = world.tree.ornaments[world.tree.ornaments.length - 1];
    if (rec) {
      burst(new THREE.Vector3(rec.slotX, rec.slotY, rec.slotZ).add(world.tree.pos), 26, 2.6, 1.8);
      toast(remoteOK ? '오너먼트를 트리에 달았어요 🎄' : '이 기기의 트리에 달았어요 🎄', 2600);
    }
    if (decoPin) decoPin.value = '';
    closeDeco();
    if (whoNick) whoNick.value = myNick;
    rtHello();
  } catch (err) {
    decoStatus.textContent = '달지 못했어요. 잠시 뒤 다시 시도해 주세요';
    decoStatus.classList.add('err');
  } finally {
    submitting = false;
    decoSubmit.disabled = false;
  }
});

/* ------------------------------------------------------------------ 메모 팝업 · 목록 */
function fmtDate(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  const k = new Date(d.getTime() + 9 * 3600 * 1000);
  const p = (n) => (n < 10 ? '0' : '') + n;
  return `${k.getUTCFullYear()}.${p(k.getUTCMonth() + 1)}.${p(k.getUTCDate())}`;
}

function openMemo(data) {
  const d = data || {};
  memoBody.innerHTML = `
    <div class="memo-orn">${ornamentSVG(d.shape, d.color, d.pattern, { size: 96 })}</div>
    <div class="memo-who">
      <b>${escapeHtml(d.nickname || '이름 없는 밤비')}</b>
      <span>${fmtDate(d.created_at)}</span>
    </div>
    <div class="memo-msg">${escapeHtml(d.message || '')}</div>
    <div class="memo-tag">${ORNAMENT_SHAPE_LABEL[d.shape] || '오너먼트'} · ${ORNAMENT_COLOR_LABEL[d.color] || ''}</div>
    <div class="memo-del">
      <input id="memo-pin" type="text" maxlength="16" autocomplete="off" placeholder="비밀번호">
      <button type="button" id="memo-del-btn">삭제</button>
    </div>
    <div class="memo-delmsg" id="memo-delmsg"></div>
  `;
  const pinEl = memoBody.querySelector('#memo-pin');
  const btn = memoBody.querySelector('#memo-del-btn');
  const msgEl = memoBody.querySelector('#memo-delmsg');
  btn.addEventListener('click', async () => {
    const pin = (pinEl.value || '').trim();
    if (!pin) { msgEl.textContent = '비밀번호를 적어 주세요'; msgEl.classList.add('err'); return; }
    btn.disabled = true;
    msgEl.classList.remove('err');
    msgEl.textContent = '삭제하는 중…';
    const res = await removeOrnament(d, pin);
    btn.disabled = false;
    if (res.ok) {
      msgEl.textContent = '삭제했어요';
      setTimeout(closeMemo, 350);
      toast('오너먼트를 삭제했어요', 2200);
    } else if (res.reason === 'pin') {
      msgEl.textContent = '비밀번호가 달라요';
      msgEl.classList.add('err');
    } else {
      msgEl.textContent = '지금은 삭제할 수 없어요 (연결 확인)';
      msgEl.classList.add('err');
    }
  });
  memoPop.classList.add('open');
}
function closeMemo() { memoPop.classList.remove('open'); }
memoPop.addEventListener('click', (e) => { if (e.target === memoPop) closeMemo(); });

function escapeHtml(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function openList() {
  if (!listSheet.classList.contains('open')) {
    listSheet.classList.add('open');
    paintList();
  }
}
function closeList() { listSheet.classList.remove('open'); }

function paintList() {
  listBody.innerHTML = '';
  const items = ornamentList.slice().sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  paintCounts();
  if (!items.length) {
    listBody.innerHTML = '<div class="list-empty">아직 달린 메모가 없어요.<br>첫 번째 오너먼트를 달아 보세요 🎄</div>';
    return;
  }
  for (const it of items) {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'memo-card';
    card.innerHTML = `
      <span class="mc-orn">${ornamentSVG(it.shape, it.color, it.pattern, { size: 40 })}</span>
      <span class="mc-body">
        <span class="mc-top"><b>${escapeHtml(it.nickname)}</b><i>${fmtDate(it.created_at)}</i></span>
        <span class="mc-msg">${escapeHtml(it.message)}</span>
      </span>`;
    card.addEventListener('click', () => openMemo(it));
    listBody.appendChild(card);
  }
}

listClose.addEventListener('click', closeList);
listSheet.addEventListener('click', (e) => { if (e.target === listSheet) closeList(); });

/* ------------------------------------------------------------------ 내 밤비 · 함께 있는 밤비 */
let myStyleState = { ...myStyle };

function openWho() {
  if (whoSheet.classList.contains('open')) return;
  whoSheet.classList.add('open');
  whoNick.value = myNick;
  paintWho();
}
function closeWho() { whoSheet.classList.remove('open'); }

function petHeadSVG(style, size = 96) {
  const st = normalizeStyle(style);
  const fur = FUR_TONES[st.fur];
  const furHex = '#' + fur.body.toString(16).padStart(6, '0');
  const lightHex = '#' + fur.light.toString(16).padStart(6, '0');
  const darkHex = '#' + fur.dark.toString(16).padStart(6, '0');
  const scarfHex = '#' + SCARF_COLORS[st.scarf].toString(16).padStart(6, '0');
  const hat = HAT_TYPES[st.hat];
  const sp = st.species;

  let back = '';
  if (sp === 'deer') {
    back = `<ellipse cx="27" cy="56" rx="10" ry="19" fill="${furHex}" transform="rotate(-26 27 56)"/>
      <ellipse cx="93" cy="56" rx="10" ry="19" fill="${furHex}" transform="rotate(26 93 56)"/>
      <ellipse cx="27" cy="56" rx="4.6" ry="11" fill="#f6bcc0" transform="rotate(-26 27 56)"/>
      <ellipse cx="93" cy="56" rx="4.6" ry="11" fill="#f6bcc0" transform="rotate(26 93 56)"/>
      <path d="M42 42 l-3 -11 M42 36 l-8 -3 M78 42 l3 -11 M78 36 l8 -3" stroke="#ece0c6" stroke-width="3.6" stroke-linecap="round" fill="none"/>`;
  } else if (sp === 'cat') {
    back = `<polygon points="32,58 38,26 56,46" fill="${furHex}"/><polygon points="88,58 82,26 64,46" fill="${furHex}"/>
      <polygon points="37,54 41,34 51,47" fill="#f6bcc0"/><polygon points="83,54 79,34 69,47" fill="#f6bcc0"/>`;
  } else if (sp === 'dog') {
    back = `<ellipse cx="24" cy="70" rx="11" ry="22" fill="${darkHex}" transform="rotate(14 24 70)"/>
      <ellipse cx="96" cy="70" rx="11" ry="22" fill="${darkHex}" transform="rotate(-14 96 70)"/>`;
  } else {
    back = `<circle cx="26" cy="44" r="19" fill="${furHex}"/><circle cx="94" cy="44" r="19" fill="${furHex}"/>
      <circle cx="26" cy="44" r="11" fill="#f6bcc0"/><circle cx="94" cy="44" r="11" fill="#f6bcc0"/>`;
  }

  let hatMarkup = '';
  if (hat === 'santa') {
    hatMarkup = `<path d="M34 50 Q50 6 88 40 Q66 36 52 52 Z" fill="#d4554c"/><rect x="33" y="44" width="54" height="9" rx="4.5" fill="#fdf6e7"/><circle cx="88" cy="38" r="6.5" fill="#fdf6e7"/>`;
  } else if (hat === 'beanie') {
    hatMarkup = `<path d="M32 52 Q36 20 60 20 Q84 20 88 52 Z" fill="${scarfHex}"/><rect x="31" y="46" width="58" height="9" rx="4.5" fill="#fdf6e7"/><circle cx="60" cy="18" r="7" fill="#fdf6e7"/>`;
  } else if (hat === 'earmuff') {
    hatMarkup = `<path d="M28 52 Q60 10 92 52" stroke="${scarfHex}" stroke-width="6" fill="none"/><circle cx="26" cy="54" r="10" fill="#fdf6e7"/><circle cx="94" cy="54" r="10" fill="#fdf6e7"/>`;
  } else if (hat === 'ribbon') {
    hatMarkup = `<ellipse cx="50" cy="26" rx="10" ry="6.5" fill="#e98aa8" transform="rotate(-18 50 26)"/><ellipse cx="70" cy="26" rx="10" ry="6.5" fill="#e98aa8" transform="rotate(18 70 26)"/><circle cx="60" cy="27" r="4.5" fill="#e98aa8"/>`;
  }

  const spots = sp === 'deer'
    ? `<circle cx="60" cy="36" r="3.4" fill="#fffaf0"/><circle cx="50" cy="40" r="2.6" fill="#fffaf0"/><circle cx="70" cy="40" r="2.6" fill="#fffaf0"/>`
    : '';
  const whiskers = (sp === 'cat' || sp === 'mouse')
    ? `<g stroke="#fffdf6" stroke-width="1.8" stroke-linecap="round" opacity="0.95">
        <line x1="34" y1="76" x2="14" y2="72"/><line x1="34" y1="82" x2="14" y2="84"/>
        <line x1="86" y1="76" x2="106" y2="72"/><line x1="86" y1="82" x2="106" y2="84"/></g>`
    : '';

  return `<svg viewBox="0 0 120 128" width="${size}" height="${Math.round(size * 1.08)}" aria-hidden="true">
    ${back}
    <ellipse cx="60" cy="68" rx="34" ry="31" fill="${furHex}"/>
    <ellipse cx="60" cy="72" rx="26" ry="24" fill="${lightHex}" opacity="0.85"/>
    ${spots}
    <circle cx="47" cy="66" r="4.8" fill="#221a15"/>
    <circle cx="73" cy="66" r="4.8" fill="#221a15"/>
    <circle cx="45.4" cy="64" r="1.7" fill="#ffffff"/>
    <circle cx="71.4" cy="64" r="1.7" fill="#ffffff"/>
    <path d="M53 80 q3.5 4 7 0 M60 80 q3.5 4 7 0" stroke="#3a2a20" stroke-width="2.4" fill="none" stroke-linecap="round"/>
    <ellipse cx="36" cy="78" rx="7" ry="4" fill="#f6a4b0" opacity="0.45"/>
    <ellipse cx="84" cy="78" rx="7" ry="4" fill="#f6a4b0" opacity="0.45"/>
    ${whiskers}
    ${hatMarkup}
    <path d="M38 100 Q60 112 82 100" stroke="${scarfHex}" stroke-width="9" fill="none" stroke-linecap="round"/>
    <rect x="66" y="102" width="10" height="18" rx="4" fill="${scarfHex}"/>
  </svg>`;
}

function paintWho() {
  const fur = FUR_TONES[myStyleState.fur];
  const scarf = SCARF_COLORS[myStyleState.scarf];
  const hat = HAT_TYPES[myStyleState.hat];
  const species = myStyleState.species;
  const hatName = species === 'deer' ? HAT_NAMES_DEER[hat] : HAT_NAMES[hat];
  whoBody.innerHTML = `
    <div class="who-preview">
      <div class="who-art">${petHeadSVG(myStyleState, 92)}</div>
      <div class="who-meta">
        <b>${SPECIES_EMOJI[species]} ${escapeHtml(myNick)}</b>
        <span>${SPECIES_LABEL[species]} · ${fur.name} 털 · ${SCARF_NAMES[myStyleState.scarf]} 목도리 · ${hatName}</span>
      </div>
      <button type="button" class="mini-btn" id="who-shuffle">🎲 다른 옷</button>
    </div>
    <div class="pick-label">동물</div>
    <div class="row-picks" id="species-row">
      ${SPECIES.map((sp) => `<button type="button" class="chip-pick ${sp === species ? 'on' : ''}" data-species="${sp}">${SPECIES_EMOJI[sp]} ${SPECIES_LABEL[sp]}</button>`).join('')}
    </div>
    <div class="pick-label">털 색</div>
    <div class="row-picks" id="fur-row">
      ${FUR_TONES.map((f, i) => `<button type="button" class="swatch ${i === myStyleState.fur ? 'on' : ''}" data-fur="${i}" style="--sw:#${f.body.toString(16).padStart(6, '0')}"></button>`).join('')}
    </div>
    <div class="pick-label">목도리</div>
    <div class="row-picks" id="scarf-row">
      ${SCARF_COLORS.map((c, i) => `<button type="button" class="swatch ${i === myStyleState.scarf ? 'on' : ''}" data-scarf="${i}" style="--sw:#${c.toString(16).padStart(6, '0')}"></button>`).join('')}
    </div>
    <div class="pick-label">액세서리</div>
    <div class="row-picks wrap" id="hat-row">
      ${HAT_TYPES.map((h, i) => `<button type="button" class="chip-pick ${i === myStyleState.hat ? 'on' : ''}" data-hat="${i}">${species === 'deer' ? HAT_NAMES_DEER[h] : HAT_NAMES[h]}</button>`).join('')}
    </div>
    <div class="pick-label">지금 함께 꾸미는 밤비 <em id="who-count">1</em></div>
    <div class="who-list" id="who-list2"></div>
  `;
  whoBody.querySelector('#who-shuffle').addEventListener('click', () => {
    myStyleState = randomStyle(myStyleState.species);
    paintWho();
    applyMyStyle();
  });
  whoBody.querySelectorAll('[data-species]').forEach((b) => b.addEventListener('click', () => {
    myStyleState.species = b.dataset.species; paintWho(); applyMyStyle();
  }));
  whoBody.querySelectorAll('[data-fur]').forEach((b) => b.addEventListener('click', () => {
    myStyleState.fur = Number(b.dataset.fur); paintWho(); applyMyStyle();
  }));
  whoBody.querySelectorAll('[data-scarf]').forEach((b) => b.addEventListener('click', () => {
    myStyleState.scarf = Number(b.dataset.scarf); paintWho(); applyMyStyle();
  }));
  whoBody.querySelectorAll('[data-hat]').forEach((b) => b.addEventListener('click', () => {
    myStyleState.hat = Number(b.dataset.hat); paintWho(); applyMyStyle();
  }));
  paintWhoList();
}

function paintWhoList() {
  const el = whoBody.querySelector('#who-list2') || whoList;
  if (!el) return;
  const rows = [{ id: myId, nick: myNick, me: true, style: myStyleState }];
  others.forEach((a) => rows.push({ id: a.id, nick: a.nick, me: false, style: a.style }));
  el.innerHTML = rows.map((r) => `
    <div class="who-row ${r.me ? 'me' : ''}">
      <span class="dot" style="--sw:${r.me ? '#ffd479' : '#9fd8ff'}"></span>
      <b>${escapeHtml(r.nick)}</b>${r.me ? '<i>나</i>' : ''}
    </div>`).join('');
  const c = whoBody.querySelector('#who-count');
  if (c) c.textContent = String(rows.length);
}

let myDeerRoot = deer.root;
function applyMyStyle() {
  const nd = buildPet(myStyleState);
  nd.root.position.copy(deer.root.position);
  nd.root.rotation.copy(deer.root.rotation);
  scene.add(nd.root);
  scene.remove(myDeerRoot);
  myDeerRoot = nd.root;
  // 기존 deer 객체를 새로 교체
  Object.assign(deer, nd);
  deer.root = nd.root;
  try { localStorage.setItem('wt_style', JSON.stringify(myStyleState)); } catch (e) {}
  paintOnline();
  rtHello();
}

whoClose.addEventListener('click', closeWho);
whoSheet.addEventListener('click', (e) => { if (e.target === whoSheet) closeWho(); });
whoSave.addEventListener('click', () => {
  const n = (whoNick.value || '').trim().slice(0, 12);
  if (n) {
    myNick = n;
    try { localStorage.setItem('wt_nick', n); } catch (e) {}
  }
  rtHello();
  paintWhoList();
  closeWho();
});

onlinePill.addEventListener('click', openWho);
ornPill.addEventListener('click', openList);
btnTree.addEventListener('click', (e) => { e.stopPropagation(); openDeco(); });

function closeTopSheet() {
  if (memoPop.classList.contains('open')) { closeMemo(); return; }
  if (decoSheet.classList.contains('open')) { closeDeco(); return; }
  if (listSheet.classList.contains('open')) { closeList(); return; }
  if (whoSheet.classList.contains('open')) { closeWho(); return; }
}

/* ------------------------------------------------------------------ 실시간 (Supabase Realtime) */
const myId = 'wt' + Math.random().toString(36).slice(2, 10);
const RT_TOPIC = 'realtime:winter-tree-room';
const RT_URL = 'wss://poqisxptpkuurzfhsalm.supabase.co/realtime/v1/websocket?apikey=' + encodeURIComponent(SB_KEY) + '&vsn=1.0.0';

let rtWs = null;
let rtJoined = false;
let rtAttempts = 0;
let rtHb = 0;
let rtPosTimer = 0;
let rtHbTimer = 0;
let rtRetryTimer = 0;
let rtStopped = false;
let rtRefSeq = 0;

const roster = new Map();  // key -> { nick, style }
const others = new Map();  // id -> avatar

function rtSend(obj) {
  if (!rtWs || rtWs.readyState !== 1) return false;
  try { rtWs.send(JSON.stringify(obj)); return true; } catch (e) { return false; }
}

function rtConnect() {
  if (rtStopped) return;
  try {
    rtWs = new WebSocket(RT_URL);
  } catch (e) {
    scheduleRtRetry();
    return;
  }
  rtWs.onopen = () => {
    rtSend({
      topic: RT_TOPIC,
      event: 'phx_join',
      payload: {
        config: {
          broadcast: { ack: false, self: false },
          presence: { key: myId },
          postgres_changes: [],
          private: false,
        },
        access_token: SB_KEY,
      },
      ref: 'join',
    });
  };
  rtWs.onmessage = (ev) => {
    let msg;
    try { msg = JSON.parse(ev.data); } catch (e) { return; }
    handleRt(msg);
  };
  rtWs.onclose = () => {
    rtJoined = false;
    clearInterval(rtHbTimer);
    clearInterval(rtPosTimer);
    roster.clear();
    clearOthers();
    paintOnline();
    scheduleRtRetry();
  };
  rtWs.onerror = () => {};
}

function scheduleRtRetry() {
  if (rtStopped) return;
  clearTimeout(rtRetryTimer);
  if (rtAttempts >= 5) { paintOnline(); return; }
  rtAttempts += 1;
  rtRetryTimer = setTimeout(() => rtConnect(), 2500 * rtAttempts);
}

function handleRt(msg) {
  if (!msg || typeof msg !== 'object') return;
  if (msg.event === 'phx_reply' && msg.ref === 'join') {
    if (msg.payload && msg.payload.status === 'ok') {
      rtJoined = true;
      rtAttempts = 0;
      startRtTimers();
      rtTrackPresence();
      rtHello();
      paintOnline();
    } else {
      try { rtWs.close(); } catch (e) {}
    }
    return;
  }
  if (msg.event === 'presence_state') { syncPresence(msg.payload); return; }
  if (msg.event === 'presence_diff') { diffPresence(msg.payload); return; }
  if (msg.event === 'broadcast' && msg.payload && msg.payload.event) {
    const ev = msg.payload.event;
    const p = msg.payload.payload || {};
    if (!p || p.id === myId) return;
    if (ev === 'hello') {
      const st = normalizeStyle(p.style);
      setRoster(p.id, p.nick, st);
      ensureAvatar(p.id, p.nick || '밤비', st);
    } else if (ev === 'pos') {
      handlePos(p);
    } else if (ev === 'remove' && p.id != null) {
      removeFromTree(p.id);
    } else if (ev === 'ornament' && p.ornament) {
      const item = parseRow(p.ornament);
      if (addToTree(item, true)) {
        toast(`${item.nickname || '어떤 밤비'}님이 오너먼트를 달았어요 🎄`, 2600);
        const rec = world.tree.ornaments[world.tree.ornaments.length - 1];
        if (rec) burst(new THREE.Vector3(rec.slotX, rec.slotY, rec.slotZ).add(world.tree.pos), 22, 2.2, 1.6);
      }
    }
    return;
  }
}

function startRtTimers() {
  clearInterval(rtHbTimer);
  clearInterval(rtPosTimer);
  rtHbTimer = setInterval(() => {
    beforeHeartbeat();
    rtSend({ topic: 'phoenix', event: 'heartbeat', payload: {}, ref: 'hb' + (++rtRefSeq) });
  }, 25000);
  rtPosTimer = setInterval(broadcastPos, 130);
}

function beforeHeartbeat() {
  if (!rtJoined) return;
  rtTrackPresence();
}

function rtTrackPresence() {
  rtSend({
    topic: RT_TOPIC,
    event: 'presence',
    payload: { type: 'presence', event: 'track', payload: { id: myId, nick: myNick, style: myStyleState } },
    ref: null,
  });
}

function rtHello() {
  if (!rtJoined) return;
  rtSend({
    topic: RT_TOPIC,
    event: 'broadcast',
    payload: { type: 'broadcast', event: 'hello', payload: { id: myId, nick: myNick, style: myStyleState } },
    ref: null,
  });
  rtTrackPresence();
  paintWhoList();
}

function broadcast(event, payload) {
  if (!rtJoined) return;
  rtSend({
    topic: RT_TOPIC,
    event: 'broadcast',
    payload: { type: 'broadcast', event, payload: { id: myId, ...payload } },
    ref: null,
  });
}

function broadcastPos() {
  if (!rtJoined || document.hidden) return;
  const act = state.mode === 'ride' ? 'ride' : roast.active ? 'roast' : player.moving ? 'walk' : 'idle';
  broadcast('pos', {
    nick: myNick,
    style: myStyleState,
    x: +player.pos.x.toFixed(2),
    y: +player.pos.y.toFixed(2),
    z: +player.pos.z.toFixed(2),
    yaw: +player.yaw.toFixed(2),
    act,
  });
}

function syncPresence(payload) {
  if (!payload || typeof payload !== 'object') return;
  const seen = new Set();
  for (const key of Object.keys(payload)) {
    const meta = payload[key] && payload[key].metas && payload[key].metas[0];
    if (!meta) continue;
    const id = meta.id || key;
    if (id === myId) continue;
    seen.add(id);
    const st = normalizeStyle(meta.style);
    setRoster(id, meta.nick, st);
    ensureAvatar(id, meta.nick || '밤비', st);
  }
  for (const id of [...others.keys()]) if (!seen.has(id)) removeAvatar(id);
  paintOnline();
}

function diffPresence(payload) {
  if (!payload) return;
  const joins = payload.joins || {};
  const leaves = payload.leaves || {};
  for (const key of Object.keys(joins)) {
    const meta = joins[key] && joins[key].metas && joins[key].metas[0];
    if (!meta) continue;
    const id = meta.id || key;
    if (id === myId) continue;
    const st = normalizeStyle(meta.style);
    setRoster(id, meta.nick, st);
    ensureAvatar(id, meta.nick || '밤비', st);
  }
  for (const key of Object.keys(leaves)) {
    const meta = leaves[key] && leaves[key].metas && leaves[key].metas[0];
    const id = meta && meta.id ? meta.id : key;
    if (id === myId) continue;
    roster.delete(id);
    removeAvatar(id);
  }
  paintOnline();
}

function setRoster(id, nick, style) {
  roster.set(id, { nick: nick || '밤비', style: normalizeStyle(style) });
}

function paintOnline() {
  const n = Math.max(1, roster.size + 1);
  if (onlineCount) onlineCount.textContent = String(n);
  onlinePill.classList.toggle('offline', !rtJoined);
  onlinePill.title = rtJoined ? '함께 꾸미는 밤비 목록' : '지금은 혼자 꾸미는 중이에요';
  paintWhoList();
}

/* ---- 다른 밤비 아바타 ---- */
function makeLabel(text) {
  const c = document.createElement('canvas');
  c.width = 320; c.height = 84;
  const g = c.getContext('2d');
  g.clearRect(0, 0, c.width, c.height);
  const label = String(text || '밤비').slice(0, 12);
  g.font = '600 34px "Jua", "Apple SD Gothic Neo", system-ui, sans-serif';
  const w = Math.min(c.width - 12, g.measureText(label).width + 44);
  g.fillStyle = 'rgba(9,16,30,.62)';
  g.beginPath();
  g.roundRect((c.width - w) / 2, 12, w, 56, 26);
  g.fill();
  g.strokeStyle = 'rgba(200,225,255,.35)';
  g.lineWidth = 2;
  g.stroke();
  g.fillStyle = '#eef6ff';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(label, c.width / 2, 41);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
  sp.scale.set(2.9, 0.76, 1);
  return sp;
}

function ensureAvatar(id, nick, style) {
  if (id === myId) return null;
  let a = others.get(id);
  const key = styleKey(style);
  if (a) {
    a.last = performance.now();
    if (nick && nick !== a.nick) {
      a.nick = nick;
      a.root.remove(a.label);
      a.label = makeLabel(nick);
      a.label.position.y = 2.15;
      a.root.add(a.label);
    }
    if (key !== a.styleKey) {
      const nd = buildPet(style);
      nd.root.position.copy(a.root.position);
      nd.root.rotation.copy(a.root.rotation);
      scene.add(nd.root);
      scene.remove(a.root);
      a.root = nd.root;
      a.deer = nd;
      a.styleKey = key;
      a.style = style;
      a.label = makeLabel(a.nick);
      a.label.position.y = 2.15;
      a.root.add(a.label);
    }
    return a;
  }
  const d = buildPet(style);
  const root = d.root;
  root.position.set(
    (Math.random() - 0.5) * 4,
    groundHeight(0, 4) + 0.01,
    4 + (Math.random() - 0.5) * 4
  );
  scene.add(root);
  const label = makeLabel(nick);
  label.position.y = 2.15;
  root.add(label);
  a = {
    id, nick: nick || '밤비', style, styleKey: key,
    root, deer: d, label,
    target: root.position.clone(),
    yaw: 0, act: 'idle', last: performance.now(),
    moving: false, speed: 0,
  };
  others.set(id, a);
  paintOnline();
  return a;
}

function removeAvatar(id) {
  const a = others.get(id);
  if (!a) return;
  scene.remove(a.root);
  others.delete(id);
  paintOnline();
}

function clearOthers() {
  others.forEach((a) => scene.remove(a.root));
  others.clear();
  paintOnline();
}

function handlePos(p) {
  if (typeof p.x !== 'number' || typeof p.z !== 'number') return;
  const style = normalizeStyle(p.style);
  const a = ensureAvatar(p.id, p.nick || (roster.get(p.id) || {}).nick || '밤비', style);
  if (!a) return;
  a.last = performance.now();
  a.target.set(p.x, typeof p.y === 'number' ? p.y : groundHeight(p.x, p.z), p.z);
  a.targetYaw = typeof p.yaw === 'number' ? p.yaw : a.yaw;
  a.act = p.act || 'idle';
}

/* 오래된 아바타 정리 */
setInterval(() => {
  const now = performance.now();
  let changed = false;
  for (const [id, a] of others) {
    if (now - a.last > 12000) { removeAvatar(id); roster.delete(id); changed = true; }
  }
  if (changed) paintOnline();
}, 4000);

/* ------------------------------------------------------------------ 상황 버튼 */
function hideContext(id) { if (id) id.classList.remove('show'); }
function hideContexts() {
  [ctxFire, ctxSled, ctxSign, ctxMusic].forEach((el) => el && el.classList.remove('show'));
}

function contextAction() {
  if (roast.active) { finishRoast(false); return; }
  if (dist2(player.pos, world.firePos) < 5.4) { startRoast(); return; }
  if (world.sled.group.visible && dist2(player.pos, world.sled.pos) < 4.2) { startSled(); return; }
  if (dist2(player.pos, world.interactives.sign.pos) < 4.2) { openList(); return; }
  if (dist2(player.pos, world.gramophone.pos) < 3.4) { toggleMusic(); return; }
}

function updateContextUI() {
  if (state.intro) { hideContexts(); return; }
  const nearFire = dist2(player.pos, world.firePos) < 5.4;
  const nearSled = world.sled.group.visible && dist2(player.pos, world.sled.pos) < 4.2;
  const nearSign = dist2(player.pos, world.interactives.sign.pos) < 4.2;
  const nearMusic = dist2(player.pos, world.gramophone.pos) < 3.4;
  const free = !state.riding && !roast.active;

  if (roast.active) ctxFire.classList.add('show');
  else if (nearFire && free) {
    ctxFire.classList.add('show');
    ctxFire.querySelector('.lbl').textContent = '마시멜로 굽기';
  } else hideContext(ctxFire);

  if (nearSled && free) ctxSled.classList.add('show'); else hideContext(ctxSled);
  if (nearSign && free) ctxSign.classList.add('show'); else hideContext(ctxSign);
  if (nearMusic && free) {
    ctxMusic.classList.add('show');
    ctxMusic.querySelector('.lbl').textContent = musicOn ? '음악 끄기' : '축음기 켜기';
  } else hideContext(ctxMusic);
}

ctxFire.addEventListener('click', (e) => {
  e.stopPropagation();
  if (roast.active) finishRoast(false);
  else startRoast();
});
ctxSled.addEventListener('click', (e) => { e.stopPropagation(); startSled(); });
ctxSign.addEventListener('click', (e) => { e.stopPropagation(); openList(); });
btnSnow.addEventListener('click', (e) => { e.stopPropagation(); throwSnowball(); });

/* ------------------------------------------------------------------ 이동 */
function updatePlayer(dt, t) {
  if (state.intro) {
    deer.root.position.copy(player.pos);
    animateDeer(deer, dt, t, { moving: false, speed: 0 });
    return;
  }
  if (state.mode === 'ride') {
    animateDeer(deer, dt, t, { moving: false, speed: 0, riding: true });
    return;
  }

  let ix = 0, iy = 0;
  if (stick.id !== null || Math.abs(stick.x) + Math.abs(stick.y) > 0.01) { ix = stick.x; iy = stick.y; }
  if (keys.left) ix -= 1;
  if (keys.right) ix += 1;
  if (keys.up) iy -= 1;
  if (keys.down) iy += 1;

  let mag = Math.hypot(ix, iy);
  if (mag > 1) { ix /= mag; iy /= mag; mag = 1; }
  if (state.mode === 'roast') { ix = 0; iy = 0; mag = 0; }

  const fx = -Math.sin(view.yaw), fz = -Math.cos(view.yaw);
  const rx = Math.cos(view.yaw), rz = -Math.sin(view.yaw);

  let mx = fx * (-iy) + rx * ix;
  let mz = fz * (-iy) + rz * ix;
  const ml = Math.hypot(mx, mz);
  player.moving = ml > 0.06;
  if (player.moving) {
    mx /= ml; mz /= ml;
    player.targetYaw = Math.atan2(mx, mz);
    player.speed = lerp(player.speed, 4.3 * mag, 1 - Math.exp(-10 * dt));
    player.pos.x += mx * player.speed * dt;
    player.pos.z += mz * player.speed * dt;
    const rad = Math.hypot(player.pos.x, player.pos.z + 4);
    if (rad > 46) {
      const k = 46 / rad;
      player.pos.x *= k;
      player.pos.z = (player.pos.z + 4) * k - 4;
    }
  } else {
    player.speed = lerp(player.speed, 0, 1 - Math.exp(-12 * dt));
  }

  player.yaw = angleLerp(player.yaw, player.targetYaw, 1 - Math.exp(-12 * dt));
  player.baseY = groundHeight(player.pos.x, player.pos.z);
  player.pos.y = player.baseY;
  deer.root.position.copy(player.pos);
  deer.root.rotation.y = player.yaw;
  deer.root.rotation.z = 0;
  animateDeer(deer, dt, t, {
    moving: player.moving, speed: player.speed,
    roasting: roast.active, throwing: state.throwT,
  });

  if (player.moving && Math.random() < dt * 5) {
    const p = player.pos.clone();
    p.y += 0.05;
    burst(p, 1, 0.7, 0.5);
  }
  if (state.throwT > 0) state.throwT = Math.max(0, state.throwT - dt);
  if (state.throwCooldown > 0) state.throwCooldown -= dt;
}

/* ------------------------------------------------------------------ 눈덩이 업데이트 */
function updateSnowballs(dt) {
  for (let i = snowballs.length - 1; i >= 0; i--) {
    const b = snowballs[i];
    b.life -= dt;
    b.vel.y -= 15 * dt;
    b.mesh.position.addScaledVector(b.vel, dt);
    b.mesh.rotation.x += dt * 6;
    b.mesh.rotation.z += dt * 4;

    const pos = b.mesh.position;
    let hitSomething = false;

    for (const s of world.snowmen) {
      if (s.cooldown > 0) continue;
      const headHit = pos.distanceTo(s.head) < 0.55 * s.scale;
      const bodyHit = pos.distanceTo(s.center) < 1.0 * s.scale;
      if (headHit || bodyHit) {
        s.hitT = 0.7;
        s.cooldown = 0.45;
        const pts = headHit ? 15 : 10;
        state.score += pts;
        floatText(`+${pts}`, headHit ? s.head : s.center);
        burst(pos.clone(), headHit ? 26 : 18, 3.6, 2.6);
        if (!state.firstHit) {
          state.firstHit = true;
          toast('명중! 눈사람이 휘청했어요 ❄️', 2200);
        } else if (headHit) {
          toast('정통으로 맞았어요! +15', 1400);
        }
        hitSomething = true;
        break;
      }
    }

    if (!hitSomething && pos.y <= groundHeight(pos.x, pos.z) + 0.12) {
      burst(pos.clone(), 10, 1.8, 1.6);
      hitSomething = true;
    }
    if (hitSomething || b.life <= 0) {
      scene.remove(b.mesh);
      snowballs.splice(i, 1);
    }
  }
}

/* ------------------------------------------------------------------ 다른 밤비 업데이트 */
function updateOthers(dt, t) {
  const now = performance.now();
  others.forEach((a) => {
    const before = a.root.position.clone();
    a.root.position.lerp(a.target, 1 - Math.exp(-9 * dt));
    const moved = before.distanceTo(a.root.position) / Math.max(dt, 1e-4);
    a.yaw = angleLerp(a.yaw, typeof a.targetYaw === 'number' ? a.targetYaw : a.yaw, 1 - Math.exp(-9 * dt));
    // pos 브로드캐스트의 yaw 를 따라간다
    a.root.rotation.y = a.yaw;
    a.moving = moved > 0.25;
    a.speed = lerp(a.speed, a.moving ? Math.min(moved, 5) : 0, 1 - Math.exp(-8 * dt));
    animateDeer(a.deer, dt, t, {
      moving: a.moving, speed: a.speed,
      riding: a.act === 'ride', roasting: a.act === 'roast',
    });
  });
}

/* ------------------------------------------------------------------ 카메라 */
function updateCamera(dt) {
  const targetPos = state.intro
    ? new THREE.Vector3(0, 5.0, -4)
    : player.pos.clone().add(new THREE.Vector3(0, 1.15, 0));

  if (state.intro) {
    view.target.lerp(targetPos, 1 - Math.exp(-2.2 * dt));
    view.yaw += dt * 0.06;
    view.pitch = lerp(view.pitch, 0.26, 1 - Math.exp(-2 * dt));
    view.dist = lerp(view.dist, 27, 1 - Math.exp(-2 * dt));
  } else if (!state.riding) {
    view.target.lerp(targetPos, 1 - Math.exp(-9 * dt));
  } else {
    view.target.lerp(targetPos, 1 - Math.exp(-10 * dt));
  }

  const cp = Math.cos(view.pitch);
  const desired = new THREE.Vector3(
    view.target.x + Math.sin(view.yaw) * cp * view.dist,
    view.target.y + Math.sin(view.pitch) * view.dist,
    view.target.z + Math.cos(view.yaw) * cp * view.dist
  );

  const gy = groundHeight(desired.x, desired.z) + 0.7;
  if (desired.y < gy) desired.y = gy;

  const k = state.started ? 1 - Math.exp(-6.5 * dt) : 1 - Math.exp(-2.4 * dt);
  camera.position.lerp(desired, k);
  camera.lookAt(view.target);
}

function snapCamera() {
  const cp = Math.cos(view.pitch);
  camera.position.set(
    view.target.x + Math.sin(view.yaw) * cp * view.dist,
    view.target.y + Math.sin(view.pitch) * view.dist,
    view.target.z + Math.cos(view.yaw) * cp * view.dist
  );
  camera.lookAt(view.target);
}

/* ------------------------------------------------------------------ 리사이즈 */
function onResize() {
  const w = window.innerWidth, h = window.innerHeight;
  camera.aspect = w / h;
  camera.fov = w / h < 0.72 ? 60 : 52;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  document.documentElement.toggleAttribute('data-wide', w >= 760);
}
window.addEventListener('resize', onResize);
window.addEventListener('orientationchange', () => setTimeout(onResize, 220));
onResize();

/* ------------------------------------------------------------------ 시작 */
function startTree() {
  if (state.started) return;
  state.started = true;
  state.intro = false;
  window.__wcPendingEnter = false;
  const n = (introNick && introNick.value ? introNick.value : '').trim().replace(/\s+/g, ' ').slice(0, 12);
  if (n) myNick = n;
  myStyleState = normalizeStyle(introStyle);
  applyMyStyle();
  try { localStorage.setItem('wt_nick', myNick); } catch (e) {}
  introEl.classList.add('hide');
  hud.classList.add('on');
  onResize();
  view.yaw = 0;
  view.pitch = 0.24;
  view.dist = 11.5;
  view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));
  snapCamera();
  try {
    const pref = localStorage.getItem('wt_music');
    if (pref !== '0') setMusic(true);
    else paintSound();
  } catch (_) {}
  setTimeout(() => hintEl.classList.add('show'), 700);
  setTimeout(() => hintEl.classList.remove('show'), 11000);
  setTimeout(() => toast('가운데 트리를 눌러 오너먼트를 달아 보세요 🎄', 3200), 1500);
  rtConnect();
}
window.__wcEnter = startTree;
if (window.__wcPendingEnter) startTree();

/* ------------------------------------------------------------------ 루프 */
stopAt(5);
const clock = new THREE.Clock();
let elapsed = 0;
let uiTick = 0;

renderer.setAnimationLoop(() => {
  const dt = Math.min(0.05, clock.getDelta());
  if (MAX_FRAMES && ++frameCount > MAX_FRAMES) return;
  elapsed += dt;

  updatePlayer(dt, elapsed);
  updateRide(dt);
  updateRoast(dt);
  updateSnowballs(dt);
  updateParticles(dt);
  updateOthers(dt, elapsed);
  updateContextUI();
  updateCamera(dt);
  world.update(dt, elapsed, player.pos, camera.position);

  uiTick += dt;
  if (uiTick > 0.3) {
    uiTick = 0;
    btnSnow.classList.toggle('cool', state.throwCooldown > 0.02);
  }

  renderer.render(scene, camera);
});

document.addEventListener('visibilitychange', () => {
  if (!document.hidden) clock.getDelta();
});

/* ------------------------------------------------------------------ 시작 시 데이터 */
let introStyle = { ...myStyle };

function paintCharRow() {
  if (!charRow) return;
  charRow.innerHTML = '';
  const cards = PRESETS.slice();
  for (const p of cards) {
    const st = normalizeStyle(p);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'char-card' + (styleKey(st) === styleKey(introStyle) ? ' on' : '');
    b.innerHTML = `<img class="char-thumb" src="assets/thumb_${p.species}.png" alt="${p.label}" width="60" height="60" draggable="false">`;
    b.addEventListener('click', () => { introStyle = st; paintCharRow(); });
    charRow.appendChild(b);
  }
}
if (charShuffle) {
  charShuffle.addEventListener('click', () => {
    const sp = SPECIES[Math.floor(Math.random() * SPECIES.length)];
    introStyle = randomStyle(sp);
    paintCharRow();
  });
}

stopAt(3);
buildPickers();
paintPicks();
paintCounts();
paintCharRow();
if (!SKIP.has('orn')) loadOrnaments();
stopAt(4);
if (introNick) {
  introNick.value = '';
  introNick.addEventListener('input', () => {
    const v = introNick.value.trim().slice(0, 12);
    if (v) myNick = v;
  });
}

/* ------------------------------------------------------------------ 테스트용 훅 */
window.__WT = {
  player, state, world, view, camera, scene, renderer, deer, roast, ride,
  others, roster, ornamentList,
  myId,
  teleport(x, z) {
    player.pos.set(x, groundHeight(x, z), z);
    player.baseY = groundHeight(x, z);
    deer.root.position.copy(player.pos);
    view.target.copy(player.pos).add(new THREE.Vector3(0, 1.15, 0));
    hideContexts();
    snapCamera();
  },
  throwSnowball, startRoast, finishRoast, startSled, openDeco, closeDeco, openList, openMemo, openWho,
  toggleMusic, snapCamera,
  setNick(n) { myNick = String(n).slice(0, 12); if (whoNick) whoNick.value = myNick; rtHello(); },
  getNick: () => myNick,
  getStyle: () => ({ ...myStyleState }),
  setStyle(s) { myStyleState = normalizeStyle(s); applyMyStyle(); paintCharRow(); },
  ready: true,
  isRealtime: () => rtJoined,
  rt: () => ({ joined: rtJoined, others: others.size, roster: roster.size }),
  addTestOrnament(item) {
    const it = parseRow({ ...item, id: item.id || 'test-' + Date.now(), created_at: new Date().toISOString() });
    addToTree(it, true);
    return it;
  },
};
