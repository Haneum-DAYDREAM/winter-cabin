"""am35 QA — 🐶 오두막 전용 말티즈 NPC '태양이' (v=20261227am35)
usage: python3 test/am35/qa_am35.py [local|live] [ver]
- Supabase 는 읽기(GET)만 실제로 쓰고, 쓰기(POST/PATCH/DELETE)는 전부 스텁(204/201) → DB 쓰기 0건.
- 실시간 릴레이 WebSocket 은 차단.
- 모바일·데스크톱은 각각 별도 브라우저 인스턴스(SwiftShader 컨텍스트 2개 동시 사용 시 바닥 텍스처가 검게 깨짐).
- 상태 검증은 W.debugStep(고정 dt)으로 결정적으로 진행(소프트웨어 렌더가 느려 실제 시간 대기로는 게임 시간이 안 흐름).
검증 항목
  S  정적 — v=am35 · ctx-taeyang · 목도리 제거(코드) · 보호반경 2.2m
  M  모바일 390×844  ·  D 데스크톱 1280×800
  ① 오두막 밖: 태양이 숨김 (room 밖 · visible false) · 야외 눈덩이 던지기 정상
  ② 오두막 입장: 태양이 보임 · 네 발이 바닥(러그)에 닿음 · 순백(목도리 없음) · 눈 22% 작음 · 꼬리 41% 짧음 · 이름표
  ③ 이동 AI: 20초 시뮬 — 오두막 안에서만(경계·가구 충돌 0) 천천히 이동 · 다리 교차 스윙 · 갸우뚱/앉기/꼬리 같은 아이돌 동작
  ④ 쓰다듬기: 근처에서 '🐾 쓰다듬기' 버튼 표시 → 클릭/직접 톡 → 하트·반짝이·말풍선·콩콩·플레이어 손짓 · 멀면 안 뜸
  ⑤ 눈덩이 보호: 근처 던지기 차단 · 태양이 조준 차단(토스트) · 다른 방향 던지기 가능 · 날아든 눈덩이 소멸(하트/눈가루)
  ⑥ 회귀: 오두막 투명 창문 4 · 침대 이불 밀착 · 꼬리잡기 모집 팝업 · 양면 투표판 · 눈사람 5개 영구고정
  ⑦ 스크린샷: downloads/am35_taeyang_close.png · am35_taeyang_cabin.png · am35_taeyang_pet.png
"""
import os, sys, json, shutil, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8435
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261227am35'
OUT = f'{ROOT}/test/am35/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'; os.makedirs(DL, exist_ok=True)
SHOT_DIR = DL if MODE == 'live' else OUT
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
FAILS = []
WRITES = []
DBG_DIR = os.environ.get('AM35_DBG')

PINNED_IDS = ["smxefscnixqw", "smxefvrnw9cr", "smxfmjgrlrtf", "smxg44y025fg", "smy4elg5ekll"]
SCARF_HEX = ['#33333a', '#3f3f48', '#2b2b31', '#4b4b55', '#3a3a44', '#464652', '#55555f']


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass


async def shot(pg, path):
    for _ in range(4):
        try: await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e: print('shot retry', str(e)[:60], flush=True); await pg.wait_for_timeout(900)
    return False


async def dbgshot(pg, name):
    if DBG_DIR:
        os.makedirs(DBG_DIR, exist_ok=True)
        await shot(pg, f'{DBG_DIR}/{name}.png')


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok


def static_checks():
    idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
    mj = open(f'{ROOT}/main.js', encoding='utf-8').read()
    chk({'index main.js?v=am35': f'main.js?v={VER}' in idx and '20261226am34' not in idx,
         'main.js world.js?v=am35': f"world.js?v={VER}" in mj and 'world.js?v=20261226am34' not in mj,
         'ctx-taeyang button + 쓰다듬기': 'id="ctx-taeyang"' in idx and '쓰다듬기' in idx,
         'ctx-taeyang bound in main.js': "const ctxTaeyang = $('ctx-taeyang')" in mj,
         'protect radius constant 2.2 (2.0~2.4)': 'const TAEYANG_PROTECT_R = 2.2;' in mj,
         'block toast': '태양이 근처에는 눈덩이를 던질 수 없어요 🐾' in mj,
         'pet lines': all(s in mj for s in ['멍! 💕', '기분 좋아요', '꼬리 살랑살랑~', '따뜻해요 🐾']),
         'scarf/pom removed (no matScarf/scarfTail/taeyangKnitTex)': ('matScarf' not in mj and 'scarfTail' not in mj and 'taeyangKnitTex' not in mj),
         'pure white fur material': 'color: 0xfdfbf6' in mj,
         'eyes smaller (0.0343 = -22%)': 'sphere(0.0343, matEye' in mj,
         'tail shorter (top sphere 0.178/0.041)': 'sphere(0.041, matFur, 0.055, 0.178, 0.052' in mj,
         'update hook in loop': 'updateTaeyang(dt, elapsed);' in mj,
         'tap hook': 'taeyangNearTap(x, y, 58)' in mj,
         'throw block hook': 'taeyangThrowBlocked(Math.sin(player.yaw), Math.cos(player.yaw))' in mj,
         'projectile protect hook': 'taeyangProtects(pos)' in mj},
        'S 정적 — v=am35 · ctx-taeyang · 목도리 제거 · 꼬리/눈 축소 · 보호 반경 2.2')


