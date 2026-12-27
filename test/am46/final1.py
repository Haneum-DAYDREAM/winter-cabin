import sys, asyncio, json, time
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am46'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def poll(pg, js, cond, timeout=25, step=0.3):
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
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 500); await H.to_attic(pg, 1500)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, -1.5708)")
        await poll(pg, "() => document.getElementById('ctx-icecream').classList.contains('show')", lambda v: v is True, 20)
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=TMP+'ice_dom.png')
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(40):
            await pg.wait_for_timeout(250)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.8: break
        print('steal', st)
        await pg.screenshot(path=TMP+'ice_dom2.png')
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        await canvas_shot(pg, TMP+'ice_eat.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':-2.15,'pitch':0.08,'dist':3.2,'hideDeer':False}, fov=44)
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
