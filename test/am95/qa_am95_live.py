"""am95 라이브 QA (GitHub Pages 실주소) — md5 일치 · 거치대 턴치 4곳 · 불꽃 완화 확인 · 라이브 after 스크린샷
usage: python3 test/am95/qa_am95_live.py
- 실 DB 쓰기 0: /rest/v1/** 는 전부 mock 으로 가로챈다 (WS_BLOCK)
"""
import os, sys, json, asyncio, hashlib, urllib.request
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import launch, WS_BLOCK
from playwright.async_api import async_playwright

ROOT = '/workspace/work/haneum-winter-cabin-git'
LVER = '20270101am95'
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
OUT = ROOT + '/test/am95/'
DL = '/workspace/downloads/'
RES = []
def chk(name, ok, info=''):
    RES.append((name, bool(ok), str(info)[:1200]))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)

async def _mock(route, request):
    u = request.url; mt = request.method
    if '/rest/v1/' not in u: await route.continue_(); return
    if 'kind=eq.config' in u:
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
    await route.fulfill(status=201 if mt != 'GET' else 200, body='' if mt != 'GET' else '[]', headers={'content-type': 'application/json'})

async def main():
    for f in ('index.html', 'main.js', 'world.js'):
        rq = urllib.request.Request(f'{LIVE}{f}?v={LVER}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(rq, timeout=30) as r: remote = hashlib.md5(r.read()).hexdigest()
        loc = hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
        chk(f'라이브 md5 일치: {f}', loc == remote, f'local={loc[:10]} remote={remote[:10]}')
    # 라이브 정적 문자열
    rq = urllib.request.Request(f'{LIVE}index.html?cb={int(asyncio.get_event_loop().time())}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(rq, timeout=30) as r: livehtml = r.read().decode('utf-8', 'ignore')
    rq = urllib.request.Request(f'{LIVE}world.js?v={LVER}', headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(rq, timeout=30) as r: liveworld = r.read().decode('utf-8', 'ignore')
    chk('라이브 정적: index.html 이 main.js?v=20270101am95 로드 · world.js 에 wishHitbox 히트박스 포함', f'main.js?v={LVER}' in livehtml and "wrHit.name = 'wishHitbox'" in liveworld and 'const WR_HIT = { x0: -2.30, x1: 2.72, y0: 0.0, y1: 3.22, z0: -0.62, z1: 0.86 };' in liveworld)

    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        errs, cerrs, badr = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: badr.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and 'haneum-daydream.github.io' in r.url else None)
        await pg.route('**/rest/v1/**', _mock)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','o_am95_live');")
        await pg.goto(f'{LIVE}?admin=1&v={LVER}', wait_until='domcontentloaded', timeout=180000)
        await pg.wait_for_timeout(3200)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e: print('intro err', e)
        await pg.wait_for_timeout(2400)
        try:
            if await pg.is_visible('#update-notice-modal.open'): await pg.click('#un-close'); await pg.wait_for_timeout(300)
        except Exception: pass
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800)
        # ---- 거치대 턴치 4곳 ----
        hb = await pg.evaluate("() => (window.__WT.world.wishRack.state().hitbox || {})")
        chk('라이브 거치대: 투명 히트박스 활성 (inGroup · visible · opacity 0 · transparent · depthWrite false)', hb.get('inGroup') and hb.get('visible') and hb.get('opacity') == 0 and hb.get('transparent') is True and hb.get('depthWrite') is False, hb)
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
        pts = [('중심 빈 공간', (0.0, 1.06, 0.05)), ('위쪽 3D 라벨', (0.0, 2.55, 0.0)), ('팻말 옆', (2.50, 0.47, 0.10)), ('왼쪽 초롱불', (-1.72, 1.60, 0.0)), ('앞 바닥', (0.0, 0.06, 0.60))]
        det = []
        for label, (lx, ly, lz) in pts:
            await pg.evaluate("() => window.__WT.wish.close()"); await pg.wait_for_timeout(650)
            pr = await pg.evaluate(proj_js, [lx, ly, lz])
            okp = 0 < pr['x'] < 1280 and 0 < pr['y'] < 800 and pr['z'] < 1
            if okp:
                await pg.mouse.click(pr['x'], pr['y']); await pg.wait_for_timeout(520)
            s = await pg.evaluate("() => window.__WT.wish.state()")
            det.append((label, bool(s['open'] and s['modalOn']), pr['x'], pr['y']))
        chk('라이브 거치대: 중심 빈 공간 · 라벨 · 팻말 옆 · 초롱불 · 앞 바닥 5곳 클릭 → 모두 #wish-modal 열림', all(d[1] for d in det), det)
        await pg.evaluate("() => window.__WT.wish.close()")
        # ---- 불꽃: 60초 피날레 스텝 + 프레임 ----
        await pg.evaluate("() => { window.__WT.nyStopFinale(); window.__WT.nyHold(true); window.__WT.nyStartFull('test'); }")
        cur = 0.0
        async def adv(t):
            nonlocal cur
            n = int(round((t - cur) / 0.05))
            if n > 0: await pg.evaluate("(n) => window.__WT.nyStep(0.05, n)", n); cur += n * 0.05
            await pg.wait_for_timeout(380)
        await adv(1.25); await pg.screenshot(path=DL + 'am95_live_firework_rack_shape.png')
        k1 = await pg.evaluate("() => window.__WT.nyState().systems.map(s => [s.kind, s.n, s.glit])")
        await adv(4.9); await pg.screenshot(path=DL + 'am95_live_firework_rack_text.png')
        k2 = await pg.evaluate("() => window.__WT.nyState().systems.map(s => [s.kind, s.n, s.glit])")
        await adv(10.2); await pg.screenshot(path=DL + 'am95_live_firework_rack_volley.png')
        st = await pg.evaluate("() => window.__WT.nyState()")
        chk('라이브 불꽃: 도형(heart/cat n 1016/1071 · 잔상 44) · 글자(BAMBIZ n 1844 · 잔상 96) — am83 대비 축소 반영',
            any(x[0] == 'cat' and x[1] == 1071 and x[2] == 44 for x in k1) and any(x[0] == 'heart' and x[1] == 1016 and x[2] == 44 for x in k1)
            and any(x[0] == 'bambiz' and x[1] == 1844 and x[2] == 96 for x in k2), {'shape': k1, 'text': k2})
        chk('라이브 불꽃: 10.2초 volley 프레임 저장 (am95_live_firework_rack_volley.png · 거치대 앞 시점) · 동시 생존 shells ≤ 8', os.path.exists(DL + 'am95_live_firework_rack_volley.png') and st['fwNy']['shells'] <= 8 and st['fwNy']['rockets'] <= 3, st['fwAll'])
        await pg.evaluate("() => window.__WT.nyStopFinale()")
        chk('라이브: pageerror 0 · console error 0 · 4xx 0', len(errs) == 0 and len(cerrs) == 0 and len(badr) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': badr[:3]})
        await ctx.close(); await br.close()
    ok = sum(1 for _, o, _ in RES if o)
    print(f'\n=== RESULT am95 live: {ok}/{len(RES)} PASS ===')
    json.dump([{'name': n, 'ok': o, 'info': i} for n, o, i in RES], open(OUT + 'qa_am95_live.json', 'w'), ensure_ascii=False, indent=1)

asyncio.run(main())
