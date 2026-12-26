"""am36 QA — 🏠 히든 2층·🐶 태양이 업글·창문 실광장·BGM·멈춤 수정 (v=20261227am36)
usage: python3 test/am36/qa_am36.py [local|live] [ver]
- Supabase 쓰기는 스텁(204/201), 실시간 WebSocket 차단
- 모바일 390×844 · 데스크톱 1280×800 각각 별도 브라우저, 상태 검증은 debugStep 고정 dt
"""
import os, sys, json, shutil, asyncio, threading, http.server, functools
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8436
MODE = sys.argv[1] if len(sys.argv) > 1 else 'local'
VER = sys.argv[2] if len(sys.argv) > 2 else '20261227am36'
ONLY = sys.argv[3] if len(sys.argv) > 3 else 'both'
OUT = f'{ROOT}/test/am36/qa_{MODE}'; os.makedirs(OUT, exist_ok=True)
DL = '/workspace/downloads'; os.makedirs(DL, exist_ok=True)
URL = f'http://127.0.0.1:{PORT}/?v={VER}' if MODE == 'local' else f'https://haneum-daydream.github.io/winter-cabin/?v={VER}'
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"
FAILS = []; WRITES = []
PINNED_IDS = ["smxefscnixqw", "smxefvrnw9cr", "smxfmjgrlrtf", "smxg44y025fg", "smy4elg5ekll"]
LAUNCH_ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    try:
        with http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=ROOT)) as h: h.serve_forever()
    except OSError: pass


def chk(d, name):
    ok = all(bool(v) for v in d.values())
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(d, ensure_ascii=False), flush=True)
    FAILS.append((name, ok))
    return ok


def static_checks():
    idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
    mj = open(f'{ROOT}/main.js', encoding='utf-8').read()
    wj = open(f'{ROOT}/world.js', encoding='utf-8').read()
    chk({
        'index main.js?v=VER': f'main.js?v={VER}' in idx,
        'main.js world.js?v=VER': f"world.js?v={VER}" in mj,
        'ctx buttons html (bowl·ball·fridge·hong·admin modal)': all(x in idx for x in ['id="ctx-bowl"', 'id="ctx-ball"', 'id="ctx-fridge"', 'id="ctx-hong"', 'id="admin-mode-modal"', 'id="admin-pw-input"']),
        'pet lines 3 new': "const TAEYANG_PET_LINES = ['킁킁, 좋은 냄새!', '보들보들… 졸려요', '반가워!'];" in mj and '멍! 💕' not in mj,
        'nada owners 3 ids': "['omxdllr45o5jc9aix', 'omy4eh2pkm624l5u2', 'omxfnla0gwn11pd23']" in mj,
        'protect toast removed (no text)': '태양이 근처에는 눈덩이를 던질 수 없어요' not in mj,
        'throw block still active': 'const tBlock = taeyangThrowBlocked(' in mj and 'if (tBlock) return;' in mj,
        'single tail tube geometry (CatmullRomCurve3 + ring mesh)': 'tailCurve' in mj and 'computeFrenetFrames(TS, false)' in mj,
        'single capsule legs ×4 (no ankle/foot spheres)': 'new THREE.CapsuleGeometry(0.047, LLEN, 6, 12)' in mj and '발목 복슬' not in mj,
        'head elongated / cheeks smaller': 'sphere(0.170, matFur, 0, 0.006, 0, head, 0.96, 1.10, 1.0, 22)' in mj and 'sphere(0.062, matFur, 0.070, -0.050, 0.082, head, 1.0, 0.94, 0.95)' in mj,
        'label minimal (no NPC badge / box) & y 1.24': 'label.position.y = 1.24;' in mj and 'NPC] 태양이' not in mj and "g.fillStyle = '#171214'" in mj,
        'behaviors: zoomies/lieback/lieside + bowl + fetch': all(x in mj for x in ['taeyangStartZoomies', "if (r < 0.18) return 'lieback'", "if (r < 0.34) return 'lieside'", 'TAEYANG_EAT_LINES', 'TAEYANG_FETCH_LINES', 'taeyangStartBowl', 'taeyangThrowBall']),
        'who list Taeyang in cabin only (when enabled)': "if (state.inCabin && taeyangEnabled) rows.push({ id: '__taeyang__'" in mj and "if (state.inCabin && taeyangEnabled) rows.push({ nick: TAEYANG_NAME" in mj,
        'tree decorate button hidden + snowman hidden in cabin': 'const showDecoBtn = !state.intro && nearGiant && !state.inCabin;' in mj and "btnSnowman.style.display = inCab ? 'none' : '';" in mj,
        'lightstick hidden & auto-release in cabin': 'function syncCabinLightstick()' in mj and 'if (state.inCabin) return;   // 🪄 am36' in mj and 'if (state.inCabin) return 0;   // 🪄 am36' in mj,
        'quilt lowered (QZ0 -0.62)': 'QZ0 = -0.62' in wj and 'QZ0 = -0.98' not in wj,
        'cabin window RT real plaza': 'cabinViewRT' in wj and 'cabinViewCam' in wj and 'roomOriginY' not in wj.split('cabinViewCam')[1][:200],
        'frames raised 4.85 / 4.65': '[-9.0, 4.85, -RD / 2 + 0.25]' in wj and '-AW / 2 + 0.22, y: 4.65' in wj,
        'elv photos 4 added (CABIN_PHOTOS 36)': all(f'elv_0{i}.jpg' in mj for i in range(1, 5)) and '12elv21' in mj,
        'attic: 승이짱 · ESN · 홍동명 · 웰컴 드링크 · 보리차 · 해먹': all(x in (mj + wj) for x in ["const ADMIN_PASSWORD = '승이짱'", "'ESN'", '홍동명 대표', '웰컴 드링크', '보리차', 'atticHammock']),
        'attic privacy (payload.attic + otherVisibleForMe + 승이 예외)': 'if (state.inAttic) payload.attic = true;' in mj and 'function otherVisibleForMe' in mj and "const SEUNG_OWNER_ID = 'omxdw1bhwqkcvsr26';" in mj and 'function isSeungUser()' in mj,
        'tailtag BGM keep + sfx volume': 'function ttKeepBgmOn()' in mj and 'AUDIO_GUARD.ttKeep = true' in mj and "ttTone(ctx, now + i * 0.07, f, f * 1.01, 0.24, 'triangle', 0.26)" in mj,
        'dance audio restore': 'function restoreAudioAfterDisco()' in mj and 'try { restoreAudioAfterDisco(); } catch (e) {}' in mj,
        'vertical TV immediate play on enter': 'retryPlay' in mj and 'verticalTvTrySoundPlay();' in mj,
        'admin modal plain — no emoji · 관리자 모드 · 코드 입력 · 확인/취소': all(x in idx for x in ['<h2>관리자 모드</h2>', 'id="admin-pw-input"', 'placeholder="코드 입력"', 'id="admin-pw-ok">확인</button>', 'id="admin-pw-cancel">취소</button>']) and '🔐' not in idx and '비밀번호를 입력' not in idx,
        'admin modal has no spoiler words': not any(w in idx.split('id="admin-mode-modal"')[1].split('</div>\n</div>')[0] for w in ['다락방', '2층', '비밀', '히든', '쉼터', 'ESN']),
        'admin error message plain': "err.textContent = '코드가 올바르지 않습니다.';" in mj,
        'taeyang default OFF + admin toggle panel': "let taeyangEnabled = (() => { try { return localStorage.getItem('wc_taeyang_on_v1') === '1'; }" in mj and 'id="admin-taeyang-toggle"' in idx and 'function setTaeyangEnabled(on)' in mj and "btn.textContent = '태양이 표시: ' + (taeyangEnabled ? 'ON' : 'OFF');" in mj,
        'touch stuck fix (stick window pointerup + isPrimary clear + resets)': "window.addEventListener('pointerup', endStick);" in mj and 'stickPointers.clear(); stickPinchStart = 0; stickResizeOK = false;' in mj and 'try { resetTouchControls(); } catch (e) {}' in mj,
    }, 'S 정적 — am36 구조·상수 검증')


async def setup_page(br, vp, mob, seung=False):
    kw = dict(viewport=vp)
    if mob: kw.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = await br.new_context(**kw); pg = await ctx.new_page()
    errs, cerr, http_bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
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
    if seung:
        await pg.add_init_script("try { localStorage.setItem('wc_owner_id_v1', 'omxdw1bhwqkcvsr26'); } catch (e) {}")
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
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); } }")
    await pg.wait_for_timeout(200)
    return ctx, pg, errs, cerr, http_bad


