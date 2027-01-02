# -*- coding: utf-8 -*-
# am109 main.js 패치 2
p = '/workspace/work/haneum-winter-cabin-git/main.js'
s = open(p, encoding='utf-8').read()

def rep(old, new, cnt=1):
    global s
    c = s.count(old)
    assert c == cnt, ('COUNT %d != %d :: %s' % (c, cnt, old[:110]))
    s = s.replace(old, new)

# ---- A. 안마의자 진동 (animateDeer 뒤)
rep("""  /* 🐶 am98 — 안아주기 포즈(양팔로 끌어안기) — animateDeer 뒤에 덮어쓴다 */
  try { taeyangHugPoseDeer(t); } catch (e) {}""",
"""  /* 🐶 am98 — 안아주기 포즈(양팔로 끌어안기) — animateDeer 뒤에 덮어쓴다 */
  try { taeyangHugPoseDeer(t); } catch (e) {}
  /* 💆 am109 #3 — 안마의자 진동: 착석 중이면 몸을 잘게 떤다 (⚠ 말풍선 멘트 없음 — 윤승 님 "안마의자멘트는 빼주고") */
  try {
    if (state.inCabin && !state.inAttic && state.roomPose === 'cseat') {
      const _mSeat = _cabinCozySeats()[state._cabinSeatIdx || 0];
      if (_mSeat && _mSeat.kind === 'massage' && deer.rig) {
        const _vk = Math.sin(t * 46), _vk2 = Math.sin(t * 39 + 1.1);
        deer.rig.position.x = (deer.rig.position.x || 0) + _vk * 0.012;
        deer.rig.rotation.z = (deer.rig.rotation.z || 0) + _vk2 * 0.014;
        if (deer.head) deer.head.rotation.z = (deer.head.rotation.z || 0) + _vk * 0.022;
      }
    }
  } catch (e) {}""")

# ---- B. 별관 TV 톡 + 복주머니 덕담 팝업 톡
rep("""    if (!state.inAttic && JJIM_ENABLED && world.cabinJjim) {
      const cjz = world.cabinJjim;
      if (cjz.matsInst) {""",
"""    if (!state.inAttic && JJIM_ENABLED && world.cabinJjim) {
      const cjz = world.cabinJjim;
      /* 📺 am109 #1·#22 — 별관 벽걸이 TV 톡: 꺼져 있으면 재생 시작 / 켜져 있으면 채널 목록(TV 시트) */
      if (world.cabinJjimTv && world.cabinJjimTv.group) {
        const cjTvH = raycaster.intersectObject(world.cabinJjimTv.group, true);
        if (cjTvH.length && cjTvH[0].distance < 46) {
          try { trackCabinClick('cabin_jjim_tv'); } catch (e) {}
          if (!ANNEX_TV.on) { if (annexTvStart(tv.idx != null ? tv.idx : 0)) { try { toast('📺 찜질방 TV를 켰어요 — 한 번 더 톡 하면 채널 목록', 1800); } catch (e) {} } }
          else { openTvSheet({ fromTap: true }); }
          return;
        }
      }
      if (cjz.matsInst) {""")

rep("""      const _dh = raycaster.intersectObject(world.iceDisplayStand.group, true);
      if (_dh.length && _dh[0].distance < 70) { try { iceDisplayOpen(); } catch (e) {} return; }""",
"""      const _dh = raycaster.intersectObject(world.iceDisplayStand.group, true);
      if (_dh.length && _dh[0].distance < 70) {
        /* 🧧 am109 #4 — 전시된 행운의 복주머니를 직접 톡 → 덕담 팝업 */
        let _po = _dh[0].object, _pSlot = -1;
        while (_po && _po !== world.iceDisplayStand.group) {
          if (_po.name && String(_po.name).indexOf('displaySlot') === 0) { _pSlot = parseInt(String(_po.name).slice(11), 10); break; }
          _po = _po.parent;
        }
        if (_pSlot >= 0) {
          const _sl = (ICE_DISPLAY.slots || [])[_pSlot];
          if (_sl && _sl.id === 'bok') { try { openPouchPopup(_pSlot); } catch (e) {} return; }
        }
        try { iceDisplayOpen(); } catch (e) {} return;
      }""")

