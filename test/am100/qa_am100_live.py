import os, sys, json, asyncio, hashlib, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
LIVE = 'https://haneum-daydream.github.io/winter-cabin/'
LVER = '20270102am100'
OUT = HERE + '/live/'; os.makedirs(OUT, exist_ok=True)
RES = []
def chk(n, ok, d=''):
    RES.append((n, bool(ok), str(d)[:300])); print(('PASS ' if ok else 'FAIL ') + n + (' | ' + str(d)[:200] if d else ''), flush=True)

def live_md5(name):
    for _ in range(3):
        try:
            req = urllib.request.Request(LIVE + name + '?v=' + LVER, headers={'User-Agent': 'Mozilla/5.0 qa-check'})
            b = urllib.request.urlopen(req, timeout=40).read()
            return hashlib.md5(b).hexdigest()
        except Exception as e:
            err = str(e)
    return 'ERR ' + err

async def main():
    for f in ('index.html', 'main.js', 'world.js', 'characters.js'):
        loc = hashlib.md5(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
        live = live_md5(f)
        chk(f'live md5 {f}', loc == live, f'local={loc[:10]} live={str(live)[:10]}')
    idx = urllib.request.urlopen(urllib.request.Request(LIVE + 'index.html', headers={'User-Agent': 'Mozilla/5.0 qa-check'}), timeout=40).read().decode('utf-8', 'ignore')
    chk('live index.html ?v=20270102am100', 'main.js?v=20270102am100' in idx)
    async with async_playwright() as p:
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' not in u: await route.continue_(); return
            if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
            if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', has_touch=True)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:220]))
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100live1');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
        await pg.goto(LIVE + 'index.html?v=' + LVER, wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(800)
        await pg.wait_for_timeout(800)
        E = pg.evaluate
        info = await E("""() => ({ ver: (document.querySelector('script[type=module]') || {}).src || '', slots: window.__WT.snowDrawSlots().length,
          tree: !!window.__WT.world.cabinWishTree, castle: window.__WT.world.atticAlbumCastle ? window.__WT.world.atticAlbumCastle.style : null,
          amb: window.__WT.world.roomAmbLight ? +window.__WT.world.roomAmbLight.intensity.toFixed(0) : null,
          nyBtn: !!document.getElementById('ny-btn'), jumpBtn: (document.getElementById('btn-tree-jump') || {}).textContent || '',
          mem: window.__WT.coverApi().renderer.info.memory })""")
        chk('live: am100 스크립트 로드', 'v=20270102am100' in info['ver'], info['ver'][-60:])
        chk('live: 3호 눈밭 슬롯 3', info['slots'] == 3, info['slots'])
        chk('live: 소원나무·성 palace3·조명 54', info['tree'] and info['castle'] == 'palace3' and info['amb'] == 54, json.dumps({k: info[k] for k in ('tree', 'castle', 'amb')}))
        chk('live: 새해 버튼 제거 · 오두막으로 라벨', (not info['nyBtn']) and ('오두막으로' in info['jumpBtn']), json.dumps({'nyBtn': info['nyBtn'], 'jump': info['jumpBtn']}))
        # 메모리 누수 체크: 오두막 5회 왕복
        await E("() => window.__WT.audioSetMusic(true)")
        m0 = await E("() => { const m = window.__WT.coverApi().renderer.info.memory; return { g: m.geometries, t: m.textures }; }")
        for i in range(5):
            await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(900)
            await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(900)
        await pg.wait_for_timeout(1200)
        m1 = await E("() => { const m = window.__WT.coverApi().renderer.info.memory; return { g: m.geometries, t: m.textures }; }")
        chk('live: 오두막 5회 왕복 메모리 누수 없음', abs(m1['g'] - m0['g']) <= 4 and abs(m1['t'] - m0['t']) <= 2, json.dumps({'before': m0, 'after': m1}))
        # 라이브 화면 확인
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2200)
        await pg.screenshot(path=OUT + 'live_01_cabin.png')
        await E("() => { const a = window.__WT.coverApi(); const t = window.__WT.world.cabinWishTree.pos; window.__WT.wish.inject(6); a.player.pos.set(t.x + 2.5, 120, t.z - 3.4); window.__WT.qaSetView(Math.PI - 0.34, 0.16, 6.9); }")
        await pg.wait_for_timeout(1800); await pg.screenshot(path=OUT + 'live_02_wish_tree.png')
        await E("() => window.__WT.wish.inject(0)")
        await E("() => { window.__WT.atticEnter(); }"); await pg.wait_for_timeout(2200)
        await E("() => { try { window.__atticArcadeNotice && window.__atticArcadeNotice.hide(); } catch (e) {} const a = window.__WT.coverApi(); a.player.pos.set(4.0, window.__WT.world.atticOriginY + 0.05, 13.2); window.__WT.qaSetView(Math.PI, 0.22, 6.0); }")
        await pg.wait_for_timeout(1800); await pg.screenshot(path=OUT + 'live_03_castle.png')
        await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1800)
        await E("() => { const a = window.__WT.coverApi(); const sl = window.__WT.snowDrawSlots()[2]; a.player.pos.set(0, 0.08, sl.z1 + 1.6); window.__WT.qaSetView(0.0, 0.46, 34); }")
        await pg.wait_for_timeout(2200); await pg.screenshot(path=OUT + 'live_04_snow3.png')
        chk('live: pageerror 0', len(errs) == 0, json.dumps(errs[:3]))
        await ctx.close(); await br.close()
    n = sum(1 for r in RES if r[1]); print(f'== LIVE am100 {n}/{len(RES)} PASS ==')
    json.dump([{'name': a, 'ok': b, 'detail': c} for a, b, c in RES], open(HERE + '/qa_am100_live.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
