import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
H.VER = '20261228am46'
async def poll(pg, js, cond, timeout=30, step=0.3):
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
        await H.to_cabin(pg, 600); await H.to_attic(pg, 1500)
        print('FPS', await pg.evaluate("() => new Promise(r => { let n=0; const t0=performance.now(); const f=()=>{ n++; if (performance.now()-t0>2000) r(n/2); else requestAnimationFrame(f); }; requestAnimationFrame(f); setTimeout(()=>r(-n), 6000); })"))
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); const W=window.__WT; W.world.atticFridge && (W.world.atticFridge.target = 0); }")
        await pg.wait_for_timeout(600)
        print('HONG0', await pg.evaluate("() => window.__WT.officeInspectState()"))
        m0 = await pg.evaluate("() => ({m: window.__WT.attMonitors(), s: window.__WT.world._monSteps})")
        await pg.evaluate("() => { for (let i=0;i<20;i++) window.__WT.world.atticOfficeMonitorTick(0.2); }")
        m1 = await pg.evaluate("() => ({m: window.__WT.attMonitors(), s: window.__WT.world._monSteps})")
        print('MON0', json.dumps(m0)); print('MON1', json.dumps(m1))
        await pg.evaluate("() => window.__WT.setSnow(30)")
        await pg.evaluate("() => window.__WT.atticSeed(0, -6, 0)")
        s1 = await poll(pg, "() => window.__WT.snowballZone()", lambda v: v['btnHidden'] is True, 20, 0.3)
        print('SNOW shelter', s1)
        await pg.evaluate("() => window.__WT.throwSnowball()")
        await pg.wait_for_timeout(400)
        print('SNOW after throw shelter', await pg.evaluate("() => window.__WT.snowballZone()"))
        await pg.evaluate("() => window.__WT.atticSeed(4, 8, 0)")
        s2 = await poll(pg, "() => window.__WT.snowballZone()", lambda v: v['btnHidden'] is False and v['allowed'] is True, 20, 0.3)
        print('SNOW office', s2)
        await pg.evaluate("() => window.__WT.throwSnowball()")
        await pg.wait_for_timeout(400)
        print('SNOW after throw office', await pg.evaluate("() => window.__WT.snowballZone()"))
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