async def setup_page(br, vp, mob):
    kw = dict(viewport=vp)
    if mob: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: cerr.append(m.text[:200]) if m.type == 'error' else None)
    pg.on('response', lambda r: http_bad.append(f'{r.status} {r.url[:140]}') if r.status >= 400 else None)

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            WRITES.append(mt + ' ' + u.split('/rest/v1/')[-1][:60])
            await route.fulfill(status=204 if mt == 'DELETE' else 201, body='', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.goto(URL, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
    if await pg.is_visible('#intro-nick'):
        await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
    await pg.wait_for_timeout(2500)
    if await pg.is_visible('#update-notice-modal.open'): await pg.evaluate("() => document.getElementById('un-ok').click()")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { try { document.getElementById('un-ok').click(); } catch (e) {} } }")
    await pg.wait_for_timeout(300)
    return ctx, pg, errs, cerr, http_bad


MEASURE_JS = """() => {
  const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
  if (!T.root) return { exists: false };
  const prevRot = T.root.rotation.y; T.root.rotation.y = 0; T.root.updateWorldMatrix(true, true);
  const box = (o) => { let minY=1e9, maxY=-1e9, minX=1e9, maxX=-1e9, minZ=1e9, maxZ=-1e9, n=0;
    o.traverse((m) => { if (m.isMesh) { n++; m.geometry.computeBoundingBox(); const bb = m.geometry.boundingBox.clone(); bb.applyMatrix4(m.matrixWorld);
      minY=Math.min(minY,bb.min.y); maxY=Math.max(maxY,bb.max.y); minX=Math.min(minX,bb.min.x); maxX=Math.max(maxX,bb.max.x);
      minZ=Math.min(minZ,bb.min.z); maxZ=Math.max(maxZ,bb.max.z); } });
    return { n, minY, maxY, minX, maxX, minZ, maxZ }; };
  const all = box(T.root), tail = box(T.tail), head = box(T.head);
  const legs = {}; for (const k in T.legs) legs[k] = box(T.legs[k]);
  T.root.rotation.y = prevRot; T.root.updateWorldMatrix(true, true);
  const colors = {}; let torus = 0, sprite = 0, meshCount = 0;
  T.root.traverse((o) => {
    if (o.isMesh) { meshCount++; if (o.geometry && o.geometry.type === 'TorusGeometry') torus++;
      if (o.material && o.material.color) { const h = '#' + o.material.color.getHexString(); colors[h] = (colors[h] || 0) + 1; } }
    if (o.isSprite) sprite++;
  });
  return {
    exists: true, roomParent: T.root.parent === W.world.cabinRoom, meshCount, torus, sprite, colors,
    eyes: T.eyes.map((e) => +e.geometry.parameters.radius.toFixed(4)),
    eyeScaleY: +T.eyes[0].scale.y.toFixed(2),
    tailH: +(tail.maxY - tail.minY).toFixed(3), tailTopAboveFloor: +(tail.maxY - OY).toFixed(3),
    headTopAboveFloor: +(head.maxY - OY).toFixed(3), feetAboveFloor: +(all.minY - OY).toFixed(3),
    totalH: +(all.maxY - all.minY).toFixed(3), lenZ: +(all.maxZ - all.minZ).toFixed(3), lenX: +(all.maxX - all.minX).toFixed(3),
    earCount: T.ears.length, tailChildren: T.tail.children.length, legCount: Object.keys(T.legs).length,
    tongueColor: T.tongue ? (() => { let c = null; T.tongue.traverse((o) => { if (!c && o.material && o.material.color) c = '#' + o.material.color.getHexString(); }); return c; })() : null,
    labelY: T.label ? +T.label.position.y.toFixed(2) : 0,
  };
}"""


STATE_JS = """() => {
  const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
  if (!T.root) return { exists: false };
  const ctxEl = document.getElementById('ctx-taeyang');
  const r = ctxEl ? ctxEl.getBoundingClientRect() : null;
  const q = (s) => { const e = ctxEl && ctxEl.querySelector(s); return e ? e.textContent.trim() : ''; };
  return {
    exists: true, visible: !!T.root.visible, roomVisible: !!(W.world.cabinRoom && W.world.cabinRoom.visible),
    inCabin: !!W.state.inCabin,
    x: +T.root.position.x.toFixed(2), z: +T.root.position.z.toFixed(2), y: +(OY + T.root.position.y).toFixed(3), localY: +T.root.position.y.toFixed(3),
    yaw: +T.yaw.toFixed(3), mode: T.mode, idleAct: T.idleAct, moving: !!T.moving, speed: +T.speed.toFixed(2),
    petT: +T.petT.toFixed(2), petCd: +T.petCd.toFixed(2), petCount: T.petCount, lastLine: T.lastLine,
    hearts: W.taeyangHearts.length, bubbles: W.taeyangState().bubbles,
    rigY: +T.rig.position.y.toFixed(3), tailY: +T.tail.rotation.y.toFixed(2),
    legs: Object.fromEntries(Object.entries(T.legs).map(([k, v]) => [k, +v.rotation.x.toFixed(3)])),
    ctx: ctxEl ? { show: ctxEl.classList.contains('show'), emo: q('.emo'), lbl: q('.lbl'),
      display: getComputedStyle(ctxEl).display, w: r ? Math.round(r.width) : 0, h: r ? Math.round(r.height) : 0 } : null,
  };
}"""


async def cabin_suite(pg, tag):
    """오두막 실내 검증 (모바일·데스크톱 공통)"""
    # ---------- ① 오두막 밖: 숨김 + 야외 눈덩이 정상 ----------
    out = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang;
        W.setSnow(8);
        const b0 = W.snowballs.length; W.throwSnowball(); const b1 = W.snowballs.length;
        return { visible: !!T.root.visible, roomVisible: !!W.world.cabinRoom.visible, inCabin: !!W.state.inCabin,
          throwWorksOutdoor: b1 === b0 + 1, snowAfter: W.getSnow(), blockOutside: W.taeyangThrowBlocked(0) }; }""")
    chk({'hidden outside cabin': out['visible'] is False and out['roomVisible'] is False and out['inCabin'] is False,
         'outdoor snowball throw still works (friends)': out['throwWorksOutdoor'] is True and out['snowAfter'] == 7,
         'no protect block outdoors': out['blockOutside'] == ''},
        f'{tag} ① 오두막 밖 — 태양이 숨김 · 야외 눈덩이 던지기 정상 :: {out}')

    # ---------- ② 오두막 입장 ----------
    await pg.evaluate("() => { window.__WT.snowballs.slice().forEach((b) => { window.__WT.scene.remove(b.mesh); }); window.__WT.snowballs.length = 0; window.__enterCabinForGame(); }")
    await pg.wait_for_timeout(2600)
    await pg.evaluate("() => { window.__WT.debugStep(2, 1/60); }")
    st = await pg.evaluate(STATE_JS)
    ms = await pg.evaluate(MEASURE_JS)
    print('MEASURE', json.dumps(ms, ensure_ascii=False), flush=True)
    print('STATE', json.dumps({k: st[k] for k in ('visible', 'roomVisible', 'x', 'z', 'y', 'localY', 'mode', 'petT')}, ensure_ascii=False), flush=True)
    chk({'visible in cabin': st['visible'] is True and st['roomVisible'] is True and st['inCabin'] is True,
         'in cabinRoom (실내 전용)': ms['roomParent'] is True,
         'feet on floor/rug (0.02~0.07)': 0.02 <= ms['feetAboveFloor'] <= 0.07,
         'dog much smaller than player (~0.93m tall, ~1.1m nose-to-rump)': 0.8 <= ms['totalH'] <= 1.05 and 0.72 <= ms['lenZ'] <= 1.15,
         'pure white — no scarf (torus 0 · no charcoal knit)': ms['torus'] == 0 and not any(h in ms['colors'] for h in SCARF_HEX),
         'dark only eye(2)+nose(1)': ms['colors'].get('#120f10') == 2 and ms['colors'].get('#1b1718') == 1,
         'big glossy eyes -22% (r=0.0343)': all(abs(e - 0.0343) < 0.0005 for e in ms['eyes']),
         'tail short & curled (top ~0.83m, h<=0.31)': 0.75 <= ms['tailTopAboveFloor'] <= 0.88 and ms['tailH'] <= 0.31,
         'tail below head top': ms['tailTopAboveFloor'] < ms['headTopAboveFloor'],
         'fluffy ears 2 · 4 legs · pink tongue': ms['earCount'] == 2 and ms['legCount'] == 4 and ms['tongueColor'] == '#ff8fa3',
         'label present (~1.08)': 1.0 <= ms['labelY'] <= 1.2},
        f'{tag} ② 오두막 입장 — 순백 말티즈(목도리 0) · 발 바닥 {ms["feetAboveFloor"]}m · 눈 r{ms["eyes"][0]} · 꼬리 꼭대기 {ms["tailTopAboveFloor"]}m(높이 {ms["tailH"]}) · 전체 키 {ms["totalH"]}m · 길이 {ms["lenZ"]}m')

    # ---------- ③ 이동 AI 20초 시뮬 ----------
    mv = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang;
        W.taeyangPut(3.6, 5.0, 0); T.pauseT = 0.02;
        let minX=99, maxX=-99, minZ=99, maxZ=-99, moved=0, blocked=0, walkFrames=0, maxLegDiff=0, transitions=0, lastMode=T.mode;
        const idleActs = {}; let prevX=T.root.position.x, prevZ=T.root.position.z; let minEll = 9;
        for (let i = 0; i < 1200; i++) {
          W.debugStep(1, 1/60);
          const x = T.root.position.x, z = T.root.position.z;
          moved += Math.hypot(x - prevX, z - prevZ); prevX = x; prevZ = z;
          minX = Math.min(minX, x); maxX = Math.max(maxX, x); minZ = Math.min(minZ, z); maxZ = Math.max(maxZ, z);
          if (W.taeyangPointBlocked(x, z, 0)) blocked++;
          const e = W.taeyangConfig().ellipse; const ell = Math.hypot((x - e.cx) / e.rx, (z - e.cz) / e.rz); minEll = Math.min(minEll, ell);
          if (T.moving) { walkFrames++; maxLegDiff = Math.max(maxLegDiff, Math.abs(T.legs.FL.rotation.x - T.legs.FR.rotation.x)); }
          if (T.mode !== lastMode) { transitions++; lastMode = T.mode; }
          if (T.mode === 'idle') idleActs[T.idleAct] = (idleActs[T.idleAct] || 0) + 1;
        }
        return { moved: +moved.toFixed(2), minX: +minX.toFixed(2), maxX: +maxX.toFixed(2), minZ: +minZ.toFixed(2), maxZ: +maxZ.toFixed(2),
          blocked, walkFrames, maxLegDiff: +maxLegDiff.toFixed(2), transitions, idleActs, minEllipseK: +minEll.toFixed(2),
          end: { x: +T.root.position.x.toFixed(2), z: +T.root.position.z.toFixed(2), mode: T.mode },
          inCabin: !!W.state.inCabin, roomVisible: !!W.world.cabinRoom.visible };
      }""")
    print('MOVE', json.dumps(mv, ensure_ascii=False), flush=True)
    chk({'roams (moved >= 1.5m in 20s)': mv['moved'] >= 1.5 and mv['walkFrames'] >= 60,
         'never leaves safe cabin bounds': mv['blocked'] == 0 and mv['minX'] >= -21.2 and mv['maxX'] <= 21.2 and mv['minZ'] >= -16.1 and mv['maxZ'] <= 17.0,
         'never enters center table/chair ring ellipse': mv['minEllipseK'] >= 0.99,
         'legs cross-swing while walking': mv['maxLegDiff'] >= 0.5,
         'walks then pauses (idle acts)': mv['transitions'] >= 2 and len(mv['idleActs']) >= 1,
         'still in cabin after roaming': mv['inCabin'] is True and mv['roomVisible'] is True},
        f'{tag} ③ 이동 AI — 20초 동안 {mv["moved"]}m · 범위 x[{mv["minX"]},{mv["maxX"]}] z[{mv["minZ"]},{mv["maxZ"]}] · 충돌 0 · 다리 스윙 {mv["maxLegDiff"]} · 모드 전환 {mv["transitions"]} · idle {mv["idleActs"]}')
    await dbgshot(pg, f'{tag}_03_move')

    # ---------- ④ 쓰다듬기 ----------
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang; const OY = W.world.roomOriginY;
        W.taeyangPut(2.0, 10.6, 0.35);
        W.player.pos.set(1.2, OY + 0.04, 12.3); W.player.baseY = OY + 0.04; W.debugStep(2, 1/60); }""")
    pet0 = await pg.evaluate(STATE_JS)
    farS = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY;
        W.player.pos.set(0, OY + 0.04, 16.6); W.debugStep(2, 1/60);
        return document.getElementById('ctx-taeyang').classList.contains('show'); }""")
    farArena = await pg.evaluate("() => document.getElementById('ctx-arena').classList.contains('show')")
    await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY; W.player.pos.set(1.2, OY + 0.04, 12.3); W.debugStep(2, 1/60); }""")
    chk({'ctx-taeyang shown near dog (🐾 쓰다듬기)': pet0['ctx']['show'] is True and pet0['ctx']['emo'] == '🐾' and pet0['ctx']['lbl'] == '쓰다듬기' and pet0['ctx']['display'] == 'flex' and pet0['ctx']['w'] > 40,
         'ctx-taeyang hidden when far': farS is False,
         'no arena button in cabin': farArena is False},
        f'{tag} ④-1 상황 버튼 — 근처: {pet0["ctx"]["emo"]!r}+{pet0["ctx"]["lbl"]!r} ({pet0["ctx"]["w"]}×{pet0["ctx"]["h"]}, {pet0["ctx"]["display"]}) · 멀리: {farS}')

    # 버튼 클릭 → 쓰다듬기 (0.7초 = 42프레임을 debugStep 으로: 콩콩 rigY · 꼬리 · 하트 · 말풍선 · 플레이어 손짓 · 버튼 라벨)
    petres = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, d = W.deer;
        const clickEl = document.getElementById('ctx-taeyang');
        const petT0 = +T.petT.toFixed(2);
        clickEl.click();
        let maxRigY = 0, maxTail = 0, maxHearts = W.taeyangHearts.length, maxBubbles = 0, maxArmR = -9, maxArmL = 9, labelMid = '';
        for (let i = 0; i < 42; i++) {
          W.debugStep(1, 1/60);
          maxRigY = Math.max(maxRigY, T.rig.position.y);
          maxTail = Math.max(maxTail, Math.abs(T.tail.rotation.y));
          maxHearts = Math.max(maxHearts, W.taeyangHearts.length);
          maxBubbles = Math.max(maxBubbles, W.taeyangState().bubbles);
          maxArmR = Math.max(maxArmR, d.arms.R.rotation.z); maxArmL = Math.min(maxArmL, d.arms.L.rotation.z);
          if (i >= 12 && i <= 24) labelMid = clickEl.querySelector('.lbl').textContent.trim();
        }
        return { petCount: T.petCount, petT0, petT: +T.petT.toFixed(2), maxRigY: +maxRigY.toFixed(3), maxTail: +maxTail.toFixed(2),
          maxHearts, maxBubbles, maxArmR: +maxArmR.toFixed(2), maxArmL: +maxArmL.toFixed(2), labelMid, lastLine: T.lastLine,
          eyeSY: +T.eyes[0].scale.y.toFixed(2) };
      }""")
    pcfg = await pg.evaluate("() => window.__WT.taeyangConfig().petLines")
    print('PET', json.dumps(petres, ensure_ascii=False), flush=True)
    chk({'click pets dog (petCount 1, petT -1→running)': petres['petCount'] == 1 and petres['petT0'] == -1 and petres['petT'] > 0,
         'hearts + sparkle particles spawned (>= 9+3)': petres['maxHearts'] >= 10,
         'speech bubble shown (random pet line)': petres['maxBubbles'] >= 1 and petres['lastLine'] in pcfg,
         'tail wags fast while petted': petres['maxTail'] >= 0.6,
         'hop (rig rises > 0.03)': petres['maxRigY'] > 0.03,
         'happy eyes squint during pet': petres['eyeSY'] < 0.9,
         'player waves (arms up)': petres['maxArmR'] > 0.8 and petres['maxArmL'] < -0.8,
         'button label during pet': petres['labelMid'] == '쓰다듬는 중…'},
        f'{tag} ④-2 쓰다듬기 클릭 — hearts {petres["maxHearts"]} · bubble {petres["lastLine"]!r} · tail {petres["maxTail"]} · rigY {petres["maxRigY"]} · eyeSY {petres["eyeSY"]} · arms {petres["maxArmR"]}/{petres["maxArmL"]} · btn {petres["labelMid"]!r}')
    await pg.evaluate("() => { window.__WT.debugStep(95, 1/60); }")   # 1.58초 → 종료
    pe = await pg.evaluate(STATE_JS)
    # 직접 톡 → 쓰다듬기
    tap = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.camera.updateMatrixWorld(true);
        const p = W.projectPoint(T.root.position.x, OY + 0.45, T.root.position.z);
        const x = p.x * window.innerWidth, y = p.y * window.innerHeight;
        const before = T.petCount; W.tapAt(x, y); const after = T.petCount;
        return { before, after, px: Math.round(x), py: Math.round(y), proj: p }; }""")
    chk({'pet animation ends (petT -1)': pe['petT'] < 0,
         'direct tap on dog pets it': tap['after'] == tap['before'] + 1},
        f'{tag} ④-3 쓰다듬기 종료 · 직접 톡({tap["px"]},{tap["py"]}) → petCount {tap["before"]}→{tap["after"]}')
    await pg.evaluate("() => { window.__WT.debugStep(30, 1/60); }")   # petCd 해제

    # 멀리서 태양이 톡 → 안내만 (쓰다듬기 안 됨)
    farTap = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.player.pos.set(0, OY + 0.04, 16.9); W.debugStep(2, 1/60);
        W.camera.updateMatrixWorld(true);
        const p = W.projectPoint(T.root.position.x, OY + 0.45, T.root.position.z);
        const before = T.petCount; W.tapAt(p.x * innerWidth, p.y * innerHeight);
        return { before, after: T.petCount, toast: document.getElementById('toast').textContent }; }""")
    chk({'far tap does not pet, shows guide toast': farTap['after'] == farTap['before'] and '가까이' in farTap['toast']},
        f'{tag} ④-4 멀리서 톡 — petCount 유지 · 안내 {farTap["toast"]!r}')
    await dbgshot(pg, f'{tag}_04_pet')

    # ---------- ⑤ 눈덩이 보호 ----------
    # (a) 근처(PROTECT_R 안)에서 던지기 차단
    near = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(2.0, 10.0, 0); W.player.pos.set(2.0, OY + 0.04, 11.2); W.player.baseY = OY + 0.04;
        W.setSnow(6); W.snowballs.slice().forEach((b) => W.scene.remove(b.mesh)); W.snowballs.length = 0;
        const b0 = W.snowballs.length; W.state.throwCooldown = 0; W.throwSnowball(); W.state.throwCooldown = 0;
        return { balls: W.snowballs.length - b0, snow: W.getSnow(), toast: document.getElementById('toast').textContent,
          block: W.taeyangThrowBlocked(0) }; }""")
    chk({'near dog: throw blocked, no ball, snow kept': near['balls'] == 0 and near['snow'] == 6 and near['block'] == 'near',
         'guide toast shown': near['toast'] == '태양이 근처에는 눈덩이를 던질 수 없어요 🐾'},
        f'{tag} ⑤-1 근처 던지기 차단 :: {near}')

    # (b) 멀리서 태양이를 조준 → 차단
    aim = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(2.0, 5.0, 0); W.player.pos.set(2.0, OY + 0.04, 14.2); W.player.baseY = OY + 0.04;
        W.player.yaw = Math.atan2(T.root.position.x - W.player.pos.x, T.root.position.z - W.player.pos.z); W.state.throwCooldown = 0;
        const b0 = W.snowballs.length; W.throwSnowball(); W.state.throwCooldown = 0;
        return { balls: W.snowballs.length - b0, snow: W.getSnow(), toast: document.getElementById('toast').textContent, block: W.taeyangThrowBlocked(W.player.yaw) }; }""")
    chk({'aiming at dog from afar: blocked': aim['balls'] == 0 and aim['snow'] == 6 and aim['block'] == 'aim' and '태양이 근처에는' in aim['toast']},
        f'{tag} ⑤-2 태양이 조준 차단 :: {aim}')

    # (c) 멀리서 다른 방향(친구끼리) → 던지기 가능
    away = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.player.pos.set(2.0, OY + 0.04, 14.2); W.player.yaw = 0; W.state.throwCooldown = 0;
        const b0 = W.snowballs.length; W.throwSnowball(); W.state.throwCooldown = 0;
        const ball = W.snowballs[W.snowballs.length - 1];
        return { balls: W.snowballs.length - b0, snow: W.getSnow(), block: W.taeyangThrowBlocked(0),
          ballPos: ball ? { x: +ball.mesh.position.x.toFixed(2), y: +ball.mesh.position.y.toFixed(2), z: +ball.mesh.position.z.toFixed(2) } : null }; }""")
    chk({'throwing elsewhere in cabin still works (friends)': away['balls'] == 1 and away['snow'] == 5 and away['block'] == ''},
        f'{tag} ⑤-3 친구끼리(다른 방향) 던지기 가능 :: {away}')

    # (d) 날아가는 눈덩이가 보호 반경에 들어오면 부드럽게 소멸
    proj = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.snowballs.slice().forEach((b) => W.scene.remove(b.mesh)); W.snowballs.length = 0;
        W.debugStep(160, 1/60);                       // 남은 하트·말풍선 정리
        const tx = T.root.position.x, tz = T.root.position.z;
        const h0 = W.taeyangHearts.length;
        // 태양이에게 곧장 날아오는 눈덩이 (보호 반경 밖 4.5m 에서 출발)
        W.spawnRemoteSnowball({ x: tx + 3.2, y: OY + 0.6, z: tz + 3.2, vx: -8.0, vy: 0.5, vz: -8.0 });
        const n0 = W.snowballs.length;
        let minD = 99, frames = 0;
        for (let i = 0; i < 90; i++) {
          W.debugStep(1, 1/60); frames++;
          if (W.snowballs.length === 0) break;
          const b = W.snowballs[0].mesh.position;
          minD = Math.min(minD, Math.hypot(b.x - T.root.position.x, b.z - T.root.position.z));
        }
        const after = W.snowballs.length;
        const h1 = W.taeyangHearts.length;
        // (e) 보호 반경 밖 눈덩이는 그대로 (안 지워짐)
        W.spawnRemoteSnowball({ x: tx + 3.0, y: OY + 2.0, z: tz, vx: 0, vy: 1.6, vz: 0 });
        for (let i = 0; i < 6; i++) W.debugStep(1, 1/60);
        const farAlive = W.snowballs.length;
        W.snowballs.slice().forEach((b) => W.scene.remove(b.mesh)); W.snowballs.length = 0;
        return { n0, after, frames, minD: +minD.toFixed(2), h0, heartsGained: h1 - h0, farAlive,
          hitT: +(W.state.hitT || 0).toFixed(2), protectR: W.taeyangConfig().protectR };
      }""")
    chk({'flying snowball entering protect zone is removed': proj['n0'] == 1 and proj['after'] == 0,
         'removed at the zone edge (>= 1.95m before reaching dog)': proj['minD'] >= 1.95,
         'soft poof: hearts + no hit state': proj['heartsGained'] >= 2 and proj['hitT'] == 0,
         'ball outside protect zone untouched': proj['farAlive'] == 1},
        f'{tag} ⑤-4 날아든 눈덩이 소멸 :: {proj}')

    # (f) 로컬 눈덩이도 같은 보호 (던진 공을 태양이 쪽으로 돌려 실험)
    local = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.snowballs.slice().forEach((b) => W.scene.remove(b.mesh)); W.snowballs.length = 0;
        W.setSnow(6); W.player.pos.set(2.0, OY + 0.04, 14.2); W.player.yaw = 0; W.state.throwCooldown = 0; W.throwSnowball(); W.state.throwCooldown = 0;
        const ball = W.snowballs[0]; if (!ball) return { spawned: false };
        ball.mesh.position.set(T.root.position.x, OY + 0.7, T.root.position.z + 1.5);
        ball.vel.set(0, 0, -6); ball.life = 3.0;
        let frames = 0; for (let i = 0; i < 30 && W.snowballs.length; i++) { W.debugStep(1, 1/60); frames++; }
        return { spawned: true, left: W.snowballs.length, frames, hitT: +(W.state.hitT || 0).toFixed(2) };
      }""")
    chk({'local snowball also vanishes at protect zone': local.get('spawned') is True and local['left'] == 0 and local['hitT'] == 0},
        f'{tag} ⑤-5 내가 던진 눈덩이도 보호 :: {local}')
    await dbgshot(pg, f'{tag}_05_snow')

    # ---------- ⑥ 회귀 ----------
    reg = await pg.evaluate("""() => { const W = window.__WT, world = W.world;
        const cws = world.cabinWindows || [];
        let glass = 0; world.cabinRoom.traverse((o) => { if (o.isMesh && o.material && o.material.transparent && o.material.opacity < 0.3 && o.geometry && o.geometry.type === 'PlaneGeometry' && Math.abs(o.geometry.parameters.width - 3.3) < 0.01) glass++; });
        // 침대 이불: 눕기 → 퀼트 보임/상자 숨김
        W.state.roomPose = 'bed';
        W.debugStep(3, 1/60);
        const bed = { quilt: !!(world.roomBedQuilt && world.roomBedQuilt.visible), blanket: !!(world.roomBedBlanket && world.roomBedBlanket.visible) };
        W.state.roomPose = null; W.debugStep(3, 1/60);
        const bedBack = { quilt: !!(world.roomBedQuilt && world.roomBedQuilt.visible), blanket: !!(world.roomBedBlanket && world.roomBedBlanket.visible) };
        // 꼬리잡기 모집 팝업 마크업
        const tt = { card: !!document.getElementById('tt-invite-card'), join: (document.getElementById('tt-invite-join') || {}).textContent || '',
          kicker: !!document.querySelector('.tt-ib-kicker') };
        // 양면 투표판
        const vb = { front: !!(world.voteBoard && world.voteBoard.group), hair: !!(world.hairVoteBoard), backSideFn: typeof W.voteBoardBackSide === 'function' };
        // 눈사람 5개 영구고정 (DB 읽기 결과)
        const sm = world.snowmen || [];
        const pinned = %s.map((id) => sm.filter((s) => s.snowId === id).length);
        return { windows: cws.length, glass, bed, bedBack, tt, vb, pinned, pinnedTotal: pinned.reduce((a, b) => a + b, 0) };
      }""" % json.dumps(PINNED_IDS))
    print('REGRESSION', json.dumps(reg, ensure_ascii=False), flush=True)
    chk({'cabin transparent windows 4': reg['windows'] == 4 and reg['glass'] >= 4,
         'bed quilt tight (visible when lying, box hidden) & restore': reg['bed']['quilt'] is True and reg['bed']['blanket'] is False and reg['bedBack']['quilt'] is False and reg['bedBack']['blanket'] is True,
         'tail-tag invite popup markup': reg['tt']['card'] is True and reg['tt']['join'] == '바로 참여하기' and reg['tt']['kicker'] is False,
         'two-sided vote board': reg['vb']['front'] is True and reg['vb']['hair'] is True and reg['vb']['backSideFn'] is True,
         '5 pinned snowmen (DB read)': reg['pinnedTotal'] == 5 and all(n == 1 for n in reg['pinned'])},
        f'{tag} ⑥ 회귀 — 창문 {reg["windows"]}개(유리 {reg["glass"]}) · 이불 밀착 {reg["bed"]}→복원 {reg["bedBack"]} · 꼬리잡기 팝업 {reg["tt"]} · 양면 투표판 {reg["vb"]} · 영구고정 눈사람 {reg["pinned"]}')
    await dbgshot(pg, f'{tag}_06_reg')

    await pg.evaluate("() => { window.__exitCabinForGame(); window.__WT.debugStep(1, 1/60); }")
    await pg.wait_for_timeout(1300)
    after = await pg.evaluate(STATE_JS)
    chk({'hidden again after leaving cabin': after['visible'] is False and after['inCabin'] is False},
        f'{tag} ①-b 오두막 밖으로 나가면 다시 숨김 :: visible {after["visible"]}')
    return ms


async def screenshots(pg):
    """근접 · 오두막 전체 · 쓰다듬기 3장"""
    await pg.evaluate("() => { window.__enterCabinForGame(); }")
    await pg.wait_for_timeout(2400)
    await pg.evaluate("() => { window.__WT.debugStep(20, 1/60); }")

    # ---- 1) 근접 (앞 3/4) — 구도용으로 플레이어만 숨기고 가운데 '나가기' 버튼 잠시 숨김 ----
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(2.0, 11.0, -0.42); W.player.pos.set(2.0, OY + 0.04, 11.0); W.player.baseY = OY + 0.04;
        W.deer.root.visible = false; document.getElementById('ctx-cabin').style.visibility = 'hidden';
        W.view.yaw = -0.42; W.view.pitch = 0.13; W.view.dist = 3.05;
        W.debugStep(12, 1/60); W.snapCamera(); }""")
    await pg.wait_for_timeout(1500)
    p_close = f'{SHOT_DIR}/am35_taeyang_close.png'
    await shot(pg, p_close)

    # ---- 2) 오두막 전체 — 실제 플레이어 시점 (문 쪽에서 방 안을 바라봄) ----
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        document.getElementById('ctx-cabin').style.visibility = '';
        W.deer.root.visible = true;
        W.taeyangPut(1.5, 5.9, -0.5);
        W.player.pos.set(-0.5, OY + 0.04, 8.5); W.player.baseY = OY + 0.04; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI;
        W.view.yaw = 0.0; W.view.pitch = 0.20; W.view.dist = 8.6;
        W.debugStep(40, 1/60); W.snapCamera(); }""")
    await pg.wait_for_timeout(1500)
    p_cabin = f'{SHOT_DIR}/am35_taeyang_cabin.png'
    await shot(pg, p_cabin)

    # ---- 3) 쓰다듬기 — 하트·말풍선·콩콩·플레이어 손짓 ----
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(1.6, 9.4, 0.4);
        W.player.pos.set(0.5, OY + 0.04, 11.1); W.player.baseY = OY + 0.04;
        W.player.yaw = Math.atan2(1.6 - 0.5, 9.4 - 11.1); W.player.targetYaw = W.player.yaw;
        W.view.yaw = 0.30; W.view.pitch = 0.20; W.view.dist = 5.6;
        W.debugStep(20, 1/60); W.snapCamera(); }""")
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { window.__WT.state.throwCooldown = 0; document.getElementById('ctx-taeyang').click(); window.__WT.debugStep(13, 1/60); }")
    await pg.wait_for_timeout(900)
    p_pet = f'{SHOT_DIR}/am35_taeyang_pet.png'
    await shot(pg, p_pet)
    info = await pg.evaluate(STATE_JS)
    chk({'pet shot captured mid-petting (hearts>=6, bubble>=1, petT>0)': info['hearts'] >= 6 and info['bubbles'] >= 1 and info['petT'] > 0 and info['petCount'] >= 1},
        f'⑦ 쓰다듬기 스크린샷 시점 상태 :: hearts {info["hearts"]} · bubble {info["lastLine"]!r} · petT {info["petT"]} · rigY {info["rigY"]}')
    await pg.evaluate("() => window.__WT.debugStep(120, 1/60)")
    return p_close, p_cabin, p_pet


