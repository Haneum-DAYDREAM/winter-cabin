import os, sys, json, asyncio
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, serve, launch
from playwright.async_api import async_playwright
PORT=8605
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
        await pg.route('**/rest/v1/**', _route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam100audio1');localStorage.setItem('wt_nick','승이(테스트)');localStorage.setItem('wt_joined','1');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am100', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        try:
            if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
            if await pg.is_visible('#intro-start'):
                await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        except Exception as e: print('intro err', e)
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => window.__WT.audioSetMusic(true)")
        await pg.wait_for_timeout(1500)
        print('A', json.dumps(await pg.evaluate("() => window.__WT.audioState()"), ensure_ascii=False))
        print('S', json.dumps(await pg.evaluate("() => ({ started: window.__WT.state ? window.__WT.state.started : null, intro: window.__WT.state ? window.__WT.state.intro : null, all: Object.keys(window.__WT).filter(k=>/state|music/i.test(k)) })"), ensure_ascii=False)[:300])
        await pg.mouse.click(640, 400)
        await pg.wait_for_timeout(1500)
        print('B', json.dumps(await pg.evaluate("() => window.__WT.audioState()"), ensure_ascii=False))
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2500)
        print('C', json.dumps(await pg.evaluate("() => window.__WT.audioState()"), ensure_ascii=False))
        print('D tv', json.dumps(await pg.evaluate("() => window.__WT.verticalTvNow()"), ensure_ascii=False)[:300])
        await ctx.close(); await br.close()
asyncio.run(main())
