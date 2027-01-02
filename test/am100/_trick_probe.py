import os, sys, json, asyncio
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT=8606
async def main():
    serve(PORT)
    async def _route(route, request):
        u=request.url; mt=request.method
        if '/rest/v1/' not in u: await route.continue_(); return
        if mt in ('POST','PATCH','DELETE'): await route.fulfill(status=201, body='', headers={'content-type':'application/json'}); return
        if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'}); return
        await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'})
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul'); pg=await ctx.new_page()
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100trk1');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am100', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        for _ in range(80):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2200)
        await pg.evaluate("() => { const p = window.__WT.coverApi().player.pos; p.set(0,120,8.5); window.__WT.taeyangPut(1.7,9.7,0); }")
        await pg.wait_for_timeout(500)
        for kind in ('paw','spin','highfive','nose'):
            r = await pg.evaluate("(k) => window.__WT.taeyangTrick(k)", kind)
            print(kind, 'start→', r, flush=True)
            for i in range(14):
                await pg.wait_for_timeout(300)
                s = await pg.evaluate("() => { const s=window.__WT.taeyangState(); return [s.trickT, s.trickKind, s.busy, s.petT, s.hugT, s.legFL, s.legFR, s.trickSpin, s.trickNose]; }")
                print('  ', i, s, flush=True)
                if i>2 and (s[0] < 0 or s[0] == -1): break
            await pg.wait_for_timeout(400)
        print('ERRS', errs[:4])
        await ctx.close(); await br.close()
asyncio.run(main())
