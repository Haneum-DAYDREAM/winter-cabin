# -*- coding: utf-8 -*-
# am109 main.js 패치
p = '/workspace/work/haneum-winter-cabin-git/main.js'
s = open(p, encoding='utf-8').read()

def rep(old, new, cnt=1):
    global s
    c = s.count(old)
    assert c == cnt, ('COUNT %d != %d :: %s' % (c, cnt, old[:100]))
    s = s.replace(old, new)

# ============ 1) 핀치 줌 중·직후 1손가락 회전 차단 (#6)
rep("""let pinchStart = 0;
let pinchDist = 0;
let tapStart = 0;""",
"""let pinchStart = 0;
let pinchDist = 0;
let tapStart = 0;
/* 📱 am109 #6 — 두 손가락 핀치 줌 중·종료 직후(쿨다운)에는 한 손가락 드래그로 카메라가 빙글빙글 돌지 않게 잠근다 */
let pinchHold = false;
let pinchCoolUntil = 0;
function pinchRotLocked() { return pinchHold || performance.now() < pinchCoolUntil; }""")

rep("""  if (e.pointerType !== 'mouse' && e.isPrimary && (pointers.size || pinchStart)) {
    pointers.clear(); pinchStart = 0; pinchDist = 0;
  }""",
"""  if (e.pointerType !== 'mouse' && e.isPrimary && (pointers.size || pinchStart)) {
    pointers.clear(); pinchStart = 0; pinchDist = 0; pinchHold = false;
  }""")

rep("""  } else if (pointers.size === 2) {
    /* 왼손이 조이스틱을 잡고 있으면 두 손가락은 '시선 회전'일 뿐 — 줌으로 보지 않는다.""",
"""  } else if (pointers.size === 2) {
    pinchHold = true;   // am109 #6 — 두 손가락이 닿는 순간부터 1손가락 회전 잠금
    /* 왼손이 조이스틱을 잡고 있으면 두 손가락은 '시선 회전'일 뿐 — 줌으로 보지 않는다.""")

rep("""    if (typeof JJIM_EGG !== 'undefined' && JJIM_EGG.active) return;
    /* 2026-12-14 윤승 님 — \"위로 시점올렸을때 바딕 비중을 줄이고 하늘이잘보이게\" →""",
"""    if (typeof JJIM_EGG !== 'undefined' && JJIM_EGG.active) return;
    if (pinchRotLocked()) return;   // am109 #6 — 핀치 줌 중·직후 1손가락 회전 차단
    /* 2026-12-14 윤승 님 — \"위로 시점올렸을때 바딕 비중을 줄이고 하늘이잘보이게\" →""")

rep("""    view.yaw -= dx * 0.0062;
    view.pitch = clamp(view.pitch + dy * 0.0042, -0.24, 1.2);
    if (dragMoved > 8) manualCamT = 1.4;
  } else if (pointers.size === 2 && pinchStart > 0""",
"""    view.yaw -= dx * 0.0062;
    view.pitch = clamp(view.pitch + dy * 0.0042, pitchMinNow(), 1.2);
    if (dragMoved > 8) manualCamT = 1.4;
  } else if (pointers.size === 2 && pinchStart > 0""")

rep("""  if (pointers.size === 0) {
    if (wasSingle && !state.intro && dragMoved < 9 && performance.now() - tapStart < 420 && e.type !== 'pointercancel' && e.type !== 'lostpointercapture') {
      handleTap(e.clientX, e.clientY);
    }
    pinchStart = 0;
  } else {
    pinchStart = 0;
  }""",
"""  if (pointers.size === 0) {
    if (wasSingle && !state.intro && dragMoved < 9 && performance.now() - tapStart < 420 && e.type !== 'pointercancel' && e.type !== 'lostpointercapture') {
      handleTap(e.clientX, e.clientY);
    }
    if (pinchHold) { pinchCoolUntil = performance.now() + 650; pinchHold = false; }   // am109 #6 — 핀치 직후 0.65초 회전 잠금
    pinchStart = 0;
  } else {
    pinchStart = 0;
  }""")

