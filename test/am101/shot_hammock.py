import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8626; LVER = '20270102am101'; SHOT = HERE + '/shots/'
async def main():
    serve(PORT)
    async def _route(route, request):
        u = request.url; mt = request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST', 'PATCH', 'DELETE'): await route.fulfill(status=201, body='', headers={'content-type': 'application/json'}); return
        if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type': 'application/json'})
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': 1280, 'height': 800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:300]))
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101hm');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v={LVER}', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception: pass
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m = document.getElementById('update-notice-modal'); if (m && m.classList.contains('open')) { const b = document.getElementById('un-ok'); if (b) b.click(); m.classList.remove('open'); m.style.display='none'; } }")
        for _ in range(80):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        E = pg.evaluate
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2400)
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600)
        await E("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const n = document.getElementById('attic-arcade-notice'); if (n) n.style.display = 'none'; }")
        h2 = await E("() => { const h = window.__WT.world.atticHammocks[2]; return { x: h.pos.x, z: h.pos.z, lx: h.liePos.x, lz: h.liePos.z }; }")
        await E("(h) => { const p = window.__WT.coverApi().player.pos; p.set(h.x - 1.6, 220.05, h.z); }", h2)
        await pg.wait_for_timeout(600)
        r = await E("() => window.__WT.atticPoseToggle('hammock', 2)")
        await pg.wait_for_timeout(900)
        st = await E("() => { const W = window.__WT; const c = W.cabinPoseInfo(); return { r: c.pose, px: c.pos, view: c.viewYaw, ctx: c.ctxShow, cam: [ +W.coverApi().camera.position.x.toFixed(2), +W.coverApi().camera.position.y.toFixed(2), +W.coverApi().camera.position.z.toFixed(2) ] }; }")
        print('POSE', r, json.dumps(st))
        await pg.screenshot(path=SHOT + 'am101_25_attic_hammock_east.png')
        # 서쪽 해먹 0
        await E("() => window.__WT.atticPoseToggle('stand')"); await pg.wait_for_timeout(400)
        h0 = await E("() => { const h = window.__WT.world.atticHammocks[0]; return { x: h.pos.x, z: h.pos.z }; }")
        await E("(h) => { const p = window.__WT.coverApi().player.pos; p.set(h.x + 1.6, 220.05, h.z); }", h0)
        await pg.wait_for_timeout(600)
        await E("() => window.__WT.atticPoseToggle('hammock', 0)"); await pg.wait_for_timeout(900)
        await pg.screenshot(path=SHOT + 'am101_26_attic_hammock_west.png')
        print('ERRS', errs[:3])
        await ctx.close(); await br.close()
asyncio.run(main())
