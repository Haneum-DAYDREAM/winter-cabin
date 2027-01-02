# -*- coding: utf-8 -*-
import os, sys, json, asyncio, threading, functools, http.server, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am83')
from am83_util import WS_BLOCK, CFG, launch
from playwright.async_api import async_playwright
ROOT='/workspace/work/haneum-winter-cabin-git'; PORT=8607; OUT='/workspace/downloads/am103'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv:
    def __init__(self,port):
        http.server.ThreadingHTTPServer.allow_reuse_address=True
        self.h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=ROOT))
        threading.Thread(target=self.h.serve_forever,daemon=True).start(); time.sleep(0.4)
async def main():
    Srv(PORT); rep={'errs':[], 'c':{}}
    async with async_playwright() as p:
        br=await launch(p); ctx=await br.new_context(viewport={'width':1280,'height':800}, timezone_id='Asia/Seoul')
        pg=await ctx.new_page()
        pg.on('pageerror', lambda e: rep['errs'].append('PE '+str(e)[:200]))
        pg.on('console', lambda m: rep['errs'].append('CE '+m.text[:160]) if m.type=='error' else None)
        async def route(rq, request):
            u=request.url; m=request.method
            if '/rest/v1/' not in u: await rq.continue_(); return
            await rq.fulfill(status=200 if m=='GET' else 201, body=(json.dumps(CFG) if 'kind=eq.config' in u else ('[]' if m=='GET' else '')), headers={'content-type':'application/json'})
        await pg.route('**/rest/v1/**', route); await pg.add_init_script(WS_BLOCK)
        await pg.add_init_script("localStorage.setItem('wc_owner_id_v1','omxqaam103qa2');")
        await pg.goto(f'http://127.0.0.1:{PORT}/index.html?v=20270102am103', wait_until='load', timeout=180000)
        await pg.wait_for_timeout(2600)
        if await pg.is_visible('#gift-notice.on'): await pg.evaluate("() => document.getElementById('gift-notice-x').click()")
        if await pg.is_visible('#intro-nick'):
            await pg.fill('#intro-nick','승이(테스트)'); await pg.evaluate("() => document.getElementById('intro-start').click()")
        await pg.wait_for_timeout(1600)
        await pg.evaluate("() => { const m=document.getElementById('update-notice-modal'); if(m&&m.classList.contains('open')){const b=document.getElementById('un-ok'); if(b)b.click(); m.classList.remove('open'); m.style.display='none';} const g=document.getElementById('gift-notice'); if(g) g.classList.remove('on'); }")
        for i in range(100):
            if await pg.evaluate("() => !!(window.__WT && window.__WT.world && window.__WT.ready)"): break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(600)
        c=rep['c']
        c['world']=await pg.evaluate("() => { const I=window.__WT.iceFish.worldState(); const w=window.__WT.world; return { w:I, chest: window.__WT.iceFish.chest(), tables: window.__WT.iceFish.picnic.tables(), seats: window.__WT.iceFish.picnic.state().seats.length, gate: w.iceFishGate && [w.iceFishGate.x, w.iceFishGate.z] }; }")
        await pg.evaluate("() => document.getElementById('concert-btn').click()")
        await pg.wait_for_timeout(2500)
        c['arrive']=await pg.evaluate("() => ({ px:+window.__WT.player.pos.x.toFixed(1), pz:+window.__WT.player.pos.z.toFixed(1), ctx: window.__WT.iceFish.chestOpenCtx() })")
        await pg.screenshot(path=f'{OUT}/qa2_00_arrive.png')
        # fishing with proper timing
        c['seats']=await pg.evaluate("() => window.__WT.world.iceFishing.seats.map(s=>[s.idx,+s.x.toFixed(1),+s.z.toFixed(1)])")
        await pg.evaluate("() => { const s=window.__WT.world.iceFishing.seats[0]; window.__WT.player.pos.set(s.x, 0.6, s.z); }")
        await pg.wait_for_timeout(400)
        c['start']=await pg.evaluate("() => window.__WT.iceFish.start()")
        for i in range(60):
            if await pg.evaluate("() => window.__WT.iceFish.state().phase")=='wait': break
            await pg.wait_for_timeout(200)
        c['rodWait']=await pg.evaluate("() => window.__WT.iceFish.rodPose()")
        await pg.screenshot(path=f'{OUT}/qa2_01_seated_wait.png')
        await pg.evaluate("() => window.__WT.iceFish.forceBiteAfter(0.05)")
        for i in range(40):
            if await pg.evaluate("() => window.__WT.iceFish.state().phase")=='timing': break
            await pg.wait_for_timeout(120)
        c['phaseTiming']=await pg.evaluate("() => ({ ph: window.__WT.iceFish.state().phase, seat: window.__WT.iceFish.seat().barOn, hud: window.__WT.iceFish.seat().hudOn })")
        await pg.screenshot(path=f'{OUT}/qa2_02_timing_bar.png')
        await pg.evaluate("() => window.__WT.iceFish.tapCenter()")
        await pg.wait_for_timeout(300)
        c['catch1']=await pg.evaluate("() => ({ res: window.__WT.iceFish.state().lastResult, last: (window.__WT.iceFish.state().lastCatch||null), sfx: Object.keys(window.__WT.iceFish.sfxLog()), book: window.__WT.iceFish.state().book.counts })")
        await pg.wait_for_timeout(1500)
        # force figurine via forcedCatch
        c['fc']=await pg.evaluate("() => window.__WT.iceFish.forcedCatch('neungeum')")
        await pg.wait_for_timeout(500)
        c['fig']=await pg.evaluate("() => ({ seat: window.__WT.iceFish.seat(), stand: window.__WT.iceFish.standOwned(), bag: window.__WT.iceFish.state().book.counts })")
        await pg.screenshot(path=f'{OUT}/qa2_03_fig_fx.png')
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => window.__WT.iceFish.stop()")
        await pg.wait_for_timeout(300)
        c['afterStop']=await pg.evaluate("() => window.__WT.iceFish.seat()")
        # chest / inventory
        await pg.evaluate("() => { const ch=window.__WT.iceFish.chest(); window.__WT.player.pos.set(ch[0], 0.6, ch[1]+1.6); }")
        await pg.wait_for_timeout(700)
        c['chestCtx']=await pg.evaluate("() => window.__WT.iceFish.chestOpenCtx()")
        c['inv']=await pg.evaluate("() => { const I=window.__WT.iceFish; const ok=I.invOpen(); return { ok, open: I.invOpenNow(), slots: I.invSlots(), det: I.invSel('neungeum') }; }")
        await pg.screenshot(path=f'{OUT}/qa2_04_inventory.png')
        await pg.evaluate("() => window.__WT.iceFish.invClose()")
        # cook
        await pg.evaluate("() => { const w=window.__WT.world, st=w.iceFryStall; window.__WT.player.pos.set(st.x+2.0, 0.6, st.z+1.2); }")
        await pg.wait_for_timeout(600)
        c['cook']=await pg.evaluate("() => { const C=window.__WT.iceFish.cook(); const ok=C.start('fry'); return { ok, active: C.active, kind: C.kind }; }")
        await pg.wait_for_timeout(700)
        c['cookMid']=await pg.evaluate("() => { const C=window.__WT.iceFish.cook(); return { active: C.active, t: C.t, stick: C.stick }; }")
        await pg.screenshot(path=f'{OUT}/qa2_05_cook.png')
        await pg.wait_for_timeout(2800)
        c['cookDone']=await pg.evaluate("() => { const C=window.__WT.iceFish.cook(); return { active: C.active, bubbles: window.__WT.iceFish.zoneBubbles() }; }")
        # bungeo cook
        await pg.evaluate("() => { const w=window.__WT.world, st=w.iceBungeoStall; window.__WT.player.pos.set(st.x-2.0, 0.6, st.z+1.2); }")
        await pg.wait_for_timeout(600)
        c['cook2']=await pg.evaluate("() => window.__WT.iceFish.cook().start('bungeo')")
        await pg.wait_for_timeout(3000)
        c['cook2done']=await pg.evaluate("() => ({ active: window.__WT.iceFish.cook().active, bubbles: window.__WT.iceFish.zoneBubbles() })")
        # picnic
        c['picnic']=await pg.evaluate("() => { const w=window.__WT.iceFish.picnic.tables()[0]; window.__WT.player.pos.set(w.x+1.6, 0.6, w.z); window.__WT.iceFish.picnic.sit(); return window.__WT.iceFish.picnic.state(); }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=f'{OUT}/qa2_06_picnic.png')
        c['picnicStand']=await pg.evaluate("() => { window.__WT.iceFish.picnic.stand(); return window.__WT.iceFish.picnic.state(); }")
        # passage: fishing gate -> jjim
        await pg.evaluate("() => { const g=window.__WT.world.iceFishGate; window.__WT.player.pos.set(g.x, 0.6, g.z-1.2); }")
        await pg.wait_for_timeout(500)
        c['toJjim']=await pg.evaluate("() => { const r=window.__WT.iceFish.toJjim(); const P=window.__WT.player.pos; return { r, inCabin: window.__WT.state.inCabin, px:+P.x.toFixed(1), pz:+P.z.toFixed(1) }; }")
        await pg.wait_for_timeout(3000)
        await pg.screenshot(path=f'{OUT}/qa2_07_annex_passage.png')
        c['camAnnex']=await pg.evaluate("() => { const c=window.__WT.camera.position; return [+c.x.toFixed(1),+c.y.toFixed(1),+c.z.toFixed(1)]; }")
        # passage trigger -> fishing
        await pg.evaluate("() => { const p=window.__WT.world.cabinJjimPassage; window.__WT.player.pos.set(p.x, 120.04, p.z); }")
        await pg.wait_for_timeout(1800)
        c['backToFish']=await pg.evaluate("() => ({ inCabin: window.__WT.state.inCabin, px:+window.__WT.player.pos.x.toFixed(1), pz:+window.__WT.player.pos.z.toFixed(1) })")
        await br.close()
    print(json.dumps(rep, ensure_ascii=False)[:6000])
asyncio.run(main())
