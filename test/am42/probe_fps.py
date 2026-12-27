import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        fps = await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0<2000) requestAnimationFrame(f); else r(n/2); }; requestAnimationFrame(f); })")
        print('fps outdoor', fps, flush=True)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1500)
        fps2 = await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0<2000) requestAnimationFrame(f); else r(n/2); }; requestAnimationFrame(f); })")
        print('fps cabin', fps2, flush=True)
        b = await pg.evaluate("() => { const W = window.__WT; W.taeyangThrowBall(0); return true; }")
        for i in range(6):
            await pg.wait_for_timeout(400)
            s = await pg.evaluate("() => window.__WT.taeyangBallState()")
            print(i, s, flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