rep("""  if (typeof JJIM_EGG !== 'undefined' && JJIM_EGG.active) return;   // 🥚 am58 #7 — 계란 시퀀스 동안 시야 고정
  if (!hudDrag.active) {""",
"""  if (typeof JJIM_EGG !== 'undefined' && JJIM_EGG.active) return;   // 🥚 am58 #7 — 계란 시퀀스 동안 시야 고정
  if (pinchRotLocked()) return;   // am109 #6 — 핀치 줌 중·직후 HUD 드래그 회전도 차단
  if (!hudDrag.active) {""")

rep("""  view.yaw -= dx * 0.0062;
  view.pitch = clamp(view.pitch + dy * 0.0042, -0.24, 1.2);
  manualCamT = 1.4;
}
function hudDragUp(e) {""",
"""  view.yaw -= dx * 0.0062;
  view.pitch = clamp(view.pitch + dy * 0.0042, pitchMinNow(), 1.2);
  manualCamT = 1.4;
}
function hudDragUp(e) {""")

# ============ 2) 시선 상향 허용(1층 편백 매트 눕기 시 천장 보기) + 바닥 하한 가드 (#24·#27·#30)
rep("""function audioGuardWinner() {
  if (songPreviewActive) return 'preview';""",
"""/* 📷 am109 #24 — 1층 찜질방 편백 매트에 누웠을 때는 위(천장·벽걸이 TV)를 볼 수 있게 pitch 하한을 크게 연다 */
function pitchMinNow() {
  try { if (state.inCabin && !state.inAttic && state.roomPose === 'jjimmat' && state._jjimCabin) return -1.15; } catch (e) {}
  return -0.24;
}
/* 📺 am109 #1·#22·#23 — 1층 찜질방 별관 벽걸이 TV: 광장 전광판과 '선택된 채널'만 연동, 재생은 이 TV 따로 */
const ANNEX_TV = { on: false, idx: -1, video: null, tex: null };
function annexTvAudible() { const a = ANNEX_TV; return !!(a.on && a.video && !a.video.paused && !a.video.muted); }
function annexTvStop() {
  const a = ANNEX_TV; a.on = false;
  if (a.video) { try { a.video.pause(); } catch (e) {} try { a.video.removeAttribute('src'); a.video.load(); } catch (e) {} if (a.video.parentNode) a.video.parentNode.removeChild(a.video); }
  a.video = null; a.idx = -1;
  try { if (a.tex) { a.tex.dispose(); a.tex = null; } } catch (e) {}
  const wt = world.cabinJjimTv; if (wt) { try { wt.mat.map = wt.tex; wt.mat.needsUpdate = true; } catch (e) {} }
  try { audioExclusiveHardGuard(); } catch (e) {}
}
function annexTvStart(idx) {
  const wt = world.cabinJjimTv; const ch = (typeof TV_CHANNELS !== 'undefined') ? TV_CHANNELS[idx] : null;
  if (!wt || !ch || !ch.src) return false;
  if (ANNEX_TV.video) { try { ANNEX_TV.video.pause(); } catch (e) {} if (ANNEX_TV.video.parentNode) ANNEX_TV.video.parentNode.removeChild(ANNEX_TV.video); ANNEX_TV.video = null; }
  if (ANNEX_TV.tex) { try { ANNEX_TV.tex.dispose(); } catch (e) {} ANNEX_TV.tex = null; }
  const v = document.createElement('video');
  v.src = ch.src; v.loop = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', '');
  v.muted = false; v.defaultMuted = false; v.volume = 0.6; v.preload = 'auto'; v.crossOrigin = 'anonymous';
  v.setAttribute('aria-hidden', 'true'); v.style.cssText = 'position:fixed;left:0;top:0;width:2px;height:2px;opacity:0.001;pointer-events:none;z-index:-1;';
  document.body.appendChild(v);
  ANNEX_TV.video = v; ANNEX_TV.idx = idx; ANNEX_TV.on = true;
  const attach = () => {
    if (ANNEX_TV.video !== v || v.readyState < 2) return;
    if (ANNEX_TV.tex) { const old = ANNEX_TV.tex; ANNEX_TV.tex = null; try { old.dispose(); } catch (e) {} }
    try {
      const vt = new THREE.VideoTexture(v); vt.colorSpace = THREE.SRGBColorSpace; vt.minFilter = THREE.LinearFilter; vt.magFilter = THREE.LinearFilter; vt.generateMipmaps = false;
      ANNEX_TV.tex = vt; wt.mat.map = vt; wt.mat.needsUpdate = true;
    } catch (e) {}
  };
  v.addEventListener('loadeddata', attach); v.addEventListener('canplay', attach); v.addEventListener('playing', attach);
  try { v.play().catch(() => {}); } catch (e) {}
  try { audioExclusiveHardGuard(); } catch (e) {}
  return true;
}
function annexTvSync() {
  const wt = world.cabinJjimTv; if (!wt) return;
  const idx = (typeof tv !== 'undefined' && tv.idx != null) ? tv.idx : 0;
  if (wt.idx !== idx) { try { wt.setChannel(idx, (typeof TV_CHANNELS !== 'undefined') ? TV_CHANNELS[idx] : null); } catch (e) {} }
  if (ANNEX_TV.on && ANNEX_TV.idx !== idx) { annexTvStart(idx); }   // 채널이 바뀌면 이 TV 도 새 채널을 자기 재생 위치(처음)부터
  if (ANNEX_TV.on && !(state.inCabin && !state.inAttic)) annexTvStop();   // 별관을 벗어나면 끈다
}
function audioGuardWinner() {
  if (songPreviewActive) return 'preview';""")