# ---- C. 복주머니 fortune 저장 + 덕담 팝업 함수
rep("""  const cp = (q) => (q && q.id) ? { id: String(q.id).slice(0, 24), nick: String(q.nick || '밤비즈').slice(0, 12), oid: q.oid ? String(q.oid).slice(0, 32) : '' } : null;""",
"""  const cp = (q) => (q && q.id) ? { id: String(q.id).slice(0, 24), nick: String(q.nick || '밤비즈').slice(0, 12), oid: q.oid ? String(q.oid).slice(0, 32) : '', fortune: q.fortune ? String(q.fortune).slice(0, 80) : '' } : null;""")

rep("""    arr[ICE_DISPLAY.selSlot] = { id: ICE_DISPLAY.selItem, nick: String(myNick || '밤비즈').slice(0, 12), oid: String(myOwnerId || '') };   // 🎣 am106 #31 — 내 것 표시""",
"""    arr[ICE_DISPLAY.selSlot] = { id: ICE_DISPLAY.selItem, nick: String(myNick || '밤비즈').slice(0, 12), oid: String(myOwnerId || '') };   // 🎣 am106 #31 — 내 것 표시
    /* 🧧 am109 #4 — 행운의 복주머니는 덕담(fortune)을 함께 저장해 클릭 팝업에서 보여 준다 */
    if (ICE_DISPLAY.selItem === 'bok') arr[ICE_DISPLAY.selSlot].fortune = (ICE_FISH.fortune && String(ICE_FISH.fortune).slice(0, 60)) || ICE_FISH_FORTUNES[Math.floor(Math.random() * ICE_FISH_FORTUNES.length)];""")

rep("""function handleIceDisplayEvent(p) {
  if (!p || !Array.isArray(p.slots)) return;
  iceDisplayApply(p.slots, true);
}""",
"""function handleIceDisplayEvent(p) {
  if (!p || !Array.isArray(p.slots)) return;
  iceDisplayApply(p.slots, true);
}
/* 🧧 am109 #4 — 전시된 복주머니 클릭: 주인 닉네임 + 덕담 팝업 */
function openPouchPopup(slotIdx) {
  const q = (ICE_DISPLAY.slots || [])[slotIdx]; if (!q) return false;
  const pop = document.getElementById('pouch-pop'); if (!pop) return false;
  const nick = String(q.nick || '밤비즈');
  const fortune = String(q.fortune || '').trim() || ICE_FISH_FORTUNES[(Number(slotIdx) || 0) % ICE_FISH_FORTUNES.length];
  const nEl = document.getElementById('pouch-pop-nick'), fEl = document.getElementById('pouch-pop-fortune');
  if (nEl) nEl.textContent = nick + '님의 행운의 복주머니';
  if (fEl) fEl.textContent = fortune;
  pop.classList.add('on'); pop.setAttribute('aria-hidden', 'false');
  try { trackCabinClick('pouch_pop'); } catch (e) {}
  return true;
}
function closePouchPopup() {
  const pop = document.getElementById('pouch-pop'); if (!pop) return false;
  pop.classList.remove('on'); pop.setAttribute('aria-hidden', 'true'); return true;
}
try {
  const pop = document.getElementById('pouch-pop');
  if (pop) {
    pop.addEventListener('click', (e) => { if (e.target === pop) closePouchPopup(); });
    const xb = document.getElementById('pouch-pop-x'); if (xb) xb.addEventListener('click', (e) => { e.stopPropagation(); closePouchPopup(); });
  }
} catch (e) {}""")

