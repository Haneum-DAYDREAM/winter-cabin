import os, sys, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def poll(fn, cond, timeout=15.0, step=0.25):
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
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width':390,'height':844}, True)
        print('ready', await pg.evaluate("() => !!(window.__WT && window.__WT.ready)"), flush=True)
        await to_cabin(pg, 900); await to_attic(pg, 1800); await pg.wait_for_timeout(800)
        await pg.evaluate("() => { const W=window.__WT; W.atticSeed(-12.8, 3.2, -0.6); }"); await pg.wait_for_timeout(700)
        print('rps btn', await pg.evaluate("() => document.getElementById('ctx-rps').classList.contains('show')"), flush=True)
        await pg.evaluate("() => document.getElementById('ctx-rps').click()"); await pg.wait_for_timeout(500)
        print('rps open', await pg.evaluate("() => window.__WT.rpsState().open"), flush=True)
        await pg.evaluate("() => { window.__WT.rpsClose(); const W=window.__WT; W.atticSeed(13.4, -20.0, 0); }")
        await pg.wait_for_timeout(400)
        idx = await pg.evaluate("() => window.__WT.atticKotatsu().seatIdx[4]")
        await pg.evaluate("(i) => window.__WT.atticPose('cushion', i)", idx); await pg.wait_for_timeout(900)
        print('kotatsu cam', await pg.evaluate("() => ({pose: window.__WT.state.roomPose, camz: +window.__WT.camera.position.z.toFixed(1)})"), flush=True)
        await pg.screenshot(path='/workspace/downloads/am44_kotatsu_mobile.png')
        print('errs', errs[:3], 'bad', bad[:2], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