rep("""    const r = world && world.roomTV;
    if (r && r.video && !r.muted) return 'roomTV';
    return bgmWanted ? 'bgm' : 'none';""",
"""    const r = world && world.roomTV;
    if (r && r.video && !r.muted) return 'roomTV';
    if (annexTvAudible()) return 'annexTv';   // am109 #23 — 별관 TV 소리 (노래방이 있으면 위의 'karaoke' 가 이기고, 둘 다 들리게 그대로 둔다)
    return bgmWanted ? 'bgm' : 'none';""")

rep("""  try { (tv.els || []).forEach((e) => { if (e) s.add(e); }); } catch (e) {}
  try { if (typeof atticCarolAudio !== 'undefined' && atticCarolAudio) s.add(atticCarolAudio); } catch (e) {}   // am101 #21 — 다락방 전용 연주곡(정상 소스)""",
"""  try { (tv.els || []).forEach((e) => { if (e) s.add(e); }); } catch (e) {}
  try { if (ANNEX_TV.video) s.add(ANNEX_TV.video); } catch (e) {}   // am109 #23 — 별관 TV 는 정상 소스 (stray 아님)
  try { if (typeof atticCarolAudio !== 'undefined' && atticCarolAudio) s.add(atticCarolAudio); } catch (e) {}   // am101 #21 — 다락방 전용 연주곡(정상 소스)""")

rep("""  try { (tv.els || []).forEach((e, i) => { if (agElAudible(e)) out.push('tv:' + i); }); } catch (e) {}""",
"""  try { (tv.els || []).forEach((e, i) => { if (agElAudible(e)) out.push('tv:' + i); }); } catch (e) {}
  try { if (annexTvAudible()) out.push('annexTV'); } catch (e) {}""")

# ============ 3) 별관 카메라 가둠 해제 (#20·#37) — 바닥 하한만
rep("""  const tx = view.target.x, ty = view.target.y, tz = view.target.z;
  const m = 0.45;
  const bx0 = z.x0 + m, bx1 = z.x1 - m, bz1 = z.z1 - m;
  /* 아치 통로 쪽이면 북쪽 여유를 연속적으로 열어 준다 (z0+1.2 에서 닫히기 시작 → z0-0.1 에서 완전히 열림) */
  const openK = clamp((z.z0 + 1.2 - pz) / 1.3, 0, 1);
  const bz0 = (z.z0 + m) * (1 - openK) + (z.z0 - 4.5) * openK;
  const dx = desired.x - tx, dz = desired.z - tz;
  let s = 1;
  if (dx > 1e-3) s = Math.min(s, (bx1 - tx) / dx); else if (dx < -1e-3) s = Math.min(s, (bx0 - tx) / dx);
  if (dz > 1e-3) s = Math.min(s, (bz1 - tz) / dz); else if (dz < -1e-3) s = Math.min(s, (bz0 - tz) / dz);
  if (!isFinite(s)) s = 1;
  s = Math.max(0.12, Math.min(1, s));
  const hdWanted = Math.hypot(dx, dz);
  const dist = Math.hypot(hdWanted, desired.y - ty);
  const hd = hdWanted * s;
  const vv = Math.sqrt(Math.max(0.01, dist * dist - hd * hd));
  const maxY = OY + z.ceilY - 0.55;
  const ny = Math.min(maxY, ty + vv);
  const nh = hdWanted || 1;
  desired.set(tx + (dx / nh) * hd, ny, tz + (dz / nh) * hd);
  void px;
  return desired;
}""",
"""  /* ♨ am109 #20·#37 — 별관 전용 x/z/천장 가둠 해제(본홀·다락방처럼 자유 카메라 · 외벽은 BackSide 로 바깥에서 투명).
     바닥 아래 관통만 막는다(최소 높이 OY+0.55). 예전 am108 #29 의 '높이를 올려 탑뷰' 로직은 완전히 제거. */
  desired.y = Math.max(desired.y, OY + 0.55);
  void px; void pz; void z;
  return desired;
}""")

