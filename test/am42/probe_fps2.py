import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1200)
        fpsA = await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0<2000) requestAnimationFrame(f); else r(n/2); }; requestAnimationFrame(f); })")
        await pg.evaluate("() => window.__WT.renderer.setPixelRatio(0.4)")
        await pg.wait_for_timeout(600)
        fpsB = await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0<2000) requestAnimationFrame(f); else r(n/2); }; requestAnimationFrame(f); })")
        print('fps cabin normal', fpsA, 'pixelRatio0.4', fpsB, flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