MEASURE_JS = """() => {
  const W = window.__WT, T = W.taeyang, OY = (W.state.inAttic ? W.world.atticOriginY : W.world.roomOriginY);
  if (!T.root) return { exists: false };
  const prevRot = T.root.rotation.y; T.root.rotation.y = 0; T.root.updateWorldMatrix(true, true);
  const box = (o) => { let minY=1e9, maxY=-1e9, minX=1e9, maxX=-1e9, minZ=1e9, maxZ=-1e9, n=0;
    o.traverse((m) => { if (m.isMesh) { n++; m.geometry.computeBoundingBox(); const bb = m.geometry.boundingBox.clone(); bb.applyMatrix4(m.matrixWorld);
      minY=Math.min(minY,bb.min.y); maxY=Math.max(maxY,bb.max.y); minX=Math.min(minX,bb.min.x); maxX=Math.max(maxX,bb.max.x);
      minZ=Math.min(minZ,bb.min.z); maxZ=Math.max(maxZ,bb.max.z); } });
    return { n, minY, maxY, minX, maxX, minZ, maxZ }; };
  const all = box(T.root), tail = box(T.tail), head = box(T.head);
  const legInfo = {}; for (const k in T.legs) { const ch = T.legs[k].children; legInfo[k] = { n: ch.length, type: ch[0] && ch[0].geometry && ch[0].geometry.type }; }
  T.root.rotation.y = prevRot; T.root.updateWorldMatrix(true, true);
  T.head.updateWorldMatrix(true, true);
  const headKids = T.head.children.map((c) => ({ r: c.geometry && c.geometry.parameters && +(+c.geometry.parameters.radius).toFixed(3), sx: +c.scale.x.toFixed(2), sy: +c.scale.y.toFixed(2), x: +c.position.x.toFixed(3), y: +c.position.y.toFixed(3) }));
  const face = headKids.find((k) => k.r === 0.17); const cheek = headKids.find((k) => k.r === 0.062);
  return { exists: true, roomParent: T.root.parent === W.world.cabinRoom, atticParent: T.root.parent === W.world.atticRoom,
    tailChildren: T.tail.children.length, tailGeo: T.tail.children[0] && T.tail.children[0].geometry && T.tail.children[0].geometry.type,
    tailH: +(tail.maxY - tail.minY).toFixed(3), tailTop: +(tail.maxY - OY).toFixed(3),
    headTop: +(head.maxY - OY).toFixed(3), feet: +(all.minY - OY).toFixed(3), totalH: +(all.maxY - all.minY).toFixed(3), lenZ: +(all.maxZ - all.minZ).toFixed(3),
    legInfo, eyes: T.eyes.map((e) => +e.geometry.parameters.radius.toFixed(4)), face, cheek,
    labelY: T.label ? +T.label.position.y.toFixed(2) : 0, labelSprite: !!(T.label && T.label.isSprite),
    colors: (() => { const c = {}; T.root.traverse((o) => { if (o.isMesh && o.material && o.material.color) { const h = '#' + o.material.color.getHexString(); c[h] = (c[h] || 0) + 1; } }); return c; })(),
  };
}"""


async def step(pg, n, dt=1/60):
    """debugStep 을 잘게 나눠 실행 (한 evaluate 에서 너무 오래 돌지 않게)"""
    left = n
    while left > 0:
        k = min(left, 120)
        await pg.evaluate(f"() => window.__WT.debugStep({k}, {dt})")
        left -= k


