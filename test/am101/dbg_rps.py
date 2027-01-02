import os, sys, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import qa_am101_c as Q
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        br, ctx, pg, errs, bad = await Q.boot(p, port=8617, owner='omxqaam101dbg')
        E = pg.evaluate
        await E("() => window.__enterCabinForGame()"); await pg.wait_for_timeout(2200)
        await E("() => window.__WT.atticEnter()"); await pg.wait_for_timeout(2500)
        pos = await E("() => window.__WT.officeInspectState()")
        print('yoon', pos)
        yp = pos['pos']
        await E("(p) => { const pp = window.__WT.coverApi().player.pos; pp.set(p[0] + 1.6, 220.05, p[1] + 1.6); }", yp)
        await pg.wait_for_timeout(3500)
        print('banter before', await E("() => window.__WT.officeBanterState()"))
        await E("() => { window.__WT.officeBanterStart(); window.__WT.officeBanterNow(); }")
        for i in range(40):
            b = await E("() => window.__WT.officeBanterState()")
            if b['active']: break
            await pg.wait_for_timeout(150)
        print('banter active?', i, await E("() => window.__WT.officeBanterState()"))
        print('rpsOpen', await E("() => window.__WT.rpsOpen()"))
        await pg.wait_for_timeout(200)
        print('rpsState0', json.dumps(await E("() => window.__WT.rpsState()"), ensure_ascii=False)[:400])
        r = await E("() => window.__WT.rpsPlay('r')")
        print('rpsPlay →', r)
        for i in range(12):
            await pg.wait_for_timeout(120)
            s = await E("() => window.__WT.rpsState()")
            o = await E("() => window.__WT.officeInspectState()")
            print(i, 'seq', s['seq'], 'q', s['queue'], 'busy', s['busy'], 'yoon', s['yoonState'], 'mode', o['mode'], 'banter', o['banterActive'])
        print('errs', errs[:5])
        await ctx.close(); await br.close()
asyncio.run(main())