# ---- D. presence 재동기화 (#10)
rep("""function rtHello() {""",
"""/* ♻️ am109 #10 — 존 전환·재입장·탭 복귀 시 presence/hello/위치를 다시 보내 다른 접속자 가시성을 재동기화 */
let _rtPresWatchKey = '';
let _rtPresResyncAt = 0;
function rtResyncPresence() {
  try {
    _rtPresResyncAt = Date.now();
    if (!rtJoined || (typeof STEALTH !== 'undefined' && STEALTH.on)) return;
    rtTrackPresence(); rtHello();
    try { broadcastPos(true); } catch (e) {}
    try { for (const a of others.values()) { if (a && a.root) a.root.visible = otherAvatarVisibleForMe(a); } } catch (e) {}
    try { paintWhoList(); } catch (e) {}
    try { paintOnline(); } catch (e) {}
  } catch (e) {}
}
function rtPresenceWatchTick() {
  try {
    const k = (state.inCabin ? 1 : 0) + ':' + (state.inAttic ? 1 : 0) + ':' + (document.visibilityState || '') + ':' + (state.started ? 1 : 0);
    if (k !== _rtPresWatchKey) {
      const was = _rtPresWatchKey; _rtPresWatchKey = k;
      if (was && state.started) { setTimeout(() => { try { rtResyncPresence(); } catch (e) {} }, 300); setTimeout(() => { try { rtResyncPresence(); } catch (e) {} }, 1400); }
    }
    if (state.started && document.visibilityState === 'visible' && Date.now() - _rtPresResyncAt > 25000) rtResyncPresence();
  } catch (e) {}
}
try {
  window.addEventListener('focus', () => { if (state.started) setTimeout(() => { try { rtResyncPresence(); } catch (e) {} }, 200); });
  window.addEventListener('pageshow', () => { if (state.started) setTimeout(() => { try { rtResyncPresence(); } catch (e) {} }, 300); });
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && state.started) setTimeout(() => { try { rtResyncPresence(); } catch (e) {} }, 300); });
} catch (e) {}
function rtHello() {""")

rep("""  /* 📺 am109 #22 — 별관 TV 대기 카드가 광장 전광판의 '선택된 채널'을 따라간다 · 재생은 별도 */
  try { annexTvSync(); } catch (e) {}""",
"""  /* 📺 am109 #22 — 별관 TV 대기 카드가 광장 전광판의 '선택된 채널'을 따라간다 · 재생은 별도 */
  try { annexTvSync(); } catch (e) {}
  try { rtPresenceWatchTick(); } catch (e) {}""")

# ---- E. 태양이 별관 진입 (#5)
rep("""const TAEYANG_WAYPOINTS = [
  [3.6, 5.0], [0.0, 8.5], [-4.5, 8.0], [-8.0, 12.0], [-11.5, 14.5],""",
"""/* ♨ am109 #5 — 별관(z 20~52)에도 가끔 들어가 쉬는 길잡이 좌표 (아치 문은 아래 taeyangAnnexOk 로 통과) */
const TAEYANG_ANNEX_WP = [[12.0, 24.0], [22.0, 26.0], [5.0, 30.0], [24.0, 36.0], [13.5, 41.0], [22.5, 42.5]];
const TAEYANG_WAYPOINTS = [
  [3.6, 5.0], [0.0, 8.5], [-4.5, 8.0], [-8.0, 12.0], [-11.5, 14.5],""")

rep("""TAEYANG_FLOORS.cabin = { bound: TAEYANG_BOUND, circles: TAEYANG_CIRCLES, ellipse: TAEYANG_ELLIPSE, boxes: [], waypoints: TAEYANG_WAYPOINTS };""",
"""TAEYANG_FLOORS.cabin = { bound: TAEYANG_BOUND, circles: TAEYANG_CIRCLES, ellipse: TAEYANG_ELLIPSE, boxes: [], waypoints: TAEYANG_WAYPOINTS.concat(TAEYANG_ANNEX_WP) };
/* ♨ am109 #5 — 태양이 1층 별관 진입 허용: 아치 문 통로(x 16.35~20.25 · z 17~20)와 별관 내부(장애물: 벤치·안마의자) */
function taeyangAnnexOk(x, z, pad = 0) {
  const cj = world.cabinJjim && world.cabinJjim.zone; if (!cj) return false;
  if (z >= cj.z0) return (x > cj.x0 + 0.9 + pad && x < cj.x1 - 0.9 - pad && z < cj.z1 - 0.9 - pad);
  if (z > 16.5) return (x > cj.openX0 + 0.45 + pad && x < cj.openX1 - 0.45 - pad);
  return false;
}""")

