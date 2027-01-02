import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import ARGS, WS_BLOCK, CFG, launch, ARCADE_ROWS
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8604
OUT='/workspace/downloads/am102'; os.makedirs(OUT, exist_ok=True)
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
            if 'arcade' in u: await rq.fulfill(status=200, body=json.dumps(ARCADE_ROWS), headers={'content-type':'application/json'}); return
            await rq.fulfill(status=200, body='[]', headers={'content-type':'application/json'}); return
        await rq.fulfill(status=201, body='', headers={'content-type':'application/json'})
    async with async_playwright() as p:
        br=await launch(p)
        ctx=await br.new_context(viewport={'width':VW,'height':VH}, timezone_id='Asia/Seoul', is_mobile=(MODE=='mobile'), has_touch=(MODE=='mobile'), device_scale_factor=2 if MODE=='mobile' else 1)
        pg=await ctx.new_page(); errs=rep['errs']
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)[:250]))
        await pg.route('**/rest/v1/**', rt); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam102qa2');")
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
        async def shot(n, wait=900):
            await pg.wait_for_timeout(wait); path=f'{OUT}/{MODE}_{n}.png'; await pg.screenshot(path=path); rep['shots'].append(path)
        await shot('01_plaza', 400)
        # --- fishing ---
        await E("() => document.getElementById('concert-btn').click()"); await shot('02_fishing_arrive', 1500)
        await E("() => window.__WT.iceFish.start()"); await pg.wait_for_timeout(500)
        await E("() => { const s=window.__WT.iceFish.state(); if(s.phase==='cast'){ return true; } return false; }")
        st = await E("() => window.__WT.iceFish.state()")
        await E("() => window.__WT.iceFish.biteNow()")
        await E("() => window.__WT.iceFish.timingNow()")
        await shot('03_fishing_timing', 300)
        r = await E("() => window.__WT.iceFish.tapCenter()")
        await shot('04_fishing_catch', 400)
        st3 = await E("() => window.__WT.iceFish.state()")
        rep['checks']['fish'] = {'tapCenter': r, 'res': st3.get('lastResult'), 'board': [b['name'] for b in st3.get('board',[])][:3], 'total': st3['book']['total']}
        # gold forced
        await E("() => { window.__WT.iceFish.forcedCatch('gsmelt'); }")
        await E("() => window.__WT.iceFish.biteNow()")
        stB = await E("() => window.__WT.iceFish.state()")
        await E("() => window.__WT.iceFish.timingNow()")
        await shot('05_fishing_gold_timing', 200)
        await E("() => window.__WT.iceFish.tapCenter()")
        await shot('06_fishing_gold_catch', 300)
        stG = await E("() => window.__WT.iceFish.state()")
        rep['checks']['fishGold'] = {'bang': stB.get('bangText'), 'gold': stB.get('bangGold'), 'zone': stB.get('bar',{}).get('zoneHalf'), 'res': stG.get('lastResult')}
        await E("() => window.__WT.iceFish.stop()")
        await E("() => window.__WT.iceFish.openBoard()"); await shot('07_fishing_board', 600)
        rep['checks']['boardText'] = await E("() => window.__WT.iceFish.boardListText()")
        await E("() => window.__WT.iceFish.closeBook()")
        # --- wishtree white / castle ---
        wl = await E("() => { const t=window.__WT.world.wishTreeCakeLeft; return t ? {x:+t.pos.x.toFixed(2), z:+t.pos.z.toFixed(2)} : null; }")
        await E(f"() => window.__WT.teleport({wl['x']+5:.2f}, {wl['z']+5:.2f})")
        await E("() => window.__WT.qaSetView(-0.8, 0.22, 11)")
        await shot('08_wishtree_white', 1200)
        cs = await E("() => { const c=window.__WT.world.atticAlbumCastle; return { x:+(c.group.position.x).toFixed(1), z:+(c.group.position.z).toFixed(1) }; }")
        await E(f"() => window.__WT.teleport({cs['x']:.2f}, {cs['z']+13:.2f})")
        await E("() => window.__WT.qaSetView(Math.PI, 0.30, 16)")
        await shot('09_album_castle', 1200)
        # --- bow ---
        await E("() => window.__WT.teleport(6, 24)"); await pg.wait_for_timeout(600)
        await E("() => window.__WT.qaSetView(Math.PI*0.85, 0.22, 8)")
        await E("() => document.getElementById('btn-wave').click()")
        await shot('10_bow', 500)
        rep['checks']['bowMsg'] = await E("() => Array.from(document.querySelectorAll('.bubble,.says,.say')).map(e=>e.textContent).slice(0,3)")
        # --- cabin 1F ---
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2500)
        rep['checks']['cabinPos'] = await E("() => { const a=window.__WT.coverApi(); return [a.player.pos.x.toFixed(1), a.player.pos.y.toFixed(2), a.player.pos.z.toFixed(1)]; }")
        # move into jjim area
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=12.0; a.player.pos.z=17.5; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(0.35, 0.42, 12.5)")
        await shot('11_cabin1f_jjim_inside', 1500)
        rep['checks']['cabinJjimView'] = await E("() => { const a=window.__WT.coverApi(); return { pos:[+a.player.pos.x.toFixed(1),+a.player.pos.z.toFixed(1)], exp:+a.renderer.toneMappingExposure.toFixed(3) }; }")
        # mat toggle via hook
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=14.0; a.player.pos.z=14.2; a.player.pos.y=a.player.baseY; }")
        await pg.wait_for_timeout(900)
        rep['checks']['ctxPose1f'] = await E("() => { const b=document.getElementById('ctx-pose'); return b ? { show:b.classList.contains('show'), text:b.textContent.trim() } : null; }")
        await shot('12_cabin1f_ctxpose', 1200)
        # karaoke
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=5.4; a.player.pos.z=10.9; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-1.2, 0.28, 7.5)")
        await shot('13_cabin1f_karaoke', 1400)
        rep['checks']['ctxKaraoke'] = await E("() => { const k=document.getElementById('ctx-karaoke'); return k ? { show:k.classList.contains('show'), text:k.textContent.trim() } : null; }")
        # arcade inside
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=5.2; a.player.pos.z=7.5; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-1.3, 0.22, 7.5)")
        await shot('14_cabin1f_arcade', 1400)
        # attic
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2500)
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=-38.6; a.player.pos.z=16.6; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-1.1, 0.30, 9.5)")
        await shot('15_attic_kiln', 1500)
        await E("() => { const a=window.__WT.coverApi(); a.player.pos.x=-30.0; a.player.pos.z=10.0; a.player.pos.y=a.player.baseY; }")
        await E("() => window.__WT.qaSetView(-1.57, 0.32, 12)")
        await shot('16_attic_jjim_room', 1400)
        await br.close()
    return rep
rep=asyncio.run(main())
print('REP '+json.dumps(rep, ensure_ascii=False)[:4000])
