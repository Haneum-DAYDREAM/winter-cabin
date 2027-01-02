# -*- coding: utf-8 -*-
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch, ARCADE_ROWS
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'; PORT = 8604
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv:
    def __init__(self, port):
        http.server.ThreadingHTTPServer.allow_reuse_address = True
        self.h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
        threading.Thread(target=self.h.serve_forever, daemon=True).start(); time.sleep(0.4)
async def main():
    Srv(PORT); rep={'errs':[], 'checks':{}}
    async def route(rq, request):
        u=request.url; m=request.method
        if '/rest/v1/' not in u: await rq.continue_(); return
        await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul')
        pg = await ctx.new_page(); errs=rep['errs']
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)[:300]))
        pg.on('console', lambda m: errs.append('CONSOLE '+m.text[:200]) if m.type=='error' else None)
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103sm2');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am103', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2500)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1500)
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1200)
        rep['checks']['fishWorld'] = await pg.evaluate("() => window.__WT.iceFish.worldState()")
        rep['checks']['items'] = await pg.evaluate("() => window.__WT.iceFish.items.map(x=>x.id)")
        rep['checks']['fig'] = await pg.evaluate("() => window.__WT.iceFish.figurineIds()")
        # go to fishing spot via button
        await pg.evaluate("() => document.getElementById('concert-btn').click()")
        await pg.wait_for_timeout(1800)
        rep['checks']['afterGo'] = await pg.evaluate("() => ({ px:+window.__WT.player.pos.x.toFixed(2), pz:+window.__WT.player.pos.z.toFixed(2), state: window.__WT.iceFish.seat() })")
        await pg.screenshot(path='/workspace/downloads/am103/desktop_05_fish_arrive.png')
        # walk to seat 0
        rep['checks']['seats'] = await pg.evaluate("() => window.__WT.world.iceFishing.seats.map(s=>[s.idx, +s.x.toFixed(2), +s.z.toFixed(2), +s.yaw.toFixed(2)])")
        await pg.evaluate("() => { const s=window.__WT.world.iceFishing.seats[0]; const W=window.__WT; W.player.pos.set(s.x, 0.5, s.z); }")
        await pg.wait_for_timeout(400)
        rep['checks']['startRes'] = await pg.evaluate("() => window.__WT.iceFish.start()")
        await pg.wait_for_timeout(600)
        rep['checks']['afterStart'] = await pg.evaluate("() => ({ st: window.__WT.iceFish.state().phase, seat: window.__WT.iceFish.seat() })")
        await pg.screenshot(path='/workspace/downloads/am103/desktop_06_fish_seated.png')
        await pg.evaluate("() => { const I=window.__WT.iceFish; I.forceBiteAfter(0.05); }")
        for i in range(40):
            s = await pg.evaluate("() => window.__WT.iceFish.state().phase")
            if s == 'timing': break
            await pg.wait_for_timeout(150)
        await pg.evaluate("() => window.__WT.iceFish.tapCenter()")
        await pg.wait_for_timeout(500)
        rep['checks']['caught'] = await pg.evaluate("() => ({ st: window.__WT.iceFish.state().lastResult, seat: window.__WT.iceFish.seat(), sfx: window.__WT.iceFish.sfxLog() })")
        # forced figurine catch
        await pg.evaluate("() => { window.__WT.iceFish.forcedCatch('neungeum'); window.__WT.iceFish.stop(); }")
        await pg.wait_for_timeout(300)
        rep['checks']['afterStop'] = await pg.evaluate("() => window.__WT.iceFish.seat()")
        await pg.evaluate("() => { const s=window.__WT.world.iceFishing.seats[1]; window.__WT.player.pos.set(s.x, 0.5, s.z); }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => window.__WT.iceFish.start()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for i in range(40):
            s = await pg.evaluate("() => window.__WT.iceFish.state().phase")
            if s == 'timing': break
            await pg.wait_for_timeout(150)
        await pg.evaluate("() => window.__WT.iceFish.tapCenter()")
        await pg.wait_for_timeout(400)
        rep['checks']['figCatch'] = await pg.evaluate("() => ({ res: window.__WT.iceFish.state().lastResult, seat: window.__WT.iceFish.seat(), stand: window.__WT.iceFish.standOwned() })")
        await pg.screenshot(path='/workspace/downloads/am103/desktop_07_fig_catch.png')
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.iceFish.stop()")
        # stalls
        rep['checks']['zone'] = await pg.evaluate("() => ({ fry: window.__WT.iceFish.fryEat(), bungeo: window.__WT.iceFish.bungeoBake(), disp: window.__WT.iceFish.displayWatch() })")
        await br.close()
    return rep
rep = asyncio.run(main())
print(json.dumps(rep, ensure_ascii=False)[:5000])
