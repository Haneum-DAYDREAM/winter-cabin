import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def poll(pg, js, cond, timeout=60, step=0.3):
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        last = await pg.evaluate(js)
        if cond(last): return last
        await pg.wait_for_timeout(int(step*1000))
    return last
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':480,'height':360}, False)
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1200)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        await pg.evaluate("() => window.__WT.atticSeed(0, 6, 0)")
        await pg.wait_for_timeout(500)
        ys = await poll(pg, "() => window.__WT.officeInspectState()", lambda s: s['state'] in ('idle',), 30, 0.3)
        print('before', ys['state'], ys['pos'], ys['hongState'])
        ok = await pg.evaluate("() => window.__WT.officeInspect()")
        print('kick', ok)
        t0 = time.time()
        log = []
        last_state = None
        while time.time() - t0 < 240:
            s = await pg.evaluate("() => window.__WT.officeInspectState()")
            if s['state'] != last_state:
                log.append((round(time.time()-t0,1), s['state'], s['pos'], s.get('hongState'), s.get('banterActive'), s['inspectSaid'], s['lastInspectLine']))
                last_state = s['state']
            if s['state'] == 'idle' and s['inspectSaid'] >= 1:
                break
            await pg.wait_for_timeout(300)
        for l in log: print('LOG', l)
        print('final', await pg.evaluate("() => window.__WT.officeInspectState()"))
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
