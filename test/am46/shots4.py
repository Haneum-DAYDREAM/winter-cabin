import sys, asyncio, json, time, math
sys.path.insert(0, '/workspace/work/haneum-winter-cabin-git/test/am44')
import harness as H
from shot_util import canvas_shot
H.VER = '20261228am46'
TMP = '/workspace/work/haneum-winter-cabin-git/test/am46/'
async def main():
    H.start_server(H.PORT)
    async with H.async_playwright() as p:
        br = await H.launch(p)
        ctx, pg, errs, cerrs, bad = await H.open_page(br, {'width':1280,'height':800}, False)
        await H.to_cabin(pg, 500); await H.to_attic(pg, 1500)
        await pg.evaluate("() => { window.__WT.hongPut(-16.4, 6.9); window.__WT.world.atticFridge && (window.__WT.world.atticFridge.target = 0); }")
        # --- monitors: advance until pacman has ghosts spread & no caught ---
        r = await pg.evaluate("""() => { const W=window.__WT; for (let i=0;i<40;i++){ W.world.atticOfficeMonitorTick(0.2); } return W.attMonitors(); }""")
        print('MON', json.dumps(r))
        await canvas_shot(pg, TMP+'a2_pac.png', {'tx':19.0,'ty':221.62,'tz':4.6,'yaw':1.5708,'pitch':0.02,'dist':2.7,'hideDeer':True}, fov=46)
        await canvas_shot(pg, TMP+'a2_wide.png', {'tx':19.1,'ty':221.75,'tz':7.7,'yaw':1.5708,'pitch':0.06,'dist':6.3,'hideDeer':True}, fov=58)
        # --- cone (sneak eat) ---
        await pg.evaluate("() => window.__WT.atticSeed(-23.2, 13.9, -1.5708)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(40):
            await pg.wait_for_timeout(250)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.8: break
        print('steal', st)
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        await canvas_shot(pg, TMP+'c2_cone.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':-1.5708-0.4,'pitch':0.05,'dist':3.0,'hideDeer':False}, fov=46)
        await pg.evaluate("() => window.__WT.coneEatStop()")
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
