import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *

async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(1500)
        js = "() => { const W = window.__WT; return { hong: W.hongState().state, yoon: W.yoonState().state, ban: W.officeBanter(), now: Date.now(), sayUntil: [window.__WT.world ? null : null] }; }"
        for i in range(6):
            print(i, await pg.evaluate(js), flush=True)
            if i == 1:
                await pg.evaluate("() => window.__WT.officeBanterStart()")
            await pg.wait_for_timeout(4000)
        await ctx.close(); await br.close()

asyncio.run(main())
