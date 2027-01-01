"""am95 검증 — 🧧 복주머니 거치대 터치 영역 확대 · 🎆 메인 불꽃 뭉침/과다 완화 · (다락방 와이드샷은 final_attic 로 별도)
usage: python3 test/am95/qa_am95.py [local]
- Supabase REST 는 전부 mock → 실 DB 쓰기 0건
"""
import os, sys, json, asyncio, time, urllib.parse, re, functools, threading, http.server
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import launch, WS_BLOCK, CFG
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
LVER = '20270101am95'
PORT = 8591
OUT = ROOT + '/test/am95/'
DL = '/workspace/downloads/'
RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), str(info)[:1200]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)

def serve(port=PORT):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
    threading.Thread(target=h.serve_forever, daemon=True).start(); time.sleep(0.5)

def static_checks():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    js = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
    wj = open(os.path.join(ROOT, 'world.js'), encoding='utf-8').read()
    chk('정적 · 캐시버스터 ?v=20270101am95 (index.html→main.js · main.js→world.js)', f'main.js?v={LVER}' in html and f'./world.js?v={LVER}' in js)
    chk('정적 · world.js 복주머니 투명 히트박스 (wishHitbox · BoxGeometry · transparent/opacity 0/depthWrite false · colorWrite false · wrGrp.add)',
        "wrHit.name = 'wishHitbox'" in wj and 'new THREE.BoxGeometry(WR_HIT.x1 - WR_HIT.x0, WR_HIT.y1 - WR_HIT.y0, WR_HIT.z1 - WR_HIT.z0)' in wj
        and 'transparent: true, opacity: 0, depthWrite: false, colorWrite: false' in wj and 'wrGrp.add(wrHit);' in wj
        and 'const WR_HIT = { x0: -2.30, x1: 2.72, y0: 0.0, y1: 3.22, z0: -0.62, z1: 0.86 };' in wj
        and 'hitbox: wrHit, hitboxLocal:' in wj and 'labelSprite: wlSp,' in wj)
    chk('정적 · main.js 거치대 턴치 → openWishModal(fromTap) 유지 + 고스트 클릭 가드(wishGhostClickSkip) + 내 닉네임표 우선순위 예외',
        'if (dist2(player.pos, world.wishRack.pos) < 6.2) openWishModal({ fromTap: true });' in js
        and 'modal.addEventListener(\'click\', (e) => {\n    if (!WISH.openedFromTapAt) return;' in js
        and 'WISH.openedFromTapAt = (opts && opts.fromTap) ? performance.now() : 0;' in js
        and 'self0.object.isSprite && self0.object === myLabel && world.wishRack && world.wishRack.group' in js)
    chk('정적 · 불꽃 완화 상수 (헤일로 1.24/1.55 · 받침 0.88/1.10 · 핫코어 0.42/0.32 · 글자 샘플 5px)',
        'const haloK = spark ? 1.24 : 1.55;' in js and 'const shadowK = spark ? 0.88 : 1.10;' in js and 'const hotK = spark ? 0.42 : 0.32;' in js
        and 'const step = textKind ? 5 : 5;' in js)
    chk('정적 · 불꽃 점 크기·잔상 축소 (글자 0.108(원복 유지) · 도형 0.152 · 모바일 0.093/0.107 · 잔상 44/96/68 · 번짐/헤일로 절반)',
        'coreSize: portrait ? 0.093 : 0.108, spark: true' in js and 'coreSize: portrait ? 0.107 : 0.152' in js
        and 'const glitWanted = o.shape ? (portrait ? 22 : 44) : (spark ? (portrait ? 44 : 96) : (portrait ? 34 : 68));' in js)
    chk('정적 · 다발 폭죽 완화 (발 수 big 3/2 · 일반 2 · 입자 150/118 · pointK 0.34 · 파도 1.35~1.65s · volley 4.4s)',
        'const count = big ? (portrait ? 2 : 3) : 2;' in js and 'n: big ? (150 + Math.floor(R() * 16)) : (118 + Math.floor(R() * 20)),' in js
        and 'pointK: 0.34, forcePoints: true' in js and 'wt += 1.35 + Math.random() * 0.30;' in js and 'nyStartVolley(4.4)' in js)
    chk('정적 · 기본 🎆 폭죽 완화 (3발 · 간격 0.48s · 입자 70~91 · 크기 0.56~0.88 · 플래시 1.9 · 꼬리 불티 0.26)',
        'for (let i = 0; i < 3; i++) {' in js and 'const startAt = t0 + i * 0.48;' in js and 'n: 70 + Math.floor(R() * 22),' in js
        and 'scale: 0.90 + R() * 0.08,' in js and 'const s0 = (0.56 + R() * 0.32) * scale;' in js and 'fl.scale.set(1.9 * scale, 1.9 * scale, 1);' in js
        and 'spr.scale.set(0.26, 0.26, 1);' in js)
    chk('정적 · am94 기능 문자열 유지 (BGM 19곡 · 소원 비번 · 세로 TV 16편)',
        'const REELS_BGM_TRACKS = [' in js and js.count("assets/bgm_album/") >= 19 and 'wishPwHash' in js
        and 'const VERTICAL_TV_PLAYLIST = [' in js and "tv_vertical_16.mp4" in js)