# global floor clamp in updateCamera + snapCamera
rep("""  const k = state.started ? 1 - Math.exp(-6.5 * dt) : 1 - Math.exp(-2.4 * dt);
  camera.position.lerp(desired, k);
  camera.lookAt(view.target);""",
"""  /* am109 #27 — 오두막(1층 본홀·별관·2층 다락방)에서 카메라가 바닥 아래로 절대 내려가지 않게 최종 위치에 하한 가드 */
  if (state.inCabin) {
    const _fmin = (state.inAttic ? (world.atticOriginY || 220) : (world.roomOriginY || 120)) + 0.55;
    if (desired.y < _fmin) desired.y = _fmin;
  }
  const k = state.started ? 1 - Math.exp(-6.5 * dt) : 1 - Math.exp(-2.4 * dt);
  camera.position.lerp(desired, k);
  if (state.inCabin) {
    const _fmin2 = (state.inAttic ? (world.atticOriginY || 220) : (world.roomOriginY || 120)) + 0.55;
    if (camera.position.y < _fmin2) camera.position.y = _fmin2;
  }
  camera.lookAt(view.target);""")

rep("""  /* am39 — 실내 카메라 벽 클램프 제거 (롤백). am56 — 코타츠 착석 포즈만 실내 클램프 */
  if (kotatsuSeatActive()) clampAtticKotatsuCam(camera.position);""",
"""  /* am39 — 실내 카메라 벽 클램프 제거 (롤백). am56 — 코타츠 착석 포즈만 실내 클램프 */
  if (kotatsuSeatActive()) clampAtticKotatsuCam(camera.position);
  /* am109 #27 — 오두막(1·2층) 카메라 바닥 하한 가드 */
  if (state.inCabin) {
    const _sfmin = (state.inAttic ? (world.atticOriginY || 220) : (world.roomOriginY || 120)) + 0.55;
    if (camera.position.y < _sfmin) camera.position.y = _sfmin;
  }""")

# snapCamera needs lookAt after clamp: adjust order
rep("""  if (kotatsuSeatActive()) clampAtticKotatsuCam(camera.position);
  /* am109 #27 — 오두막(1·2층) 카메라 바닥 하한 가드 */
  if (state.inCabin) {
    const _sfmin = (state.inAttic ? (world.atticOriginY || 220) : (world.roomOriginY || 120)) + 0.55;
    if (camera.position.y < _sfmin) camera.position.y = _sfmin;
  }
  clampCameraOffVoteBoard(camera.position, 1);
  camera.lookAt(view.target);""",
"""  if (kotatsuSeatActive()) clampAtticKotatsuCam(camera.position);
  /* am109 #27 — 오두막(1·2층) 카메라 바닥 하한 가드 */
  if (state.inCabin) {
    const _sfmin = (state.inAttic ? (world.atticOriginY || 220) : (world.roomOriginY || 120)) + 0.55;
    if (camera.position.y < _sfmin) camera.position.y = _sfmin;
  }
  clampCameraOffVoteBoard(camera.position, 1);
  if (state.inCabin) {
    const _sfmin2 = (state.inAttic ? (world.atticOriginY || 220) : (world.roomOriginY || 120)) + 0.55;
    if (camera.position.y < _sfmin2) camera.position.y = _sfmin2;
  }
  camera.lookAt(view.target);""")

