import os, sys, json, asyncio, time, hashlib, urllib.request, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am60')
from am60_util import *
from PIL import Image

LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
VER = '20261230am60'
RES = []
OWNER = 'omxdw1bhwqkcvsr26'


def chk(name, ok, info=''):
    RES.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(info)[:400] if info != '' else ''), flush=True)


def md5_url(u, tries=8):
    for _ in range(tries):
        try:
            req = urllib.request.Request(u + '?t=' + str(int(time.time())), headers={'Cache-Control': 'no-cache'})
            return hashlib.md5(urllib.request.urlopen(req, timeout=30).read()).hexdigest()
        except Exception:
            time.sleep(5)
    return None


def md5_file(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


async def main():
    local = '/workspace/work/haneum-winter-cabin-git/'
    for f in ['index.html', 'main.js', 'world.js']:
        lv = md5_url(LIVE + f)
        lc = md5_file(local + f)
        chk(f'라이브 md5 일치: {f}', lv == lc, {'live': lv, 'local': lc})

    p = await async_playwright().start()
    br = await launch(p)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    pg = await ctx.new_page()
    errs, cerrs, bad, reqs = [], [], [], []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:70]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
    pg.on('response', lambda r: reqs.append(r.url) if ('main.js' in r.url or 'world.js' in r.url) else None)
    CFG = [{"nickname": "concert_2026", "species": "on", "created_at": "2026-12-21T16:52:26Z"}]

    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' in u and mt in ('POST', 'PATCH', 'DELETE'):
            await route.fulfill(status=201, body='', headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u and 'kind=eq.config' in u:
            await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'})
        elif '/rest/v1/' in u or '/realtime/' in u:
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        else:
            await route.continue_()
    await pg.route('**/rest/v1/**', _route)
    await pg.add_init_script(WS_BLOCK)
    await pg.add_init_script("localStorage.setItem('wc_owner_id_v1', %s);" % json.dumps(OWNER))
    await pg.goto(LIVE + 'index.html?v=' + VER, wait_until='load', timeout=180000)
    await pg.wait_for_timeout(2500)
    try:
        if await pg.is_visible('#gift-notice.on'):
            await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)')
            await pg.evaluate("() => document.getElementById('intro-start').click()")
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
    for _ in range(60):
        if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
        await pg.wait_for_timeout(1000)
    await pg.wait_for_timeout(800)
    chk('라이브 캐시버스트: index.html → main.js?v=20261230am60 → world.js?v=20261230am60 로드',
        any('main.js?v=20261230am60' in u for u in reqs) and any('world.js?v=20261230am60' in u for u in reqs), reqs[:4])
    await pg.evaluate("() => window.__WT.stealthToggle(false)"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)

    d = await pg.evaluate("""() => { const W = window.__WT, w = W.world; const jr = w.atticJjimRoom;
      const cols = (w.atticColliders || []).filter(c => c.x < -18 && c.z > 0).map(c => ({ t: c.type, x: +c.x.toFixed(2), z: +c.z.toFixed(2), r: c.r, hw: c.hw, hd: c.hd }));
      const ic = w.atticIceCream.group; ic.updateMatrixWorld(true);
      let z0 = 1e9, z1 = -1e9; ic.traverse(o => { if (!o.isMesh || !o.geometry) return; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const b = o.geometry.boundingBox; const m = o.matrixWorld.elements;
        for (let i = 0; i < 8; i++) { const x = i & 1 ? b.max.x : b.min.x, y = i & 2 ? b.max.y : b.min.y, z = i & 4 ? b.max.z : b.min.z; const wz = m[2] * x + m[6] * y + m[10] * z + m[14]; if (wz < z0) z0 = wz; if (wz > z1) z1 = wz; } });
      return { ice: W.iceCreamInfo(), iceZ: [+z0.toFixed(2), +z1.toFixed(2)], cols, jj: jr ? { openZ0: jr.openZ0, openZ1: jr.openZ1, x0: jr.x0, z0: jr.z0, ceilY: jr.ceilY } : null,
               fridge: { x: +w.atticFridge.pos.x.toFixed(2), z: +w.atticFridge.pos.z.toFixed(2) }, esn: +w.atticEsnSign.position.z.toFixed(2),
               gallery: (() => { const g = W.atticGallery(); return { n: g.n, frames: g.frames }; })(), castle: w.atticAlbumCastle ? w.atticAlbumCastle.layers : null,
               kotatsu: !!(w.atticCozy && w.atticCozy.kotatsu), frames: W.framePhotoInfo().length, f8: (W.framePhotoInfo()[8] || {}).pool }; }""")
    chk('라이브 am60: 아이스크림 냉동고 (-24.85, 11.0) · 실측 z 10.33~11.67 · 웰컴 드링크 냉장고 (-24.95, 7.4)',
        abs(d['ice']['x'] + 24.85) < .01 and abs(d['ice']['z'] - 11.0) < .01 and abs(d['iceZ'][0] - 10.33) < .02 and abs(d['iceZ'][1] - 11.67) < .02
        and abs(d['fridge']['z'] - 7.4) < .01, {'ice': d['ice'], 'iceZ': d['iceZ']})
    chk('라이브 am60 콜라이더: 아이스크림 원 (-24.55, 11.0) r 0.85 · 냉장고 원 (-24.65, 7.4) r 1.25 · 책상 박스(-21, 4.7) 유지',
        any(abs(c['x'] + 24.55) < .01 and abs(c['z'] - 11.0) < .01 and abs(c['r'] - 0.85) < .001 for c in d['cols'])
        and any(abs(c['x'] + 24.65) < .01 and abs(c['z'] - 7.4) < .01 and abs(c['r'] - 1.25) < .001 for c in d['cols'])
        and any(c['t'] == 'box' and abs(c['x'] + 21) < .01 and abs(c['z'] - 4.7) < .01 for c in d['cols']), d['cols'])
    chk('라이브 am60 여유: 통(z 10.33) ↔ 찜질방 입구(z 13.8) 2.13m 여유 · 입구 13.8~19.4 그대로 · ESN 간판 z 8.6 그대로',
        d['jj'] and abs((d['jj']['openZ0'] - d['iceZ'][1]) - 2.13) < .03 and abs(d['jj']['openZ0'] - 13.8) < .01 and abs(d['jj']['openZ1'] - 19.4) < .01 and abs(d['esn'] - 8.6) < .01, d['jj'])
    chk('라이브 회귀(am59/am58): 1층 액자 9개(idx 8 ig261229) · 갤러리 43/11 · 앨범 성 30층 · 코타츠 · 찜질방(x -45 · z 5.0 · 천장 8.6)',
        d['frames'] == 9 and d['f8'] == 'ig261229' and d['gallery']['n'] == 43 and d['gallery']['frames'] == 11 and d['castle'] == 30 and d['kotatsu']
        and d['jj'] and d['jj']['x0'] == -45 and d['jj']['z0'] == 5.0 and d['jj']['ceilY'] == 8.6, {'gal': d['gallery'], 'castle': d['castle']})
    # 상황버튼: 새 자리 앞에서 [아이스크림 훔쳐먹기] 표시
    await pg.evaluate("() => window.__WT.atticSeed(-22.6, 11.0, 1.57)")
    shown = False
    for _ in range(30):
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => document.getElementById('ctx-icecream').classList.contains('show')"): shown = True; break
    chk('라이브 am60 새 자리 앞(-22.6, 11.0)에서 [🍦 아이스크림 훔쳐먹기] 상황버튼 표시', shown, shown)
    # 라이브 확인샷 (캔버스) — 검은 프레임이면 재시도, 실패해도 판정에는 영향 없음(로컬 확인샷이 최종 산출물)
    try:
        a = {'tx': -24.0, 'ty': 220 + 2.0, 'tz': 9.2, 'yaw': math.pi / 2, 'pitch': 0.085, 'dist': math.hypot(15.0, 3.0 + 1.2), 'hideDeer': True}
        await pg.wait_for_timeout(400)
        await canvas_shot(pg, '/workspace/downloads/am60_icecream_live.png', a, fov=62)
        ex = Image.open('/workspace/downloads/am60_icecream_live.png').convert('RGB').getextrema()
        print('live shot extrema', ex, flush=True)
    except Exception as e:
        print('live shot skipped', e, flush=True)
    chk('라이브 콘솔·pageerror·4xx/5xx 0건', len(errs) == 0 and len(cerrs) == 0 and len(bad) == 0, {'errs': errs[:3], 'cerrs': cerrs[:3], 'bad': bad[:3]})
    await ctx.close(); await br.close(); await p.stop()
    npass = sum(1 for _, ok, _ in RES if ok)
    print(f'\n==== am60 LIVE: {npass}/{len(RES)} PASS ====', flush=True)
    for n, ok, info in RES:
        if not ok: print('FAILED:', n, '|', str(info)[:300], flush=True)

asyncio.run(main())