rep("""function taeyangPointBlocked(x, z, pad = 0) {
  const cfg = taeyangFloorCfg();
  const b = cfg.bound;
  if (x < b.x0 + pad || x > b.x1 - pad || z < b.z0 + pad || z > b.z1 - pad) return true;""",
"""function taeyangPointBlocked(x, z, pad = 0) {
  const cfg = taeyangFloorCfg();
  const b = cfg.bound;
  if (x < b.x0 + pad || x > b.x1 - pad || z < b.z0 + pad || z > b.z1 - pad) {
    if (!(taeyang.floor === 'cabin' && z > b.z1 - 1.0 && taeyangAnnexOk(x, z, pad))) return true;
    /* 별관 안 장애물: 남쪽 벤치 · 안마의자 2대 */
    const cj = world.cabinJjim && world.cabinJjim.zone;
    if (cj && z >= cj.z0) {
      if (x > 10.6 - pad && x < 16.4 + pad && z > 50.1 - pad && z < 51.6 + pad) return true;
      if (Math.hypot(x - 10.2, z - 45.4) < 0.95 + pad) return true;
      if (Math.hypot(x - 16.8, z - 45.4) < 0.95 + pad) return true;
    }
    return false;
  }""")

rep("""function taeyangPushOut(p) {
  const cfg = taeyangFloorCfg();
  const b = cfg.bound;
  p.x = clamp(p.x, b.x0, b.x1);
  p.z = clamp(p.z, b.z0, b.z1);""",
"""function taeyangPushOut(p) {
  const cfg = taeyangFloorCfg();
  const b = cfg.bound;
  /* ♨ am109 #5 — 별관 안/문 통로면 별관 경계로 클램프, 아니면 기존 본홀 경계 */
  if (taeyang.floor === 'cabin' && p.z > b.z1 - 0.02 && world.cabinJjim && world.cabinJjim.zone && taeyangAnnexOk(p.x, p.z, 0)) {
    const cj = world.cabinJjim.zone;
    if (p.z >= cj.z0) { p.x = clamp(p.x, cj.x0 + 1.0, cj.x1 - 1.0); p.z = Math.min(p.z, cj.z1 - 1.0); }
    else { p.x = clamp(p.x, cj.openX0 + 0.45, cj.openX1 - 0.45); p.z = Math.min(p.z, cj.z1 - 1.0); }
  } else {
    p.x = clamp(p.x, b.x0, b.x1);
    p.z = clamp(p.z, b.z0, b.z1);
  }""")

# waypoint routing via arch: both pickers (random wander & zoomies)
rep("""      const wp = cfg.waypoints[Math.floor(Math.random() * cfg.waypoints.length)];
      tx = wp[0]; tz = wp[1];
    }""",
"""      const wp = cfg.waypoints[Math.floor(Math.random() * cfg.waypoints.length)];
      tx = wp[0]; tz = wp[1];
      /* ♨ am109 #5 — 별관 목적지면 아치 문 앞을 경유해 들어간다 */
      if (taeyang.floor === 'cabin' && tz > 20.5) {
        if (root.position.z < 15.4) { tx = 18.3; tz = 16.4; }
        else if (root.position.z < 20.5) { tx = 18.3; tz = 21.6; }
      }
    }""")

rep("""    const wp = cfg.waypoints[Math.floor(Math.random() * cfg.waypoints.length)];
    const tx = wp[0] + (Math.random() - 0.5) * 1.2, tz = wp[1] + (Math.random() - 0.5) * 1.2;""",
"""    const wp = cfg.waypoints[Math.floor(Math.random() * cfg.waypoints.length)];
    let tx = wp[0] + (Math.random() - 0.5) * 1.2, tz = wp[1] + (Math.random() - 0.5) * 1.2;
    if (taeyang.floor === 'cabin' && tz > 20.5) {
      if (root.position.z < 15.4) { tx = 18.3; tz = 16.4; }
      else if (root.position.z < 20.5) { tx = 18.3; tz = 21.6; }
      else { tx = clamp(tx, 4.5, 25.5); }
    }""")