# ============ 4) 1층 매트 눕기: TV 보이게 시야 + 좌표(베개 파묻힘) 보정 (#24·#21)
rep("""  state._prePosePos = { x: player.pos.x, z: player.pos.z };
  player.pos.set(m.x + (m.lie.xOff || 0), OY + m.lie.y, m.z + (m.lie.zOff || 0)); player.baseY = OY + m.lie.y;""",
"""  state._prePosePos = { x: player.pos.x, z: player.pos.z };
  /* am104/am109 — lie.xOff/zOff 는 매트 로컬 좌표(매트 yaw 로 회전해서 적용) */
  {
    const _lx = m.lie.xOff || 0, _lz = m.lie.zOff || 0, _lyw = (m.lie.yaw != null ? m.lie.yaw : 0);
    player.pos.set(m.x + _lx * Math.cos(_lyw) + _lz * Math.sin(_lyw), OY + m.lie.y, m.z - _lx * Math.sin(_lyw) + _lz * Math.cos(_lyw)); player.baseY = OY + m.lie.y;
  }""")

rep("""  view.yaw = Math.PI * 0.94; view.pitch = 0.42; view.dist = portrait ? 7.6 : 6.0;
  view.target.set(m.x, OY + 0.86, m.z);
  try { snapCamera(); } catch (e) {}
  try { toast('♨️ 편백 매트에 누웠어요 — 파릇한 편백 향이 솔솔~', 2200); } catch (e) {}""",
"""  /* am109 #24 — 편백 매트에 누우면 남쪽 벽걸이 TV(13.5, 4.8, 51.9)를 편하게 바라보는 시선 */
  view.yaw = Math.atan2(m.x - 13.5, m.z - 51.9); view.pitch = 0.06; view.dist = portrait ? 8.6 : 6.8;
  view.target.set(m.x, OY + 1.45, m.z);
  try { snapCamera(); } catch (e) {}
  try { toast('♨️ 편백 매트에 누웠어요 — 파릇한 편백 향이 솔솔~', 2200); } catch (e) {}""")

# ============ 5) 낚싯대 방향 반전 (#2)
rep("""    g.position.set(0.05, -0.12, 0.17); g.rotation.set(-1.02, 0.0, -0.26); g.visible = true;""",
"""    g.position.set(0.05, -0.12, 0.17); g.rotation.set(1.02, 0.0, -0.26); g.visible = true;   // am109 #2 — 낚싯대가 연못(앞쪽)을 향하도록 부호 반전""")
rep("""      av._iceRod.position.set(0.05, -0.12, 0.17); av._iceRod.rotation.set(-1.02, 0.0, -0.26); av._iceRod.visible = true;""",
"""      av._iceRod.position.set(0.05, -0.12, 0.17); av._iceRod.rotation.set(1.02, 0.0, -0.26); av._iceRod.visible = true;""")
import re as _re
_m = _re.search(r"function iceFishRodAnim\(\) \{.*?\n  g\.rotation\.x = rx;", s, _re.S)
assert _m, 'rod anim not found'
s = s.replace(_m.group(0), """function iceFishRodAnim() {
  const g = FISH_ROD.local;
  const rig = deer && deer.rig ? deer.rig : null;
  if (!g || !g.visible) { if (rig && state._rodLean) { try { rig.rotation.x = 0; } catch (e) {} state._rodLean = false; } return; }
  const ph = ICE_FISH.phase, t = ICE_FISH.t || 0;
  /* am109 #2 — 부호 반전: 휴식 +1.02(캐릭터 앞 연못 쪽) · 던지기 ① 뒤로 젖힘(-1.0) ② 앞으로 휘두름(+1.7) ③ 수면(+1.02) · 챔질 +1.85 */
  let rx = 1.02, rz = -0.26, py = -0.12, lean = 0;
  if (ph === 'cast') {
    const k = Math.min(1, t / 0.9);
    if (k < 0.30) { const a = k / 0.30; rx = 1.02 - a * 2.02; rz = -0.26 + a * 0.16; lean = -0.05 * a; }
    else if (k < 0.62) { const a = (k - 0.30) / 0.32; rx = -1.0 + a * 2.7; rz = -0.10 - a * 0.36; py = -0.12 + Math.sin(a * Math.PI) * 0.10; lean = -0.05 + a * 0.22; }
    else { const b = Math.min(1, (k - 0.62) / 0.38); rx = 1.7 - b * 0.68; rz = -0.46 + b * 0.20; lean = 0.17 * (1 - b); }
  } else if (ph === 'wait') {
    rx = 0.98 - Math.sin(t * 1.9) * 0.16; rz = -0.26 + Math.sin(t * 1.2 + 0.6) * 0.05; py = -0.12 + Math.sin(t * 1.9) * 0.02;
  } else if (ph === 'bite' || ph === 'timing') {
    rx = 0.94 - Math.sin(t * 38) * 0.14; rz = -0.26 + Math.sin(t * 46) * 0.06;
  } else if (ph === 'result') {
    const k = Math.min(1, t / 0.3);
    const lift = 1 - Math.pow(1 - k, 3);
    rx = 1.02 + lift * 0.83; rz = -0.26 - lift * 0.26; py = -0.12 + lift * 0.09; lean = -0.10 * lift;
  }
  g.rotation.x = rx;""")
