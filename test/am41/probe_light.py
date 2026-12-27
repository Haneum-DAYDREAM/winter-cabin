import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(900)
        await to_attic(pg, 1500)
        js = "() => { const W = window.__WT; const w = W.world; return { amb: w.atticAmbientLight ? +w.atticAmbientLight.intensity.toFixed(2) : null, shelter: w.atticShelterLight ? +w.atticShelterLight.intensity.toFixed(2) : null, exp: W.renderer ? +W.renderer.toneMappingExposure.toFixed(3) : null, cozy: W.atticCozyState ? { fl: W.atticCozyState().fireLight, fl2: W.atticCozyState().fireLight2 } : null }; }"
        for t in (0, 4, 10, 20):
            await pg.wait_for_timeout(t * 1000 if t else 0)
            print(t, await pg.evaluate(js), flush=True)
        await ctx.close(); await br.close()

asyncio.run(main())
