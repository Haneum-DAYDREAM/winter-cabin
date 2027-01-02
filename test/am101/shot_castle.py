import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT = 8619; LVER = '20270102am101'; SHOT = HERE + '/shots/'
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
        pg = await ctx.new_page(); errs = []; bad = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)[:300]))
        pg.on('response', lambda r: bad.append(str(r.status) + ' ' + r.url.split('/')[-1]) if r.status >= 400 and '127.0.0.1' in r.url else None)
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101castle');")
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
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2500)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2000)
        await pg.evaluate("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const m = document.getElementById('attic-arcade-notice'); if (m) m.style.display='none'; }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { document.getElementById('hud').style.opacity = '0'; try { window.__WT.deer.root.visible = false; const b = document.querySelector('#attic-arcade-notice .aan-x, #attic-arcade-x, .aan-ok'); } catch (e) {} const an = document.getElementById('attic-arcade-notice'); if (an) an.style.display = 'none'; }")
        info = await pg.evaluate("() => { const c = window.__WT.world.atticAlbumCastle; const g = c && c.group; const d = window.__WT.coverApi().renderer.info; return { c: c ? { albums: c.albums, style: c.style, topY: c.topY, info: g && g.userData.castleInfo } : null, calls: d.render.calls, tris: d.render.triangles }; }")
        print('INFO', json.dumps(info, ensure_ascii=False))
        for name, (x, z, yaw, pitch, dist) in {
            'castle_front': (4.0, 14.6, 3.1416, 0.12, 4.6),
            'castle_close': (4.0, 16.2, 3.1416, 0.06, 3.0),
            'castle_angle': (4.0, 15.2, 3.1416 + 0.5, 0.16, 5.0),
        }.items():
            await pg.evaluate("(a) => { const W = window.__WT; const p = W.coverApi().player.pos; p.set(a[0], 220.05, a[1]); W.coverApi().player.yaw = 0; W.qaSetView(a[2], a[3], a[4]); }", [x, z, yaw, pitch, dist])
            await pg.wait_for_timeout(1400)
            await pg.screenshot(path=SHOT + f'am101_castle_{name}.png')
        print('ERRS', json.dumps(errs[:5], ensure_ascii=False), 'BAD', json.dumps(bad[:5]))
        await ctx.close(); await br.close()
asyncio.run(main())