_m2 = _re.search(r"      let rx = -1\.02, rz = -0\.26, py = -0\.12;.*?av\._iceRod\.rotation\.x = rx;", s, _re.S)
assert _m2, 'remote rod not found'
s = s.replace(_m2.group(0), """      let rx = 1.02, rz = -0.26, py = -0.12;
      if (av._iceCatchT != null) {
        av._iceCatchT += dt; const k = Math.min(1, av._iceCatchT / 0.3); const lift = 1 - Math.pow(1 - k, 3);
        rx = 1.02 + lift * 0.83; rz = -0.26 - lift * 0.26; py = -0.12 + lift * 0.09;
        if (av._iceCatchT > 1.7) av._iceCatchT = null;
      } else if (av._iceT < 0.9) {
        const k = av._iceT / 0.9;
        if (k < 0.30) { const a = k / 0.30; rx = 1.02 - a * 2.02; rz = -0.26 + a * 0.16; }
        else if (k < 0.62) { const a = (k - 0.30) / 0.32; rx = -1.0 + a * 2.7; rz = -0.10 - a * 0.36; py = -0.12 + Math.sin(a * Math.PI) * 0.10; }
        else { const b = (k - 0.62) / 0.38; rx = 1.7 - b * 0.68; rz = -0.46 + b * 0.20; }
      } else {
        const t = av._iceT - 0.9; rx = 0.98 - Math.sin(t * 1.9) * 0.16; rz = -0.26 + Math.sin(t * 1.2 + 0.6) * 0.05; py = -0.12 + Math.sin(t * 1.9) * 0.02;
      }
      av._iceRod.rotation.x = rx;""")
# ============ 6) 낚시 의자 착석 높이 + 지면 패드 반영 (#12·#13)
rep("""  const sy = groundHeight(st.x, st.z) + 0.68;
  player.pos.set(st.x + Math.sin(st.yaw) * 0.10, sy, st.z + Math.cos(st.yaw) * 0.10);""",
"""  const sy = groundHeight(st.x, st.z) + 0.40;   // am109 #12 — 좌판 윗면(0.46)에 몸이 딱 앉게 (기존 0.68 은 공중부양)
  player.pos.set(st.x + Math.sin(st.yaw) * 0.10, sy, st.z + Math.cos(st.yaw) * 0.10);""")

rep("""  } else if (state.outSeat != null && world.campStools && world.campStools[state.outSeat]) {""",
"""  } else if (state.fishSeat != null && world.iceFishing && world.iceFishing.seats && world.iceFishing.seats[state.fishSeat]) {
    /* 🎣 am109 #12 — 얼음 낚시 의자: 좌판 위(0.46)에 몸이 딱 앉게 (예전엔 지면 높이로 떨어져 시트를 관통) */
    player.baseY = groundHeight(player.pos.x, player.pos.z) + 0.40;
    deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
    deer.root.rotation.x = 0;
  } else if (state.outSeat != null && world.campStools && world.campStools[state.outSeat]) {""")

