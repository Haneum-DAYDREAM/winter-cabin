import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8605
OUT='/workspace/downloads/am102'
MODE = sys.argv[1] if len(sys.argv)>1 else 'desktop'
VW,VH = (1280,800) if MODE=='desktop' else (390,844)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
async def main():
    http.server.ThreadingHTTPServer.allow_reuse_address=True
    h=http.server.ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=h.serve_forever,daemon=True).start(); time.sleep(0.4)
    rep={'shots':[], 'checks':{}, 'errs':[]}
    async def rt(rq, r):
        u=r.url
        if '/rest/v1/' not in u: await rq.continue_(); return
        if r.method=='GET':
            if 'kind=eq.config' in u: await rq.fulfill(status=200, body=json.dumps(CFG), headers={'content-type':'application/json'}); return
            await rq.fulfill(status=200, body='[]', headers={'content-type':'application/json'}); return
        await rq.fulfill(status=201, body='', headers={'content-type':'application/json'})
    async with async_playwright() as p:
        br=await launch(p)
        ctx=await br.new_context(viewport={'width':VW,'height':VH}, timezone_id='Asia/Seoul', is_mobile=(MODE=='mobile'), has_touch=(MODE=='mobile'), device_scale_factor=2 if MODE=='mobile' else 1)
        pg=await ctx.new_page(); errs=rep['errs']
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)[:250]))
        await pg.route('**/rest/v1/**', rt); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam102qa3');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am102', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1200)
        E = pg.evaluate
        async def shot(n, wait=1400):
            await pg.wait_for_timeout(wait); path=f'{OUT}/{MODE}_{n}.png'; await pg.screenshot(path=path); rep['shots'].append(path)
        await shot('01_plaza', 300)
        await E("() => document.getElementById('concert-btn').click()"); await shot('02_fishing_arrive', 1500)
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2500)
        # inside jjim center, look toward the karaoke/west wall
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=13.5; a.player.pos.z=9.5; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(1.05, 0.26, 8.5)")
        await shot('11_cabin1f_jjim_inside')
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=14.0; a.player.pos.z=13.8; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-0.75, 0.30, 7.0)")
        await shot('12_cabin1f_mats_arcade')
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=6.4; a.player.pos.z=10.9; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-0.45, 0.22, 5.6)")
        await shot('13_cabin1f_karaoke')
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=6.3; a.player.pos.z=7.5; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-0.55, 0.20, 5.6)")
        await shot('14_cabin1f_arcade')
        # near the entrance looking in from the room (jjim front)
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=12.0; a.player.pos.z=6.0; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(2.7, 0.24, 9.0)")
        await shot('15_cabin1f_jjim_front', 1500)
        # attic
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2500)
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=-37.0; a.player.pos.z=15.0; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-1.05, 0.24, 6.5)")
        await shot('16_attic_kiln', 1600)
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=-30.5; a.player.pos.z=11.0; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-1.57, 0.26, 8.5)")
        await shot('17_attic_jjim_room', 1500)
        await br.close()
    return rep
rep=asyncio.run(main())
print('REP '+json.dumps(rep, ensure_ascii=False)[:1200])
