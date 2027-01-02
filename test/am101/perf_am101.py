import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright

DIR = sys.argv[1]; PORT = int(sys.argv[2]); LVER = sys.argv[3]; LABEL = sys.argv[4]; OUT = sys.argv[5]

def serve_dir(d, port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=d))
    threading.Thread(target=h.serve_forever, daemon=True).start(); time.sleep(0.5)

async def main():
    serve_dir(DIR, PORT)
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
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam101perf');")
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
        async def info():
            return await E("""() => { const r = window.__WT.coverApi().renderer; const i = r.info; let meshes = 0, inst = 0; window.__WT.coverApi().scene.traverse((o) => { if (o.isMesh) meshes++; if (o.isInstancedMesh) inst += o.count; }); return { calls: i.render.calls, tris: i.render.triangles, geo: i.memory.geometries, tex: i.memory.textures, programs: i.programs ? i.programs.length : null, meshes, instances: inst }; }""")
        async def fps(ms=1600):
            return await E("""(ms) => new Promise((res) => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < ms) requestAnimationFrame(f); else res(+(n / ((performance.now() - t0) / 1000)).toFixed(1)); }; requestAnimationFrame(f); })""", ms)
        async def dismissAtticPopup():
            await E("() => { const b = document.getElementById('attic-arcade-ok') || document.getElementById('attic-arcade-x'); if (b) b.click(); const n = document.getElementById('attic-arcade-notice'); if (n) n.style.display = 'none'; }")
        out = {'label': LABEL, 'ver': LVER}
        await pg.wait_for_timeout(3200)
        await E("() => window.__WT.audioSetMusic(false)")
        out['outdoor'] = await info(); out['outdoor_fps'] = await fps()
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2600)
        out['cabin1f'] = await info(); out['cabin1f_fps'] = await fps()
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2600); await dismissAtticPopup(); await pg.wait_for_timeout(600)
        out['attic'] = await info(); out['attic_fps'] = await fps()
        rounds = []
        for i in range(3):
            await E("() => window.__WT.atticExit()"); await pg.wait_for_timeout(900)
            await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1400)
            m = await info(); rounds.append(m)
            await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1800)
            await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1800); await dismissAtticPopup(); await pg.wait_for_timeout(400)
        await E("() => window.__WT.atticExit()"); await pg.wait_for_timeout(700)
        await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1800)
        out['after_rounds_outdoor'] = await info()
        out['rounds_outdoor'] = rounds
        out['leak'] = {'geo': out['after_rounds_outdoor']['geo'] - rounds[0]['geo'], 'tex': out['after_rounds_outdoor']['tex'] - rounds[0]['tex'], 'round_deltas_geo': [rounds[i]['geo'] - rounds[i-1]['geo'] for i in range(1, len(rounds))], 'round_deltas_tex': [rounds[i]['tex'] - rounds[i-1]['tex'] for i in range(1, len(rounds))]}
        out['errors'] = errs[:3]
        print(json.dumps(out, ensure_ascii=False))
        json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=1)
        await ctx.close(); await br.close()
asyncio.run(main())