# ============ 7) 안마의자 착석 (ctxPose + 라벨 + 착석 토스트 + 진동) (#3)
rep("""    else if (state.inCabin && JJIM_ENABLED && world.cabinJjim && cabinJjimMatNearIdx(3.4) >= 0) { nextMode = 'jjimmat'; nextIdx = cabinJjimMatNearIdx(3.4); }
    /* 🛋️ am104 #76 — 1층 별관 찜질방(z >= zone.z0-0.3) 안에서는 본홀 소파/의자/침대 버튼이 거리만 보고 뜨지 않게 숨긴다 */
    else if (state.inCabin && !state.inAttic && world.cabinJjim && player.pos.z >= world.cabinJjim.zone.z0 - 0.3) { nextMode = 'none'; }""",
"""    else if (state.inCabin && JJIM_ENABLED && world.cabinJjim && cabinJjimMatNearIdx(3.4) >= 0) { nextMode = 'jjimmat'; nextIdx = cabinJjimMatNearIdx(3.4); }
    /* 💆 am109 #3 — 1층 별관 안마의자 2대: 가까이 가면 [💆 안마의자에 앉기] */
    else if (state.inCabin && !state.inAttic && cabinJjimMassageNearIdx(2.1) >= 0) { nextMode = 'mseat'; nextIdx = cabinJjimMassageNearIdx(2.1); }
    /* 🛋️ am104 #76 — 1층 별관 찔질방(z >= zone.z0-0.3) 안에서는 본홀 소파/의자/침대 버튼이 거리만 보고 뜨지 않게 숨긴다 */
    else if (state.inCabin && !state.inAttic && world.cabinJjim && player.pos.z >= world.cabinJjim.zone.z0 - 0.3) { nextMode = 'none'; }""".replace('찔질방', '찜질방'))

rep("""        else if (nextMode === 'jjimmat') { emoEl.textContent = '♨️'; lblEl.textContent = '편백 매트에 눕기'; }""",
"""        else if (nextMode === 'jjimmat') { emoEl.textContent = '♨️'; lblEl.textContent = '편백 매트에 눕기'; }
        else if (nextMode === 'mseat') { emoEl.textContent = '💆'; lblEl.textContent = '안마의자에 앉기'; }""")

rep("""/* ☁️ am62 — 1층 좌식 존 쿠션 4·빈백 2 앉기 (1인 전용 · 같은 1층 동기화 key 'cseat:idx') */
function _cabinCozySeats() { return (world.cabinCozy && world.cabinCozy.seats) ? world.cabinCozy.seats : []; }""",
"""/* ☁️ am62 — 1층 좌식 존 쿠션 4·빈백 2 앉기 (1인 전용 · 같은 1층 동기화 key 'cseat:idx') */
function _cabinCozySeats() { return (world.cabinCozy && world.cabinCozy.seats) ? world.cabinCozy.seats : []; }
/* 💆 am109 #3 — 1층 별관 안마의자(2대) 좌석 인덱스 찾기 + 근접 */
function _cabinJjimMassageSeats() { return _cabinCozySeats().filter((s2) => s2 && s2.kind === 'massage'); }
function cabinJjimMassageNearIdx(limit) {
  if (!state.inCabin || state.inAttic) return -1;
  const list = _cabinCozySeats(); let best = -1, bd = limit || 2.1;
  for (let i = 0; i < list.length; i++) {
    const s2 = list[i]; if (!s2 || s2.kind !== 'massage') continue;
    const d = dist2(player.pos, s2.pos);
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}""")

