import sys, asyncio, json, time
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
        # B1 office-only wide view (looking east/south-east, away from shelter)
        await canvas_shot(pg, TMP+'b_office2.png', {'tx':13.0,'ty':221.9,'tz':8.5,'yaw':2.0,'pitch':0.17,'dist':13.0,'hideDeer':True}, fov=58)
        # F note-removed nicer framing
        await canvas_shot(pg, TMP+'f_note2.png', {'tx':-21.6,'ty':220.1,'tz':-21.8,'yaw':0.8,'pitch':0.42,'dist':6.4,'hideDeer':True}, fov=52)
        # ice eat re-shot
        await pg.evaluate("() => window.__WT.atticSeed(-22.6, 13.9, -1.5708)")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { const R = Math.random; Math.random = () => 0.01; window.__WT.iceSteal(); Math.random = R; }")
        for _ in range(40):
            await pg.wait_for_timeout(250)
            st = await pg.evaluate("() => window.__WT.iceStealState()")
            if st['animT'] and st['animT'] > 0.8: break
        print('steal', st)
        pp = await pg.evaluate("() => [window.__WT.player.pos.x, window.__WT.player.pos.y, window.__WT.player.pos.z]")
        await canvas_shot(pg, TMP+'ice_eat2.png', {'tx':pp[0],'ty':pp[1]+1.15,'tz':pp[2],'yaw':-2.15,'pitch':0.08,'dist':3.0,'hideDeer':False}, fov=44)
        print('errs', errs[:5], cerrs[:5], bad[:5])
        await br.close()
asyncio.run(main())
