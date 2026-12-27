import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => { window.__WT.renderer.setPixelRatio(0.4); }")
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(800)
        await to_attic(pg, 2200)
        await pg.mouse.click(640, 500)
        await pg.evaluate("() => window.__WT.openKaraoke()")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(1500)
        print('resumed', await pg.evaluate("() => JSON.stringify(window.__WT.atticCarolState())"), flush=True)
        await pg.evaluate("() => window.__WT.atticCarolForceBreak()")
        for i in range(10):
            await pg.wait_for_timeout(600)
            print(i, await pg.evaluate("() => JSON.stringify(window.__WT.atticCarolState())"), flush=True)
        print('cerrs', cerrs[-3:], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
