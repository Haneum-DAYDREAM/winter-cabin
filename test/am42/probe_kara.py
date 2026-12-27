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
        print('carol0', await pg.evaluate("() => window.__WT.atticCarolState()"), flush=True)
        await pg.mouse.click(640, 300)
        await pg.evaluate("() => window.__WT.openKaraoke()")
        await pg.wait_for_timeout(2000)
        print('kara', await pg.evaluate("() => { const v = document.getElementById('kr-video'); return JSON.stringify({ paused: v.paused, muted: v.muted, vol: v.volume, rs: v.readyState, err: v.error && v.error.code, t: v.currentTime, K: window.__WT.karaokeState() }); }"), flush=True)
        await pg.wait_for_timeout(2000)
        print('kara2', await pg.evaluate("() => { const v = document.getElementById('kr-video'); return JSON.stringify({ paused: v.paused, muted: v.muted, t: v.currentTime }); }"), flush=True)
        await pg.evaluate("() => window.__WT.closeKaraoke()")
        await pg.wait_for_timeout(1500)
        print('after close carol', await pg.evaluate("() => window.__WT.atticCarolState()"), flush=True)
        await pg.evaluate("() => window.__WT.atticCarolForceBreak()")
        for i in range(6):
            await pg.wait_for_timeout(500)
            print(i, await pg.evaluate("() => JSON.stringify(window.__WT.atticCarolState())"), flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
