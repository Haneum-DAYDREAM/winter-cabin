# -*- coding: utf-8 -*-
"""am103 boot smoke + cabin annex checks"""
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch, ARCADE_ROWS
from playwright.async_api import async_playwright
ROOT = '/workspace/work/haneum-winter-cabin-git'
PORT = 8603
OUT = '/workspace/downloads/am103'
os.makedirs(OUT, exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else 'desktop'
VW, VH = (1280, 800) if MODE == 'desktop' else (390, 844)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv:
    def __init__(self, port):
        http.server.ThreadingHTTPServer.allow_reuse_address = True
        self.h = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Q, directory=ROOT))
        threading.Thread(target=self.h.serve_forever, daemon=True).start(); time.sleep(0.4)
REQ = {'post': 0, 'patch': 0, 'del': 0, 'get': 0}
async def main():
    Srv(PORT)
    rep = {'mode': MODE, 'shots': [], 'checks': {}, 'errs': []}
    async def route(rq, request):
        u = request.url; m = request.method
        if '/rest/v1/' not in u: await rq.continue_(); return
        if m == 'GET':
            REQ['get'] += 1
            if 'kind=eq.config' in u: await rq.fulfill(status=200, body=json.dumps(CFG), headers={'content-type': 'application/json'}); return
            if 'arcade_score' in u: await rq.fulfill(status=200, body=json.dumps(ARCADE_ROWS), headers={'content-type': 'application/json'}); return
            await rq.fulfill(status=200, body='[]', headers={'content-type': 'application/json'}); return
        REQ['post' if m == 'POST' else ('patch' if m == 'PATCH' else 'del')] += 1
        await rq.fulfill(status=201, body='', headers={'content-type': 'application/json'})
    async with async_playwright() as p:
        br = await launch(p)
        ctx = await br.new_context(viewport={'width': VW, 'height': VH}, timezone_id='Asia/Seoul', is_mobile=(MODE == 'mobile'), has_touch=(MODE == 'mobile'), device_scale_factor=2 if MODE == 'mobile' else 1)
        pg = await ctx.new_page(); errs = rep['errs']
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:300]))
        pg.on('console', lambda m: errs.append('CONSOLE ' + m.text[:200]) if m.type == 'error' else None)
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103qa1');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270103am104', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick', '승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1200)
        async def shot(name):
            path = f'{OUT}/{MODE}_{name}.png'
            await pg.screenshot(path=path); rep['shots'].append(path); return path
        rep['checks']['ready'] = await pg.evaluate("() => ({ ready: !!window.__WT.ready, ann: window.__WT.world.cabinJjimState ? window.__WT.world.cabinJjimState() : null, cozy: !!window.__WT.world.cabinCozy, arcade: window.__WT.world.cabinArcade.list.map(c => [c.kind, +c.x.toFixed(2), +c.z.toFixed(2)]), ktv: !!window.__WT.world.cabinJjimKaraokeTv })")
        await shot('00_plaza')
        # enter cabin
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(2500)
        await shot('01_cabin_hall')
        rep['checks']['inCabin'] = await pg.evaluate("() => ({ inCabin: window.__WT.state.inCabin, inAttic: window.__WT.state.inAttic, px:+window.__WT.player.pos.x.toFixed(2), pz:+window.__WT.player.pos.z.toFixed(2), py:+window.__WT.player.pos.y.toFixed(2) })")
        # teleport inside hall looking at south wall: place at (12, 6) facing +z (yaw π? deer faces -z at yaw 0?)
        await pg.evaluate("() => { const WT=window.__WT; WT.player.pos.set(12.0, 120.04, 6.0); WT.player.baseY = 120.04; WT.player.yaw = Math.PI; WT.state.yaw = Math.PI; }")
        await pg.wait_for_timeout(1500)
        await shot('02_cabin_hall_look_south')
        # move into annex
        await pg.evaluate("() => { const WT=window.__WT; WT.player.pos.set(12.0, 120.04, 23.0); WT.player.baseY = 120.04; }")
        await pg.wait_for_timeout(1500)
        await shot('03_annex_inside')
        await pg.evaluate("() => { const WT=window.__WT; WT.player.pos.set(12.0, 120.04, 29.0); WT.player.baseY = 120.04; }")
        await pg.wait_for_timeout(1500)
        await shot('04_annex_mats')
        rep['checks']['posAfterClamp'] = await pg.evaluate("() => ({ px:+window.__WT.player.pos.x.toFixed(2), pz:+window.__WT.player.pos.z.toFixed(2) })")
        await br.close()
    return rep
rep = asyncio.run(main())
print(json.dumps(rep, ensure_ascii=False)[:4000])
json.dump(rep, open('/workspace/work/haneum-winter-cabin-git/test/am103/boot_result.json','w'), ensure_ascii=False)