async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    static_checks()
    res = {}

    # ---------- 모바일 390×844 (별도 브라우저) ----------
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx, pg, errs, cerr, http_bad = await setup_page(br, {'width': 390, 'height': 844}, True)
        scripts = await pg.evaluate("() => Array.from(document.scripts).map((s) => s.src).filter((s) => s.includes('main.js'))")
        chk({'scripts am35': any(f'main.js?v={VER}' in s for s in scripts)}, 'M 로드 스크립트 main.js?v=' + VER)
        await cabin_suite(pg, 'M')
        print('MOBILE_ERRORS', json.dumps({'pageerror': errs[:5], 'console': cerr[:5], 'http_bad': http_bad[:5], 'writes_stubbed': len(WRITES)}, ensure_ascii=False), flush=True)
        chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(http_bad) == 0,
             'loopErr null': (await pg.evaluate("() => window.__wcLoopErr || null")) is None},
            'M ⑦ 모바일 오류 0')
        await ctx.close(); await br.close()

    # ---------- 데스크톱 1280×800 (별도 브라우저) ----------
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx, pg, errs, cerr, http_bad = await setup_page(br, {'width': 1280, 'height': 800}, False)
        await cabin_suite(pg, 'D')
        p_close, p_cabin, p_pet = await screenshots(pg)
        res = {'close': p_close, 'cabin': p_cabin, 'pet': p_pet}
        print('D_ERRORS', json.dumps({'pageerror': errs[:5], 'console': cerr[:5], 'http_bad': http_bad[:5], 'writes_stubbed': len(WRITES)}, ensure_ascii=False), flush=True)
        chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(http_bad) == 0,
             'DB writes stubbed only': all(w.startswith(('POST', 'PATCH', 'DELETE')) for w in WRITES),
             'loopErr null': (await pg.evaluate("() => window.__wcLoopErr || null")) is None},
            'D ⑦ 데스크톱 오류 0')
        await ctx.close(); await br.close()

    # 로컬 실행에서도 downloads 에 3장 사본 저장 (라이브 실행이 덮어쓴다)
    if MODE == 'local':
        for k, p in res.items():
            if p and os.path.exists(p):
                shutil.copyfile(p, f"{DL}/am35_taeyang_{k}.png")
    fails = [n for n, ok in FAILS if not ok]
    print('SUMMARY', json.dumps({'mode': MODE, 'ver': VER, 'total': len(FAILS), 'fail': len(fails), 'fails': fails}, ensure_ascii=False), flush=True)
    print('SHOTS', json.dumps(res, ensure_ascii=False), flush=True)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
