import os, sys, json, asyncio, time
os.environ['LD_LIBRARY_PATH'] = '/workspace/.libs/x/usr/lib/x86_64-linux-gnu:/workspace/work/chromedeps/root/usr/lib/x86_64-linux-gnu'
from playwright.async_api import async_playwright
URL = 'https://haneum-daydream.github.io/winter-cabin/'
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit']
WS_BLOCK = "(() => { const Real = window.WebSocket; window.WebSocket = function(url, proto) { if (String(url).indexOf('winter-rt-relay') >= 0) return { readyState:0, send(){}, close(){}, addEventListener(){}, removeEventListener(){}, onopen:null, onmessage:null, onclose:null, onerror:null }; return proto === undefined ? new Real(url) : new Real(url, proto); }; window.WebSocket.CONNECTING=0; window.WebSocket.OPEN=1; window.WebSocket.CLOSING=2; window.WebSocket.CLOSED=3; })();"

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=ARGS)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page()
        errs, cerrs, bad = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: cerrs.append(m.text[:300]) if m.type == 'error' else None)
        pg.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:60]}') if r.status >= 400 and ('haneum-daydream.github.io' in r.url or '/rest/v1/' in r.url) else None)
        async def _route(route, request):
            u = request.url; mt = request.method
            if '/rest/v1/' in u or '/realtime/' in u:
                await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
            else: await route.continue_()
        await pg.route('**/rest/v1/**', _route)
        await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("try { localStorage.setItem('wc_owner_id_v1','omxdw1bhwqkcvsr26'); } catch (e) {}")
        t0 = time.time()
        await pg.goto(URL + '?v=20261228am49', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(3000)
        for i in range(120):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        print('loaded in', round(time.time() - t0, 1), 's', flush=True)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m){m.classList.remove('open'); m.style.display='none';} }")
        try:
            if await pg.is_visible('#intro-nick'):
                await pg.fill('#intro-nick', '승이(테스트)')
                await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => window.__WT.stealthToggle(false)")
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800)
        info = await pg.evaluate("""() => ({ ver: [...document.scripts].map(s => s.src).filter(s => s.includes('main.js')), desks: window.__WT.attDesks(),
            snack: { x: +window.__WT.world.atticSnackCorner.pos.x.toFixed(2), z: +window.__WT.world.atticSnackCorner.pos.z.toFixed(2), meshes: window.__WT.world.atticSnackCorner.group.children.length },
            pool: window.__WT.snackBitePool().length, frames: (window.__WT.world.atticGalleryFrames||[]).length,
            hagenLine: window.__WT.iceStealState().hagenLine, heartConst: window.__WT.snowDrawState ? true : false,
            inAttic: window.__WT.state.inAttic })""")
        print('LIVE_INFO', json.dumps(info, ensure_ascii=False), flush=True)
        # quick functional smoke on live
        await pg.evaluate("() => window.__WT.atticGalleryNext(0)")
        t1 = await pg.evaluate("() => document.getElementById('toast').textContent")
        print('toast on frame next:', t1, flush=True)
        print('ERRORS', len(errs), errs[:5], 'CERRS', len(cerrs), cerrs[:5], 'BAD', bad[:5], flush=True)
        await br.close()
asyncio.run(main())
