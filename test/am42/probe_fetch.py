import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from harness import *
async def main():
    start_server()
    async with async_playwright() as p:
        br = await launch(p)
        ctx, pg, errs, cerrs, bad = await open_page(br, {'width': 1280, 'height': 800}, False)
        await pg.evaluate("() => window.__enterCabinForGame()")
        await pg.wait_for_timeout(1400)
        st = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), bs: window.__WT.taeyangBallState() })")
        print('t0', json.dumps(st)[:500], flush=True)
        print('sleepNow', await pg.evaluate("() => window.__WT.taeyangSleepNow()"), flush=True)
        await pg.wait_for_timeout(500)
        print('after sleep', json.dumps(await pg.evaluate("() => window.__WT.taeyangState()"))[:400], flush=True)
        print('throw', await pg.evaluate("() => window.__WT.taeyangThrowBall(0)"), flush=True)
        for i in range(14):
            await pg.wait_for_timeout(500)
            s = await pg.evaluate("() => ({ ts: window.__WT.taeyangState(), bs: window.__WT.taeyangBallState(), a: window.__WT.taeyangAm42() })")
            print(i, s['ts']['task'], s['ts']['mode'], s['ts']['idleAct'], 'pos', s['ts']['x'], s['ts']['z'], '| ball', s['bs']['state'], s['bs']['cx'], s['bs']['cz'], '| bub', s['ts']['bubbles'], flush=True)
        await ctx.close(); await br.close()
asyncio.run(main())