# ---- F. 붕어빵·튀김 선물하기 (#11)
rep("""function askChallengePlayer(oid, onick) {
  if (sf.active || dk.active) { toast('지금은 대결 중이에요! 잠시 뒤 다시 걸어 주세요 ❄️', 1800); return; }""",
"""/* 🎁 am109 #11 — 옆친구 대결 신청 창에 [붕어빵/튀김 선물하기] 버튼: 받은 친구는 바로 냠냠 */
function sfInviteGiftRow(oid, onick) {
  if (!sfInviteEl) return;
  let row = document.getElementById('sf-inv-gifts');
  if (!row) { row = document.createElement('div'); row.id = 'sf-inv-gifts'; row.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-top:8px;'; sfInviteEl.appendChild(row); }
  const items = ICE_FOOD_ITEMS.filter((it) => iceFoodGet(it.id) > 0);
  if (!items.length || oid === NPC_ID) { row.innerHTML = ''; return; }
  row.innerHTML = items.map((it) => `<button type="button" data-gift="${it.id}" style="padding:6px 10px;border-radius:12px;border:1px solid rgba(255,220,150,.6);background:rgba(255,240,210,.16);color:#ffe9b8;font-weight:700;font-size:13px;">🎁 ${it.emo} ${it.name} 선물 (${iceFoodGet(it.id)})</button>`).join('');
  row.querySelectorAll('button[data-gift]').forEach((b) => b.addEventListener('click', (e) => { e.stopPropagation(); e.preventDefault(); try { iceFoodGiftSend(oid, onick, b.dataset.gift); } catch (er) {} }));
}
function iceFoodGiftSend(oid, onick, id) {
  const it = ICE_FOOD_ITEMS.find((x) => x.id === id); if (!it || iceFoodGet(id) <= 0) return false;
  iceFoodAdd(id, -1);
  try { hideSfInvite(); } catch (e) {}
  try { broadcast('food_gift', { by: myId, toId: oid, fromNick: myNick, food: id, name: it.name, kind: 'send' }); } catch (e) {}
  try { showBubble(deer.root, `🎁 ${onick}님께 ${it.name}!`, 2.0, 0); } catch (e) {}
  try { toast(`🎁 ${onick} 님께 ${it.name} 선물 완료!`, 2200); } catch (e) {}
  try { spawnGoldFx(player.pos.clone().add(new THREE.Vector3(0, 1.2, 0)), 3); } catch (e) {}
  return true;
}
function handleFoodGiftEvent(p) {
  if (!p) return;
  const it = ICE_FOOD_ITEMS.find((x) => x.id === p.food) || { emo: '🎁', name: p.name || '간식' };
  const fromNick = String(p.fromNick || '밤비').slice(0, 12);
  if (p.kind === 'ate') {
    /* 상대가 잘 먹었어요 → 내 화면의 상대 아바타 위에 하트 */
    if (String(p.toId) === String(myId)) {
      const av = others.get(String(p.by || ''));
      if (av && av.root) { try { showBubble(av.root, '냠냠! 🐟', 1.8, 0); } catch (e) {} try { const hp = av.root.position.clone(); hp.y += 1.5; spawnTaeyangHearts(hp, 3, 0.3); } catch (e) {} }
    }
    return;
  }
  if (String(p.toId) === String(myId)) {
    /* 내가 선물 받았어요 → 바로 냠냠 (말풍선 + 하트 + 토스트 + 소리) */
    try { showBubble(deer.root, `냠냠! ${it.name} 고마워요, ${fromNick}님!`, 2.6, 0); } catch (e) {}
    try { const hp = player.pos.clone(); hp.y += 1.3; spawnTaeyangHearts(hp, 5, 0.3); } catch (e) {}
    try { spawnGoldFx(player.pos.clone().add(new THREE.Vector3(0, 1.2, 0)), 4); } catch (e) {}
    try { toast(`🎁 ${fromNick}님이 ${it.name}을(를) 선물했어요! 냠냠 🐟`, 2600); } catch (e) {}
    try { playEatSfx(); } catch (e) {}
    try { broadcast('food_gift', { by: myId, toId: p.by, fromNick: myNick, food: p.food, name: it.name, kind: 'ate' }); } catch (e) {}
  }
}
function askChallengePlayer(oid, onick) {
  if (sf.active || dk.active) { toast('지금은 대결 중이에요! 잠시 뒤 다시 걸어 주세요 ❄️', 1800); return; }""")

