import os, sys, json, asyncio
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
LIVE='https://haneum-daydream.github.io/winter-cabin/index.html?v=20270102am100'
async def main():
    async with async_playwright() as p:
        async def _route(route, request):
            u=request.url; mt=request.method
            if '/rest/v1/' not in u: await route.continue_(); return
            if mt in ('POST','PATCH','DELETE'): await route.fulfill(status=201, body='', headers={'content-type':'application/json'}); return
            if 'kind=eq.config' in u: await route.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'}); return
            await route.fulfill(status=200, body='[]', headers={'content-type':'application/json'})
        br=await launch(p); ctx=await br.new_context(viewport={'width':390,'height':844}, timezone_id='Asia/Seoul', has_touch=True); pg=await ctx.new_page()
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100leak1');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
        await pg.goto(LIVE, wait_until='load', timeout=180000); await pg.wait_for_timeout(2500)
        for _ in range(90):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(700)
        await pg.wait_for_timeout(600)
        E=pg.evaluate
        mem=lambda: E("() => { const m = window.__WT.coverApi().renderer.info.memory; return [m.geometries, m.textures]; }")
        print('plaza0', await mem(), flush=True)
        for i in range(1,7):
            await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(1100)
            a = await mem()
            await E("() => window.__exitCabinForGame()"); await pg.wait_for_timeout(1100)
            b = await mem()
            print(f'cycle{i} in={a} out={b}', flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
