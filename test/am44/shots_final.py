import os, sys, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def poll(fn, cond, timeout=20.0, step=0.2):
    t0=time.time(); last=None
    while time.time()-t0<timeout:
        last=await fn()
        if cond(last): return last
        await asyncio.sleep(step)
    return last
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':1280,'height':800}, False)
        await to_cabin(pg, 900); await to_attic(pg, 2200); await pg.wait_for_timeout(800)
        # ESN logo sign
        await pg.evaluate("""() => { const W=window.__WT; W.atticSeed(-16.0, 12.5, Math.PI/2);
            W.view.target.set(-25.9, 226.9, 8.6); W.view.yaw = Math.PI/2; W.view.pitch = 0.03; W.view.dist = 8.0; try{W.snapCamera();}catch(e){} }""")
        await pg.wait_for_timeout(2600)
        await pg.screenshot(path='/workspace/downloads/am44_esn_logo.png')
        # RPS
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-12.8, 3.2, -0.6); }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const W=window.__WT; const R=Math.random; Math.random=()=>0.01; W.rpsPlay('r'); Math.random=R; }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path='/workspace/downloads/am44_icecream_rps.png')
        await pg.evaluate("() => { window.__WT.rpsClose(); window.__WT.rpsReset(); }")
        print('single shots done errs', errs[:2], flush=True)
        await ctx.close()
        # Taeyang sofa: small vp to reach sit, then resize for shot
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':480,'height':360}, False)
        await to_cabin(pg, 900); await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__WT.taeyangWake()")
        await pg.evaluate("() => window.__WT.taeyangSofaForce()")
        tk = await pg.evaluate("() => window.__WT.taeyangTaskFull()")
        await pg.evaluate("(f) => window.__WT.taeyangPlace(f.x, f.z, true)", tk['front'])
        sit = await poll(lambda: pg.evaluate("() => window.__WT.taeyangTaskFull()"), lambda v: v and v['phase'] == 'sit', 20, 0.12)
        await pg.set_viewport_size({'width':1280,'height':800})
        await pg.wait_for_timeout(300)
        await pg.evaluate("""() => { const W=window.__WT; const t=W.taeyangState();
            W.view.target.set(t.x, W.player.pos.y + 0.75, t.z); W.view.yaw = Math.PI - 0.35; W.view.pitch = 0.16; W.view.dist = 5.0; try{W.snapCamera();}catch(e){} }""")
        await pg.wait_for_timeout(2200)
        await pg.screenshot(path='/workspace/downloads/am44_taeyang_sofa.png')
        print('sofa shot', await pg.evaluate("() => ({t: window.__WT.taeyangTaskFull(), st: window.__WT.taeyangState().x})"), flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