rep("""      if (isNpc) { openRpsGame(); return; }
      broadcast('dk_req', { toId: oid, fromId: myId, fromNick: myNick });
      toast(`🐥 ${onick} 님에게 눈오리 대결 신청을 보냈어요!`, 2200);
    }
  );
}""",
"""      if (isNpc) { openRpsGame(); return; }
      broadcast('dk_req', { toId: oid, fromId: myId, fromNick: myNick });
      toast(`🐥 ${onick} 님에게 눈오리 대결 신청을 보냈어요!`, 2200);
    }
  );
  try { sfInviteGiftRow(oid, onick); } catch (e) {}   // 🎁 am109 #11 — 선물하기 버튼 줄
}""")

rep("""    } else if (ev === 'ice_display') {
      /* ⛄ am104 #45 — 피규어 전시대 8칸 진열 상태 + 닉네임 라벨 실시간 공유 */
      try { handleIceDisplayEvent(p); } catch (e) {}""",
"""    } else if (ev === 'ice_display') {
      /* ⛄ am104 #45 — 피규어 전시대 16칸 진열 상태 + 닉네임 라벨 실시간 공유 */
      try { handleIceDisplayEvent(p); } catch (e) {}
    } else if (ev === 'food_gift') {
      /* 🎁 am109 #11 — 붕어빵·튀김 선물 → 즉시 냠냠 */
      try { handleFoodGiftEvent(p); } catch (e) {}""")

# ---- G. 전시장 근처 눈사람 금지 (#15)
rep("""function isInTvNoSnowZone(x, z) {""",
"""/* 🧧 am109 #15 — 전시대·최근 기록·명예의 전당 보드 주변에는 눈사람을 만들 수 없다 */
function isInDisplayNoSnowZone(x, z) {
  return (x > -25.8 && x < -0.8 && z > -100.6 && z < -90.6);
}
function isInTvNoSnowZone(x, z) {""")

rep("""  if (isInTvNoSnowZone(x, z) || isInTvNoSnowZone(player.pos.x, player.pos.z)) {
    toast('📺 전광판 관람석 구역에는 눈사람을 만들 수 없어요! 차단봉 밖에서 만들어 주세요 ⛄', 3000);
    return;
  }""",
"""  if (isInTvNoSnowZone(x, z) || isInTvNoSnowZone(player.pos.x, player.pos.z)) {
    toast('📺 전광판 관람석 구역에는 눈사람을 만들 수 없어요! 차단봉 밖에서 만들어 주세요 ⛄', 3000);
    return;
  }
  if (isInDisplayNoSnowZone(x, z) || isInDisplayNoSnowZone(player.pos.x, player.pos.z)) {
    toast('🧧 전시장 근처에는 눈사람을 만들 수 없어요! 조금 떨어진 곳에서 만들어 주세요 ⛄', 2800);
    return;
  }""")

# ---- H. '오늘의 기록' → '최근 기록' (#16)
rep("""'👑 명예의 전당 — 희귀도 · 크기 순 TOP 12' : '🏆 오늘의 기록 — 모두가 함께 보는 오늘의 낚시 기록'""",
"""'👑 명예의 전당 — 희귀도 · 크기 순 TOP 12' : '🏆 최근 기록 — 모두가 함께 보는 최근 낚시 기록'""")

# ---- I. 21분 촛불 토스트 제거 (#28)
rep("""    setCakeCandles(CAKE_FX.max, { toast: false });
    paintCakeBtn();
    toast(`🕯️ ${String(hh).padStart(2, '0')}:21! 케이크 촛불 ${CAKE_FX.max}개가 한꺼번에 켜졌어요! 다 같이 후— 불어 볼까요? 🎂`, 4000);
  } else if (mm === 21) {""",
"""    setCakeCandles(CAKE_FX.max, { toast: false });
    paintCakeBtn();
    /* am109 #28 — 윤승 님 "이제 21분마다 촛불토스트 없어도됨": :21 촛불 자동점등은 조용히 (토스트 없음) */
  } else if (mm === 21) {""")