rep("""  const sy = world.roomOriginY + (s.seatY != null ? s.seatY : 0.34);
  state.roomPose = 'cseat';
  state._cabinSeatIdx = idx | 0;
  trackCabinClick(s.kind === 'beanbag' ? 'cabin_beanbag' : 'cabin_cushion');
  player.pos.set(s.x, sy, s.z);
  player.baseY = sy;
  player.yaw = s.yaw; player.targetYaw = s.yaw;
  deer.root.rotation.order = 'XYZ';
  deer.root.position.copy(player.pos);
  deer.root.rotation.set(0, s.yaw, 0);
  deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
  view.yaw = (s.camYaw != null) ? s.camYaw : (s.yaw + 0.50);
  view.pitch = 0.30;
  view.dist = (s.camDist != null) ? s.camDist : (portrait ? 11.5 : 9.0);   // am100 #7 — 쿠션별 카메라 거리(벽·코너 트리 밖으로 나가지 않게)
  view.target.set(s.x, sy + 0.72, s.z);
  try { snapCamera(); } catch (e) {}
  try { toast(s.kind === 'beanbag' ? '🫧 빈백에 폭신하게 앉았어요' : '☁️ 폭신한 쿠션에 앉았어요', 1900); } catch (e) {}""",
"""  const sy = world.roomOriginY + (s.seatY != null ? s.seatY : 0.34);
  state.roomPose = 'cseat';
  state._cabinSeatIdx = idx | 0;
  trackCabinClick(s.kind === 'beanbag' ? 'cabin_beanbag' : (s.kind === 'massage' ? 'cabin_massage' : 'cabin_cushion'));
  player.pos.set(s.x, sy, s.z);
  player.baseY = sy;
  player.yaw = s.yaw; player.targetYaw = s.yaw;
  deer.root.rotation.order = 'XYZ';
  deer.root.position.copy(player.pos);
  deer.root.rotation.set(0, s.yaw, 0);
  deer.root.scale.setScalar(deer.root.userData.baseScale || 0.82);
  view.yaw = (s.camYaw != null) ? s.camYaw : (s.yaw + 0.50);
  view.pitch = 0.30;
  view.dist = (s.camDist != null) ? s.camDist : (portrait ? 11.5 : 9.0);   // am100 #7 — 쿠션별 카메라 거리(벽·코너 트리 밖으로 나가지 않게)
  view.target.set(s.x, sy + 0.72, s.z);
  try { snapCamera(); } catch (e) {}
  /* ⚠ am109 #3 — 윤승 님 "안마의자멘트는 빼주고": 안마의자 착석 시에는 말풍선·토스트 멘트 없이 진동 모션만 */
  if (s.kind !== 'massage') { try { toast(s.kind === 'beanbag' ? '🫧 빈백에 폭신하게 앉았어요' : '☁️ 폭신한 쿠션에 앉았어요', 1900); } catch (e) {} }""")

# ctxPose tap: mseat handling — handlePoseTap sits via cabinSeatNearIdx(1.8): massage needs 2.1; modify seat branch
rep("""      const _chIdx = cabinHammockNearIdx(3.6);
      const _csIdx = cabinSeatNearIdx(1.8);""",
"""      const _chIdx = cabinHammockNearIdx(3.6);
      const _csmIdx = cabinJjimMassageNearIdx(2.1);
      const _csIdx = (_csmIdx >= 0) ? _csmIdx : cabinSeatNearIdx(1.8);""")

# main loop: massage occupancy + annexTvSync
rep("""  try { if (state.inCabin && !state.inAttic && world.cabinJjimWallTick) world.cabinJjimWallTick(dt); } catch (e) {}   // 🕰️ am104 #78 — 벽시계 KST·선풍기 날개""",
"""  /* 📺 am109 #22 — 별관 TV 대기 카드가 광장 전광판의 '선택된 채널'을 따라간다 · 재생은 별도 */
  try { annexTvSync(); } catch (e) {}
  /* 💆 am109 #3 — 안마의자 점유(나 + 다른 밤비 cseat) → 진동 모션 on/off */
  try {
    if (world.cabinJjim && world.cabinJjim.massage && world.cabinJjim.massage.length) {
      const ms = world.cabinJjim.massage, seatsAll = _cabinCozySeats();
      for (const mm of ms) {
        let occ = false;
        for (let si = 0; si < seatsAll.length; si++) {
          const ss = seatsAll[si]; if (!ss || ss.kind !== 'massage' || ss.x !== mm.x || ss.z !== mm.z) continue;
          if (state.inCabin && !state.inAttic && state.roomPose === 'cseat' && (state._cabinSeatIdx | 0) === si) occ = true;
          for (const av of others.values()) { if (av && av.seat === ('cseat:' + si)) occ = true; }
        }
        mm.on = occ;
      }
    }
  } catch (e) {}
  try { if (state.inCabin && !state.inAttic && world.cabinJjimWallTick) world.cabinJjimWallTick(dt); } catch (e) {}   // 🕰️ am104 #78 — 벽시계 KST·선풍기 날개""")

# deer vibration after animateDeer call — find exact call line
import re
m = re.search(r"\n(\s*)animateDeer\(([^)]*)\);", s)
print('animateDeer snippet:', repr(m.group(0))[:120] if m else None)

open(p, 'w', encoding='utf-8').write(s)
print('main.js part1 patched OK', len(s))