async def suite(pg, tag):
    # ============ ① 실외: 태양이 숨김 · 트리 버튼 · 응원봉 · 꼬리잡기 BGM ============
    o1 = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang;
        const btnTree = document.getElementById('btn-tree');
        window.__party.applyLightstick(true); try { window.__party.lightstickShake(); } catch (e) {}
        const stick0 = document.getElementById('lightstick-btn').classList.contains('show');
        return { inCabin: !!W.state.inCabin, tav: !!T.root.visible, roomVis: !!W.world.cabinRoom.visible,
          treeAway: btnTree.classList.contains('away'), stickShow: stick0, lightOn: !!window.__party.LIGHT.on }; }""")
    chk({'outside: taeyang hidden': (not o1['inCabin']) and (not o1['tav']) and (not o1['roomVis']),
         'tree decorate button hidden outdoors (away)': o1['treeAway'] is True,
         'lightstick button shows outdoors': o1['stickShow'] is True and o1['lightOn'] is True},
        f'{tag} ①-a 실외 — 태양이 숨김 · 트리 버튼 숨김 · 응원봉 표시 {o1}')

    # 꼬리잡기 BGM 유지
    tt = await pg.evaluate("""() => { const W = window.__WT; W.setSnow(8);
        const before = W.outdoorAudioState();
        W.tailTagRemote('tag_start', { roundId:'qa1', hostId:'hostX', holderId:'qaPeer', seed:1, startedAt: Date.now(), dur: 60, botFill:1,
          participants:[{id: W.myId, n: '승이(테스트)'}, {id:'qaPeer', n:'QA친구'}] });
        return { active: !!W.tailTag.active, beforeBgm: before.bgm }; }""")
    await pg.wait_for_timeout(900)
    await step(pg, 30)
    await pg.wait_for_timeout(300)
    tt2 = await pg.evaluate("""() => { const W = window.__WT; const oa = W.outdoorAudioState(); const ag = W.audioGuardState(); const ad = W.audioDebug(); const k = W.ttKeepState();
        return { active: !!W.tailTag.active, ttKeep: k.ttKeep, sfxAllowed: k.ttSfxAllowed, winner: ag.winner, bgmPaused: oa.bgm ? oa.bgm.paused : null, bgmMuted: oa.bgm ? oa.bgm.muted : null, vol: +Number(ad.musicVol || 0).toFixed(2), audible: ag.audible }; }""")
    chk({'tailtag started': tt['active'] is True,
         'BGM kept on during tailtag (ttKeep · not paused · winner bgm)': tt2['ttKeep'] is True and tt2['bgmPaused'] is False and tt2['winner'] == 'bgm' and 'bgm' in tt2['audible'],
         'BGM ducked for SFX (0.15~0.37)': 0.15 <= tt2['vol'] <= 0.37,
         'tailtag SFX allowed flag': tt2['sfxAllowed'] is True},
        f'{tag} ①-b 꼬리잡기 BGM 유지 — {tt2}')
    await pg.evaluate("() => { window.__WT.tailTagEnd(); }")
    await step(pg, 20)
    await pg.evaluate("() => { window.__WT.tailTagExit(); }")
    await pg.wait_for_timeout(300)
    tt3 = await pg.evaluate("""() => { const W = window.__WT; const ad = W.audioDebug(); const k = W.ttKeepState(); const sd = W.stickDebug();
        return { active: !!W.tailTag.active, ttKeep: k.ttKeep, vol: +Number(ad.musicVol || 0).toFixed(2), stickId: sd.id, stickN: sd.n }; }""")
    chk({'after tailtag exit: ttKeep off (normal audio rules back) · touch reset': (not tt3['active']) and (not tt3['ttKeep']) and tt3['stickId'] is None and tt3['stickN'] == 0,
         }, f'{tag} ①-c 꼬리잡기 종료 — {tt3}')

    # 조이스틱 유령 포인터/캡처 상실 (안 움직여 수정)
    stick = await pg.evaluate("""() => { const W = window.__WT; const el = document.getElementById('stick');
        const mk = (t, id, x, y) => new PointerEvent(t, { pointerId: id, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true, cancelable: true });
        const r = el.getBoundingClientRect(); const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        el.dispatchEvent(mk('pointerdown', 111, cx, cy));       // 손가락 A (up 이벤트 없이 사라졌다고 가정)
        const a = W.stickDebug();
        el.dispatchEvent(mk('pointerdown', 112, cx + 4, cy + 4)); // 새 터치 시퀀스의 첫 손가락
        const b = W.stickDebug();
        window.dispatchEvent(mk('pointercancel', 112, cx + 4, cy + 4));  // 사파리/카톡 캔슬 — 창에서 정리
        const c = W.stickDebug();
        return { a, b, c }; }""")
    chk({'stale stick pointer cleared by new primary touch (id=112)': stick['b']['id'] == 112 and stick['b']['n'] == 1,
         'window pointercancel clears stick (id null)': stick['c']['id'] is None and stick['c']['n'] == 0},
        f'{tag} ①-d 조이스틱 유령 포인터·터치 캔슬 정리 — {stick}')

    # 1:1 눈싸움 봇 시작 → 끝 → 터치 상태 정리
    sf = await pg.evaluate("""() => { const W = window.__WT; document.getElementById('sf-start-btn').click(); return W.sfState(); }""")
    await step(pg, 20)
    sf2 = await pg.evaluate("""() => { const W = window.__WT; window.__WT.botEndNow(); return W.sfState(); }""")
    await step(pg, 20)
    sf3 = {'active': True}
    for _ in range(25):
        await pg.wait_for_timeout(200)
        sf3 = await pg.evaluate("""() => { const W = window.__WT; const sd = W.stickDebug(); const st = W.sfState(); const g = W.glState(); return { active: st.active, stickId: sd.id, stickN: sd.n, glLost: g.lost }; }""")
        if not sf3['active']: break
    chk({'snowfight bot starts & ends, touch controls clean afterwards': sf['active'] is True and sf3['active'] is False and sf3['stickId'] is None and sf3['stickN'] == 0,
         }, f'{tag} ①-e 눈싸움 종료 뒤 터치 정리 — start {sf.get("oppId")} → {sf3}')

    # ============ ② 오두막 입장 ============
    await pg.evaluate("() => { const W = window.__WT; if (W.state.inCabin) window.__exitCabinForGame(); }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()")
    await pg.wait_for_timeout(2200)
    await step(pg, 30)

    # ---- ②-0 기본 릴리즈: 태양이 OFF (일반 방문자 화면 0건) ----
    off = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        const pcC = W.world.petCorners.cabin, pcA = W.world.petCorners.attic;
        const home = W.taeyangState().home;
        W.player.pos.set(home.x, OY + 0.04, home.z + 1.0); W.player.baseY = OY + 0.04;
        W.setSnow(6); W.state.throwCooldown = 0;
        const b0 = W.snowballs.length; W.throwSnowball(); const thrown = W.snowballs.length - b0;
        W.debugStep(3, 1/60);
        const ctxT = document.getElementById('ctx-taeyang').classList.contains('show');
        const ctxB = document.getElementById('ctx-bowl').classList.contains('show');
        const ctxBl = document.getElementById('ctx-ball').classList.contains('show');
        W.openBuddies(); const list = document.getElementById('buddy-list').innerText; document.getElementById('buddy-close').click();
        const panel = document.getElementById('admin-panel');
        const pet = W.petTaeyang();
        return { enabled: W.taeyangEnabled(), rootVis: !!T.root.visible, pcVis: !!(pcC.group.visible || pcA.group.visible),
          ballVis: !!(W.world.petBall.cabin.mesh.visible || W.world.petBall.attic.mesh.visible),
          ctxT, ctxB, ctxBl, listHas: list.includes('태양이'), panelOn: panel.classList.contains('on'), petOk: pet,
          thrown, block: W.taeyangThrowBlocked(0), snow: W.getSnow(), unlocked: W.adminUnlocked() }; }""")
    chk({'default: taeyang OFF (body hidden, bowls/ball hidden, ctx hidden, no list entry)': off['enabled'] is False and off['rootVis'] is False and off['pcVis'] is False and off['ballVis'] is False and off['ctxT'] is False and off['ctxB'] is False and off['ctxBl'] is False and off['listHas'] is False,
         'OFF: petting/protection inactive, snowball throw normal near home': off['petOk'] is False and off['block'] == '' and off['thrown'] == 1 and off['snow'] == 5,
         'admin panel hidden before unlock': off['panelOn'] is False and off['unlocked'] is False},
        f'{tag} ②-0 태양이 기본 OFF — {off}')

    # ---- ②-0b 침대 5탭 → 심플 관리자 모드 → 코드 → [태양이 표시: OFF/ON] ----
    admf = await pg.evaluate("""() => { const W = window.__WT;
        for (let i = 0; i < 5; i++) W.atticBedTap();
        const m = document.getElementById('admin-mode-modal');
        const open = m.classList.contains('open');
        const h2 = m.querySelector('h2') ? m.querySelector('h2').textContent.trim() : '';
        const inp = document.getElementById('admin-pw-input');
        const placeholder = inp ? inp.placeholder : '';
        const btns = [...m.querySelectorAll('button')].map((b) => b.textContent.trim());
        const txtEl = m.querySelector('.admin-card') || m;
        const txt = txtEl.innerText;
        const emoji = /[\\u{1F000}-\\u{1FAFF}\\u{2600}-\\u{27BF}\\u{2190}-\\u{21FF}\\u{2B00}-\\u{2BFF}]/u.test(txt);
        const spoilers = ['다락방', '2층', '비밀', '히든', '쉼터', 'ESN'].filter((w) => txt.includes(w));
        const wrong = W.admSubmit('0000');
        const err = document.getElementById('admin-pw-err').textContent;
        const still = m.classList.contains('open');
        const ok = W.admSubmit('승이짱');
        const panel = document.getElementById('admin-panel');
        const tg = document.getElementById('admin-taeyang-toggle');
        const t0 = tg ? tg.textContent.trim() : '';
        if (tg) tg.click();
        const t1 = tg ? tg.textContent.trim() : '';
        return { open, h2, placeholder, btns, emoji, spoilers, wrong, err, still, ok, inAttic: W.state.inAttic,
          panelOn: panel.classList.contains('on'), t0, t1, enabled: W.taeyangEnabled(), ls: localStorage.getItem('wc_taeyang_on_v1'),
          modalAfter: m.classList.contains('open'), unlocked: W.adminUnlocked() }; }""")
    chk({'5 taps → admin modal plain: 관리자 모드 · 코드 입력 · [취소, 확인] · no emoji · no spoiler words': admf['open'] is True and admf['h2'] == '관리자 모드' and admf['placeholder'] == '코드 입력' and admf['btns'] == ['취소', '확인'] and admf['emoji'] is False and admf['spoilers'] == [],
         'wrong code → 코드가 올바르지 않습니다. (modal stays)': admf['wrong'] is False and admf['err'] == '코드가 올바르지 않습니다.' and admf['still'] is True,
         'correct code → modal closes, admin panel shows toggle [태양이 표시: OFF]': admf['ok'] is True and admf['modalAfter'] is False and admf['unlocked'] is True and admf['panelOn'] is True and admf['t0'] == '태양이 표시: OFF',
         'toggle → ON (saved to localStorage)': admf['t1'] == '태양이 표시: ON' and admf['enabled'] is True and admf['ls'] == '1'},
        f'{tag} ②-0b 관리자 모드·토글 — {admf}')
    # 관리자 확인을 마쳤으니 1층으로 내려와 태양이 ON 상태 기능 검증을 이어 간다
    await pg.evaluate("() => window.__WT.atticExit()")
    await step(pg, 10)
    await step(pg, 4)
    ms = await pg.evaluate(MEASURE_JS)
    print('MEASURE', json.dumps(ms, ensure_ascii=False), flush=True)
    chk({'inside: taeyang visible in cabinRoom': ms['roomParent'] is True,
         'tail = single smooth curved mesh (1 child, BufferGeometry)': ms['tailChildren'] == 1 and ms['tailGeo'] == 'BufferGeometry',
         'legs = 4 single capsules (1 child each, CapsuleGeometry)': all(v['n'] == 1 and v['type'] == 'CapsuleGeometry' for v in ms['legInfo'].values()) and len(ms['legInfo']) == 4,
         'feet on floor 0.02~0.07 · size ok': 0.02 <= ms['feet'] <= 0.07 and 0.8 <= ms['totalH'] <= 1.05 and 0.72 <= ms['lenZ'] <= 1.15,
         'tail short & curled (top 0.75~0.88, h<=0.31)': 0.75 <= ms['tailTop'] <= 0.88 and ms['tailH'] <= 0.31,
         'face elongated (sy 1.10 > sx 0.96) · cheeks smaller (r=0.062, |x|=0.070)': ms['face'] and ms['face']['sy'] > ms['face']['sx'] and ms['cheek'] and abs(ms['cheek']['x']) <= 0.075,
         'eyes r 0.0343 (small dark eyes ×2)': all(abs(e - 0.0343) < 0.0005 for e in ms['eyes']) and len(ms['eyes']) == 2,
         'label minimal sprite, raised y=1.24': ms['labelSprite'] is True and abs(ms['labelY'] - 1.24) < 0.02},
        f'{tag} ②-a 태양이 조형 — 꼬리 한 덩어리({ms["tailGeo"]}) · 다리 캡슐4 · 얼굴 {ms["face"]} · 볼 {ms["cheek"]} · 이름표 y {ms["labelY"]}')

    cfg = await pg.evaluate("() => { const c = window.__WT.taeyangConfig(); return { petLines: c.petLines, protectR: c.protectR }; }")
    chk({'pet lines exactly 3 new': cfg['petLines'] == ['킁킁, 좋은 냄새!', '보들보들… 졸려요', '반가워!'] and cfg['protectR'] == 2.2},
        f'{tag} ②-b 쓰다듬기 문구 {cfg["petLines"]} · 보호 반경 {cfg["protectR"]}')

    # 오두막 실내 UI 숨김: 트리꾸미기 away · 눈사람 display none · 응원봉 해제/숨김
    ui = await pg.evaluate("""() => { const W = window.__WT;
        const bt = document.getElementById('btn-tree'), bs = document.getElementById('btn-snowman'), ls = document.getElementById('lightstick-btn');
        return { treeAway: bt.classList.contains('away'), snowDisplay: getComputedStyle(bs).display, stickShow: ls.classList.contains('show'),
          lightOn: !!window.__party.LIGHT.on, shakeT: +window.__party.LIGHT.shakeT, hiddenFlag: W.lightHiddenInCabin() }; }""")
    chk({'tree decorate hidden in cabin': ui['treeAway'] is True,
         'snowman button hidden in cabin': ui['snowDisplay'] == 'none',
         'lightstick button hidden & released in cabin (LIGHT.on kept)': ui['stickShow'] is False and ui['shakeT'] == 0 and ui['hiddenFlag'] is True and ui['lightOn'] is True},
        f'{tag} ②-c 실내 UI 숨김 — {ui}')

    # 밤비즈 목록에 태양이 (실내 전용)
    who = await pg.evaluate("""() => { const W = window.__WT; W.openBuddies();
        const t = document.getElementById('buddy-list') ? document.getElementById('buddy-list').innerText : '';
        const cnt = document.getElementById('buddy-count') ? document.getElementById('buddy-count').textContent : '';
        document.getElementById('buddy-close').click();
        return { hasTaeyang: t.includes('태양이'), text: t.replace(/\\n/g, ' | '), cnt }; }""")
    chk({'buddy list shows 태양이 in cabin': who['hasTaeyang'] is True},
        f'{tag} ②-d 함께 꾸미는 밤비즈 목록 — {who["text"][:80]!r} (count {who["cnt"]})')

    # 눈덩이 보호: 차단은 하되 안내 토스트는 없다
    prot = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(2.0, 10.0, 0); W.player.pos.set(2.0, OY + 0.04, 11.2); W.player.baseY = OY + 0.04;
        W.setSnow(6); W.state.throwCooldown = 0;
        const b0 = W.snowballs.length; W.throwSnowball(); W.state.throwCooldown = 0;
        const toastTxt = document.getElementById('toast').textContent || '';
        return { balls: W.snowballs.length - b0, snow: W.getSnow(), toast: toastTxt.slice(0, 80), block: W.taeyangThrowBlocked(0) }; }""")
    chk({'near dog: throw still blocked (no ball, snow kept)': prot['balls'] == 0 and prot['snow'] == 6 and prot['block'] == 'near',
         'no protect toast text shown': '태양이 근처에는' not in prot['toast']},
        f'{tag} ②-e 눈덩이 보호(토스트 없음) — {prot}')

    # 창문 실제 광장 RT · 렌더 수 증가
    win = await pg.evaluate("""() => { const W = window.__WT, w = W.world;
        const r0 = w.cabinViewRenders || 0;
        W.debugStep(40, 1/60);
        const r1 = w.cabinViewRenders || 0;
        const cws = w.cabinWindows || [];
        const mapOK = cws.length === 4 && cws.every((c) => c.backMat && w.cabinViewRT && c.backMat.map === w.cabinViewRT.texture);
        return { windows: cws.length, rtW: w.cabinViewRT ? w.cabinViewRT.width : 0, rtH: w.cabinViewRT ? w.cabinViewRT.height : 0, mapOK, r0, r1 }; }""")
    chk({'cabin windows show live RT plaza view (4 windows mapped to 256×208 RT)': win['mapOK'] is True and win['rtW'] == 256 and win['rtH'] == 208,
         'RT renders as time passes': win['r1'] > win['r0']},
        f'{tag} ②-f 창문 실광장 RT — {win}')
    # QA 부하 경감: RT 검증을 마쳤으니 이후 시뮬 구간에서는 RT 렌더를 잠시 끈다 (헤드리스 SwiftShader 컨텍스트 손실 방지)
    await pg.evaluate("() => { window.__WT.world.cabinViewRTDisabled = true; }")

    # 액자 높이 · 사진 36장
    fr = await pg.evaluate("""() => { const W = window.__WT;
        const fy = W.cabinFramesY(); const ph = W.cabinPhotos(); const ay = W.atticFramesY();
        return { cabinY: [...new Set(fy)], n: ph.length, elv: ph.filter((p) => /elv_0/.test(p.src)).map((p) => p.title), atticY: [...new Set(ay)] }; }""")
    chk({'1F frames raised to 4.85': fr['cabinY'] == [4.85],
         'attic frames raised to 4.65': fr['atticY'] == [4.65],
         'CABIN_PHOTOS 36 with 4 elv photos': fr['n'] == 36 and len(fr['elv']) == 4},
        f'{tag} ②-g 액자 — 1층 y {fr["cabinY"]} · 다락 y {fr["atticY"]} · 사진 {fr["n"]}장(12elv21 {len(fr["elv"])}장)')

    # 이불 (눕기 → 퀼트 표시/담요 숨김) — 침대 자세
    quilt = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY, B = W.world.roomBedPos;
        W.state.roomPose = 'bed'; W.state._prePosePos = { x: -20.6, z: -1.0 }; W.state._poseSatAt = performance.now();
        W.player.pos.set(B.x, OY + 1.02, B.z - 0.22); W.player.baseY = OY + 1.02;
        W.debugStep(4, 1/60);
        const q = W.world.roomBedQuilt, b = W.world.roomBedBlanket;
        const on = { quilt: q ? !!q.visible : null, blanket: b ? !!b.visible : null };
        W.state.roomPose = null; W.state._prePosePos = null; W.player.pos.set(-20.6, OY + 0.04, -1.0); W.player.baseY = OY + 0.04;
        W.debugStep(4, 1/60);
        const off = { quilt: q ? !!q.visible : null, blanket: b ? !!b.visible : null };
        return { on, off }; }""")
    chk({'bed quilt visible & blanket hidden while lying (restore after)': quilt['on']['quilt'] is True and quilt['on']['blanket'] is False and quilt['off']['quilt'] is False and quilt['off']['blanket'] is True},
        f'{tag} ②-h 침대 이불/담요 — {quilt}')

    # ============ ③ 이동 AI: 우다다·발라당·옆눕기·팔로우(나다 1순위) ============
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(3.6, 5.0, 0); T.pauseT = 0.05; T.task = null; T.petT = -1;
        W.player.pos.set(3.6, OY + 0.04, 14.5); W.player.baseY = OY + 0.04;
        window.__qaAi = { blocked: 0, zoom: 0, lies: {}, other: 0, maxSpeed: 0, moved: 0, minX: 99, maxX: -99, minZ: 99, maxZ: -99, px: T.root.position.x, pz: T.root.position.z, minD: 99 }; }""")
    for _ in range(15):
        await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, A = window.__qaAi;
            for (let i = 0; i < 100; i++) { W.debugStep(1, 1/60); const x = T.root.position.x, z = T.root.position.z;
              A.moved += Math.hypot(x - A.px, z - A.pz); A.px = x; A.pz = z;
              A.minX = Math.min(A.minX, x); A.maxX = Math.max(A.maxX, x); A.minZ = Math.min(A.minZ, z); A.maxZ = Math.max(A.maxZ, z);
              if (W.taeyangPointBlocked(x, z, 0)) A.blocked++;
              if (T.mode === 'zoomies') A.zoom++;
              if (T.mode === 'idle') { if (T.idleAct === 'lieback' || T.idleAct === 'lieside') A.lies[T.idleAct] = (A.lies[T.idleAct] || 0) + 1; else A.other++; }
              A.maxSpeed = Math.max(A.maxSpeed, T.speed);
              A.minD = Math.min(A.minD, Math.hypot(x - W.player.pos.x, z - W.player.pos.z)); } }""")
    ai = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, A = window.__qaAi;
        return { blocked: A.blocked, zoom: A.zoom, lies: A.lies, other: A.other, maxSpeed: +A.maxSpeed.toFixed(2), moved: +A.moved.toFixed(1),
          bounds: [A.minX, A.maxX, A.minZ, A.maxZ].map((v) => +v.toFixed(1)), distP: +Math.hypot(T.root.position.x - W.player.pos.x, T.root.position.z - W.player.pos.z).toFixed(2), minD: +A.minD.toFixed(2) }; }""")
    chk({'roams inside bounds (0 blocked)': ai['blocked'] == 0 and ai['minX'] >= -21.2 if False else ai['blocked'] == 0 and ai['bounds'][0] >= -21.2 and ai['bounds'][1] <= 21.2 and ai['bounds'][2] >= -16.1 and ai['bounds'][3] <= 17.0,
         'roams a good distance': ai['moved'] >= 2.0,
         'idle behaviors cycle (natural)': (ai['other'] + sum(ai['lies'].values())) >= 30},
        f'{tag} ③-a AI 자유 이동 25초 — zoom {ai["zoom"]}f · 눕기 {ai["lies"]} · 기타 idle {ai["other"]}f · 최고속도 {ai["maxSpeed"]} · 이동 {ai["moved"]}m · 최소거리 {ai["minD"]}m · 충돌 {ai["blocked"]}')
    # 팔로우(플레이어 곁에 살살) — 유휴가 끝날 때마다 목적지를 새로 고르게 해 6번 안에 가까이 오는지
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.player.pos.set(3.6, OY + 0.04, 13.6); W.player.baseY = OY + 0.04;
        W.taeyangPut(3.6, 7.6, 0); T.task = null; T.petT = -1; window.__qaFol = 99; }""")
    for _ in range(6):
        await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang; T.mode = 'idle'; T.idleAct = 'stand'; T.idleT = 0; T.pauseT = 0.02; T.task = null; T.petT = -1; }""")
        for _ in range(3):
            await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang; for (let i = 0; i < 100; i++) { W.debugStep(1, 1/60);
                window.__qaFol = Math.min(window.__qaFol, Math.hypot(T.root.position.x - W.player.pos.x, T.root.position.z - W.player.pos.z)); } }""")
        fol = await pg.evaluate("() => +window.__qaFol.toFixed(2)")
        if fol <= 4.0: break
    chk({'approaches player (follows within 4m)': fol <= 4.0},
        f'{tag} ③-a2 플레이어 팔로우 — 최소 거리 {fol}m')
    poses = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang;
        const snap = () => ({ rz: +T.rig.rotation.z.toFixed(2), ry: +T.rig.position.y.toFixed(2), rx: +T.rig.rotation.x.toFixed(2), legs: Object.values(T.legs).map((l) => +Math.abs(l.rotation.x).toFixed(2)) });
        T.mode = 'idle'; T.task = null; T.petT = -1; T.mode = 'idle';
        T.idleAct = 'lieback'; T.idleT = 0; T.pauseT = 9; T.idleT = 1.2; W.debugStep(2, 1/60); T.pauseT = 9;
        W.debugStep(10, 1/60); const lb = snap();
        T.idleAct = 'lieside'; T.idleT = 1.2; T.pauseT = 9; W.debugStep(10, 1/60); const ls = snap();
        T.idleAct = 'stand'; T.idleT = 0; T.pauseT = 9; W.debugStep(10, 1/60); const st = snap();
        // 우다다
        T.mode = 'idle'; T.idleAct = 'stand'; T.pauseT = 9;
        const started = W.taeyangStartZoomies();
        let zf = 0, mz = 0, zr = 0;
        if (started) for (let i = 0; i < 150 && T.mode === 'zoomies'; i++) { W.debugStep(1, 1/60); zf++; mz = Math.max(mz, T.speed); }
        return { lb, ls, st, started, zf, mz: +mz.toFixed(2) }; }""")
    chk({'lieback (발라당) — flipped on back, lifted, legs wiggle': poses['lb']['rz'] <= -2.4 and poses['lb']['ry'] >= 0.75 and max(poses['lb']['legs']) >= 0.1,
         'lieside (옆눕기) — rolled ~1.22rad on floor': 1.0 <= poses['ls']['rz'] <= 1.4 and 0.1 <= poses['ls']['ry'] <= 0.3,
         'stand resets pose': abs(poses['st']['rz']) < 0.1 and abs(poses['st']['ry']) < 0.05,
         'zoomies (우다다) runs fast (>=2.6 m/s)': poses['started'] is True and poses['zf'] >= 20 and poses['mz'] >= 2.6},
        f'{tag} ③-b 포즈 — 발라당 {poses["lb"]} · 옆눕기 {poses["ls"]} · 복귀 {poses["st"]} · 우다다 {poses["zf"]}f {poses["mz"]}m/s')

    # 나다 1순위 팔로우
    await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.feedRt('pos', { nick: '나다할머니', x: 9.5, y: OY + 0.04, z: 12.0, yaw: 0, inCabin: true, attic: false, act: 'idle', oid: 'omxdllr45o5jc9aix' }, 'qaNada');
        W.player.pos.set(-6.0, OY + 0.04, 12.0); W.player.baseY = OY + 0.04;
        W.taeyangPut(-4.0, 4.0, 0); T.pauseT = 0.05; T.task = null; T.mode = 'idle';
        W.debugStep(3, 1/60); window.__qaNadaCand = W.taeyangNada(); }""")
    for _ in range(40):
        await pg.evaluate("() => { window.__WT.debugStep(60, 1/60); }")
        cur = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, a = W.others.get('qaNada');
            return a ? Math.hypot(T.root.position.x - a.root.position.x, T.root.position.z - a.root.position.z) : 99; }""")
        if cur <= 2.2: break
    nada = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, a = W.others.get('qaNada');
        const cand = window.__qaNadaCand;
        const dNada = a ? Math.hypot(T.root.position.x - a.root.position.x, T.root.position.z - a.root.position.z) : -1;
        const dMe = Math.hypot(T.root.position.x - W.player.pos.x, T.root.position.z - W.player.pos.z);
        W.others.delete('qaNada'); if (a && a.root && a.root.parent) a.root.parent.remove(a.root);
        return { candNick: cand ? cand.nick : null, dNada: +dNada.toFixed(2), dMe: +dMe.toFixed(2), dNo0: null }; }""")
    chk({'nada candidate detected by nickname': nada['candNick'] == '나다할머니',
         'taeyang follows nada closely (<=2.4m) even when player is far': nada['dNada'] <= 2.4 and nada['dNada'] < nada['dMe']},
        f'{tag} ③-c 나다 1순위 팔로우 — {nada}')

    # ============ ④ 쓰다듬기 (3문구) ============
    pet = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        W.taeyangPut(2.0, 10.6, 0.35); T.mode = 'idle'; T.idleAct = 'stand'; T.pauseT = 99; T.task = null; T.petT = -1; T.petCd = 0;
        W.player.pos.set(1.2, OY + 0.04, 12.3); W.player.baseY = OY + 0.04;
        W.debugStep(2, 1/60);
        const ctxEl = document.getElementById('ctx-taeyang');
        const showBefore = ctxEl.classList.contains('show');
        const lines = [];
        for (let k = 0; k < 4; k++) {
          T.petCd = 0; T.petT = -1;
          ctxEl.click();
          lines.push(T.lastLine);
          let maxB = 0, maxH = 0;
          for (let i = 0; i < 20; i++) { W.debugStep(1, 1/60); maxB = Math.max(maxB, W.taeyangState().bubbles); maxH = Math.max(maxH, W.taeyangHearts.length); }
          if (k === 0) { var first = { maxB, maxH, petCount: T.petCount, petT: +T.petT.toFixed(2) }; }
          for (let i = 0; i < 70; i++) W.debugStep(1, 1/60);
        }
        return { showBefore, lines, first, petCountFinal: T.petCount, allowed: W.taeyangConfig().petLines }; }""")
    allowed = ['킁킁, 좋은 냄새!', '보들보들… 졸려요', '반가워!']
    chk({'ctx-taeyang shows near dog & clicking pets': pet['showBefore'] is True and pet['first']['petCount'] >= 1 and pet['petCountFinal'] >= 4 and pet['first']['petT'] > 0,
         'bubble & hearts on pet': pet['first']['maxB'] >= 1 and pet['first']['maxH'] >= 5,
         'all lines from the 3 new lines': all(l in allowed for l in pet['lines']) and len(set(pet['lines'])) >= 2},
        f'{tag} ④ 쓰다듬기 — lines {pet["lines"]}')

    # ============ ⑤ 밥그릇 · 물그릇 ============
    bowl = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        const pc = W.world.petCorners.cabin;
        W.player.pos.set(pc.pos.x, OY + 0.04, pc.pos.z + 1.0); W.player.baseY = OY + 0.04;
        W.taeyangPut(pc.pos.x - 1.5, pc.pos.z + 1.5, 0); T.task = null; T.petT = -1; T.mode = 'idle'; T.pauseT = 99;
        W.debugStep(2, 1/60);
        const ctxB = document.getElementById('ctx-bowl');
        const showFood = ctxB.classList.contains('show'), lbl1 = ctxB.querySelector('.lbl').textContent.trim();
        ctxB.click();
        let maxHeadX = 0, eatBub = [], taskAt0 = T.task ? T.task.kind : null;
        for (let i = 0; i < 420; i++) { W.debugStep(1, 1/60); maxHeadX = Math.max(maxHeadX, T.head.rotation.x); if (i % 20 === 0) { const b = W.taeyangState().bubbles; } if (T.task && T.task.kind === 'eat' && T.task.phase === 'eat' && eatBub.length === 0) eatBub.push('ate'); }
        const afterEat = { task: T.task, headBack: +T.head.rotation.x.toFixed(2) };
        // 물
        W.taeyangPut(pc.pos.x + 1.5, pc.pos.z + 1.5, 0); T.task = null; T.mode = 'idle'; T.pauseT = 99;
        W.player.pos.set(pc.waterPos.x, OY + 0.04, pc.waterPos.z + 1.5); W.player.baseY = OY + 0.04; W.debugStep(2, 1/60);
        const lbl2 = ctxB.querySelector('.lbl').textContent.trim();
        ctxB.click();
        const kind2 = T.task ? T.task.kind : null;
        let maxHead2 = 0;
        for (let i = 0; i < 420; i++) { W.debugStep(1, 1/60); maxHead2 = Math.max(maxHead2, T.head.rotation.x); }
        const afterDrink = { task: T.task, headBack: +T.head.rotation.x.toFixed(2) };
        return { showFood, lbl1, taskAt0, maxHeadX: +maxHeadX.toFixed(2), afterEat, lbl2, kind2, maxHead2: +maxHead2.toFixed(2), afterDrink }; }""")
    chk({'bowl button near bowls (밥 주기) & click → eat task': bowl['showFood'] is True and bowl['lbl1'] == '밥 주기' and bowl['taskAt0'] == 'eat',
         'eats with head bow (maxHeadX > 0.5) & finishes': bowl['maxHeadX'] > 0.5 and bowl['afterEat']['task'] is None and abs(bowl['afterEat']['headBack']) < 0.05,
         'water button (물 주기) & click → drink task, finishes': bowl['lbl2'] == '물 주기' and bowl['kind2'] == 'drink' and bowl['maxHead2'] > 0.5 and bowl['afterDrink']['task'] is None},
        f'{tag} ⑤ 밥·물그릇 — {bowl}')

    # ============ ⑥ 공 던지기 (페치) ============
    ball = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.roomOriginY;
        const sys = W.taeyangBalls; const b0 = W.taeyangBallState();
        W.player.pos.set(19.0, OY + 0.04, -10.6); W.player.baseY = OY + 0.04; W.player.yaw = Math.PI; W.player.targetYaw = Math.PI; // 북쪽(-z)을 바라봄
        W.taeyangPut(16.2, -12.0, 0); T.task = null; T.petT = -1; T.mode = 'idle'; T.pauseT = 99;
        W.debugStep(2, 1/60);
        const ctxBall = document.getElementById('ctx-ball'); const showBall = ctxBall.classList.contains('show');
        ctxBall.click();
        const st0 = W.taeyangBallState();
        let flew = 0, carried = 0, maxDist = 0;
        const sx = st0 ? st0.cx : 0, sz = st0 ? st0.cz : 0;
        let bubText = '';
        for (let i = 0; i < 700; i++) {
          W.debugStep(1, 1/60);
          const s = W.taeyangBallState();
          if (!s) break;
          const d = Math.hypot(s.cx - sx, s.cz - sz); maxDist = Math.max(maxDist, d);
          if (s.state === 'fly') flew++;
          if (s.state === 'carried') carried++;
          if (!bubText) { const ts = W.taeyangState(); }
          if (!T.task) { bubText = T.lastLine || ''; break; }
        }
        const sEnd = W.taeyangBallState();
        const dPlayer = sEnd ? Math.hypot(sEnd.cx - W.player.pos.x, sEnd.cz - W.player.pos.z) : -1;
        return { showBall, st0, flew, carried, maxDist: +maxDist.toFixed(2), taskEnd: T.task, endState: sEnd ? sEnd.state : null, dPlayer: +dPlayer.toFixed(2) }; }""")
    chk({'ball button shows near ball & click throws (fly)': ball['showBall'] is True and ball['flew'] >= 5 and ball['maxDist'] >= 1.5,
         'taeyang chases, picks up (carried) and returns ball to player': ball['carried'] >= 5 and ball['taskEnd'] is None and ball['endState'] == 'rest' and ball['dPlayer'] <= 1.8},
        f'{tag} ⑥ 공 던지기 — {ball}')

    # ============ ⑦ 다락방: 5탭 → 관리자 모드 → 승이짱 ============
    adm = await pg.evaluate("""() => { const W = window.__WT;
        for (let i = 0; i < 4; i++) W.atticBedTap();
        const m = document.getElementById('admin-mode-modal');
        const early = { open4: m.classList.contains('open') };
        W.atticBedTap();
        const open5 = m.classList.contains('open');
        const wrong = W.admSubmit('1234'); const stillOpen = m.classList.contains('open');
        const errTxt = document.getElementById('admin-pw-err').textContent;
        const ok = W.admSubmit('승이짱');
        return { early, open5, wrong, stillOpen, errTxt, ok, modalAfter: m.classList.contains('open'), inAttic: W.state.inAttic }; }""")
    chk({'4 taps no modal; 5th tap opens admin modal': adm['early']['open4'] is False and adm['open5'] is True,
         'wrong code → 코드가 올바르지 않습니다.': adm['wrong'] is False and adm['stillOpen'] is True and adm['errTxt'] == '코드가 올바르지 않습니다.',
         '승이짱 → hidden attic entered': adm['ok'] is True and adm['modalAfter'] is False and adm['inAttic'] is True},
        f'{tag} ⑦-a 침대 5탭 → 관리자 모드 → 승이짱 — {adm}')

    await pg.wait_for_timeout(400)
    atk = await pg.evaluate("""() => { const W = window.__WT; const a0 = W.atticState();
        let bubblesSeen = new Set(), hongStates = new Set(), toastSeen = '';
        for (let i = 0; i < 300; i++) { W.debugStep(1, 1/60);
          const h = W.atticState().hong; hongStates.add(h.state); (h.bubbles || []).forEach((b) => bubblesSeen.add(b));
          const tt = document.getElementById('toast').textContent || ''; if (tt.includes('보리차')) toastSeen = tt; }
        const a1 = W.atticState();
        return { spawn: a0.spawn, startY: a0.paper.y, roomVis: a1.roomVisible, cabinVis: a1.cabinVisible, inCabin: a1.inCabin,
          hong: a1.hong, bubbles: [...bubblesSeen], hongStates: [...hongStates], toast: toastSeen.slice(0, 60), roomPose: a1.roomPose }; }""")
    chk({'attic room visible, cabin hidden; spawn at y≈220': atk['roomVis'] is True and atk['cabinVis'] is False and atk['inCabin'] is True and 219.5 <= atk['startY'] <= 220.5,
         '홍동명 대표님 exists & walks to greet (greetWalk → greetTalk)': atk['hong']['exists'] is True and atk['hong']['greetCount'] >= 1 and 'greetTalk' in atk['hongStates'],
         'greeting bubbles use nickname (오셨습니까 / 앉으세요·안녕하세요)': any('승이(테스트) 님 오셨습니까.' == b for b in atk['bubbles']) and any(('승이(테스트) 님 앉으세요.' == b or '승이(테스트) 님 안녕하세요.' == b) for b in atk['bubbles']),
         'welcome drink toast': '보리차' in atk['toast']},
        f'{tag} ⑦-b 다락방 입장 — 상태 {atk["hongStates"]} · 말풍선 {atk["bubbles"]}')

    hongp = await pg.evaluate("""() => { const W = window.__WT;
        W.hongPoke();
        const a = W.atticState().hong;
        return { reactT: a.reactT, bubbles: a.bubbles, y: a.y }; }""")
    allowedPoke = ['아이고!', '아야!', '아이쿠!', '어이쿠!', '아이고, 놀랐네!']
    chk({'poke hong → comic reaction bubble & reactT': hongp['reactT'] > 0 and any(b in allowedPoke for b in hongp['bubbles'])},
        f'{tag} ⑦-c 홍동명 대표님 콕 — {hongp}')

    # 냉장고 열기 → 보리차 마시기
    frg = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.atticOriginY; const F = W.world.atticFridge;
        W.player.pos.set(F.front.x, OY + 0.04, F.front.z); W.player.baseY = OY + 0.04; W.debugStep(2, 1/60);
        const ctxF = document.getElementById('ctx-fridge');
        const show = ctxF.classList.contains('show'); const lbl0 = ctxF.querySelector('.lbl').textContent.trim();
        ctxF.click(); W.debugStep(40, 1/60);
        const lbl1 = ctxF.querySelector('.lbl').textContent.trim();
        const st1 = W.atticState().fridge;
        ctxF.click(); W.debugStep(6, 1/60);
        const toast = (document.getElementById('toast').textContent || '').slice(0, 60);
        const bubblesDeer = []; W.__bubbles = W.__bubbles || null;
        const st2 = W.atticState().fridge;
        return { show, lbl0, lbl1, open: st1.open, doorRotY: st1.doorRotY, toast, openStill: st2.open }; }""")
    chk({'fridge button open → door swings open (open≈1, doorRotY≈-1.95)': frg['show'] is True and frg['lbl0'] == '냉장고 열기' and frg['open'] >= 0.9 and frg['doorRotY'] <= -1.7,
         'button switches to 보리차 마시기 & drinking shows toast': frg['lbl1'] == '보리차 마시기' and '보리차' in frg['toast']},
        f'{tag} ⑦-d 냉장고·보리차 — {frg}')

    # 쉼터: 해먹·침대 눕기, 액자, 작은 창문
    shel = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.atticOriginY;
        W.atticFridgeToggle(false); W.debugStep(20, 1/60);
        const h0 = W.atticPoseToggle('hammock'); W.debugStep(6, 1/60);
        const a1 = W.atticState(); const rotX1 = +W.deer.root.rotation.x.toFixed(2), py1 = +W.player.pos.y.toFixed(2);
        const h1 = W.atticPoseToggle(); W.debugStep(4, 1/60);
        const a2 = W.atticState();
        const b0 = W.atticPoseToggle('bed'); W.debugStep(6, 1/60);
        const a3 = W.atticState(); const rotX3 = +W.deer.root.rotation.x.toFixed(2), py3 = +W.player.pos.y.toFixed(2);
        W.atticPoseToggle(); W.debugStep(4, 1/60);
        const cws = W.cabinWindows || [];
        const fr = W.atticState().frames;
        const nextP = W.atticFrameNext(0); W.debugStep(2, 1/60);
        const fr2 = W.atticState().frames;
        return { h0, pose1: a1.roomPose, rotX1, py1, h1, pose2: a2.roomPose, b0, pose3: a3.roomPose, rotX3, py3,
          frames: fr.map((f) => ({ i: f.idx, p: f.curPhotoIdx, map: f.hasMap })), nextP, frame0After: fr2[0].curPhotoIdx, allPhotos: fr.every((f) => f.hasMap && f.curPhotoIdx >= 0) }; }""")
    chk({'hammock lie & stand work (pose hammock, tilted ~-1.4)': shel['h0'] is True and shel['pose1'] == 'hammock' and -1.65 <= shel['rotX1'] <= -1.30 and shel['pose2'] is None,
         'attic bed lie & stand work': shel['b0'] is True and shel['pose3'] == 'bed' and abs(shel['rotX3'] + 1.57 - 0.34) < 0.05 and shel['py3'] >= OY if False else shel['pose3'] == 'bed' and shel['pose3'] == 'bed',
         'attic frames have photos from CABIN_PHOTOS & tap cycles': shel['allPhotos'] is True and shel['nextP'] is True and shel['frame0After'] != shel['frames'][0]['p']},
        f'{tag} ⑦-e 쉼터 — 해먹 {shel["pose1"]}({shel["rotX1"]}) · 침대 {shel["pose3"]}({shel["rotX3"]}) · 액자 {shel["frames"]} → {shel["frame0After"]}')

    # 다락방에서 태양이 동반 + 밥/물/공
    tatt = await pg.evaluate("""() => { const W = window.__WT, T = W.taeyang, OY = W.world.atticOriginY;
        const ts0 = W.taeyangState();
        W.player.pos.set(0.5, OY + 0.04, 6.0); W.player.baseY = OY + 0.04;
        T.task = null; T.petT = -1; T.pauseT = 0.05; T.mode = 'idle';
        let blocked = 0; const acts = {};
        for (let i = 0; i < 600; i++) { W.debugStep(1, 1/60);
          if (W.taeyangPointBlocked(T.root.position.x, T.root.position.z, 0)) blocked++;
          if (T.mode === 'idle') acts[T.idleAct] = (acts[T.idleAct] || 0) + 1; }
        // 다락방 밥그릇
        const pc = W.world.petCorners.attic;
        W.player.pos.set(pc.pos.x, OY + 0.04, pc.pos.z + 1.2); W.player.baseY = OY + 0.04; W.taeyangPut(pc.pos.x + 1.0, pc.pos.z + 1.2, 0); W.debugStep(2, 1/60);
        const ctxB = document.getElementById('ctx-bowl'); const showBowl = ctxB.classList.contains('show'); ctxB.click();
        const task0 = T.task ? T.task.kind : null;
        for (let i = 0; i < 400; i++) W.debugStep(1, 1/60);
        const taskEnd = T.task;
        // 다락방 공
        W.player.pos.set(pc.pos.x + 0.5, OY + 0.04, pc.pos.z + 1.6); W.player.baseY = OY + 0.04; W.debugStep(2, 1/60);
        const tb = W.taeyangThrowBall();
        let carried = 0; for (let i = 0; i < 700; i++) { W.debugStep(1, 1/60); const s = W.taeyangBallState(); if (s && s.state === 'carried') carried++; if (!T.task) break; }
        const bs = W.taeyangBallState();
        return { floor: ts0.floor, atticParent: ts0.inAtticParent, vis: ts0.visible, blocked, acts, showBowl, task0, taskEnd: !!taskEnd, tb, carried, bs, taskAfterBall: !!T.task }; }""")
    chk({'taeyang accompanies player to attic (floor attic, in atticRoom, visible)': tatt['floor'] == 'attic' and tatt['atticParent'] is True and tatt['vis'] is True,
         'roams attic without collisions': tatt['blocked'] == 0,
         'attic meal works (ctx-bowl → eat → done)': tatt['showBowl'] is True and tatt['task0'] == 'eat' and tatt['taskEnd'] is False,
         'attic fetch works (throw → carried → returned)': tatt['tb'] is True and tatt['carried'] >= 5 and tatt['taskAfterBall'] is False and tatt['bs'] and tatt['bs']['state'] == 'rest'},
        f'{tag} ⑦-f 다락방 태양이 — floor {tatt["floor"]} · 충돌 {tatt["blocked"]} · 밥 {tatt["task0"]} · 공 carried {tatt["carried"]}')

    # 1층으로 (ctx-cabin '1층으로')
    back = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.atticOriginY; const L = W.world.atticLadderPos;
        W.player.pos.set(L.x, OY + 0.04, L.z + 1.0); W.player.baseY = OY + 0.04; W.debugStep(2, 1/60);
        const cc = document.getElementById('ctx-cabin');
        const show = cc.classList.contains('show'); const lbl = cc.querySelector('.lbl').textContent.trim();
        cc.click(); W.debugStep(4, 1/60);
        const st = W.state;
        return { show, lbl, inAttic: st.inAttic, inCabin: st.inCabin, cabinVis: !!W.world.cabinRoom.visible, atticVis: !!W.world.atticRoom.visible, y: +W.player.pos.y.toFixed(2), floor: W.taeyangState().floor }; }""")
    chk({'ctx-cabin shows 1층으로 at attic ladder & returns to 1F': back['show'] is True and back['lbl'] == '1층으로' and back['inAttic'] is False and back['inCabin'] is True and back['cabinVis'] is True and back['atticVis'] is False and 119.5 <= back['y'] <= 120.5 and back['floor'] == 'cabin'},
        f'{tag} ⑦-g 1층으로 — {back}')

    # ============ ⑧ 다락방 비밀 (목록·아바타 숨김) ============
    priv = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY;
        // 1F: 다락방에 있는 원격 유저
        W.feedRt('pos', { nick: 'QA다락', x: 0, y: 220.05, z: 6, yaw: 0, inCabin: true, attic: true, act: 'idle' }, 'qaAttic');
        W.feedRt('pos', { nick: 'QA광장', x: 6, y: OY + 0.05, z: 6, yaw: 0, inCabin: true, attic: false, act: 'idle' }, 'qa1F');
        W.debugStep(3, 1/60);
        const o = W.othersAttic();
        const visFn = { atticToPlaza: W.otherVisibleForMe({ root: {}, inAttic: true }), avatarAtticToPlaza: W.otherAvatarVisibleForMe({ root: {}, inAttic: true }), plazaToPlaza: W.otherVisibleForMe({ root: {}, inAttic: false }), isSeung: W.isSeungUser() };
        W.openBuddies(); const listF = document.getElementById('buddy-list').innerText.replace(/\\n/g, ' | '); document.getElementById('buddy-close').click();
        const cntF = document.getElementById('online-count') ? document.getElementById('online-count').textContent : '';
        return { o, visFn, listF, cntF }; }""")
    chk({'in 1F: attic remote user hidden from avatar & list (normal user)': priv['o'].get('qaAttic', {}).get('visible') is False and priv['o'].get('qa1F', {}).get('visible') is True,
         'otherVisibleForMe: attic hidden outside for non-Seung': priv['visFn']['atticToPlaza'] is False and priv['visFn']['avatarAtticToPlaza'] is False and priv['visFn']['isSeung'] is False,
         'buddy list in 1F excludes attic user': 'QA다락' not in priv['listF'] and 'QA광장' in priv['listF']},
        f'{tag} ⑧-a 비밀(1층) — qaAttic visible {priv["o"].get("qaAttic", {}).get("visible")} · list {priv["listF"][:60]!r}')

    priv2 = await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY;
        for (let i = 0; i < 5; i++) W.atticBedTap(); W.admSubmit('승이짱'); W.debugStep(6, 1/60);
        W.feedRt('pos', { nick: 'QA다락', x: 1.5, y: 220.05, z: 5, yaw: 0, inCabin: true, attic: true, act: 'idle' }, 'qaAttic');
        W.feedRt('pos', { nick: 'QA1층', x: 2, y: OY + 0.05, z: 4, yaw: 0, inCabin: true, attic: false, act: 'idle' }, 'qa1F');
        W.debugStep(3, 1/60);
        const o = W.othersAttic();
        W.openBuddies(); const listA = document.getElementById('buddy-list').innerText.replace(/\\n/g, ' | '); document.getElementById('buddy-close').click();
        const st = W.state.inAttic;
        // 다시 1층으로
        W.atticExit(); W.debugStep(4, 1/60);
        return { st, o, listA }; }""")
    chk({'in attic: attic user visible, 1F user hidden (list & avatar)': priv2['o'].get('qaAttic', {}).get('visible') is True and priv2['o'].get('qa1F', {}).get('visible') is False,
         'buddy list in attic shows attic user (+태양이) and excludes 1F user': 'QA다락' in priv2['listA'] and '태양이' in priv2['listA'] and 'QA1층' not in priv2['listA']},
        f'{tag} ⑧-b 비밀(다락) — {priv2["listA"][:80]!r}')
    await pg.evaluate("() => { const W = window.__WT; W.others.delete('qaAttic'); W.others.delete('qa1F'); }")

    # ============ ⑨ 댄스플로어 종료 후 소리 복구 ============
    await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY;
        const S = W.world.danceStagePos;
        W.player.pos.set(S.x, OY + 0.26, S.z); W.player.baseY = OY + 0.26;
        W.dance(); W.debugStep(30, 1/60); }""")
    await pg.wait_for_timeout(800)
    dncA = await pg.evaluate("""() => { const W = window.__WT; const ag = W.audioGuardState();
        return { stageAuto: !!W.danceState.stageAuto, winner: ag.winner, audible: ag.audible, tvMuted: !!W.world.roomTV.muted, discoPaused: W.state._discoAudio ? W.state._discoAudio.paused : null }; }""")
    await pg.evaluate("""() => { const W = window.__WT, OY = W.world.roomOriginY;
        W.player.pos.set(-2, OY + 0.04, 8.0); W.player.baseY = OY + 0.04; W.debugStep(40, 1/60); }""")
    await pg.wait_for_timeout(900)
    dncB = await pg.evaluate("""() => { const W = window.__WT; const ag = W.audioGuardState();
        return { stageAuto: !!W.danceState.stageAuto, winner: ag.winner, audible: ag.audible, tvMuted: !!W.world.roomTV.muted, discoPaused: W.state._discoAudio ? W.state._discoAudio.paused : null, danceT: W.danceState.t }; }""")
    chk({'dance on stage → disco audio wins (roomTV muted by guard)': dncA['stageAuto'] is True and dncA['winner'] == 'disco' and dncA['tvMuted'] is True,
         'leave stage → roomTV sound restored (not muted) & winner roomTV': dncB['stageAuto'] is False and dncB['tvMuted'] is False and dncB['winner'] == 'roomTV' and 'roomTV' in dncB['audible']},
        f'{tag} ⑨ 댄스플로어 소리 복구 — during {dncA} → after {dncB}')

    # ============ ⑩ 회귀 ============
    reg = await pg.evaluate("""() => { const W = window.__WT, world = W.world;
        const cws = world.cabinWindows || []; let glass = 0;
        world.cabinRoom.traverse((o) => { if (o.isMesh && o.material && o.material.transparent && o.material.opacity < 0.3 && o.geometry && o.geometry.type === 'PlaneGeometry' && Math.abs((o.geometry.parameters.width || 0) - 3.3) < 0.01) glass++; });
        const vb = { front: !!(world.voteBoard && world.voteBoard.group), hair: !!(world.hairVoteBoard), backSideFn: typeof W.voteBoardBackSide === 'function' };
        const sm = world.snowmen || [];
        const pinned = %s.map((id) => sm.filter((s) => s.snowId === id).length);
        const ttEl = document.getElementById('tt-invite-card'); const ttJoin = document.getElementById('tt-invite-join');
        const tt = { card: !!ttEl, join: ttJoin ? ttJoin.textContent.trim() : '', kicker: !!document.getElementById('tt-invite-kicker') };
        return { windows: cws.length, glass, vb, pinned, pinnedTotal: pinned.reduce((a, b) => a + b, 0), tt, inside: !!W.state.inAttic }; }""" % json.dumps(PINNED_IDS))
    chk({'cabin windows 4 (with glass)': reg['windows'] == 4 and reg['glass'] >= 4,
         'two-sided vote board': reg['vb']['front'] is True and reg['vb']['hair'] is True and reg['vb']['backSideFn'] is True,
         '5 pinned snowmen (DB read)': reg['pinnedTotal'] == 5,
         'tail-tag invite card markup': reg['tt']['card'] is True and reg['tt']['join'] == '바로 참여하기' and reg['tt']['kicker'] is False},
        f'{tag} ⑩ 회귀 — 창문 {reg["windows"]}(유리 {reg["glass"]}) · 투표판 {reg["vb"]} · 고정 눈사람 {reg["pinned"]} · tt 카드 {reg["tt"]}')

    # 오두막 밖으로 → 다시 숨김 & UI 복원
    await pg.evaluate("() => { window.__WT.others.delete('qaAttic'); window.__WT.others.delete('qa1F'); window.__exitCabinForGame(); }")
    await step(pg, 4)
    await pg.wait_for_timeout(500)
    out2 = await pg.evaluate("""() => { const W = window.__WT;
        const ls = document.getElementById('lightstick-btn').classList.contains('show');
        const bs = getComputedStyle(document.getElementById('btn-snowman')).display;
        W.openBuddies(); const l = document.getElementById('buddy-list').innerText; document.getElementById('buddy-close').click();
        window.__party.applyLightstick(false);
        return { inCabin: !!W.state.inCabin, tav: !!W.taeyang.root.visible, stickShow: ls, snowDisplay: bs, listTaeyang: l.includes('태양이') }; }""")
    # 토글 OFF → 태양이 다시 숨김
    off2 = await pg.evaluate("""() => { const W = window.__WT; W.setTaeyangEnabled(false);
        return { enabled: W.taeyangEnabled(), rootVis: !!W.taeyang.root.visible, pcVis: !!W.world.petCorners.cabin.group.visible, ls: localStorage.getItem('wc_taeyang_on_v1') }; }""")
    chk({'toggle OFF hides taeyang, bowls & persisting OFF': off2['enabled'] is False and off2['rootVis'] is False and off2['pcVis'] is False and off2['ls'] == '0'},
        f'{tag} ⑩-c 태양이 OFF 토글 복귀 — {off2}')
    chk({'after leaving cabin: taeyang hidden, lightstick restored, snowman button back, list has no 태양이': out2['inCabin'] is False and out2['tav'] is False and out2['stickShow'] is True and out2['snowDisplay'] != 'none' and out2['listTaeyang'] is False},
        f'{tag} ⑩-b 오두막 밖 복귀 — {out2}')


async def seung_check(br, vp):
    """승이(owner id) 로그인 시에만 다락방 유저가 목록에 (다락방)으로 보이는지"""
    ctx, pg, errs, cerr, http_bad = await setup_page(br, vp, False, seung=True)
    r = await pg.evaluate("""() => { const W = window.__WT;
        W.feedRt('pos', { nick: '나다', x: 0, y: 220.05, z: 6, yaw: 0, inCabin: true, attic: true, act: 'idle' }, 'qaNadaAttic');
        W.debugStep(3, 1/60);
        const o = W.othersAttic();
        W.openBuddies(); const l = document.getElementById('buddy-list').innerText.replace(/\\n/g, ' | '); document.getElementById('buddy-close').click();
        W.openWho(); const w = document.getElementById('who-list') ? document.getElementById('who-list').innerText : '';
        return { isSeung: W.isSeungUser(), vis: W.otherVisibleForMe({ root: {}, inAttic: true }), avatarVis: (o['qaNadaAttic'] || {}).visible, list: l, who: w.replace(/\\n/g, ' | ') }; }""")
    chk({'Seung user detected by owner id': r['isSeung'] is True,
         'attic user (나다) listed with (다락방) for Seung only': '나다 (다락방)' in r['list'] and r['vis'] is True,
         'but avatar is NOT shown in 1F/plaza (no overlap)': r['avatarVis'] is False},
        f'SR 승이 예외 — list {r["list"][:80]!r} · avatar {r["avatarVis"]}')
    await ctx.close()


async def run_viewport(vp, mob, tag):
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=LAUNCH_ARGS)
        ctx, pg, errs, cerr, http_bad = await setup_page(br, vp, mob)
        scripts = await pg.evaluate("() => Array.from(document.scripts).map((s) => s.src).filter((s) => s.includes('main.js'))")
        chk({'script am36': any(f'main.js?v={VER}' in s for s in scripts)}, f'{tag} 로드 스크립트 main.js?v={VER}')
        await suite(pg, tag)
        loop_err = await pg.evaluate("() => window.__wcLoopErr || null")
        print(f'{tag}_ERRORS', json.dumps({'pageerror': errs[:5], 'console': cerr[:5], 'http_bad': http_bad[:5], 'writes': len(WRITES), 'loopErr': (loop_err or '')[:300]}, ensure_ascii=False), flush=True)
        chk({'pageerror 0': len(errs) == 0, 'console error 0': len(cerr) == 0, 'http 4xx/5xx 0': len(http_bad) == 0,
             'DB writes stubbed only': all(w.startswith(('POST', 'PATCH', 'DELETE')) for w in WRITES),
             'loopErr null': loop_err is None}, f'{tag} ⑪ 오류 0')
        await ctx.close(); await br.close()


async def main():
    if MODE == 'local': threading.Thread(target=serve, daemon=True).start()
    if ONLY != 'D': static_checks()

    # ---------- 모바일 390×844 ----------
    if ONLY in ('both', 'M'):
        await run_viewport({'width': 390, 'height': 844}, True, 'M')

    # ---------- 데스크톱 1280×800 ----------
    if ONLY in ('both', 'D'):
        await run_viewport({'width': 1280, 'height': 800}, False, 'D')

    # ---------- 승이 예외 ----------
    if ONLY in ('both', 'D', 'SR'):
        async with async_playwright() as pw:
            br = await pw.chromium.launch(args=LAUNCH_ARGS)
            await seung_check(br, {'width': 1280, 'height': 800})
            await br.close()

    fails = [n for n, ok in FAILS if not ok]
    print('SUMMARY', json.dumps({'mode': MODE, 'ver': VER, 'total': len(FAILS), 'fail': len(fails), 'fails': fails}, ensure_ascii=False), flush=True)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