# ---- J. 윤성모 가위바위보 반응 속도 + 이중 트리거 방지 (#29)
rep("""  if (!(state.inCabin && state.inAttic) || !yoon.root || !yoon.root.visible) return false;
  if (RPS.busy) return false;""",
"""  if (!(state.inCabin && state.inAttic) || !yoon.root || !yoon.root.visible) return false;
  if (RPS.busy) return false;
  if (RPS.coolUntil && Date.now() < RPS.coolUntil) return false;   // am109 #29 — 한 번 누름에 한 번만 반응 (이중 트리거 방지)
  RPS.coolUntil = Date.now() + 1200;""")

rep("""    if (!(yoon.say && yoon.say.text === line && Date.now() - (yoon._sayAt || 0) < 500)) officeNpcSay(yoon, line, 1.6, 0.35);
    yoon.reactT = Math.max(yoon.reactT || 0, 0.4);""",
"""    if (!(yoon.say && yoon.say.text === line && Date.now() - (yoon._sayAt || 0) < 500)) officeNpcSay(yoon, line, 1.6, 0.02);   // am109 #29 — 반응 즉시
    yoon.reactT = Math.max(yoon.reactT || 0, 0.10);""")

rep("""  yoon.mode = 'rps'; yoon.t = 0; yoon._steer = {}; yoon.reactT = Math.max(yoon.reactT || 0, 0.45);
  yoon._rpsWinSaid = false;""",
"""  yoon.mode = 'rps'; yoon.t = 0; yoon._steer = {}; yoon.reactT = Math.max(yoon.reactT || 0, 0.10);
  yoon._rpsWinSaid = false;""")

rep("""    const line = RPS_SENT[q.ypick] || RPS_SENT.r;
    if (!(yoon.say && yoon.say.text === line && Date.now() - (yoon._sayAt || 0) < 900)) officeNpcSay(yoon, line, 1.7, 0.35);""",
"""    const line = RPS_SENT[q.ypick] || RPS_SENT.r;
    if (!(yoon.say && yoon.say.text === line && Date.now() - (yoon._sayAt || 0) < 900)) officeNpcSay(yoon, line, 1.7, 0.02);   // am109 #29 — 즉시""")

# ---- K. 태양이 한복: 등 뚫림 + 앞가슴·앞발 덮개 (#25·#34·#35)
rep("""    const jeogori = new THREE.Mesh(new THREE.SphereGeometry(0.222, 20, 12, 0, Math.PI * 2, Math.PI * 0.06, Math.PI * 0.76), matVest);
    jeogori.scale.set(1.02, 0.96, 1.56); jeogori.position.set(0, 0.478, -0.02); hb.add(jeogori);""",
"""    /* am109 #34·#35 — 등 엉덩이(뒤 z −0.455)까지 덮도록 반지름 +0.014 · 깊이(z) 1.56 → 1.86 */
    const jeogori = new THREE.Mesh(new THREE.SphereGeometry(0.236, 22, 14, 0, Math.PI * 2, Math.PI * 0.05, Math.PI * 0.80), matVest);
    jeogori.scale.set(1.04, 0.98, 1.86); jeogori.position.set(0, 0.478, -0.02); hb.add(jeogori);
    /* am109 #25 — 앞가슴·앞발 윗부분(어깨~윗다리)을 저고리 컬러로 이어 감싼다 (목걸이 방울·고름과 겹치지 않게) */
    const chestPad = new THREE.Mesh(new THREE.SphereGeometry(0.160, 16, 10), matVest);
    chestPad.scale.set(1.06, 0.86, 0.74); chestPad.position.set(0, 0.468, 0.248); hb.add(chestPad);
    for (const sx of [-1, 1]) {
      const sleeve = new THREE.Mesh(new THREE.SphereGeometry(0.064, 12, 8), matVest);
      sleeve.scale.set(1.04, 1.22, 1.04); sleeve.position.set(sx * 0.112, 0.352, 0.206); hb.add(sleeve);
      const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.056, 0.014, 6, 12), matTrim);
      cuff.rotation.x = Math.PI / 2; cuff.position.set(sx * 0.112, 0.292, 0.206); hb.add(cuff);
    }""")

# ---- L. 1층 찜질방 매트 눕기 좌표(베개 파묻힘) 보정은 world.js (#21) 쪽에서 lie 값 조정

open(p, 'w', encoding='utf-8').write(s)
print('main.js part2 patched OK', len(s))