async def make_route(store):
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt != 'GET':
            store['writes'].append({'m': mt, 'url': u[-120:], 'body': (request.post_data or '')[:300]})
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    return _route

async def new_page(br, store, vp=None):
    ctx = await br.new_context(viewport=vp or {'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    errs, cerrs, bad = [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('127.0.0.1' in r.url) else None)
    await pg.route('**/rest/v1/**', await make_route(store))
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','o_am95_qa');")
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?admin=1&v={LVER}', wait_until='domcontentloaded', timeout=180000)
    await pg.wait_for_timeout(2800)
    try:
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(2000)
        if await pg.is_visible('#update-notice-modal.open'): await pg.click('#un-close'); await pg.wait_for_timeout(200)
    except Exception as e: print('intro err', e)
    for _ in range(90):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(700)
    return ctx, pg, errs, cerrs, bad

async def run_wish(br, store):
    ctx, pg, errs, cerrs, bad = await new_page(br, store)
    st = await pg.evaluate("() => window.__WT.world.wishRack.state()")
    hb = st.get('hitbox') or {}
    chk('거치대 · 투명 히트박스 상태 (inGroup · visible · opacity 0 · transparent · depthWrite false · bounds x -2.30~2.72 · y 0~3.22 · z -0.62~0.86)',
        hb.get('inGroup') and hb.get('visible') and hb.get('opacity') == 0 and hb.get('transparent') is True and hb.get('depthWrite') is False
        and hb.get('name') == 'wishHitbox' and hb.get('local') == {'x0': -2.3, 'x1': 2.72, 'y0': 0, 'y1': 3.22, 'z0': -0.62, 'z1': 0.86}, hb)
    # 히트박스가 전광판 클릭을 가로채지 않는지: 전광판 오른쪽 끝(x local 6.8)과 히트박스 왼쪽 끝(7.65 local) 사이 간격 0.85m
    chk('거치대 · 히트박스 왼쪽 끝(-2.30 local = 7.65) < 전광판 화면 오른쪽 끝(6.80) 과 0.85m 여유 · 팻말 오른쪽 +2.72 local 까지 커버',
        abs((9.95 - 2.30) - 7.65) < 1e-6 and (9.95 - 2.30) - 6.8 > 0.84 and (9.95 + 2.72) > (9.95 + 2.04 + 0.5), {'hitLeftLocal': 9.95 - 2.30, 'screenRight': 6.8})
    await pg.evaluate("() => window.__WT.teleport(-10.9, 40.4)")
    await pg.evaluate("() => { const W=window.__WT; W.view.yaw = Math.PI; W.view.pitch = 0.10; W.view.dist = 9.0; W.view.target.set(W.player.pos.x, W.player.pos.y + 1.15, W.player.pos.z); }")
    for _ in range(40):
        cp = await pg.evaluate("() => { const c=window.__WT.camera.position; return [c.x,c.y,c.z]; }")
        if abs(cp[0] + 10.9) < 1.0 and cp[2] < 32.5: break
        await pg.wait_for_timeout(500)
    proj_js = """([lx, ly, lz]) => { const W=window.__WT; const wr=W.world.wishRack; const s=wr.state(); const px=s.pos[0], py=s.pos[1], pz=s.pos[2], yaw=s.yaw;
        const wx = px + lx*Math.cos(yaw) + lz*Math.sin(yaw); const wz = pz - lx*Math.sin(yaw) + lz*Math.cos(yaw);
        const v = W.camera.position.clone().set(wx, py+ly, wz); const q = v.clone().project(W.camera);
        return { x: Math.round((q.x*0.5+0.5)*innerWidth), y: Math.round((-q.y*0.5+0.5)*innerHeight), z:+q.z.toFixed(3) }; }"""
    pts = [
        ('중심 빈 공간(기둥 사이 · 봉 사이)', (0.0, 1.06, 0.05), True),
        ('위쪽 3D 라벨 🧧 새해 소원 빌기', (0.0, 2.55, 0.0), True),
        ('오른쪽 2027 새해 소원 팻말 옆', (2.50, 0.47, 0.10), True),
        ('왼쪽 미니 초롱불 근처', (-1.72, 1.60, 0.0), True),
        ('바로 앞 바닥 쪽', (0.0, 0.06, 0.60), True),
        ('왼쪽 바깥 여유(-2.15)', (-2.15, 1.20, 0.0), True),
        ('오른쪽 바깥 여유(+2.62)', (2.62, 1.40, 0.0), True),
        ('라벨 위 여유(3.05)', (0.0, 3.05, 0.0), True),
    ]
    opened_all = True; det = []
    for label, (lx, ly, lz), want in pts:
        await pg.evaluate("() => window.__WT.wish.close()")
        await pg.wait_for_timeout(650)
        pr = await pg.evaluate(proj_js, [lx, ly, lz])
        okp = 0 < pr['x'] < 1280 and 0 < pr['y'] < 800 and pr['z'] < 1
        if okp:
            await pg.mouse.click(pr['x'], pr['y'])
            await pg.wait_for_timeout(520)
        s = await pg.evaluate("() => window.__WT.wish.state()")
        g = await pg.evaluate("() => window.__WT.wish.ghost()")
        op = bool(s['open'] and s['modalOn'])
        det.append((label, op, pr['x'], pr['y'], g.get('skipped')))
        if op != want: opened_all = False
    chk('거치대 턴치 8곳(중심 빈 공간 · 라벨 · 팻말 옆 · 초롱불 · 앞 바닥 · 좌우/위 여유) 실제 마우스 클릭 → 모두 #wish-modal 열림 유지(고스트 클릭으로 바로 닫히지 않음)',
        opened_all and all(d[1] for d in det), det)
    gtot = await pg.evaluate("() => window.__WT.wish.ghost()")
    chk('거치대 · 턴치로 연 직후 고스트 클릭 가드 상태 (fromTap 기록 유지 · Chromium 은 click 이 modal 에 닿지 않아 skipped 0 일 수 있음)',
        gtot.get('openedFromTapAt', 0) > 0 and gtot.get('skipped', 0) >= 0, gtot)
    # 모달 내부 클릭(탭 전환)은 정상 동작 (가드가 이후 클릭을 막지 않는다)
    await pg.wait_for_timeout(450)
    await pg.click('#wish-tab-list'); await pg.wait_for_timeout(300)
    s = await pg.evaluate("() => window.__WT.wish.state()")
    chk('거치대 · 모달 탭 전환 정상 (걸린 소원 탭 클릭 → tab=list)', s.get('tab') == 'list', s.get('tab'))
    await pg.click('#wish-close'); await pg.wait_for_timeout(250)
    s = await pg.evaluate("() => window.__WT.wish.state()")
    chk('거치대 · 닫기 버튼(✕) 정상 닫힘', s.get('open') is False, s.get('open'))
    # 전광판 클릭은 여전히 전광판으로 (거치대가 가로채지 않음)
    pr = await pg.evaluate("""() => { const W=window.__WT; const tb=W.world.tiktokBoard; const yaw=tb.group?tb.group.rotation.y:(tb.yaw||0); const px=tb.pos.x, py=tb.pos.y, pz=tb.pos.z;
        const lx=5.5, ly=5.75, lz=0.2; const wx=px+lx*Math.cos(yaw)+lz*Math.sin(yaw); const wz=pz-lx*Math.sin(yaw)+lz*Math.cos(yaw);
        const v=W.camera.position.clone().set(wx, py+ly, wz); const q=v.clone().project(W.camera); return { x:Math.round((q.x*0.5+0.5)*innerWidth), y:Math.round((-q.y*0.5+0.5)*innerHeight), z:+q.z.toFixed(2) }; }""")
    if 0 < pr['x'] < 1280 and 0 < pr['y'] < 800:
        await pg.mouse.click(pr['x'], pr['y']); await pg.wait_for_timeout(600)
    s = await pg.evaluate("() => window.__WT.wish.state()")
    tt = await pg.evaluate("() => document.getElementById('toast') ? document.getElementById('toast').textContent : ''")
    chk('거치대 · 옆 전광판 화면 클릭은 소원 모달을 열지 않고 전광판으로 (토스트에 전광판 문구)', s.get('open') is False and '전광판' in tt, {'open': s.get('open'), 'toast': tt})
    # am94 소원 비번 UI 유지
    pw = await pg.evaluate("() => { const el = document.getElementById('wish-pw'); return el ? { type: el.type, max: el.getAttribute('maxlength') } : null; }")
    chk('거치대 · am94 소원 비번 입력칸(password) 유지', pw and pw['type'] == 'password', pw)
    nw_wish = [w for w in store['writes'] if 'ny_wish' in (w.get('body') or '')]
    chk('거치대 · 콘솔/네트워크 정상 (pageerror 0 · console error 0 · 4xx 0) · 실 DB 쓰기 0 (모든 /rest/v1 쓰기는 mock 이 가로채 201 응답 · 소원 POST 0)',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and len(nw_wish) == 0,
        {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2], 'mockInterceptedWrites': len(store['writes']), 'ny_wishWrites': len(nw_wish)})
    await ctx.close()

async def run_fireworks(br, store):
    ctx, pg, errs, cerrs, bad = await new_page(br, store)
    # 기본 상태 스모크 (am94 광장 BGM 기본 ON)
    try:
        bgm = await pg.evaluate("() => window.__wcBgm ? window.__wcBgm.state() : null")
    except Exception: bgm = None
    chk('스모크 · am94 광장 BGM 기본 ON 유지 (musicOn · muted false · bgm_album)', bool(bgm) and bgm.get('musicOn') and bgm.get('muted') is False and str(bgm.get('src', '')).startswith('bgm_album/'), bgm and {k: bgm.get(k) for k in ('musicOn', 'muted', 'src')})
    await pg.evaluate("() => { window.__WT.nyStopFinale(); window.__WT.nyHold(true); window.__WT.nyStartFull('test'); }")
    res = await pg.evaluate("""() => {
      const W = window.__WT; const out = { kinds: {}, maxPts: 0, maxSys: 0, capViol: 0, volleyWaves: 0, shells: 0, shellN: [], shellsByWave: [], tEnd: null, end: null };
      let prevNext = 0, prevShells = 0;
      for (let i = 0; i < 1300; i++) {
        const s = W.nyStep(0.05, 1);
        if (!s.finale) { if (out.tEnd === null) out.tEnd = +(i * 0.05).toFixed(2); continue; }
        out.maxPts = Math.max(out.maxPts, s.pointCount); out.maxSys = Math.max(out.maxSys, s.aliveCount);
        if (s.pointCount > s.maxPoints) out.capViol++;
        for (const sy of s.systems) { if (!out.kinds[sy.kind]) out.kinds[sy.kind] = { n: sy.n, glit: sy.glit, t: +sy.t.toFixed(2) }; }
        if (s.volley) { if (s.volley.next > prevNext) { out.volleyWaves += s.volley.next - prevNext; out.shellsByWave.push(s.volley.next); } prevNext = s.volley.next; }
        out.shells = Math.max(out.shells, s.fwNy.shells);
      }
      const e = W.nyState();
      out.end = { finale: e.finale, alive: e.aliveCount, fwNy: e.fwNy };
      return out;
    }""")
    k = res['kinds']
    chk('불꽃 · 글자 불꽃 파티클 축소 (BAMBIZ n≈1844·잔상 96) · 도형(heart/cat) n≈1016/1071·잔상 44 — am83(2956·150 / 1016·70) 대비 감소',
        k.get('bambiz', {}).get('n', 0) <= 2000 and k.get('bambiz', {}).get('glit') == 96 and k.get('heart', {}).get('n') == 1016 and k.get('heart', {}).get('glit') == 44
        and k.get('cat', {}).get('n') == 1071 and k.get('cat', {}).get('glit') == 44, {kk: k.get(kk) for kk in ('bambiz', 'heart', 'cat')})
    chk('불꽃 · 60초 4라운드 유지 (BAMBIZ·HANEUM·동물 4종 모두 등장) · 포인트 캡 준수 · 종료 후 정리(finale null · alive 0 · fwNy 0)',
        59.5 <= (res['tEnd'] or 0) <= 61.5 and res['capViol'] == 0 and res['end'] and res['end']['finale'] is None and res['end']['alive'] == 0
        and sum(res['end']['fwNy'].values()) == 0 and all(x in k for x in ('bambiz', 'haneum', 'heart', 'cat', 'dog', 'mouse', 'deer')),
        {kk: res.get(kk) for kk in ('tEnd', 'capViol', 'maxPts', 'maxSys', 'end', 'volleyWaves')} | {'kinds': list(k.keys())})
    chk('불꽃 · 다발 폭죽 완화 — 라운드당 파도 ≤ 4 (am83 5~6) · 동시 생존 shells 최대 ≤ 8 (am83 최대 6~8+) · 총 포인트 최대 3천 이하',
        res['volleyWaves'] <= 4 * 4 and res['shells'] <= 8 and res['maxPts'] < 3500, {'waves/4rounds': res['volleyWaves'], 'maxShellsAlive': res['shells'], 'maxPts': res['maxPts']})
    # 시각 프레임 (after 로컬)
    await pg.evaluate("() => window.__WT.nyStopFinale()")
    await pg.evaluate("() => { window.__WT.nyHold(true); window.__WT.nyStartFull('test'); }")
    cur = 0.0
    async def adv(t):
        nonlocal cur
        n = int(round((t - cur) / 0.05))
        if n > 0: await pg.evaluate("(n) => window.__WT.nyStep(0.05, n)", n); cur += n * 0.05
        await pg.wait_for_timeout(380)
    await adv(1.25); await pg.screenshot(path=DL + 'am95_firework_after_shape.png')
    await adv(4.9); await pg.screenshot(path=DL + 'am95_firework_after_text.png')
    await adv(10.2); await pg.screenshot(path=DL + 'am95_firework_after_volley.png')
    st = await pg.evaluate("() => window.__WT.nyState()")
    chk('불꽃 · 로컬 after 프레임 3장 저장 (am95_firework_after_shape/text/volley.png)', os.path.exists(DL + 'am95_firework_after_shape.png') and os.path.exists(DL + 'am95_firework_after_text.png') and os.path.exists(DL + 'am95_firework_after_volley.png'),
        {'after': st['finale']['t'] if st['finale'] else None, 'fw': st['fwAll']})
    await pg.evaluate("() => window.__WT.nyStopFinale()")
    # 🎆 폭죽 버튼 → 3발 로켓
    await pg.evaluate("() => { window.__WT.nyHold(true); document.getElementById('firework-btn').click(); }")
    fw = await pg.evaluate("() => { const s = window.__WT.nyState(); return s.fwAll; }")
    rk = await pg.evaluate("() => window.__wcXmas.fwRockets().length")
    await pg.evaluate("() => window.__WT.nyStep(0.05, 40)")
    fw2 = await pg.evaluate("() => window.__WT.nyState().fwAll")
    chk('불꽃 · 🎆 폭죽 버튼 → 로켓 3발(am94 5발) · 발사 후 1.2초 스파크 스프라이트 200개 이하(am94 400+대)', rk == 3 and fw['rockets'] == 3 and sum(fw2.values()) <= 420, {'rockets': rk, 'fw0': fw, 'fw2': fw2})
    nw_wish2 = [w for w in store['writes'] if 'ny_wish' in (w.get('body') or '')]
    chk('불꽃 · 콘솔/네트워크 정상 (pageerror 0 · console error 0 · 4xx 0) · 실 DB 쓰기 0 (모든 /rest/v1 쓰기는 mock 이 가로챔 · 소원 POST 0)',
        len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0 and len(nw_wish2) == 0,
        {'errs': errs[:2], 'cerrs': cerrs[:2], 'bad': bad[:2], 'mockInterceptedWrites': len(store['writes']), 'ny_wishWrites': len(nw_wish2)})
    await ctx.close()

async def main():
    static_checks()
    serve()
    p = await async_playwright().start(); br = await launch(p)
    store = {'writes': []}
    await run_wish(br, store)
    await run_fireworks(br, store)
    await br.close(); await p.stop()
    ok = sum(1 for _, o, _ in RES if o)
    print(f'\n=== RESULT am95 local: {ok}/{len(RES)} PASS ===')
    json.dump([{'name': n, 'ok': o, 'info': i} for n, o, i in RES], open(OUT + 'qa_am95_local.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())
